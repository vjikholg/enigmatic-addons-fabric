#!/usr/bin/env python3
"""LLM task pipeline for the Enigmatic Addons Fabric port.

Reads bite-sized tasks from docs/llm_tasks.json, asks the local Ollama model
(qwen2.5-coder-14b-q4km) to implement one at a time, applies returned files,
gates on the Gradle compile, then asks a second local model (qwen3.8:27b) to
review the resulting change. Review findings can be fed back for one or more
extra implementation rounds.

Usage:
    python tools/llm_pipeline.py --task EL-001
    python tools/llm_pipeline.py --task EL-001 --task EL-002 --review-rounds 1
    python tools/llm_pipeline.py --all-pending
    python tools/llm_pipeline.py --task EL-001 --dry-run
"""
from __future__ import annotations

import argparse
import json
import contextlib
import tempfile
import os
import pathlib
import re
from pathlib import Path
import subprocess
import sys
import threading
import time
import uuid
import urllib.error
import urllib.request
from datetime import datetime

HERE = pathlib.Path(__file__).resolve().parent
PROJECT = HERE.parent
DOCS = PROJECT / "docs"
TASKS_FILE = DOCS / "llm_tasks.json"
GUIDE_FILE = DOCS / "PORTING_GUIDE.md"
RUNS_DIR = PROJECT / ".llm-runs"
GRADLE = PROJECT / ("gradlew.bat" if os.name == "nt" else "gradlew")
MODS_DIR = "G:/projects/prominence-ii-local/mods"

OLLAMA_URL = "http://localhost:11434/api/generate"
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
OPENROUTER_KEY = os.environ.get("OPENROUTER_KEY", "")
IMPLEMENT_MODEL = "qwen2.5-coder-14b-q4km:latest"
REVIEW_MODEL = "qwen3.8:27b"
OPENROUTER_IMPLEMENT_MODEL = "openrouter/free"
OPENROUTER_REVIEW_MODEL = "openrouter/free"
OPENROUTER_STATE_FILE = RUNS_DIR / "openrouter_daily.json"
OPENROUTER_DAILY_LIMIT = int(os.environ.get("OPENROUTER_DAILY_LIMIT", "20"))
OPENROUTER_MAX_ATTEMPTS = int(os.environ.get("OPENROUTER_MAX_ATTEMPTS", "1"))
_OPENROUTER_LOCK = threading.Lock()
_QUEUE_THREAD_LOCK = threading.RLock()


@contextlib.contextmanager
def openrouter_budget_lock():
    """Cross-process lock for the shared OpenRouter daily counter."""
    lock_path = OPENROUTER_STATE_FILE.with_suffix(".lock")
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with open(lock_path, "a+b") as lock_file:
        if os.name == "nt":
            import msvcrt
            lock_file.seek(0)
            if lock_file.read(1) == b"":
                lock_file.write(b"0")
                lock_file.flush()
            lock_file.seek(0)
            msvcrt.locking(lock_file.fileno(), msvcrt.LK_LOCK, 1)
            try:
                yield
            finally:
                lock_file.seek(0)
                msvcrt.locking(lock_file.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)


@contextlib.contextmanager
def queue_lock():
    """Serialize queue claims and updates across pipeline processes."""
    lock_path = TASKS_FILE.with_suffix(TASKS_FILE.suffix + ".lock")
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with _QUEUE_THREAD_LOCK:
        with open(lock_path, "a+b") as lock_file:
            if os.name == "nt":
                import msvcrt
                lock_file.seek(0, os.SEEK_END)
                if lock_file.tell() == 0:
                    lock_file.write(b"0")
                    lock_file.flush()
                lock_file.seek(0)
                msvcrt.locking(lock_file.fileno(), msvcrt.LK_LOCK, 1)
                try:
                    yield
                finally:
                    lock_file.seek(0)
                    msvcrt.locking(lock_file.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX)
                try:
                    yield
                finally:
                    fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)


class DuplicateTaskIDError(ValueError):
    """The queue contains IDs that cannot safely identify a single task."""


def _validate_unique_task_ids(data: dict) -> None:
    seen = set()
    duplicates = set()
    for task in data.get("tasks", []):
        task_id = task.get("id")
        if task_id in seen:
            duplicates.add(task_id)
        seen.add(task_id)
    if duplicates:
        raise DuplicateTaskIDError(
            "duplicate task IDs in queue: " + ", ".join(sorted(map(str, duplicates)))
        )


def _write_queue_atomic(data: dict) -> None:
    """Replace the queue atomically while its caller holds queue_lock()."""
    TASKS_FILE.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=TASKS_FILE.name + ".", suffix=".tmp",
                                     dir=TASKS_FILE.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            json.dump(data, stream, indent=2)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, TASKS_FILE)
    finally:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass


def claim_tasks(wanted: set[str] | None = None) -> tuple[dict, list[dict]]:
    """Atomically claim explicitly requested tasks as running.

    Unrelated duplicate IDs are harmless; only IDs being selected must be
    unique. Callers processing a queue should use pending_task_ids() and
    claim_task() so interruption cannot strand later tasks as running.
    """
    with queue_lock():
        data = json.loads(TASKS_FILE.read_text(encoding="utf-8"))
        tasks = data.get("tasks", [])
        if wanted is None:
            counts = {}
            for task in tasks:
                counts[task.get("id")] = counts.get(task.get("id"), 0) + 1
            selected = [t for t in tasks if counts.get(t.get("id")) == 1
                        and t.get("status", "pending") == "pending"]
        else:
            counts = {}
            for task in tasks:
                if task.get("id") in wanted:
                    counts[task.get("id")] = counts.get(task.get("id"), 0) + 1
            ambiguous = sorted(task_id for task_id, count in counts.items() if count != 1)
            if ambiguous:
                raise DuplicateTaskIDError("ambiguous task IDs: " + ", ".join(ambiguous))
            selected = [t for t in tasks if t.get("id") in wanted]
            missing = wanted - set(counts)
            if missing:
                raise KeyError("unknown task ids: " + ", ".join(sorted(missing)))
            unavailable = [t["id"] for t in selected
                           if t.get("status", "pending") not in ("pending", "failed")]
            if unavailable:
                raise RuntimeError("tasks are not pending or failed: " + ", ".join(unavailable))
        for task in selected:
            task["status"] = "running"
            task["_claim_token"] = uuid.uuid4().hex
            task.pop("failure_reason", None)
            task.pop("failure_detail", None)
        if selected:
            _write_queue_atomic(data)
        return data, [dict(task) for task in selected]


def pending_task_ids() -> list[str]:
    """Return pending IDs that uniquely identify a record, without mutation."""
    with queue_lock():
        data = json.loads(TASKS_FILE.read_text(encoding="utf-8"))
        tasks = data.get("tasks", [])
        counts = {}
        for task in tasks:
            counts[task.get("id")] = counts.get(task.get("id"), 0) + 1
        return [t["id"] for t in tasks if t.get("id") is not None
                and counts[t["id"]] == 1 and t.get("status", "pending") == "pending"]


def claim_task(task_id: str) -> dict:
    """Claim one task immediately before execution, fail-closed on stale state."""
    _, claimed = claim_tasks({task_id})
    return claimed[0]

ALLOWED_PREFIXES = (
    "src/main/java/dev/prominence/enigmaticaddons/",
    "src/main/resources/assets/enigmaticaddons/",
    "src/main/resources/data/enigmaticaddons/",
    "src/main/resources/data/trinkets/",
    "src/main/resources/data/minecraft/",
    "tools/",
    "docs/",
)

MAX_CONTEXT_CHARS = 70000
MAX_COMPILER_OUTPUT = 8000


# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #
def log(msg: str) -> None:
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}", flush=True)


def read_text(path: pathlib.Path, limit: int | None = None) -> str:
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        return f"<could not read {path}: {exc}>"
    if limit and len(text) > limit:
        text = text[:limit] + f"\n... <truncated {len(text) - limit} chars>"
    return text


def set_current(task_dir: pathlib.Path, model: str, phase: str, live_file: str | None = None) -> None:
    """Record what the pipeline is doing right now (read by the dashboard)."""
    data = {
        "model": model,
        "phase": phase,
        "live_file": live_file,
        "started": datetime.now().isoformat(timespec="seconds"),
    }
    try:
        (task_dir / "current.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
    except OSError:
        pass


def ollama_generate(model: str, prompt: str, *, think: bool | None = None,
                    num_ctx: int = 32768, num_predict: int = 8192,
                    temperature: float = 0.1, timeout: int = 1800,
                    live_path: pathlib.Path | None = None) -> str:
    payload = {
        "model": model,
        "prompt": prompt,
        "stream": live_path is not None,
        "options": {
            "temperature": temperature,
            "top_p": 0.9,
            "num_ctx": num_ctx,
            "num_predict": num_predict,
        },
    }
    if think is not None:
        payload["think"] = think
    last_error: Exception | None = None
    for attempt in range(3):
        try:
            req = urllib.request.Request(
                OLLAMA_URL,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
            )
            if live_path is None:
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    data = json.load(resp)
                return data.get("response", "")
            live_path.parent.mkdir(parents=True, exist_ok=True)
            chunks: list[str] = []
            with open(live_path, "w", encoding="utf-8", newline="\n") as out:
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    for raw in resp:
                        line = raw.decode("utf-8", errors="replace").strip()
                        if not line:
                            continue
                        try:
                            obj = json.loads(line)
                        except json.JSONDecodeError:
                            continue
                        token = obj.get("response", "")
                        if token:
                            chunks.append(token)
                            out.write(token)
                            out.flush()
                        if obj.get("done"):
                            break
            return "".join(chunks)
        except (urllib.error.URLError, TimeoutError, ConnectionError) as exc:
            last_error = exc
            log(f"  ollama request failed ({exc}); retrying ({attempt + 1}/3)")
            time.sleep(3)
    raise RuntimeError(f"Ollama request failed: {last_error}")


LOCAL_MODELS = {"qwen2.5-coder-14b-q4km:latest", "qwen3.8:27b"}

def generate(model: str, prompt: str, *, think: bool | None = None,
             num_ctx: int = 32768, num_predict: int = 8192,
             temperature: float = 0.1, timeout: int = 1800,
             live_path: pathlib.Path | None = None) -> str:
    """Dispatch to Ollama or OpenRouter based on the model ID."""
    # Only known local Ollama model names go to Ollama; everything else
    # (including OpenRouter model IDs like meta-llama/...) goes to OpenRouter.
    if model in LOCAL_MODELS:
        return ollama_generate(model, prompt, think=think, num_ctx=num_ctx,
                               num_predict=num_predict, temperature=temperature,
                               timeout=timeout, live_path=live_path)
    return openrouter_generate(model, prompt, temperature=temperature,
                               timeout=timeout, live_path=live_path)


def openrouter_generate(model: str, prompt: str, *,
                        temperature: float = 0.1, timeout: int = 1800,
                        live_path: pathlib.Path | None = None) -> str:
    """Call OpenRouter chat completions API."""
    if not OPENROUTER_KEY:
        raise RuntimeError("OPENROUTER_KEY environment variable not set")
    # One shared, cross-process budget prevents concurrent dashboard pipelines
    # from accidentally exhausting a free-model daily quota.
    today = datetime.now().date().isoformat()
    OPENROUTER_STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    with _OPENROUTER_LOCK, openrouter_budget_lock():
        try:
            state = json.loads(OPENROUTER_STATE_FILE.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            state = {}
        if state.get("date") != today:
            state = {"date": today, "count": 0, "limit": OPENROUTER_DAILY_LIMIT}
        count = int(state.get("count", 0))
        if count >= OPENROUTER_DAILY_LIMIT:
            raise RuntimeError(
                f"OpenRouter daily safety limit reached ({count}/{OPENROUTER_DAILY_LIMIT}); "
                "no request was sent"
            )
        state["count"] = count + 1
        OPENROUTER_STATE_FILE.write_text(json.dumps(state, indent=2), encoding="utf-8")
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": temperature,
        "stream": False,  # Always use non-streaming for reliable JSON
    }
    last_error: Exception | None = None
    # Free-tier calls can consume quota even when the response fails; never
    # automatically retry them unless explicitly configured by the user.
    # Free-tier cold starts should not leave a worker blocked for 30 minutes.
    timeout = min(timeout, 120)
    for attempt in range(max(1, OPENROUTER_MAX_ATTEMPTS)):
        try:
            req = urllib.request.Request(
                OPENROUTER_URL,
                data=json.dumps(payload).encode("utf-8"),
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {OPENROUTER_KEY}",
                    "HTTP-Referer": "https://github.com/opencode",
                    "X-Title": "enigmatic-addons-port",
                },
            )
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = json.load(resp)
            content = data["choices"][0]["message"]["content"]
            if live_path is not None:
                live_path.parent.mkdir(parents=True, exist_ok=True)
                with open(live_path, "w", encoding="utf-8", newline="\n") as out:
                    out.write(content)
            return content
        except (urllib.error.URLError, TimeoutError, ConnectionError) as exc:
            last_error = exc
            if attempt + 1 < max(1, OPENROUTER_MAX_ATTEMPTS):
                log(f"  openrouter request failed ({exc}); retrying ({attempt + 1})")
                time.sleep(3)
    raise RuntimeError(f"OpenRouter request failed: {last_error}")


def sanitize_for_json(text: str) -> str:
    """Replace raw control characters inside JSON string values with escaped versions.

    OpenRouter models sometimes emit raw \\r and \\n inside string values,
    which makes the JSON invalid for Python's strict parser. This walks the
    text tracking string boundaries and escapes raw control characters found
    inside strings.
    """
    result = []
    in_string = False
    escaped = False
    for ch in text:
        if escaped:
            result.append(ch)
            escaped = False
            continue
        if ch == "\\":
            result.append(ch)
            escaped = True
            continue
        if ch == '"':
            result.append(ch)
            in_string = not in_string
            continue
        if in_string and ord(ch) < 32:
            if ch == "\n":
                result.append("\\n")
            elif ch == "\r":
                result.append("\\r")
            elif ch == "\t":
                result.append("\\t")
            else:
                continue  # drop other control characters
        else:
            result.append(ch)
    return "".join(result)


def extract_payload(text: str) -> dict | None:
    """Find the first JSON object in text that has a 'files' list."""
    text = sanitize_for_json(text)
    decoder = json.JSONDecoder()
    idx = 0
    while True:
        start = text.find("{", idx)
        if start == -1:
            return None
        try:
            obj, _ = decoder.raw_decode(text, start)
            if isinstance(obj, dict) and isinstance(obj.get("files"), list):
                return obj
        except json.JSONDecodeError:
            pass
        idx = start + 1


def normalize_files(payload: dict, task: dict | None = None) -> tuple[list[dict], list[str]]:
    files, problems = [], []
    project_root = PROJECT.resolve()
    for entry in payload.get("files", []):
        if not isinstance(entry, dict):
            problems.append(f"non-dict file entry: {entry!r}")
            continue
        path = entry.get("path") or entry.get("file") or entry.get("filename")
        content = entry.get("content") if "content" in entry else entry.get("code", entry.get("text"))
        if not isinstance(path, str) or not isinstance(content, str):
            problems.append(f"bad file entry keys: {list(entry)}")
            continue
        # Keep one portable spelling only. Windows treats colons as stream
        # separators and trims trailing dots/spaces; both create aliases.
        if "\\" in path:
            problems.append(f"rejected noncanonical path: {path}")
            continue
        win_path = pathlib.PureWindowsPath(path)
        posix_path = pathlib.PurePosixPath(path)
        if (not path or "\x00" in path or win_path.is_absolute() or win_path.drive
                or posix_path.is_absolute() or ".." in posix_path.parts
                or not path.startswith(ALLOWED_PREFIXES)
                or str(posix_path) != path or any(_unsafe_windows_component(p) for p in posix_path.parts)):
            problems.append(f"rejected path: {path}")
            continue
        target = project_root.joinpath(*posix_path.parts)
        try:
            _validate_output_path(project_root, target)
        except (OSError, ValueError):
            problems.append(f"rejected path (outside project or symlink escape): {path}")
            continue
        if task is not None:
            allowed = [str(p).replace("\\", "/").rstrip("/") for p in task.get("deliverables", [])]
            if not any(
                path == p or (
                    (str(raw).endswith(("/", "\\")) or (project_root / p).is_dir())
                    and path.startswith(p + "/")
                )
                for raw, p in zip(task.get("deliverables", []), allowed)
            ):
                problems.append(f"outside task deliverables: {path}")
                continue
        files.append({"path": path, "content": content})
    if problems:
        return [], problems
    if not files:
        problems.append("no usable files in payload")
    return files, problems


_WINDOWS_RESERVED = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)),
                     *(f"LPT{i}" for i in range(1, 10))}


def _unsafe_windows_component(component: str) -> bool:
    stem = component.split(".", 1)[0].upper()
    return (":" in component or component.endswith((".", " "))
            or stem in _WINDOWS_RESERVED)


def _validate_output_path(root: pathlib.Path, target: pathlib.Path) -> None:
    """Reject links/reparse points, even when their destination stays in root."""
    root = root.resolve()
    target.relative_to(root)
    current = root
    # lstat each existing component so no link/junction is followed during validation.
    for part in target.relative_to(root).parts:
        current = current / part
        try:
            info = current.lstat()
        except FileNotFoundError:
            continue
        if current.is_symlink() or getattr(info, "st_file_attributes", 0) & 0x400:
            raise ValueError(f"link or reparse point in output path: {current}")
    # Resolve additionally catches platform-specific aliases/escapes. This is
    # still a best-effort check: another process can swap a component after
    # validation and before open/write (TOCTOU); Python's portable Path API
    # cannot hold directory handles through the complete write transaction.
    target.resolve(strict=False).relative_to(root)


Backup = tuple[pathlib.Path, bytes | None, bytes]


class ApplyConflict(Exception):
    pass


def snapshot_deliverables(task: dict) -> dict[pathlib.Path, bytes | None]:
    """Capture file bytes/presence before generation for optimistic write checks."""
    snapshot: dict[pathlib.Path, bytes | None] = {}
    for rel in task.get("deliverables", []):
        target = PROJECT / str(rel)
        if target.is_dir():
            for child in target.rglob("*"):
                if child.is_file():
                    snapshot[child] = child.read_bytes()
        else:
            snapshot[target] = target.read_bytes() if target.exists() else None
    return snapshot


def apply_files(files: list[dict], backups: list[Backup],
                expected: dict[pathlib.Path, bytes | None] | None = None) -> list[str]:
    # Validate every output before making any writes, so a detected conflict does
    # not leave a partial batch behind.
    root = PROJECT.resolve()
    targets = []
    for f in files:
        raw = str(f["path"])
        rel = pathlib.PurePosixPath(raw)
        if (not raw or "\\" in raw or str(rel) != raw or rel.is_absolute()
                or ".." in rel.parts or any(_unsafe_windows_component(p) for p in rel.parts)):
            raise ApplyConflict(f"Rejected noncanonical output path: {raw}")
        target = root.joinpath(*rel.parts)
        try:
            _validate_output_path(root, target)
        except (OSError, ValueError) as exc:
            raise ApplyConflict(f"Rejected path (outside project or symlink escape): {f['path']}") from exc
        targets.append((f, target, f["content"].encode("utf-8")))
    if expected is not None:
        for f, target, _ in targets:
            try:
                current = target.read_bytes() if target.exists() else None
            except OSError as exc:
                raise ApplyConflict(f"Cannot verify {f['path']}: {exc}") from exc
            if current != expected.get(target):
                raise ApplyConflict(f"Deliverable changed since generation began: {f['path']}")
    written = []
    for f, target, content in targets:
        target.parent.mkdir(parents=True, exist_ok=True)
        # Revalidate after parent creation and immediately before each write;
        # this narrows, but cannot eliminate, the filesystem TOCTOU window.
        try:
            _validate_output_path(root, target)
        except (OSError, ValueError) as exc:
            raise ApplyConflict(f"Output path changed before write: {f['path']}") from exc
        previous = target.read_bytes() if target.exists() else None
        backups.append((target, previous, content))
        target.write_bytes(content)
        written.append(f["path"])
    return written


def revert(backups: list[Backup]) -> list[str]:
    conflicts = []
    for path, previous, pipeline_content in reversed(backups):
        # A human or another process may have edited the file since we wrote it.
        # Only undo a write that is still exactly ours; never overwrite that edit.
        try:
            current = path.read_bytes() if path.exists() else None
        except OSError:
            conflicts.append(str(path))
            continue
        if current != pipeline_content:
            conflicts.append(str(path))
            continue
        if previous is None:
            try:
                path.unlink()
            except OSError:
                conflicts.append(str(path))
        else:
            try:
                path.write_bytes(previous)
            except OSError:
                conflicts.append(str(path))
    return conflicts


def compile_project() -> tuple[bool, str]:
    cmd = [
        str(GRADLE), "compileJava",
        f"-PprominenceModsDir={MODS_DIR}",
        "--console=plain",
    ]
    proc = subprocess.run(
        cmd, cwd=PROJECT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, encoding="utf-8", errors="replace", timeout=900,
    )
    return proc.returncode == 0, proc.stdout


# --------------------------------------------------------------------------- #
# prompts
# --------------------------------------------------------------------------- #
def build_implement_prompt(task: dict, guide: str, run_dir: pathlib.Path) -> str:
    upstream_root = pathlib.Path(task["upstream_root"])
    sources: list[str] = []

    for rel in task.get("reference", []):
        ref = upstream_root / rel
        if ref.is_dir():
            for f in sorted(ref.rglob("*")):
                if f.is_file():
                    sources.append(f"--- UPSTREAM FILE: {rel}/{f.relative_to(ref).as_posix()} ---\n{read_text(f)}")
        else:
            sources.append(f"--- UPSTREAM FILE: {rel} ---\n{read_text(ref)}")

    for rel in task.get("context", []):
        ctx = PROJECT / rel
        if ctx.is_dir():
            for f in sorted(ctx.rglob("*")):
                if f.is_file():
                    sources.append(f"--- CURRENT PORT FILE: {rel}/{f.relative_to(ctx).as_posix()} ---\n{read_text(f)}")
        else:
            sources.append(f"--- CURRENT PORT FILE: {rel} ---\n{read_text(ctx)}")

    body = "\n\n".join(sources)
    if len(body) > MAX_CONTEXT_CHARS:
        body = body[:MAX_CONTEXT_CHARS] + "\n... <context truncated>"

    task_block = {k: task.get(k) for k in ("id", "title", "goal", "deliverables", "acceptance")}
    prompt = f"""You are an expert Minecraft 1.20.1 mod developer. You are porting the Forge mod "Enigmatic Addons"
to the Fabric API for a 1.20.1 modpack.

Porting rules:
{guide}

TASK:
{json.dumps(task_block, indent=2)}

REFERENCE MATERIAL (upstream Forge sources and existing Fabric port files):
{body}

OUTPUT RULES (STRICT):
- Reply with ONE JSON object and nothing else (no markdown fences, no commentary before or after).
- Shape: {{"files": [{{"path": "src/main/java/dev/prominence/enigmaticaddons/X.java", "content": "FULL file text"}}], "notes": "short note"}}
- For files that already exist (for example EnigmaticAddons.java or en_us.json), return the COMPLETE new content of the file, not a diff.
- Return ALL files you changed or created for this task, including lang keys and model json.
- Only touch files inside the project. Use forward slashes in paths.
- Code must compile with Java 17 and the project's dependencies. No Forge imports, no Curios imports, no @OnlyIn.
- If an upstream API has no Fabric equivalent, implement the closest equivalent or leave a clearly marked TODO comment; never leave a compile error.
"""
    (run_dir / "prompt_implement.txt").write_text(prompt, encoding="utf-8")
    return prompt


def build_fix_prompt(task: dict, previous_files: list[dict], compiler_output: str) -> str:
    return f"""Your previous attempt to implement the task below failed to compile.

TASK:
{json.dumps({k: task.get(k) for k in ("id", "title", "goal", "deliverables", "acceptance")}, indent=2)}

YOUR PREVIOUS FILES:
{json.dumps(previous_files)}

COMPILER OUTPUT (tail):
{compiler_output[-MAX_COMPILER_OUTPUT:]}

Fix the code so it compiles. Reply with ONE JSON object and nothing else:
{{"files": [{{"path": "...", "content": "FULL corrected file text"}}], "notes": "what you fixed"}}
Return every file that needs to change (complete file contents).
"""


def build_review_fix_prompt(task: dict, files: list[dict], review: str) -> str:
    return f"""A code reviewer found problems with your implementation of the task below.

TASK:
{json.dumps({k: task.get(k) for k in ("id", "title", "goal", "deliverables", "acceptance")}, indent=2)}

REVIEW:
{review}

CURRENT FILES:
{json.dumps(files)}

Address the review findings and fix the code. Reply with ONE JSON object and nothing else:
{{"files": [{{"path": "...", "content": "FULL corrected file text"}}], "notes": "what you fixed"}}
Return every file that needs to change (complete file contents).
"""


def build_review_prompt(task: dict, files: list[dict]) -> str:
    return f"""You are a senior Minecraft Fabric 1.20.1 developer reviewing an AI-generated port
from Forge 1.20.1 to Fabric 1.20.1.

TASK:
{json.dumps({k: task.get(k) for k in ("id", "title", "goal", "acceptance")}, indent=2)}

FILES CHANGED BY THE IMPLEMENTER:
{json.dumps(files, indent=2)}

Review criteria:
- Does the code compile-safe and follow the project's Fabric/Trinkets conventions?
- Any forbidden Forge/Curios imports, client-only calls on the server, or obvious 1.20.1 API mistakes?
- Is the task's stated goal actually implemented (not just an empty stub)?
- Any bugs in item registration, attributes, events, tooltips?

Respond in markdown, starting with exactly one of:
VERDICT: APPROVE
VERDICT: NEEDS-CHANGES
Then list concrete issues (if any) ranked by severity, each with the file and suggested fix.
Keep the review under 400 words.
"""


def parse_review_verdict(review: str) -> str:
    """Accept one exact verdict on the first nonempty line; reject ambiguity."""
    lines = review.splitlines()
    first_nonempty = next((line.strip() for line in lines if line.strip()), "")
    verdict_lines = [line for line in lines if re.match(r"^\s*VERDICT\b", line)]
    if len(verdict_lines) != 1 or first_nonempty != verdict_lines[0].strip():
        return "invalid"
    if first_nonempty == "VERDICT: APPROVE":
        return "approve"
    if first_nonempty == "VERDICT: NEEDS-CHANGES":
        return "needs-changes"
    return "invalid"


# --------------------------------------------------------------------------- #
# pipeline
# --------------------------------------------------------------------------- #
def run_task(task: dict, args, guide: str, run_dir: pathlib.Path) -> str:
    backups: list[Backup] = []
    try:
        return _run_task(task, args, guide, run_dir, backups)
    except ApplyConflict as exc:
        conflicts = revert(backups)
        task_dir = run_dir / task["id"]
        detail = str(exc)
        if conflicts:
            detail += "; rollback also preserved concurrent edits: " + ", ".join(conflicts)
        write_task_artifact_status(task_dir, "failed", "apply-conflict", detail)
        return "failed"
    except BaseException:
        conflicts = revert(backups)
        if conflicts:
            task_dir = run_dir / task["id"]
            write_task_artifact_status(
                task_dir, "failed", "rollback-conflict",
                "External edits or rollback I/O errors detected during exception cleanup; preserved: "
                + ", ".join(conflicts),
            )
        raise


def _run_task(task: dict, args, guide: str, run_dir: pathlib.Path,
              backups: list[Backup]) -> str:
    task_dir = run_dir / task["id"]
    task_dir.mkdir(parents=True, exist_ok=True)
    log(f"=== {task['id']} — {task['title']} ===")

    # Take this before prompt construction/model generation. Files not present
    # here (including paths created while the model runs) must still be absent.
    generation_baseline = snapshot_deliverables(task)
    prompt = build_implement_prompt(task, guide, task_dir)
    log(f"  implementer: {IMPLEMENT_MODEL} (prompt {len(prompt)} chars)")
    if args.dry_run:
        log("  dry run: prompt written, skipping model call")
        return "dry-run"

    set_current(task_dir, IMPLEMENT_MODEL, "implementing", "live_implement.txt")
    response = generate(IMPLEMENT_MODEL, prompt, live_path=task_dir / "live_implement.txt")
    (task_dir / "response_implement.txt").write_text(response, encoding="utf-8")
    payload = extract_payload(response)
    if payload is None:
        log("  no JSON payload found in implementer response")
        write_task_artifact_status(task_dir, "failed", "no-payload",
                                   "Implementer response did not contain a usable JSON file payload.")
        return "failed"

    files, problems = normalize_files(payload, task)
    if problems:
        log(f"  payload problems: {problems}")
    if not files:
        log("  no usable files")
        detail = "; ".join(problems[:3]) if problems else "Payload contained no file changes."
        write_task_artifact_status(task_dir, "failed", "empty-payload", detail)
        return "failed"

    files_by_path = {f["path"]: f for f in files}
    applied = apply_files(files, backups, generation_baseline)
    log(f"  applied: {', '.join(applied)}")

    # ---- compile gate with fix retries ---------------------------------- #
    def compile_loop(tag: str) -> tuple[bool, str]:
        nonlocal backups, files_by_path
        attempts = 0
        while True:
            ok, out = compile_project()
            (task_dir / f"compile_{tag}_{attempts}.log").write_text(out, encoding="utf-8")
            if ok:
                return ok, out
            if attempts >= min(args.max_fixes, 2):
                return False, out
            attempts += 1
            fix_model = IMPLEMENT_MODEL
            log(f"  compile failed, asking implementer for fix {attempts}")
            fix_prompt = build_fix_prompt(task, list(files_by_path.values()), out)
            live_name = f"live_fix_{tag}_{attempts}.txt"
            set_current(task_dir, fix_model, f"fixing compile errors ({tag} attempt {attempts})", live_name)
            fix_response = generate(fix_model, fix_prompt, live_path=task_dir / live_name)
            (task_dir / f"response_fix_{tag}_{attempts}.txt").write_text(fix_response, encoding="utf-8")
            fix_payload = extract_payload(fix_response)
            if fix_payload is None:
                log("  no JSON payload in fix response")
                continue
            fix_files, fix_problems = normalize_files(fix_payload, task)
            if fix_problems:
                log(f"  fix payload problems: {fix_problems}")
            if not fix_files:
                continue
            files_by_path.update({f["path"]: f for f in fix_files})
            conflicts = revert(backups)
            if conflicts:
                detail = "External edits detected; no compile-fix changes were reapplied. Preserved: " + ", ".join(conflicts)
                write_task_artifact_status(task_dir, "failed", "rollback-conflict", detail)
                return False, detail
            backups.clear()
            applied = apply_files(list(files_by_path.values()), backups, generation_baseline)
            log(f"  reapplied: {', '.join(applied)}")

    ok, compile_output = compile_loop("init")
    if not ok:
        conflicts = revert(backups)
        if conflicts:
            write_task_artifact_status(task_dir, "failed", "rollback-conflict",
                                       "External edits detected during rollback; preserved: " + ", ".join(conflicts))
            return "failed"
        backups.clear()
        status = "escalation" if args.max_fixes >= 2 else "failed"
        log(f"  task {status}: compile gate failed; changes reverted")
        write_task_artifact_status(task_dir, status, "compile-gate", summarize_compile_failure(compile_output))
        return status

    log("  compile OK")

    # ---- review (possibly multiple rounds) ------------------------------ #
    verdict = "unreviewed"
    review_round = 0
    while not args.no_review:
        review_prompt = build_review_prompt(task, list(files_by_path.values()))
        log(f"  reviewer: {REVIEW_MODEL} (round {review_round})")
        live_name = f"live_review_{review_round}.txt"
        set_current(task_dir, REVIEW_MODEL, f"reviewing (round {review_round})", live_name)
        try:
            review = generate(REVIEW_MODEL, review_prompt, think=False,
                              num_ctx=32768, num_predict=1500, temperature=0.1,
                              live_path=task_dir / live_name)
        except Exception as exc:
            detail = f"Reviewer failed ({type(exc).__name__}): {exc}; changes reverted."
            log(f"  review failed: {detail}")
            conflicts = revert(backups)
            reason = "rollback-conflict" if conflicts else "review-error"
            if conflicts:
                detail = "External edits detected during rollback; preserved: " + ", ".join(conflicts)
            else:
                backups.clear()
            write_task_artifact_status(task_dir, "failed", reason, detail)
            return "failed"
        if not isinstance(review, str):
            review = ""
        (task_dir / f"review_{review_round}.md").write_text(review, encoding="utf-8")
        (task_dir / "review.md").write_text(review, encoding="utf-8")
        verdict = parse_review_verdict(review)
        log(f"  review verdict: {verdict}")
        if verdict != "needs-changes" or review_round >= args.review_rounds:
            break
        review_round += 1
        log(f"  feeding review back to implementer (round {review_round})")
        live_name = f"live_review_fix_{review_round}.txt"
        set_current(task_dir, IMPLEMENT_MODEL, f"addressing review (round {review_round})", live_name)
        fix_response = generate(IMPLEMENT_MODEL, build_review_fix_prompt(task, list(files_by_path.values()), review),
                               live_path=task_dir / live_name)
        (task_dir / f"response_review_fix_{review_round}.txt").write_text(fix_response, encoding="utf-8")
        fix_payload = extract_payload(fix_response)
        if fix_payload is None:
            log("  no JSON payload in review-fix response")
            break
        fix_files, fix_problems = normalize_files(fix_payload, task)
        if fix_problems:
            log(f"  review-fix payload problems: {fix_problems}")
        if not fix_files:
            break
        files_by_path.update({f["path"]: f for f in fix_files})
        conflicts = revert(backups)
        if conflicts:
            write_task_artifact_status(task_dir, "failed", "rollback-conflict",
                                       "External edits detected; no review-fix changes were reapplied. Preserved: " + ", ".join(conflicts))
            return "failed"
        backups.clear()
        applied = apply_files(list(files_by_path.values()), backups, generation_baseline)
        log(f"  reapplied: {', '.join(applied)}")
        ok, compile_output = compile_loop(f"r{review_round}")
        if not ok:
            conflicts = revert(backups)
            if conflicts:
                write_task_artifact_status(task_dir, "failed", "rollback-conflict",
                                           "External edits detected during rollback; preserved: " + ", ".join(conflicts))
                return "failed"
            backups.clear()
            status = "escalation" if args.max_fixes >= 2 else "failed"
            log(f"  task {status}: compile gate failed after review fix; changes reverted")
            write_task_artifact_status(task_dir, status, "compile-after-review",
                                       summarize_compile_failure(compile_output))
            return status
        log("  compile OK after review fix")

    if not args.no_review and verdict != "approve":
        conflicts = revert(backups)
        if conflicts:
            write_task_artifact_status(task_dir, "failed", "rollback-conflict",
                                       "External edits detected during rollback; preserved: " + ", ".join(conflicts))
            return "failed"
        backups.clear()
        reason = "review-not-approved" if verdict == "needs-changes" else "review-invalid"
        write_task_artifact_status(task_dir, "failed", reason,
                                   f"Reviewer verdict: {verdict}; changes reverted.")
        return "failed"
    files = list(files_by_path.values())
    (task_dir / "files.json").write_text(json.dumps(files, indent=2), encoding="utf-8")
    write_task_artifact_status(task_dir, "done", verdict=verdict, files=[f["path"] for f in files])
    return "done"


def write_task_artifact_status(task_dir: pathlib.Path, status: str, reason: str | None = None,
                               detail: str | None = None, **extra) -> None:
    record = {"status": status, **extra}
    if reason:
        record["reason"] = reason
    if detail:
        record["detail"] = detail
    (task_dir / "status.json").write_text(json.dumps(record, indent=2), encoding="utf-8")


def summarize_compile_failure(output: str) -> str:
    errors = []
    for line in output.splitlines():
        if ".java:" not in line or " error:" not in line:
            continue
        match = re.search(r"([^\\/\s]+\.java:\d+: error: .+)", line.strip())
        errors.append(match.group(1) if match else line.strip())
    if errors:
        return "Compiler errors: " + " | ".join(errors[:3])
    for line in reversed(output.splitlines()):
        text = line.strip()
        if text and not text.startswith(">"):
            return text[:500]
    return "Compilation failed; compiler output did not contain a Java error line."


def update_task_status(data: dict, task_id: str, status: str, reason: str | None = None,
                       detail: str | None = None, claim_token: str | None = None) -> None:
    # Never write a stale caller snapshot: merge the status into the latest
    # queue contents while holding the same lock used by task claims.
    with queue_lock():
        current = json.loads(TASKS_FILE.read_text(encoding="utf-8"))
        matches = [task for task in current.get("tasks", []) if task.get("id") == task_id]
        if len(matches) != 1:
            raise KeyError(f"task ID must identify exactly one queue entry: {task_id}")
        task = matches[0]
        if task.get("status", "pending") != "running":
            raise RuntimeError(f"task status changed before update: {task_id}")
        if task.get("_claim_token") is not None and task.get("_claim_token") != claim_token:
            raise RuntimeError(f"stale task claim: {task_id}")
        task["status"] = status
        task.pop("_claim_token", None)
        if status in ("failed", "escalation"):
            if reason:
                task["failure_reason"] = reason
            if detail:
                task["failure_detail"] = detail
        else:
            task.pop("failure_reason", None)
            task.pop("failure_detail", None)
        _write_queue_atomic(current)


def main() -> int:
    global IMPLEMENT_MODEL, REVIEW_MODEL
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    parser = argparse.ArgumentParser(description="Run local-LLM port tasks.")
    parser.add_argument("--task", action="append", default=[], help="task id (repeatable)")
    parser.add_argument("--all-pending", action="store_true", help="run every pending task in file order")
    parser.add_argument("--dry-run", action="store_true", help="write prompts without calling models")
    parser.add_argument("--no-review", action="store_true")
    parser.add_argument("--max-fixes", type=int, default=2)
    parser.add_argument("--review-rounds", type=int, default=1,
                        help="how many times review findings are fed back to the implementer")
    parser.add_argument("--model", default=IMPLEMENT_MODEL)
    parser.add_argument("--review-model", default=REVIEW_MODEL)
    parser.add_argument("--pid-file", default=None,
                        help="Write PID to this file on startup (for dashboard control)")
    args = parser.parse_args()

    IMPLEMENT_MODEL = args.model
    REVIEW_MODEL = args.review_model

    # Write PID file for dashboard control
    if args.pid_file:
        try:
            pid_file = Path(args.pid_file)
            pid_file.parent.mkdir(parents=True, exist_ok=True)
            pid_file.write_text(str(os.getpid()), encoding="utf-8")
        except OSError:
            pass

    guide = read_text(GUIDE_FILE)

    try:
        if args.all_pending:
            selected_ids = pending_task_ids()
        else:
            wanted = set(args.task)
            if args.dry_run:
                with queue_lock():
                    data = json.loads(TASKS_FILE.read_text(encoding="utf-8"))
                    tasks = data.get("tasks", [])
                    selected_ids = []
                    for task_id in sorted(wanted):
                        matches = [t for t in tasks if t.get("id") == task_id]
                        if len(matches) != 1:
                            if not matches:
                                raise KeyError(f"unknown task ids: {task_id}")
                            raise DuplicateTaskIDError(f"ambiguous task IDs: {task_id}")
                        if matches[0].get("status", "pending") not in ("pending", "failed"):
                            raise RuntimeError(f"task is not pending or failed: {task_id}")
                        selected_ids.append(task_id)
            else:
                # Validate all explicit IDs now, but claim them one at a time below.
                with queue_lock():
                    current = json.loads(TASKS_FILE.read_text(encoding="utf-8"))
                    tasks = current.get("tasks", [])
                    selected_ids = []
                    for task_id in sorted(wanted):
                        matches = [t for t in tasks if t.get("id") == task_id]
                        if len(matches) != 1:
                            if not matches:
                                raise KeyError(f"unknown task ids: {task_id}")
                            raise DuplicateTaskIDError(f"ambiguous task IDs: {task_id}")
                        if matches[0].get("status", "pending") not in ("pending", "failed"):
                            raise RuntimeError(f"task is not pending or failed: {task_id}")
                        selected_ids.append(task_id)
    except DuplicateTaskIDError as exc:
        log(f"queue error: {exc}; no tasks claimed")
        return 2
    except (KeyError, RuntimeError) as exc:
        log(f"queue error: {exc}; no tasks claimed")
        return 2

    if not selected_ids:
        log("no tasks selected")
        return 1

    run_name = datetime.now().strftime("run-%Y%m%d-%H%M%S")
    run_dir = RUNS_DIR / run_name
    run_dir.mkdir(parents=True, exist_ok=True)
    log(f"run directory: {run_dir}")

    results = {}
    for task_id in selected_ids:
        if args.dry_run:
            with queue_lock():
                data = json.loads(TASKS_FILE.read_text(encoding="utf-8"))
                task = next(t for t in data["tasks"] if t.get("id") == task_id)
        else:
            try:
                task = claim_task(task_id)
                data = json.loads(TASKS_FILE.read_text(encoding="utf-8"))
            except (KeyError, RuntimeError, DuplicateTaskIDError) as exc:
                log(f"  skipping {task_id}: {exc}")
                continue
        task = dict(task)
        task["upstream_root"] = data["upstream_root"]
        try:
            results[task["id"]] = run_task(task, args, guide, run_dir)
        except Exception as exc:  # keep going with remaining tasks
            log(f"  ERROR: {exc}")
            write_task_artifact_status(run_dir / task["id"], "failed", "exception", str(exc)[:500])
            results[task["id"]] = "failed"
        if not args.dry_run and results[task["id"]] == "done":
            update_task_status(data, task["id"], "done", claim_token=task.get("_claim_token"))
        elif not args.dry_run and results[task["id"]] in ("failed", "escalation"):
            status_path = run_dir / task["id"] / "status.json"
            status = json.loads(status_path.read_text(encoding="utf-8")) if status_path.exists() else {}
            update_task_status(data, task["id"], results[task["id"]], status.get("reason"),
                               status.get("detail"), task.get("_claim_token"))
        if results[task["id"]] == "escalation":
            log(f"  stopping queue: {task['id']} requires Luna subagent handoff")
            break

    log("--- summary ---")
    for tid, status in results.items():
        log(f"  {tid}: {status}")
    return 0 if all(s == "done" for s in results.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())

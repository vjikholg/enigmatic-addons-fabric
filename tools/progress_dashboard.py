#!/usr/bin/env python3
"""Tiny live progress dashboard for the Enigmatic Addons LLM pipeline.

Serves an auto-refreshing HTML page on http://127.0.0.1:8765 showing:
  - Ollama loaded models (/api/ps)
  - whether each llm_pipeline.py is running (PID)
  - task backlog status from docs/llm_tasks.json
  - latest .llm-runs run: per-task stage, latest file, and recent log lines
  - Start/Pause buttons to control two pipelines concurrently from the browser

Stdlib only. Run with:  python tools/progress_dashboard.py
"""
from __future__ import annotations

import json
import os
import pathlib
import signal
import subprocess
import sys
import time
import urllib.request
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = pathlib.Path(__file__).resolve().parent
PROJECT = HERE.parent
TASKS_FILE = PROJECT / "docs" / "llm_tasks.json"
RUNS_DIR = PROJECT / ".llm-runs"
GRADLE = PROJECT / ("gradlew.bat" if os.name == "nt" else "gradlew")
MODS_DIR = "G:/projects/prominence-ii-local/mods"
OLLAMA = "http://localhost:11434"
PORT = 8765
PID_FILE_A = PROJECT / ".llm-runs" / "pipeline_a.pid"
PID_FILE_B = PROJECT / ".llm-runs" / "pipeline_b.pid"

_ps_cache = {"time": 0.0, "value": None}


# --------------------------------------------------------------------------- #
# pipeline process management
# --------------------------------------------------------------------------- #
def pipeline_is_running(pid_file: pathlib.Path) -> bool:
    if not pid_file.exists():
        return False
    try:
        pid = int(pid_file.read_text(encoding="utf-8").strip())
    except (ValueError, OSError):
        return False
    if os.name == "nt":
        result = subprocess.run(
            ["tasklist", "/FI", f"PID eq {pid}", "/FO", "CSV", "/NH"],
            capture_output=True, text=True, timeout=3,
        )
        return str(pid) in result.stdout
    try:
        os.kill(pid, 0)
        return True
    except (OSError, PermissionError):
        return False


def pipeline_pid(pid_file: pathlib.Path) -> int | None:
    if not pid_file.exists():
        return None
    try:
        return int(pid_file.read_text(encoding="utf-8").strip())
    except (ValueError, OSError):
        return None


def start_pipeline(
    task_ids: list[str] | None = None,
    implement_model: str = "qwen2.5-coder-14b-q4km:latest",
    review_model: str = "qwen3.8:27b",
    use_openrouter: bool = False,
    pid_file: pathlib.Path = PID_FILE_A,
) -> dict:
    if pipeline_is_running(pid_file):
        return {"running": True, "pid": pipeline_pid(pid_file), "message": "already running"}

    cmd = [
        sys.executable, str(PROJECT / "tools" / "llm_pipeline.py"),
        "--pid-file", str(pid_file),
        "--model", implement_model,
        "--review-model", review_model,
        "--review-rounds", "1",
        "--max-fixes", "2",
    ]
    if task_ids:
        for t in task_ids:
            cmd.extend(["--task", t])
    else:
        cmd.append("--all-pending")

    if use_openrouter:
        cmd.extend(["--model", "openrouter/free", "--review-model", "openrouter/free"])

    log_file = PROJECT / ".llm-runs" / f"pipeline_{pid_file.stem}.log"
    log_fh = open(log_file, "ab")
    try:
        proc = subprocess.Popen(
            cmd, cwd=str(PROJECT),
            stdout=log_fh, stderr=subprocess.STDOUT,
            text=True, creationflags=getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0),
        )
    except OSError as exc:
        log_fh.close()
        return {"running": False, "message": f"failed to launch: {exc}"}
    finally:
        if not log_fh.closed:
            log_fh.close()
    pid_file.write_text(str(proc.pid), encoding="utf-8")
    time.sleep(0.2)
    if proc.poll() is not None:
        pid_file.unlink(missing_ok=True)
        return {"running": False, "pid": proc.pid, "message": f"process exited immediately (code {proc.returncode}); check pipeline log"}
    return {"running": True, "pid": proc.pid, "message": "started"}


def stop_pipeline(pid_file: pathlib.Path) -> dict:
    pid = pipeline_pid(pid_file)
    if pid is None or not pipeline_is_running(pid_file):
        pid_file.unlink(missing_ok=True)
        return {"running": False, "message": "not running"}
    try:
        os.kill(pid, signal.SIGTERM)
        return {"running": False, "pid": pid, "message": "stopping"}
    except (OSError, PermissionError):
        pid_file.unlink(missing_ok=True)
        return {"running": False, "message": "could not stop"}


# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #
def log(msg: str) -> None:
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}", flush=True)


def ollama_ps() -> dict:
    try:
        with urllib.request.urlopen(OLLAMA + "/api/ps", timeout=2) as r:
            data = json.load(r)
        models = []
        for m in data.get("models", []):
            models.append({
                "name": m.get("name"),
                "size": m.get("size"),
                "size_vram": m.get("size_vram"),
                "expires_at": m.get("expires_at"),
            })
        return {"reachable": True, "models": models}
    except Exception as exc:
        return {"reachable": False, "models": [], "error": str(exc)}


def pipeline_status(pid_file: pathlib.Path) -> dict:
    running = pipeline_is_running(pid_file)
    pid = pipeline_pid(pid_file)
    return {"running": running, "pid": pid, "state": "active" if running else "idle"}


def tail_file(path: pathlib.Path, lines: int = 8) -> list[str]:
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return []
    return text.splitlines()[-lines:]


def tail_chars(path: pathlib.Path, chars: int = 1800) -> str:
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return ""
    return text[-chars:]


def latest_run_state() -> dict:
    if not RUNS_DIR.exists():
        return {"name": None, "tasks": []}
    runs = sorted([p for p in RUNS_DIR.iterdir() if p.is_dir()], key=lambda p: p.stat().st_mtime)
    if not runs:
        return {"name": None, "tasks": []}
    run = runs[-1]
    entries = []
    for task_dir in sorted([p for p in run.iterdir() if p.is_dir()], key=lambda p: p.stat().st_mtime):
        files = sorted([p for p in task_dir.iterdir() if p.is_file()], key=lambda p: p.stat().st_mtime, reverse=True)
        latest = files[0] if files else None
        live = None
        current_file = task_dir / "current.json"
        if current_file.exists():
            try:
                current = json.loads(current_file.read_text(encoding="utf-8"))
                live_file = current.get("live_file")
                text = ""
                if live_file and (task_dir / live_file).exists():
                    text = tail_chars(task_dir / live_file, 1800)
                live = {"phase": current.get("phase"), "model": current.get("model"), "text": text}
            except Exception:
                live = None
        status_data = {}
        status_file = task_dir / "status.json"
        if status_file.exists():
            try:
                status_data = json.loads(status_file.read_text(encoding="utf-8"))
            except Exception:
                status_data = {}
        if status_data.get("status") in ("done", "failed", "escalation"):
            live = None
        entries.append({
            "id": task_dir.name,
            "stage": task_stage(task_dir),
            "failure_reason": status_data.get("reason", ""),
            "failure_detail": status_data.get("detail", ""),
            "latest_file": latest.name if latest else None,
            "latest_time": datetime.fromtimestamp(latest.stat().st_mtime).isoformat(timespec="seconds") if latest else None,
            "tail": tail_file(latest) if latest and latest.suffix in (".txt", ".log", ".md") else [],
            "live": live,
        })
    return {"name": run.name, "tasks": entries}


def task_stage(task_dir: pathlib.Path) -> str:
    status_file = task_dir / "status.json"
    if status_file.exists():
        try:
            st = json.loads(status_file.read_text(encoding="utf-8"))
            if st.get("status") == "done":
                return "done (" + str(st.get("verdict", "unreviewed")) + ")"
            if st.get("status") == "failed":
                reason = str(st.get("reason", "unknown failure"))
                detail = str(st.get("detail", "")).strip()
                return "failed (" + reason + ")" + (": " + detail if detail else "")
            if st.get("status") == "escalation":
                return "escalation — waiting for Luna"
        except Exception:
            pass
    files = sorted(task_dir.iterdir(), key=lambda p: p.stat().st_mtime) if task_dir.exists() else []
    if not files:
        return "starting"
    latest = files[-1].name
    mapping = {
        "prompt_implement.txt": "implementing",
        "response_implement.txt": "applying / compiling",
        "compile_init_0.log": "compiling",
        "review_0.md": "reviewing",
        "response_review_fix": "addressing review",
        "response_fix": "compiling fix",
    }
    for key, label in mapping.items():
        if latest.startswith(key):
            return label
    return latest


# --------------------------------------------------------------------------- #
# HTML page
# --------------------------------------------------------------------------- #
PAGE = """<!doctype html>
<html><head><meta charset="utf-8"><title>Enigmatic Addons — LLM pipeline</title>
<style>
body{font:14px/1.45 system-ui,sans-serif;background:#111418;color:#e6e6e6;margin:20px;max-width:1200px}
h1{font-size:20px;margin:0 0 4px} h2{font-size:15px;margin:22px 0 8px;color:#9ecbff}
.sub{color:#8a8f98;margin-bottom:14px}
.badge{display:inline-block;padding:2px 8px;border-radius:10px;font-size:12px;margin-right:4px}
.run{background:#17361f;color:#8bf0a5} .stop{background:#3a1a1a;color:#ff9b9b}
.pending{background:#26303a;color:#9ab} .done{background:#17361f;color:#8bf0a5}
.failed{background:#3a1a1a;color:#ff9b9b} .running{background:#1a1a2e;color:#bb86ff}
.escalation,.needs-testing{background:#49351b;color:#ffd38a}
.pipeline-card{display:inline-flex;align-items:center;gap:12px;padding:12px 16px;border:1px solid #39424d;border-radius:10px;background:#171c23;min-width:230px}
.pipeline-card.active{border-color:#3fa34d;background:#14251a;box-shadow:0 0 0 1px #3fa34d inset}
.pipeline-card.idle{border-color:#7c4545;background:#261818}
.pipeline-dot{width:12px;height:12px;border-radius:50%;background:#ff6262;box-shadow:0 0 8px #ff6262}
.pipeline-card.active .pipeline-dot{background:#48e078;box-shadow:0 0 10px #48e078}
.pipeline-name{font-weight:700;font-size:15px}.pipeline-state{font-weight:800;text-transform:uppercase;letter-spacing:.06em}
.pipeline-card.active .pipeline-state{color:#75ef98}.pipeline-card.idle .pipeline-state{color:#ff9292}
.pipeline-pid{font-size:12px;color:#aab4c0}
.action-status{padding:8px 12px;margin:8px 0;border-radius:6px;background:#26303a;color:#d6e2ef}
.action-status.ok{background:#17361f;color:#8bf0a5}.action-status.error{background:#3a1a1a;color:#ff9b9b}
table{border-collapse:collapse;width:100%} td,th{text-align:left;padding:4px 8px;border-bottom:1px solid #232a32;vertical-align:top}
pre{background:#0b0e12;padding:8px;border-radius:6px;overflow:auto;max-height:160px;font-size:12px;margin:4px 0}
pre.live{max-height:260px;color:#c8f0d0;border-left:3px solid #3fa34d;padding-left:10px}
.model{display:inline-block;background:#1b2430;border-radius:6px;padding:6px 10px;margin:4px 8px 0 0}
.small{font-size:12px;color:#9aa}
.btn{display:inline-block;background:#2a3b4c;color:#e6e6e6;border:1px solid #4a6b7c;border-radius:6px;padding:6px 14px;margin:4px 4px;cursor:pointer;text-decoration:none;font-size:13px}
.btn:hover{background:#3a4b5c} .btn.running{background:#1a3a1a;border-color:#3fa34d}
.btn.paused{background:#3a1a1a;border-color:#8a4a4a}
.controls{margin:14px 0;padding:12px;background:#171c23;border-radius:8px}
.controls h3{margin:0 0 8px;font-size:14px;color:#bb86ff}
.controls label{margin-right:12px;font-size:12px;color:#8a8f98}
.controls select{background:#0b0e12;color:#e6e6e6;border:1px solid #334048;padding:4px 8px;border-radius:4px;margin-right:8px}
.row{border-bottom:1px solid #232a32;padding-bottom:12px;margin-bottom:12px}
</style></head><body>
<h1>Enigmatic Addons — LLM pipeline</h1>
<div class="sub" id="clock"></div>
<div id="actionStatus" class="action-status">Ready. Pipeline status refreshes every 2 seconds.</div>

<div class="controls row">
<h3>Pipeline A</h3>
<button id="btnStartA" class="btn">▶ Start Pipeline A</button>
<button id="btnPauseA" class="btn paused">⏸ Pause Pipeline A</button>
<label>Implement model: <select id="selImplA"><option value="qwen2.5-coder-14b-q4km:latest">qwen2.5-coder-14b (local)</option><option value="z-ai/glm-5.3">z-ai/glm-5.3 (openrouter)</option><option value="openrouter/free">openrouter/free</option><option value="meta-llama/llama-3.1-8b-instruct">meta-llama/llama-3.1-8b-instruct</option></select></label>
<label>Review model: <select id="selReviewA"><option value="qwen3.8:27b">qwen3.8:27b (local)</option><option value="openrouter/free">openrouter/free</option><option value="meta-llama/llama-3.1-8b-instruct">meta-llama/llama-3.1-8b-instruct</option></select></label>
<label><input type="checkbox" id="cbOpenrouterA"> Use OpenRouter for both</label>
<label>Tasks: <select id="selTasksA"><option value="all">All pending</option><option value="selected">Selected below</option></select></label>
<label class="small">Task IDs: <input id="selTaskIdsA" type="text" placeholder="EL-004-REGISTER EL-005-REGISTER" style="width:200px"></label>
</div>

<div class="controls row">
<h3>Pipeline B</h3>
<button id="btnStartB" class="btn">▶ Start Pipeline B</button>
<button id="btnPauseB" class="btn paused">⏸ Pause Pipeline B</button>
<label>Implement model: <select id="selImplB"><option value="qwen2.5-coder-14b-q4km:latest">qwen2.5-coder-14b (local)</option><option value="z-ai/glm-5.3">z-ai/glm-5.3 (openrouter)</option><option value="openrouter/free">openrouter/free</option><option value="meta-llama/llama-3.1-8b-instruct">meta-llama/llama-3.1-8b-instruct</option></select></label>
<label>Review model: <select id="selReviewB"><option value="qwen3.8:27b">qwen3.8:27b (local)</option><option value="openrouter/free">openrouter/free</option><option value="meta-llama/llama-3.1-8b-instruct">meta-llama/llama-3.1-8b-instruct</option></select></label>
<label><input type="checkbox" id="cbOpenrouterB"> Use OpenRouter for both</label>
<label>Tasks: <select id="selTasksB"><option value="all">All pending</option><option value="selected">Selected below</option></select></label>
<label class="small">Task IDs: <input id="selTaskIdsB" type="text" placeholder="EL-006-CLASS EL-007-CLASS" style="width:200px"></label>
</div>

<div id="root">loading…</div>
<script>
async function load(){
  try{
    const s = await (await fetch('/api/state')).json();
    document.getElementById('clock').textContent = 'updated ' + s.now + '  (polling every 2s)';
    const pipelineCard = (name, p) => {
      const state = p.running ? 'active' : 'idle';
      return '<div class="pipeline-card '+state+'"><span class="pipeline-dot"></span><div><div class="pipeline-name">Pipeline '+name+'</div><div class="pipeline-state">'+state+'</div><div class="pipeline-pid">'+(p.running ? 'PID '+p.pid : 'No process running')+'</div></div></div>';
    };
    const pA = pipelineCard('A', s.pipelineA);
    const pB = pipelineCard('B', s.pipelineB);
    const o = s.ollama.reachable
      ? (s.ollama.models.length ? s.ollama.models.map(m => '<span class="model">'+m.name+' — VRAM '+Math.round((m.size_vram||0)/1048576)+' MB</span>').join('') : '<span class="small">no model currently loaded</span>')
      : '<span class="badge stop">ollama unreachable</span>';
    const c = s.tasks.counts || {};
    let html = '<div style="display:flex;gap:12px;flex-wrap:wrap;align-items:center;margin-bottom:10px">'+pA+pB+'<span style="margin-left:8px">pending '+(c.pending||0)+' · done '+(c.done||0)+' · needs testing '+(c['needs-testing']||0)+' · failed '+(c.failed||0)+' · escalation (waiting for Luna) '+(c.escalation||0)+'</span></div>';
    html += '<h2>Ollama</h2>' + o;
    html += '<h2>Latest run: ' + (s.latest_run.name || 'none') + '</h2>';
    html += '<table><tr><th>task</th><th>stage</th><th>failure / handoff details</th><th>latest file</th><th>tail</th></tr>';
    const esc = v => String(v).replace(/&/g,'&amp;').replace(/</g,'&lt;');
    for(const t of s.latest_run.tasks){
      const stage = (t.live && t.live.phase) ? t.live.phase : t.stage;
      const failure = t.failure_detail || t.failure_reason || '';
      html += '<tr><td><b>'+esc(t.id)+'</b></td><td>'+esc(stage)+'</td><td class="failure-reason">'+esc(failure)+'</td><td class="small">'+esc(t.latest_file||'')+'<br>'+esc(t.latest_time||'')+'</td><td>'+(t.tail.length ? '<pre>'+esc(t.tail.join('\\n'))+'</pre>' : '')+'</td></tr>';
      if(t.live && t.live.text){
        html += '<tr><td colspan="5"><div class="small">live output — '+esc(t.live.model)+' — '+esc(t.live.phase)+'</div><pre class="live">'+esc(t.live.text)+'</pre></td></tr>';
      }
    }
    html += '</table>';
    html += '<h2>Backlog</h2><table><tr><th>id</th><th>title</th><th>status</th><th>failure / handoff details</th></tr>';
    for(const t of s.tasks.items){
      const reason = (t.status === 'failed' || t.status === 'escalation') ? (t.failure_detail || t.failure_reason || 'No reason recorded yet') : (t.notes || '');
      const status = t.status === 'escalation' ? 'escalation — waiting for Luna' : t.status;
      html += '<tr><td>'+esc(t.id)+'</td><td>'+esc(t.title)+'</td><td><span class="badge '+esc(t.status)+'">'+esc(status)+'</span></td><td class="failure-reason">'+esc(reason)+'</td></tr>';
    }
    html += '</table>';
    document.getElementById('root').innerHTML = html;
  }catch(e){ document.getElementById('root').textContent = 'error: ' + e; }
}
async function apiPost(path, body){
  const res = await fetch(path, {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify(body||{})});
  return res.json();
}
function showAction(message, ok){
  const el = document.getElementById('actionStatus');
  el.textContent = message;
  el.className = 'action-status ' + (ok ? 'ok' : 'error');
}
document.getElementById('btnStartA').onclick = async function(){
  this.disabled = true; this.textContent = 'Starting Pipeline A…';
  showAction('Starting Pipeline A…', true);
  try {
  const impl = document.getElementById('selImplA').value;
  const rev = document.getElementById('selReviewA').value;
  const useOR = document.getElementById('cbOpenrouterA').checked;
  const taskMode = document.getElementById('selTasksA').value;
  const taskIdsInput = document.getElementById('selTaskIdsA').value.trim();
  let taskIds = [];
  if(taskMode === 'selected' && taskIdsInput){
    taskIds = taskIdsInput.split(/\\s+/).filter(x=>x);
  }
  const res = await apiPost('/api/start-pipeline', {task_ids: taskIds, implement_model: impl, review_model: rev, use_openrouter: useOR});
  showAction((res.running ? 'Pipeline A started (PID '+res.pid+').' : 'Pipeline A did not start: ')+(res.message||''), !!res.running);
  await load();
  } catch(e) { showAction('Pipeline A start request failed: '+e, false); }
  finally { this.disabled = false; this.textContent = '▶ Start Pipeline A'; }
};
document.getElementById('btnPauseA').onclick = async function(){
  showAction('Stopping Pipeline A…', true);
  try { const res = await apiPost('/api/stop-pipeline', {}); showAction('Pipeline A: '+res.message, !res.running); await load(); }
  catch(e) { showAction('Pipeline A stop request failed: '+e, false); }
};
document.getElementById('cbOpenrouterA').onchange = function(){
  const isOR = this.checked;
  document.getElementById('selImplA').disabled = isOR;
  document.getElementById('selReviewA').disabled = isOR;
};
document.getElementById('cbOpenrouterA').dispatchEvent(new Event('change'));
document.getElementById('btnStartB').onclick = async function(){
  this.disabled = true; this.textContent = 'Starting Pipeline B…';
  showAction('Starting Pipeline B…', true);
  try {
  const selImpl = document.getElementById('selImplB');
  const selReview = document.getElementById('selReviewB');
  const cbOpenrouter = document.getElementById('cbOpenrouterB');
  const selTasks = document.getElementById('selTasksB');
  const selTaskIds = document.getElementById('selTaskIdsB');
  const impl = selImpl.value;
  const rev = selReview.value;
  const useOR = cbOpenrouter.checked;
  const taskMode = selTasks.value;
  const taskIdsInput = selTaskIds.value.trim();
  let taskIds = [];
  if(taskMode === 'selected' && taskIdsInput){
    taskIds = taskIdsInput.split(/\\s+/).filter(x=>x);
  }
  const res = await apiPost('/api/start-pipeline-b', {task_ids: taskIds, implement_model: impl, review_model: rev, use_openrouter: useOR});
  showAction((res.running ? 'Pipeline B started (PID '+res.pid+').' : 'Pipeline B did not start: ')+(res.message||''), !!res.running);
  await load();
  } catch(e) { showAction('Pipeline B start request failed: '+e, false); }
  finally { this.disabled = false; this.textContent = '▶ Start Pipeline B'; }
};
document.getElementById('btnPauseB').onclick = async function(){
  showAction('Stopping Pipeline B…', true);
  try { const res = await apiPost('/api/stop-pipeline-b', {}); showAction('Pipeline B: '+res.message, !res.running); await load(); }
  catch(e) { showAction('Pipeline B stop request failed: '+e, false); }
};
document.getElementById('cbOpenrouterB').onchange = function(){
  const isOR = this.checked;
  document.getElementById('selImplB').disabled = isOR;
  document.getElementById('selReviewB').disabled = isOR;
};
document.getElementById('cbOpenrouterB').dispatchEvent(new Event('change'));
load(); setInterval(load, 2000);
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.rstrip("/") == "/api/state":
            body = json.dumps(collect_state()).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)
        elif self.path in ("/", "/index.html"):
            body = PAGE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(body)
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        if self.path == "/api/start-pipeline":
            length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(length)
            data = json.loads(body) if body else {}
            result = start_pipeline(
                task_ids=data.get("task_ids"),
                implement_model=data.get("implement_model", "qwen2.5-coder-14b-q4km:latest"),
                review_model=data.get("review_model", "qwen3.8:27b"),
                use_openrouter=data.get("use_openrouter", False),
                pid_file=PID_FILE_A,
            )
            resp = json.dumps(result).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(resp)
        elif self.path == "/api/start-pipeline-b":
            length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(length)
            data = json.loads(body) if body else {}
            result = start_pipeline(
                task_ids=data.get("task_ids"),
                implement_model=data.get("implement_model", "qwen2.5-coder-14b-q4km:latest"),
                review_model=data.get("review_model", "qwen3.8:27b"),
                use_openrouter=data.get("use_openrouter", False),
                pid_file=PID_FILE_B,
            )
            resp = json.dumps(result).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(resp)
        elif self.path == "/api/stop-pipeline":
            result = stop_pipeline(PID_FILE_A)
            resp = json.dumps(result).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(resp)
        elif self.path == "/api/stop-pipeline-b":
            result = stop_pipeline(PID_FILE_B)
            resp = json.dumps(result).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(resp)
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, fmt, *args):
        pass


def collect_state() -> dict:
    state = {"now": datetime.now().isoformat(timespec="seconds")}
    state["ollama"] = ollama_ps()
    state["pipelineA"] = pipeline_status(PID_FILE_A)
    state["pipelineB"] = pipeline_status(PID_FILE_B)
    try:
        data = json.loads(TASKS_FILE.read_text(encoding="utf-8"))
        tasks = data.get("tasks", [])
        counts = {"pending": 0, "done": 0, "failed": 0, "escalation": 0, "needs-testing": 0}
        for t in tasks:
            counts[t.get("status", "pending")] = counts.get(t.get("status", "pending"), 0) + 1
        state["tasks"] = {"counts": counts, "items": [
            {
                "id": t.get("id"),
                "title": t.get("title"),
                "status": t.get("status", "pending"),
                "failure_reason": t.get("failure_reason", ""),
                "failure_detail": t.get("failure_detail", ""),
                "notes": t.get("notes", ""),
            } for t in tasks
        ]}
    except Exception as exc:
        state["tasks"] = {"error": str(exc), "counts": {}, "items": []}
    state["latest_run"] = latest_run_state()
    return state


if __name__ == "__main__":
    print(f"dashboard: http://127.0.0.1:{PORT}")
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()

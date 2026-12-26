import json
import pathlib
import tempfile
import concurrent.futures
import threading
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import llm_pipeline as pipeline


class PipelineHandoffTests(unittest.TestCase):
    def test_concurrent_claims_are_serialized(self):
        with tempfile.TemporaryDirectory() as tmp:
            queue = pathlib.Path(tmp) / "llm_tasks.json"
            queue.write_text(json.dumps({"tasks": [
                {"id": "A", "status": "pending"},
                {"id": "B", "status": "pending"},
            ]}), encoding="utf-8")
            barrier = threading.Barrier(2)
            def claim():
                barrier.wait()
                return pipeline.claim_tasks()[1]
            with patch.object(pipeline, "TASKS_FILE", queue), \
                 concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
                results = list(pool.map(lambda _: claim(), range(2)))
            self.assertEqual(sorted(len(result) for result in results), [0, 2])
            claimed_ids = [task["id"] for result in results for task in result]
            self.assertCountEqual(claimed_ids, ["A", "B"])
            data = json.loads(queue.read_text(encoding="utf-8"))
            self.assertEqual([task["status"] for task in data["tasks"]], ["running", "running"])

    def test_concurrent_status_updates_preserve_both_writers(self):
        with tempfile.TemporaryDirectory() as tmp:
            queue = pathlib.Path(tmp) / "llm_tasks.json"
            queue.write_text(json.dumps({"tasks": [
                {"id": "A", "status": "running"},
                {"id": "B", "status": "running"},
            ]}), encoding="utf-8")
            barrier = threading.Barrier(2)
            def update(task_id):
                barrier.wait()
                pipeline.update_task_status({}, task_id, "done")
            with patch.object(pipeline, "TASKS_FILE", queue), \
                 concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
                list(pool.map(update, ("A", "B")))
            data = json.loads(queue.read_text(encoding="utf-8"))
            self.assertEqual([task["status"] for task in data["tasks"]], ["done", "done"])

    def test_unrelated_duplicates_do_not_block_unique_claim(self):
        with tempfile.TemporaryDirectory() as tmp:
            queue = pathlib.Path(tmp) / "llm_tasks.json"
            original = json.dumps({"tasks": [
                {"id": "duplicate", "status": "pending"},
                {"id": "duplicate", "status": "pending"},
                {"id": "unique", "status": "pending"},
            ]}, indent=2)
            queue.write_text(original, encoding="utf-8")
            with patch.object(pipeline, "TASKS_FILE", queue):
                claimed = pipeline.claim_task("unique")
                self.assertEqual(claimed["status"], "running")
                with self.assertRaisesRegex(pipeline.DuplicateTaskIDError, "duplicate"):
                    pipeline.claim_task("duplicate")
                self.assertEqual(pipeline.pending_task_ids(), [])
                pipeline.update_task_status({}, "unique", "done",
                                            claim_token=claimed["_claim_token"])
            data = json.loads(queue.read_text(encoding="utf-8"))
            self.assertEqual([task["status"] for task in data["tasks"]],
                             ["pending", "pending", "done"])

    def test_status_update_does_not_overwrite_external_status_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            queue = pathlib.Path(tmp) / "llm_tasks.json"
            queue.write_text(json.dumps({"tasks": [{"id": "A", "status": "done"}]}))
            with patch.object(pipeline, "TASKS_FILE", queue):
                with self.assertRaisesRegex(RuntimeError, "status changed"):
                    pipeline.update_task_status({}, "A", "failed")
            self.assertEqual(json.loads(queue.read_text())["tasks"][0]["status"], "done")

    def test_stale_claim_cannot_complete_reclaimed_task(self):
        with tempfile.TemporaryDirectory() as tmp:
            queue = pathlib.Path(tmp) / "llm_tasks.json"
            queue.write_text(json.dumps({"tasks": [
                {"id": "A", "status": "running", "_claim_token": "new-owner"},
            ]}))
            with patch.object(pipeline, "TASKS_FILE", queue):
                with self.assertRaisesRegex(RuntimeError, "stale task claim"):
                    pipeline.update_task_status({}, "A", "done", claim_token="old-owner")
            self.assertEqual(json.loads(queue.read_text())["tasks"][0]["status"], "running")

    def test_explicit_failed_retry_executes_and_completes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            queue = root / "llm_tasks.json"
            queue.write_text(json.dumps({"upstream_root": "", "tasks": [
                {"id": "A", "status": "failed", "failure_reason": "old"},
            ]}))
            executed = []
            def run(task, *_):
                executed.append((task["id"], task["status"], bool(task.get("_claim_token"))))
                return "done"
            with patch.object(pipeline, "TASKS_FILE", queue), \
                 patch.object(pipeline, "GUIDE_FILE", root / "guide.md"), \
                 patch.object(pipeline, "RUNS_DIR", root / "runs"), \
                 patch.object(pipeline, "run_task", side_effect=run), \
                 patch("sys.argv", ["llm_pipeline.py", "--task", "A"]):
                self.assertEqual(pipeline.main(), 0)
            self.assertEqual(executed, [("A", "running", True)])
            self.assertEqual(json.loads(queue.read_text())["tasks"][0]["status"], "done")

    def test_automatic_selection_excludes_failed_tasks(self):
        with tempfile.TemporaryDirectory() as tmp:
            queue = pathlib.Path(tmp) / "llm_tasks.json"
            queue.write_text(json.dumps({"tasks": [
                {"id": "A", "status": "failed"},
                {"id": "B", "status": "pending"},
            ]}))
            with patch.object(pipeline, "TASKS_FILE", queue):
                self.assertEqual(pipeline.pending_task_ids(), ["B"])

    def test_explicit_running_and_escalation_retries_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            queue = pathlib.Path(tmp) / "llm_tasks.json"
            queue.write_text(json.dumps({"tasks": [
                {"id": "running", "status": "running"},
                {"id": "escalation", "status": "escalation"},
            ]}))
            with patch.object(pipeline, "TASKS_FILE", queue):
                for task_id in ("running", "escalation"):
                    with self.subTest(task_id=task_id):
                        with self.assertRaisesRegex(RuntimeError, "not pending or failed"):
                            pipeline.claim_task(task_id)

    def test_concurrent_failed_retry_has_single_winner(self):
        with tempfile.TemporaryDirectory() as tmp:
            queue = pathlib.Path(tmp) / "llm_tasks.json"
            queue.write_text(json.dumps({"tasks": [{"id": "A", "status": "failed"}]}))
            barrier = threading.Barrier(2)
            def claim():
                barrier.wait()
                try:
                    return pipeline.claim_task("A")
                except RuntimeError:
                    return None
            with patch.object(pipeline, "TASKS_FILE", queue), \
                 concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
                claims = list(pool.map(lambda _: claim(), range(2)))
            self.assertEqual(sum(claim is not None for claim in claims), 1)
            self.assertEqual(json.loads(queue.read_text())["tasks"][0]["status"], "running")

    def test_dry_run_failed_retry_is_read_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            queue = root / "llm_tasks.json"
            original = json.dumps({"upstream_root": "", "tasks": [
                {"id": "A", "status": "failed", "failure_reason": "old"},
            ]})
            queue.write_text(original)
            with patch.object(pipeline, "TASKS_FILE", queue), \
                 patch.object(pipeline, "GUIDE_FILE", root / "guide.md"), \
                 patch.object(pipeline, "RUNS_DIR", root / "runs"), \
                 patch.object(pipeline, "run_task", return_value="done"), \
                 patch("sys.argv", ["llm_pipeline.py", "--task", "A", "--dry-run"]):
                self.assertEqual(pipeline.main(), 0)
            self.assertEqual(queue.read_text(), original)

    def test_queue_loop_claims_only_the_task_being_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            queue = root / "llm_tasks.json"
            queue.write_text(json.dumps({"upstream_root": "", "tasks": [
                {"id": "A", "status": "pending"},
                {"id": "B", "status": "pending"},
            ]}))
            outcomes = iter(("escalation", "done"))
            with patch.object(pipeline, "TASKS_FILE", queue), \
                 patch.object(pipeline, "GUIDE_FILE", root / "guide.md"), \
                 patch.object(pipeline, "RUNS_DIR", root / "runs"), \
                 patch.object(pipeline, "run_task", side_effect=lambda *_: next(outcomes)), \
                 patch("sys.argv", ["llm_pipeline.py", "--all-pending"]):
                self.assertEqual(pipeline.main(), 1)
            states = {t["id"]: t["status"] for t in json.loads(queue.read_text())["tasks"]}
            self.assertEqual(states, {"A": "escalation", "B": "pending"})

    def test_dry_run_does_not_claim_or_update_tasks(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            queue = root / "llm_tasks.json"
            original = json.dumps({"upstream_root": "", "tasks": [
                {"id": "A", "status": "pending"},
            ]})
            queue.write_text(original)
            with patch.object(pipeline, "TASKS_FILE", queue), \
                 patch.object(pipeline, "GUIDE_FILE", root / "guide.md"), \
                 patch.object(pipeline, "RUNS_DIR", root / "runs"), \
                 patch.object(pipeline, "run_task", return_value="done"), \
                 patch("sys.argv", ["llm_pipeline.py", "--task", "A", "--dry-run"]):
                self.assertEqual(pipeline.main(), 0)
            self.assertEqual(queue.read_text(), original)

    def test_interruption_leaves_later_tasks_pending(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            queue = root / "llm_tasks.json"
            queue.write_text(json.dumps({"upstream_root": "", "tasks": [
                {"id": "A", "status": "pending"},
                {"id": "B", "status": "pending"},
            ]}))
            with patch.object(pipeline, "TASKS_FILE", queue), \
                 patch.object(pipeline, "GUIDE_FILE", root / "guide.md"), \
                 patch.object(pipeline, "RUNS_DIR", root / "runs"), \
                 patch.object(pipeline, "run_task", side_effect=KeyboardInterrupt), \
                 patch("sys.argv", ["llm_pipeline.py", "--all-pending"]):
                with self.assertRaises(KeyboardInterrupt):
                    pipeline.main()
            states = {t["id"]: t["status"] for t in json.loads(queue.read_text())["tasks"]}
            self.assertEqual(states, {"A": "running", "B": "pending"})

    def run_review_case(self, review_response):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = pathlib.Path(tmp.name)
        target = root / "tools" / "example.py"
        target.parent.mkdir()
        target.write_text("original", encoding="utf-8")
        task = {"id": "T", "title": "test", "deliverables": ["tools/example.py"]}
        args = SimpleNamespace(dry_run=False, max_fixes=0, no_review=False, review_rounds=0)
        payload = json.dumps({"files": [{"path": "tools/example.py", "content": "changed"}]})
        calls = 0
        def generate(*_args, **_kwargs):
            nonlocal calls
            calls += 1
            if calls == 1:
                return payload
            if isinstance(review_response, BaseException):
                raise review_response
            return review_response
        with patch.object(pipeline, "PROJECT", root), \
             patch.object(pipeline, "build_implement_prompt", return_value="prompt"), \
             patch.object(pipeline, "build_review_prompt", return_value="review"), \
             patch.object(pipeline, "generate", side_effect=generate), \
             patch.object(pipeline, "compile_project", return_value=(True, "")):
            result = pipeline.run_task(task, args, "", root)
        status = json.loads((root / "T" / "status.json").read_text(encoding="utf-8"))
        return result, target.read_text(encoding="utf-8"), status

    def test_explicit_approval_advances(self):
        result, content, status = self.run_review_case("VERDICT: APPROVE\nNo blocking issues.")
        self.assertEqual((result, content, status["status"]), ("done", "changed", "done"))

    def test_approval_with_unknown_second_verdict_fails_closed(self):
        result, content, status = self.run_review_case("VERDICT: APPROVE\nVERDICT: MAYBE")
        self.assertEqual((result, content, status["reason"]), ("failed", "original", "review-invalid"))

    def test_approval_with_malformed_second_verdict_fails_closed(self):
        result, content, status = self.run_review_case("VERDICT: APPROVE\nVERDICT APPROVE")
        self.assertEqual((result, content, status["reason"]), ("failed", "original", "review-invalid"))

    def test_review_failure_modes_fail_closed(self):
        cases = [
            ("VERDICT: NEEDS-CHANGES", "review-not-approved"),
            ("The reviewer said VERDICT: APPROVE but this is malformed.", "review-invalid"),
            ("", "review-invalid"),
            (None, "review-invalid"),
            (TimeoutError("review timed out"), "review-error"),
            (RuntimeError("review crashed"), "review-error"),
        ]
        for response, reason in cases:
            with self.subTest(response=response):
                result, content, status = self.run_review_case(response)
                self.assertEqual(result, "failed")
                self.assertEqual(content, "original")
                self.assertEqual(status["reason"], reason)

    def test_two_failed_fixes_stop_and_restore(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            target = root / "tools" / "example.py"
            target.parent.mkdir()
            target.write_text("original", encoding="utf-8")
            task = {"id": "T", "title": "test", "deliverables": ["tools/example.py"]}
            args = SimpleNamespace(dry_run=False, max_fixes=2, no_review=True)
            payload = json.dumps({"files": [{"path": "tools/example.py", "content": "changed"}]})
            with patch.object(pipeline, "PROJECT", root), \
                 patch.object(pipeline, "build_implement_prompt", return_value="prompt"), \
                 patch.object(pipeline, "build_fix_prompt", return_value="fix"), \
                 patch.object(pipeline, "generate", side_effect=[payload, payload, payload]) as generate, \
                 patch.object(pipeline, "compile_project", return_value=(False, "error")):
                result = pipeline.run_task(task, args, "", root)
            self.assertEqual(result, "escalation")
            self.assertEqual(generate.call_count, 3)
            self.assertEqual(target.read_text(encoding="utf-8"), "original")
            status = json.loads((root / "T" / "status.json").read_text(encoding="utf-8"))
            self.assertEqual(status["status"], "escalation")

    def test_rejected_review_rolls_back(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            target = root / "tools" / "example.py"
            target.parent.mkdir()
            target.write_text("original", encoding="utf-8")
            task = {"id": "T", "title": "test", "deliverables": ["tools/example.py"]}
            args = SimpleNamespace(dry_run=False, max_fixes=2, no_review=False, review_rounds=0)
            payload = json.dumps({"files": [{"path": "tools/example.py", "content": "changed"}]})
            with patch.object(pipeline, "PROJECT", root), \
                 patch.object(pipeline, "build_implement_prompt", return_value="prompt"), \
                 patch.object(pipeline, "build_review_prompt", return_value="review"), \
                 patch.object(pipeline, "generate", side_effect=[payload, "VERDICT: NEEDS-CHANGES"]), \
                 patch.object(pipeline, "compile_project", return_value=(True, "")):
                result = pipeline.run_task(task, args, "", root)
            self.assertEqual(result, "failed")
            self.assertEqual(target.read_text(encoding="utf-8"), "original")

    def test_paths_must_match_deliverables(self):
        payload = {"files": [
            {"path": "tools/allowed.py", "content": "ok"},
            {"path": "tools/other.py", "content": "no"},
        ]}
        files, problems = pipeline.normalize_files(payload, {"deliverables": ["tools/allowed.py"]})
        self.assertEqual(files, [])
        self.assertTrue(any("outside task deliverables" in p for p in problems))

    def test_mixed_authorized_and_unsafe_outputs_are_rejected_atomically(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            payload = {"files": [
                {"path": "tools/allowed.py", "content": "ok"},
                {"path": r"C:\outside.py", "content": "no"},
            ]}
            with patch.object(pipeline, "PROJECT", root):
                files, problems = pipeline.normalize_files(
                    payload, {"deliverables": ["tools/allowed.py"]})
            self.assertEqual(files, [])
            self.assertTrue(problems)

    def test_windows_absolute_and_traversal_paths_are_rejected(self):
        for unsafe in (r"C:\outside.py", r"..\outside.py", r"\\server\share\x.py"):
            with self.subTest(path=unsafe):
                files, problems = pipeline.normalize_files(
                    {"files": [{"path": unsafe, "content": "x"}]},
                    {"deliverables": ["tools"]})
                self.assertEqual(files, [])
                self.assertTrue(problems)

    def test_symlink_escape_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as outside:
            root = pathlib.Path(tmp)
            link = root / "tools"
            try:
                link.symlink_to(pathlib.Path(outside), target_is_directory=True)
            except (OSError, NotImplementedError):
                self.skipTest("symlink creation unavailable")
            with patch.object(pipeline, "PROJECT", root):
                files, problems = pipeline.normalize_files(
                    {"files": [{"path": "tools/escape.py", "content": "x"}]},
                    {"deliverables": ["tools/"]})
            self.assertEqual(files, [])
            self.assertTrue(any("symlink escape" in p for p in problems))

    def test_inside_project_symlink_scope_escape_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / "tools").mkdir()
            (root / "other").mkdir()
            try:
                (root / "tools" / "allowed.py").symlink_to(root / "other" / "target.py")
            except (OSError, NotImplementedError):
                self.skipTest("symlink creation unavailable")
            with patch.object(pipeline, "PROJECT", root):
                files, problems = pipeline.normalize_files(
                    {"files": [{"path": "tools/allowed.py", "content": "x"}]},
                    {"deliverables": ["tools/allowed.py"]})
            self.assertEqual(files, [])
            self.assertTrue(problems)

    def test_windows_stream_and_device_aliases_are_rejected(self):
        for unsafe in ("tools/file.py:stream", "tools/CON.txt", "tools/name."):
            with self.subTest(path=unsafe):
                files, problems = pipeline.normalize_files(
                    {"files": [{"path": unsafe, "content": "x"}]},
                    {"deliverables": ["tools/"]})
                self.assertEqual(files, [])
                self.assertTrue(problems)

    def test_reparse_point_is_rejected_without_windows_link_support(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / "tools").mkdir()
            original_lstat = pathlib.Path.lstat
            def fake_lstat(path):
                info = original_lstat(path)
                if path == root / "tools":
                    return SimpleNamespace(st_file_attributes=0x400)
                return info
            with patch.object(pipeline, "PROJECT", root), \
                 patch.object(pathlib.Path, "lstat", fake_lstat), \
                 patch.object(pathlib.Path, "is_symlink", return_value=False):
                files, problems = pipeline.normalize_files(
                    {"files": [{"path": "tools/example.py", "content": "x"}]},
                    {"deliverables": ["tools/"]})
            self.assertEqual(files, [])
            self.assertTrue(problems)

    def test_directory_deliverables_allow_nested_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            with patch.object(pipeline, "PROJECT", root):
                files, problems = pipeline.normalize_files(
                    {"files": [{"path": "tools/nested/example.py", "content": "x"}]},
                    {"deliverables": ["tools/"]})
            self.assertEqual([f["path"] for f in files], ["tools/nested/example.py"])
            self.assertEqual(problems, [])

    def test_exception_after_apply_restores_prior_content(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            target = root / "tools" / "example.py"
            target.parent.mkdir()
            target.write_text("user content", encoding="utf-8")
            task = {"id": "T", "title": "test", "deliverables": ["tools/example.py"]}
            args = SimpleNamespace(dry_run=False, max_fixes=2, no_review=True)
            payload = json.dumps({"files": [{"path": "tools/example.py", "content": "changed"}]})
            with patch.object(pipeline, "PROJECT", root), \
                 patch.object(pipeline, "build_implement_prompt", return_value="prompt"), \
                 patch.object(pipeline, "generate", return_value=payload), \
                 patch.object(pipeline, "compile_project", side_effect=RuntimeError("build failed")):
                with self.assertRaisesRegex(RuntimeError, "build failed"):
                    pipeline.run_task(task, args, "", root)
            self.assertEqual(target.read_text(encoding="utf-8"), "user content")

    def test_rollback_preserves_concurrent_edit_and_removes_own_new_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            existing = root / "tools" / "existing.py"
            created = root / "tools" / "created.py"
            existing.parent.mkdir()
            existing.write_text("before", encoding="utf-8")
            with patch.object(pipeline, "PROJECT", root):
                backups = []
                pipeline.apply_files([
                    {"path": "tools/existing.py", "content": "pipeline edit"},
                    {"path": "tools/created.py", "content": "pipeline-created"},
                ], backups)
                existing.write_text("concurrent user edit", encoding="utf-8")
                pipeline.revert(backups)
            self.assertEqual(existing.read_text(encoding="utf-8"), "concurrent user edit")
            self.assertFalse(created.exists())

    def test_compile_fix_does_not_overwrite_external_edit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            target = root / "tools" / "example.py"
            target.parent.mkdir()
            target.write_bytes(b"before\r\n")
            task = {"id": "T", "title": "test", "deliverables": ["tools/example.py"]}
            args = SimpleNamespace(dry_run=False, max_fixes=1, no_review=True)
            payload = json.dumps({"files": [{"path": "tools/example.py", "content": "pipeline edit"}]})
            compile_calls = 0
            def compile_project():
                nonlocal compile_calls
                compile_calls += 1
                target.write_bytes(b"external edit\r\n")
                return False, "compile error"
            with patch.object(pipeline, "PROJECT", root), \
                 patch.object(pipeline, "build_implement_prompt", return_value="prompt"), \
                 patch.object(pipeline, "build_fix_prompt", return_value="fix"), \
                 patch.object(pipeline, "generate", side_effect=[payload, payload]) as generate, \
                 patch.object(pipeline, "compile_project", side_effect=compile_project):
                result = pipeline.run_task(task, args, "", root)
            self.assertEqual(result, "failed")
            self.assertEqual(compile_calls, 1)
            self.assertEqual(generate.call_count, 2)
            self.assertEqual(target.read_bytes(), b"external edit\r\n")
            status = json.loads((root / "T" / "status.json").read_text(encoding="utf-8"))
            self.assertEqual(status["reason"], "rollback-conflict")
            self.assertIn("example.py", status["detail"])

    def test_first_apply_preserves_edit_made_during_generation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            target = root / "tools" / "example.py"
            target.parent.mkdir()
            target.write_bytes(b"before\r\n")
            task = {"id": "T", "title": "test", "deliverables": ["tools/example.py"]}
            args = SimpleNamespace(dry_run=False, max_fixes=0, no_review=True)
            payload = json.dumps({"files": [{"path": "tools/example.py", "content": "generated"}]})
            def generate(*_args, **_kwargs):
                target.write_bytes(b"human edit during generation\r\n")
                return payload
            with patch.object(pipeline, "PROJECT", root), \
                 patch.object(pipeline, "build_implement_prompt", return_value="prompt"), \
                 patch.object(pipeline, "generate", side_effect=generate):
                result = pipeline.run_task(task, args, "", root)
            self.assertEqual(result, "failed")
            self.assertEqual(target.read_bytes(), b"human edit during generation\r\n")
            status = json.loads((root / "T" / "status.json").read_text(encoding="utf-8"))
            self.assertEqual(status["reason"], "apply-conflict")

    def test_first_apply_rejects_path_created_during_generation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            target = root / "tools" / "new.py"
            target.parent.mkdir()
            task = {"id": "T", "title": "test", "deliverables": ["tools"]}
            args = SimpleNamespace(dry_run=False, max_fixes=0, no_review=True)
            payload = json.dumps({"files": [{"path": "tools/new.py", "content": "generated"}]})
            def generate(*_args, **_kwargs):
                target.write_bytes(b"human-created file")
                return payload
            with patch.object(pipeline, "PROJECT", root), \
                 patch.object(pipeline, "build_implement_prompt", return_value="prompt"), \
                 patch.object(pipeline, "generate", side_effect=generate):
                result = pipeline.run_task(task, args, "", root)
            self.assertEqual(result, "failed")
            self.assertEqual(target.read_bytes(), b"human-created file")
            status = json.loads((root / "T" / "status.json").read_text(encoding="utf-8"))
            self.assertEqual(status["reason"], "apply-conflict")

    def test_reapply_rejects_edit_after_rollback(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            target = root / "tools" / "example.py"
            target.parent.mkdir()
            target.write_bytes(b"before")
            task = {"id": "T", "title": "test", "deliverables": ["tools/example.py"]}
            args = SimpleNamespace(dry_run=False, max_fixes=1, no_review=True)
            payload = json.dumps({"files": [{"path": "tools/example.py", "content": "generated"}]})
            generate_calls = 0
            def generate(*_args, **_kwargs):
                nonlocal generate_calls
                generate_calls += 1
                return payload
            def revert_then_edit(backups):
                conflicts = real_revert(backups)
                if generate_calls > 1:
                    target.write_bytes(b"external edit after rollback")
                return conflicts
            compile_calls = 0
            def compile_project():
                nonlocal compile_calls
                compile_calls += 1
                return (compile_calls > 1, "compile error")
            real_revert = pipeline.revert
            with patch.object(pipeline, "PROJECT", root), \
                 patch.object(pipeline, "build_implement_prompt", return_value="prompt"), \
                 patch.object(pipeline, "build_fix_prompt", return_value="fix"), \
                 patch.object(pipeline, "generate", side_effect=generate), \
                 patch.object(pipeline, "compile_project", side_effect=compile_project), \
                 patch.object(pipeline, "revert", side_effect=revert_then_edit):
                result = pipeline.run_task(task, args, "", root)
            self.assertEqual(result, "failed")
            self.assertEqual(target.read_bytes(), b"external edit after rollback")
            status = json.loads((root / "T" / "status.json").read_text(encoding="utf-8"))
            self.assertEqual(status["reason"], "apply-conflict")

    def test_rollback_restores_preexisting_file_byte_exactly(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            target = root / "tools" / "example.py"
            target.parent.mkdir()
            original = b"first line\r\ninvalid:\xff\r\n"
            target.write_bytes(original)
            with patch.object(pipeline, "PROJECT", root):
                backups = []
                pipeline.apply_files([{"path": "tools/example.py", "content": "replacement"}], backups)
                self.assertEqual(pipeline.revert(backups), [])
            self.assertEqual(target.read_bytes(), original)

    def test_keyboard_interrupt_restores_unchanged_pipeline_write(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            target = root / "tools" / "example.py"
            target.parent.mkdir()
            target.write_text("before", encoding="utf-8")
            task = {"id": "T", "title": "test", "deliverables": ["tools/example.py"]}
            args = SimpleNamespace(dry_run=False, max_fixes=0, no_review=True)
            payload = json.dumps({"files": [{"path": "tools/example.py", "content": "pipeline edit"}]})
            def interrupt_compile():
                raise KeyboardInterrupt()
            with patch.object(pipeline, "PROJECT", root), \
                 patch.object(pipeline, "build_implement_prompt", return_value="prompt"), \
                 patch.object(pipeline, "generate", return_value=payload), \
                 patch.object(pipeline, "compile_project", side_effect=interrupt_compile):
                with self.assertRaises(KeyboardInterrupt):
                    pipeline.run_task(task, args, "", root)
            self.assertEqual(target.read_text(encoding="utf-8"), "before")


if __name__ == "__main__":
    unittest.main()

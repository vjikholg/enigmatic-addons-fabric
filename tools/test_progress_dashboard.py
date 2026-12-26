import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import progress_dashboard as dashboard


class DashboardTest(unittest.TestCase):
    def test_terminal_status_hides_stale_live_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp) / "run"
            for status in ("done", "failed", "escalation", "running"):
                task = run / status
                task.mkdir(parents=True)
                (task / "current.json").write_text(
                    json.dumps({"phase": "fixing", "model": "qwen", "live_file": "live.txt"}),
                    encoding="utf-8",
                )
                (task / "live.txt").write_text("output", encoding="utf-8")
                (task / "status.json").write_text(
                    json.dumps({"status": status, "reason": "compile", "detail": "fixes exhausted"}),
                    encoding="utf-8",
                )
            with patch.object(dashboard, "RUNS_DIR", Path(tmp)):
                tasks = {t["id"]: t for t in dashboard.latest_run_state()["tasks"]}
            for status in ("done", "failed", "escalation"):
                self.assertIsNone(tasks[status]["live"])
            self.assertEqual(tasks["running"]["live"]["phase"], "fixing")
            self.assertEqual(tasks["escalation"]["stage"], "escalation — waiting for Luna")
            self.assertEqual(tasks["escalation"]["failure_detail"], "fixes exhausted")

    def test_backlog_counts_and_handoff_details(self):
        with tempfile.TemporaryDirectory() as tmp:
            tasks_file = Path(tmp) / "tasks.json"
            tasks_file.write_text(json.dumps({"tasks": [
                {"id": "one", "title": "One", "status": "escalation",
                 "failure_reason": "compile", "failure_detail": "two fixes failed"},
            ]}), encoding="utf-8")
            with patch.object(dashboard, "TASKS_FILE", tasks_file), \
                 patch.object(dashboard, "ollama_ps", return_value={}), \
                 patch.object(dashboard, "pipeline_status", return_value={}), \
                 patch.object(dashboard, "latest_run_state", return_value={}):
                tasks = dashboard.collect_state()["tasks"]
            self.assertEqual(tasks["counts"]["escalation"], 1)
            self.assertEqual(tasks["items"][0]["failure_detail"], "two fixes failed")
        self.assertIn("escalation — waiting for Luna", dashboard.PAGE)
        self.assertIn("t.status === 'failed' || t.status === 'escalation'", dashboard.PAGE)


if __name__ == "__main__":
    unittest.main()

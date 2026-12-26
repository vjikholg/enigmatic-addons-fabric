import json
import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from tools.llm_pipeline import (
    summarize_compile_failure,
    write_task_artifact_status,
)
from tools.progress_dashboard import task_stage


def main():
    output = (
        "> Task :compileJava FAILED\n"
        "src/main/java/demo/First.java:12: error: cannot find symbol\n"
        "src/main/java/demo/Second.java:24: error: method does not override\n"
    )
    summary = summarize_compile_failure(output)
    assert "First.java:12: error: cannot find symbol" in summary
    assert "Second.java:24: error: method does not override" in summary

    with tempfile.TemporaryDirectory() as temporary:
        task_dir = pathlib.Path(temporary)
        write_task_artifact_status(task_dir, "failed", "compile-gate", summary)
        status = json.loads((task_dir / "status.json").read_text(encoding="utf-8"))
        assert status["reason"] == "compile-gate"
        assert "First.java" in status["detail"]
        assert task_stage(task_dir) == "failed (compile-gate): " + summary

    with tempfile.TemporaryDirectory() as temporary:
        task_dir = pathlib.Path(temporary)
        write_task_artifact_status(
            task_dir, "failed", "no-payload", "Model response had no file payload."
        )
        assert "no-payload" in task_stage(task_dir)
        assert "no file payload" in task_stage(task_dir)

    print("PASS: failure category and concise compiler/model reason reach the dashboard stage")


if __name__ == "__main__":
    main()

from pathlib import Path
import subprocess
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
TEST_DIR = Path(__file__).resolve().parent
TEST_SCRIPTS = (
    "test_learner.py",
    "test_sessions.py",
    "test_attendance.py",
    "test_attendance_service.py",
    "test_learner_history.py",
    "test_followups.py",
    "test_followup_service.py",
    "test_reports.py",
    "test_attendance_import_real_db.py",
    "test_attendance_import_followup.py",
    "test_attendance_workflow.py",
    "test_attendance_export.py",
    "test_dashboard_service.py",
)


def main() -> int:
    """Runs this script or test module.

    Args:
        None.

    Returns:
        int: None; performs the requested operation or assertions.
    """
    for index, script_name in enumerate(TEST_SCRIPTS, start=1):
        script_path = TEST_DIR / script_name
        print(f"\n[{index}/{len(TEST_SCRIPTS)}] Running {script_name}", flush=True)
        result = subprocess.run(
            [sys.executable, str(script_path)],
            cwd=PROJECT_ROOT,
            check=False,
        )
        if result.returncode != 0:
            print(f"{script_name} exited with code {result.returncode}.")
            return result.returncode

    print("\nAll project test scripts finished.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
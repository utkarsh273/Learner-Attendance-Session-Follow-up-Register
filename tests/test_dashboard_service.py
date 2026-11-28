from collections import Counter
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
sys.path.insert(0, str(SRC_DIR))

from attendance_register.repositories.attendance_repository import list_attendance
from attendance_register.repositories.batch_repository import list_batches
from attendance_register.repositories.learner_repository import list_learners
from attendance_register.services.dashboard_service import get_dashboard_summary


def test_dashboard_summary_matches_database() -> None:
    """Checks dashboard counts against records in the database.

    Args:
        None.

    Returns:
        None: None; performs the requested operation or assertions.
    """
    learners = list_learners()
    batches = list_batches()
    attendance = list_attendance()
    summary = get_dashboard_summary()

    learner_status_counts = Counter(learner[-1] for learner in learners)
    batch_status_counts = Counter(batch[-1] for batch in batches)
    attendance_status_counts = Counter(record[-1] for record in attendance)

    assert summary["learners"] == {
        "total": len(learners),
        "active": learner_status_counts["Active"],
        "on_hold": learner_status_counts["On Hold"],
        "withdrawn": learner_status_counts["Withdrawn"],
        "completed": learner_status_counts["Completed"],
    }
    assert summary["batches"] == {
        "total": len(batches),
        "active": batch_status_counts["Active"],
        "on_hold": batch_status_counts["On Hold"],
        "completed": batch_status_counts["Completed"],
    }
    assert summary["attendance"] == {
        "total": len(attendance),
        "present": attendance_status_counts["Present"],
        "absent": attendance_status_counts["Absent"],
        "late": attendance_status_counts["Late"],
        "excused": attendance_status_counts["Excused"],
    }


def main() -> None:
    """Runs this script or test module.

    Args:
        None.

    Returns:
        None: None; performs the requested operation or assertions.
    """
    test_dashboard_summary_matches_database()
    print("Dashboard summary checks passed.")


if __name__ == "__main__":
    main()
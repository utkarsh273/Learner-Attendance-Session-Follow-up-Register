from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
sys.path.insert(0, str(SRC_DIR))

from attendance_register.repositories.batch_repository import list_batches
from attendance_register.repositories.learner_repository import list_learners
from attendance_register.services.attendance_service import (
    calculate_batch_attendance_summary,
    calculate_learner_attendance,
)


def test_batch_attendance_summary() -> None:
    """Checks the batch attendance summary against stored attendance.

    Args:
        None.

    Returns:
        None: None; performs the requested operation or assertions.
    """
    batches = list_batches()
    if not batches:
        print("No batches found. Create a batch first.")
        return

    print("\nBatches:")
    for batch in batches:
        print(f"ID {batch[0]}: {batch[1]} ({batch[4]})")

    try:
        batch_id = int(input("Enter batch ID for summary: ").strip())
        summary = calculate_batch_attendance_summary(batch_id)
    except ValueError as error:
        print(error)
        return

    percentage = summary["attendance_percentage"]
    percentage_display = "N/A" if percentage is None else f"{percentage:.2f}%"

    print("\nBatch attendance summary:")
    print(f"Batch ID: {summary['batch_id']}")
    print(f"Learner count: {summary['learner_count']}")
    print(f"Total Applicable sessions: {summary['total_applicable_sessions']}")
    print(f"Total Attended sessions: {summary['total_attended_sessions']}")
    print(f"Attendance percentage: {percentage_display}")


def main() -> None:
    """Runs this script or test module.

    Args:
        None.

    Returns:
        None: None; performs the requested operation or assertions.
    """
    learners = list_learners()
    if not learners:
        print("No learners found. Register a learner first.")
    else:
        print("Learners:")
        for learner in learners:
            print(f"ID {learner[0]}: {learner[1]} ({learner[6]})")

        try:
            learner_id = int(input("Enter learner ID: ").strip())
            summary = calculate_learner_attendance(learner_id)
        except ValueError as error:
            print(error)
        else:
            percentage = summary["attendance_percentage"]
            percentage_display = "N/A" if percentage is None else f"{percentage:.2f}%"

            print("\nLearner attendance summary:")
            print(f"Learner ID: {summary['learner_id']}")
            print(f"Applicable sessions: {summary['applicable_sessions']}")
            print(f"Attended sessions: {summary['attended_sessions']}")
            print(f"Attendance percentage: {percentage_display}")
            print(f"Current absence streak: {summary['current_absence_streak']}")

    test_batch_attendance_summary()


if __name__ == "__main__":
    main()

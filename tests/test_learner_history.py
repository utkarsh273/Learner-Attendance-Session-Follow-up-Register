from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
sys.path.insert(0, str(SRC_DIR))

from attendance_register.repositories.attendance_repository import (
    list_learner_attendance_history,
)
from attendance_register.repositories.learner_repository import (
    list_learners,
    search_learner,
)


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
        return

    print("Learners:")
    for learner in learners:
        print(f"ID {learner[0]}: {learner[1]} ({learner[6]})")

    try:
        learner_id = int(input("Enter learner ID: ").strip())
    except ValueError:
        print("Learner ID must be a number.")
        return

    learner = search_learner(learner_id)
    if learner is None:
        print(f"Learner ID {learner_id} does not exist.")
        return

    try:
        history = list_learner_attendance_history(learner_id)
    except ValueError as error:
        print(error)
        return

    if not history:
        print(f"No attendance history found for {learner[1]}.")
        return

    print(f"\nAttendance history for {learner[1]} (ID {learner_id}):")
    for record in history:
        print(
            f"Session ID: {record[0]}, date: {record[1]}, "
            f"time: {record[2]}, topic: {record[3]}, "
            f"status: {record[4]}"
        )


if __name__ == "__main__":
    main()

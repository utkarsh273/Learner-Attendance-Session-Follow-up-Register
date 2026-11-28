from datetime import datetime
from pathlib import Path
import sqlite3
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
sys.path.insert(0, str(SRC_DIR))

from attendance_register.repositories.followup_repository import (
    create_followup,
    list_followups_by_batch,
    list_pending_followups,
    search_followup,
)
from attendance_register.repositories.learner_repository import list_learners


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
        print(learner)

    try:
        learner_id = int(input("Learner ID: ").strip())
    except ValueError:
        print("Learner ID must be a number.")
        return

    learner = next((row for row in learners if row[0] == learner_id), None)
    if learner is None:
        print(f"Learner ID {learner_id} does not exist.")
        return

    batch_id = learner[4]
    if batch_id is None:
        print("This learner is not assigned to a batch.")
        return

    try:
        absence_count = int(input("Consecutive absence count: ").strip())
    except ValueError:
        print("Absence count must be a number.")
        return

    last_status = input("Last attendance status (default Absent): ").strip() or "Absent"
    last_date_input = input("Last attendance date (DD-MM-YYYY, optional): ").strip()
    followup_date_input = input("Follow-up date (DD-MM-YYYY): ").strip()
    notes = input("Follow-up notes (optional): ").strip() or None

    try:
        last_attendance_date = (
            datetime.strptime(last_date_input, "%d-%m-%Y").strftime("%Y-%m-%d")
            if last_date_input
            else None
        )
        followup_date = datetime.strptime(
            followup_date_input, "%d-%m-%Y"
        ).strftime("%Y-%m-%d")

        followup_id = create_followup(
            learner_id=learner_id,
            batch_id=batch_id,
            absence_count=absence_count,
            last_attendance_status=last_status,
            last_attendance_date=last_attendance_date,
            followup_date=followup_date,
            followup_notes=notes,
        )
    except sqlite3.IntegrityError as error:
        print(f"Database constraint error: {error}")
        return
    except ValueError as error:
        print(error)
        return

    print(f"\nFollow-up created (ID {followup_id}):")
    print(search_followup(followup_id))

    print("\nFollow-ups for this batch:")
    for followup in list_followups_by_batch(batch_id):
        print(followup)

    print("\nPending follow-ups:")
    for followup in list_pending_followups():
        print(followup)


if __name__ == "__main__":
    main()

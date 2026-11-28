from pathlib import Path
import sqlite3
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
sys.path.insert(0, str(SRC_DIR))

from attendance_register.repositories.learner_repository import list_learners
from attendance_register.services.followup_service import check_and_create_followup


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
        learner_id = int(input("Learner ID to check: ").strip())
    except ValueError:
        print("Learner ID must be a number.")
        return

    if not any(learner[0] == learner_id for learner in learners):
        print(f"Learner ID {learner_id} does not exist.")
        return

    try:
        followup_id = check_and_create_followup(learner_id)
    except sqlite3.IntegrityError as error:
        print(f"Database constraint error: {error}")
        return
    except ValueError as error:
        print(error)
        return

    if followup_id is None:
        print("No new follow-up created (threshold not reached or an open follow-up exists).")
    else:
        print(f"Follow-up created (ID {followup_id}).")


if __name__ == "__main__":
    main()
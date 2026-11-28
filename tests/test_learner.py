from datetime import datetime
from pathlib import Path
import sqlite3
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
sys.path.insert(0, str(SRC_DIR))

from attendance_register.repositories.learner_repository import (
    assign_learner_to_batch,
    list_learners,
    register_learner,
    search_learner,
)
from attendance_register.repositories.batch_repository import (
    create_batch,
    list_batches,
    search_batch,
)


def main() -> None:
    """Runs this script or test module.

    Args:
        None.

    Returns:
        None: None; performs the requested operation or assertions.
    """
    name = input("Learner name: ").strip()
    if not name:
        print("Name cannot be empty.")
        return

    batch_name = input("Batch name: ").strip()
    email_address = input("Email address: ").strip()
    mobile_number = input("Contact: ").strip()
    if not batch_name:
        print("Batch cannot be empty.")
        return

    batch_timing = input("Batch timing: ").strip()
    date_input = input("Enter start date (DD-MM-YYYY): ").strip()

    try:
        start_date = datetime.strptime(date_input, "%d-%m-%Y").strftime("%Y-%m-%d")
        learner_id = register_learner(
            name,
            email=email_address or None,
            contact=mobile_number or None,
        )

        print("\nLearners before batch assignment:")
        for learner in list_learners():
            print(learner)

        batch_id = create_batch(batch_name, batch_timing, start_date)
        print("\nBatches:")
        for batch in list_batches():
            print(batch)
        print(f"\nBatch lookup (ID {batch_id}):")
        print(search_batch(batch_id))

        assign_learner_to_batch(learner_id, batch_id)

        print("\nLearners after batch assignment:")
        for learner in list_learners():
            print(learner)
        print(f"\nLearner lookup (ID {learner_id}):")
        print(search_learner(learner_id))
    except sqlite3.IntegrityError as error:
        print(f"Database constraint error: {error}")
    except ValueError as error:
        print(error)


if __name__ == "__main__":
    main()

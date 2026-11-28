from datetime import datetime
from pathlib import Path
import sqlite3
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
sys.path.insert(0, str(SRC_DIR))

from attendance_register.repositories.batch_repository import list_batches
from attendance_register.repositories.sessions_repository import (
    create_session,
    list_sessions_by_batch,
    list_sessions_by_date,
    search_session,
    update_session_status,
)


def main() -> None:
    """Runs this script or test module.

    Args:
        None.

    Returns:
        None: None; performs the requested operation or assertions.
    """
    batches = list_batches()
    if not batches:
        print("No batches found. Create a learner and batch first.")
        return

    print("Batches:")
    for batch in batches:
        print(batch)

    try:
        batch_id = int(input("Enter an Active Batch ID: ").strip())
    except ValueError:
        print("Batch ID must be a number.")
        return

    topic = input("Session topic: ").strip()
    if not topic:
        print("Session topic cannot be empty.")
        return

    timing = input("Session timing: ").strip()
    if not timing:
        print("Session timing cannot be empty.")
        return

    trainer_name = input("Trainer name (optional): ").strip() or None
    date_input = input("Session date (DD-MM-YYYY): ").strip()
    status = input("Session status (Active/On Hold/Completed): ").strip() or "Active"

    try:
        session_date = datetime.strptime(date_input, "%d-%m-%Y").strftime("%Y-%m-%d")
        session_id = create_session(
            batch_id=batch_id,
            session_date=session_date,
            session_topic=topic,
            session_timing=timing,
            trainer_name=trainer_name,
        )
        update_session_status(session_id, status)
    except sqlite3.IntegrityError as error:
        if "UNIQUE constraint failed" in str(error):
            print("A session already exists for this batch, date, and time.")
        else:
            print(f"Database constraint error: {error}")
        return
    except ValueError as error:
        print(error)
        return

    print(f"\nCreated session (ID {session_id}):")
    print(search_session(session_id))

    print("\nSessions in this batch:")
    for session in list_sessions_by_batch(batch_id):
        print(session)

    print("\nSessions on this date:")
    for session in list_sessions_by_date(session_date):
        print(session)


if __name__ == "__main__":
    main()

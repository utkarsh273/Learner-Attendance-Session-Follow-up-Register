from pathlib import Path
import sqlite3
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
sys.path.insert(0, str(SRC_DIR))

from attendance_register.repositories.attendance_repository import (
    list_attendance_by_session,
    record_attendance,
    search_attendance,
)
from attendance_register.repositories.learner_repository import list_learners
from attendance_register.repositories.sessions_repository import list_sessions


def main() -> None:
    """Runs this script or test module.

    Args:
        None.

    Returns:
        None: None; performs the requested operation or assertions.
    """
    learners = list_learners()
    sessions = list_sessions()

    if not learners:
        print("No learners found. Register a learner first.")
        return
    if not sessions:
        print("No sessions found. Create a session first.")
        return

    print("Learners:")
    for learner in learners:
        print(learner)

    print("\nSessions:")
    for session in sessions:
        print(session)

    try:
        learner_id = int(input("Learner ID: ").strip())
        session_id = int(input("Session ID: ").strip())
    except ValueError:
        print("Learner ID and Session ID must be numbers.")
        return

    status = input("Attendance status (Present/Absent/Late/Excused): ").strip()

    try:
        attendance_id = record_attendance(learner_id, session_id, status)
    except sqlite3.IntegrityError as error:
        print(f"Database constraint error: {error}")
        return
    except ValueError as error:
        print(error)
        return

    print(f"\nAttendance recorded (ID {attendance_id}):")
    print(search_attendance(attendance_id))

    print("\nAttendance for this session:")
    for record in list_attendance_by_session(session_id):
        print(record)


if __name__ == "__main__":
    main()

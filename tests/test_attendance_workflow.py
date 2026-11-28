from datetime import date, timedelta
from pathlib import Path
import sqlite3
import sys
import uuid

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
sys.path.insert(0, str(SRC_DIR))

from attendance_register.repositories.attendance_repository import record_attendance
from attendance_register.repositories.batch_repository import create_batch
from attendance_register.repositories.learner_repository import register_learner
from attendance_register.repositories.sessions_repository import (
    create_session,
    update_session_status,
)
from attendance_register.services.attendance_workflow_service import (
    record_attendance_with_followup,
)

DB_PATH = PROJECT_ROOT / "data" / "attendance_register.db"


def cleanup_test_records(batch_id, learner_id, session_ids) -> None:
    """Removes the test learner, sessions, and batch records created by the test.

    Args:
        batch_id (Any): Value for batch id.
        learner_id (Any): Value for learner id.
        session_ids (Any): Value for session ids.

    Returns:
        None: None; performs the requested operation or assertions.
    """
    connection = sqlite3.connect(DB_PATH)
    try:
        connection.execute("PRAGMA foreign_keys = ON")
        if learner_id is not None:
            connection.execute("DELETE FROM followups WHERE learner_id = ?", (learner_id,))
            connection.execute("DELETE FROM attendance WHERE learner_id = ?", (learner_id,))
        for session_id in session_ids:
            connection.execute("DELETE FROM sessions WHERE session_id = ?", (session_id,))
        if learner_id is not None:
            connection.execute("DELETE FROM learners WHERE learner_id = ?", (learner_id,))
        if batch_id is not None:
            connection.execute("DELETE FROM batches WHERE batch_id = ?", (batch_id,))
        connection.commit()
    finally:
        connection.close()


def test_fourth_absence_records_attendance_and_creates_followup() -> None:
    """Checks attendance recording and follow-up creation at the absence threshold.

    Args:
        None.

    Returns:
        None: None; performs the requested operation or assertions.
    """
    if not DB_PATH.exists():
        raise FileNotFoundError(f"Project database not found: {DB_PATH}")

    marker = f"ATTENDANCE_WORKFLOW_TEST_{uuid.uuid4().hex}"
    batch_id = learner_id = None
    session_ids = []

    try:
        batch_id = create_batch(marker, "09:00", date.today().isoformat())
        learner_id = register_learner(
            "Attendance workflow test learner",
            batch_id,
            email=f"{marker}@example.invalid",
        )

        first_date = date.today() - timedelta(days=3)
        for offset in range(4):
            session_date = (first_date + timedelta(days=offset)).isoformat()
            session_id = create_session(batch_id, session_date, marker, "09:00")
            session_ids.append(session_id)
            update_session_status(session_id, "Completed")

            if offset < 3:
                # Set up the first three absences so the workflow tests the fourth-absence trigger.
                record_attendance(learner_id, session_id, "Absent")

        attendance_id, followup_id = record_attendance_with_followup(
            learner_id,
            session_ids[3],
            "Absent",
        )

        assert attendance_id is not None
        assert followup_id is not None
        print(
            "Fourth absence recorded and follow-up created: "
            f"attendance ID {attendance_id}, follow-up ID {followup_id}."
        )
    finally:
        cleanup_test_records(batch_id, learner_id, session_ids)


def main() -> None:
    """Runs this script or test module.

    Args:
        None.

    Returns:
        None: None; performs the requested operation or assertions.
    """
    test_fourth_absence_records_attendance_and_creates_followup()
    print("Manual attendance workflow check passed.")


if __name__ == "__main__":
    main()
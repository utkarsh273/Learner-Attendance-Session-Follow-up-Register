from datetime import date, timedelta
from pathlib import Path
import sqlite3
import sys
import tempfile
import uuid

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
sys.path.insert(0, str(SRC_DIR))

from attendance_register.repositories.batch_repository import create_batch
from attendance_register.repositories.learner_repository import register_learner
from attendance_register.repositories.sessions_repository import (
    create_session,
    update_session_status,
)
from attendance_register.services.attendance_workflow_service import (
    import_attendance_with_followup,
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


def test_csv_import_triggers_followup_and_skips_aborted_import() -> None:
    """Checks follow-up creation after a successful import and no follow-up after an aborted import.

    Args:
        None.

    Returns:
        None: None; performs the requested operation or assertions.
    """
    if not DB_PATH.exists():
        raise FileNotFoundError(f"Project database not found: {DB_PATH}")

    marker = f"IMPORT_FOLLOWUP_TEST_{uuid.uuid4().hex}"
    batch_id = learner_id = None
    session_ids = []

    try:
        batch_id = create_batch(marker, "09:00", date.today().isoformat())
        learner_id = register_learner(
            "Import follow-up test learner",
            batch_id,
            email=f"{marker}@example.invalid",
        )

        first_date = date.today() - timedelta(days=4)
        for offset in range(4):
            session_date = (first_date + timedelta(days=offset)).isoformat()
            session_id = create_session(batch_id, session_date, marker, "09:00")
            session_ids.append(session_id)
            update_session_status(session_id, "Completed")

        with tempfile.TemporaryDirectory() as temp_dir:
            csv_path = Path(temp_dir) / "attendance.csv"
            csv_rows = [
                "learner_id,session_id,attendance_status",
                *[f"{learner_id},{session_id},Absent" for session_id in session_ids],
            ]
            csv_path.write_text("\n".join(csv_rows) + "\n", encoding="utf-8")

            report = import_attendance_with_followup(str(csv_path))
            assert report["import_aborted"] is False, report
            assert report["imported_rows"] == 4, report
            assert report["imported_learner_ids"] == [learner_id], report
            assert report["followups_created"][0]["learner_id"] == learner_id

            csv_path.write_text(
                "learner_id,session_id,attendance_status\n"
                f"{learner_id},{session_ids[0]},Invalid\n",
                encoding="utf-8",
            )
            aborted_report = import_attendance_with_followup(str(csv_path))
            assert aborted_report["import_aborted"] is True, aborted_report
            assert aborted_report["imported_rows"] == 0, aborted_report
            assert aborted_report["followups_created"] == [], aborted_report
    finally:
        cleanup_test_records(batch_id, learner_id, session_ids)


def main() -> None:
    """Runs this script or test module.

    Args:
        None.

    Returns:
        None: None; performs the requested operation or assertions.
    """
    test_csv_import_triggers_followup_and_skips_aborted_import()
    print("Attendance import follow-up workflow checks passed.")


if __name__ == "__main__":
    main()
from datetime import datetime, timezone
from pathlib import Path
import sqlite3
import sys
import tempfile

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
sys.path.insert(0, str(SRC_DIR))

from attendance_register.services.attendance_import_service import import_attendance_csv

DB_PATH = PROJECT_ROOT / "data" / "attendance_register.db"


def test_import_and_duplicate_against_original_database() -> None:
    """Checks import and duplicate prevention against the project database.

    Args:
        None.

    Returns:
        None: None; performs the requested operation or assertions.
    """
    if not DB_PATH.exists():
        raise FileNotFoundError(f"Project database not found: {DB_PATH}")

    token = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S%f")
    test_marker = f"CSV_IMPORT_TEST_{token}"
    batch_id = learner_id = None
    session_ids: list[int] = []

    connection = sqlite3.connect(DB_PATH)
    try:
        connection.execute("PRAGMA foreign_keys = ON")
        cursor = connection.cursor()
        cursor.execute(
            "INSERT INTO batches (batch_name, batch_timing, start_date) "
            "VALUES (?, ?, ?)",
            (test_marker, "Test timing", "2099-12-01"),
        )
        batch_id = cursor.lastrowid
        cursor.execute(
            "INSERT INTO learners (name, email, contact, batch_id) "
            "VALUES (?, ?, ?, ?)",
            ("CSV import test learner", f"{test_marker}@example.invalid", None, batch_id),
        )
        learner_id = cursor.lastrowid

        for day in (2, 3):
            cursor.execute(
                "INSERT INTO sessions "
                "(batch_id, session_timing, session_start_date, session_topic) "
                "VALUES (?, ?, ?, ?)",
                (batch_id, "09:00", f"2099-12-{day:02d}", test_marker),
            )
            session_ids.append(cursor.lastrowid)
        connection.commit()
    finally:
        connection.close()

    try:
        with tempfile.TemporaryDirectory() as temp_dir:
            csv_path = Path(temp_dir) / "attendance.csv"
            csv_path.write_text(
                "learner_id,session_id,attendance_status\n"
                f"{learner_id},{session_ids[0]},Present\n",
                encoding="utf-8",
            )

            first_report = import_attendance_csv(str(csv_path))
            assert first_report["valid_rows"] == 1, first_report
            assert first_report["imported_rows"] == 1, first_report
            assert first_report["import_aborted"] is False, first_report

            csv_path.write_text(
                "learner_id,session_id,attendance_status\n"
                f"{learner_id},{session_ids[1]},Absent\n"
                f"{learner_id},{session_ids[0]},Absent\n",
                encoding="utf-8",
            )
            duplicate_report = import_attendance_csv(str(csv_path))
            assert duplicate_report["imported_rows"] == 0, duplicate_report
            assert duplicate_report["import_aborted"] is True, duplicate_report

            connection = sqlite3.connect(DB_PATH)
            try:
                rows = connection.execute(
                    "SELECT session_id, attendance_status FROM attendance "
                    "WHERE learner_id = ? AND session_id IN (?, ?) "
                    "ORDER BY session_id",
                    (learner_id, *session_ids),
                ).fetchall()
            finally:
                connection.close()

            # The first import remains; the later import rolls back all its rows.
            assert rows == [(session_ids[0], "Present")], rows
    finally:
        cleanup = sqlite3.connect(DB_PATH)
        try:
            cleanup.execute("PRAGMA foreign_keys = ON")
            if learner_id is not None:
                for session_id in session_ids:
                    cleanup.execute(
                        "DELETE FROM attendance WHERE learner_id = ? AND session_id = ?",
                        (learner_id, session_id),
                    )
            if session_ids:
                placeholders = ",".join("?" for _ in session_ids)
                cleanup.execute(
                    f"DELETE FROM sessions WHERE session_id IN ({placeholders})",
                    session_ids,
                )
            if learner_id is not None:
                cleanup.execute("DELETE FROM learners WHERE learner_id = ?", (learner_id,))
            if batch_id is not None:
                cleanup.execute("DELETE FROM batches WHERE batch_id = ?", (batch_id,))
            cleanup.commit()
        finally:
            cleanup.close()


def main() -> None:
    """Runs this script or test module.

    Args:
        None.

    Returns:
        None: None; performs the requested operation or assertions.
    """
    test_import_and_duplicate_against_original_database()
    print("Original database attendance import checks passed.")


if __name__ == "__main__":
    main()
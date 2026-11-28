from pathlib import Path
import sqlite3
import sys
import tempfile

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
sys.path.insert(0, str(SRC_DIR))

from attendance_register.services import attendance_import_service as import_service
from attendance_register.models import Learner, Session


def _create_test_database(db_path: Path, existing_attendance: list[tuple]) -> None:
    """Creates the database schema and initial records needed by the test.

    Args:
        db_path (Path): Value for db path.
        existing_attendance (list[tuple]): Value for existing attendance.

    Returns:
        None: The value produced by the function.
    """
    connection = sqlite3.connect(db_path)
    try:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.executescript(
            """
            CREATE TABLE batches (
                batch_id INTEGER PRIMARY KEY
            );
            CREATE TABLE learners (
                learner_id INTEGER PRIMARY KEY,
                batch_id INTEGER NOT NULL,
                FOREIGN KEY (batch_id) REFERENCES batches(batch_id)
            );
            CREATE TABLE sessions (
                session_id INTEGER PRIMARY KEY,
                batch_id INTEGER NOT NULL,
                session_start_date TEXT NOT NULL,
                FOREIGN KEY (batch_id) REFERENCES batches(batch_id)
            );
            CREATE TABLE attendance (
                attendance_id INTEGER PRIMARY KEY AUTOINCREMENT,
                batch_id INTEGER NOT NULL,
                learner_id INTEGER NOT NULL,
                session_id INTEGER NOT NULL,
                attendance_date TEXT NOT NULL,
                attendance_status TEXT NOT NULL
                    CHECK (attendance_status IN ('Present', 'Absent', 'Late', 'Excused')),
                FOREIGN KEY (batch_id) REFERENCES batches(batch_id),
                FOREIGN KEY (learner_id) REFERENCES learners(learner_id),
                FOREIGN KEY (session_id) REFERENCES sessions(session_id),
                UNIQUE (learner_id, session_id)
            );
            """
        )
        connection.execute("INSERT INTO batches (batch_id) VALUES (1)")
        connection.execute(
            "INSERT INTO learners (learner_id, batch_id) VALUES (1, 1)"
        )
        connection.executemany(
            "INSERT INTO sessions (session_id, batch_id, session_start_date) "
            "VALUES (?, 1, ?)",
            [(10, "2026-11-26"), (11, "2026-11-27")],
        )
        connection.executemany(
            """
            INSERT INTO attendance (
                batch_id, learner_id, session_id, attendance_date, attendance_status
            ) VALUES (?, ?, ?, ?, ?)
            """,
            existing_attendance,
        )
        connection.commit()
    finally:
        connection.close()


def _run_import(csv_text: str, existing_attendance: list[tuple] | None = None):
    """Runs the CSV importer against a test database and returns its results.

    Args:
        csv_text (str): Value for csv text.
        existing_attendance (list[tuple] | None): Value for existing attendance.

    Returns:
        None: None; performs its operation directly.
    """
    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = Path(temp_dir) / "test_attendance.db"
        csv_path = Path(temp_dir) / "attendance.csv"
        csv_path.write_text(csv_text, encoding="utf-8")
        _create_test_database(db_path, existing_attendance or [])

        original_db_path = import_service.DB_PATH
        original_search_learner = import_service.search_learner
        original_search_session = import_service.search_session

        def search_test_learner(learner_id: int):
            """Looks up a learner record used by the test.

            Args:
                learner_id (int): Value for learner id.

            Returns:
                record or None: The matching database row or record, or None when no match exists.
            """
            if learner_id == 1:
                return Learner(
                    learner_id=1,
                    name="Test Learner",
                    email=None,
                    contact=None,
                    batch_id=1,
                    withdrawal_date=None,
                    learner_status="Active",
                )
            return None

        def search_test_session(session_id: int):
            """Looks up a session record used by the test.

            Args:
                session_id (int): Value for session id.

            Returns:
                record or None: The matching database row or record, or None when no match exists.
            """
            session_dates = {10: "2026-11-26", 11: "2026-11-27"}
            session_date = session_dates.get(session_id)
            if session_date is None:
                return None
            return Session(
                session_id=session_id,
                batch_id=1,
                session_timing="09:00",
                session_start_date=session_date,
                session_topic="Test Topic",
                trainer_name=None,
                session_status="Completed",
            )

        try:
            import_service.DB_PATH = db_path
            import_service.search_learner = search_test_learner
            import_service.search_session = search_test_session
            report = import_service.import_attendance_csv(str(csv_path))
            connection = sqlite3.connect(db_path)
            try:
                records = connection.execute(
                    "SELECT learner_id, session_id, attendance_status "
                    "FROM attendance ORDER BY session_id"
                ).fetchall()
            finally:
                connection.close()
            return report, records
        finally:
            import_service.DB_PATH = original_db_path
            import_service.search_learner = original_search_learner
            import_service.search_session = original_search_session


def test_valid_csv_imports_all_rows() -> None:
    """Checks that valid CSV rows are imported.

    Args:
        None.

    Returns:
        None: None; performs the requested operation or assertions.
    """
    report, records = _run_import(
        "learner_id,session_id,attendance_status\n"
        "1,10,Present\n"
        "1,11,Absent\n"
    )

    assert report["rows_checked"] == 2
    assert report["valid_rows"] == 2
    assert report["invalid_rows"] == 0
    assert report["imported_rows"] == 2
    assert report["import_aborted"] is False
    assert records == [(1, 10, "Present"), (1, 11, "Absent")]


def test_validation_error_aborts_the_whole_csv() -> None:
    """Checks that invalid CSV input prevents a partial import.

    Args:
        None.

    Returns:
        None: None; performs the requested operation or assertions.
    """
    report, records = _run_import(
        "learner_id,session_id,attendance_status\n"
        "1,10,Present\n"
        "1,11,P\n"
    )

    assert report["rows_checked"] == 2
    assert report["valid_rows"] == 1
    assert report["invalid_rows"] == 1
    assert report["imported_rows"] == 0
    assert report["import_aborted"] is True
    assert records == []


def test_database_duplicate_rolls_back_the_whole_csv() -> None:
    """Checks that a database duplicate rolls back the CSV import.

    Args:
        None.

    Returns:
        None: None; performs the requested operation or assertions.
    """
    existing = [(1, 1, 11, "2026-11-27", "Absent")]
    report, records = _run_import(
        "learner_id,session_id,attendance_status\n"
        "1,10,Present\n"
        "1,11,Present\n",
        existing_attendance=existing,
    )

    assert report["imported_rows"] == 0
    assert report["import_aborted"] is True
    assert len(report["errors"]) == 1
    assert report["errors"][0]["row_number"] == 3
    assert records == [(1, 11, "Absent")]


def main() -> None:
    """Runs this script or test module.

    Args:
        None.

    Returns:
        None: None; performs the requested operation or assertions.
    """
    test_valid_csv_imports_all_rows()
    test_validation_error_aborts_the_whole_csv()
    test_database_duplicate_rolls_back_the_whole_csv()
    print("All attendance import checks passed.")


if __name__ == "__main__":
    main()

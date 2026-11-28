from datetime import date, datetime
import sqlite3 as sq
from attendance_register.utils.database import create_repository_connection
from attendance_register.models import Attendance
from attendance_register.repositories.learner_repository import learner_was_in_batch_on_date
from attendance_register.utils.validators import (
    validate_attendance_status,
    validate_iso_date,
    validate_positive_integer,
)

conn = create_repository_connection()
cursor = conn.cursor()

ATTENDANCE_STATUS_VALUES = {"Absent", "Present", "Late", "Excused"}
ATTENDANCE_COLUMNS = (
    "attendance_id, batch_id, learner_id, session_id, "
    "attendance_date, attendance_status"
)


def _validate_attendance_status(status: str) -> str:
    """Validates attendance status and returns its normalized value.

    Args:
        status (str): Value for status.

    Returns:
        str: The validated and normalized input value.
    """
    return validate_attendance_status(status)


def _validate_attendance_date(att_date: str) -> str:
    """Validates attendance date and returns its normalized value.

    Args:
        att_date (str): Value for att date.

    Returns:
        str: The validated and normalized input value.
    """
    return validate_iso_date(att_date, "Attendance date")


def _require_attendance_update(attendance_id: int) -> None:
    """Checks that attendance update exists or is eligible; raises ValueError otherwise.

    Args:
        attendance_id (int): Value for attendance id.

    Returns:
        None: None when the required record or condition is valid; otherwise raises ValueError.
    """
    if cursor.rowcount == 0:
        raise ValueError(f"Attendance ID {attendance_id} does not exist.")


def record_attendance(learner_id: int, session_id: int, status: str) -> int:
    """Validates and records one learner attendance entry for a session.

    Args:
        learner_id (int): Value for learner id.
        session_id (int): Value for session id.
        status (str): Value for status.

    Returns:
        int: The generated ID of the created record.
    """
    learner_id = validate_positive_integer(learner_id, "Learner ID")
    session_id = validate_positive_integer(session_id, "Session ID")
    status = _validate_attendance_status(status)

    cursor.execute(
        "SELECT batch_id, session_start_date, attendance_finalized FROM sessions WHERE session_id = ?",
        (session_id,),
    )
    session = cursor.fetchone()
    if session is None:
        raise ValueError(f"Session ID {session_id} does not exist.")
    session_batch_id, attendance_date, attendance_finalized = session
    if attendance_finalized:
        raise ValueError("Attendance is finalized for this session.")
    attendance_date = _validate_attendance_date(attendance_date)

    cursor.execute(
        "SELECT learner_status, withdrawal_date FROM learners WHERE learner_id = ?",
        (learner_id,),
    )
    learner = cursor.fetchone()
    if learner is None:
        raise ValueError(f"Learner ID {learner_id} does not exist.")
    if not learner_was_in_batch_on_date(learner_id, session_batch_id, attendance_date):
        raise ValueError("Learner was not assigned to this session's batch on its date.")
    if learner[0] == "Withdrawn":
        if learner[1] is None:
            raise ValueError("Withdrawn learner has no withdrawal date.")
        if attendance_date >= learner[1]:
            raise ValueError("Attendance cannot be recorded on or after the learner's withdrawal date.")

    try:
        cursor.execute(
            """
            INSERT INTO attendance (
                batch_id, learner_id, session_id,
                attendance_date, attendance_status
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                session_batch_id,
                learner_id,
                session_id,
                attendance_date,
                status,
            ),
        )
        conn.commit()
    except sq.IntegrityError as exc:
        conn.rollback()
        if "UNIQUE constraint failed" in str(exc):
            raise ValueError(
                "Attendance has already been recorded for this learner and session."
            ) from exc
        raise

    return cursor.lastrowid


def update_attendance_status(attendance_id: int, status: str) -> None:
    """Updates attendance status data.

    Args:
        attendance_id (int): Value for attendance id.
        status (str): Value for status.

    Returns:
        None: None; performs the requested operation or assertions.
    """
    status = _validate_attendance_status(status)
    cursor.execute(
        """
        UPDATE attendance
        SET attendance_status = ?
        WHERE attendance_id = ?
          AND session_id IN (
              SELECT session_id FROM sessions WHERE attendance_finalized = 0
          )
        """,
        (status, attendance_id),
    )
    if cursor.rowcount == 0:
        cursor.execute(
            "SELECT s.attendance_finalized FROM attendance AS a "
            "JOIN sessions AS s ON s.session_id = a.session_id "
            "WHERE a.attendance_id = ?",
            (attendance_id,),
        )
        record = cursor.fetchone()
        if record is None:
            raise ValueError(f"Attendance ID {attendance_id} does not exist.")
        if record[0]:
            raise ValueError("Attendance is finalized. Reopen the session before editing.")
    conn.commit()


def delete_attendance_record(attendance_id: int) -> None:
    """Deletes one attendance row when its session is not finalized.

    Args:
        attendance_id (int): Attendance row to delete.

    Returns:
        None: Removes the row or raises ValueError if it cannot be deleted.
    """
    attendance_id = validate_positive_integer(attendance_id, "Attendance ID")
    cursor.execute(
        """
        SELECT s.attendance_finalized
        FROM attendance AS a
        JOIN sessions AS s ON s.session_id = a.session_id
        WHERE a.attendance_id = ?
        """,
        (attendance_id,),
    )
    record = cursor.fetchone()
    if record is None:
        raise ValueError(f"Attendance ID {attendance_id} does not exist.")
    if record[0]:
        raise ValueError("Attendance is finalized. Reopen the session before deleting.")

    try:
        cursor.execute("DELETE FROM attendance WHERE attendance_id = ?", (attendance_id,))
        if cursor.rowcount == 0:
            raise ValueError(f"Attendance ID {attendance_id} does not exist.")
        conn.commit()
    except sq.Error:
        conn.rollback()
        raise


def finalize_session_attendance(session_id: int) -> tuple[list[int], int]:
    """Adds absent rows for the missing roster entries and finalizes a completed session.

    Args:
        session_id (int): Session whose attendance is being finalized.

    Returns:
        tuple[list[int], int]: Eligible learner IDs and number of absent rows added.
    """
    cursor.execute(
        "SELECT batch_id, session_start_date, session_status, attendance_finalized "
        "FROM sessions WHERE session_id = ?",
        (session_id,),
    )
    session = cursor.fetchone()
    if session is None:
        raise ValueError(f"Session ID {session_id} does not exist.")
    batch_id, session_date, session_status, already_finalized = session
    if session_status != "Completed":
        raise ValueError("Only Completed sessions can have attendance finalized.")
    if already_finalized:
        raise ValueError("Attendance is already finalized for this session.")
    session_date = _validate_attendance_date(session_date)

    cursor.execute(
        """
        SELECT DISTINCT l.learner_id
        FROM learner_batch_allocations AS a
        JOIN learners AS l ON l.learner_id = a.learner_id
        WHERE a.batch_id = ?
          AND a.assigned_from <= ?
          AND (a.assigned_to IS NULL OR ? < a.assigned_to)
          AND (l.learner_status != 'Withdrawn'
               OR (l.withdrawal_date IS NOT NULL AND ? < l.withdrawal_date))
        ORDER BY l.learner_id
        """,
        (batch_id, session_date, session_date, session_date),
    )
    learner_ids = [row[0] for row in cursor.fetchall()]

    try:
        # Insert one missing attendance row for every learner allocated to this batch on the session date.
        cursor.execute(
            """
            INSERT INTO attendance (
                batch_id, learner_id, session_id, attendance_date, attendance_status
            )
            SELECT ?, l.learner_id, ?, ?, 'Absent'
            FROM learner_batch_allocations AS a
            JOIN learners AS l ON l.learner_id = a.learner_id
            WHERE a.batch_id = ?
              AND a.assigned_from <= ?
              AND (a.assigned_to IS NULL OR ? < a.assigned_to)
              AND (l.learner_status != 'Withdrawn'
                   OR (l.withdrawal_date IS NOT NULL AND ? < l.withdrawal_date))
              AND NOT EXISTS (
                  SELECT 1 FROM attendance AS existing
                  WHERE existing.learner_id = l.learner_id
                    AND existing.session_id = ?
              )
            """,
            (batch_id, session_id, session_date, batch_id, session_date,
             session_date, session_date, session_id),
        )
        inserted_absences = cursor.rowcount
        cursor.execute(
            "UPDATE sessions SET attendance_finalized = 1 WHERE session_id = ?",
            (session_id,),
        )
        conn.commit()
    except sq.Error:
        conn.rollback()
        raise
    return learner_ids, inserted_absences


def reopen_session_attendance(session_id: int) -> None:
    """Reopens finalized attendance so records can be corrected and finalized again.

    Args:
        session_id (int): Session whose attendance should be reopened.

    Returns:
        None: Clears the session's finalized flag.
    """
    cursor.execute(
        "UPDATE sessions SET attendance_finalized = 0 "
        "WHERE session_id = ? AND attendance_finalized = 1",
        (session_id,),
    )
    if cursor.rowcount == 0:
        cursor.execute("SELECT 1 FROM sessions WHERE session_id = ?", (session_id,))
        if cursor.fetchone() is None:
            raise ValueError(f"Session ID {session_id} does not exist.")
        raise ValueError("Attendance is not finalized for this session.")
    conn.commit()


def search_attendance(attendance_id: int) -> Attendance | None:
    """Searches for attendance data.

    Args:
        attendance_id (int): Value for attendance id.

    Returns:
        tuple | None: The matching database row or record, or None when no match exists.
    """
    cursor.execute(
        f"SELECT {ATTENDANCE_COLUMNS} FROM attendance WHERE attendance_id = ?",
        (attendance_id,),
    )
    row = cursor.fetchone()
    return Attendance.from_row(row) if row is not None else None

def search_attendance_by_learner_id(learner_id: int) -> Attendance | None:
    """Searches for attendance by learner id data.

    Args:
        learner_id (int): Value for learner id.

    Returns:
        tuple | None: The matching database row or record, or None when no match exists.
    """
    cursor.execute(
        f"SELECT {ATTENDANCE_COLUMNS} FROM attendance WHERE learner_id = ?",
        (learner_id,),
    )
    row = cursor.fetchone()
    return Attendance.from_row(row) if row is not None else None

def search_attendance_by_batch_id(batch_id: int) -> Attendance | None:
    """Searches for attendance by batch id data.

    Args:
        batch_id (int): Value for batch id.

    Returns:
        tuple | None: The matching database row or record, or None when no match exists.
    """
    cursor.execute(
        f"SELECT {ATTENDANCE_COLUMNS} FROM attendance WHERE batch_id = ?",
        (batch_id,),
    )
    row = cursor.fetchone()
    return Attendance.from_row(row) if row is not None else None

def search_attendance_by_session_id(session_id: int) -> Attendance | None:
    """Searches for attendance by session id data.

    Args:
        session_id (int): Value for session id.

    Returns:
        tuple | None: The matching database row or record, or None when no match exists.
    """
    cursor.execute(
        f"SELECT {ATTENDANCE_COLUMNS} FROM attendance WHERE session_id = ?",
        (session_id,),
    )
    row = cursor.fetchone()
    return Attendance.from_row(row) if row is not None else None

def list_attendance() -> list[Attendance]:
    """Returns attendance data.

    Args:
        None.

    Returns:
        list[tuple]: A list of matching rows; empty when there are no matches.
    """
    cursor.execute(
        f"SELECT {ATTENDANCE_COLUMNS} FROM attendance "
        "ORDER BY attendance_date, batch_id, learner_id, session_id"
    )
    return [Attendance.from_row(row) for row in cursor.fetchall()]


def list_attendance_by_session(session_id: int) -> list[Attendance]:
    """Returns attendance by session data.

    Args:
        session_id (int): Value for session id.

    Returns:
        list[tuple]: A list of matching rows; empty when there are no matches.
    """
    cursor.execute(
        f"SELECT {ATTENDANCE_COLUMNS} FROM attendance "
        "WHERE session_id = ? ORDER BY learner_id",
        (session_id,),
    )
    return [Attendance.from_row(row) for row in cursor.fetchall()]


def _session_time_sort_key(session_timing: str, session_id: int):
    """Provides an internal helper for session time sort key.

    Args:
        session_timing (str): Value for session timing.
        session_id (int): Value for session id.

    Returns:
        datetime.time: A time value used to sort by session timing.
    """
    if not session_timing or not session_timing.strip():
        raise ValueError(f"Session ID {session_id} has no session timing.")

    for time_format in ("%H:%M", "%I:%M %p", "%I:%M%p"):
        try:
            return datetime.strptime(session_timing.strip(), time_format).time()
        except ValueError:
            continue

    raise ValueError(
        f"Session ID {session_id} has an invalid timing. "
        "Use a time such as 09:00 or 09:00 AM."
    )


def list_attendance_by_learner_id(learner_id: int) -> list[Attendance]:
    """Returns attendance by learner id data.

    Args:
        learner_id (int): Value for learner id.

    Returns:
        list[tuple]: A list of matching rows; empty when there are no matches.
    """
    cursor.execute(
        """
        SELECT
            a.attendance_id, a.batch_id, a.learner_id, a.session_id,
            a.attendance_date, a.attendance_status,
            s.session_start_date, s.session_timing
        FROM attendance AS a
        JOIN sessions AS s ON s.session_id = a.session_id
        WHERE a.learner_id = ?
        """,
        (learner_id,),
    )
    rows = cursor.fetchall()
    rows.sort(
        key=lambda row: (
            date.fromisoformat(row[6]),
            _session_time_sort_key(row[7], row[3]),
            row[3],
        )
    )
    return [Attendance.from_row(row[:6]) for row in rows]


def list_attendance_by_date(att_date: str) -> list[Attendance]:
    """Returns attendance by date data.

    Args:
        att_date (str): Value for att date.

    Returns:
        list[tuple]: A list of matching rows; empty when there are no matches.
    """
    att_date = _validate_attendance_date(att_date)
    cursor.execute(
        f"SELECT {ATTENDANCE_COLUMNS} FROM attendance "
        "WHERE attendance_date = ? ORDER BY batch_id, learner_id, session_id",
        (att_date,),
    )
    return [Attendance.from_row(row) for row in cursor.fetchall()]


def list_attendance_by_learner_and_date(
    att_date: str, learner_id: int
) -> list[Attendance]:
    """Returns attendance by learner and date data.

    Args:
        att_date (str): Value for att date.
        learner_id (int): Value for learner id.

    Returns:
        list[tuple]: A list of matching rows; empty when there are no matches.
    """
    att_date = _validate_attendance_date(att_date)
    cursor.execute(
        f"SELECT {ATTENDANCE_COLUMNS} FROM attendance "
        "WHERE attendance_date = ? AND learner_id = ? "
        "ORDER BY batch_id, session_id",
        (att_date, learner_id),
    )
    return [Attendance.from_row(row) for row in cursor.fetchall()]


def list_attendance_by_batch(batch_id: int) -> list[Attendance]:
    """Returns attendance by batch data.

    Args:
        batch_id (int): Value for batch id.

    Returns:
        list[tuple]: A list of matching rows; empty when there are no matches.
    """
    cursor.execute(
        f"SELECT {ATTENDANCE_COLUMNS} FROM attendance "
        "WHERE batch_id = ? ORDER BY attendance_date, learner_id, session_id",
        (batch_id,),
    )
    return [Attendance.from_row(row) for row in cursor.fetchall()]


def list_attendance_by_status(status: str) -> list[Attendance]:
    """Returns attendance by status data.

    Args:
        status (str): Value for status.

    Returns:
        list[tuple]: A list of matching rows; empty when there are no matches.
    """
    status = _validate_attendance_status(status)
    cursor.execute(
        f"SELECT {ATTENDANCE_COLUMNS} FROM attendance "
        "WHERE attendance_status = ? "
        "ORDER BY attendance_date, batch_id, learner_id, session_id",
        (status,),
    )
    return [Attendance.from_row(row) for row in cursor.fetchall()]


def list_attendance_by_batch_and_date(
    batch_id: int, att_date: str
) -> list[Attendance]:
    """Returns attendance by batch and date data.

    Args:
        batch_id (int): Value for batch id.
        att_date (str): Value for att date.

    Returns:
        list[tuple]: A list of matching rows; empty when there are no matches.
    """
    att_date = _validate_attendance_date(att_date)
    cursor.execute(
        f"SELECT {ATTENDANCE_COLUMNS} FROM attendance "
        "WHERE batch_id = ? AND attendance_date = ? "
        "ORDER BY learner_id, session_id",
        (batch_id, att_date),
    )
    return [Attendance.from_row(row) for row in cursor.fetchall()]

def list_learner_attendance_history(learner_id: int) -> list[tuple]:
    """Returns learner attendance history data.

    Args:
        learner_id (int): Value for learner id.

    Returns:
        list[tuple]: A list of matching rows; empty when there are no matches.
    """
    cursor.execute(
    """
    SELECT
        a.session_id,
        s.session_start_date,
        s.session_timing,
        s.session_topic,
        a.attendance_status
    FROM attendance AS a
    JOIN sessions AS s ON s.session_id = a.session_id
    WHERE a.learner_id = ?
    ORDER BY s.session_start_date, s.session_timing, s.session_id
    """,
    (learner_id,),
    )
    rows = cursor.fetchall()
    rows.sort(
        key=lambda row: (
            date.fromisoformat(row[1]),
            _session_time_sort_key(row[2], row[0]),
            row[0],
        )
    )

    return rows




from datetime import date
import sqlite3 as sq

from attendance_register.utils.database import create_repository_connection
from attendance_register.models import Session
from attendance_register.utils.validators import (
    validate_iso_date,
    validate_non_empty_text,
    validate_positive_integer,
    validate_session_status,
)

conn = create_repository_connection()
cursor = conn.cursor()

SESSION_COLUMNS = (
    "session_id, batch_id, session_timing, session_start_date, "
    "session_topic, trainer_name, session_status, attendance_finalized"
)
VALID_SESSION_STATUSES = {"Active", "On Hold", "Completed"}


def _validate_session_date(session_date: str) -> str:
    """Validates session date and returns its normalized value.

    Args:
        session_date (str): Value for session date.

    Returns:
        str: The validated and normalized input value.
    """
    return validate_iso_date(session_date, "Session date")


def _require_active_batch(batch_id: int) -> None:
    """Checks that active batch exists or is eligible; raises ValueError otherwise.

    Args:
        batch_id (int): Value for batch id.

    Returns:
        None: None when the required record or condition is valid; otherwise raises ValueError.
    """
    cursor.execute(
        "SELECT batch_status FROM batches WHERE batch_id = ?",
        (batch_id,),
    )
    batch = cursor.fetchone()
    if batch is None:
        raise ValueError(f"Batch ID {batch_id} does not exist.")
    if batch[0] != "Active":
        raise ValueError("A session can only be created for an Active batch.")


def _require_session_update(session_id: int) -> None:
    """Checks that session update exists or is eligible; raises ValueError otherwise.

    Args:
        session_id (int): Value for session id.

    Returns:
        None: None when the required record or condition is valid; otherwise raises ValueError.
    """
    if cursor.rowcount == 0:
        raise ValueError(f"Session ID {session_id} does not exist.")


def _require_attendance_open_for_session_edit(session_id: int) -> None:
    """Blocks schedule edits while attendance is finalized.

    Args:
        session_id (int): Session being edited.

    Returns:
        None: Returns when the session is not finalized; otherwise raises ValueError.
    """
    cursor.execute(
        "SELECT attendance_finalized FROM sessions WHERE session_id = ?",
        (session_id,),
    )
    session = cursor.fetchone()
    if session is None:
        raise ValueError(f"Session ID {session_id} does not exist.")
    if session[0]:
        raise ValueError("Reopen session attendance before changing its schedule.")


def create_session(
    batch_id: int,
    session_date: str,
    session_topic: str,
    session_timing: str,
    trainer_name: str | None = None,
) -> int:
    """Creates a session for an active batch and returns its generated ID.

    Args:
        batch_id (int): Value for batch id.
        session_date (str): Value for session date.
        session_topic (str): Value for session topic.
        session_timing (str): Value for session timing.
        trainer_name (str | None): Value for trainer name.

    Returns:
        int: The generated ID of the created record.
    """
    batch_id = validate_positive_integer(batch_id, "Batch ID")
    _require_active_batch(batch_id)
    session_date = _validate_session_date(session_date)
    session_topic = validate_non_empty_text(session_topic, "Session topic")

    try:
        cursor.execute(
            """
            INSERT INTO sessions (
                batch_id, session_timing, session_start_date,
                session_topic, trainer_name
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (batch_id, session_timing, session_date, session_topic.strip(), trainer_name),
        )
        conn.commit()
    except sq.IntegrityError as error:
        conn.rollback()
        if "UNIQUE constraint failed: sessions.batch_id" in str(error):
            raise ValueError("This session already exists.") from error
        raise
    return cursor.lastrowid


def list_sessions() -> list[Session]:
    """Returns sessions data.

    Args:
        None.

    Returns:
        list[tuple]: A list of matching rows; empty when there are no matches.
    """
    cursor.execute(
        f"SELECT {SESSION_COLUMNS} FROM sessions "
        "ORDER BY session_start_date, session_timing, session_id"
    )
    return [Session.from_row(row) for row in cursor.fetchall()]


def list_sessions_by_batch(batch_id: int) -> list[Session]:
    """Returns sessions by batch data.

    Args:
        batch_id (int): Value for batch id.

    Returns:
        list[tuple]: A list of matching rows; empty when there are no matches.
    """
    cursor.execute(
        f"""
        SELECT {SESSION_COLUMNS} FROM sessions
        WHERE batch_id = ?
        ORDER BY session_start_date, session_timing, session_id
        """,
        (batch_id,),
    )
    return [Session.from_row(row) for row in cursor.fetchall()]


def list_sessions_by_date(session_date: str) -> list[Session]:
    """Returns sessions by date data.

    Args:
        session_date (str): Value for session date.

    Returns:
        list[tuple]: A list of matching rows; empty when there are no matches.
    """
    session_date = _validate_session_date(session_date)
    cursor.execute(
        f"""
        SELECT {SESSION_COLUMNS} FROM sessions
        WHERE session_start_date = ?
        ORDER BY batch_id, session_timing, session_id
        """,
        (session_date,),
    )
    return [Session.from_row(row) for row in cursor.fetchall()]


def list_sessions_by_batch_and_date(batch_id: int, session_date: str) -> list[Session]:
    """Returns sessions by batch and date data.

    Args:
        batch_id (int): Value for batch id.
        session_date (str): Value for session date.

    Returns:
        list[tuple]: A list of matching rows; empty when there are no matches.
    """
    session_date = _validate_session_date(session_date)
    cursor.execute(
        f"""
        SELECT {SESSION_COLUMNS} FROM sessions
        WHERE batch_id = ? AND session_start_date = ?
        ORDER BY session_timing, session_id
        """,
        (batch_id, session_date),
    )
    return [Session.from_row(row) for row in cursor.fetchall()]


def search_session(session_id: int) -> Session | None:
    """Searches for session data.

    Args:
        session_id (int): Value for session id.

    Returns:
        tuple | None: The matching database row or record, or None when no match exists.
    """
    cursor.execute(
        f"SELECT {SESSION_COLUMNS} FROM sessions WHERE session_id = ?",
        (session_id,),
    )
    row = cursor.fetchone()
    return Session.from_row(row) if row is not None else None


def search_sessions_by_topic(topic: str) -> list[Session]:
    """Searches for sessions by topic data.

    Args:
        topic (str): Value for topic.

    Returns:
        list[tuple]: The matching database row or record, or None when no match exists.
    """
    cursor.execute(
        f"SELECT {SESSION_COLUMNS} FROM sessions WHERE session_topic LIKE ? "
        "ORDER BY session_start_date, session_timing, session_id",
        (f"%{topic}%",),
    )
    return [Session.from_row(row) for row in cursor.fetchall()]


def update_session_status(session_id: int, status: str) -> None:
    """Updates session status data.

    Args:
        session_id (int): Value for session id.
        status (str): Value for status.

    Returns:
        None: None; performs the requested operation or assertions.
    """
    status = validate_session_status(status)
    if status != "Completed":
        _require_attendance_open_for_session_edit(session_id)
    cursor.execute(
        "UPDATE sessions SET session_status = ? WHERE session_id = ?",
        (status, session_id),
    )
    _require_session_update(session_id)
    conn.commit()


def update_session(
    session_id: int,
    batch_id: int,
    session_topic: str,
    session_timing: str,
    session_date: str,
    trainer_name: str | None,
    status: str,
) -> None:
    """Updates a session's editable details together as one operation.

    Args:
        session_id (int): Session being edited.
        batch_id (int): Batch assigned to the session.
        session_topic (str): Updated topic.
        session_timing (str): Updated time.
        session_date (str): Updated ISO session date.
        trainer_name (str | None): Updated trainer, or None if not assigned.
        status (str): Updated session status.

    Returns:
        None: Commits all valid changes together or raises an error.
    """
    session_id = validate_positive_integer(session_id, "Session ID")
    batch_id = validate_positive_integer(batch_id, "Batch ID")
    session_topic = validate_non_empty_text(session_topic, "Session topic")
    session_timing = validate_non_empty_text(session_timing, "Session timing")
    session_date = _validate_session_date(session_date)
    status = validate_session_status(status)
    trainer_name = trainer_name.strip() if trainer_name and trainer_name.strip() else None

    cursor.execute(
        """
        SELECT batch_id, session_timing, session_start_date, session_topic,
               trainer_name, session_status, attendance_finalized
        FROM sessions WHERE session_id = ?
        """,
        (session_id,),
    )
    current = cursor.fetchone()
    if current is None:
        raise ValueError(f"Session ID {session_id} does not exist.")

    batch_changed = current[0] != batch_id
    schedule_changed = batch_changed or current[1] != session_timing or current[2] != session_date
    if current[6] and (schedule_changed or (status != current[5] and status != "Completed")):
        raise ValueError("Reopen session attendance before changing its schedule or status.")

    cursor.execute("SELECT start_date FROM batches WHERE batch_id = ?", (batch_id,))
    batch = cursor.fetchone()
    if batch is None:
        raise ValueError(f"Batch ID {batch_id} does not exist.")
    if batch_changed:
        _require_active_batch(batch_id)
        cursor.execute(
            "SELECT 1 FROM attendance WHERE session_id = ? LIMIT 1",
            (session_id,),
        )
        if cursor.fetchone() is not None:
            raise ValueError(
                "Cannot change the batch after attendance has been entered. "
                "Create a new session for the other batch."
            )
    if batch[0] and session_date < batch[0]:
        raise ValueError("Session date cannot be before the batch start date.")

    try:
        cursor.execute(
            """
            UPDATE sessions
            SET batch_id = ?, session_topic = ?, session_timing = ?,
                session_start_date = ?, trainer_name = ?, session_status = ?
            WHERE session_id = ?
            """,
            (
                batch_id,
                session_topic.strip(),
                session_timing.strip(),
                session_date,
                trainer_name,
                status,
                session_id,
            ),
        )
        _require_session_update(session_id)
        conn.commit()
    except sq.Error:
        conn.rollback()
        raise


def update_session_batch(session_id: int, batch_id: int) -> None:
    """Moves an empty, unfinalized session to another active batch.

    Args:
        session_id (int): Session whose batch is changing.
        batch_id (int): Active batch receiving the session.

    Returns:
        None: Updates the session batch or raises ValueError if attendance exists.
    """
    session_id = validate_positive_integer(session_id, "Session ID")
    batch_id = validate_positive_integer(batch_id, "Batch ID")
    _require_attendance_open_for_session_edit(session_id)
    _require_active_batch(batch_id)

    cursor.execute(
        "SELECT session_start_date FROM sessions WHERE session_id = ?",
        (session_id,),
    )
    session = cursor.fetchone()
    if session is None:
        raise ValueError(f"Session ID {session_id} does not exist.")

    cursor.execute(
        "SELECT start_date FROM batches WHERE batch_id = ?",
        (batch_id,),
    )
    batch_start_date = cursor.fetchone()[0]
    if batch_start_date and session[0] < batch_start_date:
        raise ValueError("Session date cannot be before the new batch start date.")

    cursor.execute(
        "SELECT 1 FROM attendance WHERE session_id = ? LIMIT 1",
        (session_id,),
    )
    if cursor.fetchone() is not None:
        raise ValueError(
            "Cannot change the batch after attendance has been entered. "
            "Create a new session for the other batch."
        )

    cursor.execute(
        "UPDATE sessions SET batch_id = ? WHERE session_id = ?",
        (batch_id, session_id),
    )
    _require_session_update(session_id)
    conn.commit()


def update_session_topic(session_id: int, topic: str) -> None:
    """Updates session topic data.

    Args:
        session_id (int): Value for session id.
        topic (str): Value for topic.

    Returns:
        None: None; performs the requested operation or assertions.
    """
    if not topic or not topic.strip():
        raise ValueError("Session topic cannot be empty.")
    cursor.execute(
        "UPDATE sessions SET session_topic = ? WHERE session_id = ?",
        (topic.strip(), session_id),
    )
    _require_session_update(session_id)
    conn.commit()


def update_session_start_date(session_id: int, session_date: str) -> None:
    """Updates session start date data.

    Args:
        session_id (int): Value for session id.
        session_date (str): Value for session date.

    Returns:
        None: None; performs the requested operation or assertions.
    """
    _require_attendance_open_for_session_edit(session_id)
    session_date = _validate_session_date(session_date)
    cursor.execute(
        "UPDATE sessions SET session_start_date = ? WHERE session_id = ?",
        (session_date, session_id),
    )
    _require_session_update(session_id)
    conn.commit()


def update_session_timing(session_id: int, timing: str) -> None:
    """Updates session timing data.

    Args:
        session_id (int): Value for session id.
        timing (str): Value for timing.

    Returns:
        None: None; performs the requested operation or assertions.
    """
    session_id = validate_positive_integer(session_id, "Session ID")
    timing = validate_non_empty_text(timing, "Session timing")
    _require_attendance_open_for_session_edit(session_id)
    cursor.execute(
        "UPDATE sessions SET session_timing = ? WHERE session_id = ?",
        (timing.strip(), session_id),
    )
    _require_session_update(session_id)
    conn.commit()


def update_trainer_name(session_id: int, trainer_name: str | None) -> None:
    """Updates trainer name data.

    Args:
        session_id (int): Value for session id.
        trainer_name (str | None): Value for trainer name.

    Returns:
        None: None; performs the requested operation or assertions.
    """
    cursor.execute(
        "UPDATE sessions SET trainer_name = ? WHERE session_id = ?",
        (trainer_name, session_id),
    )
    _require_session_update(session_id)
    conn.commit()


def delete_session(session_id: int) -> None:
    """Deletes a session only when it has no attendance records.

    Args:
        session_id (int): Session record to delete.

    Returns:
        None: Deletes the session or raises ValueError when history exists.
    """
    session_id = validate_positive_integer(session_id, "Session ID")
    cursor.execute(
        "SELECT attendance_finalized FROM sessions WHERE session_id = ?",
        (session_id,),
    )
    session = cursor.fetchone()
    if session is None:
        raise ValueError(f"Session ID {session_id} does not exist.")
    if session[0]:
        raise ValueError("Reopen finalized attendance before deleting this session.")

    cursor.execute(
        "SELECT 1 FROM attendance WHERE session_id = ? LIMIT 1",
        (session_id,),
    )
    if cursor.fetchone() is not None:
        raise ValueError(
            "Cannot delete a session with attendance records. "
            "Delete its attendance records first."
        )

    try:
        cursor.execute("DELETE FROM sessions WHERE session_id = ?", (session_id,))
        conn.commit()
    except sq.Error:
        conn.rollback()
        raise

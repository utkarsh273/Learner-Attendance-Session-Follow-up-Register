import sqlite3 as sq

from attendance_register.utils.database import create_repository_connection
from attendance_register.models import Batch
from attendance_register.utils.validators import (
    validate_batch_status,
    validate_iso_date,
    validate_non_empty_text,
    validate_positive_integer,
)

conn = create_repository_connection()
cursor = conn.cursor()

def create_batch(batch_name:str,batch_timing:str,start_date:str)->int:
    """Creates a batch record and returns its generated ID.

    Args:
        batch_name (str): Value for batch name.
        batch_timing (str): Value for batch timing.
        start_date (str): Value for start date.

    Returns:
        int: The generated ID of the created record.
    """
    batch_name = validate_non_empty_text(batch_name, "Batch name")
    start_date = validate_iso_date(start_date, "Batch start date")
    cursor.execute("INSERT INTO batches (batch_name,batch_timing,start_date) VALUES (?,?,?)",(batch_name,batch_timing,start_date))
    conn.commit()
    return cursor.lastrowid

def update_batch_status(status:str,batch_id:int)->None:
    """Updates batch status data.

    Args:
        status (str): Value for status.
        batch_id (int): Value for batch id.

    Returns:
        None: None; performs the requested operation or assertions.
    """
    status = validate_batch_status(status)
    cursor.execute("UPDATE batches SET batch_status = ? WHERE batch_id = ?",(status,batch_id))
    conn.commit()

def list_batches()->list[Batch]:
    """Returns batches data.

    Args:
        None.

    Returns:
        list[tuple]: A list of matching rows; empty when there are no matches.
    """
    cursor.execute("SELECT * FROM batches")
    return [Batch.from_row(row) for row in cursor.fetchall()]

def search_batch(batch_id:int)->Batch|None:
    """Searches for batch data.

    Args:
        batch_id (int): Value for batch id.

    Returns:
        tuple | None: The matching database row or record, or None when no match exists.
    """
    cursor.execute(
        """
        SELECT * FROM batches
        WHERE batch_id = ?
        """,
        (batch_id,),
    )
    row = cursor.fetchone()
    return Batch.from_row(row) if row is not None else None



def update_batch(
    batch_id: int,
    batch_name: str,
    batch_timing: str,
    start_date: str,
    batch_status: str,
) -> None:
    """Updates batch data.

    Args:
        batch_id (int): Value for batch id.
        batch_name (str): Value for batch name.
        batch_timing (str): Value for batch timing.
        start_date (str): Value for start date.
        batch_status (str): Value for batch status.

    Returns:
        None: None; performs the requested operation or assertions.
    """
    batch_name = validate_non_empty_text(batch_name, "Batch name")
    start_date = validate_iso_date(start_date, "Batch start date")
    batch_status = validate_batch_status(batch_status)
    cursor.execute(
        """
        UPDATE batches
        SET batch_name = ?,
            batch_timing = ?,
            start_date = ?,
            batch_status = ?
        WHERE batch_id = ?
        """,
        (batch_name, batch_timing, start_date, batch_status, batch_id),
    )
    conn.commit()

def update_batch_name(batch_id: int, batch_name: str) -> None:
    """Updates batch name data.

    Args:
        batch_id (int): Value for batch id.
        batch_name (str): Value for batch name.

    Returns:
        None: None; performs the requested operation or assertions.
    """
    batch_name = validate_non_empty_text(batch_name, "Batch name")
    cursor.execute(
        "UPDATE batches SET batch_name = ? WHERE batch_id = ?",
        (batch_name, batch_id),
    )
    conn.commit()


def update_batch_timing(batch_id: int, batch_timing: str) -> None:
    """Updates batch timing data.

    Args:
        batch_id (int): Value for batch id.
        batch_timing (str): Value for batch timing.

    Returns:
        None: None; performs the requested operation or assertions.
    """
    cursor.execute(
        "UPDATE batches SET batch_timing = ? WHERE batch_id = ?",
        (batch_timing, batch_id),
    )
    conn.commit()


def update_batch_start_date(batch_id: int, start_date: str) -> None:
    """Updates batch start date data.

    Args:
        batch_id (int): Value for batch id.
        start_date (str): Value for start date.

    Returns:
        None: None; performs the requested operation or assertions.
    """
    start_date = validate_iso_date(start_date, "Batch start date")
    cursor.execute(
        "UPDATE batches SET start_date = ? WHERE batch_id = ?",
        (start_date, batch_id),
    )
    conn.commit()


def delete_batch(batch_id: int) -> None:
    """Deletes a batch only when it has no attendance records.

    Args:
        batch_id (int): Batch record to delete.

    Returns:
        None: Deletes the batch and its related setup records, or raises if attendance exists.
    """
    batch_id = validate_positive_integer(batch_id, "Batch ID")
    cursor.execute("SELECT 1 FROM batches WHERE batch_id = ?", (batch_id,))
    if cursor.fetchone() is None:
        raise ValueError(f"Batch ID {batch_id} does not exist.")

    cursor.execute(
        "SELECT 1 FROM attendance WHERE batch_id = ? LIMIT 1",
        (batch_id,),
    )
    if cursor.fetchone() is not None:
        raise ValueError(
            "Cannot dissolve a batch with attendance records. "
            "Keep the batch to preserve its attendance history."
        )

    try:
        # Keep learners and batches in other groups; remove only this batch's records.
        cursor.execute("UPDATE learners SET batch_id = NULL WHERE batch_id = ?", (batch_id,))
        cursor.execute("DELETE FROM followups WHERE batch_id = ?", (batch_id,))
        cursor.execute(
            "DELETE FROM learner_batch_allocations WHERE batch_id = ?",
            (batch_id,),
        )
        cursor.execute("DELETE FROM sessions WHERE batch_id = ?", (batch_id,))
        cursor.execute("DELETE FROM batches WHERE batch_id = ?", (batch_id,))
        conn.commit()
    except sq.Error:
        conn.rollback()
        raise

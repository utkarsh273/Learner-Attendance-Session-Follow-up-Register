import sqlite3 as sq
from datetime import date

from attendance_register.utils.database import create_repository_connection
from attendance_register.models import BatchAllocation, Learner
from attendance_register.utils.validators import (
    validate_iso_date,
    validate_learner_status,
    validate_non_empty_text,
    validate_optional_text,
    validate_positive_integer,
)

conn = create_repository_connection()
cursor = conn.cursor()

LEARNER_COLUMNS = "learner_id, name, email, contact, batch_id, withdrawal_date,learner_status"


def _sync_current_batch_id(learner_id: int | None = None) -> None:
    """Refreshes learners.batch_id from the allocation effective today."""
    today = date.today().isoformat()
    if learner_id is None:
        cursor.execute(
            """
            UPDATE learners
            SET batch_id = (
                SELECT a.batch_id
                FROM learner_batch_allocations AS a
                WHERE a.learner_id = learners.learner_id
                  AND a.assigned_from <= ?
                  AND (a.assigned_to IS NULL OR ? < a.assigned_to)
                ORDER BY a.assigned_from DESC, a.allocation_id DESC
                LIMIT 1
            )
            WHERE EXISTS (
                SELECT 1 FROM learner_batch_allocations AS a
                WHERE a.learner_id = learners.learner_id
                  AND a.assigned_from <= ?
                  AND (a.assigned_to IS NULL OR ? < a.assigned_to)
            )
            """,
            (today, today, today, today),
        )
    else:
        cursor.execute(
            """
            UPDATE learners
            SET batch_id = (
                SELECT a.batch_id
                FROM learner_batch_allocations AS a
                WHERE a.learner_id = learners.learner_id
                  AND a.assigned_from <= ?
                  AND (a.assigned_to IS NULL OR ? < a.assigned_to)
                ORDER BY a.assigned_from DESC, a.allocation_id DESC
                LIMIT 1
            )
            WHERE learner_id = ? AND EXISTS (
                SELECT 1 FROM learner_batch_allocations AS a
                WHERE a.learner_id = learners.learner_id
                  AND a.assigned_from <= ?
                  AND (a.assigned_to IS NULL OR ? < a.assigned_to)
            )
            """,
            (today, today, learner_id, today, today),
        )
    conn.commit()


def register_learner(
    name: str,
    batch_id: int | None = None,
    email: str | None = None,
    contact: str | None = None,
    assigned_from: str | None = None,
) -> int:
    """Registers a learner and returns the generated learner ID.

    Args:
        name (str): Value for name.
        batch_id (int | None): Value for batch id.
        email (str | None): Value for email.
        contact (str | None): Value for contact.
        assigned_from (str | None): Optional batch assignment start date.

    Returns:
        int: The generated ID of the created record.
    """
    name = validate_non_empty_text(name, "Learner name")
    email = validate_optional_text(email, "Email")
    contact = validate_optional_text(contact, "Contact")
    cursor.execute(
        "SELECT learner_id FROM learners WHERE email = ?",
        (email,),
    )
    if cursor.fetchone() is not None:
        raise ValueError("Learner is already registred with this email id")
    assigned_from = None
    if batch_id is not None:
        cursor.execute(
            "SELECT batch_status, start_date FROM batches WHERE batch_id = ?",
            (batch_id,),
        )
        batch = cursor.fetchone()
        if batch is None:
            raise ValueError(f"Batch ID {batch_id} does not exist.")
        if batch[0] != "Active":
            raise ValueError("Learners can only be assigned to Active batches.")
        assigned_from = validate_iso_date(
            assigned_from or batch[1] or date.today().isoformat(),
            "Assignment date",
        )
        if batch[1] and assigned_from < batch[1]:
            raise ValueError("Assignment date cannot be before the batch start date.")
    current_batch_id = (
        batch_id
        if batch_id is not None and assigned_from <= date.today().isoformat()
        else None
    )
    cursor.execute(
        """
        INSERT INTO learners (name, email, contact, batch_id)
        VALUES (?, ?, ?, ?)
        """,
        (name, email, contact, current_batch_id),
    )
    learner_id = cursor.lastrowid
    if batch_id is not None:
        cursor.execute(
            """
            INSERT INTO learner_batch_allocations (
                learner_id, batch_id, assigned_from
            ) VALUES (?, ?, ?)
            """,
            (learner_id, batch_id, assigned_from),
        )
    conn.commit()
    return learner_id


def delete_learner(learner_id: int) -> None:
    """Deletes a learner only when they have no attendance records.

    Args:
        learner_id (int): Learner record to delete.

    Returns:
        None: Deletes the learner and learner-owned history, or raises ValueError if attendance exists.
    """
    learner_id = validate_positive_integer(learner_id, "Learner ID")
    cursor.execute("SELECT 1 FROM learners WHERE learner_id = ?", (learner_id,))
    if cursor.fetchone() is None:
        raise ValueError(f"Learner ID {learner_id} does not exist.")

    cursor.execute(
        "SELECT 1 FROM attendance WHERE learner_id = ? LIMIT 1",
        (learner_id,),
    )
    if cursor.fetchone() is not None:
        raise ValueError(
            "Cannot delete a learner with attendance records. "
            "Set the learner status to Withdrawn to preserve their attendance history."
        )

    try:
        # Remove learner-specific references while keeping the shared batches.
        cursor.execute("DELETE FROM followups WHERE learner_id = ?", (learner_id,))
        cursor.execute(
            "DELETE FROM learner_batch_allocations WHERE learner_id = ?",
            (learner_id,),
        )
        cursor.execute("DELETE FROM learners WHERE learner_id = ?", (learner_id,))
        conn.commit()
    except sq.Error:
        conn.rollback()
        raise


def assign_learner_to_batch(
    learner_id: int, batch_id: int, assigned_from: str | None = None
) -> None:
    """Assigns an eligible unassigned learner to an active batch.

    Args:
        learner_id (int): Value for learner id.
        batch_id (int): Value for batch id.
        assigned_from (str | None): Optional allocation start date in YYYY-MM-DD format.

    Returns:
        None: None; performs the requested operation or assertions.
    """
    cursor.execute(
        "SELECT learner_status, batch_id FROM learners WHERE learner_id = ?",
        (learner_id,),
    )
    learner = cursor.fetchone()
    if learner is None:
        raise ValueError(f"Learner ID {learner_id} does not exist.")

    learner_status, current_batch_id = learner
    if learner_status != "Active":
        raise ValueError("Only Active learners can be assigned to a batch.")

    cursor.execute(
        "SELECT batch_status, start_date FROM batches WHERE batch_id = ?",
        (batch_id,),
    )
    batch = cursor.fetchone()
    if batch is None:
        raise ValueError(f"Batch ID {batch_id} does not exist.")
    if batch[0] != "Active":
        raise ValueError("Learners can only be assigned to Active batches.")
    assigned_from = validate_iso_date(
        assigned_from or batch[1] or date.today().isoformat(), "Assignment date"
    )
    if batch[1] and assigned_from < batch[1]:
        raise ValueError("Assignment date cannot be before the batch start date.")

    cursor.execute(
        "SELECT 1 FROM learner_batch_allocations WHERE learner_id = ? LIMIT 1",
        (learner_id,),
    )
    if current_batch_id is not None or cursor.fetchone() is not None:
        raise ValueError("This learner is already assigned to a batch.")

    if assigned_from <= date.today().isoformat():
        cursor.execute(
            "UPDATE learners SET batch_id = ? WHERE learner_id = ?",
            (batch_id, learner_id),
        )
    cursor.execute(
        """
        INSERT INTO learner_batch_allocations (learner_id, batch_id, assigned_from)
        VALUES (?, ?, ?)
        """,
        (learner_id, batch_id, assigned_from),
    )
    conn.commit()


def change_learner_batch(
    learner_id: int, new_batch_id: int, effective_date: str
) -> None:
    """Transfers an active learner to a new batch while preserving assignment history.

    Args:
        learner_id (int): Learner being transferred.
        new_batch_id (int): Active batch receiving the learner.
        effective_date (str): ISO date when the new allocation starts.

    Returns:
        None: Updates the current batch and dated allocation history.
    """
    learner_id = validate_positive_integer(learner_id, "Learner ID")
    new_batch_id = validate_positive_integer(new_batch_id, "New batch ID")
    effective_date = validate_iso_date(effective_date, "Batch change date")
    today = date.today().isoformat()
    _sync_current_batch_id(learner_id)
    cursor.execute(
        "SELECT learner_status, batch_id FROM learners WHERE learner_id = ?",
        (learner_id,),
    )
    learner = cursor.fetchone()
    if learner is None:
        raise ValueError(f"Learner ID {learner_id} does not exist.")
    if learner[0] != "Active":
        raise ValueError("Only Active learners can change batches.")
    old_batch_id = learner[1]
    if old_batch_id is None:
        raise ValueError("Learner has no current batch; assign one instead.")
    if old_batch_id == new_batch_id:
        raise ValueError("Learner is already assigned to this batch.")

    cursor.execute(
        "SELECT batch_status, start_date FROM batches WHERE batch_id = ?",
        (new_batch_id,),
    )
    new_batch = cursor.fetchone()
    if new_batch is None:
        raise ValueError(f"Batch ID {new_batch_id} does not exist.")
    if new_batch[0] != "Active":
        raise ValueError("Learners can only be transferred to Active batches.")
    if new_batch[1] and effective_date < new_batch[1]:
        raise ValueError("Batch change date cannot be before the new batch start date.")

    cursor.execute(
        """
        SELECT allocation_id, assigned_from
        FROM learner_batch_allocations
        WHERE learner_id = ?
          AND assigned_from <= ?
          AND (assigned_to IS NULL OR ? < assigned_to)
        """,
        (learner_id, today, today),
    )
    allocation = cursor.fetchone()
    if allocation is None:
        raise ValueError("Learner has no active batch allocation to transfer.")
    allocation_id, assigned_from = allocation
    if effective_date < assigned_from:
        raise ValueError("Batch change date cannot be before the current assignment date.")
    cursor.execute(
        """
        SELECT 1 FROM learner_batch_allocations
        WHERE learner_id = ? AND assigned_from > ?
        LIMIT 1
        """,
        (learner_id, today),
    )
    if cursor.fetchone() is not None:
        raise ValueError("This learner already has a scheduled future batch change.")
    cursor.execute(
        """
        SELECT 1
        FROM attendance AS a
        JOIN sessions AS s ON s.session_id = a.session_id
        WHERE a.learner_id = ?
          AND a.batch_id = ?
          AND s.session_start_date >= ?
        LIMIT 1
        """,
        (learner_id, old_batch_id, effective_date),
    )
    if cursor.fetchone() is not None:
        raise ValueError(
            "Batch change date would alter existing session attendance. "
            "Choose a date after the learner's recorded sessions."
        )

    try:
        cursor.execute(
            "UPDATE learner_batch_allocations SET assigned_to = ? WHERE allocation_id = ?",
            (effective_date, allocation_id),
        )
        cursor.execute(
            """
            INSERT INTO learner_batch_allocations (
                learner_id, batch_id, assigned_from
            ) VALUES (?, ?, ?)
            """,
            (learner_id, new_batch_id, effective_date),
        )
        if effective_date <= today:
            cursor.execute(
                "UPDATE learners SET batch_id = ? WHERE learner_id = ?",
                (new_batch_id, learner_id),
            )
        conn.commit()
    except sq.Error:
        conn.rollback()
        raise


def get_learner_batch_allocations(learner_id: int) -> list[BatchAllocation]:
    """Returns the learner's batch allocation history in date order.

    Args:
        learner_id (int): Learner whose allocation history is requested.

    Returns:
        list[tuple]: Allocation rows ordered by their start date.
    """
    cursor.execute(
        """
        SELECT allocation_id, learner_id, batch_id, assigned_from, assigned_to
        FROM learner_batch_allocations
        WHERE learner_id = ?
        ORDER BY assigned_from, allocation_id
        """,
        (learner_id,),
    )
    return [BatchAllocation.from_row(row) for row in cursor.fetchall()]


def learner_was_in_batch_on_date(
    learner_id: int, batch_id: int, session_date: str
) -> bool:
    """Checks whether a learner belonged to a batch on a session date.

    Args:
        learner_id (int): Learner to check.
        batch_id (int): Batch to check.
        session_date (str): Session date in ISO format.

    Returns:
        bool: True when an allocation covers the date; otherwise False.
    """
    cursor.execute(
        """
        SELECT 1 FROM learner_batch_allocations
        WHERE learner_id = ? AND batch_id = ?
          AND assigned_from <= ?
          AND (assigned_to IS NULL OR ? < assigned_to)
        LIMIT 1
        """,
        (learner_id, batch_id, session_date, session_date),
    )
    return cursor.fetchone() is not None


def list_learners_ever_in_batch(batch_id: int) -> list[Learner]:
    """Returns learners who have ever been allocated to a batch.

    Args:
        batch_id (int): Batch whose historical learner roster is requested.

    Returns:
        list[tuple]: Learner rows that have an allocation for the batch.
    """
    _sync_current_batch_id()
    cursor.execute(
        f"""
        SELECT DISTINCT
            l.learner_id, l.name, l.email, l.contact, l.batch_id,
            l.withdrawal_date, l.learner_status
        FROM learners AS l
        JOIN learner_batch_allocations AS a ON a.learner_id = l.learner_id
        WHERE a.batch_id = ?
        ORDER BY l.name
        """,
        (batch_id,),
    )
    return [Learner.from_row(row) for row in cursor.fetchall()]


def update_learner_status(status: str, learner_id: int) -> None:
    """Updates learner status data.

    Args:
        status (str): Value for status.
        learner_id (int): Value for learner id.

    Returns:
        None: None; performs the requested operation or assertions.
    """
    status = validate_learner_status(status)
    cursor.execute(
        """
        UPDATE learners
        SET learner_status = ?,
            withdrawal_date = CASE
                WHEN ? = 'Withdrawn' THEN withdrawal_date
                ELSE NULL
            END
        WHERE learner_id = ?
        """,
        (status, status, learner_id),
    )
    conn.commit()


def update_learner_name(learner_id: int, name: str) -> None:
    """Updates learner name data.

    Args:
        learner_id (int): Value for learner id.
        name (str): Value for name.

    Returns:
        None: None; performs the requested operation or assertions.
    """
    name = validate_non_empty_text(name, "Learner name")
    cursor.execute(
        "UPDATE learners SET name = ? WHERE learner_id = ?",
        (name, learner_id),
    )
    conn.commit()


def update_learner_email(learner_id: int, email: str | None) -> None:
    """Updates learner email data.

    Args:
        learner_id (int): Value for learner id.
        email (str | None): Value for email.

    Returns:
        None: None; performs the requested operation or assertions.
    """
    email = validate_optional_text(email, "Email")
    cursor.execute(
        "UPDATE learners SET email = ? WHERE learner_id = ?",
        (email, learner_id),
    )
    conn.commit()


def update_learner_contact(learner_id: int, contact: str | None) -> None:
    """Updates learner contact data.

    Args:
        learner_id (int): Value for learner id.
        contact (str | None): Value for contact.

    Returns:
        None: None; performs the requested operation or assertions.
    """
    contact = validate_optional_text(contact, "Contact")
    cursor.execute(
        "UPDATE learners SET contact = ? WHERE learner_id = ?",
        (contact, learner_id),
    )
    conn.commit()


def list_learners() -> list[Learner]:
    """Returns learners data.

    Args:
        None.

    Returns:
        list[tuple]: A list of matching rows; empty when there are no matches.
    """
    _sync_current_batch_id()
    cursor.execute(f"SELECT {LEARNER_COLUMNS} FROM learners")
    return [Learner.from_row(row) for row in cursor.fetchall()]


def search_learner(learner_id: int) -> Learner | None:
    """Searches for learner data.

    Args:
        learner_id (int): Value for learner id.

    Returns:
        tuple | None: The matching database row or record, or None when no match exists.
    """
    _sync_current_batch_id(learner_id)
    cursor.execute(
        f"SELECT {LEARNER_COLUMNS} FROM learners WHERE learner_id = ?",
        (learner_id,),
    )
    row = cursor.fetchone()
    return Learner.from_row(row) if row is not None else None


def search_learners_by_name(name: str) -> list[Learner]:
    """Searches for learners by name data.

    Args:
        name (str): Value for name.

    Returns:
        list[tuple]: The matching database row or record, or None when no match exists.
    """
    _sync_current_batch_id()
    cursor.execute(
        f"SELECT {LEARNER_COLUMNS} FROM learners WHERE name LIKE ?",
        (f"%{name}%",),
    )
    return [Learner.from_row(row) for row in cursor.fetchall()]


def list_learners_by_batch(batch_id: int) -> list[Learner]:
    """Returns learners by batch data.

    Args:
        batch_id (int): Value for batch id.

    Returns:
        list[tuple]: A list of matching rows; empty when there are no matches.
    """
    _sync_current_batch_id()
    cursor.execute(
        f"""
        SELECT {LEARNER_COLUMNS} FROM learners
        WHERE batch_id = ?
        ORDER BY name
        """,
        (batch_id,),
    )
    return [Learner.from_row(row) for row in cursor.fetchall()]




def withdraw_learner(learner_id: int, withdrawal_date: str) -> None:
    """Marks a learner withdrawn and resolves their pending follow-ups.

    Args:
        learner_id (int): Value for learner id.
        withdrawal_date (str): Value for withdrawal date.

    Returns:
        None: None; performs the requested operation or assertions.
    """
    withdrawal_date = validate_iso_date(withdrawal_date, "Withdrawal date")

    cursor.execute(
        "SELECT learner_status FROM learners WHERE learner_id = ?",
        (learner_id,),
    )
    learner = cursor.fetchone()
    if learner is None:
        raise ValueError(f"Learner ID {learner_id} does not exist.")
    if learner[0] == "Withdrawn":
        raise ValueError(f"Learner ID {learner_id} is already withdrawn.")
    if learner[0] == "Completed":
        raise ValueError("A completed learner cannot be withdrawn.")

    note = "Closed due to learner withdrawal"
    try:
        cursor.execute(
            """
            UPDATE learners
            SET learner_status = 'Withdrawn', withdrawal_date = ?
            WHERE learner_id = ?
            """,
            (withdrawal_date, learner_id),
        )
        cursor.execute(
            """
            UPDATE followups
            SET followup_status = 'Resolved',
                followup_notes = CASE
                    WHEN followup_notes IS NULL OR TRIM(followup_notes) = ''
                    THEN ?
                    ELSE followup_notes || char(10) || ?
                END
            WHERE learner_id = ? AND followup_status = 'Pending'
            """,
            (note, note, learner_id),
        )
        conn.commit()
    except sq.Error:
        conn.rollback()
        raise

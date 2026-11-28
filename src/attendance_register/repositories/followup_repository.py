from datetime import date
from attendance_register.utils.database import create_repository_connection
from attendance_register.models import FollowUp, FollowUpListItem
from attendance_register.utils.validators import (
    validate_attendance_status,
    validate_followup_status,
    validate_iso_date,
    validate_optional_text,
    validate_positive_integer,
)
from attendance_register.repositories.learner_repository import (
    learner_was_in_batch_on_date,
)

conn = create_repository_connection()
cursor = conn.cursor()
FOLLOWUP_STATUSES = {
    "Pending",
    "Contacted",
    "Response Received",
    "Resolved",
    "No Response",
}
FOLLOW_UP_COLUMNS = (
    "followup_id, learner_id, batch_id, absence_count, "
    "last_attendance_status, last_attendance_date, followup_date, "
    "followup_status, followup_notes"
)
ATTENDANCE_STATUSES = {"Absent", "Present", "Late", "Excused"}
FOLLOW_UP_LIST_COLUMNS = (
    "f.followup_id, f.learner_id, l.name AS learner_name, "
    "f.batch_id, b.batch_name AS batch_name, f.absence_count, "
    "f.last_attendance_status, f.last_attendance_date, f.followup_date, "
    "f.followup_status, f.followup_notes"
)


def _validate_followup_status(status: str) -> str:
    """Validates followup status and returns its normalized value.

    Args:
        status (str): Value for status.

    Returns:
        str: The validated and normalized input value.
    """
    return validate_followup_status(status)


def _validate_last_attendance_status(status: str) -> str:
    """Validates last attendance status and returns its normalized value.

    Args:
        status (str): Value for status.

    Returns:
        str: The validated and normalized input value.
    """
    return validate_attendance_status(status)


def _validate_date(date_value: str, field_name: str) -> str:
    """Validates date and returns its normalized value.

    Args:
        date_value (str): Value for date value.
        field_name (str): Value for field name.

    Returns:
        str: The validated and normalized input value.
    """
    return validate_iso_date(date_value, field_name)


def _validate_absence_count(absence_count: int) -> int:
    """Validates absence count and returns its normalized value.

    Args:
        absence_count (int): Value for absence count.

    Returns:
        int: The validated and normalized input value.
    """
    return validate_positive_integer(absence_count, "Absence count")


def _require_followup_exists(followup_id: int) -> None:
    """Checks that followup exists exists or is eligible; raises ValueError otherwise.

    Args:
        followup_id (int): Value for followup id.

    Returns:
        None: None when the required record or condition is valid; otherwise raises ValueError.
    """
    cursor.execute(
        "SELECT 1 FROM followups WHERE followup_id = ?",
        (followup_id,),
    )
    if cursor.fetchone() is None:
        raise ValueError(f"Follow-up ID {followup_id} does not exist.")


def _require_eligible_learner(learner_id: int, batch_id: int) -> None:
    """Checks that eligible learner exists or is eligible; raises ValueError otherwise.

    Args:
        learner_id (int): Value for learner id.
        batch_id (int): Value for batch id.

    Returns:
        None: None when the required record or condition is valid; otherwise raises ValueError.
    """
    cursor.execute(
        "SELECT learner_status FROM learners WHERE learner_id = ?",
        (learner_id,),
    )
    learner = cursor.fetchone()
    if learner is None:
        raise ValueError(f"Learner ID {learner_id} does not exist.")

    learner_status = learner[0]
    if learner_status == "Withdrawn":
        raise ValueError("Withdrawn learners cannot be added to active follow-ups.")

def create_followup(
    learner_id: int,
    batch_id: int,
    absence_count: int,
    last_attendance_status: str,
    last_attendance_date: str|None,
    followup_date: str,
    followup_notes: str | None = None,
) -> int:
    """Creates a follow-up record after validating its learner, batch, dates, and statuses.

    Args:
        learner_id (int): Value for learner id.
        batch_id (int): Value for batch id.
        absence_count (int): Value for absence count.
        last_attendance_status (str): Value for last attendance status.
        last_attendance_date (str | None): Value for last attendance date.
        followup_date (str): Value for followup date.
        followup_notes (str | None): Value for followup notes.

    Returns:
        int: The generated ID of the created record.
    """
    learner_id = validate_positive_integer(learner_id, "Learner ID")
    batch_id = validate_positive_integer(batch_id, "Batch ID")
    last_attendance_status = _validate_last_attendance_status(last_attendance_status)
    followup_date = _validate_date(followup_date, "Follow-up date")
    if last_attendance_date is not None:
        last_attendance_date = _validate_date(last_attendance_date, "Last attendance date")
    absence_count = _validate_absence_count(absence_count)
    _require_eligible_learner(learner_id,batch_id)
    if last_attendance_date is None or not learner_was_in_batch_on_date(
        learner_id, batch_id, last_attendance_date
    ):
        raise ValueError("Learner was not assigned to this batch on the last absence date.")

    cursor.execute("""
            INSERT INTO followups (
                learner_id, batch_id, absence_count, last_attendance_status, last_attendance_date, followup_date, followup_notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,(learner_id,batch_id,absence_count,last_attendance_status,last_attendance_date,followup_date,followup_notes)
        )

    conn.commit()
    return cursor.lastrowid

def update_followup_status(followup_id:int,status:str):
    """Updates followup status data.

    Args:
        followup_id (int): Value for followup id.
        status (str): Value for status.

    Returns:
        None: None; performs the requested operation or assertions.
    """
    status = _validate_followup_status(status)
    cursor.execute(
            "UPDATE followups SET followup_status = ? WHERE followup_id = ?",
            (status, followup_id),
        )
    _require_followup_exists(followup_id)
    conn.commit()

def search_followup(followup_id:int)->FollowUp|None:
    """Searches for followup data.

    Args:
        followup_id (int): Value for followup id.

    Returns:
        tuple | None: The matching database row or record, or None when no match exists.
    """
    cursor.execute(f"SELECT {FOLLOW_UP_COLUMNS} FROM followups WHERE followup_id = ?",(followup_id,))
    row = cursor.fetchone()
    return FollowUp.from_row(row) if row is not None else None
    

def has_open_followup(learner_id: int) -> bool:
    """Checks whether a learner has an unresolved follow-up.

    Args:
        learner_id (int): Value for learner id.

    Returns:
        bool: True when the learner has an open follow-up; otherwise False.
    """
    cursor.execute(
        """
        SELECT EXISTS (
            SELECT 1
            FROM followups
            WHERE learner_id = ?
              AND followup_status IN (
                  'Pending', 'Contacted', 'Response Received'
              )
        )
        """,
        (learner_id,),
    )
    return bool(cursor.fetchone()[0])

def update_followup_notes(followup_id: int, notes: str | None) -> None:
    """Updates followup notes data.

    Args:
        followup_id (int): Value for followup id.
        notes (str | None): Value for notes.

    Returns:
        None: None; performs the requested operation or assertions.
    """
    notes = validate_optional_text(notes, "Follow-up notes")
    cursor.execute(
        "UPDATE followups SET followup_notes = ? WHERE followup_id = ?",
        (notes, followup_id),
    )
    _require_followup_exists(followup_id)
    conn.commit()


def list_followups_by_batch(batch_id: int) -> list[FollowUpListItem]:
    """Returns followups by batch data.

    Args:
        batch_id (int): Value for batch id.

    Returns:
        list[tuple]: A list of matching rows; empty when there are no matches.
    """
    cursor.execute(
        f"""
        SELECT {FOLLOW_UP_LIST_COLUMNS}
        FROM followups AS f
        INNER JOIN learners AS l ON l.learner_id = f.learner_id
        INNER JOIN batches AS b ON b.batch_id = f.batch_id
        WHERE f.batch_id = ?
        ORDER BY f.followup_date DESC, l.name, f.followup_id
        """,
        (batch_id,),
    )
    return [FollowUpListItem.from_row(row) for row in cursor.fetchall()]


def list_pending_followups() -> list[FollowUpListItem]:
    """Returns pending followups data.

    Args:
        None.

    Returns:
        list[tuple]: A list of matching rows; empty when there are no matches.
    """
    cursor.execute(
        f"""
        SELECT {FOLLOW_UP_LIST_COLUMNS}
        FROM followups AS f
        INNER JOIN learners AS l ON l.learner_id = f.learner_id
        INNER JOIN batches AS b ON b.batch_id = f.batch_id
        WHERE f.followup_status = 'Pending'
          AND l.learner_status != 'Withdrawn'
        ORDER BY f.followup_date, l.name, f.followup_id
        """
    )
    return [FollowUpListItem.from_row(row) for row in cursor.fetchall()]


def list_followups() -> list[FollowUp]:
    """Returns followups data.

    Args:
        None.

    Returns:
        list[tuple]: A list of matching rows; empty when there are no matches.
    """
    cursor.execute("SELECT * FROM followups")
    return [FollowUp.from_row(row) for row in cursor.fetchall()]


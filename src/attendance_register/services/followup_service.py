from attendance_register.repositories import followup_repository as fr
from attendance_register.models import FollowUp, FollowUpListItem
from attendance_register.services.attendance_service import calculate_learner_attendance
from datetime import date
ABSENCE_THRESHOLD = 3

def check_and_create_followup(learner_id:int)->int|None:
    """Checks a learner’s absence streak and creates a follow-up when the configured threshold is reached.

    Args:
        learner_id (int): Value for learner id.

    Returns:
        int | None: The result when available, or None when no matching item exists.
    """
    if fr.has_open_followup(learner_id):
        return None
    
    attendance_summary = calculate_learner_attendance(learner_id)
    
    if attendance_summary['current_absence_streak'] >= ABSENCE_THRESHOLD:
        batch_id = attendance_summary['current_absence_batch_id']
        last_attendance_status = attendance_summary['last_attendance_status']
        last_attendance_date = attendance_summary['last_attendance_date']
        if batch_id is None or last_attendance_date is None:
            raise ValueError("Absence streak has no batch or attendance date.")
        return fr.create_followup(
            learner_id,
            batch_id,
            attendance_summary['current_absence_streak'],
            last_attendance_status,
            last_attendance_date,
            date.today().isoformat(),
        )

def update_followup_status(followup_id:int,status:str):
    """Updates followup status data.

    Args:
        followup_id (int): Value for followup id.
        status (str): Value for status.

    Returns:
        None: None; performs the requested operation or assertions.
    """
    fr.update_followup_status(followup_id, status)

def search_followup(followup_id:int)->FollowUp|None:
    """Searches for followup data.

    Args:
        followup_id (int): Value for followup id.

    Returns:
        tuple | None: The matching database row or record, or None when no match exists.
    """
    return fr.search_followup(followup_id)

def update_followup_notes(followup_id: int, notes: str | None) -> None:
    """Updates followup notes data.

    Args:
        followup_id (int): Value for followup id.
        notes (str | None): Value for notes.

    Returns:
        None: None; performs the requested operation or assertions.
    """
    fr.update_followup_notes(followup_id, notes)

def list_followups_by_batch(batch_id: int) -> list[FollowUpListItem]:
    """Returns followups by batch data.

    Args:
        batch_id (int): Value for batch id.

    Returns:
        list[tuple]: A list of matching rows; empty when there are no matches.
    """
    return fr.list_followups_by_batch(batch_id)

def list_pending_followups() -> list[FollowUpListItem]:
    """Returns pending followups data.

    Args:
        None.

    Returns:
        list[tuple]: A list of matching rows; empty when there are no matches.
    """
    return fr.list_pending_followups()

def list_followups() -> list[FollowUp]:
    """Returns followups data.

    Args:
        None.

    Returns:
        list[tuple]: A list of matching rows; empty when there are no matches.
    """
    return fr.list_followups()



from attendance_register.repositories.attendance_repository import (
    delete_attendance_record as delete_attendance_row,
    list_attendance_by_learner_id,
)
from attendance_register.repositories.learner_repository import (
    get_learner_batch_allocations,
    list_learners_ever_in_batch,
    search_learner,
)
from attendance_register.repositories.sessions_repository import search_session
from attendance_register.repositories.batch_repository import search_batch


def delete_attendance_record(attendance_id: int) -> None:
    """Deletes an attendance row from a session that is not finalized.

    Args:
        attendance_id (int): Attendance row to delete.

    Returns:
        None: Delegates deletion to the attendance repository.
    """
    delete_attendance_row(attendance_id)


def calculate_learner_attendance(learner_id: int, batch_id: int | None = None) -> dict:
    """Calculates a learner's applicable sessions, attendance totals, percentage, and current absence streak.

    Args:
        learner_id (int): Value for learner id.
        batch_id (int | None): Optional batch filter for a batch-specific attendance summary.

    Returns:
        dict: A dictionary containing the calculated summary or report fields.
    """
    learner = search_learner(learner_id)
    if learner is None:
        raise ValueError(f"Learner ID {learner_id} does not exist.")

    learner_withdrawal_date = learner.withdrawal_date
    learner_status = learner.learner_status
    if learner_status == "Withdrawn" and learner_withdrawal_date is None:
        raise ValueError(
            f"Learner ID {learner_id} is withdrawn but has no withdrawal date."
        )

    absence_count = 0
    attended_sessions = 0
    present_sessions = 0
    absent_sessions = 0
    late_sessions = 0
    excused_sessions = 0
    applicable_sessions = 0
    last_allocation_batch_id = None
    current_absence_batch_id = None
    last_attendance_date = None
    last_attendance_status = None
    allocations = get_learner_batch_allocations(learner_id)
    if not allocations and learner.batch_id is not None:
        raise ValueError(f"Learner ID {learner_id} has no batch allocation history.")

    for attendance in list_attendance_by_learner_id(learner_id):
        attendance_status = attendance.attendance_status
        session_id = attendance.session_id
        session = search_session(session_id)
        if session is None:
            raise ValueError(f"Session ID {session_id} does not exist.")

        session_batch_id = session.batch_id
        session_date = session.session_start_date
        session_status = session.session_status
        attendance_finalized = session.attendance_finalized

        allocation_matches = any(
            allocation.batch_id == session_batch_id
            and allocation.assigned_from <= session_date
            and (
                allocation.assigned_to is None
                or session_date < allocation.assigned_to
            )
            for allocation in allocations
        )
        if not allocation_matches:
            continue
        if batch_id is not None and session_batch_id != batch_id:
            continue
        if session_status != "Completed":
            continue
        if not attendance_finalized:
            continue
        if (
            learner_status == "Withdrawn"
            and session_date >= learner_withdrawal_date
        ):
            continue

        # A batch transfer starts a new absence streak for the learner.
        if (
            last_allocation_batch_id is not None
            and session_batch_id != last_allocation_batch_id
        ):
            absence_count = 0
        last_allocation_batch_id = session_batch_id

        if attendance_status == "Excused":
            excused_sessions += 1
            continue

        applicable_sessions += 1
        last_attendance_date = session_date
        last_attendance_status = attendance_status
        if attendance_status == "Absent":
            absent_sessions += 1
            absence_count += 1
            current_absence_batch_id = session_batch_id
        elif attendance_status == "Present":
            present_sessions += 1
            attended_sessions += 1
            absence_count = 0
            current_absence_batch_id = None
        elif attendance_status == "Late":
            late_sessions += 1
            attended_sessions += 1
            absence_count = 0
            current_absence_batch_id = None

    attendance_percentage = (
        attended_sessions / applicable_sessions * 100
        if applicable_sessions
        else None
    )

    return {
        "learner_id": learner_id,
        "applicable_sessions": applicable_sessions,
        "attended_sessions": attended_sessions,
        "present_sessions": present_sessions,
        "absent_sessions": absent_sessions,
        "late_sessions": late_sessions,
        "excused_sessions": excused_sessions,
        "attendance_status_summary": {
            "Present": present_sessions,
            "Absent": absent_sessions,
            "Late": late_sessions,
            "Excused": excused_sessions,
        },
        "attendance_percentage": attendance_percentage,
        "current_absence_streak": absence_count,
        "current_absence_batch_id": current_absence_batch_id,
        "last_attendance_date": last_attendance_date,
        "last_attendance_status": last_attendance_status,
    }

def calculate_batch_attendance_summary(batch_id:int)->dict:
    """Calculates attendance totals and percentages for a batch.

    Args:
        batch_id (int): Value for batch id.

    Returns:
        dict: A dictionary containing the calculated summary or report fields.
    """
    batch =  search_batch(batch_id)
    if batch is None:
        raise ValueError(f"Batch ID {batch_id} does not exist.")
    learners = list_learners_ever_in_batch(batch_id)

    total_attended_sessions = 0
    total_applicable_sessions = 0
    for learner in learners:
        attendance_report = calculate_learner_attendance(learner.learner_id, batch_id=batch_id)
        total_attended_sessions+=attendance_report['attended_sessions']
        total_applicable_sessions+=attendance_report['applicable_sessions']

    if total_applicable_sessions!=0:
        batch_attendance_percentage = (total_attended_sessions/total_applicable_sessions)*100
    else:
        batch_attendance_percentage = None

    return {
        "batch_id":batch_id,
        "learner_count":len(learners),
        "total_applicable_sessions":total_applicable_sessions,
        "total_attended_sessions":total_attended_sessions,
        "attendance_percentage": batch_attendance_percentage
    }


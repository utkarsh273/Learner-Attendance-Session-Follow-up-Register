import pandas as pd

from attendance_register.repositories.batch_repository import search_batch
from attendance_register.repositories.learner_repository import list_learners_ever_in_batch
from attendance_register.repositories.sessions_repository import list_sessions_by_batch
from attendance_register.services.attendance_service import calculate_learner_attendance

ATTENDANCE_STATUSES = ("Present", "Absent", "Late", "Excused")


def generate_batch_attendance_report(batch_id: int) -> dict:
    """Builds an attendance report for one batch.

    Args:
        batch_id (int): Value for batch id.

    Returns:
        dict: A dictionary containing the calculated summary or report fields.
    """
    batch = search_batch(batch_id)
    if batch is None:
        raise ValueError(f"Batch ID {batch_id} does not exist.")

    learners = list_learners_ever_in_batch(batch_id)
    sessions = list_sessions_by_batch(batch_id)
    learner_summaries = [
        calculate_learner_attendance(learner.learner_id, batch_id=batch_id)
        for learner in learners
    ]

    percentages = [
        summary["attendance_percentage"]
        for summary in learner_summaries
        if summary["attendance_percentage"] is not None
    ]
    average_attendance_percentage = (
        float(pd.Series(percentages, dtype="float64").mean())
        if percentages
        else None
    )

    status_frame = pd.DataFrame(
        [summary["attendance_status_summary"] for summary in learner_summaries],
        columns=ATTENDANCE_STATUSES,
    )
    if status_frame.empty:
        attendance_status_summary = {status: 0 for status in ATTENDANCE_STATUSES}
    else:
        status_totals = status_frame.sum()
        attendance_status_summary = {
            status: int(status_totals[status]) for status in ATTENDANCE_STATUSES
        }

    return {
        "batch_id": batch_id,
        "batch_name": batch.batch_name,
        "total_learners": len(learners),
        "total_sessions": len(sessions),
        "completed_sessions": sum(session.session_status == "Completed" for session in sessions),
        "average_attendance_percentage": average_attendance_percentage,
        "attendance_status_summary": attendance_status_summary,
    }

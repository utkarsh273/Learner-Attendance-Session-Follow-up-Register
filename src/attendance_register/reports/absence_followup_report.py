from attendance_register.repositories.batch_repository import search_batch
from attendance_register.repositories.followup_repository import list_followups
from attendance_register.repositories.learner_repository import search_learner


def generate_absence_followup_report(batch_id: int | None = None) -> list[dict]:
    """Builds a follow-up report for learners with consecutive absences.

    Args:
        batch_id (int | None): Value for batch id.

    Returns:
        list[dict]: A list of follow-up report rows.
    """
    if batch_id is not None and search_batch(batch_id) is None:
        raise ValueError(f"Batch ID {batch_id} does not exist.")

    report_rows = []
    for followup in list_followups():
        followup_id = followup.followup_id
        learner_id = followup.learner_id
        row_batch_id = followup.batch_id
        absence_count = followup.absence_count
        last_attendance_date = followup.last_attendance_date
        followup_status = followup.followup_status

        if batch_id is not None and row_batch_id != batch_id:
            continue
        if followup_status == "Resolved":
            continue

        learner = search_learner(learner_id)
        if learner is None:
            raise ValueError(f"Learner ID {learner_id} for follow-up {followup_id} does not exist.")
        if learner.learner_status == "Withdrawn":
            continue

        batch = search_batch(row_batch_id)
        if batch is None:
            raise ValueError(f"Batch ID {row_batch_id} for follow-up {followup_id} does not exist.")

        report_rows.append({
            "followup_id": followup_id,
            "learner_id": learner_id,
            "learner_name": learner.name,
            "batch_id": row_batch_id,
            "batch_name": batch.batch_name,
            "consecutive_absence_count": absence_count,
            "last_attendance_date": last_attendance_date,
            "followup_status": followup_status,
        })

    return sorted(
        report_rows,
        key=lambda row: (row["batch_name"], row["learner_name"], row["followup_id"]),
    )

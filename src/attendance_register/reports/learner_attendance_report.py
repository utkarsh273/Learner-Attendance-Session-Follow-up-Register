from attendance_register.repositories.batch_repository import search_batch
from attendance_register.repositories.learner_repository import search_learner
from attendance_register.services.attendance_service import calculate_learner_attendance


def generate_learner_attendance_report(learner_id: int) -> dict:
    """Builds an attendance history and summary for one learner.

    Args:
        learner_id (int): Value for learner id.

    Returns:
        dict: A dictionary containing the calculated summary or report fields.
    """
    learner = search_learner(learner_id)
    if learner is None:
        raise ValueError(f"Learner ID {learner_id} does not exist.")

    batch_id = learner.batch_id
    batch = search_batch(batch_id) if batch_id is not None else None
    attendance = calculate_learner_attendance(learner_id)

    return {
        "learner_name": learner.name,
        "learner_id": learner.learner_id,
        "batch_id": batch_id,
        "batch_name": batch.batch_name if batch is not None else None,
        "total_applicable_sessions": attendance["applicable_sessions"],
        "present_sessions": attendance["present_sessions"],
        "late_sessions": attendance["late_sessions"],
        "absent_sessions": attendance["absent_sessions"],
        "attendance_percentage": attendance["attendance_percentage"],
    }

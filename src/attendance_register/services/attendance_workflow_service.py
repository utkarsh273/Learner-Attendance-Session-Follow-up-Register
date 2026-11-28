from attendance_register.repositories.attendance_repository import record_attendance
from attendance_register.repositories.attendance_repository import (
    finalize_session_attendance as finalize_session_attendance_records,
    reopen_session_attendance as reopen_session_attendance_records,
)
from attendance_register.services.followup_service import check_and_create_followup
from attendance_register.services.attendance_import_service import import_attendance_csv

def record_attendance_with_followup(learner_id: int, session_id: int, status: str) -> tuple[int, int | None]:
    """Records attendance and checks whether it should create a follow-up.

    Args:
        learner_id (int): Value for learner id.
        session_id (int): Value for session id.
        status (str): Value for status.

    Returns:
        tuple[int, int | None]: The generated ID of the created record.
    """
    attendance_id = record_attendance(learner_id, session_id, status)
    followup_id = check_and_create_followup(learner_id)
    return attendance_id, followup_id

def import_attendance_with_followup(csv_path: str) -> dict:
    """Imports attendance from CSV and checks imported learners for follow-ups.

    Args:
        csv_path (str): Value for csv path.

    Returns:
        dict: A report dictionary containing import counts, validation errors, and import status.
    """
    report = import_attendance_csv(csv_path)
    report["followups_created"] = []

    if report.get("import_aborted", False):
        return report

    for learner_id in report.get("imported_learner_ids", []):
        followup_id = check_and_create_followup(learner_id)

        if followup_id is not None:
            report["followups_created"].append({
                "learner_id": learner_id,
                "followup_id": followup_id,
            })

    return report


def finalize_session_attendance(session_id: int) -> dict:
    """Finalizes a session roster and checks the affected learners for follow-ups.

    Args:
        session_id (int): Session whose attendance is being finalized.

    Returns:
        dict: Finalization status, generated absences, and created follow-up IDs.
    """
    learner_ids, absent_rows_added = finalize_session_attendance_records(session_id)
    followups_created = []
    for learner_id in learner_ids:
        followup_id = check_and_create_followup(learner_id)
        if followup_id is not None:
            followups_created.append(
                {"learner_id": learner_id, "followup_id": followup_id}
            )
    return {
        "session_id": session_id,
        "attendance_finalized": True,
        "absent_rows_added": absent_rows_added,
        "followups_created": followups_created,
    }


def reopen_session_attendance(session_id: int) -> None:
    """Reopens finalized attendance so staff can correct it and finalize again.

    Args:
        session_id (int): Session whose attendance should be reopened.

    Returns:
        None: Clears the finalization flag on the session.
    """
    reopen_session_attendance_records(session_id)

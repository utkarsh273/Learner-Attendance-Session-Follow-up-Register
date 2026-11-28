from attendance_register.repositories import sessions_repository as sr
from attendance_register.models import Session
from attendance_register.services.attendance_workflow_service import (
    finalize_session_attendance as finalize_attendance_workflow,
    reopen_session_attendance as reopen_attendance_workflow,
)

def delete_session(session_id: int) -> None:
    """Deletes a session when it has no attendance records.

    Args:
        session_id (int): Session record to delete.

    Returns:
        None: Delegates safe deletion to the session repository.
    """
    sr.delete_session(session_id)


def create_session(batch_id:int,session_date:str,session_topic:str,session_timing:str,trainer_name:str|None = None)->int:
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
    return sr.create_session(batch_id, session_date, session_topic, session_timing, trainer_name)

def list_sessions() -> list[Session]:
    """Returns sessions data.

    Args:
        None.

    Returns:
        list[tuple]: A list of matching rows; empty when there are no matches.
    """
    return sr.list_sessions()

def list_sessions_by_batch(batch_id: int) -> list[Session]:
    """Returns sessions by batch data.

    Args:
        batch_id (int): Value for batch id.

    Returns:
        list[tuple]: A list of matching rows; empty when there are no matches.
    """
    return sr.list_sessions_by_batch(batch_id)

def list_sessions_by_date(session_date: str) -> list[Session]:
    """Returns sessions by date data.

    Args:
        session_date (str): Value for session date.

    Returns:
        list[tuple]: A list of matching rows; empty when there are no matches.
    """
    return sr.list_sessions_by_date(session_date)

def list_sessions_by_batch_and_date(batch_id: int, session_date: str) -> list[Session]:
    """Returns sessions by batch and date data.

    Args:
        batch_id (int): Value for batch id.
        session_date (str): Value for session date.

    Returns:
        list[tuple]: A list of matching rows; empty when there are no matches.
    """
    return sr.list_sessions_by_batch_and_date(batch_id, session_date)

def search_session(session_id: int) -> Session | None:
    """Searches for session data.

    Args:
        session_id (int): Value for session id.

    Returns:
        tuple | None: The matching database row or record, or None when no match exists.
    """
    return sr.search_session(session_id)

def search_sessions_by_topic(topic: str) -> list[Session]:
    """Searches for sessions by topic data.

    Args:
        topic (str): Value for topic.

    Returns:
        list[tuple]: The matching database row or record, or None when no match exists.
    """
    return sr.search_sessions_by_topic(topic)
    
def update_session_status(session_id: int, status: str) -> None:
    """Updates session status data.

    Args:
        session_id (int): Value for session id.
        status (str): Value for status.

    Returns:
        None: None; performs the requested operation or assertions.
    """
    sr.update_session_status(session_id, status)

def update_session(
    session_id: int,
    batch_id: int,
    session_topic: str,
    session_timing: str,
    session_date: str,
    trainer_name: str | None,
    status: str,
) -> None:
    """Updates all editable session details in one repository operation.

    Args:
        session_id (int): Session being edited.
        batch_id (int): Batch assigned to the session.
        session_topic (str): Updated topic.
        session_timing (str): Updated timing.
        session_date (str): Updated ISO session date.
        trainer_name (str | None): Updated trainer name.
        status (str): Updated status.

    Returns:
        None: Delegates the atomic session update to the repository.
    """
    sr.update_session(
        session_id,
        batch_id,
        session_topic,
        session_timing,
        session_date,
        trainer_name,
        status,
    )

def update_session_batch(session_id: int, batch_id: int) -> None:
    """Moves a session with no attendance to another active batch.

    Args:
        session_id (int): Session whose batch is changing.
        batch_id (int): Active batch receiving the session.

    Returns:
        None: Delegates the validated batch update to the repository.
    """
    sr.update_session_batch(session_id, batch_id)

def update_session_topic(session_id: int, topic: str) -> None:
    """Updates session topic data.

    Args:
        session_id (int): Value for session id.
        topic (str): Value for topic.

    Returns:
        None: None; performs the requested operation or assertions.
    """
    sr.update_session_topic(session_id, topic)

def update_session_start_date(session_id: int, session_date: str) -> None:
    """Updates session start date data.

    Args:
        session_id (int): Value for session id.
        session_date (str): Value for session date.

    Returns:
        None: None; performs the requested operation or assertions.
    """
    sr.update_session_start_date(session_id, session_date)

def update_session_timing(session_id: int, timing: str) -> None:
    """Updates session timing data.

    Args:
        session_id (int): Value for session id.
        timing (str): Value for timing.

    Returns:
        None: None; performs the requested operation or assertions.
    """
    sr.update_session_timing(session_id, timing)    

def update_trainer_name(session_id: int, trainer_name: str | None) -> None:
    """Updates trainer name data.

    Args:
        session_id (int): Value for session id.
        trainer_name (str | None): Value for trainer name.

    Returns:
        None: None; performs the requested operation or assertions.
    """
    sr.update_trainer_name(session_id, trainer_name)


def finalize_session_attendance(session_id: int) -> dict:
    """Finalizes a completed session's attendance and checks follow-up rules.

    Args:
        session_id (int): Session whose attendance should be finalized.

    Returns:
        dict: Finalization results, including added absences and follow-ups.
    """
    return finalize_attendance_workflow(session_id)


def reopen_session_attendance(session_id: int) -> None:
    """Reopens finalized attendance for corrections.

    Args:
        session_id (int): Session whose attendance should be reopened.

    Returns:
        None: Clears the session's finalization flag.
    """
    reopen_attendance_workflow(session_id)

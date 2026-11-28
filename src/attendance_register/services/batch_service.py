from attendance_register.repositories import batch_repository as br
from attendance_register.models import Batch


def delete_batch(batch_id: int) -> None:
    """Deletes a batch when no learners or history reference it.

    Args:
        batch_id (int): Batch record to delete.

    Returns:
        None: Delegates safe deletion to the batch repository.
    """
    br.delete_batch(batch_id)


def create_batch(batch_name: str, batch_timing: str, start_date: str) -> int:
    """Creates a batch record and returns its generated ID.

    Args:
        batch_name (str): Value for batch name.
        batch_timing (str): Value for batch timing.
        start_date (str): Value for start date.

    Returns:
        int: The generated ID of the created record.
    """
    return br.create_batch(batch_name, batch_timing, start_date)


def update_batch_status(status: str, batch_id: int) -> None:
    """Updates batch status data.

    Args:
        status (str): Value for status.
        batch_id (int): Value for batch id.

    Returns:
        None: None; performs the requested operation or assertions.
    """
    br.update_batch_status(status, batch_id)


def list_batches() -> list[Batch]:
    """Returns batches data.

    Args:
        None.

    Returns:
        list[tuple]: A list of matching rows; empty when there are no matches.
    """
    return br.list_batches()


def search_batch(batch_id: int) -> Batch | None:
    """Searches for batch data.

    Args:
        batch_id (int): Value for batch id.

    Returns:
        tuple | None: The matching database row or record, or None when no match exists.
    """
    return br.search_batch(batch_id)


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
    br.update_batch(
        batch_id=batch_id,
        batch_name=batch_name,
        batch_timing=batch_timing,
        start_date=start_date,
        batch_status=batch_status,
    )


def update_batch_name(batch_id: int, batch_name: str) -> None:
    """Updates batch name data.

    Args:
        batch_id (int): Value for batch id.
        batch_name (str): Value for batch name.

    Returns:
        None: None; performs the requested operation or assertions.
    """
    br.update_batch_name(batch_id, batch_name)


def update_batch_timing(batch_id: int, batch_timing: str) -> None:
    """Updates batch timing data.

    Args:
        batch_id (int): Value for batch id.
        batch_timing (str): Value for batch timing.

    Returns:
        None: None; performs the requested operation or assertions.
    """
    br.update_batch_timing(batch_id, batch_timing)


def update_batch_start_date(batch_id: int, start_date: str) -> None:
    """Updates batch start date data.

    Args:
        batch_id (int): Value for batch id.
        start_date (str): Value for start date.

    Returns:
        None: None; performs the requested operation or assertions.
    """
    br.update_batch_start_date(batch_id, start_date)



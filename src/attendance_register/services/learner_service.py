from attendance_register.repositories import learner_repository as lr
from attendance_register.models import Learner


def delete_learner(learner_id: int) -> None:
    """Deletes a learner when no attendance or historical records reference them.

    Args:
        learner_id (int): Learner record to delete.

    Returns:
        None: Delegates safe deletion to the learner repository.
    """
    lr.delete_learner(learner_id)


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
    return lr.register_learner(
        name=name,
        batch_id=batch_id,
        email=email,
        contact=contact,
        assigned_from=assigned_from,
    )


def assign_learner_to_batch(
    learner_id: int, batch_id: int, assigned_from: str | None = None
) -> None:
    """Assigns an eligible unassigned learner to an active batch.

    Args:
        learner_id (int): Value for learner id.
        batch_id (int): Value for batch id.
        assigned_from (str | None): Optional batch assignment start date.

    Returns:
        None: None; performs the requested operation or assertions.
    """
    lr.assign_learner_to_batch(learner_id, batch_id, assigned_from)


def change_learner_batch(
    learner_id: int, new_batch_id: int, effective_date: str
) -> None:
    """Transfers a learner to another batch from an effective date onward.

    Args:
        learner_id (int): Learner being transferred.
        new_batch_id (int): Active batch receiving the learner.
        effective_date (str): ISO date when the transfer takes effect.

    Returns:
        None: Updates the current batch and preserves allocation history.
    """
    lr.change_learner_batch(learner_id, new_batch_id, effective_date)


def update_learner_status(status: str, learner_id: int) -> None:
    """Updates learner status data.

    Args:
        status (str): Value for status.
        learner_id (int): Value for learner id.

    Returns:
        None: None; performs the requested operation or assertions.
    """
    lr.update_learner_status(status, learner_id)


def update_learner_name(learner_id: int, name: str) -> None:
    """Updates learner name data.

    Args:
        learner_id (int): Value for learner id.
        name (str): Value for name.

    Returns:
        None: None; performs the requested operation or assertions.
    """
    lr.update_learner_name(learner_id, name)


def update_learner_email(learner_id: int, email: str | None) -> None:
    """Updates learner email data.

    Args:
        learner_id (int): Value for learner id.
        email (str | None): Value for email.

    Returns:
        None: None; performs the requested operation or assertions.
    """
    lr.update_learner_email(learner_id, email)


def update_learner_contact(learner_id: int, contact: str | None) -> None:
    """Updates learner contact data.

    Args:
        learner_id (int): Value for learner id.
        contact (str | None): Value for contact.

    Returns:
        None: None; performs the requested operation or assertions.
    """
    lr.update_learner_contact(learner_id, contact)


def list_learners() -> list[Learner]:
    """Returns learners data.

    Args:
        None.

    Returns:
        list[tuple]: A list of matching rows; empty when there are no matches.
    """
    return lr.list_learners()


def search_learner(learner_id: int) -> Learner | None:
    """Searches for learner data.

    Args:
        learner_id (int): Value for learner id.

    Returns:
        tuple | None: The matching database row or record, or None when no match exists.
    """
    return lr.search_learner(learner_id)


def search_learners_by_name(name: str) -> list[Learner]:
    """Searches for learners by name data.

    Args:
        name (str): Value for name.

    Returns:
        list[tuple]: The matching database row or record, or None when no match exists.
    """
    return lr.search_learners_by_name(name)


def list_learners_by_batch(batch_id: int) -> list[Learner]:
    """Returns learners by batch data.

    Args:
        batch_id (int): Value for batch id.

    Returns:
        list[tuple]: A list of matching rows; empty when there are no matches.
    """
    return lr.list_learners_by_batch(batch_id)


def withdraw_learner(learner_id: int, withdrawal_date: str) -> None:
    """Marks a learner withdrawn and resolves their pending follow-ups.

    Args:
        learner_id (int): Value for learner id.
        withdrawal_date (str): Value for withdrawal date.

    Returns:
        None: None; performs the requested operation or assertions.
    """
    lr.withdraw_learner(learner_id, withdrawal_date)

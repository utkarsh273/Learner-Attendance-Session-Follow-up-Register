from datetime import date

LEARNER_STATUSES = frozenset({"Active", "On Hold", "Withdrawn", "Completed"})
BATCH_STATUSES = frozenset({"Active", "On Hold", "Completed"})
SESSION_STATUSES = frozenset({"Active", "On Hold", "Completed"})
ATTENDANCE_STATUSES = frozenset({"Absent", "Present", "Late", "Excused"})
FOLLOWUP_STATUSES = frozenset(
    {"Pending", "Contacted", "Response Received", "Resolved", "No Response"}
)


def validate_non_empty_text(value: str, field_name: str) -> str:
    """Validates non empty text and returns its normalized value.

    Args:
        value (str): Value for value.
        field_name (str): Value for field name.

    Returns:
        str: The validated and normalized input value.
    """
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} cannot be empty.")
    return value.strip()


def validate_optional_text(value: str | None, field_name: str) -> str | None:
    """Validates optional text and returns its normalized value.

    Args:
        value (str | None): Value for value.
        field_name (str): Value for field name.

    Returns:
        str | None: The validated and normalized input value.
    """
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be text or None.")
    value = value.strip()
    return value or None


def validate_iso_date(value: str, field_name: str = "Date") -> str:
    """Validates iso date and returns its normalized value.

    Args:
        value (str): Value for value.
        field_name (str): Value for field name.

    Returns:
        str: The validated and normalized input value.
    """
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must use YYYY-MM-DD format.")
    try:
        parsed_date = date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"{field_name} must use YYYY-MM-DD format.") from exc
    if parsed_date.isoformat() != value:
        raise ValueError(f"{field_name} must use YYYY-MM-DD format.")
    return value


def validate_optional_iso_date(
    value: str | None,
    field_name: str = "Date",
) -> str | None:
    """Validates optional iso date and returns its normalized value.

    Args:
        value (str | None): Value for value.
        field_name (str): Value for field name.

    Returns:
        str | None: The validated and normalized input value.
    """
    if value is None:
        return None
    return validate_iso_date(value, field_name)


def validate_positive_integer(value: int | str, field_name: str = "ID") -> int:
    """Validates positive integer and returns its normalized value.

    Args:
        value (int | str): Value for value.
        field_name (str): Value for field name.

    Returns:
        int: The validated and normalized input value.
    """
    if isinstance(value, bool):
        raise ValueError(f"{field_name} must be a positive integer.")
    try:
        integer_value = int(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field_name} must be a positive integer.") from exc
    if integer_value <= 0 or (isinstance(value, float) and value != integer_value):
        raise ValueError(f"{field_name} must be a positive integer.")
    return integer_value


def validate_choice(value: str, allowed_values: frozenset[str], field_name: str) -> str:
    """Validates choice and returns its normalized value.

    Args:
        value (str): Value for value.
        allowed_values (frozenset[str]): Value for allowed values.
        field_name (str): Value for field name.

    Returns:
        str: The validated and normalized input value.
    """
    if not isinstance(value, str):
        raise ValueError(f"Invalid {field_name}: {value!r}.")
    value = value.strip()
    if value not in allowed_values:
        allowed = ", ".join(sorted(allowed_values))
        raise ValueError(f"Invalid {field_name}: {value!r}. Allowed values: {allowed}.")
    return value


def validate_learner_status(status: str) -> str:
    """Validates learner status and returns its normalized value.

    Args:
        status (str): Value for status.

    Returns:
        str: The validated and normalized input value.
    """
    return validate_choice(status, LEARNER_STATUSES, "learner status")


def validate_batch_status(status: str) -> str:
    """Validates batch status and returns its normalized value.

    Args:
        status (str): Value for status.

    Returns:
        str: The validated and normalized input value.
    """
    return validate_choice(status, BATCH_STATUSES, "batch status")


def validate_session_status(status: str) -> str:
    """Validates session status and returns its normalized value.

    Args:
        status (str): Value for status.

    Returns:
        str: The validated and normalized input value.
    """
    return validate_choice(status, SESSION_STATUSES, "session status")


def validate_attendance_status(status: str) -> str:
    """Validates attendance status and returns its normalized value.

    Args:
        status (str): Value for status.

    Returns:
        str: The validated and normalized input value.
    """
    return validate_choice(status, ATTENDANCE_STATUSES, "attendance status")


def validate_followup_status(status: str) -> str:
    """Validates followup status and returns its normalized value.

    Args:
        status (str): Value for status.

    Returns:
        str: The validated and normalized input value.
    """
    return validate_choice(status, FOLLOWUP_STATUSES, "follow-up status")
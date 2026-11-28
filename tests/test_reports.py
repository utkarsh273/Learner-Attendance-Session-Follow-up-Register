from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
sys.path.insert(0, str(SRC_DIR))

from attendance_register.reports.data_validation_report import (
    build_data_validation_report,
)


def test_counts_invalid_rows_once_when_a_row_has_multiple_errors() -> None:
    """Checks that a row with multiple validation errors is counted once.

    Args:
        None.

    Returns:
        None: None; performs the requested operation or assertions.
    """
    errors = [
        {
            "row_number": 2,
            "field": "attendance_status",
            "value": "P",
            "message": "Invalid attendance status.",
        },
        {
            "row_number": 2,
            "field": "learner_id",
            "value": "abc",
            "message": "Learner ID must be a number.",
        },
        {
            "row_number": 4,
            "field": "session_id",
            "value": 999,
            "message": "Session ID does not exist.",
        },
    ]

    report = build_data_validation_report(rows_checked=5, errors=errors)

    assert report["rows_checked"] == 5
    assert report["valid_rows"] == 3
    assert report["invalid_rows"] == 2
    assert report["errors"] == errors


def test_all_rows_are_valid_when_there_are_no_errors() -> None:
    """Checks that a validation report marks all rows valid when there are no errors.

    Args:
        None.

    Returns:
        None: None; performs the requested operation or assertions.
    """
    report = build_data_validation_report(rows_checked=4, errors=[])

    assert report["rows_checked"] == 4
    assert report["valid_rows"] == 4
    assert report["invalid_rows"] == 0
    assert report["errors"] == []


def main() -> None:
    """Runs this script or test module.

    Args:
        None.

    Returns:
        None: None; performs the requested operation or assertions.
    """
    test_counts_invalid_rows_once_when_a_row_has_multiple_errors()
    test_all_rows_are_valid_when_there_are_no_errors()
    print("All data validation report checks passed.")


if __name__ == "__main__":
    main()

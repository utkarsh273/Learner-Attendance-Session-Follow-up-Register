from pathlib import Path
import csv
import sys
import tempfile

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
sys.path.insert(0, str(SRC_DIR))

from attendance_register.repositories.attendance_repository import list_attendance
from attendance_register.services.attendance_import_service import (
    CSV_HEADERS,
    export_attendance_csv,
)


def test_export_matches_original_database_attendance() -> None:
    """Checks that the exported CSV matches attendance in the project database.

    Args:
        None.

    Returns:
        None: None; performs the requested operation or assertions.
    """
    attendance_records = list_attendance()
    expected_rows = [
        {
            "learner_id": str(record[2]),
            "session_id": str(record[3]),
            "attendance_status": record[5],
        }
        for record in attendance_records
    ]

    with tempfile.TemporaryDirectory() as temp_dir:
        csv_path = Path(temp_dir) / "attendance_export.csv"
        export_attendance_csv(str(csv_path))

        with csv_path.open(mode="r", newline="", encoding="utf-8-sig") as file:
            reader = csv.DictReader(file)
            exported_rows = list(reader)
            exported_headers = reader.fieldnames

    assert exported_headers == list(CSV_HEADERS)
    assert exported_rows == expected_rows
    print(f"Verified {len(exported_rows)} exported attendance row(s) from the project database.")


def main() -> None:
    """Runs this script or test module.

    Args:
        None.

    Returns:
        None: None; performs the requested operation or assertions.
    """
    test_export_matches_original_database_attendance()
    print("Original database attendance export check passed.")


if __name__ == "__main__":
    main()
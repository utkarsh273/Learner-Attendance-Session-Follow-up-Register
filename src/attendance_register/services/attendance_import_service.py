import csv
from datetime import date
import sqlite3
from attendance_register.repositories.learner_repository import (
    learner_was_in_batch_on_date,
    search_learner,
)
from attendance_register.repositories.sessions_repository import search_session
from attendance_register.repositories.attendance_repository import list_attendance
from attendance_register.reports.data_validation_report import build_data_validation_report
from attendance_register.utils.database import DB_PATH, get_db_connection

CSV_HEADERS = ('learner_id','session_id','attendance_status')

def import_attendance_csv(csv_path:str)->dict:
    """Validates and imports attendance rows from a CSV file.

    Args:
        csv_path (str): Value for csv path.

    Returns:
        dict: A report dictionary containing import counts, validation errors, and import status.
    """
    errors = []
    seen_pairs = set()
    valid_rows = []
    rows_checked = 0
    with open(csv_path, mode='r', newline='',encoding='utf-8-sig') as file:
        attendance = csv.DictReader(file)
        
        attendance.fieldnames = [
            header.strip() for header in (attendance.fieldnames or [])
        ]
        actual_headers = set(attendance.fieldnames)
        duplicate_headers = {
            header for header in attendance.fieldnames
            if attendance.fieldnames.count(header) > 1
        }
        expected_headers = set(CSV_HEADERS)

        missing = expected_headers - actual_headers
        unexpected = actual_headers - expected_headers

        missing_text = ", ".join(sorted(missing)) or "none"
        unexpected_text = ", ".join(sorted(unexpected)) or "none"
        duplicate_text = ", ".join(sorted(duplicate_headers)) or "none"
        if missing or unexpected or duplicate_headers:
            errors.append({
                "row_number": None,
                "field": "header",
                "value": attendance.fieldnames,
                "message": (
                                f"Header mismatch. Missing columns: {missing_text}. "
                                f"Unexpected columns: {unexpected_text}. "
                                f"Duplicate columns: {duplicate_text}."
                           ),
            })
            report = build_data_validation_report(rows_checked=0, errors=errors)
            report["imported_rows"] = 0
            report["import_aborted"] = True
            return report
        
        for line_num,row in enumerate(attendance,start=2):
            rows_checked+=1
            if None in row:
                errors.append({
                    'row_number': line_num,
                    'field': 'EXTRA_COLUMNS',
                    'value': row[None],
                    'message': 'Row has more columns than header'
                })
                continue

            if None in row.values():
                missing_cols = [key for key,value in row.items() if value is None]

                errors.append(
                    {
                        'row_number':line_num,
                        'field':', '.join(missing_cols),
                        'value':None,
                        'message': 'Missing trailling columns'
                    }
                )
                continue
            
            raw_learner_id = (row['learner_id'] or "").strip()
            try:
                learner_id = int(raw_learner_id)
            except ValueError:
                errors.append(
                    {
                        'row_number':line_num,
                        'field':'learner_id',
                        'value':raw_learner_id,
                        'message': 'Learner ID must be number'
                    }
                )                
                continue
            
            raw_session_id = (row['session_id'] or "").strip()
            try:
                session_id = int(raw_session_id)
            except ValueError:
                errors.append(
                    {
                        'row_number':line_num,
                        'field':'session_id',
                        'value':raw_session_id,
                        'message': 'Session ID must be number'
                    }
                )                
                continue

            learner = search_learner(learner_id)
            if learner is None:
                errors.append({
                    "row_number": line_num,
                    "field": "learner_id",
                    "value": raw_learner_id,
                    "message": f"Learner ID {learner_id} does not exist.",
                })
                continue
            
            session = search_session(session_id)
            if session is None:
                errors.append({
                    "row_number": line_num,
                    "field": "session_id",
                    "value": raw_session_id,
                    "message": f"Session ID {session_id} does not exist.",
                })
                continue
            
            session_batch_id = session.batch_id
            session_date = session.session_start_date
            if session.attendance_finalized:
                errors.append({
                    "row_number": line_num,
                    "field": "session_id",
                    "value": raw_session_id,
                    "message": "Attendance is finalized for this session.",
                })
                continue
            try:
                parsed_session_date = date.fromisoformat(session_date)
            except (TypeError, ValueError):
                errors.append({
                    "row_number": line_num,
                    "field": "session_start_date",
                    "value": session_date,
                    "message": "Session date must use YYYY-MM-DD format.",
                })
                continue
            if parsed_session_date.isoformat() != session_date:
                errors.append({
                    "row_number": line_num,
                    "field": "session_start_date",
                    "value": session_date,
                    "message": "Session date must use YYYY-MM-DD format.",
                })
                continue
            if not learner_was_in_batch_on_date(
                learner_id, session_batch_id, session_date
            ):
                errors.append({
                    "row_number": line_num,
                    "field": "batch_id",
                    "value": {
                        "session_batch_id": session_batch_id,
                    },
                    "message": "Learner is not assigned to the session's batch.",
                })
                continue
            if (
                learner.learner_status == "Withdrawn"
                and learner.withdrawal_date is None
            ):
                errors.append({
                    "row_number": line_num,
                    "field": "withdrawal_date",
                    "value": None,
                    "message": "Withdrawn learner has no withdrawal date.",
                })
                continue
            if (
                learner.learner_status == "Withdrawn"
                and learner.withdrawal_date
                and session_date >= learner.withdrawal_date
            ):
                errors.append({
                    "row_number": line_num,
                    "field": "learner_id",
                    "value": raw_learner_id,
                    "message": "Attendance cannot be imported on or after the learner's withdrawal date.",
                })
                continue
            
            attendance_status = (row['attendance_status'] or "").strip()
            if attendance_status not in {"Present", "Absent", "Late", "Excused"}:
                errors.append(
                    {
                        'row_number':line_num,
                        'field':'attendance_status',
                        'value':attendance_status,
                        'message': 'Allowed values: Present, Absent, Late, Excused'
                    }
                )               
                continue

            pair = (learner_id,session_id)
            if pair in seen_pairs:
                errors.append({
                "row_number": line_num,
                "field": "learner_id, session_id",
                "value": {
                            "learner_id": learner_id,
                            "session_id": session_id,
                        },
                "message": "Duplicate learner-session row in CSV.",
                })
                continue
            seen_pairs.add(pair)
            
            valid_rows.append({
                "row_number": line_num,
                "batch_id": session_batch_id,
                "learner_id": learner_id,
                "session_id": session_id,
                "attendance_date": session_date,
                "attendance_status": attendance_status,
            })

    if errors:
        report = build_data_validation_report(rows_checked, errors)
        report["imported_rows"] = 0
        report["import_aborted"] = True
        return report

    current_row = None
    try:
        with get_db_connection(DB_PATH) as connection:
            for current_row in valid_rows:
                connection.execute(
                    """
                    INSERT INTO attendance (
                        batch_id, learner_id, session_id,
                        attendance_date, attendance_status
                    )
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        current_row["batch_id"],
                        current_row["learner_id"],
                        current_row["session_id"],
                        current_row["attendance_date"],
                        current_row["attendance_status"],
                    ),
                )
    except sqlite3.Error as error:
        errors.append({
            "row_number": current_row["row_number"] if current_row else None,
            "field": "learner_id, session_id",
            "value": (
                {
                    "learner_id": current_row["learner_id"],
                    "session_id": current_row["session_id"],
                }
                if current_row
                else None
            ),
            "message": str(error),
        })
        report = build_data_validation_report(rows_checked, errors)
        report["imported_rows"] = 0
        report["import_aborted"] = True
        report["imported_learner_ids"] = []
        return report

    report = build_data_validation_report(rows_checked, errors)
    report["imported_rows"] = len(valid_rows)
    report["import_aborted"] = False
    report["imported_learner_ids"] = sorted(
        {row["learner_id"] for row in valid_rows}
    )
    return report


def export_attendance_csv(csv_path:str):
    """Writes attendance records to a CSV file.

    Args:
        csv_path (str): Value for csv path.

    Returns:
        None: None; writes the CSV header and attendance records to csv_path.
    """
    attendance = list_attendance()

    with open(csv_path,mode='w',newline='',encoding='utf-8-sig') as file:
        writer = csv.DictWriter(file, fieldnames=CSV_HEADERS)

        writer.writeheader()
        writer.writerows(
            {
                "learner_id": row.learner_id,
                "session_id": row.session_id,
                "attendance_status": row.attendance_status,
            }
            for row in attendance
        )


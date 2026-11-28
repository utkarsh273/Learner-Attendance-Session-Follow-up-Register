# Learner Attendance & Session Follow-up Register

A Python and SQLite project for managing learners, batches, training sessions, attendance, follow-ups, and operational reports.

## Current status

The project includes a browser-accessible Streamlit interface connected to its repository/service layers and SQLite database.

## Current capabilities

- Register, search, list, and update learners; assign learners to batches and transfer them while retaining dated batch history.
- Delete a learner when no attendance has been recorded; the learner's follow-ups and batch-allocation history are removed, while shared batches remain.
- Track learner withdrawal dates: setting status to `Withdrawn` saves the effective date; changing status back to `Active`, `On Hold`, or `Completed` clears it.
- Create, list, and update batches.
- Dissolve a batch only when it has no attendance records; related sessions, follow-ups, and assignment history are removed while learners remain.
- Create and manage sessions, then finalize or reopen attendance.
- Create, search, list, and update batches and sessions.
- Record and update attendance while validating statuses and preventing duplicate learner-session records.
- Finalize attendance for completed sessions, fill missing roster entries as absent, and lock finalized records; reopen a session for corrections when needed.
- Calculate learner and batch attendance summaries and identify consecutive absence streaks.
- Create and manage follow-ups, including batch-wise and pending lists.
- Import attendance from CSV with the headers `learner_id,session_id,attendance_status`.
- Export attendance to CSV using a caller-provided output path.
- Generate data-validation reports and dashboard summary counts.
- Apply the withdrawn-learner attendance rules documented in `docs/attendance-rules.md`.
- Review learner history, attendance percentages, consecutive absences, batch summaries, and follow-up lists in the browser UI; download report CSVs.

## Technology

- Python 3.10 or newer
- SQLite (`sqlite3`, included with Python)
- Pandas (`pandas>=2.0`)
- Streamlit (`streamlit>=1.49`)
- Argon2 password hashing (`argon2-cffi>=23.1`)
- CSV file handling

## Project structure

```text
.
├── data/
│   └── attendance_register.db
├── docs/
│   ├── attendance-rules.md
│   └── database-schema.md
├── scripts/
│   ├── create_admin.py
│   └── init_db.py
├── .streamlit/
│   └── secrets.toml.example        # SMTP/auth secret placeholders only
├── src/attendance_register/
│   ├── models/
│   │   └── user.py                  # User account model
│   ├── repositories/
│   │   └── auth_service_repository.py # Authentication SQL and User mapping
│   ├── reports/
│   ├── services/
│   │   ├── auth_service.py          # Password, signup, and role policy
│   │   └── email_service.py         # Configurable SMTP verification mail
│   └── utils/
├── tests/
│   └── test_auth_service.py         # Isolated authentication tests
├── components/tab_auth/index.html  # Per-tab sign-in token storage
├── app.py                           # UI pages and application routing
├── main.py                          # Streamlit application entry point
├── README.md
├── TEST_CASES.md                    # English UI test steps and results
└── requirements.txt
```

Keep the database and exported learner data out of version control.

## Setup

From the project root, create and activate a virtual environment in PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Initialize the database

Run the initialization script from the project root:

```powershell
python .\scripts\init_db.py
```

The database is stored at `data/attendance_register.db`. Running this script against an existing database adds required tables and migrations, including the local user-account table, without dropping existing records. Back up the database before upgrading. SQLite foreign-key enforcement must be enabled on every database connection with `PRAGMA foreign_keys = ON`.

## Launch the browser application

From the project root, start the local web application:

```powershell
python -m streamlit run .\main.py
```

Streamlit opens the application in a browser at `http://localhost:8501`. If the schema has not been initialized or migrated, the page displays the initialization command. The GUI writes to the same `data/attendance_register.db` used by the Python application logic.

## Local login and permissions

The app uses its own username/password sign-in and email-verified sign-up; it does not require Google or Microsoft. Signup stores the chosen username and email address in separate database columns. Passwords use Argon2id hashes. Sign-up codes are randomly generated, expire after 10 minutes, and are invalidated after five incorrect attempts.

Before sign-up can send mail, configure SMTP and the HMAC key in Streamlit secrets. Copy the placeholder file and edit it locally:

```powershell
New-Item -ItemType Directory -Force .streamlit
Copy-Item .\.streamlit\secrets.toml.example .\.streamlit\secrets.toml
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Put the generated random string in `APP_AUTH_SECRET`. Fill `APP_SMTP_HOST`, `APP_SMTP_PORT`, `APP_SMTP_USERNAME`, `APP_SMTP_PASSWORD`, and `APP_SMTP_FROM_EMAIL` with values from your email provider. Keep the completed `secrets.toml` private; it is excluded from version control. SMTP uses TLS by default. If the provider requires implicit TLS, set `APP_SMTP_USE_SSL = "true"` and configure its SSL port. Use a provider app-password or SMTP credential, not your normal mailbox password. The application contains no fixed email credential or verification code.

Initialize the database, create `.streamlit/secrets.toml` with your own provider settings, then open the app and choose **Sign up**. Complete the first verified signup locally before sharing or exposing the app. Verify the emailed code to activate and sign in. The first account to verify becomes Admin; later public sign-ups start as Viewer. Admins can promote accounts or create Trainer/Viewer users from **User accounts**. The local `scripts/create_admin.py` script remains available only for trusted offline recovery when SMTP is unavailable.

| Role | Access |
| --- | --- |
| Admin | All pages, account management, and delete controls |
| Trainer | Overview, sessions, attendance, and reports; can update follow-ups |
| Viewer | Read-only overview and reports; can download report CSVs |

Email verification and SMTP setup are required only for self-signup. Accounts created by an existing admin are activated directly and can have an optional email address separate from the username. A sign-in token is kept in the current browser tab's `sessionStorage`, so refreshing that tab keeps the user signed in, while closing the tab and opening the app again requires sign-in. The server-side session expires after 30 days; **Sign out** immediately revokes it and returns to the sign-in screen. Admins can update usernames/access, reset passwords, disable accounts, and delete accounts from **User accounts**. Deleting an account also revokes its sessions. The last active admin cannot be disabled, demoted, or deleted. Sign out when finished; do not share accounts or passwords.

Authentication follows the project's model/repository/service structure: `User` is the account model, `auth_service_repository.py` owns all authentication SQL and maps database rows to `User` objects, and `auth_service.py` handles password hashing/verification and access rules. User listing and sign-in return `User` objects; hashes are omitted from ordinary user lookups and lists.

This local login is intended for a trusted, single-server deployment. Before exposing the app publicly, use HTTPS and a production deployment with protected secrets, backups, and suitable access controls.

## Run the project checks

From the project root, run:

```powershell
python .\tests\run_project_tests.py
python -m unittest discover -s tests -p test_auth_service.py -v
```

The auth unit suite uses temporary SQLite databases and does not alter the project database. The UI test steps and recorded UI results are in `TEST_CASES.md`. The project runner executes each test script once, in order. Some scripts are interactive and prompt for learner, batch, session, or follow-up details. Follow the prompts in the terminal. The runner does not clear project tables. Several interactive scripts write records to the original database; the integration tests for attendance workflows clean up their own uniquely marked test records.

Individual scripts can also be run from the project root, for example:

```powershell
python .\tests\test_dashboard_service.py
python .\tests\test_attendance_import.py
```

## Attendance rules

Attendance counting, `Late` and `Excused` handling, completed-session eligibility, consecutive-absence thresholds, and withdrawn-learner treatment are described in `docs/attendance-rules.md`.

### Learner withdrawal dates

In **Update learner status**, select `Withdrawn` and save to record the withdrawal date. If the learner's status is later changed to `Active`, `On Hold`, or `Completed`, the withdrawal date is cleared automatically. The learner directory displays an empty withdrawal date as `None` (rather than the pandas `nan` placeholder).

## Browser interface

`main.py` is the Streamlit launch entry point. It calls `app.py`, which provides the evaluator workflows: learner registration and batch transfer, batch/session management, attendance entry and updates, CSV import/export, session finalization, learner history, attendance percentages, absence streaks, batch reports, and follow-up management. The interface calls the existing Python services and repositories; database SQL remains in the data layer. Authentication follows the same pattern: `auth_service.py` handles password and role policy, `auth_service_repository.py` handles SQL, and services/repositories return `User` model objects (or lists of them).

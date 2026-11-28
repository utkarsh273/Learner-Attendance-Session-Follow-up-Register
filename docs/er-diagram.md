# Entity Relationship Diagram

This diagram covers all application tables created by `scripts/init_db.py`. SQLite's internal `sqlite_sequence` table is excluded.

![ER diagram showing all application tables and relationships](er-diagram.png)

```mermaid
erDiagram
    APP_USERS ||--o{ AUTH_SESSIONS : owns
    BATCHES o|--o{ LEARNERS : current_batch
    BATCHES ||--o{ SESSIONS : schedules
    LEARNERS ||--o{ LEARNER_BATCH_ALLOCATIONS : assigned_history
    BATCHES ||--o{ LEARNER_BATCH_ALLOCATIONS : hosts
    LEARNERS ||--o{ ATTENDANCE : receives
    SESSIONS ||--o{ ATTENDANCE : records
    BATCHES ||--o{ ATTENDANCE : groups
    LEARNERS ||--o{ FOLLOWUPS : has
    BATCHES ||--o{ FOLLOWUPS : tracks

    APP_USERS {
        INTEGER user_id "Primary Key"
        TEXT username "Unique Key"
        TEXT password_hash
        TEXT role
        INTEGER is_active
        INTEGER failed_login_attempts
        TEXT locked_until
        TEXT created_at
        TEXT email "Unique Key"
        INTEGER email_verified
        TEXT verification_code_hash
        TEXT verification_expires_at
        TEXT verification_sent_at
        INTEGER verification_attempts
    }

    AUTH_SESSIONS {
        INTEGER session_id "Primary Key"
        INTEGER user_id "Foreign Key"
        TEXT token_hash "Unique Key"
        TEXT created_at
        TEXT expires_at
    }

    BATCHES {
        INTEGER batch_id "Primary Key"
        TEXT batch_name
        TEXT batch_timing
        TEXT start_date
        TEXT batch_status
    }

    LEARNERS {
        INTEGER learner_id "Primary Key"
        TEXT name
        TEXT email
        TEXT contact
        INTEGER batch_id "Foreign Key"
        TEXT withdrawal_date
        TEXT learner_status
    }

    SESSIONS {
        INTEGER session_id "Primary Key"
        INTEGER batch_id "Foreign Key"
        TEXT session_timing
        TEXT session_start_date
        TEXT session_topic
        TEXT trainer_name
        TEXT session_status
        INTEGER attendance_finalized
    }

    ATTENDANCE {
        INTEGER attendance_id "Primary Key"
        INTEGER batch_id "Foreign Key"
        INTEGER learner_id "Foreign Key"
        INTEGER session_id "Foreign Key"
        TEXT attendance_date
        TEXT attendance_status
    }

    LEARNER_BATCH_ALLOCATIONS {
        INTEGER allocation_id "Primary Key"
        INTEGER learner_id "Foreign Key"
        INTEGER batch_id "Foreign Key"
        TEXT assigned_from
        TEXT assigned_to
    }

    FOLLOWUPS {
        INTEGER followup_id "Primary Key"
        INTEGER learner_id "Foreign Key"
        INTEGER batch_id "Foreign Key"
        INTEGER absence_count
        TEXT last_attendance_status
        TEXT last_attendance_date
        TEXT followup_date
        TEXT followup_status
        TEXT followup_notes
    }
```

## Key labels

- **Primary Key** uniquely identifies each row in a table.
- **Foreign Key** references a row in another table.
- **Unique Key** prevents duplicate values (subject to the listed index rules).

## Important constraints

- `app_users.username` is unique case-insensitively. `app_users.email` has a unique partial index when an email is present.
- `auth_sessions.token_hash` is unique; deleting a user cascades to their sessions.
- `sessions` is unique by `(batch_id, session_start_date, session_timing)`.
- `attendance` is unique by `(learner_id, session_id)`.
- Only one open learner-to-batch allocation is allowed per learner. Allocation dates preserve historical batch membership.
- Attendance has direct foreign keys to batch, learner, and session. The application additionally validates that the learner was allocated to the session's batch on the session date.



# Database Schema

The project uses SQLite. The database file is `data/attendance_register.db`, and the table definitions are initialized by `scripts/init_db.py`.

Dates are stored as text in ISO format (`YYYY-MM-DD`) so they can be validated and compared consistently. Time values are stored as text. Contact numbers are text so leading zeroes are preserved.

## Relationships

```mermaid
erDiagram
    BATCHES o|--o{ LEARNERS : contains
    BATCHES ||--o{ SESSIONS : schedules
    LEARNERS ||--o{ LEARNER_BATCH_ALLOCATIONS : assigned
    BATCHES ||--o{ LEARNER_BATCH_ALLOCATIONS : hosts
    LEARNERS ||--o{ ATTENDANCE : receives
    SESSIONS ||--o{ ATTENDANCE : records
    BATCHES ||--o{ ATTENDANCE : groups
    LEARNERS ||--o{ FOLLOWUPS : has
    BATCHES ||--o{ FOLLOWUPS : groups
```

`learners.batch_id` stores the learner's current batch. `learner_batch_allocations` preserves dated assignment history so reports and attendance checks can determine the learner's batch on each session date. `assigned_to` is exclusive: a learner belongs to an allocation from `assigned_from` up to, but not including, `assigned_to`.

## Tables

### `batches`

| Column | Type | Rules |
|---|---|---|
| `batch_id` | INTEGER | Primary key; auto-incremented |
| `batch_name` | TEXT | Required |
| `batch_timing` | TEXT | Optional |
| `start_date` | TEXT | Optional; store as `YYYY-MM-DD` |
| `batch_status` | TEXT | Required; defaults to `Active`; allowed: `Active`, `On Hold`, `Completed` |

### `learners`

| Column | Type | Rules |
|---|---|---|
| `learner_id` | INTEGER | Primary key; auto-incremented |
| `name` | TEXT | Required |
| `email` | TEXT | Optional |
| `contact` | TEXT | Optional; text preserves leading zeroes |
| `batch_id` | INTEGER | Optional foreign key to `batches.batch_id` |
| `withdrawal_date` | TEXT | Optional; store as `YYYY-MM-DD` |
| `learner_status` | TEXT | Required; defaults to `Active`; allowed: `Active`, `On Hold`, `Withdrawn`, `Completed` |

### `sessions`

| Column | Type | Rules |
|---|---|---|
| `session_id` | INTEGER | Primary key; auto-incremented |
| `batch_id` | INTEGER | Required foreign key to `batches.batch_id` |
| `session_timing` | TEXT | Required |
| `session_start_date` | TEXT | Optional in the table; application expects `YYYY-MM-DD` |
| `session_topic` | TEXT | Required |
| `trainer_name` | TEXT | Optional |
| `session_status` | TEXT | Required; defaults to `Active`; allowed: `Active`, `On Hold`, `Completed` |
| `attendance_finalized` | INTEGER | Required; defaults to `0`; `1` means attendance is finalized and locked |

The table has a unique constraint on `(batch_id, session_start_date, session_timing)`, preventing sessions with the same batch, date, and timing from being added twice when the date is provided.

### `attendance`

| Column | Type | Rules |
|---|---|---|
| `attendance_id` | INTEGER | Primary key; auto-incremented |
| `batch_id` | INTEGER | Required foreign key to `batches.batch_id` |
| `learner_id` | INTEGER | Required foreign key to `learners.learner_id` |
| `session_id` | INTEGER | Required foreign key to `sessions.session_id` |
| `attendance_date` | TEXT | Required; store as `YYYY-MM-DD` |
| `attendance_status` | TEXT | Required; defaults to `Absent`; allowed: `Absent`, `Present`, `Late`, `Excused` |

A unique constraint on `(learner_id, session_id)` prevents duplicate attendance records for the same learner and session. The repository validates that the learner had an allocation to the session's batch on the session date; the three foreign keys alone do not enforce that date-based relationship.

Finalizing a completed session inserts `Absent` rows for allocated learners whose attendance is missing, then locks the session's attendance. Reopening the session unlocks edits; the generated `Absent` rows remain available to correct.

### `learner_batch_allocations`

| Column | Type | Rules |
|---|---|---|
| `allocation_id` | INTEGER | Primary key; auto-incremented |
| `learner_id` | INTEGER | Required foreign key to `learners.learner_id` |
| `batch_id` | INTEGER | Required foreign key to `batches.batch_id` |
| `assigned_from` | TEXT | Required; inclusive start date in `YYYY-MM-DD` format |
| `assigned_to` | TEXT | Optional; exclusive end date in `YYYY-MM-DD` format |

A partial unique index allows one open allocation per learner. Existing learners with a current batch are backfilled by `scripts/init_db.py` when it is run.

### `followups`

| Column | Type | Rules |
|---|---|---|
| `followup_id` | INTEGER | Primary key; auto-incremented |
| `learner_id` | INTEGER | Required foreign key to `learners.learner_id` |
| `batch_id` | INTEGER | Required foreign key to `batches.batch_id` |
| `absence_count` | INTEGER | Required; must be greater than `0` |
| `last_attendance_status` | TEXT | Required; allowed: `Absent`, `Present`, `Late`, `Excused` |
| `last_attendance_date` | TEXT | Optional; store as `YYYY-MM-DD` |
| `followup_date` | TEXT | Required; store as `YYYY-MM-DD` |
| `followup_status` | TEXT | Required; defaults to `Pending`; allowed: `Pending`, `Contacted`, `Response Received`, `Resolved`, `No Response` |
| `followup_notes` | TEXT | Optional |

## Foreign-key enforcement and deletion

SQLite foreign-key enforcement must be enabled on every connection:

```sql
PRAGMA foreign_keys = ON;
```

The foreign keys do not specify `ON DELETE CASCADE`. A referenced learner, batch, or session cannot be deleted while related records still refer to it.

## Attendance and follow-up rules

Attendance calculations use the eligibility and withdrawn-learner rules documented in `docs/attendance-rules.md`. The application also checks that the learner's batch matches the session's batch before recording attendance and before creating a follow-up.

## Schema changes

`CREATE TABLE IF NOT EXISTS` creates missing tables but does not change existing tables. When columns or constraints change, add a database migration or recreate the database only when its data can be safely discarded. `sqlite_sequence` is an internal SQLite table used for auto-incrementing IDs, not an application table.


### `app_users`

| Column | Type | Rules |
|---|---|---|
| `user_id` | INTEGER | Primary key; auto-incremented |
| `username` | TEXT | Required; unique case-insensitively |
| `password_hash` | TEXT | Required; Argon2id hash, never store the raw password |
| `role` | TEXT | Required; allowed: `admin`, `trainer`, `viewer` |
| `is_active` | INTEGER | Required; defaults to `1`; allowed: `0` or `1` |
| `failed_login_attempts` | INTEGER | Required; defaults to `0` |
| `locked_until` | TEXT | Optional UTC timestamp for temporary login lockout |
| `created_at` | TEXT | Required; defaults to SQLite current timestamp |
| `email` | TEXT | Optional; unique case-insensitively when present |
| `email_verified` | INTEGER | Required; defaults to `0`; allowed: `0` or `1` |
| `verification_code_hash` | TEXT | Optional HMAC digest; the raw code is never stored |
| `verification_expires_at` | TEXT | Optional UTC expiry timestamp |
| `verification_sent_at` | TEXT | Optional UTC issue timestamp used for resend cooldown |
| `verification_attempts` | INTEGER | Required; defaults to `0` |

Public signups remain inactive until email verification. The first verified account becomes Admin; later public accounts start as Viewers. Admin-created users are activated directly.

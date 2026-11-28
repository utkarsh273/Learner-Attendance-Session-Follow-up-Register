from pathlib import Path
import sqlite3 as sq

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = PROJECT_ROOT / "data" / "attendance_register.db"

conn = None

try:
    conn = sq.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS app_users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE COLLATE NOCASE,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL CHECK (role IN ('admin', 'trainer', 'viewer')),
            is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
            failed_login_attempts INTEGER NOT NULL DEFAULT 0,
            locked_until TEXT,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            email TEXT,
            email_verified INTEGER NOT NULL DEFAULT 0 CHECK (email_verified IN (0, 1)),
            verification_code_hash TEXT,
            verification_expires_at TEXT,
            verification_sent_at TEXT,
            verification_attempts INTEGER NOT NULL DEFAULT 0
        );
    """)

    app_user_columns = {row[1] for row in cursor.execute("PRAGMA table_info(app_users)")}
    auth_migrations = {
        "email": "TEXT",
        "email_verified": "INTEGER NOT NULL DEFAULT 0",
        "verification_code_hash": "TEXT",
        "verification_expires_at": "TEXT",
        "verification_sent_at": "TEXT",
        "verification_attempts": "INTEGER NOT NULL DEFAULT 0",
    }
    for column_name, column_definition in auth_migrations.items():
        if column_name not in app_user_columns:
            cursor.execute(f"ALTER TABLE app_users ADD COLUMN {column_name} {column_definition}")
    cursor.execute("CREATE UNIQUE INDEX IF NOT EXISTS unique_app_user_email ON app_users(email COLLATE NOCASE) WHERE email IS NOT NULL")

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS auth_sessions (
            session_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            token_hash TEXT NOT NULL UNIQUE,
            created_at TEXT NOT NULL,
            expires_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES app_users(user_id) ON DELETE CASCADE
        );
    """)
    cursor.execute(
        "CREATE INDEX IF NOT EXISTS auth_sessions_expiry_idx ON auth_sessions(expires_at)"
    )

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS batches (
            batch_id INTEGER PRIMARY KEY AUTOINCREMENT,
            batch_name TEXT NOT NULL,
            batch_timing TEXT,
            start_date TEXT,
            batch_status TEXT NOT NULL DEFAULT 'Active'
                CHECK (batch_status IN ('Active', 'On Hold', 'Completed'))
        );
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS learners (
            learner_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT,
            contact TEXT,
            batch_id INTEGER,
            withdrawal_date TEXT,
            learner_status TEXT NOT NULL DEFAULT 'Active'
                CHECK (
                    learner_status IN (
                        'Active', 'On Hold', 'Withdrawn', 'Completed'
                    )
                ),
            FOREIGN KEY (batch_id) REFERENCES batches(batch_id)
        );
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            session_id INTEGER PRIMARY KEY AUTOINCREMENT,
            batch_id INTEGER NOT NULL,
            session_timing TEXT NOT NULL,
            session_start_date TEXT,
            session_topic TEXT NOT NULL,
            trainer_name TEXT,
            session_status TEXT NOT NULL DEFAULT 'Active'
                CHECK (session_status IN ('Active', 'On Hold', 'Completed')),
            attendance_finalized INTEGER NOT NULL DEFAULT 0
                CHECK (attendance_finalized IN (0, 1)),
            FOREIGN KEY (batch_id) REFERENCES batches(batch_id),
            UNIQUE (batch_id, session_start_date, session_timing)
        );
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS attendance (
            attendance_id INTEGER PRIMARY KEY AUTOINCREMENT,
            batch_id INTEGER NOT NULL,
            learner_id INTEGER NOT NULL,
            session_id INTEGER NOT NULL,
            attendance_date TEXT NOT NULL,
            attendance_status TEXT NOT NULL DEFAULT 'Absent'
                CHECK (attendance_status IN ('Absent', 'Present','Late','Excused')),
            FOREIGN KEY (batch_id) REFERENCES batches(batch_id),
            FOREIGN KEY (learner_id) REFERENCES learners(learner_id),
            FOREIGN KEY (session_id) REFERENCES sessions(session_id),
            UNIQUE (learner_id, session_id)
        );
    """)


    cursor.execute("""
    CREATE TABLE IF NOT EXISTS followups (
        followup_id INTEGER PRIMARY KEY AUTOINCREMENT,
        learner_id INTEGER NOT NULL,
        batch_id INTEGER NOT NULL,
        absence_count INTEGER NOT NULL
            CHECK (absence_count > 0),
        last_attendance_status TEXT NOT NULL
            CHECK (
                last_attendance_status IN (
                    'Absent', 'Present', 'Late', 'Excused'
                )
            ),
        last_attendance_date TEXT,
        followup_date TEXT NOT NULL,
        followup_status TEXT NOT NULL DEFAULT 'Pending'
            CHECK (
                followup_status IN (
                    'Pending',
                    'Contacted',
                    'Response Received',
                    'Resolved',
                    'No Response'
                )
            ),
        followup_notes TEXT,
        FOREIGN KEY (learner_id) REFERENCES learners(learner_id),
        FOREIGN KEY (batch_id) REFERENCES batches(batch_id)
    );
""")

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS learner_batch_allocations (
            allocation_id INTEGER PRIMARY KEY AUTOINCREMENT,
            learner_id INTEGER NOT NULL,
            batch_id INTEGER NOT NULL,
            assigned_from TEXT NOT NULL,
            assigned_to TEXT,
            CHECK (assigned_to IS NULL OR assigned_to >= assigned_from),
            FOREIGN KEY (learner_id) REFERENCES learners(learner_id),
            FOREIGN KEY (batch_id) REFERENCES batches(batch_id)
        );
    """)
    cursor.execute("""
        CREATE UNIQUE INDEX IF NOT EXISTS one_open_batch_allocation_per_learner
        ON learner_batch_allocations(learner_id)
        WHERE assigned_to IS NULL;
    """)
    cursor.execute("""
        INSERT INTO learner_batch_allocations (
            learner_id, batch_id, assigned_from, assigned_to
        )
        SELECT
            l.learner_id,
            l.batch_id,
            COALESCE(
                (
                    SELECT MIN(s.session_start_date)
                    FROM attendance AS a
                    JOIN sessions AS s ON s.session_id = a.session_id
                    WHERE a.learner_id = l.learner_id
                      AND s.batch_id = l.batch_id
                      AND s.session_start_date IS NOT NULL
                ),
                b.start_date,
                '0001-01-01'
            ),
            NULL
        FROM learners AS l
        JOIN batches AS b ON b.batch_id = l.batch_id
        WHERE l.batch_id IS NOT NULL
          AND NOT EXISTS (
              SELECT 1 FROM learner_batch_allocations AS a
              WHERE a.learner_id = l.learner_id AND a.assigned_to IS NULL
          );
    """)
    conn.commit()

finally:
    if conn is not None:
        conn.close()


from pathlib import Path
import sqlite3 as sq

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DB_PATH = PROJECT_ROOT / "data" / "attendance_register.db"

conn = sq.connect(DB_PATH)
conn.execute("PRAGMA foreign_keys = ON")
cursor = conn.cursor()

LEARNER_COLUMNS = "learner_id, name, email, contact, batch_id, learner_status"


def register_learner(
    name: str,
    batch_id: int | None = None,
    email: str | None = None,
    contact: str | None = None,
) -> int:
    cursor.execute(
        "SELECT learner_id FROM learners WHERE email = ?",
        (email,),
    )
    if cursor.fetchone() is not None:
        raise ValueError("Learner is already registred with this email id")
    cursor.execute(
        """
        INSERT INTO learners (name, email, contact, batch_id)
        VALUES (?, ?, ?, ?)
        """,
        (name, email, contact, batch_id),
    )
    conn.commit()
    return cursor.lastrowid


def assign_learner_to_batch(learner_id: int, batch_id: int) -> None:
    cursor.execute(
        "SELECT learner_status, batch_id FROM learners WHERE learner_id = ?",
        (learner_id,),
    )
    learner = cursor.fetchone()
    if learner is None:
        raise ValueError(f"Learner ID {learner_id} does not exist.")

    learner_status, current_batch_id = learner
    if learner_status != "Active":
        raise ValueError("Only Active learners can be assigned to a batch.")

    cursor.execute(
        "SELECT batch_status FROM batches WHERE batch_id = ?",
        (batch_id,),
    )
    batch = cursor.fetchone()
    if batch is None:
        raise ValueError(f"Batch ID {batch_id} does not exist.")
    if batch[0] != "Active":
        raise ValueError("Learners can only be assigned to Active batches.")

    if current_batch_id == batch_id:
        raise ValueError("This learner is already assigned to that batch.")

    cursor.execute(
        "UPDATE learners SET batch_id = ? WHERE learner_id = ?",
        (batch_id, learner_id),
    )
    conn.commit()


def update_learner_status(status: str, learner_id: int) -> None:
    cursor.execute(
        "UPDATE learners SET learner_status = ? WHERE learner_id = ?",
        (status, learner_id),
    )
    conn.commit()


def update_learner_name(learner_id: int, name: str) -> None:
    cursor.execute(
        "UPDATE learners SET name = ? WHERE learner_id = ?",
        (name, learner_id),
    )
    conn.commit()


def update_learner_email(learner_id: int, email: str | None) -> None:
    cursor.execute(
        "UPDATE learners SET email = ? WHERE learner_id = ?",
        (email, learner_id),
    )
    conn.commit()


def update_learner_contact(learner_id: int, contact: str | None) -> None:
    cursor.execute(
        "UPDATE learners SET contact = ? WHERE learner_id = ?",
        (contact, learner_id),
    )
    conn.commit()


def list_learners() -> list[tuple]:
    cursor.execute(f"SELECT {LEARNER_COLUMNS} FROM learners")
    return cursor.fetchall()


def search_learner(learner_id: int) -> tuple | None:
    cursor.execute(
        f"SELECT {LEARNER_COLUMNS} FROM learners WHERE learner_id = ?",
        (learner_id,),
    )
    return cursor.fetchone()


def search_learners_by_name(name: str) -> list[tuple]:
    cursor.execute(
        f"SELECT {LEARNER_COLUMNS} FROM learners WHERE name LIKE ?",
        (f"%{name}%",),
    )
    return cursor.fetchall()


def list_learners_by_batch(batch_id: int) -> list[tuple]:
    cursor.execute(
        f"""
        SELECT {LEARNER_COLUMNS} FROM learners
        WHERE batch_id = ?
        ORDER BY name
        """,
        (batch_id,),
    )
    return cursor.fetchall()


from contextlib import contextmanager
from pathlib import Path
import sqlite3
from threading import local
from typing import Iterator

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DB_PATH = PROJECT_ROOT / "data" / "attendance_register.db"


def create_connection(db_path: str | Path = DB_PATH) -> sqlite3.Connection:
    """Opens a SQLite connection and enables foreign-key enforcement.

    Args:
        db_path (str | Path): Value for db path.

    Returns:
        sqlite3.Connection: An open SQLite connection with foreign-key enforcement enabled.
    """
    connection = sqlite3.connect(db_path)
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


class _ThreadLocalCursor:
    """Routes cursor operations to the calling thread's SQLite cursor."""

    def __init__(self, connection: "ThreadLocalConnection") -> None:
        self._connection_proxy = connection

    def __getattr__(self, name):
        cursor = self._connection_proxy._get_cursor()
        return getattr(cursor, name)


class ThreadLocalConnection:
    """Provides one SQLite connection and cursor per calling thread.

    Streamlit reruns execute on different script threads. Repository modules keep
    module-level connection/cursor handles, so those handles must route each
    operation to thread-owned SQLite objects.
    """

    def __init__(self, db_path: str | Path = DB_PATH) -> None:
        self._db_path = db_path
        self._thread_state = local()

    def _get_connection(self) -> sqlite3.Connection:
        connection = getattr(self._thread_state, "connection", None)
        if connection is None:
            connection = create_connection(self._db_path)
            self._thread_state.connection = connection
        return connection

    def _get_cursor(self) -> sqlite3.Cursor:
        cursor = getattr(self._thread_state, "cursor", None)
        if cursor is None:
            cursor = self._get_connection().cursor()
            self._thread_state.cursor = cursor
        return cursor

    def cursor(self) -> _ThreadLocalCursor:
        return _ThreadLocalCursor(self)

    def __getattr__(self, name):
        return getattr(self._get_connection(), name)


def create_repository_connection(db_path: str | Path = DB_PATH) -> ThreadLocalConnection:
    """Creates a thread-local connection proxy for repository modules.

    Args:
        db_path (str | Path): Database file path.

    Returns:
        ThreadLocalConnection: A proxy that gives each thread its own SQLite connection.
    """
    return ThreadLocalConnection(db_path)


@contextmanager
def get_db_connection(
    db_path: str | Path = DB_PATH,
) -> Iterator[sqlite3.Connection]:
    """Provides a database connection and commits or rolls back its transaction.

    Args:
        db_path (str | Path): Value for db path.

    Returns:
        Iterator[sqlite3.Connection]: The value produced by the function.
    """
    connection = create_connection(db_path)
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()

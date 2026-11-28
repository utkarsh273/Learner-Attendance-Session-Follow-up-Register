"""SQLite persistence for local application users."""
from __future__ import annotations

import sqlite3
from pathlib import Path

from attendance_register.models import User
from attendance_register.utils.database import DB_PATH, get_db_connection

_USER_COLUMNS = "user_id, username, password_hash, role, is_active, failed_login_attempts, locked_until, created_at, email, email_verified, verification_code_hash, verification_expires_at, verification_sent_at, verification_attempts"


def _connect(db_path: str | Path | None):
    """Creates a managed connection for the supplied or configured database.

    Args:
        db_path: Optional SQLite file path; the application database is the default.

    Returns:
        A context manager yielding a SQLite connection.
    """
    return get_db_connection(db_path or DB_PATH)


def get_login_user(username: str, db_path: str | Path = DB_PATH) -> User | None:
    """Finds a username case-insensitively and includes its hash for verification.

    Args:
        username: Username to look up.
        db_path: SQLite database containing the app_users table.

    Returns:
        Matching User with password_hash populated, or None if not found.
    """
    with _connect(db_path) as connection:
        row = connection.execute(
            f"SELECT {_USER_COLUMNS} FROM app_users WHERE username = ? COLLATE NOCASE",
            (username,),
        ).fetchone()
    return User.from_row(row, include_password_hash=True) if row else None


def get_user(user_id: int, db_path: str | Path = DB_PATH) -> User | None:
    """Fetches one account by primary key without exposing its hash.

    Args:
        user_id: Unique app_users primary key.
        db_path: SQLite database containing the app_users table.

    Returns:
        Matching User or None if no row has that ID.
    """
    with _connect(db_path) as connection:
        row = connection.execute(
            f"SELECT {_USER_COLUMNS} FROM app_users WHERE user_id = ?", (user_id,)
        ).fetchone()
    return User.from_row(row) if row else None


def create_auth_session(
    user_id: int, token_hash: str, created_at: str, expires_at: str,
    db_path: str | Path = DB_PATH,
) -> None:
    """Stores a hashed persistent browser-session token for an active account."""
    with _connect(db_path) as connection:
        connection.execute(
            "DELETE FROM auth_sessions WHERE expires_at <= ?", (created_at,)
        )
        connection.execute(
            "INSERT INTO auth_sessions(user_id, token_hash, created_at, expires_at) "
            "SELECT user_id, ?, ?, ? FROM app_users WHERE user_id = ? AND is_active = 1",
            (token_hash, created_at, expires_at, user_id),
        )
        if connection.execute(
            "SELECT changes()"
        ).fetchone()[0] == 0:
            raise ValueError("An active account is required to create a session.")


def get_auth_session_user(
    token_hash: str, now: str, db_path: str | Path = DB_PATH,
) -> User | None:
    """Returns the active account tied to an unexpired persistent token."""
    user_columns = ", ".join(f"u.{column.strip()}" for column in _USER_COLUMNS.split(","))
    with _connect(db_path) as connection:
        row = connection.execute(
            f"SELECT {user_columns} FROM auth_sessions AS s "
            "JOIN app_users AS u ON u.user_id = s.user_id "
            "WHERE s.token_hash = ? AND s.expires_at > ? AND u.is_active = 1",
            (token_hash, now),
        ).fetchone()
    return User.from_row(row) if row else None


def delete_auth_session(
    token_hash: str, db_path: str | Path = DB_PATH,
) -> None:
    """Revokes a persistent browser session using its token digest."""
    with _connect(db_path) as connection:
        connection.execute(
            "DELETE FROM auth_sessions WHERE token_hash = ?", (token_hash,)
        )


def list_users(db_path: str | Path = DB_PATH) -> list[User]:
    """Fetches all accounts as hash-free User model instances.

    Args:
        db_path: SQLite database containing the app_users table.

    Returns:
        Users ordered by username, with password_hash unset.
    """
    with _connect(db_path) as connection:
        rows = connection.execute(
            f"SELECT {_USER_COLUMNS} FROM app_users ORDER BY username COLLATE NOCASE"
        ).fetchall()
    return [User.from_row(row) for row in rows]


def insert_user(
    username: str, password_hash: str, role: str,
    db_path: str | Path = DB_PATH, email: str | None = None,
) -> User:
    """Inserts a pre-hashed account and returns its hash-free model.

    Username and email are stored in independent columns. Email may be omitted
    for accounts created without an address.

    Args:
        username: Validated unique login username.
        password_hash: Argon2 password hash; never a plain-text password.
        role: Validated application role.
        db_path: SQLite database receiving the new row.
        email: Optional email address stored separately from username.

    Returns:
        The created User without its password hash.

    Raises:
        ValueError: If the username conflicts with an existing account.
        sqlite3.Error: If SQLite rejects the insert for another database reason.
        RuntimeError: If the inserted row cannot be fetched afterward.
    """
    try:
        with _connect(db_path) as connection:
            cursor = connection.execute(
                "INSERT INTO app_users(username, password_hash, role, email) VALUES (?, ?, ?, ?)",
                (username, password_hash, role, email),
            )
            user_id = cursor.lastrowid
    except sqlite3.IntegrityError as error:
        if "unique" in str(error).lower():
            raise ValueError("That username already exists.") from error
        raise
    user = get_user(user_id, db_path)
    if user is None:
        raise RuntimeError("The new user could not be read after creation.")
    return user



def update_username(
    user_id: int, username: str, db_path: str | Path = DB_PATH,
) -> User:
    """Updates an account's login name while preserving its separate email.

    Args:
        user_id: Account primary key.
        username: Validated new username.
        db_path: SQLite database containing the account.

    Returns:
        Updated User model.

    Raises:
        ValueError: If the account does not exist or the username is already used.
    """
    try:
        with _connect(db_path) as connection:
            cursor = connection.execute(
                "UPDATE app_users SET username = ? WHERE user_id = ?",
                (username, user_id),
            )
            if cursor.rowcount == 0:
                raise ValueError("User not found.")
    except sqlite3.IntegrityError as error:
        if "unique" in str(error).lower():
            raise ValueError("That username is already in use.") from error
        raise
    user = get_user(user_id, db_path)
    if user is None:
        raise RuntimeError("The updated account could not be read.")
    return user


def delete_user(user_id: int, db_path: str | Path = DB_PATH) -> None:
    """Deletes an account and its dependent browser sessions.

    Args:
        user_id: Account primary key to remove.
        db_path: SQLite database containing the account.

    Returns:
        None.

    Raises:
        ValueError: If the account does not exist.
    """
    with _connect(db_path) as connection:
        cursor = connection.execute("DELETE FROM app_users WHERE user_id = ?", (user_id,))
        if cursor.rowcount == 0:
            raise ValueError("User not found.")

def get_signup_by_email(email: str, db_path: str | Path = DB_PATH) -> User | None:
    """Finds an unverified signup request by its email address.

    Args:
        email: Normalized email address used for signup.
        db_path: SQLite database containing app_users.

    Returns:
        Pending User with password and verification digests populated, or None.
    """
    with _connect(db_path) as connection:
        row = connection.execute(
            f"SELECT {_USER_COLUMNS} FROM app_users WHERE email = ? COLLATE NOCASE AND is_active = 0 AND email_verified = 0",
            (email,),
        ).fetchone()
    return User.from_row(row, include_password_hash=True) if row else None


def insert_pending_signup(
    username: str, email: str, password_hash: str, code_hash: str, expires_at: str,
    sent_at: str, db_path: str | Path = DB_PATH,
) -> None:
    """Stores an inactive account until its email address is verified.

    Args:
        username: Validated unique username.
        email: Normalized unique email address.
        password_hash: Argon2 digest of the submitted password.
        code_hash: Keyed digest of the one-time email code.
        expires_at: UTC timestamp when the current code expires.
        sent_at: UTC timestamp when the email code was issued.
        db_path: SQLite database receiving the pending signup.

    Returns:
        None.

    Raises:
        ValueError: If the username or email is already registered.
    """
    try:
        with _connect(db_path) as connection:
            connection.execute(
                "INSERT INTO app_users(username, password_hash, role, is_active, email, email_verified, verification_code_hash, verification_expires_at, verification_sent_at, verification_attempts) VALUES (?, ?, 'viewer', 0, ?, 0, ?, ?, ?, 0)",
                (username, password_hash, email, code_hash, expires_at, sent_at),
            )
    except sqlite3.IntegrityError as error:
        if "unique" in str(error).lower():
            raise ValueError("That username or email is already registered.") from error
        raise


def replace_signup_code(
    email: str, code_hash: str, expires_at: str, sent_at: str,
    db_path: str | Path = DB_PATH,
) -> None:
    """Replaces a pending signup code and resets failed code attempts.

    Args:
        email: Pending account email address.
        code_hash: New keyed digest of the random code.
        expires_at: UTC timestamp when the new code expires.
        sent_at: UTC timestamp when the new code was issued.
        db_path: SQLite database containing the pending signup.

    Returns:
        None.

    Raises:
        ValueError: If no unverified signup exists for that email.
    """
    with _connect(db_path) as connection:
        cursor = connection.execute(
            "UPDATE app_users SET verification_code_hash = ?, verification_expires_at = ?, verification_sent_at = ?, verification_attempts = 0 WHERE email = ? COLLATE NOCASE AND is_active = 0 AND email_verified = 0",
            (code_hash, expires_at, sent_at, email),
        )
        if cursor.rowcount == 0:
            raise ValueError("No pending signup was found for that email.")


def record_signup_code_failure(email: str, db_path: str | Path = DB_PATH) -> int:
    """Counts a wrong verification code and invalidates after five failures.

    Args:
        email: Pending account email address.
        db_path: SQLite database containing the pending signup.

    Returns:
        Number of failed verification attempts recorded.
    """
    with _connect(db_path) as connection:
        connection.execute(
            "UPDATE app_users SET verification_attempts = verification_attempts + 1 WHERE email = ? COLLATE NOCASE AND is_active = 0 AND email_verified = 0",
            (email,),
        )
        row = connection.execute(
            "SELECT verification_attempts FROM app_users WHERE email = ? COLLATE NOCASE AND is_active = 0 AND email_verified = 0",
            (email,),
        ).fetchone()
        attempts = row[0] if row else 0
        if attempts >= 5:
            connection.execute(
                "UPDATE app_users SET verification_code_hash = NULL, verification_expires_at = NULL WHERE email = ? COLLATE NOCASE AND is_active = 0 AND email_verified = 0",
                (email,),
            )
    return attempts


def delete_pending_signup(
    email: str, code_hash: str, db_path: str | Path = DB_PATH
) -> None:
    """Removes a newly created pending signup if code delivery fails.

    Args:
        email: Pending account email address.
        code_hash: Expected code digest, to avoid deleting a newer request.
        db_path: SQLite database containing the pending signup.

    Returns:
        None.
    """
    with _connect(db_path) as connection:
        connection.execute(
            "DELETE FROM app_users WHERE email = ? COLLATE NOCASE AND verification_code_hash = ? AND is_active = 0 AND email_verified = 0",
            (email, code_hash),
        )


def complete_signup(
    email: str, expected_code_hash: str, db_path: str | Path = DB_PATH
) -> User:
    """Activates a verified signup and assigns its initial role atomically.

    The first verified account becomes admin; subsequent self-signups become viewers.

    Args:
        email: Pending account email address.
        expected_code_hash: Digest already verified by the auth service.
        db_path: SQLite database containing the pending signup.

    Returns:
        Active hash-free User model.

    Raises:
        ValueError: If the signup changed, expired, or has already been verified.
    """
    with _connect(db_path) as connection:
        connection.execute("BEGIN IMMEDIATE")
        row = connection.execute(
            "SELECT user_id FROM app_users WHERE email = ? COLLATE NOCASE AND is_active = 0 AND email_verified = 0 AND verification_code_hash = ?",
            (email, expected_code_hash),
        ).fetchone()
        if row is None:
            raise ValueError("The verification request is no longer valid. Request a new code.")
        active_admins = connection.execute(
            "SELECT COUNT(*) FROM app_users WHERE role = 'admin' AND is_active = 1"
        ).fetchone()[0]
        role = "admin" if active_admins == 0 else "viewer"
        cursor = connection.execute(
            "UPDATE app_users SET role = ?, is_active = 1, email_verified = 1, verification_code_hash = NULL, verification_expires_at = NULL, verification_sent_at = NULL, verification_attempts = 0 WHERE user_id = ? AND verification_code_hash = ?",
            (role, row[0], expected_code_hash),
        )
        if cursor.rowcount != 1:
            raise ValueError("The verification request is no longer valid. Request a new code.")
    user = get_user(row[0], db_path)
    if user is None:
        raise RuntimeError("The verified account could not be read after activation.")
    return user


def update_login_attempts(
    user_id: int, failures: int, locked_until: str | None, db_path: str | Path = DB_PATH
) -> None:
    """Persists failed-login count and optional account lock expiry.

    Args:
        user_id: Account whose login state is being changed.
        failures: Updated consecutive failed-login count.
        locked_until: Optional ISO timestamp when the temporary lock expires.
        db_path: SQLite database containing the account.

    Returns:
        None.
    """
    with _connect(db_path) as connection:
        connection.execute(
            "UPDATE app_users SET failed_login_attempts = ?, locked_until = ? WHERE user_id = ?",
            (failures, locked_until, user_id),
        )


def clear_login_attempts(
    user_id: int, replacement_hash: str | None = None, db_path: str | Path = DB_PATH
) -> None:
    """Resets lockout state and optionally saves a refreshed Argon2 hash.

    Args:
        user_id: Account whose login state is being cleared.
        replacement_hash: Optional replacement hash when rehashing a password.
        db_path: SQLite database containing the account.

    Returns:
        None.
    """
    with _connect(db_path) as connection:
        if replacement_hash is None:
            connection.execute(
                "UPDATE app_users SET failed_login_attempts = 0, locked_until = NULL WHERE user_id = ?",
                (user_id,),
            )
        else:
            connection.execute(
                "UPDATE app_users SET failed_login_attempts = 0, locked_until = NULL, password_hash = ? WHERE user_id = ?",
                (replacement_hash, user_id),
            )


def update_user_access(
    user_id: int, role: str, is_active: bool, db_path: str | Path = DB_PATH
) -> None:
    """Persists role and account status while retaining one active admin.

    Args:
        user_id: Account to update.
        role: Validated role to assign.
        is_active: Whether the account remains enabled.
        db_path: SQLite database containing the account.

    Returns:
        None.

    Raises:
        ValueError: If the account is missing or this change removes the final
            active admin.
    """
    with _connect(db_path) as connection:
        target = connection.execute(
            "SELECT role, is_active FROM app_users WHERE user_id = ?", (user_id,)
        ).fetchone()
        if target is None:
            raise ValueError("User not found.")
        removes_admin = target[0] == "admin" and target[1] and (role != "admin" or not is_active)
        if removes_admin:
            count = connection.execute(
                "SELECT COUNT(*) FROM app_users WHERE role = 'admin' AND is_active = 1"
            ).fetchone()[0]
            if count <= 1:
                raise ValueError("The last active admin account cannot be changed or disabled.")
        connection.execute(
            "UPDATE app_users SET role = ?, is_active = ? WHERE user_id = ?",
            (role, int(is_active), user_id),
        )


def update_password(
    user_id: int, password_hash: str, db_path: str | Path = DB_PATH
) -> None:
    """Stores a new password hash and clears lockout fields.

    Args:
        user_id: Account receiving the new password.
        password_hash: Hash created by the authentication service.
        db_path: SQLite database containing the account.

    Returns:
        None.

    Raises:
        ValueError: If no account has the supplied user ID.
    """
    with _connect(db_path) as connection:
        cursor = connection.execute(
            "UPDATE app_users SET password_hash = ?, failed_login_attempts = 0, locked_until = NULL WHERE user_id = ?",
            (password_hash, user_id),
        )
        if cursor.rowcount == 0:
            raise ValueError("User not found.")

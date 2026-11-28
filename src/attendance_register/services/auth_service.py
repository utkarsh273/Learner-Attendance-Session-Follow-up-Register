"""Authentication policy and password operations for local accounts."""
from __future__ import annotations

import hashlib
import hmac
import re
import secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

from attendance_register.models import User
from attendance_register.services.email_service import (
    email_delivery_is_configured, send_verification_code, verification_code_digest,
)
from attendance_register.repositories import auth_service_repository as user_repository

ROLES = ("admin", "trainer", "viewer")
MAX_FAILED_LOGINS = 5
LOCKOUT_MINUTES = 15
PERSISTENT_SESSION_DAYS = 30
_PASSWORDS = PasswordHasher()
_DUMMY_HASH = _PASSWORDS.hash("not-a-real-password-used-to-equalize-login-time")
_USERNAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.@+-]{2,119}$")
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _validate_username(username: str) -> str:
    """Normalizes a username and checks its permitted characters and length.

    Args:
        username: Username provided by the account form or login screen.

    Returns:
        The trimmed username.

    Raises:
        ValueError: If the username does not match the supported format.
    """
    value = username.strip()
    if not _USERNAME_RE.fullmatch(value):
        raise ValueError("Username must be 3–120 characters and use letters, numbers, ., _, @, +, or -.")
    return value


def _validate_email(email: str) -> str:
    """Trims and validates an email address for account verification.

    Args:
        email: Address supplied by the signup form.

    Returns:
        Normalized lowercase email address.

    Raises:
        ValueError: If the address does not have a basic valid email format.
    """
    value = email.strip().casefold()
    if len(value) > 254 or not _EMAIL_RE.fullmatch(value):
        raise ValueError("Enter a valid email address.")
    return value


def _validate_password(password: str) -> None:
    """Checks the supported password length limits.

    Args:
        password: Plain-text password supplied for creation or reset.

    Returns:
        None.

    Raises:
        ValueError: If the password is shorter than 12 or longer than 1024 characters.
    """
    if len(password) < 12:
        raise ValueError("Password must be at least 12 characters long.")
    if len(password) > 1024:
        raise ValueError("Password is too long.")


def list_users(db_path: str | Path | None = None) -> list[User]:
    """Returns application accounts without their stored password hashes.

    Args:
        db_path: Optional SQLite database path, mainly for isolated tests.

    Returns:
        Users ordered by username.
    """
    return user_repository.list_users(db_path)


def get_user(user_id: int, db_path: str | Path | None = None) -> User | None:
    """Looks up one account by its primary key without returning its hash.

    Args:
        user_id: Unique account identifier.
        db_path: Optional SQLite database path, mainly for isolated tests.

    Returns:
        The matching User, or None when no account has that ID.
    """
    return user_repository.get_user(user_id, db_path)


def create_persistent_session(
    user_id: int, db_path: str | Path | None = None,
) -> tuple[str, datetime]:
    """Creates a random long-lived browser token and stores only its digest.

    Args:
        user_id: Active account receiving the browser session.
        db_path: Optional SQLite path, mainly for isolated tests.

    Returns:
        The raw browser token and its UTC expiration time.

    Raises:
        ValueError: If the account is missing or inactive.
    """
    token = secrets.token_urlsafe(48)
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    created_at = datetime.now(timezone.utc)
    expires_at = created_at + timedelta(days=PERSISTENT_SESSION_DAYS)
    user_repository.create_auth_session(
        user_id, token_hash, created_at.isoformat(), expires_at.isoformat(), db_path
    )
    return token, expires_at


def get_persistent_session_user(
    token: str | None, db_path: str | Path | None = None,
) -> User | None:
    """Resolves a browser token to an active user if its session has not expired.

    Args:
        token: Opaque token received from the browser cookie.
        db_path: Optional SQLite path, mainly for isolated tests.

    Returns:
        The active User linked to the unexpired token, or None if invalid.
    """
    if not token:
        return None
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    now = datetime.now(timezone.utc).isoformat()
    return user_repository.get_auth_session_user(token_hash, now, db_path)


def revoke_persistent_session(
    token: str | None, db_path: str | Path | None = None,
) -> None:
    """Revokes a browser session without storing or logging its raw token.

    Args:
        token: Opaque token to revoke; missing tokens are ignored.
        db_path: Optional SQLite path, mainly for isolated tests.

    Returns:
        None.
    """
    if token:
        token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
        user_repository.delete_auth_session(token_hash, db_path)


def create_user(
    username: str, password: str, role: str, db_path: str | Path | None = None,
    email: str | None = None,
) -> User:
    """Validates credentials, hashes the password, and creates an account.

    Args:
        username: New unique username.
        password: Plain-text password; it is hashed before persistence.
        role: One of admin, trainer, or viewer.
        db_path: Optional SQLite database path, mainly for isolated tests.
        email: Optional email stored independently from the username.

    Returns:
        The created User without its password hash.

    Raises:
        ValueError: If a field is invalid or the username/email already exists.
    """
    normalized_username = _validate_username(username)
    normalized_email = _validate_email(email) if email and email.strip() else None
    _validate_password(password)
    if role not in ROLES:
        raise ValueError("Choose admin, trainer, or viewer role.")
    return user_repository.insert_user(
        normalized_username, _PASSWORDS.hash(password), role, db_path, normalized_email
    )


def authenticate_user(
    username: str, password: str, db_path: str | Path | None = None
) -> User | None:
    """Verifies credentials and applies failed-login lockout rules.

    Args:
        username: Account username (matched without case sensitivity).
        password: Plain-text password entered at sign-in.
        db_path: Optional SQLite database path, mainly for isolated tests.

    Returns:
        The authenticated User without its hash, or None for invalid, locked,
        inactive, or unknown credentials.
    """
    normalized_username = username.strip()
    now = datetime.now(timezone.utc)
    user = user_repository.get_login_user(normalized_username, db_path)
    if user is None:
        try:
            _PASSWORDS.verify(_DUMMY_HASH, password)
        except (VerificationError, ValueError):
            pass
        return None
    if not user.is_active:
        return None
    if user.locked_until:
        try:
            if datetime.fromisoformat(user.locked_until) > now:
                return None
        except ValueError:
            pass
    try:
        valid = _PASSWORDS.verify(user.password_hash or "", password)
    except (VerifyMismatchError, VerificationError, InvalidHashError, ValueError):
        valid = False
    if not valid:
        failures = user.failed_login_attempts + 1
        lock_until = (now + timedelta(minutes=LOCKOUT_MINUTES)).isoformat() if failures >= MAX_FAILED_LOGINS else None
        user_repository.update_login_attempts(user.user_id, failures, lock_until, db_path)
        return None
    if _PASSWORDS.check_needs_rehash(user.password_hash or ""):
        replacement_hash = _PASSWORDS.hash(password)
        user_repository.clear_login_attempts(user.user_id, replacement_hash, db_path)
    else:
        user_repository.clear_login_attempts(user.user_id, db_path=db_path)
    return user_repository.get_user(user.user_id, db_path)



def update_username(user_id: int, username: str, db_path: str | Path | None = None) -> User:
    """Changes a login username and leaves the account email address untouched.

    Args:
        user_id: Account whose username should change.
        username: New unique username.
        db_path: Optional SQLite path for isolated tests.

    Returns:
        Updated account model with username and email kept in separate fields.

    Raises:
        ValueError: If the username is invalid, already used, or the account is missing.
    """
    return user_repository.update_username(user_id, _validate_username(username), db_path)


def delete_user(user_id: int, acting_user_id: int, db_path: str | Path | None = None) -> None:
    """Deletes an account while preventing removal of the last active admin.

    Args:
        user_id: Account selected for deletion.
        acting_user_id: Admin performing this action.
        db_path: Optional SQLite path for isolated tests.

    Returns:
        None.

    Raises:
        ValueError: If the account is missing, caller is not an admin, or this
            would remove the final active admin account.
    """
    users = user_repository.list_users(db_path)
    acting_user = next((user for user in users if user.user_id == acting_user_id), None)
    target_user = next((user for user in users if user.user_id == user_id), None)
    if acting_user is None or acting_user.role != "admin" or not acting_user.is_active:
        raise ValueError("Only an active admin can delete user accounts.")
    if target_user is None:
        raise ValueError("User not found.")
    if target_user.role == "admin" and target_user.is_active:
        active_admins = sum(user.role == "admin" and user.is_active for user in users)
        if active_admins <= 1:
            raise ValueError("The last active admin account cannot be deleted.")
    user_repository.delete_user(user_id, db_path)

def update_user_access(
    user_id: int, role: str, is_active: bool, acting_user_id: int,
    db_path: str | Path | None = None,
) -> None:
    """Changes a user's role or active state while protecting admin access.

    Args:
        user_id: Account to update.
        role: New role; must be admin, trainer, or viewer.
        is_active: Whether the account may sign in.
        acting_user_id: Admin performing the change.
        db_path: Optional SQLite database path, mainly for isolated tests.

    Returns:
        None.

    Raises:
        ValueError: If the role is invalid, the account is missing, the admin
            would modify their own access, or the last active admin is removed.
    """
    if role not in ROLES:
        raise ValueError("Choose admin, trainer, or viewer role.")
    current_user = user_repository.get_user(user_id, db_path)
    if current_user is None:
        raise ValueError("User not found.")
    if user_id == acting_user_id and (role != current_user.role or not is_active):
        raise ValueError("You cannot change your own role or disable your own account.")
    user_repository.update_user_access(user_id, role, is_active, db_path)


def register_signup(
    username: str, email: str, password: str, db_path: str | Path | None = None
) -> str:
    """Creates an inactive signup and emails a random verification code.

    Args:
        username: New username selected by the user.
        email: User's email address, which must be verified.
        password: User-selected password; it is Argon2-hashed before storage.
        db_path: Optional SQLite path for isolated tests.

    Returns:
        Normalized email address where the code was sent.

    Raises:
        ValueError: If a signup field is invalid or an account already uses it.
        RuntimeError: If required auth/SMTP settings are missing or delivery fails.
    """
    normalized_username = _validate_username(username)
    normalized_email = _validate_email(email)
    _validate_password(password)
    if not email_delivery_is_configured():
        raise RuntimeError(
            "Email verification is not configured. Set APP_SMTP_* and APP_AUTH_SECRET in environment variables or Streamlit secrets."
        )
    code = f"{secrets.randbelow(1_000_000):06d}"
    code_hash = verification_code_digest(normalized_email, code)
    now = datetime.now(timezone.utc)
    expires_at = (now + timedelta(minutes=10)).isoformat()
    user_repository.insert_pending_signup(
        normalized_username, normalized_email, _PASSWORDS.hash(password),
        code_hash, expires_at, now.isoformat(), db_path,
    )
    try:
        send_verification_code(normalized_email, code)
    except RuntimeError:
        user_repository.delete_pending_signup(normalized_email, code_hash, db_path)
        raise
    return normalized_email


def resend_signup_code(email: str, db_path: str | Path | None = None) -> None:
    """Issues and emails a replacement code for a pending signup.

    Args:
        email: Email address used when starting signup.
        db_path: Optional SQLite path for isolated tests.

    Returns:
        None.

    Raises:
        ValueError: If no signup is pending or a resend cooldown is active.
        RuntimeError: If email delivery settings are missing or SMTP fails.
    """
    normalized_email = _validate_email(email)
    pending = user_repository.get_signup_by_email(normalized_email, db_path)
    if pending is None:
        raise ValueError("No pending signup was found for that email.")
    if pending.verification_sent_at:
        sent_at = datetime.fromisoformat(pending.verification_sent_at)
        if sent_at + timedelta(seconds=60) > datetime.now(timezone.utc):
            raise ValueError("Wait 60 seconds before requesting another code.")
    code = f"{secrets.randbelow(1_000_000):06d}"
    code_hash = verification_code_digest(normalized_email, code)
    now = datetime.now(timezone.utc)
    send_verification_code(normalized_email, code)
    user_repository.replace_signup_code(
        normalized_email, code_hash, (now + timedelta(minutes=10)).isoformat(),
        now.isoformat(), db_path,
    )


def verify_signup_code(
    email: str, code: str, db_path: str | Path | None = None
) -> User:
    """Verifies a one-time email code and activates the account.

    The first account to complete email verification becomes admin. Later public
    signups receive viewer access until an admin changes their role.

    Args:
        email: Address used during signup.
        code: Six-digit code sent to that address.
        db_path: Optional SQLite path for isolated tests.

    Returns:
        Active User model without password or verification hashes.

    Raises:
        ValueError: If the request is missing/expired, the code is invalid, or
            the verification attempt limit has been reached.
    """
    normalized_email = _validate_email(email)
    if not re.fullmatch(r"\d{6}", code.strip()):
        raise ValueError("Enter the six-digit code from your email.")
    pending = user_repository.get_signup_by_email(normalized_email, db_path)
    if pending is None:
        raise ValueError("No pending signup was found for that email.")
    if pending.verification_attempts >= 5 or not pending.verification_code_hash:
        raise ValueError("Too many incorrect codes. Request a new verification code.")
    if not pending.verification_expires_at or datetime.fromisoformat(pending.verification_expires_at) <= datetime.now(timezone.utc):
        raise ValueError("That code has expired. Request a new verification code.")
    supplied_hash = verification_code_digest(normalized_email, code.strip())
    if not hmac.compare_digest(supplied_hash, pending.verification_code_hash):
        attempts = user_repository.record_signup_code_failure(normalized_email, db_path)
        if attempts >= 5:
            raise ValueError("Too many incorrect codes. Request a new verification code.")
        raise ValueError(f"That code is incorrect. {5 - attempts} attempt(s) remain.")
    return user_repository.complete_signup(
        normalized_email, pending.verification_code_hash, db_path
    )


def reset_user_password(user_id: int, password: str, db_path: str | Path | None = None) -> None:
    """Hashes and saves a new password, also clearing any login lockout.

    Args:
        user_id: Account whose password is being reset.
        password: New plain-text password; stored only as a password hash.
        db_path: Optional SQLite database path, mainly for isolated tests.

    Returns:
        None.

    Raises:
        ValueError: If the password length is invalid or the account is missing.
    """
    _validate_password(password)
    user_repository.update_password(user_id, _PASSWORDS.hash(password), db_path)

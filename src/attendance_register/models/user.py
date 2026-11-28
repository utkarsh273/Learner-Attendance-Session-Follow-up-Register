from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class User:
    """Application account returned by authentication repositories/services."""

    user_id: int
    username: str
    role: str
    is_active: bool
    created_at: str
    failed_login_attempts: int = 0
    locked_until: str | None = None
    email: str | None = None
    email_verified: bool = False
    verification_code_hash: str | None = field(default=None, repr=False, compare=False)
    verification_expires_at: str | None = None
    verification_sent_at: str | None = None
    verification_attempts: int = 0
    password_hash: str | None = field(default=None, repr=False, compare=False)

    @classmethod
    def from_row(cls, row: tuple, include_password_hash: bool = False) -> User:
        """Builds a User model from an app_users database row.

        Args:
            cls: User model class used to construct the instance.
            row: Row ordered as user_id, username, password_hash, role,
                is_active, failed_login_attempts, locked_until, created_at, email,
                email_verified, verification_code_hash, verification_expires_at,
                verification_sent_at, verification_attempts.
            include_password_hash: Whether to retain credential hashes. Set this
                only for internal sign-in or verification lookups.

        Returns:
            A User populated from the database row.
        """
        return cls(
            user_id=row[0],
            username=row[1],
            role=row[3],
            is_active=bool(row[4]),
            created_at=row[7],
            failed_login_attempts=row[5],
            locked_until=row[6],
            password_hash=row[2] if include_password_hash else None,
            email=row[8],
            email_verified=bool(row[9]),
            verification_code_hash=row[10] if include_password_hash else None,
            verification_expires_at=row[11],
            verification_sent_at=row[12],
            verification_attempts=row[13],
        )

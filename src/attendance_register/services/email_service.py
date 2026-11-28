"""SMTP delivery for account verification messages."""
from __future__ import annotations

import os
import smtplib
import ssl
from email.message import EmailMessage


def _setting(name: str) -> str | None:
    """Reads a setting from process environment or Streamlit secrets.

    Args:
        name: Configuration key to read.

    Returns:
        The configured value, or None when the setting is missing.
    """
    value = os.getenv(name)
    if value:
        return value
    try:
        value = str(__import__("streamlit").secrets.get(name, ""))
        return value or None
    except Exception:
        return None


def email_delivery_is_configured() -> bool:
    """Checks that required SMTP and verification-secret settings exist.

    Returns:
        True when SMTP host, username, password, sender, and auth secret exist.
    """
    required = (
        "APP_SMTP_HOST", "APP_SMTP_USERNAME", "APP_SMTP_PASSWORD",
        "APP_SMTP_FROM_EMAIL", "APP_AUTH_SECRET",
    )
    return all(_setting(name) for name in required)


def verification_code_digest(email: str, code: str) -> str:
    """Creates an HMAC digest so short email codes are not stored directly.

    Args:
        email: Email address associated with the signup request.
        code: Random one-time code sent to that email address.

    Returns:
        SHA-256 HMAC digest of the normalized email and code.

    Raises:
        RuntimeError: If APP_AUTH_SECRET is not configured.
    """
    import hashlib
    import hmac

    secret = _setting("APP_AUTH_SECRET")
    if not secret:
        raise RuntimeError("APP_AUTH_SECRET is not configured.")
    message = f"{email.strip().casefold()}:{code}".encode("utf-8")
    return hmac.new(secret.encode("utf-8"), message, hashlib.sha256).hexdigest()


def send_verification_code(email: str, code: str) -> None:
    """Sends a signup verification code using configured SMTP credentials.

    Args:
        email: Recipient address entered during signup.
        code: Random short-lived verification code.

    Returns:
        None.

    Raises:
        RuntimeError: If mail settings are missing or SMTP delivery fails.
    """
    host = _setting("APP_SMTP_HOST")
    username = _setting("APP_SMTP_USERNAME")
    password = _setting("APP_SMTP_PASSWORD")
    sender = _setting("APP_SMTP_FROM_EMAIL")
    if not all((host, username, password, sender)):
        raise RuntimeError("Email verification is not configured. Add the APP_SMTP_* settings to the environment or Streamlit secrets.")
    try:
        port = int(_setting("APP_SMTP_PORT") or "587")
        use_ssl = (_setting("APP_SMTP_USE_SSL") or "false").strip().casefold() in {"1", "true", "yes"}
        use_tls = (_setting("APP_SMTP_USE_TLS") or "true").strip().casefold() in {"1", "true", "yes"}
        message = EmailMessage()
        message["Subject"] = "Learner Register email verification"
        message["From"] = sender
        message["To"] = email
        message.set_content(
            f"Your email verification code is: {code}\n\n"
            "This code expires in 10 minutes. If you did not request an account, ignore this message."
        )
        client_class = smtplib.SMTP_SSL if use_ssl else smtplib.SMTP
        context = ssl.create_default_context()
        with client_class(host, port, timeout=20, context=context) if use_ssl else client_class(host, port, timeout=20) as client:
            if use_tls and not use_ssl:
                client.starttls(context=context)
            client.login(username, password)
            client.send_message(message)
    except Exception as error:
        raise RuntimeError("Could not send the verification email. Check the SMTP settings and try again.") from error

"""Password hashing and JWT authentication helpers."""

from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import uuid4

import jwt
from pwdlib import PasswordHash

from app.core.config import Settings

_password_hash = PasswordHash.recommended()


class AuthConfigurationError(RuntimeError):
    """Raised when required authentication configuration is missing."""


def hash_password(password: str) -> str:
    """Hash a plain-text password using Argon2id."""
    return _password_hash.hash(password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify a plain-text password against a stored password hash."""
    return _password_hash.verify(plain_password, password_hash)


def _get_jwt_secret(settings: Settings) -> str:
    if not settings.is_jwt_configured or settings.jwt_secret_key is None:
        raise AuthConfigurationError("JWT_SECRET_KEY is not configured in backend/.env.")
    return settings.jwt_secret_key.get_secret_value().strip()


def create_access_token(
    subject: str,
    settings: Settings,
    expires_delta: timedelta | None = None,
) -> tuple[str, int]:
    """Create a signed JWT access token and return (token, expires_in_seconds)."""
    secret = _get_jwt_secret(settings)
    now = datetime.now(timezone.utc)
    delta = expires_delta or timedelta(minutes=settings.access_token_expire_minutes)
    expire_at = now + delta

    payload: dict[str, Any] = {
        "sub": subject,
        "jti": str(uuid4()),
        "type": "access",
        "iat": now,
        "exp": expire_at,
    }
    token = jwt.encode(payload, secret, algorithm=settings.jwt_algorithm)
    return token, int(delta.total_seconds())


def decode_access_token(token: str, settings: Settings) -> dict[str, Any]:
    """Decode and validate a JWT access token."""
    secret = _get_jwt_secret(settings)
    payload = jwt.decode(
        token,
        secret,
        algorithms=[settings.jwt_algorithm],
        options={"require": ["sub", "exp", "jti", "type"]},
    )
    if payload.get("type") != "access":
        raise jwt.InvalidTokenError("Invalid token type.")
    return payload

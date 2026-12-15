"""Authentication and repository dependencies for protected endpoints."""

from dataclasses import dataclass
from typing import Any

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pymongo.errors import PyMongoError

from app.core.config import Settings, get_settings
from app.core.security import AuthConfigurationError, decode_access_token
from app.db.mongodb import mongodb_manager
from app.db.repositories.project_repository import ProjectRepository
from app.db.repositories.user_repository import UserRepository
from app.schemas.auth import UserResponse

_bearer_scheme = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class AuthContext:
    """Authenticated user paired with decoded JWT claims."""

    user: UserResponse
    token_payload: dict[str, Any]


async def _get_active_database(settings: Settings) -> Any:
    """Ensure MongoDB is configured and initialized before returning the database."""
    if not settings.is_mongodb_configured:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database is not configured.",
        )

    if not mongodb_manager.is_initialized:
        await mongodb_manager.connect(settings)

    if not mongodb_manager.is_initialized:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database connection is unavailable.",
        )

    return mongodb_manager.get_database()


async def get_user_repository(
    settings: Settings = Depends(get_settings),
) -> UserRepository:
    """Provide a UserRepository backed by the active MongoDB database."""
    return UserRepository(await _get_active_database(settings))


async def get_project_repository(
    settings: Settings = Depends(get_settings),
) -> ProjectRepository:
    """Provide a ProjectRepository backed by the active MongoDB database."""
    return ProjectRepository(await _get_active_database(settings))


def _unauthorized(detail: str = "Could not validate credentials.") -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


async def get_auth_context(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    settings: Settings = Depends(get_settings),
    repo: UserRepository = Depends(get_user_repository),
) -> AuthContext:
    """Validate Bearer JWT, reject revoked/expired tokens, and load the current user."""
    if credentials is None or credentials.scheme.lower() != "bearer" or not credentials.credentials:
        raise _unauthorized("Authentication required.")

    try:
        payload = decode_access_token(credentials.credentials, settings)
    except AuthConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except jwt.ExpiredSignatureError as exc:
        raise _unauthorized("Session expired. Please log in again.") from exc
    except jwt.InvalidTokenError as exc:
        raise _unauthorized("Invalid authentication token.") from exc

    user_id = str(payload.get("sub", ""))
    jti = str(payload.get("jti", ""))
    if not user_id or not jti:
        raise _unauthorized("Invalid authentication token.")

    try:
        if await repo.is_token_revoked(jti):
            raise _unauthorized("Session has been logged out.")
        user_doc = await repo.get_by_id(user_id)
    except PyMongoError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database error while verifying session.",
        ) from exc

    if user_doc is None:
        raise _unauthorized("User account no longer exists.")

    return AuthContext(
        user=UserResponse(**user_doc),
        token_payload=payload,
    )


async def get_current_user(
    auth: AuthContext = Depends(get_auth_context),
) -> UserResponse:
    """Return the currently authenticated user."""
    return auth.user

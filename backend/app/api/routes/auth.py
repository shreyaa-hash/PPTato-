"""Authentication routes: signup, login, current user, and logout."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from pymongo.errors import PyMongoError

from app.api.dependencies.auth import AuthContext, get_auth_context, get_current_user, get_user_repository
from app.core.config import Settings, get_settings
from app.core.security import (
    AuthConfigurationError,
    create_access_token,
    hash_password,
    verify_password,
)
from app.db.mongodb import mongodb_manager
from app.db.repositories.user_repository import (
    DuplicateEmailError,
    UserRepository,
    serialize_user_document,
)
from app.schemas.auth import (
    LoginRequest,
    LogoutResponse,
    SignupRequest,
    TokenResponse,
    UserResponse,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/signup",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user account",
)
async def signup(
    payload: SignupRequest,
    settings: Settings = Depends(get_settings),
    repo: UserRepository = Depends(get_user_repository),
) -> TokenResponse:
    """Create a new user in MongoDB with an Argon2id password hash and issue a JWT."""
    try:
        if not mongodb_manager.indexes_ensured:
            await mongodb_manager.ensure_indexes()
        existing = await repo.get_by_email(payload.email)
        if existing is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists.",
            )

        password_hash = hash_password(payload.password)
        user_doc = await repo.create_user(
            name=payload.name,
            email=payload.email,
            password_hash=password_hash,
        )
        token, expires_in = create_access_token(user_doc["id"], settings)
    except DuplicateEmailError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        ) from exc
    except AuthConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except PyMongoError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to register user due to a database error.",
        ) from exc

    return TokenResponse(
        access_token=token,
        expires_in=expires_in,
        user=UserResponse(**user_doc),
    )


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Authenticate user and issue JWT access token",
)
async def login(
    payload: LoginRequest,
    settings: Settings = Depends(get_settings),
    repo: UserRepository = Depends(get_user_repository),
) -> TokenResponse:
    """Verify credentials and return a signed JWT access token."""
    try:
        user_record = await repo.get_by_email(payload.email)
    except PyMongoError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to verify credentials due to a database error.",
        ) from exc

    if user_record is None or not verify_password(payload.password, user_record["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    safe_user = serialize_user_document(user_record)
    try:
        token, expires_in = create_access_token(safe_user["id"], settings)
    except AuthConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc

    return TokenResponse(
        access_token=token,
        expires_in=expires_in,
        user=UserResponse(**safe_user),
    )


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get current authenticated user",
)
async def get_me(current_user: UserResponse = Depends(get_current_user)) -> UserResponse:
    """Return the authenticated user's own account details."""
    return current_user


@router.post(
    "/logout",
    response_model=LogoutResponse,
    summary="Log out and revoke the current access token",
)
async def logout(
    auth: AuthContext = Depends(get_auth_context),
    repo: UserRepository = Depends(get_user_repository),
) -> LogoutResponse:
    """Revoke the active access token so it can no longer be used."""
    jti = str(auth.token_payload["jti"])
    exp_ts = float(auth.token_payload["exp"])
    expires_at = datetime.fromtimestamp(exp_ts, tz=timezone.utc)

    try:
        await repo.revoke_token(jti=jti, expires_at=expires_at)
    except PyMongoError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to complete logout due to a database error.",
        ) from exc

    return LogoutResponse(message="Logged out successfully.")

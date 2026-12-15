"""Data access layer for the MongoDB users and revoked_tokens collections."""

from datetime import datetime, timezone
from typing import Any

from bson import ObjectId
from bson.errors import InvalidId
from pymongo.errors import DuplicateKeyError


class DuplicateEmailError(Exception):
    """Raised when attempting to create a user with an already-registered email."""


def serialize_user_document(doc: dict[str, Any]) -> dict[str, Any]:
    """Convert a MongoDB user document into a safe dict without password_hash."""
    return {
        "id": str(doc["_id"]),
        "name": doc["name"],
        "email": doc["email"],
        "created_at": doc["created_at"],
        "updated_at": doc["updated_at"],
    }


class UserRepository:
    """Encapsulates MongoDB persistence for users and revoked access tokens."""

    def __init__(self, db: Any) -> None:
        self._users = db["users"]
        self._revoked_tokens = db["revoked_tokens"]

    async def ensure_indexes(self) -> None:
        """Ensure unique and TTL indexes exist."""
        await self._users.create_index("email", unique=True, name="uq_users_email")
        await self._revoked_tokens.create_index("jti", unique=True, name="uq_revoked_jti")
        await self._revoked_tokens.create_index(
            "expires_at",
            expireAfterSeconds=0,
            name="ttl_revoked_tokens_exp",
        )

    async def get_by_email(self, email: str) -> dict[str, Any] | None:
        """Fetch raw user document (including password_hash for verification) by email."""
        normalized_email = email.strip().lower()
        return await self._users.find_one({"email": normalized_email})

    async def get_by_id(self, user_id: str) -> dict[str, Any] | None:
        """Fetch user document by string ObjectId, excluding password_hash."""
        try:
            oid = ObjectId(user_id)
        except (InvalidId, TypeError):
            return None
        doc = await self._users.find_one({"_id": oid}, {"password_hash": 0})
        if doc is None:
            return None
        return serialize_user_document(doc)

    async def create_user(
        self,
        name: str,
        email: str,
        password_hash: str,
    ) -> dict[str, Any]:
        """Insert a new user record and return its safe public representation."""
        now = datetime.now(timezone.utc)
        normalized_email = email.strip().lower()
        document = {
            "name": name.strip(),
            "email": normalized_email,
            "password_hash": password_hash,
            "created_at": now,
            "updated_at": now,
        }
        try:
            result = await self._users.insert_one(document)
        except DuplicateKeyError as exc:
            raise DuplicateEmailError("An account with this email already exists.") from exc

        document["_id"] = result.inserted_id
        return serialize_user_document(document)

    async def revoke_token(self, jti: str, expires_at: datetime) -> None:
        """Record a token ID in the revoked_tokens collection until its expiration."""
        await self._revoked_tokens.update_one(
            {"jti": jti},
            {"$setOnInsert": {"jti": jti, "expires_at": expires_at}},
            upsert=True,
        )

    async def is_token_revoked(self, jti: str) -> bool:
        """Return True if the token ID has been explicitly revoked via logout."""
        found = await self._revoked_tokens.find_one({"jti": jti}, {"_id": 1})
        return found is not None

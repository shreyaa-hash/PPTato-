"""MongoDB Atlas async client lifecycle and health verification."""

from time import perf_counter
from typing import Any

import certifi
from pymongo import AsyncMongoClient
from pymongo.errors import ConfigurationError, PyMongoError

from app.core.config import Settings


class MongoDBManager:
    """Manages the shared AsyncMongoClient instance for MongoDB Atlas."""

    def __init__(self) -> None:
        self._client: AsyncMongoClient[dict[str, Any]] | None = None
        self._db_name: str = "pptato"
        self._init_error: str | None = None
        self._indexes_ensured: bool = False

    @property
    def is_initialized(self) -> bool:
        """Return True if the MongoDB client has been created."""
        return self._client is not None

    @property
    def indexes_ensured(self) -> bool:
        """Return True if required collection indexes have been created for this client."""
        return self._indexes_ensured

    async def connect(self, settings: Settings) -> None:
        """Initialize the MongoDB client if MONGODB_URI is configured."""
        self._db_name = settings.mongodb_db_name
        self._init_error = None
        self._indexes_ensured = False

        if not settings.is_mongodb_configured or settings.mongodb_uri is None:
            self._client = None
            return

        uri = settings.mongodb_uri.get_secret_value().strip()
        try:
            # Use certifi CA bundle so TLS verification works reliably on Windows with Atlas.
            self._client = AsyncMongoClient(
                uri,
                serverSelectionTimeoutMS=settings.mongodb_server_selection_timeout_ms,
                tlsCAFile=certifi.where(),
            )
        except (ConfigurationError, PyMongoError, ValueError) as exc:
            self._client = None
            self._init_error = f"Invalid MongoDB configuration ({type(exc).__name__})."

    async def close(self) -> None:
        """Close the MongoDB client cleanly during shutdown."""
        if self._client is not None:
            await self._client.close()
            self._client = None
        self._indexes_ensured = False

    def get_database(self) -> Any:
        """Return the configured MongoDB database handle."""
        if self._client is None:
            raise RuntimeError("MongoDB client is not initialized.")
        return self._client[self._db_name]

    async def ensure_indexes(self) -> None:
        """Create required MongoDB indexes for Phase 2–5 collections if connected."""
        if self._client is None or self._indexes_ensured:
            return
        from app.db.repositories.deliverable_repository import DeliverableRepository
        from app.db.repositories.document_repository import DocumentRepository
        from app.db.repositories.presentation_repository import PresentationRepository
        from app.db.repositories.project_repository import ProjectRepository
        from app.db.repositories.user_repository import UserRepository

        db = self.get_database()
        await UserRepository(db).ensure_indexes()
        await ProjectRepository(db).ensure_indexes()
        await DocumentRepository(db).ensure_indexes()
        await PresentationRepository(db).ensure_indexes()
        await DeliverableRepository(db).ensure_indexes()
        await db["project_collaborators"].create_index(
            [("project_id", 1), ("user_id", 1)],
            unique=True,
            name="uq_project_collaborator",
        )
        await db["project_comments"].create_index(
            [("project_id", 1), ("created_at", -1)],
            name="idx_project_comments",
        )
        await db["project_activity"].create_index(
            [("project_id", 1), ("created_at", -1)],
            name="idx_project_activity",
        )
        await db["flowsync_runs"].create_index(
            [("project_id", 1), ("created_at", -1)],
            name="idx_flowsync_runs",
        )
        await db["workflow_definitions"].create_index(
            [("owner_id", 1), ("updated_at", -1)],
            name="idx_workflows_owner",
        )
        await db["workflow_runs"].create_index(
            [("workflow_id", 1), ("created_at", -1)],
            name="idx_workflow_runs",
        )
        await db["usage_events"].create_index(
            [("user_id", 1), ("created_at", -1)],
            name="idx_usage_user",
        )
        self._indexes_ensured = True

    async def verify_connection(self, settings: Settings) -> tuple[bool, float | None, str]:
        """Ping MongoDB Atlas and return (connected, latency_ms, status_message)."""
        if not settings.is_mongodb_configured:
            return (
                False,
                None,
                "MONGODB_URI is not configured. Set it in backend/.env to verify Atlas connectivity.",
            )

        if self._client is None:
            await self.connect(settings)
            if self._init_error is not None:
                return False, None, self._init_error

        if self._client is None:
            return False, None, "MongoDB client could not be initialized."

        start = perf_counter()
        try:
            await self._client.admin.command("ping")
            latency_ms = round((perf_counter() - start) * 1000, 2)
            return True, latency_ms, "MongoDB Atlas connection verified."
        except PyMongoError as exc:
            # Return exception class name without echoing raw URI or credentials.
            return False, None, f"MongoDB Atlas ping failed ({type(exc).__name__})."


mongodb_manager = MongoDBManager()

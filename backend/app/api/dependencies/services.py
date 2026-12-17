"""Dependency providers for document repositories, storage, and AI services."""

from fastapi import Depends

from app.api.dependencies.auth import _get_active_database
from app.core.config import Settings, get_settings
from app.db.repositories.deliverable_repository import DeliverableRepository
from app.db.repositories.document_repository import DocumentRepository
from app.db.repositories.presentation_repository import PresentationRepository
from app.services.ai.assistant import AIAssistantService
from app.services.ai.factory import get_ai_provider
from app.services.ai.operations import AIService
from app.services.deliverable_generator import DeliverableGeneratorService
from app.services.presentation_generator import PresentationGeneratorService
from app.services.storage import LocalStorageBackend, StorageBackend


async def get_document_repository(
    settings: Settings = Depends(get_settings),
) -> DocumentRepository:
    """Provide a DocumentRepository backed by the active MongoDB database."""
    return DocumentRepository(await _get_active_database(settings))


async def get_presentation_repository(
    settings: Settings = Depends(get_settings),
) -> PresentationRepository:
    """Provide a PresentationRepository backed by the active MongoDB database."""
    return PresentationRepository(await _get_active_database(settings))


async def get_deliverable_repository(
    settings: Settings = Depends(get_settings),
) -> DeliverableRepository:
    """Provide a DeliverableRepository backed by the active MongoDB database."""
    return DeliverableRepository(await _get_active_database(settings))


def get_storage_backend(settings: Settings = Depends(get_settings)) -> StorageBackend:
    """Provide the configured file storage backend."""
    return LocalStorageBackend(settings.resolved_upload_dir)


def get_ai_service(settings: Settings = Depends(get_settings)) -> AIService:
    """Provide the reusable AIService configured with the active AI provider."""
    provider = get_ai_provider(settings)
    return AIService(provider, max_retries=settings.ai_max_retries)


def get_presentation_generator(
    settings: Settings = Depends(get_settings),
) -> PresentationGeneratorService:
    """Provide the AI presentation generation engine."""
    provider = get_ai_provider(settings)
    return PresentationGeneratorService(
        provider,
        max_retries=settings.ai_max_retries,
        generation_timeout_seconds=settings.ai_generation_timeout_seconds,
    )


def get_assistant_service(
    settings: Settings = Depends(get_settings),
) -> AIAssistantService:
    """Provide the provider-independent AI Presentation Assistant service."""
    provider = get_ai_provider(settings)
    return AIAssistantService(provider, max_retries=settings.ai_max_retries)


def get_deliverable_generator(
    settings: Settings = Depends(get_settings),
) -> DeliverableGeneratorService:
    """Provide the AI Deliverable Generator service."""
    provider = get_ai_provider(settings)
    return DeliverableGeneratorService(
        provider,
        max_retries=settings.ai_max_retries,
        generation_timeout_seconds=settings.ai_generation_timeout_seconds,
    )

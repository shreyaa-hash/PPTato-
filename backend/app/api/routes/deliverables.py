"""Owner-scoped Deliverable Studio routes (Speaker Notes, Handouts, Reports, Quizzes)."""

import asyncio
from typing import Literal

from fastapi import APIRouter, Body, Depends, HTTPException, Query, Response, status
from pydantic import ValidationError
from pymongo.errors import PyMongoError

from app.api.dependencies.auth import get_current_user, get_project_repository
from app.api.dependencies.services import (
    get_deliverable_generator,
    get_deliverable_repository,
    get_presentation_repository,
)
from app.api.routes.documents import _ensure_owned_project
from app.api.routes.presentations import _load_existing_presentation_or_404
from app.db.mongodb import mongodb_manager
from app.db.repositories.deliverable_repository import (
    DeliverableRepository,
    InvalidDeliverableIdError,
)
from app.db.repositories.presentation_repository import PresentationRepository
from app.db.repositories.project_repository import ProjectRepository
from app.schemas.auth import UserResponse
from app.schemas.deliverable import (
    DeliverableDeleteResponse,
    DeliverableExportRequest,
    DeliverableGenerateRequest,
    DeliverableListResponse,
    DeliverableResponse,
    DeliverableType,
    DeliverableUpdateRequest,
    validate_deliverable_content,
)
from app.services.ai.base import AIProviderError
from app.services.deliverable_generator import DeliverableGeneratorService
from app.services.export.common import sanitize_export_filename
from app.services.export.deliverable_exporter import (
    export_deliverable_to_docx,
    export_deliverable_to_pdf,
)

router = APIRouter(prefix="/projects/{project_id}/deliverables", tags=["Deliverables"])


async def _get_owned_deliverable_or_404(
    project_id: str,
    deliverable_id: str,
    owner_id: str,
    repo: DeliverableRepository,
) -> dict:
    try:
        doc = await repo.get_by_id_for_owner(deliverable_id, project_id, owner_id)
    except InvalidDeliverableIdError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except PyMongoError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database operation failed.",
        ) from exc

    if doc is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Deliverable not found.")
    return doc


@router.get(
    "",
    response_model=DeliverableListResponse,
    summary="List saved deliverables for a project",
)
async def list_deliverables(
    project_id: str,
    deliverable_type: DeliverableType | None = Query(default=None),
    current_user: UserResponse = Depends(get_current_user),
    project_repo: ProjectRepository = Depends(get_project_repository),
    repo: DeliverableRepository = Depends(get_deliverable_repository),
) -> DeliverableListResponse:
    """List owner-scoped deliverables for the project, optionally filtered by category."""
    await _ensure_owned_project(project_id, current_user.id, project_repo)
    try:
        items = await repo.list_by_project_for_owner(
            project_id,
            current_user.id,
            deliverable_type=deliverable_type,
        )
    except PyMongoError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to load deliverables.",
        ) from exc
    return DeliverableListResponse(
        items=[DeliverableResponse(**item) for item in items],
        total=len(items),
    )


@router.post(
    "/generate",
    response_model=DeliverableResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Generate a new deliverable from the saved presentation",
)
async def generate_deliverable(
    project_id: str,
    payload: DeliverableGenerateRequest,
    current_user: UserResponse = Depends(get_current_user),
    project_repo: ProjectRepository = Depends(get_project_repository),
    presentation_repo: PresentationRepository = Depends(get_presentation_repository),
    repo: DeliverableRepository = Depends(get_deliverable_repository),
    generator: DeliverableGeneratorService = Depends(get_deliverable_generator),
) -> DeliverableResponse:
    """Generate and persist a deliverable without modifying the original presentation."""
    await _ensure_owned_project(project_id, current_user.id, project_repo)
    presentation = await _load_existing_presentation_or_404(
        project_id, current_user.id, presentation_repo
    )

    try:
        title, content, metadata = await generator.generate(
            presentation=presentation,
            request=payload,
        )
    except AIProviderError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc

    source_document_ids = [
        str(ref["id"])
        for ref in (presentation.get("source_documents") or [])
        if isinstance(ref, dict) and ref.get("id")
    ]
    raw_versions = presentation.get("synced_source_versions") or {}
    source_versions = {
        str(k): int(v)
        for k, v in raw_versions.items()
        if isinstance(v, (int, float))
    }

    try:
        if not mongodb_manager.indexes_ensured:
            await mongodb_manager.ensure_indexes()
        created = await repo.create_deliverable(
            project_id=project_id,
            presentation_id=presentation["id"],
            owner_id=current_user.id,
            deliverable_type=payload.deliverable_type,
            title=title,
            settings=payload.model_dump(),
            content=content,
            generation_metadata=metadata,
            source_document_ids=source_document_ids,
            source_versions=source_versions,
        )
    except PyMongoError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to save generated deliverable.",
        ) from exc

    return DeliverableResponse(**created)


@router.get(
    "/{deliverable_id}",
    response_model=DeliverableResponse,
    summary="Retrieve a single deliverable",
)
async def get_deliverable(
    project_id: str,
    deliverable_id: str,
    current_user: UserResponse = Depends(get_current_user),
    project_repo: ProjectRepository = Depends(get_project_repository),
    repo: DeliverableRepository = Depends(get_deliverable_repository),
) -> DeliverableResponse:
    await _ensure_owned_project(project_id, current_user.id, project_repo)
    doc = await _get_owned_deliverable_or_404(
        project_id, deliverable_id, current_user.id, repo
    )
    return DeliverableResponse(**doc)


@router.patch(
    "/{deliverable_id}",
    response_model=DeliverableResponse,
    summary="Edit a saved deliverable",
)
async def update_deliverable(
    project_id: str,
    deliverable_id: str,
    payload: DeliverableUpdateRequest,
    current_user: UserResponse = Depends(get_current_user),
    project_repo: ProjectRepository = Depends(get_project_repository),
    repo: DeliverableRepository = Depends(get_deliverable_repository),
) -> DeliverableResponse:
    """Validate and persist edits to an owned deliverable."""
    await _ensure_owned_project(project_id, current_user.id, project_repo)
    existing = await _get_owned_deliverable_or_404(
        project_id, deliverable_id, current_user.id, repo
    )

    try:
        validated_content = validate_deliverable_content(
            existing["deliverable_type"],
            payload.content,
        )
    except (ValidationError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"Invalid deliverable content: {exc}",
        ) from exc

    updates: dict = {"content": validated_content}
    if payload.title is not None:
        updates["title"] = payload.title

    try:
        updated = await repo.update_for_owner(
            deliverable_id, project_id, current_user.id, updates
        )
    except PyMongoError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to update deliverable.",
        ) from exc

    if updated is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Deliverable not found.")
    return DeliverableResponse(**updated)


@router.post(
    "/{deliverable_id}/regenerate",
    response_model=DeliverableResponse,
    summary="Regenerate an existing deliverable while preserving previous content on failure",
)
async def regenerate_deliverable(
    project_id: str,
    deliverable_id: str,
    current_user: UserResponse = Depends(get_current_user),
    project_repo: ProjectRepository = Depends(get_project_repository),
    presentation_repo: PresentationRepository = Depends(get_presentation_repository),
    repo: DeliverableRepository = Depends(get_deliverable_repository),
    generator: DeliverableGeneratorService = Depends(get_deliverable_generator),
) -> DeliverableResponse:
    """Regenerate deliverable content from the saved presentation; keeps previous on AI error."""
    await _ensure_owned_project(project_id, current_user.id, project_repo)
    existing = await _get_owned_deliverable_or_404(
        project_id, deliverable_id, current_user.id, repo
    )
    presentation = await _load_existing_presentation_or_404(
        project_id, current_user.id, presentation_repo
    )

    saved_settings = dict(existing.get("settings") or {})
    saved_settings["deliverable_type"] = existing["deliverable_type"]
    req = DeliverableGenerateRequest(**saved_settings)

    try:
        title, content, metadata = await generator.generate(
            presentation=presentation,
            request=req,
        )
    except AIProviderError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc

    try:
        updated = await repo.update_for_owner(
            deliverable_id,
            project_id,
            current_user.id,
            {
                "title": existing.get("title") or title,
                "content": content,
                "generation_metadata": metadata,
            },
        )
    except PyMongoError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to save regenerated deliverable.",
        ) from exc

    if updated is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Deliverable not found.")
    return DeliverableResponse(**updated)


@router.delete(
    "/{deliverable_id}",
    response_model=DeliverableDeleteResponse,
    summary="Delete a saved deliverable",
)
async def delete_deliverable(
    project_id: str,
    deliverable_id: str,
    current_user: UserResponse = Depends(get_current_user),
    project_repo: ProjectRepository = Depends(get_project_repository),
    repo: DeliverableRepository = Depends(get_deliverable_repository),
) -> DeliverableDeleteResponse:
    await _ensure_owned_project(project_id, current_user.id, project_repo)
    try:
        deleted = await repo.delete_for_owner(deliverable_id, project_id, current_user.id)
    except InvalidDeliverableIdError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except PyMongoError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to delete deliverable.",
        ) from exc

    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Deliverable not found.")
    return DeliverableDeleteResponse(message="Deliverable deleted successfully.", id=deliverable_id)


@router.post(
    "/{deliverable_id}/export/{export_format}",
    summary="Export a saved deliverable to PDF or DOCX",
)
async def export_deliverable(
    project_id: str,
    deliverable_id: str,
    export_format: Literal["pdf", "docx"],
    payload: DeliverableExportRequest = Body(default_factory=DeliverableExportRequest),
    current_user: UserResponse = Depends(get_current_user),
    project_repo: ProjectRepository = Depends(get_project_repository),
    repo: DeliverableRepository = Depends(get_deliverable_repository),
) -> Response:
    """Export Speaker Notes, Handout, Report, or Quiz to PDF or DOCX."""
    await _ensure_owned_project(project_id, current_user.id, project_repo)
    doc = await _get_owned_deliverable_or_404(
        project_id, deliverable_id, current_user.id, repo
    )

    dtype = doc["deliverable_type"]
    title = doc["title"]
    content = doc["content"]

    if export_format == "pdf":
        file_bytes = await asyncio.to_thread(
            export_deliverable_to_pdf,
            title=title,
            deliverable_type=dtype,
            content=content,
            include_answers=payload.include_answers,
        )
        media_type = "application/pdf"
    else:
        file_bytes = await asyncio.to_thread(
            export_deliverable_to_docx,
            title=title,
            deliverable_type=dtype,
            content=content,
            include_answers=payload.include_answers,
        )
        media_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

    suffix = "_student" if (dtype == "quiz" and not payload.include_answers) else ""
    filename = sanitize_export_filename(f"{title}{suffix}", export_format)
    return Response(
        content=file_bytes,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )

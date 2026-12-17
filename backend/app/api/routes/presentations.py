"""Presentation generation, retrieval, and regeneration routes."""

import asyncio
from uuid import uuid4

from fastapi import APIRouter, Body, Depends, HTTPException, Response, status
from pydantic import ValidationError
from pymongo.errors import PyMongoError

from app.api.dependencies.auth import get_current_user, get_project_repository
from app.api.dependencies.services import (
    get_document_repository,
    get_presentation_generator,
    get_presentation_repository,
)
from app.api.routes.documents import _ensure_owned_project
from app.db.mongodb import mongodb_manager
from app.db.repositories.document_repository import DocumentRepository, InvalidDocumentIdError
from app.db.repositories.presentation_repository import (
    PresentationRepository,
    RevisionConflictError,
)
from app.db.repositories.project_repository import ProjectRepository
from app.schemas.auth import UserResponse
from app.schemas.presentation import (
    GeneratePresentationRequest,
    GenerationSettingsSchema,
    PresentationResponse,
    PresentationSlide,
    PresentationUpdateRequest,
    RegeneratePresentationRequest,
    SlideCreateRequest,
    SlideReorderRequest,
)
from app.services.ai.base import AIProviderError
from app.services.export.common import sanitize_export_filename
from app.services.export.pdf_exporter import export_presentation_to_pdf
from app.services.export.pptx_exporter import export_presentation_to_pptx
from app.services.presentation_generator import (
    GenerationInProgressError,
    PresentationGeneratorService,
    SourceDocumentInput,
)

router = APIRouter(prefix="/projects/{project_id}", tags=["Presentations"])


async def _load_owned_sources(
    *,
    project_id: str,
    owner_id: str,
    document_ids: list[str],
    doc_repo: DocumentRepository,
) -> tuple[list[SourceDocumentInput], list[dict[str, str]]]:
    """Validate ownership and extractability for all selected source documents."""
    seen: set[str] = set()
    unique_ids: list[str] = []
    for doc_id in document_ids:
        cleaned = doc_id.strip()
        if cleaned and cleaned not in seen:
            seen.add(cleaned)
            unique_ids.append(cleaned)

    sources: list[SourceDocumentInput] = []
    refs: list[dict[str, str]] = []

    for doc_id in unique_ids:
        try:
            doc = await doc_repo.get_by_id_for_owner(
                doc_id,
                project_id,
                owner_id,
                include_content=True,
            )
        except InvalidDocumentIdError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid source document ID: {doc_id}",
            ) from exc
        except PyMongoError as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Database error while loading source documents.",
            ) from exc

        if doc is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Source document '{doc_id}' not found in this project.",
            )

        extracted_text = str(doc.get("extracted_text") or "").strip()
        if doc.get("extraction_status") != "completed" or not extracted_text:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=f"Source document '{doc['original_filename']}' has no extractable text.",
            )

        sources.append(
            SourceDocumentInput(
                id=str(doc["_id"]),
                original_filename=doc["original_filename"],
                file_type=doc["file_type"],
                extracted_text=extracted_text,
                version_number=int(doc.get("current_version", 1)),
            )
        )
        refs.append(
            {
                "id": str(doc["_id"]),
                "original_filename": doc["original_filename"],
                "file_type": doc["file_type"],
            }
        )

    return sources, refs


async def _execute_and_persist_generation(
    *,
    project_id: str,
    owner_id: str,
    settings_payload: GenerationSettingsSchema,
    project_repo: ProjectRepository,
    doc_repo: DocumentRepository,
    presentation_repo: PresentationRepository,
    generator: PresentationGeneratorService,
) -> PresentationResponse:
    sources, refs = await _load_owned_sources(
        project_id=project_id,
        owner_id=owner_id,
        document_ids=settings_payload.source_document_ids,
        doc_repo=doc_repo,
    )

    try:
        result = await generator.generate(
            owner_id=owner_id,
            project_id=project_id,
            settings=settings_payload,
            sources=sources,
        )
    except GenerationInProgressError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except AIProviderError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc

    try:
        if not mongodb_manager.indexes_ensured:
            await mongodb_manager.ensure_indexes()
        saved = await presentation_repo.upsert_for_project(
            project_id=project_id,
            owner_id=owner_id,
            title=result.title,
            description=result.description,
            language=settings_payload.language,
            audience=settings_payload.audience,
            tone=settings_payload.tone,
            purpose=settings_payload.purpose,
            source_documents=refs,
            synced_source_versions=result.synced_source_versions,
            generation_settings=settings_payload.model_dump(),
            generation_metadata=result.metadata,
            slides=result.slides,
        )
        await project_repo.update_for_owner(
            project_id,
            owner_id,
            {"status": "ready"},
        )
    except PyMongoError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to save generated presentation.",
        ) from exc

    return PresentationResponse(**saved)


@router.post(
    "/generate",
    response_model=PresentationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Generate and save a presentation for a project",
)
async def generate_presentation(
    project_id: str,
    payload: GeneratePresentationRequest,
    current_user: UserResponse = Depends(get_current_user),
    project_repo: ProjectRepository = Depends(get_project_repository),
    doc_repo: DocumentRepository = Depends(get_document_repository),
    presentation_repo: PresentationRepository = Depends(get_presentation_repository),
    generator: PresentationGeneratorService = Depends(get_presentation_generator),
) -> PresentationResponse:
    """Generate a validated slide deck from a prompt and/or uploaded project documents."""
    await _ensure_owned_project(project_id, current_user.id, project_repo)

    settings_payload = GenerationSettingsSchema(
        title=payload.title or "",
        topic=payload.topic or "",
        purpose=payload.purpose,
        audience=payload.audience,
        slide_count=payload.slide_count,
        language=payload.language,
        tone=payload.tone,
        additional_instructions=payload.additional_instructions,
        source_document_ids=payload.source_document_ids,
    )
    return await _execute_and_persist_generation(
        project_id=project_id,
        owner_id=current_user.id,
        settings_payload=settings_payload,
        project_repo=project_repo,
        doc_repo=doc_repo,
        presentation_repo=presentation_repo,
        generator=generator,
    )


@router.get(
    "/presentation",
    response_model=PresentationResponse,
    summary="Retrieve the saved presentation for a project",
)
async def get_project_presentation(
    project_id: str,
    current_user: UserResponse = Depends(get_current_user),
    project_repo: ProjectRepository = Depends(get_project_repository),
    presentation_repo: PresentationRepository = Depends(get_presentation_repository),
) -> PresentationResponse:
    """Fetch a previously generated presentation belonging to the authenticated user."""
    await _ensure_owned_project(project_id, current_user.id, project_repo)
    try:
        presentation = await presentation_repo.get_by_project_for_owner(
            project_id,
            current_user.id,
        )
    except PyMongoError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database error while loading presentation.",
        ) from exc

    if presentation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No generated presentation found for this project yet.",
        )
    return PresentationResponse(**presentation)


@router.post(
    "/presentation/regenerate",
    response_model=PresentationResponse,
    summary="Regenerate presentation content while preserving previous content on failure",
)
async def regenerate_project_presentation(
    project_id: str,
    payload: RegeneratePresentationRequest = Body(default_factory=RegeneratePresentationRequest),
    current_user: UserResponse = Depends(get_current_user),
    project_repo: ProjectRepository = Depends(get_project_repository),
    doc_repo: DocumentRepository = Depends(get_document_repository),
    presentation_repo: PresentationRepository = Depends(get_presentation_repository),
    generator: PresentationGeneratorService = Depends(get_presentation_generator),
) -> PresentationResponse:
    """Regenerate presentation slides; keeps the previous saved deck untouched if AI fails."""
    await _ensure_owned_project(project_id, current_user.id, project_repo)
    try:
        existing = await presentation_repo.get_by_project_for_owner(
            project_id,
            current_user.id,
        )
    except PyMongoError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database error while loading existing presentation.",
        ) from exc

    if existing is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No existing presentation found to regenerate. Use /generate first.",
        )

    prev = GenerationSettingsSchema(**existing.get("generation_settings", {}))
    overrides = payload.model_dump(exclude_unset=True)
    merged = prev.model_copy(update=overrides)
    if not merged.topic and not merged.source_document_ids:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Provide a topic or select at least one source document.",
        )

    return await _execute_and_persist_generation(
        project_id=project_id,
        owner_id=current_user.id,
        settings_payload=merged,
        project_repo=project_repo,
        doc_repo=doc_repo,
        presentation_repo=presentation_repo,
        generator=generator,
    )


def _normalize_slides_for_save(slides: list[PresentationSlide]) -> list[dict]:
    normalized: list[dict] = []
    for idx, slide in enumerate(slides, start=1):
        data = slide.model_dump()
        data["id"] = data.get("id") or uuid4().hex[:12]
        data["slide_number"] = idx
        normalized.append(data)
    return normalized


async def _load_existing_presentation_or_404(
    project_id: str,
    owner_id: str,
    presentation_repo: PresentationRepository,
) -> dict:
    try:
        presentation = await presentation_repo.get_by_project_for_owner(project_id, owner_id)
    except PyMongoError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database error while loading presentation.",
        ) from exc

    if presentation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No presentation found for this project.",
        )
    return presentation


async def _validate_slide_source_ids(
    *,
    slides: list[PresentationSlide],
    project_id: str,
    owner_id: str,
    doc_repo: DocumentRepository,
) -> None:
    """Reject any slide source_document_ids that do not belong to the owned project."""
    referenced_ids: set[str] = set()
    for slide in slides:
        for doc_id in slide.source_document_ids:
            cleaned = doc_id.strip()
            if cleaned:
                referenced_ids.add(cleaned)

    for doc_id in referenced_ids:
        try:
            doc = await doc_repo.get_by_id_for_owner(
                doc_id,
                project_id,
                owner_id,
                include_content=False,
            )
        except InvalidDocumentIdError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid source document ID: {doc_id}",
            ) from exc
        if doc is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Source document '{doc_id}' not found in this project.",
            )


@router.put(
    "/presentation",
    response_model=PresentationResponse,
    summary="Save full presentation edits, theme, and slide elements",
)
async def update_project_presentation(
    project_id: str,
    payload: PresentationUpdateRequest,
    current_user: UserResponse = Depends(get_current_user),
    project_repo: ProjectRepository = Depends(get_project_repository),
    doc_repo: DocumentRepository = Depends(get_document_repository),
    presentation_repo: PresentationRepository = Depends(get_presentation_repository),
) -> PresentationResponse:
    """Persist edited slides, theme, and visual elements for an owned project."""
    await _ensure_owned_project(project_id, current_user.id, project_repo)
    await _validate_slide_source_ids(
        slides=payload.slides,
        project_id=project_id,
        owner_id=current_user.id,
        doc_repo=doc_repo,
    )
    normalized_slides = _normalize_slides_for_save(payload.slides)

    try:
        updated = await presentation_repo.update_presentation_for_owner(
            project_id=project_id,
            owner_id=current_user.id,
            title=payload.title,
            description=payload.description,
            theme=payload.theme.model_dump(),
            slides=normalized_slides,
            expected_revision=payload.expected_revision,
        )
        if updated is not None:
            await project_repo.update_for_owner(project_id, current_user.id, {"status": "ready"})
    except RevisionConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except PyMongoError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to save presentation changes.",
        ) from exc

    if updated is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No presentation found for this project.",
        )
    return PresentationResponse(**updated)


@router.post(
    "/presentation/slides",
    response_model=PresentationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add a new slide to the presentation",
)
async def add_presentation_slide(
    project_id: str,
    payload: SlideCreateRequest = Body(default_factory=SlideCreateRequest),
    current_user: UserResponse = Depends(get_current_user),
    project_repo: ProjectRepository = Depends(get_project_repository),
    presentation_repo: PresentationRepository = Depends(get_presentation_repository),
) -> PresentationResponse:
    """Append or insert a new slide into an owned presentation."""
    await _ensure_owned_project(project_id, current_user.id, project_repo)
    existing = await _load_existing_presentation_or_404(
        project_id, current_user.id, presentation_repo
    )

    slides = [PresentationSlide(**s) for s in existing["slides"]]
    new_slide = PresentationSlide(
        id=uuid4().hex[:12],
        slide_number=len(slides) + 1,
        slide_type=payload.slide_type,
        layout=payload.layout,
        title=payload.title,
        subtitle=payload.subtitle,
        key_points=payload.key_points,
        content=payload.content,
    )
    if payload.insert_at is not None and 0 <= payload.insert_at <= len(slides):
        slides.insert(payload.insert_at, new_slide)
    else:
        slides.append(new_slide)

    updated = await presentation_repo.update_presentation_for_owner(
        project_id=project_id,
        owner_id=current_user.id,
        title=existing["title"],
        description=existing.get("description", ""),
        theme=existing["theme"],
        slides=_normalize_slides_for_save(slides),
    )
    assert updated is not None
    await project_repo.update_for_owner(project_id, current_user.id, {"status": "ready"})
    return PresentationResponse(**updated)


@router.patch(
    "/presentation/slides/reorder",
    response_model=PresentationResponse,
    summary="Reorder presentation slides",
)
async def reorder_presentation_slides(
    project_id: str,
    payload: SlideReorderRequest,
    current_user: UserResponse = Depends(get_current_user),
    project_repo: ProjectRepository = Depends(get_project_repository),
    presentation_repo: PresentationRepository = Depends(get_presentation_repository),
) -> PresentationResponse:
    """Reorder slides using an exact permutation of existing slide IDs."""
    await _ensure_owned_project(project_id, current_user.id, project_repo)
    existing = await _load_existing_presentation_or_404(
        project_id, current_user.id, presentation_repo
    )

    slides_by_id = {slide["id"]: PresentationSlide(**slide) for slide in existing["slides"]}
    if len(payload.slide_ids) != len(slides_by_id) or set(payload.slide_ids) != set(
        slides_by_id.keys()
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="slide_ids must match the exact set of slides in this presentation.",
        )

    reordered = [slides_by_id[sid] for sid in payload.slide_ids]
    updated = await presentation_repo.update_presentation_for_owner(
        project_id=project_id,
        owner_id=current_user.id,
        title=existing["title"],
        description=existing.get("description", ""),
        theme=existing["theme"],
        slides=_normalize_slides_for_save(reordered),
    )
    assert updated is not None
    await project_repo.update_for_owner(project_id, current_user.id, {"status": "ready"})
    return PresentationResponse(**updated)


@router.delete(
    "/presentation/slides/{slide_id}",
    response_model=PresentationResponse,
    summary="Delete a slide from the presentation",
)
async def delete_presentation_slide(
    project_id: str,
    slide_id: str,
    current_user: UserResponse = Depends(get_current_user),
    project_repo: ProjectRepository = Depends(get_project_repository),
    presentation_repo: PresentationRepository = Depends(get_presentation_repository),
) -> PresentationResponse:
    """Delete a slide by ID from an owned presentation (at least 1 slide must remain)."""
    await _ensure_owned_project(project_id, current_user.id, project_repo)
    existing = await _load_existing_presentation_or_404(
        project_id, current_user.id, presentation_repo
    )

    slides = [PresentationSlide(**s) for s in existing["slides"]]
    remaining = [s for s in slides if s.id != slide_id]
    if len(remaining) == len(slides):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Slide not found.")
    if not remaining:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A presentation must contain at least one slide.",
        )

    updated = await presentation_repo.update_presentation_for_owner(
        project_id=project_id,
        owner_id=current_user.id,
        title=existing["title"],
        description=existing.get("description", ""),
        theme=existing["theme"],
        slides=_normalize_slides_for_save(remaining),
    )
    assert updated is not None
    await project_repo.update_for_owner(project_id, current_user.id, {"status": "ready"})
    return PresentationResponse(**updated)


async def _load_validated_presentation_for_export(
    project_id: str,
    owner_id: str,
    project_repo: ProjectRepository,
    presentation_repo: PresentationRepository,
) -> PresentationResponse:
    await _ensure_owned_project(project_id, owner_id, project_repo)
    existing = await _load_existing_presentation_or_404(
        project_id, owner_id, presentation_repo
    )
    try:
        validated = PresentationResponse(**existing)
    except ValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Saved presentation data is invalid and cannot be exported.",
        ) from exc

    if not validated.slides:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Presentation has no slides to export.",
        )
    return validated


@router.post(
    "/presentation/export/pptx",
    summary="Export the saved presentation as an editable PowerPoint (.pptx) file",
)
async def export_presentation_pptx(
    project_id: str,
    current_user: UserResponse = Depends(get_current_user),
    project_repo: ProjectRepository = Depends(get_project_repository),
    presentation_repo: PresentationRepository = Depends(get_presentation_repository),
) -> Response:
    """Generate and return a downloadable .pptx file for the latest saved presentation."""
    validated = await _load_validated_presentation_for_export(
        project_id, current_user.id, project_repo, presentation_repo
    )
    pptx_bytes = await asyncio.to_thread(export_presentation_to_pptx, validated)
    filename = sanitize_export_filename(validated.title, "pptx")
    return Response(
        content=pptx_bytes,
        media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post(
    "/presentation/export/pdf",
    summary="Export the saved presentation as a 16:9 PDF (.pdf) file",
)
async def export_presentation_pdf(
    project_id: str,
    current_user: UserResponse = Depends(get_current_user),
    project_repo: ProjectRepository = Depends(get_project_repository),
    presentation_repo: PresentationRepository = Depends(get_presentation_repository),
) -> Response:
    """Generate and return a downloadable .pdf file for the latest saved presentation."""
    validated = await _load_validated_presentation_for_export(
        project_id, current_user.id, project_repo, presentation_repo
    )
    pdf_bytes = await asyncio.to_thread(export_presentation_to_pdf, validated)
    filename = sanitize_export_filename(validated.title, "pdf")
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )

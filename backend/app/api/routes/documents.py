"""Owner-scoped document upload, retrieval, and deletion routes."""

import asyncio

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from pymongo.errors import PyMongoError

from app.api.dependencies.auth import get_current_user, get_project_repository
from app.api.dependencies.services import (
    get_deliverable_repository,
    get_document_repository,
    get_presentation_repository,
    get_storage_backend,
)
from app.core.config import Settings, get_settings
from app.db.mongodb import mongodb_manager
from app.db.repositories.deliverable_repository import DeliverableRepository
from app.db.repositories.document_repository import (
    DocumentRepository,
    InvalidDocumentIdError,
    serialize_document_content,
    serialize_document_metadata,
)
from app.db.repositories.presentation_repository import PresentationRepository
from app.db.repositories.project_repository import InvalidProjectIdError, ProjectRepository
from app.schemas.auth import UserResponse
from app.schemas.document import (
    DependencyStatus,
    DependentDeliverableRef,
    DependentSlideRef,
    DocumentContentResponse,
    DocumentDeleteResponse,
    DocumentDependenciesResponse,
    DocumentListResponse,
    DocumentMetadataUpdateRequest,
    DocumentResponse,
    DocumentVersionListResponse,
    DocumentVersionResponse,
    DocumentVersionUploadResponse,
)
from app.services.document_extractor import (
    CorruptedDocumentError,
    DocumentValidationError,
    extract_document_text,
    validate_upload_file,
)
from app.services.storage import StorageBackend, StorageSecurityError

router = APIRouter(prefix="/projects/{project_id}/documents", tags=["Documents"])


async def _ensure_owned_project(
    project_id: str,
    owner_id: str,
    project_repo: ProjectRepository,
) -> None:
    try:
        project = await project_repo.get_by_id_for_owner(project_id, owner_id)
    except InvalidProjectIdError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except PyMongoError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database operation failed. Please try again.",
        ) from exc

    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")


async def _get_owned_document(
    *,
    project_id: str,
    document_id: str,
    owner_id: str,
    project_repo: ProjectRepository,
    doc_repo: DocumentRepository,
    include_content: bool = False,
) -> dict:
    await _ensure_owned_project(project_id, owner_id, project_repo)
    try:
        doc = await doc_repo.get_by_id_for_owner(
            document_id,
            project_id,
            owner_id,
            include_content=include_content,
        )
    except InvalidDocumentIdError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except PyMongoError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database operation failed. Please try again.",
        ) from exc

    if doc is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    return doc


@router.post(
    "",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload a PDF, DOCX, or PPTX document to a project",
)
async def upload_project_document(
    project_id: str,
    file: UploadFile = File(...),
    current_user: UserResponse = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
    project_repo: ProjectRepository = Depends(get_project_repository),
    doc_repo: DocumentRepository = Depends(get_document_repository),
    storage: StorageBackend = Depends(get_storage_backend),
) -> DocumentResponse:
    """Validate, store, and extract text from an uploaded project document."""
    await _ensure_owned_project(project_id, current_user.id, project_repo)

    raw_bytes = await file.read()
    try:
        validated = validate_upload_file(
            filename=file.filename,
            content_type=file.content_type,
            content=raw_bytes,
            max_size_bytes=settings.max_upload_size_bytes,
        )
        extraction = await asyncio.to_thread(
            extract_document_text,
            file_type=validated.file_type,
            content=validated.content,
            max_chars=settings.max_extracted_chars,
        )
    except DocumentValidationError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    except CorruptedDocumentError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    try:
        stored = storage.save_bytes(
            owner_id=current_user.id,
            project_id=project_id,
            extension=validated.file_type,
            content=validated.content,
        )
    except (StorageSecurityError, OSError) as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to persist uploaded file.",
        ) from exc

    extraction_metadata = {
        "page_count": extraction.page_count,
        "slide_count": extraction.slide_count,
        "char_count": extraction.char_count,
        "truncated": extraction.truncated,
        "message": extraction.message,
    }

    try:
        if not mongodb_manager.indexes_ensured:
            await mongodb_manager.ensure_indexes()
        record = await doc_repo.create_document(
            owner_id=current_user.id,
            project_id=project_id,
            original_filename=validated.original_filename,
            stored_filename=stored.stored_filename,
            file_type=validated.file_type,
            mime_type=validated.mime_type,
            file_size=stored.file_size,
            storage_path=stored.storage_key,
            extraction_status=extraction.status,
            extraction_metadata=extraction_metadata,
            extracted_text=extraction.text,
        )
    except PyMongoError as exc:
        # Roll back file on disk if metadata write fails.
        try:
            storage.delete(stored.storage_key)
        except (StorageSecurityError, OSError):
            pass
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to save document metadata.",
        ) from exc

    return DocumentResponse(**record)


@router.get(
    "",
    response_model=DocumentListResponse,
    summary="List uploaded documents for a project",
)
async def list_project_documents(
    project_id: str,
    current_user: UserResponse = Depends(get_current_user),
    project_repo: ProjectRepository = Depends(get_project_repository),
    doc_repo: DocumentRepository = Depends(get_document_repository),
) -> DocumentListResponse:
    """List all documents inside an owned project without returning internal storage paths."""
    await _ensure_owned_project(project_id, current_user.id, project_repo)
    try:
        items = await doc_repo.list_by_project_for_owner(project_id, current_user.id)
    except PyMongoError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database operation failed. Please try again.",
        ) from exc

    return DocumentListResponse(
        items=[DocumentResponse(**item) for item in items],
        total=len(items),
    )


@router.get(
    "/{document_id}",
    response_model=DocumentResponse,
    summary="Get document metadata and extraction status",
)
async def get_project_document(
    project_id: str,
    document_id: str,
    current_user: UserResponse = Depends(get_current_user),
    project_repo: ProjectRepository = Depends(get_project_repository),
    doc_repo: DocumentRepository = Depends(get_document_repository),
) -> DocumentResponse:
    """Retrieve metadata and extraction status for an owned project document."""
    doc = await _get_owned_document(
        project_id=project_id,
        document_id=document_id,
        owner_id=current_user.id,
        project_repo=project_repo,
        doc_repo=doc_repo,
        include_content=False,
    )
    return DocumentResponse(**serialize_document_metadata(doc))


@router.get(
    "/{document_id}/content",
    response_model=DocumentContentResponse,
    summary="Retrieve extracted text content of a document",
)
async def get_project_document_content(
    project_id: str,
    document_id: str,
    current_user: UserResponse = Depends(get_current_user),
    project_repo: ProjectRepository = Depends(get_project_repository),
    doc_repo: DocumentRepository = Depends(get_document_repository),
) -> DocumentContentResponse:
    """Retrieve extracted text for an owned project document."""
    doc = await _get_owned_document(
        project_id=project_id,
        document_id=document_id,
        owner_id=current_user.id,
        project_repo=project_repo,
        doc_repo=doc_repo,
        include_content=True,
    )
    return DocumentContentResponse(**serialize_document_content(doc))


@router.delete(
    "/{document_id}",
    response_model=DocumentDeleteResponse,
    summary="Delete a document and its stored file",
)
async def delete_project_document(
    project_id: str,
    document_id: str,
    current_user: UserResponse = Depends(get_current_user),
    project_repo: ProjectRepository = Depends(get_project_repository),
    doc_repo: DocumentRepository = Depends(get_document_repository),
    storage: StorageBackend = Depends(get_storage_backend),
) -> DocumentDeleteResponse:
    """Delete an owned project document from MongoDB and local storage."""
    await _ensure_owned_project(project_id, current_user.id, project_repo)
    try:
        deleted_doc = await doc_repo.delete_for_owner(document_id, project_id, current_user.id)
    except InvalidDocumentIdError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except PyMongoError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database operation failed. Please try again.",
        ) from exc

    if deleted_doc is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")

    for storage_key in deleted_doc.get("storage_paths", []):
        if isinstance(storage_key, str) and storage_key:
            try:
                storage.delete(storage_key)
            except (StorageSecurityError, OSError):
                # Missing or already-removed disk file should not block clean metadata deletion.
                pass

    return DocumentDeleteResponse(message="Document deleted successfully.", id=document_id)


@router.post(
    "/{document_id}/versions",
    response_model=DocumentVersionUploadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload a new immutable version of an existing project document",
)
async def upload_document_version(
    project_id: str,
    document_id: str,
    file: UploadFile = File(...),
    current_user: UserResponse = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
    project_repo: ProjectRepository = Depends(get_project_repository),
    doc_repo: DocumentRepository = Depends(get_document_repository),
    storage: StorageBackend = Depends(get_storage_backend),
) -> DocumentVersionUploadResponse:
    """Validate, extract, hash-compare, and store a new version without overwriting old versions."""
    await _get_owned_document(
        project_id=project_id,
        document_id=document_id,
        owner_id=current_user.id,
        project_repo=project_repo,
        doc_repo=doc_repo,
        include_content=False,
    )

    raw_bytes = await file.read()
    try:
        validated = validate_upload_file(
            filename=file.filename,
            content_type=file.content_type,
            content=raw_bytes,
            max_size_bytes=settings.max_upload_size_bytes,
        )
        extraction = await asyncio.to_thread(
            extract_document_text,
            file_type=validated.file_type,
            content=validated.content,
            max_chars=settings.max_extracted_chars,
        )
    except DocumentValidationError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    except CorruptedDocumentError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    try:
        stored = storage.save_bytes(
            owner_id=current_user.id,
            project_id=project_id,
            extension=validated.file_type,
            content=validated.content,
        )
    except (StorageSecurityError, OSError) as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to persist uploaded file.",
        ) from exc

    extraction_metadata = {
        "page_count": extraction.page_count,
        "slide_count": extraction.slide_count,
        "char_count": extraction.char_count,
        "truncated": extraction.truncated,
        "message": extraction.message,
    }

    try:
        if not mongodb_manager.indexes_ensured:
            await mongodb_manager.ensure_indexes()
        result = await doc_repo.add_document_version(
            document_id=document_id,
            project_id=project_id,
            owner_id=current_user.id,
            original_filename=validated.original_filename,
            stored_filename=stored.stored_filename,
            file_type=validated.file_type,
            mime_type=validated.mime_type,
            file_size=stored.file_size,
            storage_path=stored.storage_key,
            extraction_status=extraction.status,
            extraction_metadata=extraction_metadata,
            extracted_text=extraction.text,
        )
    except InvalidDocumentIdError as exc:
        try:
            storage.delete(stored.storage_key)
        except (StorageSecurityError, OSError):
            pass
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except PyMongoError as exc:
        try:
            storage.delete(stored.storage_key)
        except (StorageSecurityError, OSError):
            pass
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to save document version metadata.",
        ) from exc

    if result is None:
        try:
            storage.delete(stored.storage_key)
        except (StorageSecurityError, OSError):
            pass
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")

    if not result["content_changed"]:
        # Identical extracted text does not create a new version; remove redundant file.
        try:
            storage.delete(stored.storage_key)
        except (StorageSecurityError, OSError):
            pass

    return DocumentVersionUploadResponse(
        document=DocumentResponse(**result["document"]),
        version=DocumentVersionResponse(**result["version"]),
        content_changed=bool(result["content_changed"]),
        message=str(result["message"]),
    )


@router.get(
    "/{document_id}/versions",
    response_model=DocumentVersionListResponse,
    summary="List immutable version history for a project document",
)
async def list_document_versions(
    project_id: str,
    document_id: str,
    current_user: UserResponse = Depends(get_current_user),
    project_repo: ProjectRepository = Depends(get_project_repository),
    doc_repo: DocumentRepository = Depends(get_document_repository),
) -> DocumentVersionListResponse:
    """List all stored versions for an owned document, newest first."""
    await _get_owned_document(
        project_id=project_id,
        document_id=document_id,
        owner_id=current_user.id,
        project_repo=project_repo,
        doc_repo=doc_repo,
        include_content=False,
    )
    try:
        items = await doc_repo.list_versions_for_owner(
            document_id=document_id,
            project_id=project_id,
            owner_id=current_user.id,
        )
    except InvalidDocumentIdError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except PyMongoError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database operation failed. Please try again.",
        ) from exc

    return DocumentVersionListResponse(
        document_id=document_id,
        items=[DocumentVersionResponse(**item) for item in items],
        total=len(items),
    )


@router.post(
    "/{document_id}/versions/{version_number}/restore",
    response_model=DocumentResponse,
    summary="Safely restore an earlier immutable document version",
)
async def restore_document_version(
    project_id: str,
    document_id: str,
    version_number: int,
    current_user: UserResponse = Depends(get_current_user),
    project_repo: ProjectRepository = Depends(get_project_repository),
    doc_repo: DocumentRepository = Depends(get_document_repository),
) -> DocumentResponse:
    await _ensure_owned_project(project_id, current_user.id, project_repo)
    if version_number < 1:
        raise HTTPException(status_code=400, detail="Version number must be positive.")
    try:
        restored = await doc_repo.restore_version_for_owner(
            document_id=document_id,
            version_number=version_number,
            project_id=project_id,
            owner_id=current_user.id,
        )
    except InvalidDocumentIdError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail="Unable to restore document version.") from exc
    if restored is None:
        raise HTTPException(status_code=404, detail="Document or version not found.")
    return DocumentResponse(**restored)


@router.patch(
    "/{document_id}",
    response_model=DocumentResponse,
    summary="Update tags or source group for a project document",
)
async def update_document_metadata(
    project_id: str,
    document_id: str,
    payload: DocumentMetadataUpdateRequest,
    current_user: UserResponse = Depends(get_current_user),
    project_repo: ProjectRepository = Depends(get_project_repository),
    doc_repo: DocumentRepository = Depends(get_document_repository),
) -> DocumentResponse:
    """Update organization tags and/or source group on an owned document."""
    await _ensure_owned_project(project_id, current_user.id, project_repo)
    try:
        updated = await doc_repo.update_metadata_for_owner(
            document_id=document_id,
            project_id=project_id,
            owner_id=current_user.id,
            tags=payload.tags,
            source_group=payload.source_group,
        )
    except InvalidDocumentIdError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except PyMongoError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database operation failed. Please try again.",
        ) from exc

    if updated is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    return DocumentResponse(**updated)


@router.get(
    "/{document_id}/dependencies",
    response_model=DocumentDependenciesResponse,
    summary="Inspect verified and unassigned dependencies for a source document",
)
async def get_document_dependencies(
    project_id: str,
    document_id: str,
    current_user: UserResponse = Depends(get_current_user),
    project_repo: ProjectRepository = Depends(get_project_repository),
    doc_repo: DocumentRepository = Depends(get_document_repository),
    presentation_repo: PresentationRepository = Depends(get_presentation_repository),
    deliverable_repo: DeliverableRepository = Depends(get_deliverable_repository),
) -> DocumentDependenciesResponse:
    """Inspect which slides and deliverables reference this source document."""
    doc = await _get_owned_document(
        project_id=project_id,
        document_id=document_id,
        owner_id=current_user.id,
        project_repo=project_repo,
        doc_repo=doc_repo,
        include_content=False,
    )
    current_version = int(doc.get("current_version", 1))

    try:
        presentation = await presentation_repo.get_by_project_for_owner(
            project_id=project_id,
            owner_id=current_user.id,
        )
        deliverables = await deliverable_repo.list_by_project_for_owner(
            project_id=project_id,
            owner_id=current_user.id,
        )
    except PyMongoError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database operation failed. Please try again.",
        ) from exc

    dependent_slides: list[DependentSlideRef] = []
    presentation_uses_doc = False
    if presentation is not None:
        source_refs = presentation.get("source_documents") or []
        presentation_uses_doc = any(
            isinstance(ref, dict) and ref.get("id") == document_id for ref in source_refs
        )
        synced_versions = presentation.get("synced_source_versions") or {}
        for slide in presentation.get("slides") or []:
            if not isinstance(slide, dict):
                continue
            slide_sources = slide.get("source_document_ids") or []
            if document_id in slide_sources:
                slide_versions = slide.get("source_versions") or {}
                synced_ver = slide_versions.get(document_id)
                if synced_ver is None:
                    synced_ver = synced_versions.get(document_id)
                dependent_slides.append(
                    DependentSlideRef(
                        slide_id=str(slide.get("id", "")),
                        slide_number=int(slide.get("slide_number", 0)),
                        title=str(slide.get("title", "")),
                        synced_version=int(synced_ver) if synced_ver is not None else None,
                    )
                )

    dependent_deliverables: list[DependentDeliverableRef] = []
    for item in deliverables:
        if not isinstance(item, dict):
            continue
        deliv_sources = item.get("source_document_ids") or []
        if document_id in deliv_sources:
            deliv_versions = item.get("source_versions") or {}
            synced_ver = deliv_versions.get(document_id)
            dependent_deliverables.append(
                DependentDeliverableRef(
                    id=str(item.get("id", "")),
                    deliverable_type=str(item.get("deliverable_type", "")),
                    title=str(item.get("title", "")),
                    synced_version=int(synced_ver) if synced_ver is not None else None,
                )
            )

    dependency_status: DependencyStatus
    if dependent_slides or dependent_deliverables:
        dependency_status = "verified"
    elif presentation_uses_doc:
        dependency_status = "unassigned"
    else:
        dependency_status = "none"

    return DocumentDependenciesResponse(
        document_id=document_id,
        current_version=current_version,
        dependency_status=dependency_status,
        presentation_uses_document=presentation_uses_doc,
        dependent_slides=dependent_slides,
        dependent_deliverables=dependent_deliverables,
    )

"""Project management routes scoped to the authenticated user."""

from fastapi import APIRouter, Body, Depends, HTTPException, status
from pymongo.errors import PyMongoError

from app.api.dependencies.auth import get_current_user, get_project_repository
from app.api.dependencies.services import (
    get_deliverable_repository,
    get_document_repository,
    get_presentation_repository,
    get_storage_backend,
)
from app.db.mongodb import mongodb_manager
from app.db.repositories.deliverable_repository import DeliverableRepository
from app.db.repositories.document_repository import DocumentRepository
from app.db.repositories.presentation_repository import PresentationRepository
from app.db.repositories.project_repository import InvalidProjectIdError, ProjectRepository
from app.schemas.auth import UserResponse
from app.schemas.project import (
    ProjectCreateRequest,
    ProjectDeleteResponse,
    ProjectListResponse,
    ProjectResponse,
    ProjectUpdateRequest,
)
from app.services.storage import StorageBackend, StorageSecurityError

router = APIRouter(prefix="/projects", tags=["Projects"])


def _not_found() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Project not found.",
    )


def _bad_project_id(exc: InvalidProjectIdError) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail=str(exc),
    )


def _db_error(exc: PyMongoError) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail="Database operation failed. Please try again.",
    )


@router.post(
    "/",
    response_model=ProjectResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new presentation project",
)
async def create_project(
    payload: ProjectCreateRequest = Body(default_factory=ProjectCreateRequest),
    current_user: UserResponse = Depends(get_current_user),
    repo: ProjectRepository = Depends(get_project_repository),
) -> ProjectResponse:
    """Create a blank draft project owned by the authenticated user."""
    try:
        if not mongodb_manager.indexes_ensured:
            await mongodb_manager.ensure_indexes()
        project = await repo.create_project(
            owner_id=current_user.id,
            title=payload.title,
            description=payload.description,
        )
    except PyMongoError as exc:
        raise _db_error(exc) from exc

    return ProjectResponse(**project)


@router.get(
    "/",
    response_model=ProjectListResponse,
    summary="List projects owned by the authenticated user",
)
async def list_projects(
    current_user: UserResponse = Depends(get_current_user),
    repo: ProjectRepository = Depends(get_project_repository),
) -> ProjectListResponse:
    """Return all projects belonging to the current user, sorted by updated_at descending."""
    try:
        if hasattr(repo, "list_for_user"):
            projects = await repo.list_for_user(current_user.id)
        else:
            projects = await repo.list_by_owner(current_user.id)
    except PyMongoError as exc:
        raise _db_error(exc) from exc

    items = [ProjectResponse(**item) for item in projects]
    return ProjectListResponse(items=items, total=len(items))


@router.get(
    "/{project_id}",
    response_model=ProjectResponse,
    summary="Get a single project by ID",
)
async def get_project(
    project_id: str,
    current_user: UserResponse = Depends(get_current_user),
    repo: ProjectRepository = Depends(get_project_repository),
) -> ProjectResponse:
    """Retrieve a project owned by the authenticated user."""
    try:
        if hasattr(repo, "get_for_user"):
            project, role = await repo.get_for_user(project_id, current_user.id)
            del role
        else:
            project = await repo.get_by_id_for_owner(project_id, current_user.id)
    except InvalidProjectIdError as exc:
        raise _bad_project_id(exc) from exc
    except PyMongoError as exc:
        raise _db_error(exc) from exc

    if project is None:
        raise _not_found()

    return ProjectResponse(**project)


@router.patch(
    "/{project_id}",
    response_model=ProjectResponse,
    summary="Rename or update a project",
)
async def update_project(
    project_id: str,
    payload: ProjectUpdateRequest,
    current_user: UserResponse = Depends(get_current_user),
    repo: ProjectRepository = Depends(get_project_repository),
) -> ProjectResponse:
    """Update title, description, or status for a project owned by the authenticated user."""
    updates = payload.model_dump(exclude_unset=True)
    try:
        if hasattr(repo, "get_for_user"):
            project, role = await repo.get_for_user(project_id, current_user.id)
            if project is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
            if role not in ("owner", "editor"):
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Editor or owner permission required.")
            updated = await repo.update_for_user(project_id, current_user.id, updates, role)
        else:
            updated = await repo.update_for_owner(project_id, current_user.id, updates)
    except InvalidProjectIdError as exc:
        raise _bad_project_id(exc) from exc
    except PyMongoError as exc:
        raise _db_error(exc) from exc

    if updated is None:
        raise _not_found()

    return ProjectResponse(**updated)


@router.post(
    "/{project_id}/duplicate",
    response_model=ProjectResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Duplicate an existing project",
)
async def duplicate_project(
    project_id: str,
    current_user: UserResponse = Depends(get_current_user),
    repo: ProjectRepository = Depends(get_project_repository),
) -> ProjectResponse:
    """Duplicate a user's project into a brand-new project record."""
    try:
        duplicated = await repo.duplicate_for_owner(project_id, current_user.id)
    except InvalidProjectIdError as exc:
        raise _bad_project_id(exc) from exc
    except PyMongoError as exc:
        raise _db_error(exc) from exc

    if duplicated is None:
        raise _not_found()

    return ProjectResponse(**duplicated)


@router.delete(
    "/{project_id}",
    response_model=ProjectDeleteResponse,
    summary="Delete a project",
)
async def delete_project(
    project_id: str,
    current_user: UserResponse = Depends(get_current_user),
    repo: ProjectRepository = Depends(get_project_repository),
    doc_repo: DocumentRepository = Depends(get_document_repository),
    presentation_repo: PresentationRepository = Depends(get_presentation_repository),
    deliverable_repo: DeliverableRepository = Depends(get_deliverable_repository),
    storage: StorageBackend = Depends(get_storage_backend),
) -> ProjectDeleteResponse:
    """Permanently delete a project, its presentation, deliverables, and uploaded documents."""
    try:
        deleted = await repo.delete_for_owner(project_id, current_user.id)
        if deleted:
            storage_keys = await doc_repo.delete_all_for_project(project_id, current_user.id)
            await presentation_repo.delete_for_project(project_id, current_user.id)
            await deliverable_repo.delete_all_for_project(project_id, current_user.id)
        else:
            storage_keys = []
    except InvalidProjectIdError as exc:
        raise _bad_project_id(exc) from exc
    except PyMongoError as exc:
        raise _db_error(exc) from exc

    if not deleted:
        raise _not_found()

    for key in storage_keys:
        try:
            storage.delete(key)
        except (StorageSecurityError, OSError):
            pass

    return ProjectDeleteResponse(message="Project deleted successfully.", id=project_id)

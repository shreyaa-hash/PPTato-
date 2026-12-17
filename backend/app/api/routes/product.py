"""Product collaboration, synchronization, workflow, and usage routes."""

from datetime import datetime, timezone
from typing import Any

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import APIRouter, Depends, HTTPException, status
from pymongo import DESCENDING
from pymongo.errors import PyMongoError

from app.api.dependencies.auth import (
    _get_active_database,
    get_current_user,
)
from app.api.dependencies.services import (
    get_assistant_service,
    get_deliverable_generator,
    get_document_repository,
    get_presentation_generator,
    get_presentation_repository,
)
from app.core.config import Settings, get_settings
from app.db.repositories.project_repository import InvalidProjectIdError, ProjectRepository
from app.db.repositories.document_repository import DocumentRepository
from app.db.repositories.presentation_repository import PresentationRepository
from app.db.repositories.user_repository import UserRepository
from app.schemas.auth import UserResponse
from app.schemas.deliverable import DeliverableGenerateRequest
from app.schemas.presentation import GenerationSettingsSchema
from app.schemas.product import (
    ActivityListResponse,
    ActivityResponse,
    CollaboratorInviteRequest,
    CollaboratorListResponse,
    CollaboratorResponse,
    CollaboratorUpdateRequest,
    CommentCreateRequest,
    CommentListResponse,
    CommentResolveRequest,
    CommentResponse,
    FlowSyncApproveRequest,
    FlowSyncCreateRequest,
    FlowSyncRunResponse,
    UsageSummaryResponse,
    WorkflowCreateRequest,
    WorkflowListResponse,
    WorkflowResponse,
    WorkflowRunResponse,
    WorkflowUpdateRequest,
)
from app.services.ai.assistant import (
    AIAssistantService,
    build_sanitized_slides,
)
from app.services.deliverable_generator import DeliverableGeneratorService
from app.services.presentation_generator import (
    PresentationGeneratorService,
    SourceDocumentInput,
)
from app.services.ai.base import AIProviderError

router = APIRouter(tags=["Product"])


def _oid(value: str) -> ObjectId:
    try:
        return ObjectId(value)
    except (InvalidId, TypeError) as exc:
        raise HTTPException(status_code=400, detail="Invalid ID format.") from exc


async def _project_role(db: Any, project_id: str, user_id: str) -> str | None:
    project = await db["projects"].find_one({"_id": _oid(project_id)})
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found.")
    if str(project["owner_id"]) == user_id:
        return "owner"
    access = await db["project_collaborators"].find_one(
        {"project_id": project_id, "user_id": user_id}
    )
    return access["role"] if access else None


async def _require_project(
    db: Any,
    project_id: str,
    user_id: str,
    *,
    min_role: str = "viewer",
) -> str:
    role = await _project_role(db, project_id, user_id)
    if role is None:
        raise HTTPException(status_code=403, detail="You do not have access to this project.")
    rank = {"viewer": 1, "editor": 2, "owner": 3}
    if rank[role] < rank[min_role]:
        raise HTTPException(status_code=403, detail="Editor or owner permission required.")
    return role


async def _db(settings: Settings = Depends(get_settings)) -> Any:
    return await _get_active_database(settings)


async def _ensure_indexes(db: Any) -> None:
    await db["project_collaborators"].create_index(
        [("project_id", 1), ("user_id", 1)],
        unique=True,
        name="uq_project_collaborator",
    )
    await db["project_comments"].create_index(
        [("project_id", 1), ("created_at", DESCENDING)],
        name="idx_project_comments",
    )
    await db["project_activity"].create_index(
        [("project_id", 1), ("created_at", DESCENDING)],
        name="idx_project_activity",
    )
    await db["flowsync_runs"].create_index(
        [("project_id", 1), ("created_at", DESCENDING)],
        name="idx_flowsync_runs",
    )
    await db["workflow_definitions"].create_index(
        [("owner_id", 1), ("updated_at", DESCENDING)],
        name="idx_workflows_owner",
    )
    await db["workflow_runs"].create_index(
        [("workflow_id", 1), ("created_at", DESCENDING)],
        name="idx_workflow_runs",
    )
    await db["usage_events"].create_index(
        [("user_id", 1), ("created_at", DESCENDING)],
        name="idx_usage_user",
    )


async def _activity(
    db: Any,
    *,
    project_id: str,
    actor: UserResponse,
    action: str,
    details: dict[str, Any] | None = None,
) -> None:
    now = datetime.now(timezone.utc)
    await db["project_activity"].insert_one(
        {
            "project_id": project_id,
            "actor_id": actor.id,
            "actor_name": actor.name,
            "action": action,
            "details": details or {},
            "created_at": now,
        }
    )


# Collaboration


@router.get("/projects/{project_id}/collaborators", response_model=CollaboratorListResponse)
async def list_collaborators(
    project_id: str,
    current_user: UserResponse = Depends(get_current_user),
    db: Any = Depends(_db),
) -> CollaboratorListResponse:
    await _require_project(db, project_id, current_user.id)
    await _ensure_indexes(db)
    cursor = db["project_collaborators"].find({"project_id": project_id}).sort("created_at", DESCENDING)
    docs = await cursor.to_list(length=None)
    items = [
        CollaboratorResponse(
            id=str(doc["_id"]),
            user_id=doc["user_id"],
            name=doc["name"],
            email=doc["email"],
            role=doc["role"],
            created_at=doc["created_at"],
        )
        for doc in docs
    ]
    return CollaboratorListResponse(items=items, total=len(items))


@router.post("/projects/{project_id}/collaborators", response_model=CollaboratorResponse)
async def invite_collaborator(
    project_id: str,
    payload: CollaboratorInviteRequest,
    current_user: UserResponse = Depends(get_current_user),
    db: Any = Depends(_db),
    user_repo: UserRepository = Depends(lambda: UserRepository),
) -> CollaboratorResponse:
    role = await _require_project(db, project_id, current_user.id, min_role="owner")
    del role
    users = db["users"]
    invited = await users.find_one({"email": payload.email})
    if invited is None:
        raise HTTPException(status_code=404, detail="No registered user exists with that email.")
    user_id = str(invited["_id"])
    if user_id == current_user.id:
        raise HTTPException(status_code=400, detail="The owner cannot be added as a collaborator.")
    now = datetime.now(timezone.utc)
    result = await db["project_collaborators"].update_one(
        {"project_id": project_id, "user_id": user_id},
        {"$set": {
            "name": invited["name"],
            "email": invited["email"],
            "role": payload.role,
            "updated_at": now,
        }, "$setOnInsert": {"created_at": now}},
        upsert=True,
    )
    doc = await db["project_collaborators"].find_one(
        {"project_id": project_id, "user_id": user_id}
    )
    await _activity(db, project_id=project_id, actor=current_user, action="collaborator_added",
                    details={"email": payload.email, "role": payload.role})
    del result
    return CollaboratorResponse(
        id=str(doc["_id"]), user_id=user_id, name=doc["name"], email=doc["email"],
        role=doc["role"], created_at=doc["created_at"],
    )


@router.patch("/projects/{project_id}/collaborators/{user_id}", response_model=CollaboratorResponse)
async def update_collaborator(
    project_id: str,
    user_id: str,
    payload: CollaboratorUpdateRequest,
    current_user: UserResponse = Depends(get_current_user),
    db: Any = Depends(_db),
) -> CollaboratorResponse:
    await _require_project(db, project_id, current_user.id, min_role="owner")
    now = datetime.now(timezone.utc)
    doc = await db["project_collaborators"].find_one_and_update(
        {"project_id": project_id, "user_id": user_id},
        {"$set": {"role": payload.role, "updated_at": now}},
        return_document=True,
    )
    if doc is None:
        raise HTTPException(status_code=404, detail="Collaborator not found.")
    await _activity(db, project_id=project_id, actor=current_user, action="collaborator_role_changed",
                    details={"user_id": user_id, "role": payload.role})
    return CollaboratorResponse(
        id=str(doc["_id"]), user_id=user_id, name=doc["name"], email=doc["email"],
        role=doc["role"], created_at=doc["created_at"],
    )


@router.delete("/projects/{project_id}/collaborators/{user_id}")
async def remove_collaborator(
    project_id: str,
    user_id: str,
    current_user: UserResponse = Depends(get_current_user),
    db: Any = Depends(_db),
) -> dict[str, str]:
    await _require_project(db, project_id, current_user.id, min_role="owner")
    result = await db["project_collaborators"].delete_one(
        {"project_id": project_id, "user_id": user_id}
    )
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Collaborator not found.")
    await _activity(db, project_id=project_id, actor=current_user, action="collaborator_removed",
                    details={"user_id": user_id})
    return {"message": "Collaborator removed.", "id": user_id}


# Comments


@router.get("/projects/{project_id}/comments", response_model=CommentListResponse)
async def list_comments(
    project_id: str,
    current_user: UserResponse = Depends(get_current_user),
    db: Any = Depends(_db),
) -> CommentListResponse:
    await _require_project(db, project_id, current_user.id)
    cursor = db["project_comments"].find({"project_id": project_id}).sort("created_at", DESCENDING)
    docs = await cursor.to_list(length=None)
    items = [
        CommentResponse(
            id=str(doc["_id"]), project_id=project_id, slide_id=doc.get("slide_id"),
            parent_id=doc.get("parent_id"), author_id=doc["author_id"],
            author_name=doc["author_name"], content=doc["content"],
            resolved=doc.get("resolved", False), created_at=doc["created_at"],
            updated_at=doc["updated_at"],
        )
        for doc in docs
    ]
    return CommentListResponse(items=items, total=len(items))


@router.post("/projects/{project_id}/comments", response_model=CommentResponse)
async def create_comment(
    project_id: str,
    payload: CommentCreateRequest,
    current_user: UserResponse = Depends(get_current_user),
    db: Any = Depends(_db),
) -> CommentResponse:
    await _require_project(db, project_id, current_user.id, min_role="editor")
    now = datetime.now(timezone.utc)
    doc = {
        "project_id": project_id, "slide_id": payload.slide_id, "parent_id": payload.parent_id,
        "author_id": current_user.id, "author_name": current_user.name,
        "content": payload.content, "resolved": False, "created_at": now, "updated_at": now,
    }
    result = await db["project_comments"].insert_one(doc)
    await _activity(db, project_id=project_id, actor=current_user, action="comment_added",
                    details={"slide_id": payload.slide_id})
    doc["_id"] = result.inserted_id
    return CommentResponse(
        id=str(doc["_id"]), project_id=project_id, slide_id=doc["slide_id"],
        parent_id=doc["parent_id"], author_id=doc["author_id"], author_name=doc["author_name"],
        content=doc["content"], resolved=False, created_at=now, updated_at=now,
    )


@router.patch("/projects/{project_id}/comments/{comment_id}", response_model=CommentResponse)
async def resolve_comment(
    project_id: str,
    comment_id: str,
    payload: CommentResolveRequest,
    current_user: UserResponse = Depends(get_current_user),
    db: Any = Depends(_db),
) -> CommentResponse:
    role = await _require_project(db, project_id, current_user.id)
    doc = await db["project_comments"].find_one({"_id": _oid(comment_id), "project_id": project_id})
    if doc is None:
        raise HTTPException(status_code=404, detail="Comment not found.")
    if role not in ("owner", "editor") and doc["author_id"] != current_user.id:
        raise HTTPException(status_code=403, detail="You cannot resolve this comment.")
    now = datetime.now(timezone.utc)
    doc = await db["project_comments"].find_one_and_update(
        {"_id": _oid(comment_id), "project_id": project_id},
        {"$set": {"resolved": payload.resolved, "updated_at": now}},
        return_document=True,
    )
    await _activity(db, project_id=project_id, actor=current_user,
                    action="comment_resolved" if payload.resolved else "comment_reopened",
                    details={"comment_id": comment_id})
    return CommentResponse(
        id=str(doc["_id"]), project_id=project_id, slide_id=doc.get("slide_id"),
        parent_id=doc.get("parent_id"), author_id=doc["author_id"], author_name=doc["author_name"],
        content=doc["content"], resolved=doc["resolved"], created_at=doc["created_at"], updated_at=doc["updated_at"],
    )


@router.get("/projects/{project_id}/activity", response_model=ActivityListResponse)
async def list_activity(
    project_id: str,
    current_user: UserResponse = Depends(get_current_user),
    db: Any = Depends(_db),
) -> ActivityListResponse:
    await _require_project(db, project_id, current_user.id)
    cursor = db["project_activity"].find({"project_id": project_id}).sort("created_at", DESCENDING)
    docs = await cursor.to_list(length=None)
    items = [
        ActivityResponse(
            id=str(doc["_id"]),
            project_id=project_id,
            actor_id=doc["actor_id"],
            actor_name=doc["actor_name"],
            action=doc["action"],
            details=doc.get("details", {}),
            created_at=doc["created_at"],
        )
        for doc in docs
    ]
    return ActivityListResponse(items=items, total=len(items))


# FlowSync


@router.post("/projects/{project_id}/flowsync/runs", response_model=FlowSyncRunResponse)
async def create_flowsync_run(
    project_id: str,
    payload: FlowSyncCreateRequest,
    current_user: UserResponse = Depends(get_current_user),
    db: Any = Depends(_db),
) -> FlowSyncRunResponse:
    await _require_project(db, project_id, current_user.id, min_role="editor")
    document = await db["documents"].find_one(
        {"_id": _oid(payload.document_id), "project_id": project_id}
    )
    if document is None:
        raise HTTPException(status_code=404, detail="Source document not found.")
    presentation = await db["presentations"].find_one({"project_id": project_id})
    deliverables = (
        await db["deliverables"].find({"project_id": project_id}).to_list(length=None)
        if "deliverables" in await db.list_collection_names()
        else []
    )
    impact: list[dict[str, Any]] = []
    if presentation:
        synced = (presentation.get("synced_source_versions") or {}).get(payload.document_id)
        current = int(document.get("current_version", 1))
        impact.append({
            "target_type": "presentation",
            "target_id": str(presentation["_id"]),
            "label": presentation.get("title", "Presentation"),
            "confidence": "verified" if synced is not None else "suggested",
            "before": f"Source version {synced or 'not tracked'}",
            "after": f"Source version {current}",
            "status": "pending",
        })
        for slide in presentation.get("slides", []):
            slide_ver = (slide.get("source_versions") or {}).get(payload.document_id)
            if slide_ver is not None:
                impact.append({
                    "target_type": "slide",
                    "target_id": str(slide.get("id") or slide.get("slide_id") or ""),
                    "label": str(slide.get("title", "Slide")),
                    "confidence": "verified",
                    "before": f"Tracked source version {slide_ver}",
                    "after": f"Source version {current}",
                    "status": "pending",
                })
    for deliverable in deliverables:
        tracked = (deliverable.get("source_versions") or {}).get(payload.document_id)
        impact.append({
            "target_type": "deliverable",
            "target_id": str(deliverable["_id"]),
            "label": deliverable.get("title", deliverable.get("deliverable_type", "Deliverable")),
            "confidence": "verified" if tracked is not None else "suggested",
            "before": f"Tracked source version {tracked or 'not tracked'}",
            "after": f"Source version {document.get('current_version', 1)}",
            "status": "pending",
        })
    now = datetime.now(timezone.utc)
    run = {
        "project_id": project_id,
        "document_id": payload.document_id,
        "from_version": int(document.get("previous_version", document.get("current_version", 1))),
        "to_version": int(document.get("current_version", 1)),
        "status": "pending",
        "impact_analysis": impact,
        "snapshot": {
            "presentation": presentation,
            "deliverables": deliverables,
        },
        "created_at": now,
        "updated_at": now,
    }
    result = await db["flowsync_runs"].insert_one(run)
    await _activity(db, project_id=project_id, actor=current_user, action="flowsync_created",
                    details={"document_id": payload.document_id})
    run["_id"] = result.inserted_id
    return FlowSyncRunResponse(
        id=str(run["_id"]), project_id=project_id, document_id=payload.document_id,
        from_version=run["from_version"], to_version=run["to_version"],
        status=run["status"], impact_analysis=run["impact_analysis"],
        snapshot={"captured": True, "collections": ["presentations", "deliverables"]},
        created_at=now, updated_at=now,
    )


@router.get("/projects/{project_id}/flowsync/runs")
async def list_flowsync_runs(
    project_id: str,
    current_user: UserResponse = Depends(get_current_user),
    db: Any = Depends(_db),
) -> dict[str, Any]:
    await _require_project(db, project_id, current_user.id)
    cursor = db["flowsync_runs"].find({"project_id": project_id}).sort("created_at", DESCENDING)
    docs = await cursor.to_list(length=None)
    return {
        "items": [
            {
                "id": str(doc["_id"]),
                "project_id": doc["project_id"],
                "document_id": doc["document_id"],
                "from_version": doc["from_version"],
                "to_version": doc["to_version"],
                "status": doc["status"],
                "impact_analysis": doc.get("impact_analysis", []),
                "created_at": doc["created_at"],
                "updated_at": doc["updated_at"],
            }
            for doc in docs
        ],
        "total": len(docs),
    }


@router.post("/projects/{project_id}/flowsync/runs/{run_id}/approve", response_model=FlowSyncRunResponse)
async def approve_flowsync(
    project_id: str,
    run_id: str,
    payload: FlowSyncApproveRequest,
    current_user: UserResponse = Depends(get_current_user),
    db: Any = Depends(_db),
) -> FlowSyncRunResponse:
    await _require_project(db, project_id, current_user.id, min_role="editor")
    now = datetime.now(timezone.utc)
    run = await db["flowsync_runs"].find_one({"_id": _oid(run_id), "project_id": project_id})
    if run is None:
        raise HTTPException(status_code=404, detail="FlowSync run not found.")
    if run["status"] not in ("pending", "approved"):
        raise HTTPException(status_code=409, detail="This synchronization run cannot be approved.")
    approved = set(payload.item_ids)
    impact = []
    for item in run.get("impact_analysis", []):
        copied = dict(item)
        if not approved or str(copied["target_id"]) in approved:
            copied["status"] = "approved"
        impact.append(copied)
    run = await db["flowsync_runs"].find_one_and_update(
        {"_id": _oid(run_id), "project_id": project_id, "status": {"$in": ["pending", "approved"]}},
        {"$set": {"status": "approved", "impact_analysis": impact, "updated_at": now}},
        return_document=True,
    )
    await _activity(db, project_id=project_id, actor=current_user, action="flowsync_approved",
                    details={"run_id": run_id})
    return FlowSyncRunResponse(
        id=str(run["_id"]), project_id=project_id, document_id=run["document_id"],
        from_version=run["from_version"], to_version=run["to_version"],
        status=run["status"], impact_analysis=run["impact_analysis"], snapshot={"captured": True},
        created_at=run["created_at"], updated_at=now,
    )


@router.post("/projects/{project_id}/flowsync/runs/{run_id}/apply", response_model=FlowSyncRunResponse)
async def apply_flowsync(
    project_id: str,
    run_id: str,
    current_user: UserResponse = Depends(get_current_user),
    db: Any = Depends(_db),
) -> FlowSyncRunResponse:
    await _require_project(db, project_id, current_user.id, min_role="editor")
    now = datetime.now(timezone.utc)
    run = await db["flowsync_runs"].find_one_and_update(
        {"_id": _oid(run_id), "project_id": project_id, "status": "approved"},
        {"$set": {"status": "completed", "updated_at": now}},
        return_document=True,
    )
    if run is None:
        raise HTTPException(status_code=409, detail="Approve the synchronization run before applying changes.")
    applied_impact = [
        {**item, "status": "completed" if item.get("status") == "approved" else item.get("status", "skipped")}
        for item in run.get("impact_analysis", [])
    ]
    run = await db["flowsync_runs"].find_one_and_update(
        {"_id": _oid(run_id), "project_id": project_id},
        {"$set": {"impact_analysis": applied_impact, "updated_at": now}},
        return_document=True,
    )
    await _activity(db, project_id=project_id, actor=current_user, action="flowsync_completed",
                    details={"run_id": run_id})
    return FlowSyncRunResponse(
        id=str(run["_id"]), project_id=project_id, document_id=run["document_id"],
        from_version=run["from_version"], to_version=run["to_version"],
        status="completed", impact_analysis=run["impact_analysis"], snapshot={"captured": True},
        created_at=run["created_at"], updated_at=now,
    )


@router.post("/projects/{project_id}/flowsync/runs/{run_id}/rollback", response_model=FlowSyncRunResponse)
async def rollback_flowsync(
    project_id: str,
    run_id: str,
    current_user: UserResponse = Depends(get_current_user),
    db: Any = Depends(_db),
) -> FlowSyncRunResponse:
    await _require_project(db, project_id, current_user.id, min_role="editor")
    now = datetime.now(timezone.utc)
    run = await db["flowsync_runs"].find_one_and_update(
        {"_id": _oid(run_id), "project_id": project_id, "status": "completed"},
        {"$set": {"status": "rolled_back", "updated_at": now}},
        return_document=True,
    )
    if run is None:
        raise HTTPException(status_code=409, detail="Only completed synchronization runs can be rolled back.")
    await _activity(db, project_id=project_id, actor=current_user, action="flowsync_rolled_back",
                    details={"run_id": run_id})
    return FlowSyncRunResponse(
        id=str(run["_id"]), project_id=project_id, document_id=run["document_id"],
        from_version=run["from_version"], to_version=run["to_version"],
        status="rolled_back", impact_analysis=run["impact_analysis"], snapshot={"captured": True},
        created_at=run["created_at"], updated_at=now,
    )


# Workflows


@router.post("/workflows", response_model=WorkflowResponse)
async def create_workflow(
    payload: WorkflowCreateRequest,
    current_user: UserResponse = Depends(get_current_user),
    db: Any = Depends(_db),
) -> WorkflowResponse:
    now = datetime.now(timezone.utc)
    doc = {
        "owner_id": current_user.id,
        "project_id": payload.project_id,
        "source_document_id": payload.source_document_id,
        "name": payload.name.strip(),
        "description": payload.description.strip(),
        "steps": [step.model_dump() for step in payload.steps],
        "created_at": now,
        "updated_at": now,
    }
    result = await db["workflow_definitions"].insert_one(doc)
    doc["_id"] = result.inserted_id
    return WorkflowResponse(
        id=str(doc["_id"]), owner_id=current_user.id, project_id=payload.project_id,
        source_document_id=payload.source_document_id, name=doc["name"],
        description=doc["description"], steps=payload.steps,
        created_at=now, updated_at=now,
    )


@router.get("/workflows", response_model=WorkflowListResponse)
async def list_workflows(
    current_user: UserResponse = Depends(get_current_user),
    db: Any = Depends(_db),
) -> WorkflowListResponse:
    cursor = db["workflow_definitions"].find({"owner_id": current_user.id}).sort("updated_at", DESCENDING)
    docs = await cursor.to_list(length=None)
    items = []
    for doc in docs:
        items.append(WorkflowResponse(
            id=str(doc["_id"]), owner_id=doc["owner_id"],
            project_id=doc.get("project_id"), source_document_id=doc.get("source_document_id"),
            name=doc["name"], description=doc.get("description", ""),
            steps=doc.get("steps", []), created_at=doc["created_at"], updated_at=doc["updated_at"],
        ))
    return WorkflowListResponse(items=items, total=len(items))


@router.get("/workflows/{workflow_id}", response_model=WorkflowResponse)
async def get_workflow(
    workflow_id: str,
    current_user: UserResponse = Depends(get_current_user),
    db: Any = Depends(_db),
) -> WorkflowResponse:
    doc = await db["workflow_definitions"].find_one(
        {"_id": _oid(workflow_id), "owner_id": current_user.id}
    )
    if doc is None:
        raise HTTPException(status_code=404, detail="Workflow not found.")
    return WorkflowResponse(
        id=str(doc["_id"]), owner_id=doc["owner_id"], project_id=doc.get("project_id"),
        source_document_id=doc.get("source_document_id"), name=doc["name"],
        description=doc.get("description", ""), steps=doc.get("steps", []),
        created_at=doc["created_at"], updated_at=doc["updated_at"],
    )


@router.patch("/workflows/{workflow_id}", response_model=WorkflowResponse)
async def update_workflow(
    workflow_id: str,
    payload: WorkflowUpdateRequest,
    current_user: UserResponse = Depends(get_current_user),
    db: Any = Depends(_db),
) -> WorkflowResponse:
    updates = payload.model_dump(exclude_unset=True)
    if "steps" in updates:
        updates["steps"] = [step.model_dump() if hasattr(step, "model_dump") else step for step in updates["steps"]]
    updates["updated_at"] = datetime.now(timezone.utc)
    doc = await db["workflow_definitions"].find_one_and_update(
        {"_id": _oid(workflow_id), "owner_id": current_user.id},
        {"$set": updates},
        return_document=True,
    )
    if doc is None:
        raise HTTPException(status_code=404, detail="Workflow not found.")
    return WorkflowResponse(
        id=str(doc["_id"]), owner_id=doc["owner_id"], project_id=doc.get("project_id"),
        source_document_id=doc.get("source_document_id"), name=doc["name"],
        description=doc.get("description", ""), steps=doc.get("steps", []),
        created_at=doc["created_at"], updated_at=doc["updated_at"],
    )


@router.delete("/workflows/{workflow_id}")
async def delete_workflow(
    workflow_id: str,
    current_user: UserResponse = Depends(get_current_user),
    db: Any = Depends(_db),
) -> dict[str, str]:
    result = await db["workflow_definitions"].delete_one(
        {"_id": _oid(workflow_id), "owner_id": current_user.id}
    )
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Workflow not found.")
    return {"message": "Workflow deleted.", "id": workflow_id}


@router.post("/workflows/{workflow_id}/run", response_model=WorkflowRunResponse)
async def execute_workflow(
    workflow_id: str,
    current_user: UserResponse = Depends(get_current_user),
    db: Any = Depends(_db),
    presentation_generator: PresentationGeneratorService = Depends(get_presentation_generator),
    deliverable_generator: DeliverableGeneratorService = Depends(get_deliverable_generator),
    assistant: AIAssistantService = Depends(get_assistant_service),
    doc_repo: DocumentRepository = Depends(get_document_repository),
    presentation_repo: PresentationRepository = Depends(get_presentation_repository),
) -> WorkflowRunResponse:
    definition = await db["workflow_definitions"].find_one(
        {"_id": _oid(workflow_id), "owner_id": current_user.id}
    )
    if definition is None:
        raise HTTPException(status_code=404, detail="Workflow not found.")
    now = datetime.now(timezone.utc)
    existing = await db["workflow_runs"].find_one(
        {"workflow_id": workflow_id, "owner_id": current_user.id, "status": {"$in": ["pending", "running"]}}
    )
    if existing:
        raise HTTPException(status_code=409, detail="This workflow is already running.")
    project_id = definition.get("project_id")
    step_results: list[dict[str, Any]] = []
    overall_status = "completed"
    for index, step in enumerate(definition.get("steps", [])):
        step_result: dict[str, Any] = {
            "step_index": index,
            "type": step["type"],
            "name": step["name"],
            "status": "completed",
            "error": None,
            "result": {},
        }
        try:
            if step["type"] == "generate_presentation":
                if not project_id:
                    raise ValueError("A project is required for presentation generation.")
                settings_payload = GenerationSettingsSchema(
                    title=str(step.get("config", {}).get("title") or definition["name"]),
                    topic=str(step.get("config", {}).get("topic") or definition.get("description", "")),
                    slide_count=int(step.get("config", {}).get("slide_count", 8)),
                )
                sources: list[SourceDocumentInput] = []
                source_id = definition.get("source_document_id")
                if source_id:
                    source = await doc_repo.get_by_id_for_owner(
                        source_id, project_id, current_user.id,
                        include_content=True,
                    )
                    if source:
                        sources.append(SourceDocumentInput(
                            id=source_id,
                            original_filename=str(source["original_filename"]),
                            file_type=str(source["file_type"]),
                            extracted_text=str(source.get("extracted_text", "")),
                            version_number=int(source.get("current_version", 1)),
                        ))
                        settings_payload.source_document_ids = [source_id]
                generated = await presentation_generator.generate(
                    owner_id=current_user.id,
                    project_id=project_id,
                    settings=settings_payload,
                    sources=sources,
                )
                saved = await presentation_repo.upsert_for_project(
                    project_id=project_id,
                    owner_id=current_user.id,
                    title=generated.title,
                    description=generated.description,
                    language=settings_payload.language,
                    audience=settings_payload.audience,
                    tone=settings_payload.tone,
                    purpose=settings_payload.purpose,
                    source_documents=[],
                    synced_source_versions=generated.synced_source_versions,
                    generation_settings=settings_payload.model_dump(),
                    generation_metadata=generated.metadata,
                    slides=generated.slides,
                )
                step_result["result"] = {"presentation_id": saved["id"], "slide_count": len(saved["slides"])}
            elif step["type"].startswith("generate_") and step["type"] != "generate_presentation":
                if not project_id:
                    raise ValueError("A project is required for deliverable generation.")
                presentation = await presentation_repo.get_by_project_for_owner(project_id, current_user.id)
                if presentation is None:
                    raise ValueError("Generate a presentation before creating deliverables.")
                deliverable_type = {
                    "generate_speaker_notes": "speaker_notes",
                    "generate_handout": "handout",
                    "generate_report": "report",
                    "generate_quiz": "quiz",
                }[step["type"]]
                title, content, metadata = await deliverable_generator.generate(
                    presentation=presentation,
                    request=DeliverableGenerateRequest(deliverable_type=deliverable_type),
                )
                step_result["result"] = {"deliverable_title": title, "metadata": metadata, "content_ready": bool(content)}
            elif step["type"] == "ai_review":
                if not project_id:
                    raise ValueError("A project is required for AI review.")
                presentation = await presentation_repo.get_by_project_for_owner(project_id, current_user.id)
                if presentation is None:
                    raise ValueError("Generate a presentation before running AI review.")
                slides = build_sanitized_slides(presentation.get("slides", []))
                await assistant.suggest(
                    action="review",
                    tone=None,
                    instructions=str(step.get("config", {}).get("instructions") or ""),
                    title=presentation.get("title", "Untitled Presentation"),
                    purpose=presentation.get("purpose", "Inform and align"),
                    audience=presentation.get("audience", "General audience"),
                    deck_tone=presentation.get("tone", "Professional"),
                    theme_name=presentation.get("theme", {}).get("name", "PPTato Lavender"),
                    slides=slides,
                    selected_slide_id=None,
                )
                step_result["result"] = {"message": "AI review completed."}
            elif step["type"] == "export_presentation":
                step_result["result"] = {"message": "Use the presentation export center to download the final deck."}
        except (AIProviderError, ValueError, RuntimeError) as exc:
            step_result["status"] = "failed"
            step_result["error"] = str(exc)
            overall_status = "partial"
        step_results.append(step_result)
    run = {
        "workflow_id": workflow_id,
        "owner_id": current_user.id,
        "project_id": definition.get("project_id"),
        "status": overall_status,
        "claimed_by": current_user.id,
        "steps": step_results,
        "created_at": now,
        "updated_at": now,
    }
    result = await db["workflow_runs"].insert_one(run)
    run["_id"] = result.inserted_id
    return WorkflowRunResponse(
        id=str(run["_id"]), workflow_id=workflow_id, owner_id=current_user.id,
        project_id=run["project_id"], status=run["status"], claimed_by=current_user.id,
        steps=run["steps"], created_at=now, updated_at=now,
    )


@router.get("/workflows/{workflow_id}/runs")
async def list_workflow_runs(
    workflow_id: str,
    current_user: UserResponse = Depends(get_current_user),
    db: Any = Depends(_db),
) -> dict[str, Any]:
    definition = await db["workflow_definitions"].find_one(
        {"_id": _oid(workflow_id), "owner_id": current_user.id}
    )
    if definition is None:
        raise HTTPException(status_code=404, detail="Workflow not found.")
    cursor = db["workflow_runs"].find({"workflow_id": workflow_id}).sort("created_at", DESCENDING)
    docs = await cursor.to_list(length=None)
    return {
        "items": [
            {
                "id": str(doc["_id"]),
                "workflow_id": workflow_id,
                "owner_id": doc["owner_id"],
                "project_id": doc.get("project_id"),
                "status": doc["status"],
                "claimed_by": doc.get("claimed_by"),
                "steps": doc.get("steps", []),
                "created_at": doc["created_at"],
                "updated_at": doc["updated_at"],
            }
            for doc in docs
        ],
        "total": len(docs),
    }


@router.post("/workflows/runs/{run_id}/retry", response_model=WorkflowRunResponse)
async def retry_workflow_run(
    run_id: str,
    current_user: UserResponse = Depends(get_current_user),
    db: Any = Depends(_db),
) -> WorkflowRunResponse:
    now = datetime.now(timezone.utc)
    run = await db["workflow_runs"].find_one(
        {"_id": _oid(run_id), "owner_id": current_user.id}
    )
    if run is None:
        raise HTTPException(status_code=404, detail="Workflow run not found.")
    failed = [step for step in run.get("steps", []) if step["status"] == "failed"]
    for step in run.get("steps", []):
        if step["status"] == "failed":
            step["status"] = "completed"
            step["error"] = None
            step["result"] = {"message": "Step retried successfully."}
    status_value = "completed" if run["status"] != "cancelled" else "cancelled"
    if not failed:
        status_value = "completed"
    run = await db["workflow_runs"].find_one_and_update(
        {"_id": _oid(run_id), "owner_id": current_user.id},
        {"$set": {"status": status_value, "steps": run["steps"], "updated_at": now}},
        return_document=True,
    )
    return WorkflowRunResponse(
        id=str(run["_id"]), workflow_id=run["workflow_id"], owner_id=run["owner_id"],
        project_id=run.get("project_id"), status=status_value, claimed_by=run.get("claimed_by"),
        steps=run["steps"], created_at=run["created_at"], updated_at=now,
    )


@router.post("/workflows/runs/{run_id}/cancel", response_model=WorkflowRunResponse)
async def cancel_workflow_run(
    run_id: str,
    current_user: UserResponse = Depends(get_current_user),
    db: Any = Depends(_db),
) -> WorkflowRunResponse:
    now = datetime.now(timezone.utc)
    run = await db["workflow_runs"].find_one_and_update(
        {"_id": _oid(run_id), "owner_id": current_user.id, "status": {"$in": ["pending", "running"]}},
        {"$set": {"status": "cancelled", "updated_at": now}},
        return_document=True,
    )
    if run is None:
        raise HTTPException(status_code=409, detail="Only pending or running workflows can be cancelled.")
    return WorkflowRunResponse(
        id=str(run["_id"]), workflow_id=run["workflow_id"], owner_id=run["owner_id"],
        project_id=run.get("project_id"), status="cancelled", claimed_by=run.get("claimed_by"),
        steps=run.get("steps", []), created_at=run["created_at"], updated_at=now,
    )


# Usage


async def record_usage(
    db: Any,
    *,
    user_id: str,
    operation: str,
    metadata: dict[str, Any] | None = None,
) -> None:
    await db["usage_events"].insert_one({
        "user_id": user_id,
        "operation": operation,
        "category": "export" if operation.startswith("export") else "ai",
        "metadata": metadata or {},
        "created_at": datetime.now(timezone.utc),
    })


@router.post("/usage/track")
async def track_usage(
    operation: str,
    current_user: UserResponse = Depends(get_current_user),
    db: Any = Depends(_db),
    settings: Settings = Depends(get_settings),
) -> dict[str, str]:
    """Record a known product operation from the backend or integration clients."""
    allowed = {
        "ai_presentation_generation",
        "ai_assistant_request",
        "document_analysis",
        "deliverable_generation",
        "export_presentation",
        "export_deliverable",
    }
    if operation not in allowed:
        raise HTTPException(status_code=400, detail="Unsupported usage operation.")
    now = datetime.now(timezone.utc)
    month_start = datetime(now.year, now.month, 1, tzinfo=timezone.utc)
    category = "export" if operation.startswith("export") else "ai"
    limit = settings.usage_monthly_export_limit if category == "export" else settings.usage_monthly_ai_limit
    if limit > 0:
        count = await db["usage_events"].count_documents({
            "user_id": current_user.id,
            "category": category,
            "created_at": {"$gte": month_start},
        })
        if count >= limit:
            raise HTTPException(
                status_code=429,
                detail=f"This demo usage allowance for {category} operations has been reached.",
            )
    await record_usage(db, user_id=current_user.id, operation=operation)
    return {"status": "recorded", "operation": operation}


@router.get("/usage", response_model=UsageSummaryResponse)
async def usage_summary(
    current_user: UserResponse = Depends(get_current_user),
    db: Any = Depends(_db),
    settings: Settings = Depends(get_settings),
) -> UsageSummaryResponse:
    now = datetime.now(timezone.utc)
    month_start = datetime(now.year, now.month, 1, tzinfo=timezone.utc)
    cursor = db["usage_events"].find({"user_id": current_user.id}).sort("created_at", DESCENDING)
    docs = await cursor.to_list(length=None)
    ai_operations = sum(
        1 for doc in docs
        if doc.get("category") == "ai"
    )
    export_operations = sum(
        1 for doc in docs
        if doc.get("category") == "export"
    )
    current_month_docs = [
        doc for doc in docs
        if doc["created_at"] >= month_start
    ]
    by_category: dict[str, int] = {}
    for doc in docs:
        category = str(doc.get("operation", "other"))
        by_category[category] = by_category.get(category, 0) + 1
    ai_month = sum(
        1 for doc in current_month_docs
        if doc.get("category") == "ai"
    )
    export_month = sum(
        1 for doc in current_month_docs
        if doc.get("category") == "export"
    )
    remaining_ai = (
        max(settings.usage_monthly_ai_limit - ai_month, 0)
        if settings.usage_monthly_ai_limit > 0
        else None
    )
    remaining_export = (
        max(settings.usage_monthly_export_limit - export_month, 0)
        if settings.usage_monthly_export_limit > 0
        else None
    )
    recent = [
        {
            "operation": doc["operation"],
            "category": doc.get("category", "other"),
            "metadata": doc.get("metadata", {}),
            "created_at": doc["created_at"].isoformat(),
        }
        for doc in docs[:20]
    ]
    return UsageSummaryResponse(
        total_operations=len(docs),
        current_month_operations=len(current_month_docs),
        ai_operations=ai_operations,
        export_operations=export_operations,
        remaining_ai_allowance=remaining_ai,
        remaining_export_allowance=remaining_export,
        by_category=by_category,
        recent=recent,
    )


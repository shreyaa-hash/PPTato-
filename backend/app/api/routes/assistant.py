"""Authenticated AI Presentation Assistant routes."""

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.dependencies.auth import get_current_user, get_project_repository
from app.api.dependencies.services import get_assistant_service, get_presentation_repository
from app.api.routes.documents import _ensure_owned_project
from app.api.routes.presentations import _load_existing_presentation_or_404
from app.db.repositories.presentation_repository import PresentationRepository
from app.db.repositories.project_repository import ProjectRepository
from app.schemas.assistant import (
    AssistantChatRequest,
    AssistantResponse,
    AssistantSuggestRequest,
)
from app.schemas.auth import UserResponse
from app.services.ai.assistant import (
    AIAssistantService,
    InvalidSlideSelectionError,
    build_sanitized_slides,
)
from app.services.ai.base import AIProviderError

router = APIRouter(
    prefix="/projects/{project_id}/presentation/assistant",
    tags=["AI Assistant"],
)


@router.post(
    "/chat",
    response_model=AssistantResponse,
    summary="Chat with the AI Presentation Assistant using current deck context",
)
async def assistant_chat(
    project_id: str,
    payload: AssistantChatRequest,
    current_user: UserResponse = Depends(get_current_user),
    project_repo: ProjectRepository = Depends(get_project_repository),
    presentation_repo: PresentationRepository = Depends(get_presentation_repository),
    assistant: AIAssistantService = Depends(get_assistant_service),
) -> AssistantResponse:
    """Respond to natural-language instructions and optionally propose a slide edit."""
    await _ensure_owned_project(project_id, current_user.id, project_repo)
    existing = await _load_existing_presentation_or_404(
        project_id, current_user.id, presentation_repo
    )

    slides = payload.slides if payload.slides is not None else build_sanitized_slides(existing["slides"])
    title = payload.presentation_title or existing.get("title", "Untitled Presentation")
    theme_name = payload.theme_name or existing.get("theme", {}).get("name", "PPTato Lavender")

    try:
        return await assistant.chat(
            message=payload.message,
            title=title,
            purpose=existing.get("purpose", "Inform and align"),
            audience=existing.get("audience", "General audience"),
            tone=existing.get("tone", "Professional"),
            theme_name=theme_name,
            slides=slides,
            selected_slide_id=payload.selected_slide_id,
            history=payload.history,
        )
    except InvalidSlideSelectionError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except AIProviderError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc


@router.post(
    "/suggest",
    response_model=AssistantResponse,
    summary="Run a structured AI assistant action (improve, rewrite, expand, shorten, review)",
)
async def assistant_suggest(
    project_id: str,
    payload: AssistantSuggestRequest,
    current_user: UserResponse = Depends(get_current_user),
    project_repo: ProjectRepository = Depends(get_project_repository),
    presentation_repo: PresentationRepository = Depends(get_presentation_repository),
    assistant: AIAssistantService = Depends(get_assistant_service),
) -> AssistantResponse:
    """Generate structured suggestions or presentation review without mutating saved data."""
    await _ensure_owned_project(project_id, current_user.id, project_repo)
    existing = await _load_existing_presentation_or_404(
        project_id, current_user.id, presentation_repo
    )

    slides = payload.slides if payload.slides is not None else build_sanitized_slides(existing["slides"])
    title = payload.presentation_title or existing.get("title", "Untitled Presentation")
    theme_name = payload.theme_name or existing.get("theme", {}).get("name", "PPTato Lavender")

    try:
        return await assistant.suggest(
            action=payload.action,
            tone=payload.tone,
            instructions=payload.instructions,
            title=title,
            purpose=existing.get("purpose", "Inform and align"),
            audience=existing.get("audience", "General audience"),
            deck_tone=existing.get("tone", "Professional"),
            theme_name=theme_name,
            slides=slides,
            selected_slide_id=payload.selected_slide_id,
        )
    except InvalidSlideSelectionError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except AIProviderError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc

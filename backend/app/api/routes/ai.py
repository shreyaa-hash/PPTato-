"""AI capability endpoints: provider status, summarization, content analysis, and slide JSON."""

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.dependencies.auth import get_current_user, get_project_repository
from app.api.dependencies.services import get_ai_service, get_document_repository
from app.api.routes.documents import _get_owned_document
from app.db.repositories.document_repository import DocumentRepository
from app.db.repositories.project_repository import ProjectRepository
from app.schemas.ai import (
    AIAnalysisResponse,
    AIProviderStatusResponse,
    AISlideGenerationRequest,
    AISlidesResponse,
    AISummaryResponse,
)
from app.schemas.auth import UserResponse
from app.services.ai.base import AIProviderError
from app.services.ai.operations import AIService

router = APIRouter(tags=["AI"])


def _require_extractable_text(doc: dict) -> str:
    text = str(doc.get("extracted_text") or "").strip()
    if doc.get("extraction_status") != "completed" or not text:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="This document has no extractable text for AI processing.",
        )
    return text


def _raise_ai_http_error(exc: AIProviderError) -> HTTPException:
    return HTTPException(status_code=exc.status_code, detail=str(exc))


@router.get(
    "/ai/status",
    response_model=AIProviderStatusResponse,
    summary="Check active AI provider configuration and reachability",
)
async def get_ai_status(
    _: UserResponse = Depends(get_current_user),
    ai_service: AIService = Depends(get_ai_service),
) -> AIProviderStatusResponse:
    """Return non-secret status of the active AI provider."""
    provider = ai_service.provider
    configured = provider.is_configured()
    reachable, message = await provider.check_connectivity()
    provider_name = "proxion" if provider.provider_name == "proxion" else "ollama"
    return AIProviderStatusResponse(
        provider=provider_name,
        configured=configured,
        reachable=reachable,
        model=provider.default_model,
        message=message,
    )


@router.post(
    "/projects/{project_id}/documents/{document_id}/summarize",
    response_model=AISummaryResponse,
    summary="Summarize an uploaded project document",
)
async def summarize_project_document(
    project_id: str,
    document_id: str,
    current_user: UserResponse = Depends(get_current_user),
    project_repo: ProjectRepository = Depends(get_project_repository),
    doc_repo: DocumentRepository = Depends(get_document_repository),
    ai_service: AIService = Depends(get_ai_service),
) -> AISummaryResponse:
    """Generate a structured summary, key topics, and key points for an owned document."""
    doc = await _get_owned_document(
        project_id=project_id,
        document_id=document_id,
        owner_id=current_user.id,
        project_repo=project_repo,
        doc_repo=doc_repo,
        include_content=True,
    )
    text = _require_extractable_text(doc)

    try:
        summary, model_used = await ai_service.summarize_document(
            text,
            filename=doc["original_filename"],
        )
    except AIProviderError as exc:
        raise _raise_ai_http_error(exc) from exc

    return AISummaryResponse(
        provider=ai_service.provider.provider_name,
        model=model_used,
        document_id=document_id,
        summary=summary,
    )


@router.post(
    "/projects/{project_id}/documents/{document_id}/analyze",
    response_model=AIAnalysisResponse,
    summary="Analyze structure, subject, facts, and concepts of a document",
)
async def analyze_project_document(
    project_id: str,
    document_id: str,
    current_user: UserResponse = Depends(get_current_user),
    project_repo: ProjectRepository = Depends(get_project_repository),
    doc_repo: DocumentRepository = Depends(get_document_repository),
    ai_service: AIService = Depends(get_ai_service),
) -> AIAnalysisResponse:
    """Run structured content understanding on an owned project document."""
    doc = await _get_owned_document(
        project_id=project_id,
        document_id=document_id,
        owner_id=current_user.id,
        project_repo=project_repo,
        doc_repo=doc_repo,
        include_content=True,
    )
    text = _require_extractable_text(doc)

    try:
        analysis, model_used = await ai_service.understand_content(
            text,
            filename=doc["original_filename"],
        )
    except AIProviderError as exc:
        raise _raise_ai_http_error(exc) from exc

    return AIAnalysisResponse(
        provider=ai_service.provider.provider_name,
        model=model_used,
        document_id=document_id,
        analysis=analysis,
    )


@router.post(
    "/ai/slides/generate-json",
    response_model=AISlidesResponse,
    summary="Convert supplied content into validated structured slide JSON",
)
async def generate_slide_json(
    payload: AISlideGenerationRequest,
    _: UserResponse = Depends(get_current_user),
    ai_service: AIService = Depends(get_ai_service),
) -> AISlidesResponse:
    """Reusable AI foundation endpoint producing validated structured slide JSON."""
    if not payload.content or not payload.content.strip():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Non-empty content is required to generate structured slide JSON.",
        )

    try:
        result, model_used = await ai_service.generate_structured_slides(
            payload.content,
            deck_title=payload.deck_title,
            max_slides=payload.max_slides,
        )
    except AIProviderError as exc:
        raise _raise_ai_http_error(exc) from exc

    return AISlidesResponse(
        provider=ai_service.provider.provider_name,
        model=model_used,
        result=result,
    )

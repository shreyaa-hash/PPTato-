"""Tests for Phase 10–12 product schemas and reusable workflow payloads."""

import pytest
from pydantic import ValidationError

from app.schemas.product import (
    CollaboratorInviteRequest,
    CommentCreateRequest,
    FlowSyncApproveRequest,
    WorkflowCreateRequest,
)


def test_collaboration_payload_validation() -> None:
    invite = CollaboratorInviteRequest(email="  User@Example.COM  ", role="editor")
    assert invite.email == "user@example.com"
    assert invite.role == "editor"

    comment = CommentCreateRequest(content="  Improve this slide  ", slide_id="slide-1")
    assert comment.content == "Improve this slide"
    assert comment.slide_id == "slide-1"

    with pytest.raises(ValidationError):
        CommentCreateRequest(content="   ")


def test_workflow_payload_supports_existing_capabilities() -> None:
    workflow = WorkflowCreateRequest(
        name="Deck and report",
        description="Generate a presentation and report",
        project_id="507f1f77bcf86cd799439011",
        steps=[
            {
                "type": "generate_presentation",
                "name": "Create deck",
                "config": {"slide_count": 8},
            },
            {
                "type": "generate_report",
                "name": "Create report",
                "config": {"report_length": "standard"},
            },
        ],
    )
    assert workflow.name == "Deck and report"
    assert [step.type for step in workflow.steps] == [
        "generate_presentation",
        "generate_report",
    ]


def test_flowsync_approval_defaults_to_all_impacts() -> None:
    approval = FlowSyncApproveRequest()
    assert approval.item_ids == []

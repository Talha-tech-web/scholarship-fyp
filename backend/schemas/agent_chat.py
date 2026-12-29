"""API schemas for the ScholarshipPilot AI Assistant chat and status endpoints."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from shared.schemas import SourceEvidence


class AgentStatusResponse(BaseModel):
    """Live connection and readiness status of the backend AI agent layer."""

    online: bool = True
    agent_name: str = "ScholarshipPilot AI"
    active_agents: list[str] = Field(default_factory=list)
    scholarship_count: int = 0
    has_student_profile: bool = False
    active_case_count: int = 0
    message: str


class AgentChatRequest(BaseModel):
    """Chat message sent from the frontend AI Assistant panel."""

    message: str = Field(..., min_length=1, max_length=2000)
    student_id: str | None = Field(default=None, min_length=1)
    scholarship_id: str | None = Field(default=None, min_length=1)
    case_id: str | None = Field(default=None, min_length=1)
    current_route: str | None = None


class AgentChatResponse(BaseModel):
    """Grounded response returned by the orchestrated backend AI agents."""

    agent_used: str = Field(..., min_length=1)
    reply: str = Field(..., min_length=1)
    citations: list[SourceEvidence] = Field(default_factory=list)
    suggested_actions: list[str] = Field(default_factory=list)
    context_summary: dict[str, Any] = Field(default_factory=dict)

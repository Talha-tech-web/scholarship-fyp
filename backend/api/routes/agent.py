"""AI Agent Assistant chat and live status API endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.db.session import get_db
from backend.schemas.agent_chat import (
    AgentChatRequest,
    AgentChatResponse,
    AgentStatusResponse,
)
from backend.services.agent_assistant_service import AgentAssistantService

router = APIRouter(prefix="/agent", tags=["AI Agent Assistant"])
_service = AgentAssistantService()


@router.get("/status", response_model=AgentStatusResponse)
def get_agent_status(db: Session = Depends(get_db)) -> AgentStatusResponse:
    """Return live backend AI agent connection status and DB counts."""
    return _service.get_status(db)


@router.post("/chat", response_model=AgentChatResponse)
def chat_with_agent(
    payload: AgentChatRequest,
    db: Session = Depends(get_db),
) -> AgentChatResponse:
    """Route a student question to the appropriate grounded backend AI agent."""
    return _service.chat(db, payload)

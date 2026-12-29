"""Health check endpoint."""

from __future__ import annotations

from fastapi import APIRouter

router = APIRouter(tags=["Health"])


@router.get("/health")
def health_check() -> dict[str, str]:
    """Return service liveness status."""
    return {"status": "ok", "service": "ScholarshipPilot AI Backend"}

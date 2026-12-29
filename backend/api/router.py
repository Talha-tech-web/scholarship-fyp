"""API router aggregation for ScholarshipPilot AI backend."""

from __future__ import annotations

from fastapi import APIRouter

from backend.api.routes import (
    agent,
    cases,
    documents,
    eligibility,
    profiles,
    scholarships,
    tasks,
)

api_router = APIRouter()
api_router.include_router(agent.router)
api_router.include_router(profiles.router)
api_router.include_router(scholarships.router)
api_router.include_router(eligibility.router)
api_router.include_router(cases.router)
api_router.include_router(documents.router)
api_router.include_router(tasks.router)

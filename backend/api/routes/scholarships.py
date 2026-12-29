"""Scholarship retrieval and ScholarshipResearchAgent discovery endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from agent import ScholarshipResearchOutput
from backend.db.session import get_db
from backend.schemas.requests import ScholarshipDiscoverRequest
from backend.services.profile_service import ProfileService
from backend.services.scholarship_service import ScholarshipService
from shared.schemas import Scholarship

router = APIRouter(prefix="/scholarships", tags=["Scholarships"])
_scholarship_service = ScholarshipService()
_profile_service = ProfileService()


@router.get("", response_model=list[Scholarship])
def list_scholarships(
    query: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[Scholarship]:
    """List source-grounded international scholarships."""
    return _scholarship_service.list_scholarships(db, query=query)


@router.post("/discover", response_model=ScholarshipResearchOutput)
def discover_scholarships(
    payload: ScholarshipDiscoverRequest,
    db: Session = Depends(get_db),
) -> ScholarshipResearchOutput:
    """Run ScholarshipResearchAgent against source-grounded scholarship records."""
    profile = payload.student_profile
    if profile is None and payload.student_id is not None:
        profile = _profile_service.get_profile(db, payload.student_id)

    return _scholarship_service.discover_scholarships(
        db,
        student_profile=profile,
        query=payload.query,
        target_field=payload.target_field,
    )


@router.get("/{scholarship_id}", response_model=Scholarship)
def get_scholarship(
    scholarship_id: str,
    db: Session = Depends(get_db),
) -> Scholarship:
    """Retrieve a single scholarship with its requirements and official source."""
    return _scholarship_service.get_scholarship(db, scholarship_id)

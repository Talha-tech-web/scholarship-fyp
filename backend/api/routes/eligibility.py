"""Eligibility API endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.core.exceptions import BadRequestError
from backend.db.session import get_db
from backend.schemas.requests import EligibilityEvaluateRequest
from backend.services.eligibility_service import EligibilityService
from backend.services.profile_service import ProfileService
from backend.services.scholarship_service import ScholarshipService
from shared.schemas import EligibilityResult

router = APIRouter(prefix="/eligibility", tags=["Eligibility"])
_eligibility_service = EligibilityService()
_profile_service = ProfileService()
_scholarship_service = ScholarshipService()


@router.post("/evaluate", response_model=EligibilityResult)
def evaluate_eligibility(
    payload: EligibilityEvaluateRequest,
    db: Session = Depends(get_db),
) -> EligibilityResult:
    """Evaluate a StudentProfile against a Scholarship."""
    profile = payload.student_profile
    if profile is None and payload.student_id is not None:
        profile = _profile_service.get_profile(db, payload.student_id)
    if profile is None:
        profile = _profile_service.get_latest_profile(db)
    if profile is None:
        raise BadRequestError(
            "A student_id or student_profile is required to evaluate eligibility."
        )

    scholarship = _scholarship_service.get_scholarship(db, payload.scholarship_id)
    return _eligibility_service.evaluate(
        student_profile=profile,
        scholarship=scholarship,
    )


@router.get("/{scholarship_id}", response_model=EligibilityResult)
def get_scholarship_eligibility(
    scholarship_id: str,
    student_id: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> EligibilityResult:
    """Evaluate eligibility for a scholarship using student_id or latest profile."""
    profile = (
        _profile_service.get_profile(db, student_id)
        if student_id
        else _profile_service.get_latest_profile(db)
    )
    if profile is None:
        raise BadRequestError(
            "No StudentProfile found. Create a student profile before checking eligibility."
        )

    scholarship = _scholarship_service.get_scholarship(db, scholarship_id)
    return _eligibility_service.evaluate(
        student_profile=profile,
        scholarship=scholarship,
    )

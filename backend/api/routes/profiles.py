"""Student Profile API endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from backend.core.exceptions import NotFoundError
from backend.db.session import get_db
from backend.services.profile_service import ProfileService
from shared.schemas import ProfileInput, StudentProfile

router = APIRouter(prefix="/profiles", tags=["Profiles"])
_service = ProfileService()


@router.post(
    "",
    response_model=StudentProfile,
    status_code=status.HTTP_201_CREATED,
)
def save_student_profile(
    payload: ProfileInput,
    db: Session = Depends(get_db),
) -> StudentProfile:
    """Validate, normalize via ProfileAgent, and persist a StudentProfile."""
    return _service.save_profile(db, payload)


@router.get("", response_model=StudentProfile)
def get_latest_student_profile(
    db: Session = Depends(get_db),
) -> StudentProfile:
    """Retrieve the most recently saved StudentProfile."""
    profile = _service.get_latest_profile(db)
    if profile is None:
        raise NotFoundError("StudentProfile", "latest")
    return profile


@router.get("/{student_id}", response_model=StudentProfile)
def get_student_profile(
    student_id: str,
    db: Session = Depends(get_db),
) -> StudentProfile:
    """Retrieve a StudentProfile by student_id."""
    return _service.get_profile(db, student_id)

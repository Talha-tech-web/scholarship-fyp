"""Scholarship Application Case API endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from backend.db.session import get_db
from backend.schemas.requests import CreateApplicationCaseRequest
from backend.services.case_service import ApplicationCaseService
from shared.schemas import ScholarshipApplicationCase

router = APIRouter(prefix="/cases", tags=["Application Cases"])
_service = ApplicationCaseService()


@router.post(
    "",
    response_model=ScholarshipApplicationCase,
    status_code=status.HTTP_201_CREATED,
)
def create_application_case(
    payload: CreateApplicationCaseRequest,
    db: Session = Depends(get_db),
) -> ScholarshipApplicationCase:
    """Create a ScholarshipApplicationCase when a student selects a scholarship."""
    return _service.create_case(
        db,
        student_id=payload.student_id,
        scholarship_id=payload.scholarship_id,
    )


@router.get("", response_model=list[ScholarshipApplicationCase])
def list_application_cases(
    student_id: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[ScholarshipApplicationCase]:
    """List application cases, optionally filtered by student_id."""
    return _service.list_cases(db, student_id=student_id)


@router.get("/{case_id}", response_model=ScholarshipApplicationCase)
def get_application_case(
    case_id: str,
    db: Session = Depends(get_db),
) -> ScholarshipApplicationCase:
    """Retrieve a ScholarshipApplicationCase by ID."""
    return _service.get_case(db, case_id)

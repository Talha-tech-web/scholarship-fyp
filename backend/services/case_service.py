"""Service layer for ScholarshipApplicationCase creation and retrieval."""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.core.exceptions import ConflictError, NotFoundError
from backend.db.models import (
    ScholarshipApplicationCaseModel,
    ScholarshipModel,
    StudentProfileModel,
)
from shared.schemas import ApplicationCaseStatus, ScholarshipApplicationCase


def _to_schema(row: ScholarshipApplicationCaseModel) -> ScholarshipApplicationCase:
    return ScholarshipApplicationCase.model_validate(row)


class ApplicationCaseService:
    """Manages ScholarshipApplicationCase records."""

    def create_case(
        self,
        db: Session,
        *,
        student_id: str,
        scholarship_id: str,
    ) -> ScholarshipApplicationCase:
        student = db.scalar(
            select(StudentProfileModel).where(
                StudentProfileModel.student_id == student_id
            )
        )
        if student is None:
            raise NotFoundError("StudentProfile", student_id)

        scholarship = db.get(ScholarshipModel, scholarship_id)
        if scholarship is None:
            raise NotFoundError("Scholarship", scholarship_id)

        existing = db.scalar(
            select(ScholarshipApplicationCaseModel).where(
                ScholarshipApplicationCaseModel.student_id == student_id,
                ScholarshipApplicationCaseModel.scholarship_id == scholarship_id,
            )
        )
        if existing is not None:
            raise ConflictError(
                f"Application case already exists for student '{student_id}' and scholarship '{scholarship_id}'.",
                details={"existing_case_id": existing.id},
            )

        row = ScholarshipApplicationCaseModel(
            id=f"case-{uuid4().hex[:8]}",
            student_id=student_id,
            scholarship_id=scholarship_id,
            created_at=datetime.now(timezone.utc),
            status=ApplicationCaseStatus.DRAFT.value,
            readiness_score=None,
        )
        db.add(row)
        db.commit()
        db.refresh(row)
        return _to_schema(row)

    def list_cases(
        self, db: Session, *, student_id: str | None = None
    ) -> list[ScholarshipApplicationCase]:
        stmt = select(ScholarshipApplicationCaseModel).order_by(
            ScholarshipApplicationCaseModel.created_at.desc()
        )
        if student_id:
            stmt = stmt.where(ScholarshipApplicationCaseModel.student_id == student_id)
        rows = db.scalars(stmt).all()
        return [_to_schema(row) for row in rows]

    def get_case(self, db: Session, case_id: str) -> ScholarshipApplicationCase:
        row = db.get(ScholarshipApplicationCaseModel, case_id)
        if row is None:
            raise NotFoundError("ScholarshipApplicationCase", case_id)
        return _to_schema(row)

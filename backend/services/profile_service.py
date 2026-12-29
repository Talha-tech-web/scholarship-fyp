"""Service layer for Student Profile validation, normalization, and persistence."""

from __future__ import annotations

from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from agent import AgentContext, AgentError, ProfileAgent
from backend.core.exceptions import NotFoundError
from backend.db.models import StudentProfileModel
from shared.schemas import ProfileInput, StudentProfile


def _to_schema(row: StudentProfileModel) -> StudentProfile:
    return StudentProfile.model_validate(row)


class ProfileService:
    """Coordinates ProfileAgent execution with database persistence."""

    def __init__(self, profile_agent: ProfileAgent | None = None) -> None:
        self._agent = profile_agent or ProfileAgent()

    def save_profile(
        self,
        db: Session,
        profile_input: ProfileInput,
        *,
        correlation_id: str | None = None,
    ) -> StudentProfile:
        """Validate/normalize ProfileInput via ProfileAgent and persist it."""
        result = self._agent.execute(
            profile_input,
            context=AgentContext(correlation_id=correlation_id),
        )
        if not result.is_success or result.output is None:
            assert result.error is not None
            raise AgentError(
                code=result.error.code,
                message=result.error.message,
                agent_name=result.error.agent_name,
                retryable=result.error.retryable,
                details=result.error.details,
            )

        normalized = result.output
        student_id = normalized.student_id or f"stu-{uuid4().hex[:8]}"

        existing = db.scalar(
            select(StudentProfileModel).where(
                StudentProfileModel.student_id == student_id
            )
        )

        if existing is None:
            row = StudentProfileModel(
                id=normalized.id or f"prof-{uuid4().hex[:8]}",
                student_id=student_id,
                degree=normalized.degree,
                program=normalized.program,
                field_of_study=normalized.field_of_study,
                semester=normalized.semester,
                cgpa=normalized.cgpa,
                university=normalized.university,
                nationality=normalized.nationality,
                domicile=normalized.domicile,
                location=normalized.location,
                financial_info=normalized.financial_info,
                target_scholarship_field=normalized.target_scholarship_field,
                preferences=normalized.preferences,
                missing_fields=normalized.missing_fields,
            )
            db.add(row)
        else:
            existing.degree = normalized.degree
            existing.program = normalized.program
            existing.field_of_study = normalized.field_of_study
            existing.semester = normalized.semester
            existing.cgpa = normalized.cgpa
            existing.university = normalized.university
            existing.nationality = normalized.nationality
            existing.domicile = normalized.domicile
            existing.location = normalized.location
            existing.financial_info = normalized.financial_info
            existing.target_scholarship_field = normalized.target_scholarship_field
            existing.preferences = normalized.preferences
            existing.missing_fields = normalized.missing_fields
            row = existing

        db.commit()
        db.refresh(row)
        return _to_schema(row)

    def get_profile(self, db: Session, student_id: str) -> StudentProfile:
        """Retrieve a StudentProfile by student_id."""
        row = db.scalar(
            select(StudentProfileModel).where(
                StudentProfileModel.student_id == student_id
            )
        )
        if row is None:
            raise NotFoundError("StudentProfile", student_id)
        return _to_schema(row)

    def get_latest_profile(self, db: Session) -> StudentProfile | None:
        """Return the most recently updated StudentProfile, if any exists."""
        row = db.scalar(
            select(StudentProfileModel)
            .order_by(StudentProfileModel.updated_at.desc())
            .limit(1)
        )
        return _to_schema(row) if row is not None else None

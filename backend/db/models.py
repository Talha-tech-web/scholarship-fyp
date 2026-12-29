"""Lightweight SQLAlchemy ORM models aligned with shared/schemas."""

from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Any

from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.db.session import Base


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class StudentProfileModel(Base):
    __tablename__ = "student_profiles"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    student_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    degree: Mapped[str] = mapped_column(String(120))
    program: Mapped[str] = mapped_column(String(200))
    field_of_study: Mapped[str] = mapped_column(String(200))
    semester: Mapped[int | None] = mapped_column(Integer, nullable=True)
    cgpa: Mapped[float | None] = mapped_column(Float, nullable=True)
    university: Mapped[str | None] = mapped_column(String(255), nullable=True)
    nationality: Mapped[str | None] = mapped_column(String(120), nullable=True)
    domicile: Mapped[str | None] = mapped_column(String(120), nullable=True)
    location: Mapped[str | None] = mapped_column(String(200), nullable=True)
    financial_info: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    target_scholarship_field: Mapped[str | None] = mapped_column(
        String(200), nullable=True
    )
    preferences: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    missing_fields: Mapped[list[str]] = mapped_column(JSON, default=list)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, onupdate=_utc_now
    )


class ScholarshipModel(Base):
    __tablename__ = "scholarships"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), index=True)
    provider: Mapped[str] = mapped_column(String(255))
    description: Mapped[str] = mapped_column(Text)
    official_source: Mapped[dict[str, Any]] = mapped_column(JSON)
    deadline: Mapped[date | None] = mapped_column(Date, nullable=True)

    requirements: Mapped[list[ScholarshipRequirementModel]] = relationship(
        back_populates="scholarship",
        cascade="all, delete-orphan",
        lazy="selectin",
    )


class ScholarshipRequirementModel(Base):
    __tablename__ = "scholarship_requirements"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    scholarship_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("scholarships.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(255))
    description: Mapped[str] = mapped_column(Text)
    mandatory: Mapped[bool] = mapped_column(Boolean, default=True)
    evidence_needed: Mapped[str | None] = mapped_column(String(255), nullable=True)
    source_evidence: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)

    scholarship: Mapped[ScholarshipModel] = relationship(back_populates="requirements")


class ScholarshipApplicationCaseModel(Base):
    __tablename__ = "application_cases"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    student_id: Mapped[str] = mapped_column(String(64), index=True)
    scholarship_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("scholarships.id", ondelete="CASCADE"), index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now
    )
    status: Mapped[str] = mapped_column(String(40), default="Draft")
    readiness_score: Mapped[float | None] = mapped_column(Float, nullable=True)


class StudentDocumentModel(Base):
    __tablename__ = "student_documents"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    student_id: Mapped[str] = mapped_column(String(64), index=True)
    document_type: Mapped[str] = mapped_column(String(120))
    file_reference: Mapped[str] = mapped_column(String(500))
    extracted_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    verification_status: Mapped[str] = mapped_column(String(40), default="Pending")


class ApplicationTaskModel(Base):
    __tablename__ = "application_tasks"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    case_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("application_cases.id", ondelete="CASCADE"), index=True
    )
    title: Mapped[str] = mapped_column(String(255))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    priority: Mapped[str] = mapped_column(String(20), default="Medium")
    status: Mapped[str] = mapped_column(String(20), default="Pending")
    dependency_ids: Mapped[list[str]] = mapped_column(JSON, default=list)

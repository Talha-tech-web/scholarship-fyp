"""API request and response schemas built on top of shared/schemas."""

from __future__ import annotations

from pydantic import BaseModel, Field

from agent.document_agent import DocumentMappingOutput
from shared.schemas import (
    ApplicationTask,
    DocumentVerificationStatus,
    StudentProfile,
    TaskPriority,
    TaskStatus,
)


class ScholarshipDiscoverRequest(BaseModel):
    """Request body for ScholarshipResearchAgent discovery."""

    student_id: str | None = Field(default=None, min_length=1)
    student_profile: StudentProfile | None = None
    query: str | None = None
    target_field: str | None = None


class EligibilityEvaluateRequest(BaseModel):
    """Request body for evaluating eligibility of a student for a scholarship."""

    student_id: str | None = Field(default=None, min_length=1)
    scholarship_id: str = Field(..., min_length=1)
    student_profile: StudentProfile | None = None


class CreateApplicationCaseRequest(BaseModel):
    """Request body for selecting a scholarship and creating an application case."""

    student_id: str = Field(..., min_length=1)
    scholarship_id: str = Field(..., min_length=1)


class CreateDocumentRequest(BaseModel):
    """Request body for registering a student document's metadata."""

    student_id: str = Field(..., min_length=1)
    document_type: str = Field(..., min_length=1)
    file_reference: str = Field(..., min_length=1)
    extracted_text: str | None = None
    verification_status: DocumentVerificationStatus = DocumentVerificationStatus.PENDING


class UpdateTaskRequest(BaseModel):
    """Request body for updating an ApplicationTask's status or priority."""

    status: TaskStatus | None = None
    priority: TaskPriority | None = None


class TaskGenerationResponse(BaseModel):
    """Response returned when ApplicationPlannerAgent generates tasks for a case."""

    case_id: str = Field(..., min_length=1)
    tasks: list[ApplicationTask] = Field(default_factory=list)
    summary: str = Field(..., min_length=1)


class DocumentMappingResponse(DocumentMappingOutput):
    """Response returned when DocumentAgent maps documents for a case."""

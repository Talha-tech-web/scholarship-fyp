"""Service layer for StudentDocument metadata and DocumentAgent requirement mapping."""

from __future__ import annotations

from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from agent import (
    AgentContext,
    AgentError,
    DocumentAgent,
    DocumentAgentInput,
    DocumentMappingOutput,
)
from backend.core.exceptions import NotFoundError
from backend.db.models import (
    ScholarshipApplicationCaseModel,
    ScholarshipModel,
    StudentDocumentModel,
    StudentProfileModel,
)
from backend.schemas.requests import CreateDocumentRequest
from shared.schemas import Scholarship, StudentDocument


def _to_schema(row: StudentDocumentModel) -> StudentDocument:
    return StudentDocument.model_validate(row)


class DocumentService:
    """Manages StudentDocument metadata and invokes DocumentAgent."""

    def __init__(self, document_agent: DocumentAgent | None = None) -> None:
        self._agent = document_agent or DocumentAgent()

    def create_document(
        self, db: Session, payload: CreateDocumentRequest
    ) -> StudentDocument:
        student = db.scalar(
            select(StudentProfileModel).where(
                StudentProfileModel.student_id == payload.student_id
            )
        )
        if student is None:
            raise NotFoundError("StudentProfile", payload.student_id)

        row = StudentDocumentModel(
            id=f"doc-{uuid4().hex[:8]}",
            student_id=payload.student_id,
            document_type=payload.document_type.strip(),
            file_reference=payload.file_reference.strip(),
            extracted_text=payload.extracted_text,
            verification_status=payload.verification_status.value,
        )
        db.add(row)
        db.commit()
        db.refresh(row)
        return _to_schema(row)

    def list_documents(
        self, db: Session, *, student_id: str | None = None
    ) -> list[StudentDocument]:
        stmt = select(StudentDocumentModel)
        if student_id:
            stmt = stmt.where(StudentDocumentModel.student_id == student_id)
        rows = db.scalars(stmt).all()
        return [_to_schema(row) for row in rows]

    def map_documents_for_case(
        self,
        db: Session,
        case_id: str,
        *,
        correlation_id: str | None = None,
    ) -> DocumentMappingOutput:
        case_row = db.get(ScholarshipApplicationCaseModel, case_id)
        if case_row is None:
            raise NotFoundError("ScholarshipApplicationCase", case_id)

        scholarship_row = db.get(ScholarshipModel, case_row.scholarship_id)
        if scholarship_row is None:
            raise NotFoundError("Scholarship", case_row.scholarship_id)

        scholarship = Scholarship.model_validate(scholarship_row)
        documents = self.list_documents(db, student_id=case_row.student_id)

        result = self._agent.execute(
            DocumentAgentInput(
                case_id=case_id,
                requirements=scholarship.requirements,
                documents=documents,
            ),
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
        return result.output

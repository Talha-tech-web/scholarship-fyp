"""Document metadata and DocumentAgent requirement-mapping API endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from backend.db.session import get_db
from backend.schemas.requests import CreateDocumentRequest, DocumentMappingResponse
from backend.services.document_service import DocumentService
from shared.schemas import StudentDocument

router = APIRouter(tags=["Documents"])
_service = DocumentService()


@router.post(
    "/documents",
    response_model=StudentDocument,
    status_code=status.HTTP_201_CREATED,
)
def register_document(
    payload: CreateDocumentRequest,
    db: Session = Depends(get_db),
) -> StudentDocument:
    """Register metadata for a student-uploaded document."""
    return _service.create_document(db, payload)


@router.get("/documents", response_model=list[StudentDocument])
def list_documents(
    student_id: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[StudentDocument]:
    """List registered student documents."""
    return _service.list_documents(db, student_id=student_id)


@router.post(
    "/cases/{case_id}/documents/map",
    response_model=DocumentMappingResponse,
)
def map_case_documents(
    case_id: str,
    db: Session = Depends(get_db),
) -> DocumentMappingResponse:
    """Run DocumentAgent to map student documents to scholarship requirements."""
    output = _service.map_documents_for_case(db, case_id)
    return DocumentMappingResponse.model_validate(output)

"""Service layer for Scholarship retrieval and ScholarshipResearchAgent discovery."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from agent import (
    AgentContext,
    AgentError,
    ScholarshipResearchAgent,
    ScholarshipResearchInput,
    ScholarshipResearchOutput,
)
from backend.core.exceptions import NotFoundError
from backend.db.models import ScholarshipModel
from shared.schemas import Scholarship, StudentProfile


def _to_schema(row: ScholarshipModel) -> Scholarship:
    return Scholarship.model_validate(row)


class ScholarshipService:
    """Retrieves source-grounded scholarships and runs ScholarshipResearchAgent."""

    def __init__(
        self, research_agent: ScholarshipResearchAgent | None = None
    ) -> None:
        self._agent = research_agent or ScholarshipResearchAgent()

    def list_scholarships(
        self,
        db: Session,
        *,
        query: str | None = None,
    ) -> list[Scholarship]:
        """List all persisted scholarships, optionally filtered by keyword."""
        rows = db.scalars(select(ScholarshipModel).order_by(ScholarshipModel.name)).all()
        scholarships = [_to_schema(row) for row in rows]
        if query and query.strip():
            needle = query.strip().lower()
            scholarships = [
                s
                for s in scholarships
                if needle in s.name.lower()
                or needle in s.provider.lower()
                or needle in s.description.lower()
            ]
        return scholarships

    def get_scholarship(self, db: Session, scholarship_id: str) -> Scholarship:
        """Retrieve a single scholarship with requirements and official source."""
        row = db.get(ScholarshipModel, scholarship_id)
        if row is None:
            raise NotFoundError("Scholarship", scholarship_id)
        return _to_schema(row)

    def discover_scholarships(
        self,
        db: Session,
        *,
        student_profile: StudentProfile | None = None,
        query: str | None = None,
        target_field: str | None = None,
        correlation_id: str | None = None,
    ) -> ScholarshipResearchOutput:
        """Run ScholarshipResearchAgent over source-grounded DB records."""
        all_scholarships = self.list_scholarships(db)
        agent_input = ScholarshipResearchInput(
            student_profile=student_profile,
            query=query,
            target_field=target_field,
            scholarships=all_scholarships,
        )
        result = self._agent.execute(
            agent_input,
            context=AgentContext(
                correlation_id=correlation_id,
                require_source_grounding=True,
            ),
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

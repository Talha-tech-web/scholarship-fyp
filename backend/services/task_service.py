"""Service layer for ApplicationTask persistence and ApplicationPlannerAgent."""

from __future__ import annotations

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from agent import (
    AgentContext,
    AgentError,
    ApplicationPlannerAgent,
    ApplicationPlannerInput,
    ApplicationPlannerOutput,
)
from backend.core.exceptions import NotFoundError
from backend.db.models import (
    ApplicationTaskModel,
    ScholarshipApplicationCaseModel,
    ScholarshipModel,
)
from backend.schemas.requests import UpdateTaskRequest
from backend.services.document_service import DocumentService
from shared.schemas import (
    ApplicationCaseStatus,
    ApplicationTask,
    Scholarship,
    ScholarshipApplicationCase,
)


def _to_schema(row: ApplicationTaskModel) -> ApplicationTask:
    return ApplicationTask.model_validate(row)


class TaskService:
    """Manages ApplicationTask records and invokes ApplicationPlannerAgent."""

    def __init__(
        self,
        planner_agent: ApplicationPlannerAgent | None = None,
        document_service: DocumentService | None = None,
    ) -> None:
        self._agent = planner_agent or ApplicationPlannerAgent()
        self._document_service = document_service or DocumentService()

    def list_tasks(self, db: Session, case_id: str) -> list[ApplicationTask]:
        case_row = db.get(ScholarshipApplicationCaseModel, case_id)
        if case_row is None:
            raise NotFoundError("ScholarshipApplicationCase", case_id)

        rows = db.scalars(
            select(ApplicationTaskModel)
            .where(ApplicationTaskModel.case_id == case_id)
            .order_by(ApplicationTaskModel.id)
        ).all()
        return [_to_schema(row) for row in rows]

    def generate_tasks_for_case(
        self,
        db: Session,
        case_id: str,
        *,
        correlation_id: str | None = None,
    ) -> ApplicationPlannerOutput:
        case_row = db.get(ScholarshipApplicationCaseModel, case_id)
        if case_row is None:
            raise NotFoundError("ScholarshipApplicationCase", case_id)

        scholarship_row = db.get(ScholarshipModel, case_row.scholarship_id)
        if scholarship_row is None:
            raise NotFoundError("Scholarship", case_row.scholarship_id)

        mapping_output = self._document_service.map_documents_for_case(
            db, case_id, correlation_id=correlation_id
        )

        case_schema = ScholarshipApplicationCase.model_validate(case_row)
        scholarship_schema = Scholarship.model_validate(scholarship_row)

        result = self._agent.execute(
            ApplicationPlannerInput(
                application_case=case_schema,
                scholarship=scholarship_schema,
                requirements=scholarship_schema.requirements,
                document_mappings=mapping_output.mappings,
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

        # Replace previously generated tasks for this case atomically
        db.execute(
            delete(ApplicationTaskModel).where(
                ApplicationTaskModel.case_id == case_id
            )
        )
        for task in result.output.tasks:
            db.add(
                ApplicationTaskModel(
                    id=task.id,
                    case_id=task.case_id,
                    title=task.title,
                    description=task.description,
                    priority=task.priority.value,
                    status=task.status.value,
                    dependency_ids=task.dependency_ids,
                )
            )

        if case_row.status == ApplicationCaseStatus.DRAFT.value:
            case_row.status = ApplicationCaseStatus.IN_PROGRESS.value

        db.commit()
        return result.output

    def update_task(
        self, db: Session, task_id: str, payload: UpdateTaskRequest
    ) -> ApplicationTask:
        row = db.get(ApplicationTaskModel, task_id)
        if row is None:
            raise NotFoundError("ApplicationTask", task_id)

        if payload.status is not None:
            row.status = payload.status.value
        if payload.priority is not None:
            row.priority = payload.priority.value

        db.commit()
        db.refresh(row)
        return _to_schema(row)

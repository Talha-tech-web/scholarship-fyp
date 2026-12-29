"""ApplicationTask and ApplicationPlannerAgent API endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.db.session import get_db
from backend.schemas.requests import TaskGenerationResponse, UpdateTaskRequest
from backend.services.task_service import TaskService
from shared.schemas import ApplicationTask

router = APIRouter(tags=["Application Tasks"])
_service = TaskService()


@router.get("/cases/{case_id}/tasks", response_model=list[ApplicationTask])
def list_case_tasks(
    case_id: str,
    db: Session = Depends(get_db),
) -> list[ApplicationTask]:
    """List ordered ApplicationTask items for a case."""
    return _service.list_tasks(db, case_id)


@router.post(
    "/cases/{case_id}/tasks/generate",
    response_model=TaskGenerationResponse,
)
def generate_case_tasks(
    case_id: str,
    db: Session = Depends(get_db),
) -> TaskGenerationResponse:
    """Run ApplicationPlannerAgent to generate and persist tasks for a case."""
    output = _service.generate_tasks_for_case(db, case_id)
    return TaskGenerationResponse(
        case_id=output.case_id,
        tasks=output.tasks,
        summary=output.summary,
    )


@router.patch("/tasks/{task_id}", response_model=ApplicationTask)
def update_task(
    task_id: str,
    payload: UpdateTaskRequest,
    db: Session = Depends(get_db),
) -> ApplicationTask:
    """Update an ApplicationTask status or priority."""
    return _service.update_task(db, task_id, payload)

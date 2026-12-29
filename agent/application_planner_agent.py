"""ApplicationPlannerAgent foundation implementing the BaseAgent contract."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from agent.document_agent import DocumentRequirementMapping
from agent.interfaces import (
    AgentContext,
    AgentErrorCode,
    AgentInputError,
    AgentName,
    BaseAgent,
)
from shared.schemas import (
    ApplicationTask,
    Scholarship,
    ScholarshipApplicationCase,
    ScholarshipRequirement,
    TaskPriority,
    TaskStatus,
)


class ApplicationPlannerInput(BaseModel):
    """Structured input passed to ApplicationPlannerAgent."""

    model_config = ConfigDict(from_attributes=True)

    application_case: ScholarshipApplicationCase
    scholarship: Scholarship
    requirements: list[ScholarshipRequirement] = Field(default_factory=list)
    document_mappings: list[DocumentRequirementMapping] = Field(default_factory=list)


class ApplicationPlannerOutput(BaseModel):
    """Structured task plan output produced by ApplicationPlannerAgent."""

    model_config = ConfigDict(from_attributes=True)

    case_id: str = Field(..., min_length=1)
    tasks: list[ApplicationTask] = Field(default_factory=list)
    summary: str = Field(..., min_length=1)


class ApplicationPlannerAgent(
    BaseAgent[ApplicationPlannerInput, ApplicationPlannerOutput]
):
    """Generates ordered, dependency-aware ApplicationTask lists for a case.

    Follows the canonical contract:
        ApplicationPlannerInput -> ApplicationPlannerAgent -> ApplicationPlannerOutput
    """

    @property
    def name(self) -> AgentName:
        return AgentName.APPLICATION_PLANNER_AGENT

    @property
    def input_type(self) -> type[ApplicationPlannerInput]:
        return ApplicationPlannerInput

    @property
    def output_type(self) -> type[ApplicationPlannerOutput]:
        return ApplicationPlannerOutput

    def validate_input(
        self, agent_input: ApplicationPlannerInput, context: AgentContext
    ) -> None:
        super().validate_input(agent_input, context)
        if agent_input.application_case.scholarship_id != agent_input.scholarship.id:
            raise AgentInputError(
                agent_name=self.name,
                code=AgentErrorCode.VALIDATION_ERROR,
                message=(
                    "Application case scholarship_id does not match the supplied "
                    "scholarship id."
                ),
            )

    def process(
        self, agent_input: ApplicationPlannerInput, context: AgentContext
    ) -> ApplicationPlannerOutput:
        case_id = agent_input.application_case.id
        requirements = (
            agent_input.requirements
            if agent_input.requirements
            else agent_input.scholarship.requirements
        )
        mapping_by_req = {
            m.requirement_id: m for m in agent_input.document_mappings
        }

        tasks: list[ApplicationTask] = []
        mandatory_task_ids: list[str] = []
        all_task_ids: list[str] = []

        # Step 1: Requirement and document preparation tasks
        for index, req in enumerate(requirements, start=1):
            task_id = f"{case_id}-task-{index:02d}"
            mapping = mapping_by_req.get(req.id)

            if mapping is not None and mapping.satisfied:
                status = TaskStatus.COMPLETED
                priority = TaskPriority.MEDIUM
                title = f"Verify uploaded document for: {req.name}"
                description = (
                    f"Confirm document '{mapping.matched_document_type or mapping.matched_document_id}' "
                    f"meets requirement: {req.description}"
                )
            else:
                status = TaskStatus.PENDING
                priority = TaskPriority.CRITICAL if req.mandatory else TaskPriority.MEDIUM
                evidence_hint = (
                    f" Evidence needed: {req.evidence_needed}."
                    if req.evidence_needed
                    else ""
                )
                title = (
                    f"Prepare mandatory requirement: {req.name}"
                    if req.mandatory
                    else f"Prepare optional requirement: {req.name}"
                )
                description = f"{req.description}{evidence_hint}"

            tasks.append(
                ApplicationTask(
                    id=task_id,
                    case_id=case_id,
                    title=title,
                    description=description,
                    priority=priority,
                    status=status,
                    dependency_ids=[],
                )
            )
            all_task_ids.append(task_id)
            if req.mandatory:
                mandatory_task_ids.append(task_id)

        # Step 2: Student-controlled final review task (never auto-submits)
        review_task_id = f"{case_id}-task-{len(tasks) + 1:02d}"
        deadline_note = (
            f" Official deadline: {agent_input.scholarship.deadline.isoformat()}."
            if agent_input.scholarship.deadline
            else ""
        )
        tasks.append(
            ApplicationTask(
                id=review_task_id,
                case_id=case_id,
                title=f"Review application readiness for {agent_input.scholarship.name}",
                description=(
                    "Verify all requirements, documents, and official source details "
                    f"before you submit on the official portal.{deadline_note}"
                ),
                priority=TaskPriority.HIGH,
                status=TaskStatus.PENDING,
                dependency_ids=mandatory_task_ids or all_task_ids,
            )
        )

        pending_count = sum(1 for t in tasks if t.status is not TaskStatus.COMPLETED)
        summary = (
            f"Generated {len(tasks)} ordered task(s) for {agent_input.scholarship.name} "
            f"({pending_count} pending)."
        )

        return ApplicationPlannerOutput(
            case_id=case_id,
            tasks=tasks,
            summary=summary,
        )

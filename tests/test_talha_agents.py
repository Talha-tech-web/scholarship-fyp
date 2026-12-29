"""Unit tests for Talha's three AI agents: ScholarshipResearchAgent, DocumentAgent, ApplicationPlannerAgent."""

from __future__ import annotations

from datetime import date, datetime, timezone

from agent import (
    AgentContext,
    AgentErrorCode,
    AgentName,
    ApplicationPlannerAgent,
    ApplicationPlannerInput,
    ApplicationPlannerOutput,
    DocumentAgent,
    DocumentAgentInput,
    DocumentMappingOutput,
    ScholarshipResearchAgent,
    ScholarshipResearchInput,
    ScholarshipResearchOutput,
)
from shared.schemas import (
    ApplicationCaseStatus,
    DocumentVerificationStatus,
    Scholarship,
    ScholarshipApplicationCase,
    ScholarshipRequirement,
    SourceEvidence,
    StudentDocument,
    StudentProfile,
    TaskPriority,
    TaskStatus,
)


def _sample_scholarship(
    scholarship_id: str = "sch-daad",
    *,
    is_official: bool = True,
) -> Scholarship:
    source = SourceEvidence(
        id="src-1",
        source_url="https://www.daad.de/en/",
        source_title="DAAD Official Portal",
        is_official=is_official,
    )
    return Scholarship(
        id=scholarship_id,
        name="DAAD Computer Science Master Scholarship",
        provider="DAAD",
        description="Graduate scholarship in Germany for Computer Science and AI.",
        official_source=source,
        deadline=date(2027, 8, 31),
        requirements=[
            ScholarshipRequirement(
                id="req-transcript",
                scholarship_id=scholarship_id,
                name="Official Academic Transcript",
                description="University academic transcript for Bachelor's degree.",
                mandatory=True,
                evidence_needed="Academic Transcript PDF",
                source_evidence=[source],
            ),
            ScholarshipRequirement(
                id="req-cv",
                scholarship_id=scholarship_id,
                name="Curriculum Vitae",
                description="Up-to-date CV in Europass format.",
                mandatory=False,
                evidence_needed="Curriculum Vitae PDF",
                source_evidence=[],
            ),
        ],
    )


def _sample_profile() -> StudentProfile:
    return StudentProfile(
        student_id="stu-100",
        degree="BS",
        program="Software Engineering",
        field_of_study="Computer Science",
        cgpa=3.7,
        target_scholarship_field="Artificial Intelligence",
        preferences={"preferred_regions": ["Germany"]},
        missing_fields=[],
    )


def test_scholarship_research_agent_filters_and_ranks_grounded_records() -> None:
    agent = ScholarshipResearchAgent()
    daad = _sample_scholarship("sch-daad")
    arts = Scholarship(
        id="sch-arts",
        name="Fine Arts Fellowship",
        provider="Arts Council",
        description="Fellowship for visual arts.",
        official_source=SourceEvidence(
            source_url="https://example.org/arts",
            is_official=True,
        ),
        requirements=[],
    )

    result = agent.execute(
        ScholarshipResearchInput(
            student_profile=_sample_profile(),
            query="Computer Science",
            scholarships=[arts, daad],
        )
    )

    assert result.is_success is True
    assert result.agent_name is AgentName.SCHOLARSHIP_RESEARCH_AGENT
    assert isinstance(result.output, ScholarshipResearchOutput)
    assert result.output.matched_count == 1
    assert result.output.scholarships[0].id == "sch-daad"
    assert len(result.output.source_evidence) == 1


def test_scholarship_research_agent_rejects_ungrounded_when_required() -> None:
    agent = ScholarshipResearchAgent()
    ungrounded = _sample_scholarship("sch-ungrounded", is_official=False)

    result = agent.execute(
        ScholarshipResearchInput(scholarships=[ungrounded]),
        context=AgentContext(require_source_grounding=True),
    )

    assert result.is_success is False
    assert result.error is not None
    assert result.error.code is AgentErrorCode.GROUNDING_REQUIRED


def test_document_agent_maps_documents_and_flags_missing_mandatory() -> None:
    agent = DocumentAgent()
    scholarship = _sample_scholarship()
    docs = [
        StudentDocument(
            id="doc-1",
            student_id="stu-100",
            document_type="Academic Transcript",
            file_reference="uploads/transcript.pdf",
            extracted_text="Official University Academic Transcript BS Software Engineering",
            verification_status=DocumentVerificationStatus.VERIFIED,
        ),
        StudentDocument(
            id="doc-2",
            student_id="stu-100",
            document_type="Gym Membership",
            file_reference="uploads/gym.pdf",
            verification_status=DocumentVerificationStatus.PENDING,
        ),
    ]

    result = agent.execute(
        DocumentAgentInput(
            case_id="case-1",
            requirements=scholarship.requirements,
            documents=docs,
        )
    )

    assert result.is_success is True
    assert isinstance(result.output, DocumentMappingOutput)
    assert result.output.missing_mandatory_requirements == []
    assert result.output.unmapped_documents == ["doc-2"]
    assert result.output.mappings[0].satisfied is True
    assert result.output.mappings[0].matched_document_id == "doc-1"
    assert result.output.mappings[1].satisfied is False


def test_application_planner_agent_generates_ordered_tasks_with_dependencies() -> None:
    planner = ApplicationPlannerAgent()
    scholarship = _sample_scholarship()
    case = ScholarshipApplicationCase(
        id="case-1",
        student_id="stu-100",
        scholarship_id=scholarship.id,
        created_at=datetime.now(timezone.utc),
        status=ApplicationCaseStatus.DRAFT,
    )

    result = planner.execute(
        ApplicationPlannerInput(
            application_case=case,
            scholarship=scholarship,
            requirements=scholarship.requirements,
            document_mappings=[],
        )
    )

    assert result.is_success is True
    assert isinstance(result.output, ApplicationPlannerOutput)
    tasks = result.output.tasks
    assert len(tasks) == 3
    assert tasks[0].priority is TaskPriority.CRITICAL
    assert tasks[0].status is TaskStatus.PENDING
    assert tasks[1].priority is TaskPriority.MEDIUM
    # Final review task depends on mandatory tasks
    assert tasks[2].priority is TaskPriority.HIGH
    assert tasks[2].dependency_ids == [tasks[0].id]

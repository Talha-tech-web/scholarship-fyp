"""End-to-end integration tests for Talha's FastAPI backend, services, agents, and DB."""

from __future__ import annotations

from collections.abc import Generator
from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from backend.api.routes.agent import chat_with_agent, get_agent_status
from backend.api.routes.cases import (
    create_application_case,
    get_application_case,
    list_application_cases,
)
from backend.api.routes.documents import (
    list_documents,
    map_case_documents,
    register_document,
)
from backend.api.routes.eligibility import (
    evaluate_eligibility,
    get_scholarship_eligibility,
)
from backend.api.routes.health import health_check
from backend.api.routes.profiles import (
    get_latest_student_profile,
    get_student_profile,
    save_student_profile,
)
from backend.api.routes.scholarships import (
    discover_scholarships,
    get_scholarship,
    list_scholarships,
)
from backend.api.routes.tasks import (
    generate_case_tasks,
    list_case_tasks,
    update_task,
)
from backend.core.exceptions import ConflictError, NotFoundError
from backend.db.seed import seed_official_scholarships
from backend.db.session import Base
from backend.main import create_app
from backend.schemas.agent_chat import AgentChatRequest
from backend.schemas.requests import (
    CreateApplicationCaseRequest,
    CreateDocumentRequest,
    EligibilityEvaluateRequest,
    ScholarshipDiscoverRequest,
    UpdateTaskRequest,
)
from agent import AgentError
from shared.schemas import DocumentVerificationStatus, ProfileInput, TaskStatus


@pytest.fixture()
def db_session(tmp_path: Path) -> Generator[Session, None, None]:
    db_file = tmp_path / "test_scholarshippilot.db"
    test_engine = create_engine(
        f"sqlite:///{db_file}",
        connect_args={"check_same_thread": False},
        future=True,
    )
    TestingSessionLocal = sessionmaker(
        bind=test_engine, autoflush=False, autocommit=False
    )

    from backend.db import models  # noqa: F401

    Base.metadata.create_all(bind=test_engine)
    with TestingSessionLocal() as db:
        seed_official_scholarships(db)
        yield db

    test_engine.dispose()


def test_fastapi_app_routes_and_openapi_schema() -> None:
    app = create_app()
    schema = app.openapi()
    paths = set(schema["paths"].keys())

    assert "/health" in paths
    assert "/api/v1/agent/status" in paths
    assert "/api/v1/agent/chat" in paths
    assert "/api/v1/profiles" in paths
    assert "/api/v1/profiles/{student_id}" in paths
    assert "/api/v1/scholarships" in paths
    assert "/api/v1/scholarships/discover" in paths
    assert "/api/v1/scholarships/{scholarship_id}" in paths
    assert "/api/v1/eligibility/evaluate" in paths
    assert "/api/v1/eligibility/{scholarship_id}" in paths
    assert "/api/v1/cases" in paths
    assert "/api/v1/cases/{case_id}" in paths
    assert "/api/v1/documents" in paths
    assert "/api/v1/cases/{case_id}/documents/map" in paths
    assert "/api/v1/cases/{case_id}/tasks" in paths
    assert "/api/v1/cases/{case_id}/tasks/generate" in paths
    assert "/api/v1/tasks/{task_id}" in paths
    assert health_check()["status"] == "ok"


def test_full_40_percent_application_workflow(db_session: Session) -> None:
    # 1. Create & normalize StudentProfile via ProfileAgent + persist in DB
    profile = save_student_profile(
        ProfileInput(
            student_id="stu-talha-01",
            degree="BS",
            program="Software Engineering",
            field_of_study="Computer Science",
            cgpa=3.72,
            target_scholarship_field="Artificial Intelligence",
        ),
        db=db_session,
    )
    assert profile.student_id == "stu-talha-01"
    assert "nationality" in profile.missing_fields

    fetched_profile = get_student_profile("stu-talha-01", db=db_session)
    assert fetched_profile.cgpa == 3.72
    latest_profile = get_latest_student_profile(db=db_session)
    assert latest_profile.student_id == "stu-talha-01"

    # 2. List & discover scholarships via ScholarshipResearchAgent
    all_scholarships = list_scholarships(query=None, db=db_session)
    assert len(all_scholarships) >= 4

    discovered = discover_scholarships(
        ScholarshipDiscoverRequest(student_id="stu-talha-01", query="Germany"),
        db=db_session,
    )
    assert discovered.matched_count >= 1
    scholarship_id = discovered.scholarships[0].id
    assert scholarship_id == "daad-epos"

    detail = get_scholarship(scholarship_id, db=db_session)
    assert detail.official_source.is_official is True

    # 3. Evaluate eligibility
    elig = evaluate_eligibility(
        EligibilityEvaluateRequest(
            student_id="stu-talha-01", scholarship_id=scholarship_id
        ),
        db=db_session,
    )
    assert elig.scholarship_id == scholarship_id
    assert len(elig.source_evidence) >= 1

    elig_get = get_scholarship_eligibility(
        scholarship_id, student_id="stu-talha-01", db=db_session
    )
    assert elig_get.status == elig.status

    # 4. Select scholarship -> create ScholarshipApplicationCase
    case = create_application_case(
        CreateApplicationCaseRequest(
            student_id="stu-talha-01", scholarship_id=scholarship_id
        ),
        db=db_session,
    )
    assert case.student_id == "stu-talha-01"
    assert case.scholarship_id == scholarship_id
    assert len(list_application_cases(student_id="stu-talha-01", db=db_session)) == 1
    assert get_application_case(case.id, db=db_session).id == case.id

    with pytest.raises(ConflictError):
        create_application_case(
            CreateApplicationCaseRequest(
                student_id="stu-talha-01", scholarship_id=scholarship_id
            ),
            db=db_session,
        )

    # 5. Register StudentDocument & run DocumentAgent mapping
    doc = register_document(
        CreateDocumentRequest(
            student_id="stu-talha-01",
            document_type="Academic Transcript",
            file_reference="uploads/stu-talha-01-transcript.pdf",
            extracted_text="Bachelor degree academic transcript Computer Science",
            verification_status=DocumentVerificationStatus.VERIFIED,
        ),
        db=db_session,
    )
    assert len(list_documents(student_id="stu-talha-01", db=db_session)) == 1
    assert doc.student_id == "stu-talha-01"

    mapping = map_case_documents(case.id, db=db_session)
    assert mapping.case_id == case.id
    assert len(mapping.mappings) >= 2
    assert mapping.mappings[0].status == "Satisfied"

    # 6. Generate & update ApplicationTasks via ApplicationPlannerAgent
    generated = generate_case_tasks(case.id, db=db_session)
    assert len(generated.tasks) >= 2

    first_task_id = generated.tasks[0].id
    updated = update_task(
        first_task_id,
        UpdateTaskRequest(status=TaskStatus.COMPLETED),
        db=db_session,
    )
    assert updated.status is TaskStatus.COMPLETED

    persisted_tasks = list_case_tasks(case.id, db=db_session)
    assert any(
        t.id == first_task_id and t.status is TaskStatus.COMPLETED
        for t in persisted_tasks
    )


def test_error_conditions_raise_expected_domain_and_agent_errors(
    db_session: Session,
) -> None:
    with pytest.raises(AgentError):
        save_student_profile(ProfileInput(cgpa=3.5), db=db_session)

    with pytest.raises(NotFoundError):
        get_student_profile("stu-missing", db=db_session)


def test_profile_update_eligibility_outcomes_and_document_statuses(
    db_session: Session,
) -> None:
    # Create initial profile, then update it with full fields
    save_student_profile(
        ProfileInput(
            student_id="stu-update-01",
            degree="BS",
            program="Computer Science",
            field_of_study="Computer Science",
            cgpa=2.1,
        ),
        db=db_session,
    )
    not_eligible = evaluate_eligibility(
        EligibilityEvaluateRequest(
            student_id="stu-update-01", scholarship_id="daad-epos"
        ),
        db=db_session,
    )
    assert not_eligible.status.value == "Not Eligible"

    # Update profile with complete fields and high CGPA -> Strong Match
    updated = save_student_profile(
        ProfileInput(
            student_id="stu-update-01",
            degree="BS",
            program="Computer Science",
            semester=8,
            cgpa=3.85,
            field_of_study="Computer Science",
            university="NUST",
            nationality="Pakistani",
            domicile="Punjab",
            location="Islamabad",
            financial_info={"need_based": False},
            target_scholarship_field="Computer Science",
            preferences={"preferred_regions": ["Germany"]},
        ),
        db=db_session,
    )
    assert updated.missing_fields == []

    strong = evaluate_eligibility(
        EligibilityEvaluateRequest(
            student_id="stu-update-01", scholarship_id="daad-epos"
        ),
        db=db_session,
    )
    assert strong.status.value == "Strong Match"

    # Create case and register a Pending document -> Needs Review + Missing
    case = create_application_case(
        CreateApplicationCaseRequest(
            student_id="stu-update-01", scholarship_id="daad-epos"
        ),
        db=db_session,
    )
    register_document(
        CreateDocumentRequest(
            student_id="stu-update-01",
            document_type="Academic Transcript",
            file_reference="uploads/transcript-pending.pdf",
            extracted_text="Bachelor degree academic transcript Computer Science",
            verification_status=DocumentVerificationStatus.PENDING,
        ),
        db=db_session,
    )
    mapping = map_case_documents(case.id, db=db_session)
    statuses = {m.status for m in mapping.mappings}
    assert "Needs Review" in statuses
    assert "Missing" in statuses
    assert len(mapping.missing_mandatory_requirements) >= 1


def test_agent_assistant_status_and_grounded_chat_routing(
    db_session: Session,
) -> None:
    status_before = get_agent_status(db=db_session)
    assert status_before.online is True
    assert status_before.scholarship_count >= 4
    assert status_before.has_student_profile is False

    # Eligibility query before profile exists -> ProfileAgent prompts to create profile
    no_profile_chat = chat_with_agent(
        AgentChatRequest(message="Am I eligible for DAAD?"),
        db=db_session,
    )
    assert no_profile_chat.agent_used == "ProfileAgent"
    assert "Student Profile" in no_profile_chat.reply

    # Save profile, create case, register document, then test all agent routes
    save_student_profile(
        ProfileInput(
            student_id="stu-chat-01",
            degree="BS",
            program="Computer Science",
            field_of_study="Computer Science",
            cgpa=3.75,
        ),
        db=db_session,
    )
    case = create_application_case(
        CreateApplicationCaseRequest(
            student_id="stu-chat-01", scholarship_id="daad-epos"
        ),
        db=db_session,
    )
    register_document(
        CreateDocumentRequest(
            student_id="stu-chat-01",
            document_type="Academic Transcript",
            file_reference="uploads/transcript.pdf",
            extracted_text="Bachelor degree academic transcript Computer Science",
            verification_status=DocumentVerificationStatus.VERIFIED,
        ),
        db=db_session,
    )

    status_after = get_agent_status(db=db_session)
    assert status_after.has_student_profile is True
    assert status_after.active_case_count == 1

    rec_chat = chat_with_agent(
        AgentChatRequest(
            message="Recommend scholarships in Germany",
            student_id="stu-chat-01",
        ),
        db=db_session,
    )
    assert rec_chat.agent_used == "ScholarshipResearchAgent"
    assert len(rec_chat.citations) >= 1

    elig_chat = chat_with_agent(
        AgentChatRequest(
            message="Check my eligibility for DAAD",
            student_id="stu-chat-01",
            scholarship_id="daad-epos",
        ),
        db=db_session,
    )
    assert elig_chat.agent_used == "EligibilityService"
    assert len(elig_chat.citations) >= 1

    doc_chat = chat_with_agent(
        AgentChatRequest(
            message="What documents am I missing?",
            student_id="stu-chat-01",
            case_id=case.id,
        ),
        db=db_session,
    )
    assert doc_chat.agent_used == "DocumentAgent"
    assert "Satisfied" in doc_chat.reply

    task_chat = chat_with_agent(
        AgentChatRequest(
            message="Show my application tasks and deadlines",
            student_id="stu-chat-01",
            case_id=case.id,
        ),
        db=db_session,
    )
    assert task_chat.agent_used == "ApplicationPlannerAgent"
    assert "Application plan" in task_chat.reply

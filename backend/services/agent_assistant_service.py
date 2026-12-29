"""Orchestrates Talha's and Hina's backend agents for interactive assistant queries."""

from __future__ import annotations

from sqlalchemy.orm import Session

from backend.core.exceptions import NotFoundError
from backend.schemas.agent_chat import (
    AgentChatRequest,
    AgentChatResponse,
    AgentStatusResponse,
)
from backend.services.case_service import ApplicationCaseService
from backend.services.document_service import DocumentService
from backend.services.eligibility_service import EligibilityService
from backend.services.profile_service import ProfileService
from backend.services.scholarship_service import ScholarshipService
from backend.services.task_service import TaskService
from shared.schemas import Scholarship, SourceEvidence, StudentProfile


class AgentAssistantService:
    """Routes assistant queries to real backend agents and database records."""

    def __init__(
        self,
        profile_service: ProfileService | None = None,
        scholarship_service: ScholarshipService | None = None,
        eligibility_service: EligibilityService | None = None,
        case_service: ApplicationCaseService | None = None,
        document_service: DocumentService | None = None,
        task_service: TaskService | None = None,
    ) -> None:
        self._profiles = profile_service or ProfileService()
        self._scholarships = scholarship_service or ScholarshipService()
        self._eligibility = eligibility_service or EligibilityService()
        self._cases = case_service or ApplicationCaseService()
        self._documents = document_service or DocumentService()
        self._tasks = task_service or TaskService()

    def get_status(self, db: Session) -> AgentStatusResponse:
        scholarships = self._scholarships.list_scholarships(db)
        latest_profile = self._profiles.get_latest_profile(db)
        cases = self._cases.list_cases(db)

        return AgentStatusResponse(
            online=True,
            agent_name="ScholarshipPilot AI",
            active_agents=[
                "ProfileAgent",
                "ScholarshipResearchAgent",
                "DocumentAgent",
                "ApplicationPlannerAgent",
            ],
            scholarship_count=len(scholarships),
            has_student_profile=latest_profile is not None,
            active_case_count=len(cases),
            message=(
                f"Connected to {len(scholarships)} source-grounded scholarship(s) "
                "and active backend agents."
            ),
        )

    def _resolve_profile(
        self, db: Session, student_id: str | None
    ) -> StudentProfile | None:
        if student_id:
            try:
                return self._profiles.get_profile(db, student_id)
            except NotFoundError:
                return None
        return self._profiles.get_latest_profile(db)

    def _find_mentioned_scholarship(
        self, scholarships: list[Scholarship], text: str
    ) -> Scholarship | None:
        lower = text.lower()
        for s in scholarships:
            if s.id.lower() in lower or s.name.lower() in lower:
                return s
            for token in s.name.lower().split():
                if len(token) >= 5 and token in lower:
                    return s
        return None

    def _dedupe_citations(
        self, citations: list[SourceEvidence]
    ) -> list[SourceEvidence]:
        seen: set[str] = set()
        unique: list[SourceEvidence] = []
        for item in citations:
            url = str(item.source_url)
            if url not in seen:
                seen.add(url)
                unique.append(item)
        return unique

    def chat(self, db: Session, payload: AgentChatRequest) -> AgentChatResponse:
        msg = payload.message.strip()
        lower = msg.lower()

        profile = self._resolve_profile(db, payload.student_id)
        all_scholarships = self._scholarships.list_scholarships(db)
        cases = self._cases.list_cases(
            db, student_id=profile.student_id if profile else payload.student_id
        )
        active_case = None
        if payload.case_id:
            try:
                active_case = self._cases.get_case(db, payload.case_id)
            except NotFoundError:
                active_case = None
        elif cases:
            active_case = cases[0]

        target_scholarship: Scholarship | None = None
        if payload.scholarship_id:
            try:
                target_scholarship = self._scholarships.get_scholarship(
                    db, payload.scholarship_id
                )
            except NotFoundError:
                target_scholarship = None
        if target_scholarship is None:
            target_scholarship = self._find_mentioned_scholarship(
                all_scholarships, msg
            )
        if target_scholarship is None and active_case is not None:
            try:
                target_scholarship = self._scholarships.get_scholarship(
                    db, active_case.scholarship_id
                )
            except NotFoundError:
                target_scholarship = None

        context_summary = {
            "student_id": profile.student_id if profile else None,
            "scholarship_count": len(all_scholarships),
            "active_case_id": active_case.id if active_case else None,
            "current_route": payload.current_route,
        }

        # 1. Eligibility & Qualification Queries
        if any(
            kw in lower
            for kw in ("eligib", "qualify", "chance", "match me", "am i fit")
        ):
            if profile is None:
                return AgentChatResponse(
                    agent_used="ProfileAgent",
                    reply=(
                        "I cannot evaluate your eligibility yet because no Student Profile "
                        "is saved. Please complete and submit your Student Profile first "
                        "so I can compare your academic details against official scholarship criteria."
                    ),
                    citations=[],
                    suggested_actions=["Complete your Student Profile on /profile"],
                    context_summary=context_summary,
                )

            candidates = (
                [target_scholarship]
                if target_scholarship is not None
                else all_scholarships[:3]
            )
            lines: list[str] = []
            citations: list[SourceEvidence] = []
            for sch in candidates:
                res = self._eligibility.evaluate(
                    student_profile=profile, scholarship=sch
                )
                citations.extend(res.source_evidence)
                lines.append(
                    f"• {sch.name}: {res.status.value} — {res.reason}"
                )
                if res.uncertainty_notes:
                    lines.append(f"  Note: {res.uncertainty_notes[0]}")

            return AgentChatResponse(
                agent_used="EligibilityService",
                reply="Eligibility evaluation based on your saved StudentProfile:\n"
                + "\n".join(lines),
                citations=self._dedupe_citations(citations),
                suggested_actions=[
                    "Open Scholarship Details to review full requirements",
                    "Create an Application Case for your selected scholarship",
                ],
                context_summary=context_summary,
            )

        # 2. Document & Requirement Mapping Queries
        if any(
            kw in lower
            for kw in ("document", "transcript", "cv", "resume", "upload", "requirement", "missing")
        ):
            if active_case is not None:
                mapping = self._documents.map_documents_for_case(db, active_case.id)
                sch_name = (
                    target_scholarship.name
                    if target_scholarship
                    else active_case.scholarship_id
                )
                citations = (
                    [target_scholarship.official_source]
                    if target_scholarship
                    else []
                )
                details = [
                    f"• {m.requirement_name}: {m.status}"
                    + (f" ({m.notes})" if m.notes else "")
                    for m in mapping.mappings
                ]
                return AgentChatResponse(
                    agent_used="DocumentAgent",
                    reply=(
                        f"DocumentAgent check for {sch_name} (Case {active_case.id}):\n"
                        f"{mapping.summary}\n" + "\n".join(details)
                    ),
                    citations=citations,
                    suggested_actions=[
                        "Upload or verify missing mandatory documents",
                        "Generate updated application tasks",
                    ],
                    context_summary=context_summary,
                )

            if target_scholarship is not None:
                reqs = [
                    f"• {r.name} ({'Mandatory' if r.mandatory else 'Optional'}): {r.description}"
                    for r in target_scholarship.requirements
                ]
                return AgentChatResponse(
                    agent_used="ScholarshipResearchAgent",
                    reply=(
                        f"Requirements for {target_scholarship.name}:\n"
                        + "\n".join(reqs)
                    ),
                    citations=[target_scholarship.official_source],
                    suggested_actions=[
                        "Select this scholarship to create an Application Case and map documents"
                    ],
                    context_summary=context_summary,
                )

        # 3. Tasks, Deadlines & Application Planning Queries
        if any(
            kw in lower
            for kw in ("task", "plan", "deadline", "next", "ready", "step", "case")
        ):
            if active_case is not None:
                tasks = self._tasks.list_tasks(db, active_case.id)
                if not tasks:
                    plan = self._tasks.generate_tasks_for_case(db, active_case.id)
                    tasks = plan.tasks

                task_lines = [
                    f"• [{t.priority.value}] {t.title} — {t.status.value}"
                    for t in tasks[:6]
                ]
                citations = (
                    [target_scholarship.official_source]
                    if target_scholarship
                    else []
                )
                deadline_info = (
                    f" Official deadline: {target_scholarship.deadline.isoformat()}."
                    if target_scholarship and target_scholarship.deadline
                    else ""
                )
                return AgentChatResponse(
                    agent_used="ApplicationPlannerAgent",
                    reply=(
                        f"Application plan for Case {active_case.id} "
                        f"({len(tasks)} task(s)):{deadline_info}\n"
                        + "\n".join(task_lines)
                    ),
                    citations=citations,
                    suggested_actions=[
                        "Complete Critical priority tasks first",
                        "Review official source portal before final submission",
                    ],
                    context_summary=context_summary,
                )

            deadlines = [
                f"• {s.name}: {s.deadline.isoformat() if s.deadline else 'See official portal'}"
                for s in all_scholarships
            ]
            return AgentChatResponse(
                agent_used="ApplicationPlannerAgent",
                reply=(
                    "You do not have an active Application Case yet. Here are the "
                    "official deadlines for available scholarships:\n"
                    + "\n".join(deadlines)
                ),
                citations=[s.official_source for s in all_scholarships],
                suggested_actions=[
                    "Create an Application Case to generate an ordered task plan"
                ],
                context_summary=context_summary,
            )

        # 4. Profile Summary Queries
        if "profile" in lower or "cgpa" in lower:
            if profile is None:
                return AgentChatResponse(
                    agent_used="ProfileAgent",
                    reply=(
                        "No Student Profile is saved yet. Open the Student Profile "
                        "page to enter your degree, program, field of study, and CGPA."
                    ),
                    citations=[],
                    suggested_actions=["Go to /profile to create your profile"],
                    context_summary=context_summary,
                )
            missing = (
                ", ".join(profile.missing_fields)
                if profile.missing_fields
                else "None"
            )
            return AgentChatResponse(
                agent_used="ProfileAgent",
                reply=(
                    f"Current StudentProfile ({profile.student_id}): "
                    f"{profile.degree} in {profile.program} ({profile.field_of_study}), "
                    f"CGPA: {profile.cgpa if profile.cgpa is not None else 'Not provided'}. "
                    f"Missing optional fields: {missing}."
                ),
                citations=[],
                suggested_actions=[
                    "Ask me to recommend scholarships for your profile"
                ],
                context_summary=context_summary,
            )

        # 5. Default: Scholarship Discovery via ScholarshipResearchAgent
        query_filter = None
        for keyword in ("germany", "daad", "fulbright", "chevening", "erasmus", "uk", "europe", "ai", "computer"):
            if keyword in lower:
                query_filter = keyword
                break

        research = self._scholarships.discover_scholarships(
            db,
            student_profile=profile,
            query=query_filter,
        )
        if not research.scholarships:
            research = self._scholarships.discover_scholarships(
                db,
                student_profile=profile,
            )

        sch_lines = [
            f"• {s.name} ({s.provider}) — Deadline: "
            f"{s.deadline.isoformat() if s.deadline else 'See official source'}"
            for s in research.scholarships
        ]
        intro = (
            "Here are source-grounded scholarships matched to your StudentProfile:"
            if profile is not None
            else "Here are the available source-grounded scholarships in ScholarshipPilot:"
        )
        return AgentChatResponse(
            agent_used="ScholarshipResearchAgent",
            reply=f"{intro}\n" + "\n".join(sch_lines),
            citations=research.source_evidence,
            suggested_actions=[
                "Ask about eligibility for any listed scholarship",
                "Ask about required documents or deadlines",
            ],
            context_summary=context_summary,
        )

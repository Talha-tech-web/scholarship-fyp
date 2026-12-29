"""ScholarshipResearchAgent foundation implementing the BaseAgent contract."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from agent.interfaces import (
    AgentContext,
    AgentErrorCode,
    AgentGroundingError,
    AgentInputError,
    AgentName,
    BaseAgent,
)
from shared.schemas import Scholarship, SourceEvidence, StudentProfile


class ScholarshipResearchInput(BaseModel):
    """Structured input for ScholarshipResearchAgent."""

    model_config = ConfigDict(from_attributes=True)

    student_profile: StudentProfile | None = None
    query: str | None = None
    target_field: str | None = None
    scholarships: list[Scholarship] = Field(default_factory=list)


class ScholarshipResearchOutput(BaseModel):
    """Source-grounded scholarship discovery output."""

    model_config = ConfigDict(from_attributes=True)

    scholarships: list[Scholarship] = Field(default_factory=list)
    source_evidence: list[SourceEvidence] = Field(default_factory=list)
    matched_count: int = 0
    notes: list[str] = Field(default_factory=list)


class ScholarshipResearchAgent(
    BaseAgent[ScholarshipResearchInput, ScholarshipResearchOutput]
):
    """Discovers and filters source-grounded scholarships without fabricating facts.

    Follows the canonical contract:
        ScholarshipResearchInput -> ScholarshipResearchAgent -> ScholarshipResearchOutput
    """

    @property
    def name(self) -> AgentName:
        return AgentName.SCHOLARSHIP_RESEARCH_AGENT

    @property
    def input_type(self) -> type[ScholarshipResearchInput]:
        return ScholarshipResearchInput

    @property
    def output_type(self) -> type[ScholarshipResearchOutput]:
        return ScholarshipResearchOutput

    def validate_input(
        self, agent_input: ScholarshipResearchInput, context: AgentContext
    ) -> None:
        super().validate_input(agent_input, context)
        if not agent_input.scholarships:
            raise AgentInputError(
                agent_name=self.name,
                code=AgentErrorCode.MISSING_REQUIRED_DATA,
                message=(
                    f"{self.name.value} requires at least one source-grounded "
                    "scholarship record to inspect."
                ),
            )

    def _matches_query(self, scholarship: Scholarship, query: str) -> bool:
        needle = query.strip().lower()
        if not needle:
            return True
        haystack = " ".join(
            [
                scholarship.name,
                scholarship.provider,
                scholarship.description,
                *(req.name for req in scholarship.requirements),
                *(req.description for req in scholarship.requirements),
            ]
        ).lower()
        return needle in haystack

    def _score_against_profile(
        self, scholarship: Scholarship, profile: StudentProfile | None
    ) -> int:
        if profile is None:
            return 0

        score = 0
        text = " ".join(
            [
                scholarship.name,
                scholarship.description,
                *(req.name for req in scholarship.requirements),
                *(req.description for req in scholarship.requirements),
            ]
        ).lower()

        for term in (
            profile.degree,
            profile.program,
            profile.field_of_study,
            profile.target_scholarship_field,
            profile.nationality,
        ):
            if term and term.strip().lower() in text:
                score += 2

        if profile.preferences:
            preferred_regions = profile.preferences.get("preferred_regions")
            if isinstance(preferred_regions, list):
                for region in preferred_regions:
                    if isinstance(region, str) and region.strip().lower() in text:
                        score += 1

        return score

    def process(
        self, agent_input: ScholarshipResearchInput, context: AgentContext
    ) -> ScholarshipResearchOutput:
        if context.require_source_grounding:
            ungrounded = [
                s.id
                for s in agent_input.scholarships
                if s.official_source is None or not s.official_source.is_official
            ]
            if ungrounded:
                raise AgentGroundingError(
                    agent_name=self.name,
                    message=(
                        "All scholarships must be backed by an official SourceEvidence "
                        "when require_source_grounding is enabled."
                    ),
                    details={"ungrounded_scholarship_ids": ungrounded},
                )

        filtered = list(agent_input.scholarships)
        if agent_input.query:
            filtered = [
                s for s in filtered if self._matches_query(s, agent_input.query)
            ]

        if agent_input.target_field:
            filtered = [
                s for s in filtered if self._matches_query(s, agent_input.target_field)
            ]

        ranked = sorted(
            filtered,
            key=lambda s: (
                -self._score_against_profile(s, agent_input.student_profile),
                s.name.lower(),
            ),
        )

        evidence_by_url: dict[str, SourceEvidence] = {}
        for scholarship in ranked:
            evidence_by_url[str(scholarship.official_source.source_url)] = (
                scholarship.official_source
            )

        notes: list[str] = []
        if not ranked:
            notes.append(
                "No source-grounded scholarships matched the supplied filters."
            )
        elif agent_input.student_profile is not None:
            notes.append(
                "Scholarships ordered by relevance to the verified StudentProfile "
                "using only source-grounded records."
            )

        return ScholarshipResearchOutput(
            scholarships=ranked,
            source_evidence=list(evidence_by_url.values()),
            matched_count=len(ranked),
            notes=notes,
        )

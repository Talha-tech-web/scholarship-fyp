"""DocumentAgent foundation implementing the BaseAgent contract."""

from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from agent.interfaces import (
    AgentContext,
    AgentErrorCode,
    AgentInputError,
    AgentName,
    BaseAgent,
)
from shared.schemas import (
    DocumentVerificationStatus,
    ScholarshipRequirement,
    StudentDocument,
)

_TOKEN_PATTERN = re.compile(r"[a-z0-9]+")
_STOP_TOKENS = frozenset({"pdf", "doc", "docx", "jpg", "jpeg", "png", "txt", "file", "uploads", "document"})


def _tokenize(text: str | None) -> set[str]:
    if not text:
        return set()
    return {
        t
        for t in _TOKEN_PATTERN.findall(text.lower())
        if len(t) > 2 and t not in _STOP_TOKENS
    }


class DocumentAgentInput(BaseModel):
    """Structured input passed to DocumentAgent."""

    model_config = ConfigDict(from_attributes=True)

    case_id: str = Field(..., min_length=1)
    requirements: list[ScholarshipRequirement] = Field(default_factory=list)
    documents: list[StudentDocument] = Field(default_factory=list)


class DocumentRequirementMapping(BaseModel):
    """Mapping between a ScholarshipRequirement and a StudentDocument."""

    model_config = ConfigDict(from_attributes=True)

    requirement_id: str = Field(..., min_length=1)
    requirement_name: str = Field(..., min_length=1)
    mandatory: bool
    matched_document_id: str | None = None
    matched_document_type: str | None = None
    verification_status: DocumentVerificationStatus | None = None
    status: Literal["Satisfied", "Missing", "Needs Review"] = "Missing"
    satisfied: bool = False
    notes: str | None = None


class DocumentMappingOutput(BaseModel):
    """Structured requirement-to-document mapping output."""

    model_config = ConfigDict(from_attributes=True)

    case_id: str = Field(..., min_length=1)
    mappings: list[DocumentRequirementMapping] = Field(default_factory=list)
    missing_mandatory_requirements: list[str] = Field(default_factory=list)
    unmapped_documents: list[str] = Field(default_factory=list)
    summary: str = Field(..., min_length=1)


class DocumentAgent(BaseAgent[DocumentAgentInput, DocumentMappingOutput]):
    """Maps uploaded StudentDocument records to ScholarshipRequirement items.

    Follows the canonical contract:
        DocumentAgentInput -> DocumentAgent -> DocumentMappingOutput
    """

    @property
    def name(self) -> AgentName:
        return AgentName.DOCUMENT_AGENT

    @property
    def input_type(self) -> type[DocumentAgentInput]:
        return DocumentAgentInput

    @property
    def output_type(self) -> type[DocumentMappingOutput]:
        return DocumentMappingOutput

    def validate_input(
        self, agent_input: DocumentAgentInput, context: AgentContext
    ) -> None:
        super().validate_input(agent_input, context)
        if not agent_input.case_id.strip():
            raise AgentInputError(
                agent_name=self.name,
                code=AgentErrorCode.MISSING_REQUIRED_DATA,
                message=f"{self.name.value} requires a non-empty case_id.",
            )

    def _find_best_document(
        self,
        requirement: ScholarshipRequirement,
        documents: list[StudentDocument],
        used_doc_ids: set[str],
    ) -> StudentDocument | None:
        primary_tokens = _tokenize(requirement.name) | _tokenize(
            requirement.evidence_needed
        )
        req_tokens = primary_tokens | _tokenize(requirement.description)
        if not req_tokens:
            return None

        best_doc: StudentDocument | None = None
        best_score = 0

        for doc in documents:
            if doc.id in used_doc_ids:
                continue
            if doc.verification_status is DocumentVerificationStatus.REJECTED:
                continue
            doc_tokens = _tokenize(doc.document_type) | _tokenize(doc.file_reference)
            if doc.extracted_text:
                doc_tokens |= _tokenize(doc.extracted_text[:500])

            primary_overlap = len(primary_tokens & doc_tokens)
            total_overlap = len(req_tokens & doc_tokens)
            # Require at least one match against the requirement name/evidence_needed
            if primary_overlap == 0:
                continue

            score = primary_overlap * 2 + total_overlap
            if score > best_score:
                best_score = score
                best_doc = doc

        return best_doc if best_score > 0 else None

    def process(
        self, agent_input: DocumentAgentInput, context: AgentContext
    ) -> DocumentMappingOutput:
        mappings: list[DocumentRequirementMapping] = []
        missing_mandatory: list[str] = []
        used_doc_ids: set[str] = set()

        for req in agent_input.requirements:
            matched = self._find_best_document(req, agent_input.documents, used_doc_ids)
            if matched is None:
                if req.mandatory:
                    missing_mandatory.append(req.id)
                mappings.append(
                    DocumentRequirementMapping(
                        requirement_id=req.id,
                        requirement_name=req.name,
                        mandatory=req.mandatory,
                        matched_document_id=None,
                        matched_document_type=None,
                        verification_status=None,
                        status="Missing",
                        satisfied=False,
                        notes=(
                            f"Missing document for requirement '{req.name}'."
                            if req.evidence_needed is None
                            else f"Requires: {req.evidence_needed}."
                        ),
                    )
                )
            else:
                used_doc_ids.add(matched.id)
                is_verified = (
                    matched.verification_status
                    is DocumentVerificationStatus.VERIFIED
                )
                mapping_status: Literal["Satisfied", "Missing", "Needs Review"] = (
                    "Satisfied" if is_verified else "Needs Review"
                )
                mappings.append(
                    DocumentRequirementMapping(
                        requirement_id=req.id,
                        requirement_name=req.name,
                        mandatory=req.mandatory,
                        matched_document_id=matched.id,
                        matched_document_type=matched.document_type,
                        verification_status=matched.verification_status,
                        status=mapping_status,
                        satisfied=is_verified,
                        notes=(
                            "Mapped to verified document."
                            if is_verified
                            else f"Mapped to document (status: {matched.verification_status.value}); needs review."
                        ),
                    )
                )

        unmapped_docs = [
            doc.id for doc in agent_input.documents if doc.id not in used_doc_ids
        ]

        total_reqs = len(agent_input.requirements)
        mapped_count = sum(1 for m in mappings if m.satisfied)
        summary = (
            f"Mapped {mapped_count} of {total_reqs} requirement(s); "
            f"{len(missing_mandatory)} mandatory requirement(s) missing documents."
        )

        return DocumentMappingOutput(
            case_id=agent_input.case_id,
            mappings=mappings,
            missing_mandatory_requirements=missing_mandatory,
            unmapped_documents=unmapped_docs,
            summary=summary,
        )

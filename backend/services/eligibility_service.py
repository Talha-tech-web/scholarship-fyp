"""Service layer for Eligibility API evaluation (40% milestone integration)."""

from __future__ import annotations

from shared.schemas import (
    EligibilityResult,
    EligibilityStatus,
    Scholarship,
    SourceEvidence,
    StudentProfile,
)


class EligibilityService:
    """Provides source-grounded eligibility evaluation for the Eligibility API.

    Note: EligibilityAgent is owned by Hina. This service acts as the backend
    integration layer returning canonical EligibilityResult payloads so the
    Eligibility API works end-to-end and can delegate to EligibilityAgent once
    added to the agent package.
    """

    def evaluate(
        self,
        *,
        student_profile: StudentProfile,
        scholarship: Scholarship,
    ) -> EligibilityResult:
        matching: list[str] = []
        failed: list[str] = []
        missing_info: list[str] = list(student_profile.missing_fields)
        uncertainty_notes: list[str] = []

        scholarship_text = " ".join(
            [
                scholarship.name,
                scholarship.description,
                *(r.name for r in scholarship.requirements),
                *(r.description for r in scholarship.requirements),
            ]
        ).lower()

        if student_profile.degree:
            matching.append(f"Academic degree provided: {student_profile.degree}")

        if student_profile.field_of_study:
            if student_profile.field_of_study.lower() in scholarship_text:
                matching.append(
                    f"Field of study aligns with scholarship scope: {student_profile.field_of_study}"
                )
            else:
                uncertainty_notes.append(
                    f"Confirm whether '{student_profile.field_of_study}' is eligible under {scholarship.name}."
                )

        if student_profile.cgpa is None:
            uncertainty_notes.append(
                "CGPA is missing from StudentProfile; academic merit cannot be fully verified."
            )
        elif student_profile.cgpa < 2.5:
            failed.append("CGPA is below typical competitive international scholarship thresholds.")
        else:
            matching.append(f"CGPA recorded ({student_profile.cgpa:.2f}/4.00).")

        for req in scholarship.requirements:
            req_lower = f"{req.name} {req.description}".lower()
            if "work experience" in req_lower:
                uncertainty_notes.append(
                    f"Requirement '{req.name}' needs manual verification of eligible work hours."
                )

        if failed:
            status = EligibilityStatus.NOT_ELIGIBLE
            reason = "One or more baseline academic indicators do not meet program expectations."
            confidence = 0.7
        elif uncertainty_notes or missing_info:
            status = EligibilityStatus.POSSIBLE_MATCH
            reason = (
                f"Profile aligns with {scholarship.name} baseline criteria, "
                "subject to verifying missing or program-specific requirements."
            )
            confidence = 0.65
        else:
            status = EligibilityStatus.STRONG_MATCH
            reason = f"Profile satisfies all checked baseline criteria for {scholarship.name}."
            confidence = 0.85

        evidence: list[SourceEvidence] = [scholarship.official_source]
        for req in scholarship.requirements:
            for item in req.source_evidence:
                if str(item.source_url) != str(scholarship.official_source.source_url):
                    evidence.append(item)

        return EligibilityResult(
            status=status,
            reason=reason,
            scholarship_id=scholarship.id,
            matching_requirements=matching,
            failed_requirements=failed,
            missing_information=missing_info,
            source_evidence=evidence,
            confidence=confidence,
            uncertainty_notes=uncertainty_notes,
        )

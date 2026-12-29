"""Idempotent seed data for official international scholarship records."""

from __future__ import annotations

from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.db.models import ScholarshipModel, ScholarshipRequirementModel


def seed_official_scholarships(db: Session) -> None:
    """Populate initial official scholarships if the table is empty."""
    existing = db.scalar(select(ScholarshipModel.id).limit(1))
    if existing is not None:
        return

    records = [
        ScholarshipModel(
            id="fulbright-foreign-student",
            name="Fulbright Foreign Student Program",
            provider="U.S. Department of State / USEFP",
            description=(
                "Graduate study and research scholarship in the United States for "
                "international students, including Master's and PhD programs."
            ),
            official_source={
                "id": "src-fulbright",
                "source_url": "https://foreign.fulbrightonline.org/",
                "source_title": "Fulbright Foreign Student Program Official Portal",
                "evidence_excerpt": "Program information and country-specific application instructions.",
                "is_official": True,
            },
            deadline=date(2027, 5, 15),
            requirements=[
                ScholarshipRequirementModel(
                    id="req-fulbright-degree",
                    scholarship_id="fulbright-foreign-student",
                    name="Completed Undergraduate Degree",
                    description="Four-year Bachelor's degree or equivalent required for graduate study.",
                    mandatory=True,
                    evidence_needed="Official Academic Transcript and Degree Certificate",
                    source_evidence=[
                        {
                            "id": "src-fulbright",
                            "source_url": "https://foreign.fulbrightonline.org/",
                            "source_title": "Fulbright Foreign Student Program Official Portal",
                            "is_official": True,
                        }
                    ],
                ),
                ScholarshipRequirementModel(
                    id="req-fulbright-english",
                    scholarship_id="fulbright-foreign-student",
                    name="English Language Proficiency",
                    description="Valid TOEFL or IELTS score as specified by the local Fulbright commission.",
                    mandatory=True,
                    evidence_needed="TOEFL/IELTS Score Report",
                    source_evidence=[
                        {
                            "id": "src-fulbright",
                            "source_url": "https://foreign.fulbrightonline.org/",
                            "source_title": "Fulbright Foreign Student Program Official Portal",
                            "is_official": True,
                        }
                    ],
                ),
                ScholarshipRequirementModel(
                    id="req-fulbright-sop",
                    scholarship_id="fulbright-foreign-student",
                    name="Statement of Purpose & Study Objectives",
                    description="Personal statement and academic study objectives essay.",
                    mandatory=True,
                    evidence_needed="Statement of Purpose Document",
                    source_evidence=[],
                ),
            ],
        ),
        ScholarshipModel(
            id="chevening-uk",
            name="Chevening Scholarships",
            provider="UK Foreign, Commonwealth & Development Office",
            description=(
                "Fully funded one-year Master's degree scholarships in the United Kingdom "
                "for emerging leaders."
            ),
            official_source={
                "id": "src-chevening",
                "source_url": "https://www.chevening.org/scholarships/",
                "source_title": "Chevening Official Scholarships Page",
                "evidence_excerpt": "Eligibility criteria and application timeline for Chevening Awards.",
                "is_official": True,
            },
            deadline=date(2027, 11, 5),
            requirements=[
                ScholarshipRequirementModel(
                    id="req-chevening-degree",
                    scholarship_id="chevening-uk",
                    name="Undergraduate Degree",
                    description="Undergraduate degree equivalent to an upper second-class 2:1 honours degree in the UK.",
                    mandatory=True,
                    evidence_needed="Official University Transcript",
                    source_evidence=[
                        {
                            "id": "src-chevening",
                            "source_url": "https://www.chevening.org/scholarships/",
                            "source_title": "Chevening Official Scholarships Page",
                            "is_official": True,
                        }
                    ],
                ),
                ScholarshipRequirementModel(
                    id="req-chevening-work",
                    scholarship_id="chevening-uk",
                    name="Two Years of Work Experience",
                    description="At least 2,800 hours of eligible work experience prior to application.",
                    mandatory=True,
                    evidence_needed="Employment / Experience Verification Letters",
                    source_evidence=[],
                ),
                ScholarshipRequirementModel(
                    id="req-chevening-refs",
                    scholarship_id="chevening-uk",
                    name="Two Reference Letters",
                    description="Two professional or academic reference letters.",
                    mandatory=True,
                    evidence_needed="Reference Letters",
                    source_evidence=[],
                ),
            ],
        ),
        ScholarshipModel(
            id="daad-epos",
            name="DAAD Development-Related Postgraduate Courses (EPOS)",
            provider="German Academic Exchange Service (DAAD)",
            description=(
                "Scholarships for Master's and PhD programs in Germany across "
                "engineering, computer science, and development-related fields."
            ),
            official_source={
                "id": "src-daad",
                "source_url": "https://www.daad.de/en/",
                "source_title": "DAAD Official Scholarship Portal",
                "evidence_excerpt": "DAAD funding programmes for international graduates.",
                "is_official": True,
            },
            deadline=date(2027, 8, 31),
            requirements=[
                ScholarshipRequirementModel(
                    id="req-daad-degree",
                    scholarship_id="daad-epos",
                    name="Bachelor's Degree in Related Field",
                    description="Relevant four-year Bachelor's degree with above-average academic results.",
                    mandatory=True,
                    evidence_needed="Academic Transcript and Degree Certificate",
                    source_evidence=[
                        {
                            "id": "src-daad",
                            "source_url": "https://www.daad.de/en/",
                            "source_title": "DAAD Official Scholarship Portal",
                            "is_official": True,
                        }
                    ],
                ),
                ScholarshipRequirementModel(
                    id="req-daad-cv",
                    scholarship_id="daad-epos",
                    name="Europass CV & Motivation Letter",
                    description="Signed curriculum vitae and motivation letter detailing academic and career goals.",
                    mandatory=True,
                    evidence_needed="Curriculum Vitae (CV) and Motivation Letter",
                    source_evidence=[],
                ),
            ],
        ),
        ScholarshipModel(
            id="erasmus-mundus",
            name="Erasmus Mundus Joint Master Scholarships",
            provider="European Union (EACEA)",
            description=(
                "EU-funded international Master's degree programs delivered jointly by "
                "consortia of European universities."
            ),
            official_source={
                "id": "src-erasmus",
                "source_url": "https://erasmus-plus.ec.europa.eu/",
                "source_title": "Erasmus+ Official Programme Portal",
                "evidence_excerpt": "Erasmus Mundus Joint Masters opportunities for students worldwide.",
                "is_official": True,
            },
            deadline=date(2027, 1, 15),
            requirements=[
                ScholarshipRequirementModel(
                    id="req-erasmus-degree",
                    scholarship_id="erasmus-mundus",
                    name="First Higher Education Degree",
                    description="Bachelor's degree or recognized equivalent prior to program enrollment.",
                    mandatory=True,
                    evidence_needed="Official Academic Transcript",
                    source_evidence=[
                        {
                            "id": "src-erasmus",
                            "source_url": "https://erasmus-plus.ec.europa.eu/",
                            "source_title": "Erasmus+ Official Programme Portal",
                            "is_official": True,
                        }
                    ],
                ),
                ScholarshipRequirementModel(
                    id="req-erasmus-passport",
                    scholarship_id="erasmus-mundus",
                    name="Valid Passport / Nationality Proof",
                    description="Copy of valid passport or official nationality document.",
                    mandatory=True,
                    evidence_needed="Passport Copy",
                    source_evidence=[],
                ),
            ],
        ),
    ]

    db.add_all(records)
    db.commit()

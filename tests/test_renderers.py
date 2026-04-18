from resume_builder.renderers.markdown import render_audit_markdown, render_resume_markdown
from resume_builder.schemas import (
    AuditIssue,
    AuditReport,
    CandidateProfile,
    ContactInfo,
    EducationEntry,
    ExperienceSection,
    ProjectSection,
    ResumeBullet,
    ResumeDraft,
)


def test_render_resume_markdown_contains_core_sections() -> None:
    profile = CandidateProfile(
        contact=ContactInfo(
            full_name="Anjali Sharma",
            email="anjali@example.com",
            location="Bengaluru",
            linkedin="linkedin.com/in/anjali",
        )
    )
    draft = ResumeDraft(
        headline="Applied AI Engineer",
        summary="Python engineer building reliable GenAI tools.",
        skills=["Python", "LangChain", "OpenAI API"],
        experience=[
            ExperienceSection(
                company="Independent",
                title="GenAI Engineer",
                dates="Jan 2026 - Present",
                bullets=[
                    ResumeBullet(
                        text="Built a CLI resume generator with structured audit outputs.",
                        evidence="Project notes",
                        keywords=["Python", "OpenAI"],
                    )
                ],
            )
        ],
        projects=[
            ProjectSection(
                name="Conversational Resume Builder",
                technology_stack=["Python", "LangChain"],
                bullets=[
                    ResumeBullet(
                        text="Optimized keyword placement for ATS scanning.",
                        evidence="Project brief",
                    )
                ],
            )
        ],
        education=[
            EducationEntry(
                institution="VTU",
                degree="B.E.",
                field_of_study="Computer Science",
                graduation_date="2025",
            )
        ],
        certifications=["Prompt Engineering for Developers"],
    )

    rendered = render_resume_markdown(profile, draft)

    assert "Anjali Sharma" in rendered
    assert "SUMMARY" in rendered
    assert "EXPERIENCE" in rendered
    assert "PROJECTS" in rendered
    assert "- Built a CLI resume generator with structured audit outputs." in rendered


def test_render_audit_markdown_surfaces_findings() -> None:
    report = AuditReport(
        defensibility_score=91,
        unsupported_claims=[
            AuditIssue(
                severity="warning",
                section="Experience",
                statement="Claimed ownership of observability platform",
                reason="No supporting evidence was provided",
                fix="Rephrase to the scoped contribution that is grounded in evidence",
            )
        ],
        recommendations=["Tighten summary wording"],
    )

    rendered = render_audit_markdown(report)

    assert "Defensibility score: 91/100" in rendered
    assert "Unsupported Claims" in rendered
    assert "Tighten summary wording" in rendered


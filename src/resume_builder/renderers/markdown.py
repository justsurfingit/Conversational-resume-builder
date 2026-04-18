from __future__ import annotations

from resume_builder.schemas import AuditIssue, AuditReport, CandidateProfile, ResumeDraft


def render_resume_markdown(profile: CandidateProfile, draft: ResumeDraft) -> str:
    contact = profile.contact
    name = contact.full_name or "Candidate Name"
    contact_parts = [
        contact.location,
        contact.email,
        contact.phone,
        contact.linkedin,
        contact.github,
        contact.website,
    ]
    lines: list[str] = [name, "=" * len(name), draft.headline]
    compact_contact = " | ".join(part for part in contact_parts if part)
    if compact_contact:
        lines.extend(["", compact_contact])

    lines.extend(["", "SUMMARY", "-------", draft.summary])

    if draft.skills:
        lines.extend(["", "CORE SKILLS", "-----------", ", ".join(draft.skills)])

    if draft.experience:
        lines.extend(["", "EXPERIENCE", "----------"])
        for role in draft.experience:
            heading = f"{role.title} | {role.company}"
            if role.dates:
                heading = f"{heading} | {role.dates}"
            lines.append(heading)
            if role.location:
                lines.append(role.location)
            for bullet in role.bullets:
                lines.append(f"- {bullet.text}")
            lines.append("")
        if lines[-1] == "":
            lines.pop()

    if draft.projects:
        lines.extend(["", "PROJECTS", "--------"])
        for project in draft.projects:
            project_heading = (
                project.name
                if not project.subtitle
                else f"{project.name} | {project.subtitle}"
            )
            lines.append(project_heading)
            if project.technology_stack:
                lines.append(f"Stack: {', '.join(project.technology_stack)}")
            for bullet in project.bullets:
                lines.append(f"- {bullet.text}")
            lines.append("")
        if lines[-1] == "":
            lines.pop()

    if draft.education:
        lines.extend(["", "EDUCATION", "---------"])
        for education in draft.education:
            header = education.degree
            if education.field_of_study:
                header = f"{header}, {education.field_of_study}"
            header = f"{header} | {education.institution}"
            if education.graduation_date:
                header = f"{header} | {education.graduation_date}"
            lines.append(header)
            for detail in education.details:
                lines.append(f"- {detail}")

    if draft.certifications:
        lines.extend(["", "CERTIFICATIONS", "--------------"])
        for item in draft.certifications:
            lines.append(f"- {item}")

    return "\n".join(lines).strip() + "\n"


def render_audit_markdown(report: AuditReport) -> str:
    lines = [
        "Resume Audit",
        "============",
        "",
        f"Defensibility score: {report.defensibility_score}/100",
    ]

    _render_issue_block(lines, "Unsupported Claims", report.unsupported_claims)
    _render_string_block(lines, "Generic Or Redundant Bullets", report.generic_or_redundant_bullets)
    _render_string_block(lines, "Missing Keywords", report.missing_keywords)
    _render_string_block(lines, "Formatting Issues", report.formatting_issues)
    _render_string_block(lines, "Recommendations", report.recommendations)
    return "\n".join(lines).strip() + "\n"


def _render_issue_block(lines: list[str], title: str, issues: list[AuditIssue]) -> None:
    lines.extend(["", title, "-" * len(title)])
    if not issues:
        lines.append("- None")
        return
    for issue in issues:
        lines.append(f"- [{issue.severity.upper()}] {issue.statement}")
        lines.append(f"  Section: {issue.section}")
        lines.append(f"  Reason: {issue.reason}")
        lines.append(f"  Fix: {issue.fix}")


def _render_string_block(lines: list[str], title: str, values: list[str]) -> None:
    lines.extend(["", title, "-" * len(title)])
    if not values:
        lines.append("- None")
        return
    for value in values:
        lines.append(f"- {value}")

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class BuildRequest(StrictModel):
    candidate_prompt: str
    job_description: str | None = None
    facts_blob: str | None = None
    current_resume: str | None = None
    request_id: str | None = None


class ContactInfo(StrictModel):
    full_name: str | None = None
    email: str | None = None
    phone: str | None = None
    location: str | None = None
    linkedin: str | None = None
    website: str | None = None
    github: str | None = None


class FactItem(StrictModel):
    fact: str
    evidence: str


class ExperienceFact(StrictModel):
    company: str
    title: str
    location: str | None = None
    start_date: str | None = None
    end_date: str | None = None
    achievements: list[FactItem] = Field(default_factory=list)


class ProjectFact(StrictModel):
    name: str
    role: str | None = None
    duration: str | None = None
    technology_stack: list[str] = Field(default_factory=list)
    achievements: list[FactItem] = Field(default_factory=list)


class EducationEntry(StrictModel):
    institution: str
    degree: str
    field_of_study: str | None = None
    graduation_date: str | None = None
    details: list[str] = Field(default_factory=list)


class CandidateProfile(StrictModel):
    contact: ContactInfo
    target_role: str | None = None
    professional_headline: str | None = None
    summary_facts: list[str] = Field(default_factory=list)
    experience: list[ExperienceFact] = Field(default_factory=list)
    projects: list[ProjectFact] = Field(default_factory=list)
    education: list[EducationEntry] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)
    awards: list[str] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)


class KeywordItem(StrictModel):
    term: str
    priority: Literal["high", "medium", "low"]
    reason: str


class KeywordPlan(StrictModel):
    target_title: str | None = None
    industry: str | None = None
    seniority: str | None = None
    priority_keywords: list[KeywordItem] = Field(default_factory=list)
    secondary_keywords: list[KeywordItem] = Field(default_factory=list)
    action_verbs: list[str] = Field(default_factory=list)
    tone_guidance: list[str] = Field(default_factory=list)
    gap_warnings: list[str] = Field(default_factory=list)


class ResumeBullet(StrictModel):
    text: str
    evidence: str
    keywords: list[str] = Field(default_factory=list)


class ExperienceSection(StrictModel):
    company: str
    title: str
    location: str | None = None
    dates: str | None = None
    bullets: list[ResumeBullet] = Field(default_factory=list)


class ProjectSection(StrictModel):
    name: str
    subtitle: str | None = None
    technology_stack: list[str] = Field(default_factory=list)
    bullets: list[ResumeBullet] = Field(default_factory=list)


class ResumeDraft(StrictModel):
    headline: str
    summary: str
    skills: list[str] = Field(default_factory=list)
    experience: list[ExperienceSection] = Field(default_factory=list)
    projects: list[ProjectSection] = Field(default_factory=list)
    education: list[EducationEntry] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)


class AuditIssue(StrictModel):
    severity: Literal["critical", "warning", "info"]
    section: str
    statement: str
    reason: str
    fix: str


class AuditReport(StrictModel):
    defensibility_score: int
    unsupported_claims: list[AuditIssue] = Field(default_factory=list)
    generic_or_redundant_bullets: list[str] = Field(default_factory=list)
    missing_keywords: list[str] = Field(default_factory=list)
    formatting_issues: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)


class StageMetrics(StrictModel):
    stage: str
    latency_seconds: float
    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0
    cache_read_tokens: int = 0


class BuildMetrics(StrictModel):
    stages: list[StageMetrics]
    total_latency_seconds: float
    total_input_tokens: int
    total_output_tokens: int
    total_tokens: int
    total_cache_read_tokens: int

    @classmethod
    def from_stage_metrics(
        cls,
        stages: list[StageMetrics],
        *,
        total_latency_seconds: float,
    ) -> BuildMetrics:
        return cls(
            stages=stages,
            total_latency_seconds=round(total_latency_seconds, 3),
            total_input_tokens=sum(stage.input_tokens for stage in stages),
            total_output_tokens=sum(stage.output_tokens for stage in stages),
            total_tokens=sum(stage.total_tokens for stage in stages),
            total_cache_read_tokens=sum(stage.cache_read_tokens for stage in stages),
        )


class BuildArtifacts(StrictModel):
    request_id: str
    created_at: datetime
    request: BuildRequest
    candidate_profile: CandidateProfile
    keyword_plan: KeywordPlan
    resume_draft: ResumeDraft
    audit_report: AuditReport
    metrics: BuildMetrics

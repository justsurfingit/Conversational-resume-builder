from __future__ import annotations

import logging
import time
import uuid
from datetime import datetime, timezone
from typing import Any, TypeVar

from pydantic import BaseModel

from resume_builder.config import Settings
from resume_builder.exceptions import ConfigurationError, PipelineError
from resume_builder.prompts.templates import (
    AUDIT_HUMAN_TEMPLATE,
    AUDIT_SYSTEM_PROMPT,
    DRAFT_HUMAN_TEMPLATE,
    DRAFT_SYSTEM_PROMPT,
    KEYWORD_HUMAN_TEMPLATE,
    KEYWORD_SYSTEM_PROMPT,
    PROFILE_HUMAN_TEMPLATE,
    PROFILE_SYSTEM_PROMPT,
)
from resume_builder.schemas import (
    AuditReport,
    BuildArtifacts,
    BuildMetrics,
    BuildRequest,
    CandidateProfile,
    KeywordPlan,
    ResumeDraft,
    StageMetrics,
)

logger = logging.getLogger(__name__)

SchemaT = TypeVar("SchemaT", bound=BaseModel)


class LangChainResumeBuilder:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._llm: Any | None = None

    def build(self, request: BuildRequest) -> BuildArtifacts:
        self.settings.validate()
        request_id = request.request_id or uuid.uuid4().hex
        started_at = time.perf_counter()

        profile, extract_metrics = self._run_stage(
            stage="extract_profile",
            schema=CandidateProfile,
            system_prompt=PROFILE_SYSTEM_PROMPT,
            human_prompt=PROFILE_HUMAN_TEMPLATE,
            variables={
                "candidate_prompt": request.candidate_prompt,
                "facts_blob": request.facts_blob or "None provided.",
                "current_resume": request.current_resume or "None provided.",
            },
        )

        keyword_plan, keyword_metrics = self._run_stage(
            stage="keyword_alignment",
            schema=KeywordPlan,
            system_prompt=KEYWORD_SYSTEM_PROMPT,
            human_prompt=KEYWORD_HUMAN_TEMPLATE,
            variables={
                "candidate_profile_json": profile.model_dump_json(indent=2),
                "job_description": request.job_description or "No job description provided.",
            },
        )

        resume_draft, draft_metrics = self._run_stage(
            stage="resume_drafting",
            schema=ResumeDraft,
            system_prompt=DRAFT_SYSTEM_PROMPT,
            human_prompt=DRAFT_HUMAN_TEMPLATE,
            variables={
                "candidate_profile_json": profile.model_dump_json(indent=2),
                "keyword_plan_json": keyword_plan.model_dump_json(indent=2),
            },
        )

        audit_report, audit_metrics = self._run_stage(
            stage="resume_audit",
            schema=AuditReport,
            system_prompt=AUDIT_SYSTEM_PROMPT,
            human_prompt=AUDIT_HUMAN_TEMPLATE,
            variables={
                "candidate_profile_json": profile.model_dump_json(indent=2),
                "keyword_plan_json": keyword_plan.model_dump_json(indent=2),
                "resume_draft_json": resume_draft.model_dump_json(indent=2),
            },
        )

        metrics = BuildMetrics.from_stage_metrics(
            [extract_metrics, keyword_metrics, draft_metrics, audit_metrics],
            total_latency_seconds=time.perf_counter() - started_at,
        )
        return BuildArtifacts(
            request_id=request_id,
            created_at=datetime.now(timezone.utc),
            request=request.model_copy(update={"request_id": request_id}),
            candidate_profile=profile,
            keyword_plan=keyword_plan,
            resume_draft=resume_draft,
            audit_report=audit_report,
            metrics=metrics,
        )

    def _run_stage(
        self,
        *,
        stage: str,
        schema: type[SchemaT],
        system_prompt: str,
        human_prompt: str,
        variables: dict[str, Any],
    ) -> tuple[SchemaT, StageMetrics]:
        logger.debug("Running stage %s", stage)
        prompt_template_cls, llm = self._load_langchain_components()
        prompt = prompt_template_cls.from_messages(
            [
                ("system", system_prompt),
                ("human", human_prompt),
            ]
        )
        structured_llm = llm.with_structured_output(
            schema,
            method="json_schema",
            include_raw=True,
        )

        started_at = time.perf_counter()
        result = (prompt | structured_llm).invoke(variables)
        elapsed = round(time.perf_counter() - started_at, 3)
        parsing_error = result.get("parsing_error")
        if parsing_error is not None:
            message = f"{stage} returned invalid structured output: {parsing_error}"
            raise PipelineError(message) from parsing_error

        parsed = result.get("parsed")
        if parsed is None:
            raise PipelineError(f"{stage} returned no parsed data.")

        raw_message = result.get("raw")
        metrics = self._extract_metrics(stage, elapsed, raw_message)
        logger.debug("Stage %s completed in %.3fs", stage, elapsed)
        return parsed, metrics

    def _load_langchain_components(self) -> tuple[Any, Any]:
        if self._llm is not None:
            from langchain_core.prompts import ChatPromptTemplate

            return ChatPromptTemplate, self._llm

        try:
            from langchain_core.prompts import ChatPromptTemplate
        except ImportError as exc:
            raise ConfigurationError(
                "LangChain dependencies are missing. Install the project dependencies with "
                "`uv pip install -e .[dev]` or `pip install -e .[dev]`."
            ) from exc

        self._llm = self._build_provider_llm()
        return ChatPromptTemplate, self._llm

    def _build_provider_llm(self) -> Any:
        if self.settings.is_openai:
            return self._build_openai_llm()
        if self.settings.is_gemini:
            return self._build_gemini_llm()
        raise ConfigurationError(f"Unsupported provider: {self.settings.provider}")

    def _build_openai_llm(self) -> Any:
        try:
            from langchain_openai import ChatOpenAI
        except ImportError as exc:
            raise ConfigurationError(
                "Missing langchain-openai. Install the project dependencies with "
                "`uv pip install -e .[dev]` or `pip install -e .[dev]`."
            ) from exc

        llm_kwargs: dict[str, Any] = {
            "api_key": self.settings.openai_api_key,
            "model": self.settings.model,
            "temperature": self.settings.temperature,
            "max_retries": self.settings.max_retries,
            "timeout": self.settings.timeout_seconds,
            "stream_usage": True,
        }
        if self.settings.base_url:
            llm_kwargs["base_url"] = self.settings.base_url
        if self.settings.organization:
            llm_kwargs["organization"] = self.settings.organization
        if self.settings.use_responses_api:
            llm_kwargs["use_responses_api"] = True
        if self.settings.is_openai_reasoning_model:
            llm_kwargs["reasoning"] = {
                "effort": self.settings.reasoning_effort,
                "summary": "auto",
            }

        return ChatOpenAI(**llm_kwargs)

    def _build_gemini_llm(self) -> Any:
        try:
            from langchain_google_genai import ChatGoogleGenerativeAI
        except ImportError as exc:
            raise ConfigurationError(
                "Missing langchain-google-genai. Install the project dependencies with "
                "`uv pip install -e .[dev]` or `pip install -e .[dev]`."
            ) from exc

        llm_kwargs: dict[str, Any] = {
            "api_key": self.settings.gemini_api_key,
            "model": self.settings.model,
            "temperature": self.settings.temperature,
            "max_retries": self.settings.max_retries,
            "timeout": self.settings.timeout_seconds,
        }
        if self.settings.is_gemini_three_model and self.settings.reasoning_effort != "none":
            llm_kwargs["thinking_level"] = self.settings.reasoning_effort
        if (
            self.settings.is_gemini_two_five_model
            and self.settings.gemini_thinking_budget is not None
        ):
            llm_kwargs["thinking_budget"] = self.settings.gemini_thinking_budget

        return ChatGoogleGenerativeAI(**llm_kwargs)

    @staticmethod
    def _extract_metrics(stage: str, latency_seconds: float, raw_message: Any) -> StageMetrics:
        usage = getattr(raw_message, "usage_metadata", None) or {}
        input_details = usage.get("input_token_details", {}) or {}
        return StageMetrics(
            stage=stage,
            latency_seconds=latency_seconds,
            input_tokens=int(usage.get("input_tokens", 0) or 0),
            output_tokens=int(usage.get("output_tokens", 0) or 0),
            total_tokens=int(usage.get("total_tokens", 0) or 0),
            cache_read_tokens=int(input_details.get("cache_read", 0) or 0),
        )

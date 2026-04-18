from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv

from resume_builder.exceptions import ConfigurationError

Provider = Literal["openai", "gemini"]


@dataclass(slots=True)
class Settings:
    provider: Provider
    model: str
    openai_api_key: str = ""
    gemini_api_key: str = ""
    base_url: str | None = None
    organization: str | None = None
    temperature: float = 0.2
    output_dir: Path = Path("outputs")
    use_responses_api: bool = True
    reasoning_effort: str = "low"
    gemini_thinking_budget: int | None = None
    timeout_seconds: int = 120
    max_retries: int = 2

    @classmethod
    def from_env(
        cls,
        *,
        provider: Provider | None = None,
        model: str | None = None,
        temperature: float | None = None,
        output_dir: Path | None = None,
        reasoning_effort: str | None = None,
        use_responses_api: bool | None = None,
    ) -> Settings:
        load_dotenv()
        env_output_dir = os.getenv("RESUME_BUILDER_OUTPUT_DIR")
        resolved_gemini_key = _clean_env_value(
            os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
        )
        resolved_provider = _resolve_provider(provider, resolved_gemini_key)
        return cls(
            provider=resolved_provider,
            model=_resolve_model(model, resolved_provider),
            openai_api_key=os.getenv("OPENAI_API_KEY", "").strip(),
            gemini_api_key=resolved_gemini_key or "",
            base_url=_clean_env_value(os.getenv("OPENAI_BASE_URL")),
            organization=_clean_env_value(os.getenv("OPENAI_ORGANIZATION")),
            temperature=temperature
            if temperature is not None
            else float(os.getenv("RESUME_BUILDER_TEMPERATURE", "0.2")),
            output_dir=output_dir or Path(env_output_dir or "outputs"),
            use_responses_api=(
                use_responses_api
                if use_responses_api is not None
                else _parse_bool(os.getenv("RESUME_BUILDER_USE_RESPONSES_API", "true"))
            ),
            reasoning_effort=(
                reasoning_effort
                or os.getenv("RESUME_BUILDER_REASONING_EFFORT")
                or "low"
            ).strip(),
            gemini_thinking_budget=_parse_int(
                _clean_env_value(os.getenv("RESUME_BUILDER_GEMINI_THINKING_BUDGET"))
            ),
        )

    @property
    def is_openai(self) -> bool:
        return self.provider == "openai"

    @property
    def is_gemini(self) -> bool:
        return self.provider == "gemini"

    @property
    def is_openai_reasoning_model(self) -> bool:
        return self.is_openai and self.model.startswith("gpt-5")

    @property
    def is_gemini_three_model(self) -> bool:
        return self.is_gemini and self.model.startswith("gemini-3")

    @property
    def is_gemini_two_five_model(self) -> bool:
        return self.is_gemini and self.model.startswith("gemini-2.5")

    def validate(self) -> None:
        if self.provider not in {"openai", "gemini"}:
            raise ConfigurationError("RESUME_BUILDER_PROVIDER must be either 'openai' or 'gemini'.")

        if self.is_openai and not self.openai_api_key:
            raise ConfigurationError(
                "Missing OPENAI_API_KEY for provider=openai. Copy .env.example to .env or "
                "export the variable before running the CLI."
            )

        if self.is_gemini and not self.gemini_api_key:
            raise ConfigurationError(
                "Missing GOOGLE_API_KEY or GEMINI_API_KEY for provider=gemini. Copy "
                ".env.example to .env or export one of those variables before running the CLI."
            )

        if self.temperature < 0 or self.temperature > 2:
            raise ConfigurationError("Temperature must be between 0 and 2.")

        if self.reasoning_effort not in {"minimal", "low", "medium", "high", "none"}:
            raise ConfigurationError(
                "RESUME_BUILDER_REASONING_EFFORT must be one of: none, minimal, low, "
                "medium, high."
            )

        if self.gemini_thinking_budget is not None and self.gemini_thinking_budget < -1:
            raise ConfigurationError(
                "RESUME_BUILDER_GEMINI_THINKING_BUDGET must be -1, 0, or a positive integer."
            )


def _parse_bool(value: str) -> bool:
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _parse_int(value: str | None) -> int | None:
    if value is None:
        return None
    return int(value)


def _clean_env_value(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None


def _resolve_provider(provider: Provider | None, gemini_api_key: str | None) -> Provider:
    if provider is not None:
        return provider

    env_provider = _clean_env_value(os.getenv("RESUME_BUILDER_PROVIDER"))
    if env_provider in {"openai", "gemini"}:
        return env_provider

    if gemini_api_key:
        return "gemini"
    return "openai"


def _resolve_model(model: str | None, provider: Provider) -> str:
    if model:
        return model.strip()

    generic_model = _clean_env_value(os.getenv("RESUME_BUILDER_MODEL"))
    if generic_model:
        return generic_model

    if provider == "gemini":
        return _clean_env_value(os.getenv("GEMINI_MODEL")) or "gemini-2.5-flash"

    return _clean_env_value(os.getenv("OPENAI_MODEL")) or "gpt-5-mini"

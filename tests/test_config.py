import pytest

from resume_builder.config import Settings
from resume_builder.exceptions import ConfigurationError


@pytest.fixture(autouse=True)
def clear_provider_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("resume_builder.config.load_dotenv", lambda *args, **kwargs: False)
    for key in (
        "RESUME_BUILDER_PROVIDER",
        "RESUME_BUILDER_MODEL",
        "GOOGLE_API_KEY",
        "GEMINI_API_KEY",
        "OPENAI_API_KEY",
        "OPENAI_MODEL",
        "RESUME_BUILDER_GEMINI_THINKING_BUDGET",
    ):
        monkeypatch.delenv(key, raising=False)


def test_from_env_prefers_gemini_when_google_api_key_present(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("GOOGLE_API_KEY", "gem-key")

    settings = Settings.from_env()

    assert settings.provider == "gemini"
    assert settings.model == "gemini-2.5-flash"
    assert settings.gemini_api_key == "gem-key"


def test_from_env_uses_generic_model_override(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    monkeypatch.setenv("RESUME_BUILDER_MODEL", "gpt-5-mini")

    settings = Settings.from_env(provider="openai")

    assert settings.provider == "openai"
    assert settings.model == "gpt-5-mini"


def test_validate_requires_gemini_key_for_gemini_provider() -> None:
    settings = Settings(provider="gemini", model="gemini-2.5-flash")

    with pytest.raises(ConfigurationError):
        settings.validate()


def test_validate_rejects_invalid_thinking_budget() -> None:
    settings = Settings(
        provider="gemini",
        model="gemini-2.5-flash",
        gemini_api_key="gem-key",
        gemini_thinking_budget=-2,
    )

    with pytest.raises(ConfigurationError):
        settings.validate()

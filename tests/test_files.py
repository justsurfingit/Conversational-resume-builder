import json

from resume_builder.utils.files import read_source_file, slugify


def test_read_source_file_formats_json(tmp_path) -> None:
    payload = {"skills": ["Python", "LangChain"]}
    path = tmp_path / "facts.json"
    path.write_text(json.dumps(payload), encoding="utf-8")

    loaded = read_source_file(path)

    assert loaded is not None
    assert '"skills"' in loaded
    assert "LangChain" in loaded


def test_read_source_file_formats_yaml(tmp_path) -> None:
    path = tmp_path / "facts.yaml"
    path.write_text("skills:\n  - Python\n  - OpenAI API\n", encoding="utf-8")

    loaded = read_source_file(path)

    assert loaded is not None
    assert "skills:" in loaded
    assert "OpenAI API" in loaded


def test_slugify_normalizes_strings() -> None:
    assert slugify("Anjali Sharma / GenAI") == "anjali-sharma-genai"


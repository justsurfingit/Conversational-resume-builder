from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path

import yaml
from pydantic import BaseModel

from resume_builder.schemas import BuildArtifacts, CandidateProfile


def read_source_file(path: Path | None) -> str | None:
    if path is None:
        return None

    content = path.read_text(encoding="utf-8").strip()
    if not content:
        return None

    suffix = path.suffix.lower()
    if suffix == ".json":
        return json.dumps(json.loads(content), indent=2, ensure_ascii=False)
    if suffix in {".yaml", ".yml"}:
        return yaml.safe_dump(yaml.safe_load(content), sort_keys=False).strip()
    return content


def resolve_candidate_prompt(prompt: str | None, prompt_file: Path | None) -> str:
    if prompt and prompt.strip():
        return prompt.strip()
    if prompt_file is not None:
        file_prompt = read_source_file(prompt_file)
        if file_prompt:
            return file_prompt

    interactive_prompt = input("Describe the candidate and target role: ").strip()
    if not interactive_prompt:
        raise ValueError("A candidate prompt is required.")
    return interactive_prompt


def ensure_directory(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    return path


def slugify(value: str) -> str:
    lowered = value.lower().strip()
    slug = re.sub(r"[^a-z0-9]+", "-", lowered)
    return slug.strip("-") or "resume-run"


def build_run_directory(output_root: Path, request_id: str, profile: CandidateProfile) -> Path:
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    identity = profile.contact.full_name or profile.target_role or "candidate"
    return ensure_directory(output_root / f"{timestamp}-{slugify(identity)}-{request_id[:6]}")


def write_text(path: Path, content: str) -> None:
    ensure_directory(path.parent)
    path.write_text(content, encoding="utf-8")


def write_json(path: Path, payload: BaseModel | dict[str, object]) -> None:
    ensure_directory(path.parent)
    if isinstance(payload, BaseModel):
        path.write_text(payload.model_dump_json(indent=2), encoding="utf-8")
        return
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


def write_build_outputs(
    run_dir: Path,
    artifacts: BuildArtifacts,
    *,
    resume_markdown: str,
    audit_markdown: str,
    save_intermediates: bool,
) -> None:
    write_text(run_dir / "resume.md", resume_markdown)
    write_text(run_dir / "audit.md", audit_markdown)
    write_json(run_dir / "resume.json", artifacts.resume_draft)
    write_json(run_dir / "audit.json", artifacts.audit_report)
    write_json(run_dir / "run_manifest.json", artifacts)

    if save_intermediates:
        write_json(run_dir / "candidate_profile.json", artifacts.candidate_profile)
        write_json(run_dir / "keyword_plan.json", artifacts.keyword_plan)


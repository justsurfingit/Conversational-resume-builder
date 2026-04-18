from __future__ import annotations

import argparse
import logging
from pathlib import Path
from statistics import mean

from resume_builder.config import Settings
from resume_builder.exceptions import ResumeBuilderError
from resume_builder.renderers.markdown import render_audit_markdown, render_resume_markdown
from resume_builder.schemas import BuildRequest
from resume_builder.services.pipeline import LangChainResumeBuilder
from resume_builder.utils.files import (
    build_run_directory,
    ensure_directory,
    read_source_file,
    resolve_candidate_prompt,
    write_build_outputs,
    write_json,
)
from resume_builder.utils.logging import configure_logging

logger = logging.getLogger(__name__)


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    configure_logging(args.verbose)

    try:
        return args.handler(args)
    except (ResumeBuilderError, ValueError) as exc:
        logger.error("%s", exc)
        return 1


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="resume-builder",
        description="Generate ATS-optimized resumes from conversational prompts.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    build_parser = subparsers.add_parser("build", help="Generate a resume package.")
    _add_shared_runtime_arguments(build_parser)
    build_parser.add_argument(
        "--save-intermediates",
        action="store_true",
        help="Write profile and keyword artifacts.",
    )
    build_parser.set_defaults(handler=_handle_build)

    benchmark_parser = subparsers.add_parser(
        "benchmark",
        help="Run repeated generations and aggregate latency.",
    )
    _add_shared_runtime_arguments(benchmark_parser)
    benchmark_parser.add_argument(
        "--iterations",
        type=int,
        default=3,
        help="Number of build runs.",
    )
    benchmark_parser.set_defaults(handler=_handle_benchmark)
    return parser


def _add_shared_runtime_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--provider",
        choices=["openai", "gemini"],
        help="LLM provider to use. Defaults from env or inferred from configured API keys.",
    )
    parser.add_argument("--prompt", help="Inline candidate prompt.")
    parser.add_argument("--prompt-file", type=Path, help="Path to a prompt text file.")
    parser.add_argument("--facts-file", type=Path, help="Optional YAML/JSON/TXT evidence file.")
    parser.add_argument("--job-file", type=Path, help="Optional target job description file.")
    parser.add_argument("--resume-file", type=Path, help="Optional existing resume file.")
    parser.add_argument("--model", help="Override the selected provider model.")
    parser.add_argument("--temperature", type=float, help="Override model temperature.")
    parser.add_argument(
        "--reasoning-effort",
        help="Override reasoning effort when supported by the selected model.",
    )
    parser.add_argument(
        "--use-responses-api",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="OpenAI only: force LangChain ChatOpenAI to use the Responses API.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Base directory for generated artifacts.",
    )
    parser.add_argument("--verbose", action="store_true", help="Enable debug logging.")


def _handle_build(args: argparse.Namespace) -> int:
    request = _build_request_from_args(args)
    settings = Settings.from_env(
        provider=args.provider,
        model=args.model,
        temperature=args.temperature,
        output_dir=args.output_dir,
        reasoning_effort=args.reasoning_effort,
        use_responses_api=args.use_responses_api,
    )
    service = LangChainResumeBuilder(settings)
    artifacts = service.build(request)

    run_dir = build_run_directory(
        settings.output_dir,
        artifacts.request_id,
        artifacts.candidate_profile,
    )
    ensure_directory(run_dir)
    resume_markdown = render_resume_markdown(artifacts.candidate_profile, artifacts.resume_draft)
    audit_markdown = render_audit_markdown(artifacts.audit_report)
    write_build_outputs(
        run_dir,
        artifacts,
        resume_markdown=resume_markdown,
        audit_markdown=audit_markdown,
        save_intermediates=args.save_intermediates,
    )

    print(f"Artifacts written to: {run_dir}")
    print(f"Provider/model: {settings.provider} / {settings.model}")
    print(f"Resume markdown: {run_dir / 'resume.md'}")
    print(f"Audit score: {artifacts.audit_report.defensibility_score}/100")
    print(f"Total latency: {artifacts.metrics.total_latency_seconds:.2f}s")
    print(f"Total tokens: {artifacts.metrics.total_tokens}")
    return 0


def _handle_benchmark(args: argparse.Namespace) -> int:
    request = _build_request_from_args(args)
    settings = Settings.from_env(
        provider=args.provider,
        model=args.model,
        temperature=args.temperature,
        output_dir=args.output_dir,
        reasoning_effort=args.reasoning_effort,
        use_responses_api=args.use_responses_api,
    )
    service = LangChainResumeBuilder(settings)
    output_dir = ensure_directory(settings.output_dir / "benchmarks")

    runs = []
    for iteration in range(args.iterations):
        logger.info("Benchmark iteration %s/%s", iteration + 1, args.iterations)
        artifacts = service.build(request)
        runs.append(
            {
                "iteration": iteration + 1,
                "request_id": artifacts.request_id,
                "defensibility_score": artifacts.audit_report.defensibility_score,
                "latency_seconds": artifacts.metrics.total_latency_seconds,
                "total_tokens": artifacts.metrics.total_tokens,
                "stage_metrics": artifacts.metrics.model_dump(mode="json")["stages"],
            }
        )

    summary = {
        "provider": settings.provider,
        "model": settings.model,
        "iterations": args.iterations,
        "average_latency_seconds": round(mean(run["latency_seconds"] for run in runs), 3),
        "average_total_tokens": round(mean(run["total_tokens"] for run in runs), 2),
        "average_defensibility_score": round(
            mean(run["defensibility_score"] for run in runs),
            2,
        ),
        "runs": runs,
    }
    benchmark_path = output_dir / "benchmark-summary.json"
    write_json(benchmark_path, summary)
    print(f"Benchmark written to: {benchmark_path}")
    return 0


def _build_request_from_args(args: argparse.Namespace) -> BuildRequest:
    return BuildRequest(
        candidate_prompt=resolve_candidate_prompt(args.prompt, args.prompt_file),
        job_description=read_source_file(args.job_file),
        facts_blob=read_source_file(args.facts_file),
        current_resume=read_source_file(args.resume_file),
    )

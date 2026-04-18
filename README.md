# Conversational Resume Builder

An industry-style Python CLI that converts free-form candidate prompts into ATS-optimized resumes using LangChain with Gemini or OpenAI structured outputs.

## What it does

- Turns a plain-language candidate brief into a structured profile.
- Extracts ATS keywords from a target job description.
- Generates a polished, truthful resume draft.
- Audits the draft for unsupported claims, redundancy, formatting issues, and keyword gaps.
- Writes a full artifact package: markdown resume, JSON payloads, audit report, and run manifest.

## Architecture

The pipeline is intentionally modular:

1. `extract_profile`: converts user input into a factual candidate profile.
2. `keyword_alignment`: builds a keyword plan from the job description and profile.
3. `resume_drafting`: creates the final resume draft with consistent section formatting.
4. `resume_audit`: scores defensibility and flags quality risks.

The model-provider boundary is isolated in [`src/resume_builder/services/pipeline.py`](src/resume_builder/services/pipeline.py), which keeps the rest of the code testable without live API calls.

For a client-facing walkthrough of the full runtime path, see [docs/workflow.md](docs/workflow.md).

## Stack

- Python 3.10+
- LangChain `ChatGoogleGenerativeAI` via `langchain-google-genai`
- LangChain `ChatOpenAI` via `langchain-openai`
- Structured outputs with `with_structured_output(..., method="json_schema")`
- Pydantic for contract validation
- PyYAML for structured evidence files
- Pytest, Ruff, and MyPy for project hygiene

## Quickstart

### 1. Install dependencies

```powershell
uv venv
.venv\Scripts\activate
uv pip install -e ".[dev]"
```

### 2. Configure environment

Copy `.env.example` to `.env` or set environment variables directly.

Gemini:

```powershell
$env:RESUME_BUILDER_PROVIDER="gemini"
$env:GOOGLE_API_KEY="your-gemini-api-key"
$env:RESUME_BUILDER_MODEL="gemini-2.5-flash"
```

OpenAI:

```powershell
$env:RESUME_BUILDER_PROVIDER="openai"
$env:OPENAI_API_KEY="sk-..."
$env:RESUME_BUILDER_MODEL="gpt-5-mini"
```

### 3. Generate a resume

```powershell
resume-builder build `
  --prompt-file examples\candidate_prompt.txt `
  --facts-file examples\facts.yaml `
  --job-file examples\job_description.txt `
  --save-intermediates
```

Artifacts are written to `outputs/<timestamp>-<candidate>-<id>/`.

## CLI

### Build

```powershell
resume-builder build `
  --provider gemini `
  --prompt "Turn my background into a resume for applied AI roles."
```

Useful flags:

- `--provider`: choose `gemini` or `openai`.
- `--facts-file`: YAML, JSON, or text evidence blob.
- `--job-file`: target job description for ATS alignment.
- `--resume-file`: existing resume to refactor.
- `--model`: override the selected provider model.
- `--use-responses-api` / `--no-use-responses-api`: OpenAI only, toggle LangChain's Responses API mode.
- `--save-intermediates`: persist profile and keyword plan JSON.

### Benchmark

```powershell
resume-builder benchmark `
  --provider gemini `
  --prompt-file examples\candidate_prompt.txt `
  --facts-file examples\facts.yaml `
  --job-file examples\job_description.txt `
  --iterations 3
```

This writes `outputs/benchmarks/benchmark-summary.json` with per-run latency, token usage, and audit scores.

## Output package

Each build writes:

- `resume.md`: human-readable resume
- `resume.json`: structured final draft
- `audit.md`: readable QA report
- `audit.json`: machine-readable audit data
- `run_manifest.json`: full build inputs and outputs
- `candidate_profile.json`: optional intermediate
- `keyword_plan.json`: optional intermediate

## Project layout

```text
src/resume_builder/
  cli.py
  config.py
  schemas.py
  prompts/templates.py
  services/pipeline.py
  renderers/
  utils/
examples/
tests/
docs/
scripts/
```

## Why the defaults look like this

- If Gemini credentials are present, the app can infer `provider=gemini`; otherwise it defaults to `openai`.
- The default Gemini model is `gemini-2.5-flash`, which Google documents as its price-performance option for low-latency, high-volume tasks.
- The default OpenAI model remains `gpt-5-mini`.
- The pipeline uses LangChain's current `ChatGoogleGenerativeAI` and `ChatOpenAI` integration packages.
- Structured outputs use `method="json_schema"` so the pipeline works with typed response contracts instead of ad-hoc JSON parsing.

Relevant docs:

- Google Gemini API keys: https://ai.google.dev/tutorials/setup
- Google Gemini models: https://ai.google.dev/models/gemini
- LangChain ChatGoogleGenerativeAI: https://docs.langchain.com/oss/python/integrations/chat/google_generative_ai
- OpenAI models: https://platform.openai.com/docs/models
- GPT-5 mini: https://platform.openai.com/docs/models/gpt-5-mini
- LangChain ChatOpenAI: https://docs.langchain.com/oss/python/integrations/chat/openai

## Development

```powershell
ruff check .
python -m compileall src tests scripts
pytest
```

## Notes

- The pipeline is designed to stay truthful. If a metric or tool is not present in the source material, the prompts instruct the model to leave it out and surface the gap instead.
- If your org standardizes on a different model, pass `--model` or set `RESUME_BUILDER_MODEL`.

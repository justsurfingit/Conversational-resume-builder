# Workflow Guide

This file explains what the project does at runtime, how data moves through the system, how to run it, and where a client or reviewer should look first when exploring the codebase.

## Who this is for

This guide is meant for:

- clients reviewing the project for quality and clarity
- developers onboarding into the codebase
- reviewers trying to understand how the prompt pipeline is structured

## What the application does

The application takes a candidate description and optional supporting material, then produces a complete resume artifact package.

The package includes:

- a polished resume in markdown
- a structured JSON version of the resume
- an audit report that checks defensibility and ATS quality
- a run manifest containing the full structured pipeline output

## High-level flow

```text
.env / CLI flags / input files
        |
        v
Settings + BuildRequest
        |
        v
LangChainResumeBuilder.build()
        |
        +--> Stage 1: extract_profile   -> CandidateProfile
        +--> Stage 2: keyword_alignment -> KeywordPlan
        +--> Stage 3: resume_drafting   -> ResumeDraft
        +--> Stage 4: resume_audit      -> AuditReport
        |
        v
BuildArtifacts + BuildMetrics
        |
        v
Markdown renderers + JSON writers
        |
        v
outputs/<timestamp>-<candidate>-<id>/
```

## The main files to read first

If a client wants to understand the project quickly, this is the best order:

1. [README.md](../README.md)
2. [docs/architecture.md](./architecture.md)
3. [src/resume_builder/cli.py](../src/resume_builder/cli.py)
4. [src/resume_builder/config.py](../src/resume_builder/config.py)
5. [src/resume_builder/services/pipeline.py](../src/resume_builder/services/pipeline.py)
6. [src/resume_builder/schemas.py](../src/resume_builder/schemas.py)
7. [src/resume_builder/prompts/templates.py](../src/resume_builder/prompts/templates.py)
8. [src/resume_builder/utils/files.py](../src/resume_builder/utils/files.py)
9. [src/resume_builder/renderers/markdown.py](../src/resume_builder/renderers/markdown.py)

## Step-by-step runtime flow

### 1. The user starts the CLI

The entrypoint is:

- [src/resume_builder/cli.py](../src/resume_builder/cli.py)

The project exposes the `resume-builder` command through `pyproject.toml`.

There are two subcommands:

- `build`: run one full resume generation pipeline
- `benchmark`: run the same pipeline repeatedly and summarize latency, tokens, and scores

### 2. Configuration is loaded

Configuration is handled in:

- [src/resume_builder/config.py](../src/resume_builder/config.py)

`Settings.from_env()` does the following:

1. Loads `.env` via `python-dotenv`
2. Resolves the provider
3. Resolves the model
4. Loads provider-specific credentials
5. Loads runtime options such as temperature, output directory, and reasoning controls

Important settings:

- `RESUME_BUILDER_PROVIDER`
- `RESUME_BUILDER_MODEL`
- `GOOGLE_API_KEY` or `GEMINI_API_KEY`
- `OPENAI_API_KEY`
- `RESUME_BUILDER_TEMPERATURE`
- `RESUME_BUILDER_USE_RESPONSES_API`
- `RESUME_BUILDER_REASONING_EFFORT`
- `RESUME_BUILDER_GEMINI_THINKING_BUDGET`
- `RESUME_BUILDER_OUTPUT_DIR`

Provider logic:

- if Gemini credentials are present, the app can infer `gemini`
- otherwise it defaults to `openai`
- the CLI `--provider` flag can override the environment

### 3. Input files are normalized

Input loading happens in:

- [src/resume_builder/utils/files.py](../src/resume_builder/utils/files.py)

The CLI accepts:

- `--prompt` or `--prompt-file`
- `--facts-file`
- `--job-file`
- `--resume-file`

The file loader normalizes input before it reaches the model:

- `.json` files are re-serialized into pretty JSON text
- `.yaml` / `.yml` files are loaded and dumped back as normalized YAML text
- text files are passed through as raw text

This is important because the model receives clean, stable text instead of arbitrary file formatting.

### 4. The request object is created

The CLI assembles a typed `BuildRequest`:

- [src/resume_builder/schemas.py](../src/resume_builder/schemas.py)

`BuildRequest` contains:

- `candidate_prompt`
- `job_description`
- `facts_blob`
- `current_resume`
- `request_id`

At this point, the app has not generated anything yet. It has only converted user input into a validated request contract.

### 5. The pipeline service starts

Execution moves into:

- [src/resume_builder/services/pipeline.py](../src/resume_builder/services/pipeline.py)

`LangChainResumeBuilder.build()` is the main orchestration method.

It:

1. validates runtime settings
2. generates a request id if one is missing
3. runs four model-backed stages in sequence
4. collects per-stage metrics
5. returns a `BuildArtifacts` object

## Detailed stage flow

### Stage 1: `extract_profile`

Inputs:

- candidate prompt
- optional facts blob
- optional current resume

Prompt source:

- [src/resume_builder/prompts/templates.py](../src/resume_builder/prompts/templates.py)

Output schema:

- `CandidateProfile`

Purpose:

- convert loose narrative into a factual candidate representation
- extract contact info, experience, projects, education, skills, and missing information
- avoid hallucinating unsupported details

Why it exists:

- later stages should not reason from raw user prose directly
- they reason from structured facts instead

### Stage 2: `keyword_alignment`

Inputs:

- `CandidateProfile`
- optional job description

Output schema:

- `KeywordPlan`

Purpose:

- determine target title, likely industry, seniority, high-priority ATS terms, secondary keywords, action verbs, tone guidance, and unsupported keyword gaps

Why it exists:

- it separates ATS strategy from resume writing
- the project can evolve keyword logic without rewriting resume generation

### Stage 3: `resume_drafting`

Inputs:

- `CandidateProfile`
- `KeywordPlan`

Output schema:

- `ResumeDraft`

Purpose:

- write the actual polished resume in a structured format
- generate summary text, experience bullets, project bullets, education, skills, and certifications

Important design detail:

- bullets carry both final text and supporting evidence fields
- this makes the downstream audit more grounded

### Stage 4: `resume_audit`

Inputs:

- `CandidateProfile`
- `KeywordPlan`
- `ResumeDraft`

Output schema:

- `AuditReport`

Purpose:

- score the draft for defensibility and ATS readiness
- identify unsupported claims
- flag generic or redundant bullets
- highlight missing keywords
- list formatting issues and recommendations

Why it exists:

- the pipeline does not stop at generation
- it also produces a review artifact that explains quality risks

## Data contracts passed between stages

All major runtime objects are typed Pydantic models defined in:

- [src/resume_builder/schemas.py](../src/resume_builder/schemas.py)

The main contracts are:

- `BuildRequest`
- `CandidateProfile`
- `KeywordPlan`
- `ResumeDraft`
- `AuditReport`
- `BuildMetrics`
- `BuildArtifacts`

This matters because:

- every stage emits a validated structure
- downstream logic reads typed fields instead of scraping free-form text
- artifacts are stable for rendering, testing, and future automation

## How the provider layer works

The provider switch is isolated inside:

- [src/resume_builder/services/pipeline.py](../src/resume_builder/services/pipeline.py)

The flow is:

1. `Settings` decides whether the provider is `gemini` or `openai`
2. the pipeline builds the correct LangChain chat model
3. the rest of the system stays unchanged

OpenAI path:

- uses `ChatOpenAI`
- can enable `use_responses_api`
- passes GPT-5 reasoning settings when relevant

Gemini path:

- uses `ChatGoogleGenerativeAI`
- can use `thinking_budget` for Gemini 2.5 models
- can use reasoning-related controls for supported Gemini models

This design keeps the business logic provider-agnostic.

## How structured output is enforced

Each stage uses LangChain structured output against a concrete schema.

Conceptually:

```text
prompt template
  -> chat model
  -> with_structured_output(schema, method="json_schema", include_raw=True)
  -> parsed object + raw message + parsing state
```

If parsing fails:

- the stage raises a `PipelineError`
- the build exits with a non-zero status

This is one of the most important quality controls in the project.

## How metrics are collected

Per-stage metrics are stored in:

- `StageMetrics`

Aggregate metrics are stored in:

- `BuildMetrics`

The pipeline tries to capture:

- stage latency
- input tokens
- output tokens
- total tokens
- cache read tokens

These metrics are attached to the final run output and also used in benchmark mode.

## How outputs are rendered and saved

After `BuildArtifacts` is returned, the CLI does not write model output directly.

Instead it:

1. creates a run directory
2. renders markdown artifacts
3. writes JSON artifacts

Relevant files:

- [src/resume_builder/renderers/markdown.py](../src/resume_builder/renderers/markdown.py)
- [src/resume_builder/utils/files.py](../src/resume_builder/utils/files.py)

The run directory name is based on:

- current timestamp
- candidate name or target role
- first 6 characters of the request id

Example:

```text
outputs/20260418-122236-anjali-sharma-c0ac22/
```

## What each output file means

### `resume.md`

Human-readable markdown resume.

### `resume.json`

Machine-readable `ResumeDraft`.

Useful for:

- frontends
- templating layers
- future PDF or DOCX generation

### `audit.md`

Readable QA summary for a recruiter, reviewer, or hiring manager.

### `audit.json`

Machine-readable `AuditReport`.

Useful for:

- dashboards
- evaluation pipelines
- regression testing

### `run_manifest.json`

The full `BuildArtifacts` object.

This is the most complete record of a run because it contains:

- the original request
- all intermediate structured outputs
- the final draft
- the audit
- the metrics

### `candidate_profile.json`

Optional intermediate written only when `--save-intermediates` is enabled.

### `keyword_plan.json`

Optional intermediate written only when `--save-intermediates` is enabled.

## How to run the project

### Option 1: use the sample files

From the project root:

```powershell
.\.venv\Scripts\Activate.ps1
resume-builder build `
  --provider gemini `
  --prompt-file examples\candidate_prompt.txt `
  --facts-file examples\facts.yaml `
  --job-file examples\job_description.txt `
  --save-intermediates
```

### Option 2: use your own prompt only

```powershell
.\.venv\Scripts\Activate.ps1
resume-builder build `
  --provider gemini `
  --prompt "Build a one-page resume for an applied AI engineer with strong Python and LLM tooling experience."
```

### Option 3: benchmark the pipeline

```powershell
.\.venv\Scripts\Activate.ps1
resume-builder benchmark `
  --provider gemini `
  --prompt-file examples\candidate_prompt.txt `
  --facts-file examples\facts.yaml `
  --job-file examples\job_description.txt `
  --iterations 3
```

## Minimal `.env` for Gemini

```env
RESUME_BUILDER_PROVIDER=gemini
RESUME_BUILDER_MODEL=gemini-2.5-flash
GOOGLE_API_KEY=your_api_key
RESUME_BUILDER_GEMINI_THINKING_BUDGET=256
RESUME_BUILDER_TEMPERATURE=0.2
RESUME_BUILDER_OUTPUT_DIR=outputs
```

## Minimal `.env` for OpenAI

```env
RESUME_BUILDER_PROVIDER=openai
RESUME_BUILDER_MODEL=gpt-5-mini
OPENAI_API_KEY=your_api_key
RESUME_BUILDER_USE_RESPONSES_API=true
RESUME_BUILDER_REASONING_EFFORT=low
RESUME_BUILDER_TEMPERATURE=0.2
RESUME_BUILDER_OUTPUT_DIR=outputs
```

## How a client can explore a completed run

If a client opens an output folder, the best order is:

1. `resume.md` to see the user-facing result
2. `audit.md` to see quality assessment
3. `run_manifest.json` to inspect full internal state
4. `candidate_profile.json` and `keyword_plan.json` if intermediates were saved

This makes it easy to understand:

- what input facts were extracted
- what ATS strategy was generated
- what final resume was written
- what quality concerns the audit found

## Why the architecture is modular

The project deliberately separates:

- input loading
- runtime configuration
- schema contracts
- prompt templates
- provider integration
- rendering
- output writing

Benefits:

- easier debugging
- easier provider swaps
- easier test coverage
- cleaner future extension to web apps or document exporters

## Extension points for future work

A client evaluating roadmap potential should look here first:

- add a DOCX or PDF renderer beside markdown
- add resume themes or templates
- add a web UI on top of the same `BuildRequest -> BuildArtifacts` pipeline
- add provider comparison benchmarking
- add evaluation datasets for regression testing
- add retrieval over prior resumes or company-specific templates

## Quick mental model

The easiest way to understand the codebase is this:

```text
raw user input
-> normalized text inputs
-> validated request object
-> structured fact extraction
-> ATS keyword planning
-> structured resume drafting
-> structured audit
-> markdown/json artifacts
```

That is the core system.

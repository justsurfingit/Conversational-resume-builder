# Architecture

## Goal

Convert a conversational candidate brief into a resume artifact package that is:

- ATS-aware
- consistent in structure
- measurable in latency and token usage
- reviewable for factual defensibility

## Pipeline stages

### 1. Profile extraction

Input:

- candidate prompt
- optional facts blob
- optional current resume

Output:

- `CandidateProfile`

This stage converts loose candidate narrative into structured facts. It is intentionally conservative and lists missing information instead of inventing it.

### 2. Keyword alignment

Input:

- `CandidateProfile`
- optional job description

Output:

- `KeywordPlan`

This stage derives high-priority ATS keywords, secondary terms, action verbs, tone guidance, and truthfulness gaps.

### 3. Resume drafting

Input:

- `CandidateProfile`
- `KeywordPlan`

Output:

- `ResumeDraft`

This is the polished resume representation used by the markdown and JSON renderers.

### 4. Resume audit

Input:

- `CandidateProfile`
- `KeywordPlan`
- `ResumeDraft`

Output:

- `AuditReport`

The audit provides a defensibility score plus concrete findings such as unsupported claims, redundant bullets, missing keywords, and formatting issues.

## Why structured outputs

The project uses typed schemas rather than free-form text parsing for three reasons:

1. Prompt chains stay composable because every stage emits a validated contract.
2. Downstream renderers and tests operate on stable objects.
3. Audit and benchmarking data remain machine-readable.

## Runtime boundary

The LangChain provider integration is isolated to one service module:

- [`src/resume_builder/services/pipeline.py`](../src/resume_builder/services/pipeline.py)

That keeps renderers, config, schema logic, and file handling independent from network execution.

## Artifact strategy

Each run persists both human-facing and machine-facing outputs:

- markdown for direct inspection
- JSON for evaluation and downstream automation
- run manifests for reproducibility

## Extension points

- Add DOCX or PDF renderers under `renderers/`.
- Add a retrieval layer for company resume templates.
- Add evaluation datasets and model comparison harnesses under `scripts/` or `tests/`.
- Add a web UI while preserving the same pipeline contracts.

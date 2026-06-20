# DDR AI Builder

A **deterministic AI evidence-fusion system** that converts a building
**Inspection Report PDF** and a **Thermal Imaging Report PDF** into a
client-ready **Detailed Damage Report (DDR)** with images embedded by area.

It is intentionally **not** a single-prompt "PDF → LLM → Report" pipeline. All
extraction, image handling, normalization, deduplication, conflict detection and
missing-data detection are performed **deterministically in code**. The LLM is
used **only** for reasoning/summarization over the fused evidence and is
constrained to emit **schema-validated JSON**.

## Why this design

| Problem with naive pipelines | How this system addresses it |
|------------------------------|------------------------------|
| Hallucinated facts           | LLM reasons only over extracted evidence; missing data is marked `Not Available`, never invented |
| Duplicate observations       | Deterministic deduplication per area before reasoning |
| Hidden conflicts             | Conflict detector surfaces inspection vs thermal disagreements explicitly |
| Wrong images in report       | Images are extracted with provenance and re-attached from the evidence model, not by the LLM |
| Fragile to new formats       | Controlled vocabularies + code-based extraction generalize beyond the sample |

## Architecture

```
Upload PDFs
   │
   ▼
Extract text + images (PyMuPDF, OCR fallback)
   │
   ▼
Analyze (inspection / thermal) -> normalized findings
   │
   ▼
Fuse -> Canonical room-centric model
   (deduplicate · map images · detect conflicts · flag missing data)
   │
   ▼
LLM reasoning (STRICT JSON, schema-validated, retried)
   │
   ▼
Render HTML / PDF / DOCX with images embedded by area
```

## Project layout

```
app/
  main.py            FastAPI entrypoint
  config.py          Settings facade
  dependencies.py    DI providers
  api/               routes, schemas, exception handlers
  pipeline/          orchestrator, workflow, state
  extraction/        pdf_parser, image_extractor, text_extractor, ocr, metadata
  analyzers/         inspection, thermal, temperature, observations
  fusion/            deduplicator, conflict_detector, area_mapper, image_mapper, merger
  llm/               client (OpenAI + Mock), prompts, structured_output, validators, retry, reasoner
  models/            area, observation, thermal, evidence, ddr (Pydantic)
  report/            generator, html/pdf/docx renderers, templates/
  services/          storage, cache, logger
  utils/             file_utils, image_utils, hashing, constants
  core/              settings, exceptions, security
prompts/             Versioned prompt templates
schemas/             JSON schemas for structured output validation
data/                Uploads, extracted artifacts, generated reports
tests/               Parser, merger, conflict, mapping, end-to-end tests
scripts/             run_pipeline, validate_output, benchmark
docker/              Dockerfile, docker-compose.yml
```

## Quick start

### 1. Install

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
```

> **Optional system dependencies**
> - **Tesseract OCR** (for scanned/image-only pages). Set `TESSERACT_CMD` in `.env`.
> - **Playwright Chromium** (for PDF output). After installing Python packages, run
>   `python -m playwright install chromium` once. If unavailable, the system still
>   produces HTML and degrades gracefully.

### 2. Configure

```bash
cp .env.example .env   # then edit values
```

The LLM layer is built on **LangChain** and supports two switchable providers:

| Provider | `LLM_PROVIDER` | Library | Default model |
|----------|----------------|---------|---------------|
| OpenAI (GPT) | `openai` | `langchain-openai` | `gpt-4o` |
| Anthropic (Claude) | `anthropic` | `langchain-anthropic` | `claude-sonnet-4-20250514` |

Set the matching key (`OPENAI_API_KEY` or `ANTHROPIC_API_KEY`) and switch
providers any time via `LLM_PROVIDER` — no code changes required. Override the
model with `LLM_MODEL`.

### 3. Run the API

```bash
uvicorn app.main:app --reload
```

- Docs: <http://localhost:8000/docs>
- Health: <http://localhost:8000/api/v1/health>

Generate a report:

```bash
curl -X POST "http://localhost:8000/api/v1/generate?formats=html,pdf" \
  -F "inspection_report=@/path/to/inspection.pdf" \
  -F "thermal_report=@/path/to/thermal.pdf"
```

Then download with the returned `download_urls`, e.g.
`GET /api/v1/reports/{job_id}/pdf`.

### 4. Run from the CLI

```bash
python scripts/run_pipeline.py inspection.pdf thermal.pdf --formats html,pdf
```

## DDR sections

The generated report contains exactly:

1. **Property Issue Summary**
2. **Area-wise Observations** (Hall, Bedroom, Master Bedroom, Kitchen, Common
   Bathroom, Parking Area) — each with **Probable Root Cause**, **Severity
   Assessment with reasoning**, **Recommended Actions**, conflicts, and embedded
   inspection + thermal images
3. **Additional Notes**
4. **Missing or Unclear Information** (explicit `Not Available` markers)

## Testing

```bash
pytest -q
```

The suite uses synthetic PDFs generated in-memory (PyMuPDF) and an offline LLM
test double (`tests/fakes.py::FakeDDRClient`), so it runs fully deterministically
with no network access or API keys.

## Docker

```bash
docker compose -f docker/docker-compose.yml up --build
```

The image bundles Tesseract and installs Playwright Chromium for PDF rendering.

## Production notes

- **Schema-first outputs** — every LLM response is JSON-schema + Pydantic
  validated before rendering; malformed responses are retried.
- **Evidence traceability** — page numbers, image ids and source documents are
  retained throughout and persisted as intermediate JSON.
- **Deterministic preprocessing** — extraction/normalization/fusion never call
  the LLM, keeping results reproducible.
- **Pluggable LLM provider** — built on LangChain; switch between OpenAI (GPT)
  and Anthropic (Claude) via `LLM_PROVIDER` without touching business logic.
- **Observability** — per-stage timing and structured logging (Loguru).

# Technical Specification

Companion to `PRD.md`. Covers tech stack, architecture, database schema, APIs/integrations, repository structure, and the testing/deployment strategy for the HumanTouch demo prototype.

## Assumptions & Open Decisions

Flagging these rather than deciding silently — confirm or correct before backend work depends on them:

- **Single-user demo**, no authentication/accounts. The prototype is walked through, not multi-tenant.
- **Local filesystem storage** for uploaded drafts/revisions — no cloud storage service.
- **SQLite** is sufficient — no concurrent multi-user load to design for.
- **Designer matching** is a simple local scoring algorithm (keyword/tag overlap) — not ML-based.
- **Gemini Flash (free tier)** is the LLM for brief-text generation. This is a different vendor than Claude/Anthropic — flagging in case that matters for the project's constraints.
- **AI-slop detection starts with Tier 1 only** (a pretrained Hugging Face classifier, run locally), per direction to use the pretrained HF detector first. Tier 2 (custom-trained classifier) and Tier 3 (heuristic signals) are future enhancements, not MVP.
- **Frontend is on hold** pending wireframes from the project owner — nothing below should be read as locking in a specific UI.
- **No dedicated designer-side screen assumed yet** — see the open question in `AGENTS.md`.

## Tech Stack

| Layer | Choice | Why |
|---|---|---|
| Frontend | React + Vite + TypeScript, Tailwind CSS | Free, fast dev loop, no hosting required for a local demo — **on hold pending wireframes** |
| Backend | Python + FastAPI | Best free ecosystem for the image analysis needed (Pillow, OpenCV, pytesseract, transformers) |
| Database | SQLite via SQLAlchemy | Zero-config, file-based, no hosting cost |
| QC Engine (aspect 1) | Pillow, OpenCV, pytesseract | Free, local, deterministic checks — no AI model needed |
| AI-Slop Detector (aspect 2) | Pretrained Hugging Face classifier (Tier 1), run locally via `transformers` | Free, no API calls; e.g. `Organika/sdxl-detector` or `umm-maybe/AI-image-detector` |
| Brief-text LLM | Google Gemini Flash (free tier) | Free API key, generous quota; only 1 call per draft, cacheable |
| Hosting | None for the demo — run locally | $0. Free-tier hosting (Render/Vercel) only if a shareable link is needed later |

## Architecture

```
┌─────────────┐      REST (JSON)      ┌─────────────────────────────────────┐
│  React SPA  │ ───────────────────── │           FastAPI backend            │
│ (ON HOLD —  │                       │                                       │
│  pending    │                       │  STAGE: upload → diagnose → match     │
│  wireframes)│                       │  ┌─────────────────────────────────┐ │
└─────────────┘                       │  │ (1) QC Engine  — no API          │ │
                                       │  │ Pillow / OpenCV / pytesseract    │ │
                                       │  │ • legibility @ size (OCR)        │ │
                                       │  │ • resolution / DPI               │ │
                                       │  │ • color mode (RGB/CMYK)          │ │
                                       │  │ • contrast (WCAG)                │ │
                                       │  │ • bleed/margin                   │ │
                                       │  └──────────────┬───────────────────┘ │
                                       │                 │ flags               │
                                       │  ┌──────────────▼───────────────────┐ │
                                       │  │ Brief writer — 1 LLM call         │─┼──→ Gemini Flash (free tier)
                                       │  └──────────────┬───────────────────┘ │
                                       │                 │                     │
                                       │  ┌──────────────▼───────────────────┐ │
                                       │  │ Matcher — no API                 │ │
                                       │  │ local scoring vs. mock designers │ │
                                       │  └───────────────────────────────────┘ │
                                       │                                       │
                                       │  STAGE: designer revises → check      │
                                       │  ┌───────────────────────────────────┐ │
                                       │  │ (2) AI-Slop Detector — no API     │ │
                                       │  │ Tier 1 (MVP): pretrained HF        │ │
                                       │  │ classifier, local inference        │ │
                                       │  │                                   │ │
                                       │  │ Tier 2/3 (future): custom CLIP     │ │
                                       │  │ classifier + OCR/symmetry/FFT      │ │
                                       │  │ heuristics, ensembled with Tier 1  │ │
                                       │  └───────────────────────────────────┘ │
                                       └──────────────────┬────────────────────┘
                                                           │
                                                     ┌─────▼─────┐
                                                     │  SQLite   │
                                                     └───────────┘
                                              (uploaded/revision files on local disk)
```

## Database Schema

```sql
drafts(
  id INTEGER PRIMARY KEY,
  customer_name TEXT,
  file_path TEXT,
  use_case_medium TEXT,
  use_case_size_mm TEXT,
  use_case_format TEXT,
  status TEXT,                -- uploaded|flagged|matched|in_revision|checked|delivered
  created_at TIMESTAMP
)

flags(
  id INTEGER PRIMARY KEY,
  draft_id INTEGER REFERENCES drafts(id),
  flag_type TEXT,              -- legibility|resolution|color_mode|contrast|bleed
  detail TEXT,
  severity TEXT
)

briefs(
  id INTEGER PRIMARY KEY,
  draft_id INTEGER REFERENCES drafts(id),
  brief_text TEXT,
  created_at TIMESTAMP
)

designers(
  id INTEGER PRIMARY KEY,
  name TEXT,
  skills TEXT,                 -- comma-separated tags, mock roster
  portfolio_blurb TEXT
)

matches(
  id INTEGER PRIMARY KEY,
  draft_id INTEGER REFERENCES drafts(id),
  designer_id INTEGER REFERENCES designers(id),
  score REAL
)

revisions(
  id INTEGER PRIMARY KEY,
  draft_id INTEGER REFERENCES drafts(id),
  designer_id INTEGER REFERENCES designers(id),
  file_path TEXT,
  ai_check_result TEXT,        -- pass|fail
  ai_check_confidence REAL,
  submitted_at TIMESTAMP
)

deliverables(
  id INTEGER PRIMARY KEY,
  draft_id INTEGER REFERENCES drafts(id),
  final_file_path TEXT,
  delivered_at TIMESTAMP
)
```

## APIs & Integrations

| Endpoint | Purpose |
|---|---|
| `POST /drafts` | Upload a draft + use-case metadata |
| `POST /drafts/{id}/analyze` | Run the QC Engine, store flags |
| `POST /drafts/{id}/brief` | Generate the change brief (1 Gemini call) |
| `GET /drafts/{id}/matches` | Run the Matcher, return ranked designers |
| `POST /drafts/{id}/select` | Record designer selection |
| `POST /drafts/{id}/revisions` | Upload a designer's revision |
| `POST /revisions/{id}/check` | Run the AI-Slop Detector (Tier 1), return pass/fail |
| `GET /drafts/{id}/deliverable` | Return the final deliverable once checked |

External dependencies:
- **Gemini Flash (free tier)** — brief-text generation only. One call per draft; cache responses during dev so the live demo can run with zero live calls if desired.
- **Hugging Face pretrained model** (e.g. `Organika/sdxl-detector`) — downloaded once, run locally. No ongoing API cost.
- **No Fiverr API, no payment gateway, no paid AI-detection SaaS.**

## Repository Structure (proposed)

```
HumanTouch/
├── CLAUDE.md
├── TECH_SPEC.md
├── AGENTS.md
├── PRD.md
├── README.md
├── docs/
│   ├── DESIGN.md         # TODO — pending wireframes
│   └── TASKS.md
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── database.py
│   │   ├── models.py            # SQLAlchemy models
│   │   ├── schemas.py           # Pydantic schemas
│   │   ├── routers/
│   │   │   ├── drafts.py
│   │   │   ├── revisions.py
│   │   │   └── designers.py
│   │   ├── services/
│   │   │   ├── qc_engine.py         # aspect 1
│   │   │   ├── brief_writer.py      # Gemini call
│   │   │   ├── matcher.py
│   │   │   └── ai_slop_detector.py  # aspect 2, Tier 1
│   │   └── seed.py
│   ├── tests/
│   │   ├── test_qc_engine.py
│   │   ├── test_matcher.py
│   │   ├── test_ai_slop_detector.py
│   │   └── test_flow_e2e.py
│   ├── fixtures/            # sample/test images, labeled AI vs. human samples
│   └── requirements.txt
├── frontend/                 # scaffolded once wireframes land
└── data/
    └── humantouch.db
```

## Testing Strategy

- **Unit tests** per QC check function (`qc_engine.py`) — deterministic, run against known fixture images with pre-computed expected results.
- **AI-Slop Detector tests** against a small fixed set of known-labeled fixture images (not live/random inputs) — deterministic, free, no repeated downloads at test time (model cached locally).
- **Integration tests** for each API endpoint via FastAPI's `TestClient`, against a temporary/in-memory SQLite DB.
- **End-to-end test**: a scripted happy-path run through the full flow (upload → analyze → brief → match → select → revise → check → deliver) using fixture data.
- **LLM calls are mocked in automated tests** — the Gemini call is stubbed so tests don't depend on network access or burn free-tier quota.

## Deployment Strategy

- **Primary: run locally for the demo.** `uvicorn` for the backend, `vite dev` for the frontend (once built) — $0, no setup beyond the dev machines.
- **Optional, only if a shareable link is needed:** free tiers only — e.g. Render or Fly.io for the backend, Vercel/Netlify for the frontend. Not required for the class demo itself.

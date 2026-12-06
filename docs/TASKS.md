# Implementation Tasks

Tasks are small and independently testable. Frontend tasks are blocked pending wireframes (see `AGENTS.md` / `docs/DESIGN.md`) and are listed separately at the bottom, not yet actionable.

## MVP — Backend

| ID | Task | Depends on | Acceptance criteria | Status |
|---|---|---|---|---|
| B1 | Scaffold FastAPI project + SQLAlchemy models for the schema in `TECH_SPEC.md` | — | `uvicorn` runs; a health-check endpoint returns 200; DB tables are created on startup | Done |
| B2 | `POST /drafts` — upload a draft + use-case metadata | B1 | Uploading a test image + metadata creates a DB row and stores the file; returns a draft id | Done |
| B3 | QC Engine: resolution/DPI check | B1 | Given a fixture image + target size, returns the correct DPI value and pass/fail against a known expected result | Done |
| B4 | QC Engine: color mode check | B1 | Given RGB and CMYK fixture images, correctly identifies each mode and flags mismatches against the stated use case | Done |
| B5 | QC Engine: contrast check (WCAG) | B1 | Given a low-contrast and a high-contrast fixture image, computed contrast ratios match expected values within tolerance | Done |
| B6 | QC Engine: legibility/OCR check | B1 | Given a fixture image with known small text, OCR detects the text region and flags it as below the legibility threshold | Done |
| B7 | QC Engine: bleed/margin heuristic | B1 | Given a fixture with content touching the edge vs. one with margin, correctly flags the no-margin case | Done |
| B8 | Wire QC Engine into `POST /drafts/{id}/analyze` | B2–B7 | Calling the endpoint on an uploaded draft stores all flags in the DB and returns them | Done |
| B9 | Brief writer (1 Gemini call per draft) | B8 | Given a set of flags, returns brief text; automated tests use a stubbed LLM response (no live call) | Done (stub only — real Gemini call untested, needs `GOOGLE_API_KEY`) |
| B10 | Mock designer roster (seed data) + Matcher scoring | B1 | Given a known flags/skills input, returns a ranked list matching an expected top pick in a test case | Done |
| B11 | `POST /drafts/{id}/select` — record designer selection | B9, B10 | Selecting a designer updates draft status and records the match | Done |
| B12 | `POST /drafts/{id}/revisions` — upload a designer's revision | B1 | Uploading a fixture "revision" file creates a DB row tied to the draft + designer | Done |
| B13 | AI-Slop Detector (Tier 1: pretrained HF classifier) | B12 | Given a known-AI and a known-human fixture image, the classifier correctly labels both; wired into `POST /revisions/{id}/check` | Integration done, logic tested with an injected fake classifier. **The real `transformers`/`torch` dependency is not installed yet** (commented out in `requirements.txt` — heavy download, flagging before adding it) — the actual pretrained model has not been run against a real image yet |
| B14 | Loop-back logic on check failure | B13 | Submitting a fail-case revision then a pass-case revision moves draft status through `needs_revision` → `delivered` correctly | Done |
| B15 | `GET /drafts/{id}/deliverable` | B14 | Returns the final file info once the check has passed | Done |
| B16 | Seed script for fixture data (test drafts, mock designers, sample/labeled images) | B1 | Running the script populates the DB with the fixtures other tasks' tests depend on | Done (designer roster seeded on startup; test image fixtures generated on the fly in `tests/conftest.py` rather than checked-in files) |
| B17 | End-to-end happy-path test | B2, B8, B9, B11, B12, B13, B15 | A scripted test walks one fixture draft through the full flow and asserts a deliverable is produced | Done — `backend/tests/test_flow_e2e.py`, 27/27 tests passing |

All of B1–B17 are implemented in `backend/`. Run them with:
```
cd backend && source .venv/bin/activate && python -m pytest -q
```

## Future Enhancements

| Item | Notes |
|---|---|
| AI-Slop Detector Tier 2 | Train a CLIP-embedding + small classifier head on a labeled dataset the group assembles (free, Google Colab) |
| AI-Slop Detector Tier 3 | OCR text-garble check, symmetry diff, FFT/DCT noise heuristics, ensembled with Tier 1/2 |
| Additional media types | Written copy, web-layout drafts (currently out of scope per `PRD.md`) |
| Shareable hosting | Free-tier deploy (Render/Fly.io + Vercel/Netlify) if a link beyond local demo is needed |
| Real freelancer data / Fiverr integration | Explicitly out of scope for this prototype |

## Frontend — first pass built

A first pass exists in `frontend/` (React + Vite + TypeScript + Tailwind v4), based on directional guidance rather than real wireframes — see `docs/DESIGN.md`.

| ID | Task | Status |
|---|---|---|
| F1 | Scaffold Vite + React + TS + Tailwind v4, Fiverr-green theme + Inter font | Done |
| F2 | API client (`src/api.ts`) for every backend endpoint | Done |
| F3 | Reusable `DropZone` (drag-and-drop labeled placeholder) and `Card`/`Button` primitives | Done |
| F4 | User dashboard: Upload → Diagnose → Match → Status, as stacked cards | Done |
| F5 | Designer dashboard: narrow inbox + drag-and-drop revision upload | Done |
| F6 | Single-page toggle between User/Designer views, state preserved across switches | Done |
| F7 | End-to-end browser verification (Playwright) of the full flow | Done — see note below |

Verified with a real browser (Playwright), not just a build check — this surfaced and fixed three real bugs along the way: `brief_writer` and `ai_slop_detector` both hard-failed when their optional heavy dependencies (`google-generativeai`, `transformers`) weren't installed, instead of degrading gracefully; and the initial toggle-nav implementation unmounted/remounted each view, silently losing in-progress state when switching tabs.

Revisit once real wireframes arrive — this is a working starting point, not a final design.

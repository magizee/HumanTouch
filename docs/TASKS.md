# Implementation Tasks

Tasks are small and independently testable.

## v2 feature batch — Done

A large batch landed together (category-specific audits, scoring, multi-upload, dashboard redesign):

- Category field (logo/tshirt/website) with distinct audit checks per category (`CATEGORY_CHECKS` in `qc_engine.py`) — resolution/color-mode are print-only (skipped for website), legibility-at-size is skipped for t-shirt
- Per-dimension 0-100 scores (resolution, color_mode, contrast, legibility, bleed, creativity, ai_generated) alongside the existing pass/fail flags — `qc_engine.score_draft` + `ai_slop_detector.score_ai_likelihood`
- "Creativity" is a disclosed heuristic (edge density + color-palette diversity), not a real aesthetic judgment — there's no free way to measure that; see `score_creativity`'s docstring
- Deduction-based overall score (`compute_overall_score`): 100 minus 30/15/10 per high/medium/warning-severity flag
- AI-detection model integrated into both the draft's own score (`ai_generated` dimension) and the designer's revision check (pre-existing)
- Multi-file upload: `POST /drafts` now takes a `files` list, creating one Draft per file
- Required dropdown presets (not free text) for category/medium/size/format — `frontend/src/constants.ts`
- Match is gated behind diagnosis (`GET /drafts/{id}/matches` 400s until `overall_score` is set)
- Designer roster has `role` + `rating` (mock data), shown as "Name (Role, Rating★)"
- Message-draft flow: `GET /drafts/{id}/message-draft` composes a message from the brief + use case; `POST /drafts/{id}/select` takes the (possibly edited) message, additional comments, and additional sketch files, surfaced to the designer's inbox alongside the draft's full scores
- New `GET /drafts/{id}/file` endpoint serves the uploaded image back for previews
- Frontend: square corners throughout, loading spinner on Diagnose, toggle tabs between multiple uploaded items' diagnoses, persistent roadmap (Upload → Diagnosis → Fiverr Match → Sent to Designer → Status), a Content tab (thumbnail grid, "No uploads yet" empty state, popup preview on click)

Verified end-to-end in a real browser (Playwright) — zero console errors, zero failed requests across the full flow including multi-stage scoring, match gating, and the message/sketches/comments composer. 47/47 backend tests passing.

**Not done / simplified, flagging rather than deciding silently:**
- Per-category checks reuse the same underlying measurements (a subset mapping), not wholly new detection algorithms per category — a genuinely different website check (e.g. real responsive/viewport analysis) would be new work
- Additional sketches are stored as a simple JSON list of file paths on the Match row, not a relational table

**Update:** the real Hugging Face model (`Organika/sdxl-detector`, via `transformers`/`torch`) is now installed and running for real — `ai_generated` scores reflect the actual classifier, not the neutral-50 fallback. Tests still inject a fake classifier for determinism/speed.

## MVP — Backend (original)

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
| B13 | AI-Slop Detector (Tier 1: pretrained HF classifier) | B12 | Given a known-AI and a known-human fixture image, the classifier correctly labels both; wired into `POST /revisions/{id}/check` | Done — real model installed and verified against a real image; tests use an injected fake classifier for determinism |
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

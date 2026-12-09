# Implementation Tasks

- Added Emblem as a separate category beside Logo, using the same medium/size presets and production checks. Emblem scores use live analysis.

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

## Detector integration update

- Original drafts are checked automatically during diagnosis using local Hugging Face `Organika/sdxl-detector`.
- Final submissions use the same model for both standard and human-made verification flows. Final AI likelihood is saved in the draft scores and shown alongside the original result after Refresh; the designer sees the submission result immediately.
- Missing dependencies, failed model loading, or inference failure return an explicit 503; no neutral score or automatic pass is fabricated.
- AI likelihood is shown separately from production quality scores because higher means more AI signals. Model estimates are not proof of authorship.

## Classroom demo scoring

- Original logos use fixed AI likelihood 83 and overall score 42.
- Artist revisions use live detector inference and fresh production scoring, saved separately for the final preview.
- Passing the AI check releases the final file immediately, including human-made orders without process evidence. A verified badge still requires matching evidence.
- The user dashboard updates on submission and polls for cross-window updates; delivered work opens in the final preview automatically.

## Employee review and four designer inboxes

- All artist submissions above 20% AI likelihood are held for employee review, regardless of authorship preference. Exactly 20% and below still auto-deliver. Decisions use the unrounded probability. Original-logo demo values are unchanged.
- Review tab shows the original draft and submitted final side by side, enlarged previews, available process evidence, scores, designer identity, and submission history. Approve releases the file immediately; Return to designer requires revision.
- Each of the four seeded designers has an independent inbox with assigned work, persistent flagged/rejected warnings, and submission history. Pending submissions cannot be replaced before review.
- Decisions and warnings persist in the existing revision records; polling and change events update inboxes, badges, and customer delivery status.
- Image uploads use unique filenames so originals and revised submissions remain separate.
- Latest verification: 77 backend tests passing, including threshold boundaries across all preferences, approval/rejection, inbox filtering, and image preservation. Frontend production build passes. Browser verification was unavailable because the browser access host could not be reached.

## Creativity scoring update

- Creativity now equally blends the visual-complexity proxy and inverse AI likelihood: `round((visual_score + 100 - ai_likelihood) / 2)`, bounded to 0–100.
- Applied consistently to original analysis and revised final scoring, using the original logo's fixed 83% or the revision's live detector result respectively. Overall score and the employee-review threshold remain separate.

## Reset demo

- Header includes a hyperlink-style Reset demo button. It clears draft records, matches, flags, briefs, revisions, reviews, deliverables, and their tracked uploaded files, then reloads the app to clear local UI state.
- Preserves the four-designer roster and cached detector model. Reset errors appear inline.

## Automatic diagnosis and matching

- Diagnosis prepares ranked freelancer matches from the same measured production flags and returns both in one response. Results are cached in the item UI before the user opens the matching modal.
- Green action reads “See my matched freelancers”; clicking opens the prepared results, with lazy loading retained for existing drafts restored on reload.

## Business-demo improvements

- Delivered artwork has a before-and-after view with original/final scores and a summary of confirmed fixes.
- Freelancer matches explain which measured production issues their skills address.
- Product-placement previews cover paper cups, shirts, cards/printed surfaces, and website imagery, using the uploaded artwork.
- Each revision stores a permanent production assessment, dimension scores, fixed/unresolved/new issue checklist, and employee feedback. Production issues now prevent automatic delivery and employee approval, even when the AI check passes.
- Employee review supports optional reason and notes; feedback persists in the artist inbox and approval notes reach the customer. The existing >20% employee-review rule remains in effect.
- Load sample demo adds Maria’s café scenario without clearing other work. Select a matched designer, open their inbox, and choose an unfinished or finished café sample before submitting. Both are scored by the live detector. The finished sample clears all production checks; the local detector currently flags it above 20%, so the walkthrough continues through employee approval.
- The loader is idempotent. Reset clears the active scenario and work while preserving reusable sample templates and the designer roster.
- Existing local databases receive a non-destructive assessment-column migration on startup.
- Validation: 82 backend tests pass, including the new sample flow, issue-resolution gate, employee feedback persistence, assessment history, and schema migration. Frontend production build and lint complete with two existing effect warnings. Local detector inference was checked for both sample revisions.

## Guided feature walkthrough

- Added a 14-step product tour with dimmed surroundings, green feature spotlights, responsive popup placement, progress indicator, and Next/Back/Skip/Close controls.
- Introduces categories, intended use, authorship preference, uploads, diagnosis and creativity, freelancer matching and brief handoff, product previews, the four designer inboxes, revisions, employee review and feedback, before/after results, and sample/reset controls.
- Opens on the first visit; Take a tour replays it. Completion/dismissal is remembered locally. The tour switches between User/Designer/Review tabs and restores the starting tab on exit. It never changes uploaded work or assignments.
- Missing-data features use visible fallback targets, so an empty demo can still be toured. Keyboard focus stays in the dialog; Escape dismisses, arrows navigate, and reduced-motion preferences are respected.
- Browser checked in Chrome using native UI access: first-visit welcome, restart link, feature spotlight and popup layout, navigation through to the final step, and dismissal.

## One-minute interactive walkthrough (supersedes the 14-step tour)

- Consolidated the tour into five screen sections: Upload, Diagnose & match, Designer, Employee review, and Final result. Each section is paced at 12 seconds, with a 60-second total countdown and automatic progression.
- Removed the blocking backdrop and focus trap. All app controls remain clickable while section outlines and compact notes stay visible. Manual tab changes update the notes instead of being overridden.
- Added Pause/Play, popup side switching, and minimize/resume controls; minimized or unfocused tours pause timing. Closing leaves the presenter on their current tab.
- Loading the sample now updates the dashboard without reloading the page, preserving the active walkthrough.
- Verified in Chrome: the 5-section popup, running countdown, pause, live authorship-preference clicks through the tour, and manual Designer-tab navigation with persistent notes. Frontend build and existing popup-position tests pass.

## Restored detailed, action-driven walkthrough

- Restored the detailed 14-step tour, large explanatory popups, dimmed surroundings, and feature spotlights. Removed the one-minute timer and compact timed notes.
- The tour advances on successful actions: category selection, completion of all three use-case fields, authorship choice, upload, score breakdown, confirmed freelancer handoff, product preview, Designer navigation, revision check, review-image inspection, employee decision, and final comparison.
- Controls remain clickable so settings can be changed directly. Manual Next/Back/Skip remain available for previously completed or empty steps; no focus trap steals control from settings.
- Rejection loops back to designer submission. Loading the sample during setup jumps to diagnosis without reloading the page.
- Added transition tests covering settings, irrelevant/repeated actions, the full workflow, sample loading, and the rejection loop.

## Emblem and Logo parity

- Emblem and Logo share medium presets, size presets, format requirements, and production checks.
- Both original categories use the same 83% AI likelihood, 42 headline score, and AI-adjusted creativity calculation. Artist revisions remain graded by live production and detector checks.

## Upload-button walkthrough step

- Added a dedicated spotlight on the green Upload button immediately after selecting or dropping files. The popup explains that selection is followed by clicking Upload and waits for successful submission before advancing to diagnosis.
- The walkthrough now has 15 steps; sample loading still skips directly to diagnosis.

## Matching walkthrough fix

- Opening See my matched freelancers now immediately advances from the opening-button step to a step highlighting the actual matching dialog/list. Selecting a freelancer advances to the brief composer; successful Confirm closes the dialog and advances to the placement preview.
- Closing the modal early returns to the opening-button step, so reopening it does not leave the tour waiting on an invisible control. Duplicate events do not skip steps.
- During the tour, the matching dialog sits left on desktop to leave room for its explanation. The detailed walkthrough now has 17 steps.
- Validation: 13 frontend transition/position tests pass and the production build succeeds.

## Preview cleanup and human-made reminder

- Removed the Preview on [medium] placement control and mockup rendering from the customer demo. Original/final image previews and before/after comparison remain.
- Removed the corresponding walkthrough step so confirming a freelancer leads to the Designer-tab guidance.
- Restored the yellow human-made-artwork requirement warning on every applicable draft in its assigned designer’s inbox, independently of AI-review warnings.

## Shorter walkthrough ending

- Removed the extra sample/reset ending screen. The walkthrough ends at the before/after result with a green Finish button.
- Shortened every popup to a concise description and only essential action hints. Final comparison interactions keep the ending visible until Finish is clicked.

## Free Vercel hosting and employee approval

- Fixed the disabled Approve button. An employee can now explicitly approve a pending submission despite production warnings; those warnings and an employee-override marker remain in the assessment. Automatic delivery still requires passing production checks.
- Added a browser-only production adapter backed by IndexedDB and Blob URLs, with four designer inboxes, matching, briefs, review, approval/rejection, sample files, and reset. Local development continues to use the Python API.
- Browser production checks use canvas and Tesseract.js; real final-work detection uses the ONNX edition of Organika/sdxl-detector through Transformers.js. A failed detector routes to employee review, without fabricated scores.
- Created the humantouch-demo project on the existing Hobby account and deployed only static build output. No functions, cloud database, paid inference API, custom domain purchase, or paid add-on was provisioned.
- Current deployment protection was retained after automatic approval review rejected narrowing its SSO scope. Public access needs explicit permission to change that setting.
- Backend: 84 tests pass, including approval with retained production warnings. Hosted adapter tests exercise approval, delivery file persistence, rejection feedback, duplicate-decision protection, separate designer filtering, and reset.

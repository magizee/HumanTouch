# CLAUDE.md

General instructions for anyone (including Claude Code) working in this repository.

## What this repo is

HumanTouch is a class final-project prototype: a demo of a Fiverr feature where a customer uploads an AI-made draft (e.g. a logo), the system flags real production issues against a stated use case, generates a change brief, matches a mock freelancer, and checks the freelancer's delivered revision for "AI slop" before calling the job done.

This repo holds **only the demo/prototype build** — not the business-strategy/market-research side of the class project. That work lives elsewhere.

See also:
- `PRD.md` — product requirements (problem, goals, personas, flow, features, non-goals, risks, metrics)
- `TECH_SPEC.md` — tech stack, architecture, database schema, APIs/integrations, repo structure, testing & deployment strategy
- `AGENTS.md` — user flows and required pages
- `docs/DESIGN.md` — visual/UX design (currently a TODO list — wireframes pending from the project owner)
- `docs/TASKS.md` — implementation task breakdown (MVP vs. future enhancements)

## Hard constraints

- **Near-zero ongoing cost.** This is a school project with no reimbursement. Prefer free, local, deterministic tooling over paid APIs. Any new paid dependency needs explicit sign-off before it's added — flag it, don't just add it.
- **Demo scope only.** No real Fiverr account/API, no payment flow, no real freelancer marketplace. Freelancer matching uses a mock roster. See `PRD.md`'s Non-Goals section.
- **One media type for now.** Logos/graphics only; written copy and web-layout drafts are out of scope for this build.

## Working conventions

- Prioritize simplicity, maintainability, and development speed over architectural elegance. Avoid abstractions, services, or infrastructure the project doesn't need yet.
- **Flag assumptions instead of silently deciding.** If a task requires a product decision that isn't already settled in `PRD.md` / `TECH_SPEC.md` / `AGENTS.md`, say so explicitly rather than guessing and moving on.
- **Frontend work is blocked.** Do not start frontend implementation until the project owner provides wireframe detail. `docs/DESIGN.md` stays a TODO list until then — don't fabricate design decisions to fill it in.
- Keep `docs/TASKS.md` up to date as tasks are completed or re-scoped.

## Status

Backend MVP (`docs/TASKS.md` B1–B17) is implemented in `backend/` — FastAPI + SQLite, QC Engine, matcher, brief writer, and the Tier 1 AI-slop detector (currently tested with an injected fake classifier; the real `transformers` model hasn't been installed/run yet — see B13's status note). Both `brief_writer` and `ai_slop_detector` degrade gracefully to a free, local fallback when their optional heavy dependencies aren't installed, so the app runs end-to-end with zero extra setup. 29/29 tests pass. Run with `cd backend && source .venv/bin/activate && python -m pytest -q`.

Frontend (`frontend/`) has a first pass built: React + Vite + TS + Tailwind, Fiverr-green theme, single dashboard toggling between User and Designer views. Based on directional guidance, not formal wireframes — `docs/DESIGN.md` still tracks what needs revisiting once those arrive. Verified end-to-end in a real browser via Playwright.

To run the whole thing locally: `cd backend && source .venv/bin/activate && uvicorn app.main:app --port 8000` and, separately, `cd frontend && npm run dev`.

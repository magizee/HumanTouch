# Fiverr HumanTouch — PRD

Dec 6, 2026 · @maggie

_Live, editable version: https://claude.ai/artifact/Msy1vmWFbmzuVLXFqY48oj (includes the user-flow diagram)_

## Problem Statement

An AI-generated draft often isn't production-ready: a logo that looks fine on screen can be illegible printed small on a cup, missing bleed, or in the wrong color mode. This demo shows how HumanTouch catches that gap — diagnosing a real production issue in an AI draft, routing it to a human to fix, and verifying the fix is genuinely human-finished.

## Goals

What this demo needs to show, end to end:

- Flag a real, verifiable production issue in an uploaded AI-made draft, tied to a stated use case
- Turn that issue into a short, actionable brief a designer could act on without follow-up questions
- Match the brief to a plausible designer profile
- Catch an AI-generated resubmission with the AI-use checker
- Walk through the full flow (upload → diagnose → match → revise → check → deliver) without manual intervention

## Target Users & Personas

**Primary — the self-serve creator.** A small business owner, solo creator, or non-designer who already used an AI tool to draft something and now needs it made real-world ready, but doesn't know what's wrong with it or who to hire to fix it.

*Example: Maria, a café owner.* She generated a logo with AI and wants it printed on paper cups. She doesn't know her lettering won't be legible at that size until HumanTouch flags it and explains why. The demo walks through her scenario end to end.

**Secondary — the finishing freelancer.** Represented in the demo by a mock designer profile who receives the brief and delivers a revision.

## User Flow

1. **Upload AI draft** — customer uploads their draft and describes its intended use.
2. **Diagnose & match** — AI flags production issues, drafts a change brief, and suggests matched designers.
3. **Designer revises** — the selected designer delivers a revision addressing the brief.
4. **Passes AI check?**
   - **No** → designer revises and resubmits (back to step 3).
   - **Yes** → **Review & approve** — customer reviews the result.
5. **Send deliverable** — certified, human-finished work is sent to the customer.

A failed AI-use check sends the revision back to the designer for another pass; only output that reads as human-finished reaches the customer.

## Core Features & Requirements

| Feature | What it does | Key requirement |
| --- | --- | --- |
| Draft upload & use-case intake | Customer uploads their AI-made draft and describes its intended final use (e.g. "logo printed on a 3 oz paper cup") | Must accept common file types (image, PDF, basic design files) and capture a structured use-case (medium, size, format) |
| AI issue flagging | Analyzes the draft against the stated use case and flags concrete problems (illegible text at size, low resolution, wrong color mode, missing bleed/margins, inaccessible contrast) | Flags must be specific and tied to the stated use case, not generic design critique |
| Change-brief generation | Turns the flagged issues into a short, freelancer-ready brief describing exactly what needs to change | Brief must be usable by a freelancer without a follow-up call to the customer |
| Designer matching | Suggests Fiverr freelancers whose listed skills/portfolio match the specific fix needed (e.g. packaging/print experience for the cup logo) | Matching must be scoped to the brief's specific need, not the customer's broad category |
| Freelancer selection & handoff | Customer reviews suggested freelancers and engages one, with the draft and brief passed along | Freelancer must receive the original draft, the use case, and the AI-generated brief automatically |
| AI-use checker | Evaluates the freelancer's delivered work for likely AI generation before the deliverable is shown as final | Needs a defined threshold/process for flagged submissions (e.g. freelancer response or human review) before the demo shows a final deliverable |

## Non-Goals / Out of Scope

- The demo does not generate or redesign the draft itself — it diagnoses and routes to a human; the designer's revision is represented by sample/mock output, not a live freelancer.
- No real Fiverr account, freelancer marketplace, or payment flow is wired up; freelancer matching uses a mock roster.
- The AI-use checker in the demo flags a resubmission; it does not enforce a real policy (hold, refund, dispute) — enforcement is out of scope.
- The demo covers one media type end to end (a logo/graphic draft); written copy and web-layout drafts are not built out.

## Risks & Open Questions

| Risk | Why it matters for the demo |
| --- | --- |
| Accuracy of AI issue-flagging | If the flagged issue isn't a real, verifiable production problem with the sample draft, the demo's core moment doesn't land |
| AI-use checker reliability | A wrong call (missing an AI resubmission, or flagging genuine human work) undermines the one feature meant to prove HumanTouch's value |

## Success Metrics / KPIs

For the class prototype, success is evaluated qualitatively and through usability testing rather than live marketplace data:

- **Diagnosis quality:** in testing, how often does the AI's flagged issue match a real, verifiable production problem with the draft (judged against the stated use case)?
- **Brief usefulness:** can a freelancer act on the generated change-brief without needing to go back to the customer for clarification?
- **Match relevance:** do the suggested freelancers' listed skills plausibly fit the specific fix needed, not just the general project category?
- **AI-use checker reliability:** in testing, what's the false-positive/false-negative rate when the checker evaluates known human-made vs. AI-made sample deliverables?
- **User comprehension:** in usability sessions, can a non-expert test user (playing the customer) understand why their draft was flagged, without additional explanation?

## Team Plan & Timeline

- [ ] Gather/create sample AI-made drafts with known production flaws, plus their use-case metadata and an answer key
- [ ] Compile a short design-production rules reference (legibility, DPI, color mode, bleed/margins, contrast) for the flagging step to check against
- [ ] Build a mock freelancer roster for the matching step
- [ ] Assemble a small labeled set of human-made vs. AI-made samples to test the AI-use checker
- [ ] Build and wire up the prototype flow (upload → diagnose → match → revise → check → deliver)
- [ ] Test the prototype against the sample drafts and the labeled checker set
- [ ] Prep the demo walkthrough using Maria's scenario

Roles and dates are to be assigned by the group.

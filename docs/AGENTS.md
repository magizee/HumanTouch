# AGENTS.md

Defines the user flows and required pages for the HumanTouch demo. Implemented in `frontend/` as a single-page dashboard with a toggle between the User and Designer views (both stay mounted so switching tabs doesn't lose in-progress state).

## Assumptions

- Single demo user walking through the customer's side of the flow — no login/accounts.
- The Designer view is a narrow inbox (assigned drafts + a drag-and-drop revision upload slot), not a full mirror of the customer flow — confirmed.
- Flow follows `PRD.md`'s User Flow diagram: upload → diagnose & match → designer revises → AI-use check → review & approve → deliver.

## User Flow (customer-facing)

1. **Upload** — customer uploads an AI-made draft and describes its intended use (medium, size, format).
2. **Diagnosis** — customer sees the flagged production issues and the generated change brief.
3. **Match** — customer sees suggested (mock) designers and picks one.
4. **Revision submitted** — (demo-only) a revision is uploaded against the selected designer, from the Designer view.
5. **Check result** — customer sees the AI-use checker's pass/fail verdict (via Refresh).
   - **Fail** → back to step 4 (another revision submitted).
   - **Pass** → step 6.
6. **Deliverable** — customer sees the final result.

## Pages (as built)

One dashboard (`frontend/src/App.tsx`), toggled between two views:

| View | Purpose | Key elements |
|---|---|---|
| User | Upload → Diagnose → Match → Status, as four stacked cards | Use-case fields, a drag-and-drop upload slot, flag list, brief text, designer list with Select, status + deliverable |
| Designer | Narrow inbox | One card per draft awaiting a revision, each with a drag-and-drop slot and a Submit action; refreshes when the tab becomes active |

## Resolved

~~Is a dedicated designer-side screen wanted?~~ Yes — built as the narrow inbox above, confirmed during the frontend build.

## Current review flow (supersedes earlier two-view flow)

The dashboard now has User, Designer, and Review tabs. The Designer tab contains four separate seeded-designer inboxes. All designer submissions with AI probability greater than 20% go to pending employee review and generate an inbox warning. Exactly 20% or lower auto-delivers. Review displays the original image, submitted final image, available evidence, and history. An employee can approve and deliver or return the work to the designer for revision. No account authentication is implemented in this class demo.

## Production verification and sample walkthrough

Revisions now retain a fixed/unresolved/new production-issue checklist and scores. AI likelihood >20% always requires employee review; no submission with remaining production flags can be delivered or approved. Employees can persist a reason and feedback to the designer. The customer sees confirmed improvements, a before/after comparison, product-placement preview, and approval notes. Load sample demo creates Maria’s café original; the assigned designer can choose sample revisions. Sample revisions still use the real detector, so the finished sample may need employee approval.

import json
from typing import List, Optional

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import UPLOAD_ROOT, get_db
from ..services import ai_slop_detector

router = APIRouter(tags=["revisions"])

UPLOAD_DIR = UPLOAD_ROOT / "revisions"
EVIDENCE_DIR = UPLOAD_ROOT / "evidence"


@router.post("/drafts/{draft_id}/revisions", response_model=schemas.RevisionOut)
def submit_revision(
    draft_id: int,
    designer_id: int,
    file: UploadFile = File(...),
    evidence: Optional[List[UploadFile]] = File(None),
    db: Session = Depends(get_db),
):
    """`evidence` is only meaningful when the buyer asked for human-made work:
    sketches, layered-file exports, screenshots of edit history — whatever
    shows how the freelancer actually made the piece."""
    draft = db.get(models.Draft, draft_id)
    if draft is None:
        raise HTTPException(status_code=404, detail="Draft not found")

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    dest_path = UPLOAD_DIR / file.filename
    with open(dest_path, "wb") as f:
        f.write(file.file.read())

    evidence_paths = []
    if evidence:
        EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
        for item in evidence:
            if not item.filename:
                continue
            dest = EVIDENCE_DIR / f"{draft_id}_{item.filename}"
            with open(dest, "wb") as f:
                f.write(item.file.read())
            evidence_paths.append(str(dest))

    revision = models.Revision(
        draft_id=draft_id,
        designer_id=designer_id,
        file_path=str(dest_path),
        evidence_paths_json=json.dumps(evidence_paths) if evidence_paths else None,
    )
    draft.status = "in_revision"
    db.add(revision)
    db.commit()
    db.refresh(revision)
    return revision


@router.post("/revisions/{revision_id}/check", response_model=schemas.CheckResult)
def check_revision(revision_id: int, db: Session = Depends(get_db)):
    revision = db.get(models.Revision, revision_id)
    if revision is None:
        raise HTTPException(status_code=404, detail="Revision not found")

    draft = revision.draft

    if draft.authenticity_preference == "human_made":
        outcome = ai_slop_detector.check_authenticity(revision.file_path, revision.evidence_paths)
        revision.review_status = outcome.review_status
        revision.ai_check_confidence = outcome.ai_likelihood / 100
        revision.evidence_match_score = outcome.evidence_match_score

        if outcome.review_status == "verified":
            deliverable = models.Deliverable(
                draft_id=draft.id, final_file_path=revision.file_path, verified_badge=True
            )
            db.add(deliverable)
            draft.status = "delivered"
        else:
            draft.status = "pending_review"

        db.commit()
        return schemas.CheckResult(
            revision_id=revision.id,
            result="pass" if outcome.review_status == "verified" else "pending",
            confidence=outcome.ai_likelihood / 100,
            draft_status=draft.status,
            review_status=outcome.review_status,
            evidence_match_score=outcome.evidence_match_score,
        )

    # Buyer didn't ask for proof of human authorship — the simpler AI-slop
    # pass/fail check from before.
    outcome = ai_slop_detector.check_revision(revision.file_path)
    revision.ai_check_result = outcome.result
    revision.ai_check_confidence = outcome.confidence

    if outcome.result == "pass":
        deliverable = models.Deliverable(draft_id=draft.id, final_file_path=revision.file_path)
        db.add(deliverable)
        draft.status = "delivered"
    else:
        draft.status = "needs_revision"

    db.commit()
    return schemas.CheckResult(
        revision_id=revision.id,
        result=outcome.result,
        confidence=outcome.confidence,
        draft_status=draft.status,
    )


@router.post("/revisions/{revision_id}/review", response_model=schemas.CheckResult)
def review_revision(revision_id: int, decision: schemas.ReviewDecision, db: Session = Depends(get_db)):
    """A Fiverr staff member's decision on a revision held for human review.

    There's no staff auth/roles system in this demo — anyone can call this
    endpoint. Flagging that explicitly rather than pretending it's access
    controlled."""
    revision = db.get(models.Revision, revision_id)
    if revision is None:
        raise HTTPException(status_code=404, detail="Revision not found")
    if revision.review_status != "pending_review":
        raise HTTPException(status_code=400, detail="This revision isn't awaiting review")

    draft = revision.draft
    if decision.approve:
        revision.review_status = "approved"
        deliverable = models.Deliverable(
            draft_id=draft.id, final_file_path=revision.file_path, verified_badge=False
        )
        db.add(deliverable)
        draft.status = "delivered"
    else:
        revision.review_status = "rejected"
        draft.status = "needs_revision"

    db.commit()
    return schemas.CheckResult(
        revision_id=revision.id,
        result="pass" if decision.approve else "fail",
        confidence=revision.ai_check_confidence or 0.0,
        draft_status=draft.status,
        review_status=revision.review_status,
        evidence_match_score=revision.evidence_match_score,
    )

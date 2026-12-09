import json
from typing import List, Optional

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pathlib import Path
from uuid import uuid4
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import UPLOAD_ROOT, get_db
from ..services import ai_slop_detector, qc_engine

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

    if db.get(models.Designer, designer_id) is None:
        raise HTTPException(status_code=404, detail="Designer not found")
    if draft.selected_designer_id is not None and draft.selected_designer_id != designer_id:
        raise HTTPException(status_code=403, detail="This draft is assigned to another designer")
    if draft.status == "pending_review":
        raise HTTPException(status_code=409, detail="An employee must review the flagged submission first")

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    dest_path = UPLOAD_DIR / f"{uuid4().hex}_{Path(file.filename or 'revision.png').name}"
    with open(dest_path, "wb") as f:
        f.write(file.file.read())

    evidence_paths = []
    if evidence:
        EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
        for item in evidence:
            if not item.filename:
                continue
            dest = EVIDENCE_DIR / f"{uuid4().hex}_{Path(item.filename).name}"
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
    latest = db.query(models.Revision).filter_by(draft_id=draft.id).order_by(models.Revision.id.desc()).first()
    if latest.id != revision.id:
        raise HTTPException(status_code=409, detail="A newer submission exists for this draft")
    if revision.review_status:
        return _check_result(revision)
    use_case = {"medium": draft.use_case_medium, "size_mm": draft.use_case_size_mm, "format": draft.use_case_format}
    flags = qc_engine.analyze_draft(revision.file_path, use_case, category=draft.category)
    scores = dict(draft.dimension_scores)
    scores.update({f"final_{key}": value for key, value in qc_engine.score_draft(
        revision.file_path, use_case, category=draft.category
    ).items()})
    scores["final_overall_score"] = qc_engine.compute_overall_score(flags)

    remaining = {flag["flag_type"] for flag in flags}
    issue_results = [{"flag_type": flag.flag_type, "detail": flag.detail,
        "status": "still_needs_attention" if flag.flag_type in remaining else "fixed"} for flag in draft.flags]
    original_types = {flag.flag_type for flag in draft.flags}
    issue_results += [{**flag, "status": "new_issue"} for flag in flags if flag["flag_type"] not in original_types]
    assessment = {"flags": flags, "issues": issue_results,
        "production_ready": not flags, "scores": {key[6:]: value for key, value in scores.items() if key.startswith("final_")}}
    outcome = ai_slop_detector.check_revision(revision.file_path)
    scores["final_ai_generated"] = outcome.ai_likelihood
    scores["final_creativity"] = qc_engine.adjust_creativity_for_ai(
        scores["final_creativity"], outcome.ai_likelihood
    )
    assessment["scores"].update({"ai_generated": outcome.ai_likelihood, "creativity": scores["final_creativity"]})
    revision.assessment_json = json.dumps(assessment)
    draft.dimension_scores_json = json.dumps(scores)
    revision.ai_check_confidence = outcome.ai_probability
    flagged = outcome.ai_probability > ai_slop_detector.REVIEW_AI_PROBABILITY_THRESHOLD
    revision.ai_check_result = "pending" if flagged else "pass"
    revision.review_status = "pending_review" if flagged else "passed"

    if draft.authenticity_preference == "human_made":
        revision.evidence_match_score = ai_slop_detector.score_evidence_match(revision.file_path, revision.evidence_paths)
        if not flagged and revision.evidence_match_score >= ai_slop_detector.VERIFIED_EVIDENCE_MATCH_MIN:
            revision.review_status = "verified"

    if flagged:
        draft.status = "pending_review"
    elif flags:
        revision.review_status = "changes_requested"
        draft.status = "needs_revision"
    else:
        _deliver(revision, db, verified=revision.review_status == "verified")
    db.commit()
    return _check_result(revision)


def _deliver(revision: models.Revision, db: Session, verified: bool = False):
    draft = revision.draft
    deliverable = draft.deliverable or models.Deliverable(draft_id=draft.id)
    deliverable.final_file_path = revision.file_path
    deliverable.verified_badge = verified
    db.add(deliverable)
    draft.status = "delivered"


def _check_result(revision: models.Revision):
    return schemas.CheckResult(
        revision_id=revision.id,
        result=revision.ai_check_result or "pending",
        confidence=revision.ai_check_confidence or 0.0,
        ai_likelihood=round((revision.ai_check_confidence or 0.0) * 100),
        draft_status=revision.draft.status, review_status=revision.review_status,
        evidence_match_score=revision.evidence_match_score,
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
    latest = db.query(models.Revision).filter_by(draft_id=draft.id).order_by(models.Revision.id.desc()).first()
    if latest.id != revision.id:
        raise HTTPException(status_code=409, detail="A newer submission exists for this draft")
    assessment = dict(revision.assessment)
    assessment.update({"review_notes": decision.notes.strip(), "review_reason": decision.reason.strip()})
    revision.assessment_json = json.dumps(assessment)
    if decision.approve:
        assessment["employee_override"] = bool(assessment.get("flags"))
        revision.assessment_json = json.dumps(assessment)
        revision.review_status = "approved"
        revision.ai_check_result = "pass"
        _deliver(revision, db)
    else:
        revision.review_status = "rejected"
        revision.ai_check_result = "fail"
        draft.status = "needs_revision"
    db.commit()
    return _check_result(revision)


@router.get("/revisions", response_model=List[schemas.RevisionReviewOut])
def list_revisions(designer_id: Optional[int] = None, db: Session = Depends(get_db)):
    query = db.query(models.Revision)
    if designer_id is not None:
        query = query.filter(models.Revision.designer_id == designer_id)
    revisions = query.order_by(models.Revision.id.desc()).all()
    return [schemas.RevisionReviewOut(
        **schemas.RevisionOut.model_validate(revision).model_dump(),
        designer_name=revision.designer.name,
        ai_likelihood=round(revision.ai_check_confidence * 100, 2) if revision.ai_check_confidence is not None else None,
        submitted_at=revision.submitted_at, evidence_count=len(revision.evidence_paths),
        original_score=revision.draft.overall_score,
        final_score=revision.assessment.get("scores", {}).get("overall_score"),
    ) for revision in revisions]


@router.get("/revisions/{revision_id}/file")
def revision_file(revision_id: int, db: Session = Depends(get_db)):
    revision = db.get(models.Revision, revision_id)
    if revision is None:
        raise HTTPException(status_code=404, detail="Revision not found")
    return FileResponse(revision.file_path)


@router.get("/revisions/{revision_id}/evidence/{index}")
def evidence_file(revision_id: int, index: int, db: Session = Depends(get_db)):
    revision = db.get(models.Revision, revision_id)
    if revision is None or index < 0 or index >= len(revision.evidence_paths):
        raise HTTPException(status_code=404, detail="Evidence not found")
    return FileResponse(revision.evidence_paths[index])

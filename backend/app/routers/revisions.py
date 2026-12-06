from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import UPLOAD_ROOT, get_db
from ..services import ai_slop_detector

router = APIRouter(tags=["revisions"])

UPLOAD_DIR = UPLOAD_ROOT / "revisions"


@router.post("/drafts/{draft_id}/revisions", response_model=schemas.RevisionOut)
def submit_revision(
    draft_id: int,
    designer_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    draft = db.get(models.Draft, draft_id)
    if draft is None:
        raise HTTPException(status_code=404, detail="Draft not found")

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    dest_path = UPLOAD_DIR / file.filename
    with open(dest_path, "wb") as f:
        f.write(file.file.read())

    revision = models.Revision(draft_id=draft_id, designer_id=designer_id, file_path=str(dest_path))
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

    outcome = ai_slop_detector.check_revision(revision.file_path)
    revision.ai_check_result = outcome.result
    revision.ai_check_confidence = outcome.confidence

    draft = revision.draft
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

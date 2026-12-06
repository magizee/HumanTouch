from typing import List

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import UPLOAD_ROOT, get_db
from ..services import brief_writer, matcher, qc_engine

router = APIRouter(prefix="/drafts", tags=["drafts"])

UPLOAD_DIR = UPLOAD_ROOT / "drafts"


def _get_draft_or_404(draft_id: int, db: Session) -> models.Draft:
    draft = db.get(models.Draft, draft_id)
    if draft is None:
        raise HTTPException(status_code=404, detail="Draft not found")
    return draft


@router.post("", response_model=schemas.DraftCreateResponse)
def create_draft(
    use_case_medium: str = Form(...),
    use_case_size_mm: str = Form(...),
    use_case_format: str = Form(""),
    customer_name: str = Form(""),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    dest_path = UPLOAD_DIR / file.filename
    with open(dest_path, "wb") as f:
        f.write(file.file.read())

    draft = models.Draft(
        customer_name=customer_name or None,
        file_path=str(dest_path),
        use_case_medium=use_case_medium,
        use_case_size_mm=use_case_size_mm,
        use_case_format=use_case_format,
        status="uploaded",
    )
    db.add(draft)
    db.commit()
    db.refresh(draft)
    return draft


@router.get("", response_model=List[schemas.DraftOut])
def list_drafts(db: Session = Depends(get_db)):
    return db.query(models.Draft).order_by(models.Draft.id.desc()).all()


@router.get("/{draft_id}", response_model=schemas.DraftOut)
def get_draft(draft_id: int, db: Session = Depends(get_db)):
    return _get_draft_or_404(draft_id, db)


@router.post("/{draft_id}/analyze", response_model=schemas.AnalyzeResponse)
def analyze_draft(draft_id: int, db: Session = Depends(get_db)):
    draft = _get_draft_or_404(draft_id, db)

    use_case = {
        "medium": draft.use_case_medium,
        "size_mm": draft.use_case_size_mm,
        "format": draft.use_case_format,
    }
    flags = qc_engine.analyze_draft(draft.file_path, use_case)

    db.query(models.Flag).filter(models.Flag.draft_id == draft_id).delete()
    flag_rows = [models.Flag(draft_id=draft_id, **f) for f in flags]
    db.add_all(flag_rows)
    draft.status = "flagged"
    db.commit()
    for row in flag_rows:
        db.refresh(row)

    return schemas.AnalyzeResponse(draft_id=draft_id, flags=flag_rows)


@router.post("/{draft_id}/brief", response_model=schemas.BriefOut)
def generate_brief(draft_id: int, db: Session = Depends(get_db)):
    draft = _get_draft_or_404(draft_id, db)
    flags = [
        {"flag_type": f.flag_type, "detail": f.detail, "severity": f.severity} for f in draft.flags
    ]
    use_case = {
        "medium": draft.use_case_medium,
        "size_mm": draft.use_case_size_mm,
        "format": draft.use_case_format,
    }
    brief_text = brief_writer.write_brief(flags, use_case)

    brief = models.Brief(draft_id=draft_id, brief_text=brief_text)
    db.add(brief)
    db.commit()
    db.refresh(brief)
    return brief


@router.get("/{draft_id}/matches", response_model=List[schemas.MatchOut])
def get_matches(draft_id: int, db: Session = Depends(get_db)):
    draft = _get_draft_or_404(draft_id, db)
    designers = db.query(models.Designer).all()
    flag_types = [f.flag_type for f in draft.flags]

    ranked = matcher.rank_designers(flag_types, [(d.id, d.skills.split(",")) for d in designers])

    designers_by_id = {d.id: d for d in designers}
    return [
        schemas.MatchOut(designer=designers_by_id[designer_id], score=score)
        for designer_id, score in ranked
    ]


@router.post("/{draft_id}/select")
def select_designer(
    draft_id: int, payload: schemas.SelectDesignerRequest, db: Session = Depends(get_db)
):
    draft = _get_draft_or_404(draft_id, db)
    designer = db.get(models.Designer, payload.designer_id)
    if designer is None:
        raise HTTPException(status_code=404, detail="Designer not found")

    match = models.Match(draft_id=draft_id, designer_id=designer.id, score=1.0)
    db.add(match)
    draft.status = "matched"
    db.commit()
    return {"draft_id": draft_id, "designer_id": designer.id, "status": draft.status}


@router.get("/{draft_id}/deliverable", response_model=schemas.DeliverableOut)
def get_deliverable(draft_id: int, db: Session = Depends(get_db)):
    draft = _get_draft_or_404(draft_id, db)
    if draft.deliverable is None:
        raise HTTPException(status_code=404, detail="Not delivered yet")
    return draft.deliverable

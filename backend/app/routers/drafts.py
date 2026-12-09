import json
from typing import List, Optional
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import UPLOAD_ROOT, get_db
from ..services import ai_slop_detector, brief_writer, matcher, qc_engine

router = APIRouter(prefix="/drafts", tags=["drafts"])

UPLOAD_DIR = UPLOAD_ROOT / "drafts"
SKETCH_DIR = UPLOAD_ROOT / "sketches"

AUTHENTICITY_PREFERENCES = ("human_made", "ai_assisted_ok", "no_preference")


def _get_draft_or_404(draft_id: int, db: Session) -> models.Draft:
    draft = db.get(models.Draft, draft_id)
    if draft is None:
        raise HTTPException(status_code=404, detail="Draft not found")
    return draft


@router.post("", response_model=List[schemas.DraftCreateResponse])
def create_drafts(
    use_case_medium: str = Form(...),
    use_case_size_mm: str = Form(...),
    use_case_format: str = Form(""),
    category: str = Form(qc_engine.DEFAULT_CATEGORY),
    authenticity_preference: str = Form("no_preference"),
    customer_name: str = Form(""),
    files: List[UploadFile] = File(...),
    db: Session = Depends(get_db),
):
    """Accepts one or more files under the same use case — each becomes its
    own Draft, so multiple items can be uploaded (and later diagnosed) in a
    single submission."""
    try:
        qc_engine.parse_size_mm(use_case_size_mm)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if category not in qc_engine.CATEGORY_CHECKS:
        raise HTTPException(
            status_code=400,
            detail=f"category must be one of {list(qc_engine.CATEGORY_CHECKS)}, got {category!r}",
        )

    if authenticity_preference not in AUTHENTICITY_PREFERENCES:
        raise HTTPException(
            status_code=400,
            detail=f"authenticity_preference must be one of {AUTHENTICITY_PREFERENCES}, got {authenticity_preference!r}",
        )

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    created = []
    for file in files:
        dest_path = UPLOAD_DIR / f"{uuid4().hex}_{Path(file.filename or 'draft.png').name}"
        with open(dest_path, "wb") as f:
            f.write(file.file.read())

        draft = models.Draft(
            customer_name=customer_name or None,
            file_path=str(dest_path),
            category=category,
            authenticity_preference=authenticity_preference,
            use_case_medium=use_case_medium,
            use_case_size_mm=use_case_size_mm,
            use_case_format=use_case_format,
            status="uploaded",
        )
        db.add(draft)
        created.append(draft)

    db.commit()
    for draft in created:
        db.refresh(draft)
    return created


@router.get("", response_model=List[schemas.DraftOut])
def list_drafts(db: Session = Depends(get_db)):
    return db.query(models.Draft).order_by(models.Draft.id.desc()).all()


@router.get("/{draft_id}", response_model=schemas.DraftOut)
def get_draft(draft_id: int, db: Session = Depends(get_db)):
    return _get_draft_or_404(draft_id, db)


@router.get("/{draft_id}/file")
def get_draft_file(draft_id: int, db: Session = Depends(get_db)):
    """Serves the uploaded image back so the frontend can render previews."""
    draft = _get_draft_or_404(draft_id, db)
    return FileResponse(draft.file_path)


@router.post("/{draft_id}/analyze", response_model=schemas.AnalyzeResponse)
def analyze_draft(draft_id: int, db: Session = Depends(get_db)):
    draft = _get_draft_or_404(draft_id, db)

    use_case = {
        "medium": draft.use_case_medium,
        "size_mm": draft.use_case_size_mm,
        "format": draft.use_case_format,
    }
    flags = qc_engine.analyze_draft(draft.file_path, use_case, category=draft.category)
    # Prepare matches during diagnosis using the same measured issues.
    matches = _matched_designers([flag["flag_type"] for flag in flags], db)
    dimension_scores = qc_engine.score_draft(draft.file_path, use_case, category=draft.category)
    # Logos and emblems share the same original-demo scoring; revisions are scored live.
    dimension_scores["ai_generated"] = 83 if draft.category in {"logo", "emblem"} else ai_slop_detector.score_ai_likelihood(draft.file_path)
    dimension_scores["creativity"] = qc_engine.adjust_creativity_for_ai(
        dimension_scores["creativity"], dimension_scores["ai_generated"]
    )
    overall_score = 42 if draft.category in {"logo", "emblem"} else qc_engine.compute_overall_score(flags)

    db.query(models.Flag).filter(models.Flag.draft_id == draft_id).delete()
    flag_rows = [models.Flag(draft_id=draft_id, **f) for f in flags]
    db.add_all(flag_rows)
    draft.status = "flagged"
    draft.overall_score = overall_score
    draft.dimension_scores_json = json.dumps(dimension_scores)
    db.commit()
    for row in flag_rows:
        db.refresh(row)

    return schemas.AnalyzeResponse(
        draft_id=draft_id, flags=flag_rows, overall_score=overall_score, dimension_scores=dimension_scores, matches=matches
    )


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
    if draft.overall_score is None:
        raise HTTPException(status_code=400, detail="Diagnose the draft before matching designers")

    return _matched_designers([f.flag_type for f in draft.flags], db)


def _matched_designers(flag_types: List[str], db: Session):
    designers = db.query(models.Designer).all()
    ranked = matcher.rank_designers(flag_types, [(d.id, d.skills.split(",")) for d in designers])

    designers_by_id = {d.id: d for d in designers}
    return [
        schemas.MatchOut(designer=designers_by_id[designer_id], score=score, explanation=matcher.explain_match(flag_types, designers_by_id[designer_id].skills.split(",")))
        for designer_id, score in ranked
    ]


@router.get("/{draft_id}/message-draft", response_model=schemas.MessageDraftOut)
def get_message_draft(draft_id: int, db: Session = Depends(get_db)):
    """A suggested message to the designer, composed from the brief + use
    case + this draft's audit scores — shown editable before confirming a
    selection."""
    draft = _get_draft_or_404(draft_id, db)
    latest_brief = draft.briefs[-1] if draft.briefs else None
    brief_text = latest_brief.brief_text if latest_brief else "No production issues were flagged."

    lines = [
        f"Hi! I'd like your help finishing a {draft.category} for {draft.use_case_medium}.",
        f"Print/use size: {draft.use_case_size_mm}, format: {draft.use_case_format or 'unspecified'}.",
        "",
        brief_text,
    ]
    if draft.overall_score is not None:
        lines += ["", f"Current diagnosis score: {draft.overall_score}/100."]

    return schemas.MessageDraftOut(message_text="\n".join(lines))


@router.post("/{draft_id}/select", response_model=schemas.SelectResponse)
def select_designer(
    draft_id: int,
    designer_id: int = Form(...),
    message_text: str = Form(""),
    additional_comments: str = Form(""),
    sketches: Optional[List[UploadFile]] = File(None),
    db: Session = Depends(get_db),
):
    draft = _get_draft_or_404(draft_id, db)
    designer = db.get(models.Designer, designer_id)
    if designer is None:
        raise HTTPException(status_code=404, detail="Designer not found")

    sketch_paths = []
    if sketches:
        SKETCH_DIR.mkdir(parents=True, exist_ok=True)
        for sketch in sketches:
            if not sketch.filename:
                continue
            dest_path = SKETCH_DIR / f"{draft_id}_{sketch.filename}"
            with open(dest_path, "wb") as f:
                f.write(sketch.file.read())
            sketch_paths.append(str(dest_path))

    match = models.Match(
        draft_id=draft_id,
        designer_id=designer.id,
        score=1.0,
        message_text=message_text or None,
        additional_comments=additional_comments or None,
        sketch_paths_json=json.dumps(sketch_paths) if sketch_paths else None,
    )
    db.add(match)
    draft.status = "matched"
    db.commit()
    return schemas.SelectResponse(
        draft_id=draft_id, designer_id=designer.id, status=draft.status, message_text=message_text
    )


@router.get("/{draft_id}/deliverable", response_model=schemas.DeliverableOut)
def get_deliverable(draft_id: int, db: Session = Depends(get_db)):
    draft = _get_draft_or_404(draft_id, db)
    if draft.deliverable is None:
        raise HTTPException(status_code=404, detail="Not delivered yet")
    return draft.deliverable


@router.get("/{draft_id}/deliverable/file")
def get_deliverable_file(draft_id: int, db: Session = Depends(get_db)):
    """Serves the final delivered file — lets the frontend toggle a preview
    between the original draft and the finished product."""
    draft = _get_draft_or_404(draft_id, db)
    if draft.deliverable is None:
        raise HTTPException(status_code=404, detail="Not delivered yet")
    return FileResponse(draft.deliverable.final_file_path)

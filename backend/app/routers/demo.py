from pathlib import Path
from shutil import copyfile
from uuid import uuid4
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from .. import models
from ..database import UPLOAD_ROOT, get_db
from ..services.demo_samples import SAMPLE_CUSTOMER, sample_paths
from .drafts import analyze_draft, generate_brief

router = APIRouter(prefix="/demo", tags=["demo"])


@router.post("/sample")
def load_sample(db: Session = Depends(get_db)):
    existing = db.query(models.Draft).filter_by(customer_name=SAMPLE_CUSTOMER).first()
    if existing:
        return {"draft_id": existing.id}
    paths = sample_paths()
    target = UPLOAD_ROOT / "drafts" / f"{uuid4().hex}_marias-cafe.png"
    target.parent.mkdir(parents=True, exist_ok=True)
    copyfile(paths["original"], target)
    draft = models.Draft(customer_name=SAMPLE_CUSTOMER, file_path=str(target), category="logo",
        authenticity_preference="no_preference", use_case_medium="Paper cup", use_case_size_mm="80x80",
        use_case_format="Print (CMYK)", status="uploaded")
    db.add(draft)
    db.commit()
    db.refresh(draft)
    analyze_draft(draft.id, db)
    generate_brief(draft.id, db)
    return {"draft_id": draft.id}


@router.get("/samples/{kind}/file")
def sample_file(kind: str):
    paths = sample_paths()
    if kind not in paths:
        raise HTTPException(status_code=404, detail="Sample not found")
    path: Path = paths[kind]
    return FileResponse(path, filename=path.name)

from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse

from .services.ai_slop_detector import DetectorUnavailable
from fastapi.middleware.cors import CORSMiddleware

from .database import Base, engine, get_db, UPLOAD_ROOT, migrate_demo_schema
from . import models
from sqlalchemy.orm import Session
from pathlib import Path
import logging
from .routers import designers, drafts, revisions, demo
from .seed import seed


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    migrate_demo_schema()
    seed()
    yield


app = FastAPI(title="HumanTouch API", lifespan=lifespan)

# Local demo only — the frontend dev server runs on a different port.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(drafts.router)
app.include_router(revisions.router)
app.include_router(designers.router)
app.include_router(demo.router)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.exception_handler(DetectorUnavailable)
async def detector_unavailable(request: Request, exc: DetectorUnavailable):
    return JSONResponse(status_code=503, content={"detail": str(exc)})


@app.post("/demo/reset")
def reset_demo(db: Session = Depends(get_db)):
    paths = set()
    drafts = db.query(models.Draft).all()
    for draft in drafts:
        paths.add(draft.file_path)
        for match in draft.matches:
            paths.update(match.sketch_paths)
        for revision in draft.revisions:
            paths.add(revision.file_path)
            paths.update(revision.evidence_paths)
        if draft.deliverable:
            paths.add(draft.deliverable.final_file_path)
        db.delete(draft)
    db.commit()

    # Only remove files owned by demo uploads; keep the roster and model cache.
    upload_root = UPLOAD_ROOT.resolve()
    for name in paths:
        path = Path(name)
        if path.resolve().is_relative_to(upload_root):
            try:
                path.unlink(missing_ok=True)
            except OSError:
                logging.getLogger(__name__).warning("Could not remove demo upload", exc_info=True)
    return {"status": "reset"}

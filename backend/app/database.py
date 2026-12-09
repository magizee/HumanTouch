"""SQLite setup. DATABASE_URL can be overridden (e.g. by tests) via env var."""
import os
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
DATA_DIR = REPO_ROOT / "data"
DATA_DIR.mkdir(exist_ok=True)

DATABASE_URL = os.environ.get("DATABASE_URL", f"sqlite:///{DATA_DIR / 'humantouch.db'}")

# Overridable the same way as DATABASE_URL, so tests can point uploaded files
# at a throwaway tmp_path instead of writing into the real repo's data/ dir.
UPLOAD_ROOT = Path(os.environ.get("UPLOAD_DIR", str(DATA_DIR / "uploads")))

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def migrate_demo_schema():
    """Add the revision assessment to existing local demo databases."""
    from sqlalchemy import inspect, text
    columns = {column["name"] for column in inspect(engine).get_columns("revisions")}
    if "assessment_json" not in columns:
        with engine.begin() as connection:
            connection.execute(text("ALTER TABLE revisions ADD COLUMN assessment_json TEXT"))

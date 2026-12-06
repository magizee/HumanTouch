"""Populate the DB with the mock designer roster used for matching."""
from . import models
from .database import Base, SessionLocal, engine

MOCK_DESIGNERS = [
    {
        "name": "Avery Chen",
        "skills": "print prep,packaging design",
        "portfolio_blurb": "Specializes in packaging and print-ready logo prep.",
    },
    {
        "name": "Jordan Lee",
        "skills": "typography,accessibility",
        "portfolio_blurb": "Focuses on legible type systems and accessible color contrast.",
    },
    {
        "name": "Sam Rivera",
        "skills": "print prep,typography,packaging design",
        "portfolio_blurb": "Full-service logo finishing for print and packaging.",
    },
    {
        "name": "Priya Nair",
        "skills": "accessibility,packaging design",
        "portfolio_blurb": "Inclusive design specialist with packaging experience.",
    },
]


def seed() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if db.query(models.Designer).count() == 0:
            db.add_all(models.Designer(**d) for d in MOCK_DESIGNERS)
            db.commit()
    finally:
        db.close()


if __name__ == "__main__":
    seed()

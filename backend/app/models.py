"""SQLAlchemy models matching the schema in TECH_SPEC.md."""
from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from .database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Draft(Base):
    __tablename__ = "drafts"

    id = Column(Integer, primary_key=True)
    customer_name = Column(String, nullable=True)
    file_path = Column(String, nullable=False)
    use_case_medium = Column(String, nullable=True)
    use_case_size_mm = Column(String, nullable=True)  # "WIDTHxHEIGHT", e.g. "80x80"
    use_case_format = Column(String, nullable=True)
    status = Column(String, nullable=False, default="uploaded")
    created_at = Column(DateTime, default=utcnow)

    flags = relationship("Flag", back_populates="draft", cascade="all, delete-orphan")
    briefs = relationship("Brief", back_populates="draft", cascade="all, delete-orphan")
    matches = relationship("Match", back_populates="draft", cascade="all, delete-orphan")
    revisions = relationship("Revision", back_populates="draft", cascade="all, delete-orphan")
    deliverable = relationship(
        "Deliverable", back_populates="draft", uselist=False, cascade="all, delete-orphan"
    )

    @property
    def selected_designer_id(self) -> int | None:
        """Most recently selected designer, if any — used by the frontend's
        designer inbox to know who a draft is assigned to."""
        if self.matches:
            return self.matches[-1].designer_id
        return None


class Flag(Base):
    __tablename__ = "flags"

    id = Column(Integer, primary_key=True)
    draft_id = Column(Integer, ForeignKey("drafts.id"), nullable=False)
    flag_type = Column(String, nullable=False)  # legibility|resolution|color_mode|contrast|bleed
    detail = Column(String, nullable=False)
    severity = Column(String, nullable=False, default="warning")

    draft = relationship("Draft", back_populates="flags")


class Brief(Base):
    __tablename__ = "briefs"

    id = Column(Integer, primary_key=True)
    draft_id = Column(Integer, ForeignKey("drafts.id"), nullable=False)
    brief_text = Column(String, nullable=False)
    created_at = Column(DateTime, default=utcnow)

    draft = relationship("Draft", back_populates="briefs")


class Designer(Base):
    __tablename__ = "designers"

    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    skills = Column(String, nullable=False, default="")  # comma-separated tags
    portfolio_blurb = Column(String, nullable=True)

    matches = relationship("Match", back_populates="designer")
    revisions = relationship("Revision", back_populates="designer")


class Match(Base):
    __tablename__ = "matches"

    id = Column(Integer, primary_key=True)
    draft_id = Column(Integer, ForeignKey("drafts.id"), nullable=False)
    designer_id = Column(Integer, ForeignKey("designers.id"), nullable=False)
    score = Column(Float, nullable=False)

    draft = relationship("Draft", back_populates="matches")
    designer = relationship("Designer", back_populates="matches")


class Revision(Base):
    __tablename__ = "revisions"

    id = Column(Integer, primary_key=True)
    draft_id = Column(Integer, ForeignKey("drafts.id"), nullable=False)
    designer_id = Column(Integer, ForeignKey("designers.id"), nullable=False)
    file_path = Column(String, nullable=False)
    ai_check_result = Column(String, nullable=True)  # pass|fail
    ai_check_confidence = Column(Float, nullable=True)
    submitted_at = Column(DateTime, default=utcnow)

    draft = relationship("Draft", back_populates="revisions")
    designer = relationship("Designer", back_populates="revisions")


class Deliverable(Base):
    __tablename__ = "deliverables"

    id = Column(Integer, primary_key=True)
    draft_id = Column(Integer, ForeignKey("drafts.id"), nullable=False, unique=True)
    final_file_path = Column(String, nullable=False)
    delivered_at = Column(DateTime, default=utcnow)

    draft = relationship("Draft", back_populates="deliverable")

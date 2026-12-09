"""SQLAlchemy models matching the schema in TECH_SPEC.md."""
import json
from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from .database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Draft(Base):
    __tablename__ = "drafts"

    id = Column(Integer, primary_key=True)
    customer_name = Column(String, nullable=True)
    file_path = Column(String, nullable=False)
    category = Column(String, nullable=False, default="logo")  # logo|emblem|tshirt|website
    authenticity_preference = Column(String, nullable=False, default="no_preference")
    # human_made|ai_assisted_ok|no_preference — the buyer's choice at order time
    use_case_medium = Column(String, nullable=True)
    use_case_size_mm = Column(String, nullable=True)  # "WIDTHxHEIGHT", e.g. "80x80"
    use_case_format = Column(String, nullable=True)
    status = Column(String, nullable=False, default="uploaded")
    overall_score = Column(Integer, nullable=True)
    dimension_scores_json = Column(String, nullable=True)  # {"resolution": 82, ...}
    created_at = Column(DateTime, default=utcnow)

    flags = relationship("Flag", back_populates="draft", cascade="all, delete-orphan")
    briefs = relationship("Brief", back_populates="draft", cascade="all, delete-orphan")
    matches = relationship("Match", back_populates="draft", cascade="all, delete-orphan")
    revisions = relationship("Revision", back_populates="draft", cascade="all, delete-orphan")
    deliverable = relationship(
        "Deliverable", back_populates="draft", uselist=False, cascade="all, delete-orphan"
    )

    @property
    def latest_assessment(self) -> dict:
        latest = max(self.revisions, key=lambda revision: revision.id, default=None)
        return latest.assessment if latest else {}

    @property
    def selected_designer_id(self) -> int | None:
        """Most recently selected designer, if any — used by the frontend's
        designer inbox to know who a draft is assigned to."""
        if self.matches:
            return self.matches[-1].designer_id
        return None

    @property
    def message_text(self) -> str | None:
        if self.matches:
            return self.matches[-1].message_text
        return None

    @property
    def dimension_scores(self) -> dict:
        if not self.dimension_scores_json:
            return {}
        return json.loads(self.dimension_scores_json)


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
    role = Column(String, nullable=False, default="")
    rating = Column(Float, nullable=False, default=4.5)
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
    message_text = Column(String, nullable=True)
    additional_comments = Column(String, nullable=True)
    sketch_paths_json = Column(String, nullable=True)  # ["path1", "path2"]

    draft = relationship("Draft", back_populates="matches")
    designer = relationship("Designer", back_populates="matches")

    @property
    def sketch_paths(self) -> list[str]:
        if not self.sketch_paths_json:
            return []
        return json.loads(self.sketch_paths_json)


class Revision(Base):
    __tablename__ = "revisions"

    id = Column(Integer, primary_key=True)
    draft_id = Column(Integer, ForeignKey("drafts.id"), nullable=False)
    designer_id = Column(Integer, ForeignKey("designers.id"), nullable=False)
    file_path = Column(String, nullable=False)
    ai_check_result = Column(String, nullable=True)  # pass|fail — used when authenticity_preference != human_made
    ai_check_confidence = Column(Float, nullable=True)

    # Used when the buyer asked for human-made work:
    evidence_paths_json = Column(String, nullable=True)  # freelancer's sketches/layered files/edit history
    evidence_match_score = Column(Float, nullable=True)
    review_status = Column(String, nullable=True)  # verified|pending_review|approved|rejected

    assessment_json = Column(String, nullable=True)
    submitted_at = Column(DateTime, default=utcnow)

    draft = relationship("Draft", back_populates="revisions")
    designer = relationship("Designer", back_populates="revisions")

    @property
    def assessment(self) -> dict:
        return json.loads(self.assessment_json) if self.assessment_json else {}

    @property
    def evidence_paths(self) -> list[str]:
        if not self.evidence_paths_json:
            return []
        return json.loads(self.evidence_paths_json)


class Deliverable(Base):
    __tablename__ = "deliverables"

    id = Column(Integer, primary_key=True)
    draft_id = Column(Integer, ForeignKey("drafts.id"), nullable=False, unique=True)
    final_file_path = Column(String, nullable=False)
    verified_badge = Column(Boolean, nullable=False, default=False)
    delivered_at = Column(DateTime, default=utcnow)

    draft = relationship("Draft", back_populates="deliverable")

"""Pydantic request/response schemas."""
from datetime import datetime
from typing import Dict, List, Optional

from pydantic import BaseModel, ConfigDict


class DraftCreateResponse(BaseModel):
    id: int
    status: str

    model_config = ConfigDict(from_attributes=True)


class FlagOut(BaseModel):
    id: int
    flag_type: str
    detail: str
    severity: str

    model_config = ConfigDict(from_attributes=True)


class DraftOut(BaseModel):
    id: int
    customer_name: Optional[str] = None
    category: str
    authenticity_preference: str
    use_case_medium: Optional[str] = None
    use_case_size_mm: Optional[str] = None
    use_case_format: Optional[str] = None
    status: str
    created_at: datetime
    selected_designer_id: Optional[int] = None
    overall_score: Optional[int] = None
    dimension_scores: Dict[str, int] = {}
    latest_assessment: dict = {}
    message_text: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class BriefOut(BaseModel):
    id: int
    brief_text: str

    model_config = ConfigDict(from_attributes=True)


class DesignerOut(BaseModel):
    id: int
    name: str
    role: str
    rating: float
    skills: str
    portfolio_blurb: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class MatchOut(BaseModel):
    explanation: str = ""
    designer: DesignerOut
    score: float


class AnalyzeResponse(BaseModel):
    draft_id: int
    flags: List[FlagOut]
    overall_score: int
    dimension_scores: Dict[str, int]
    matches: List[MatchOut]


class MessageDraftOut(BaseModel):
    message_text: str


class SelectResponse(BaseModel):
    draft_id: int
    designer_id: int
    status: str
    message_text: Optional[str] = None


class RevisionOut(BaseModel):
    assessment: dict = {}
    id: int
    draft_id: int
    designer_id: int
    ai_check_result: Optional[str] = None
    ai_check_confidence: Optional[float] = None
    evidence_match_score: Optional[float] = None
    review_status: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class CheckResult(BaseModel):
    ai_likelihood: Optional[int] = None
    revision_id: int
    result: str
    confidence: float
    draft_status: str
    review_status: Optional[str] = None
    evidence_match_score: Optional[float] = None


class ReviewDecision(BaseModel):
    approve: bool
    notes: str = ""
    reason: str = ""


class DeliverableOut(BaseModel):
    draft_id: int
    final_file_path: str
    delivered_at: datetime
    verified_badge: bool = False

    model_config = ConfigDict(from_attributes=True)


class RevisionReviewOut(RevisionOut):
    designer_name: str
    ai_likelihood: Optional[float] = None
    submitted_at: datetime
    evidence_count: int
    original_score: Optional[int] = None
    final_score: Optional[int] = None

"""Pydantic request/response schemas."""
from datetime import datetime
from typing import List, Optional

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
    use_case_medium: Optional[str] = None
    use_case_size_mm: Optional[str] = None
    use_case_format: Optional[str] = None
    status: str
    created_at: datetime
    selected_designer_id: Optional[int] = None

    model_config = ConfigDict(from_attributes=True)


class AnalyzeResponse(BaseModel):
    draft_id: int
    flags: List[FlagOut]


class BriefOut(BaseModel):
    id: int
    brief_text: str

    model_config = ConfigDict(from_attributes=True)


class DesignerOut(BaseModel):
    id: int
    name: str
    skills: str
    portfolio_blurb: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class MatchOut(BaseModel):
    designer: DesignerOut
    score: float


class SelectDesignerRequest(BaseModel):
    designer_id: int


class RevisionOut(BaseModel):
    id: int
    draft_id: int
    designer_id: int
    ai_check_result: Optional[str] = None
    ai_check_confidence: Optional[float] = None

    model_config = ConfigDict(from_attributes=True)


class CheckResult(BaseModel):
    revision_id: int
    result: str
    confidence: float
    draft_status: str


class DeliverableOut(BaseModel):
    draft_id: int
    final_file_path: str
    delivered_at: datetime

    model_config = ConfigDict(from_attributes=True)

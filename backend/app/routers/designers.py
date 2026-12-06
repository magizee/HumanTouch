from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db

router = APIRouter(prefix="/designers", tags=["designers"])


@router.get("", response_model=List[schemas.DesignerOut])
def list_designers(db: Session = Depends(get_db)):
    return db.query(models.Designer).all()

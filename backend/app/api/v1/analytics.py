from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models import User
from app.schemas.analytics import AnalyticsSummary
from app.services import analytics_service

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/summary", response_model=AnalyticsSummary)
def get_summary(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Your usage statistics: totals, top languages/topics, 14-day activity, recent questions."""
    return analytics_service.summary(db, current_user.id)

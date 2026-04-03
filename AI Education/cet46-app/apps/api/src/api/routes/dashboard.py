from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from src.api.middleware.auth_guard import get_current_user
from src.infra.db.session import get_db
from src.modules.dashboard.service import dashboard_service
from src.schemas.auth import UserPublic
from src.schemas.dashboard import WeeklySummaryResponse


router = APIRouter(prefix="/dashboard")


@router.get("/weekly-summary", response_model=WeeklySummaryResponse)
def weekly_summary(
    current_user: UserPublic = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WeeklySummaryResponse:
    return dashboard_service.weekly_summary(db, user_id=current_user.user_id)

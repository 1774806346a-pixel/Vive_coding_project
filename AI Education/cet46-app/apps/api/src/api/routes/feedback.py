from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from src.api.middleware.auth_guard import get_current_user
from src.infra.db.session import get_db
from src.modules.feedback.service import feedback_service
from src.schemas.auth import UserPublic
from src.schemas.feedback import FeedbackSubmitRequest, FeedbackSubmitResponse


router = APIRouter(prefix="/feedback")


@router.post("/ai-output", response_model=FeedbackSubmitResponse)
def submit_ai_feedback(
    payload: FeedbackSubmitRequest,
    current_user: UserPublic = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FeedbackSubmitResponse:
    return feedback_service.submit_feedback(db, user_id=current_user.user_id, payload=payload)

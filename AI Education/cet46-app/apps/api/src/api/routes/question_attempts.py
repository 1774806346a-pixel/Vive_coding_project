from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from src.api.middleware.auth_guard import get_current_user
from src.infra.db.session import get_db
from src.modules.attempts.service import attempts_service
from src.schemas.attempts import SubmitAttemptRequest, SubmitAttemptResponse
from src.schemas.auth import UserPublic


router = APIRouter()


@router.post("/question-attempts", response_model=SubmitAttemptResponse)
def submit_attempt(
    payload: SubmitAttemptRequest,
    current_user: UserPublic = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SubmitAttemptResponse:
    return attempts_service.submit_attempt(db, user_id=current_user.user_id, payload=payload)

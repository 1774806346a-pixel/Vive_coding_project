from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from src.api.middleware.auth_guard import get_current_user
from src.api.middleware.error_handler import ApiException
from src.infra.db.session import get_db
from src.modules.users.service import users_service
from src.schemas.auth import UserPublic
from src.schemas.profile import ProfileGoalUpsertRequest, ProfileGoalUpsertResponse


router = APIRouter(prefix="/profile")


@router.put("/goal", response_model=ProfileGoalUpsertResponse)
def upsert_goal(
    payload: ProfileGoalUpsertRequest,
    current_user: UserPublic = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProfileGoalUpsertResponse:
    try:
        return users_service.upsert_goal(db, user_id=current_user.user_id, payload=payload)
    except ValueError as exc:
        raise ApiException(code="NOT_FOUND_USER", message=str(exc), status_code=404) from exc

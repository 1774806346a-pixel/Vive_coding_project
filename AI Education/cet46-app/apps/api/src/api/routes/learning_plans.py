from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from src.api.middleware.auth_guard import get_current_user
from src.api.middleware.error_handler import ApiException
from src.infra.db.session import get_db
from src.modules.learning_plans.service import learning_plans_service
from src.schemas.auth import UserPublic
from src.schemas.learning_plans import GenerateLearningPlanRequest, LearningPlanResponse


router = APIRouter(prefix="/learning-plans")


@router.post("/generate", response_model=LearningPlanResponse)
def generate_plan(
    payload: GenerateLearningPlanRequest,
    current_user: UserPublic = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LearningPlanResponse:
    return learning_plans_service.generate_plan(db, user_id=current_user.user_id, payload=payload)


@router.get("/current", response_model=LearningPlanResponse)
def current_plan(
    current_user: UserPublic = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LearningPlanResponse:
    plan = learning_plans_service.current_plan(db, user_id=current_user.user_id)
    if plan is None:
        raise ApiException(
            code="NOT_FOUND_ACTIVE_PLAN",
            message="No active learning plan",
            status_code=404,
        )
    return plan

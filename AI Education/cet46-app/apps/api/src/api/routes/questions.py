from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from src.api.middleware.auth_guard import get_current_user
from src.infra.db.session import get_db
from src.modules.questions.service import questions_service
from src.schemas.auth import UserPublic
from src.schemas.common import Difficulty, ExamType, QuestionType
from src.schemas.questions import QuestionsListResponse


router = APIRouter()


@router.get("/questions", response_model=QuestionsListResponse)
def list_questions(
    exam_type: ExamType = Query(...),
    question_type: QuestionType = Query(...),
    difficulty: Difficulty = Query(...),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=50),
    _: UserPublic = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> QuestionsListResponse:
    return questions_service.query_questions(
        db,
        exam_type=exam_type,
        question_type=question_type,
        difficulty=difficulty,
        page=page,
        page_size=page_size,
    )

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from models.ai_interaction import AIInteraction
from models.enums import AITaskType
from models.question_attempt import QuestionAttempt
from src.api.middleware.auth_guard import get_current_user
from src.api.middleware.error_handler import ApiException
from src.infra.db.session import get_db
from src.modules.ai.runtime import get_default_orchestrator
from src.modules.questions.service import questions_service
from src.modules.ai.types import TaskType
from src.schemas.auth import UserPublic
from src.schemas.explanations import ExplanationRequest, ExplanationResponse


router = APIRouter(prefix="/ai")


@router.post("/explanations", response_model=ExplanationResponse)
async def create_explanation(
    payload: ExplanationRequest,
    current_user: UserPublic = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ExplanationResponse:
    attempt = db.get(QuestionAttempt, int(payload.attempt_id))
    question = questions_service.get_question(db, payload.question_id)
    if attempt is None or question is None:
        raise ApiException(code="NOT_FOUND_EXPLANATION_CONTEXT", message="Question or attempt not found", status_code=404)

    orchestrator = get_default_orchestrator()
    result = await orchestrator.run(
        task_type=TaskType.QUESTION_EXPLANATION,
        payload={
            **payload.model_dump(exclude_none=True),
            "question_subtype": question.question_subtype or "reading_mcq",
            "passage": question.passage,
            "answer_key": question.answer_key,
            "reference_answer": question.reference_answer,
            "key_points": (question.key_points_json or {}).get("key_points", []),
            "user_answer": attempt.user_answer,
            "is_correct": attempt.is_correct,
            "mistake_tag": attempt.mistake_tag,
        },
        trace_id=f"exp_{payload.attempt_id}",
    )

    interaction = AIInteraction(
        id=(db.scalar(select(func.max(AIInteraction.id))) or 0) + 1,
        tenant_id=0,
        user_id=int(current_user.user_id),
        task_type=AITaskType.EXPLANATION,
        target_type="question_attempt",
        target_id=int(payload.attempt_id.split("_")[-1]) if payload.attempt_id.split("_")[-1].isdigit() else None,
        prompt_version=result.trace.prompt_version,
        model_route=result.trace.model_route,
        retrieval_version=result.trace.retrieval_version,
        confidence=result.trace.confidence,
        latency_ms=result.trace.latency_ms,
        trace_id=result.trace.trace_id,
    )
    db.add(interaction)
    db.commit()
    db.refresh(interaction)

    return ExplanationResponse(
        explanation_id=str(interaction.id),
        confidence=float(result.trace.confidence or 0.0),
        summary=result.output["summary"],
        steps=list(result.output["steps"]),
        mistake_analysis=result.output["mistake_analysis"],
        next_action=result.output["next_action"],
        degraded=result.status.value == "degraded" or result.trace.fallback_used,
    )

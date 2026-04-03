from __future__ import annotations

from decimal import Decimal

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from models.ai_interaction import AIInteraction
from models.assessment_result import AssessmentResult
from models.enums import AITaskType, AssessmentStatus, SubmissionSource
from models.writing_submission import WritingSubmission
from src.api.middleware.auth_guard import get_current_user
from src.api.middleware.error_handler import ApiException
from src.infra.db.session import get_db
from src.jobs.assessment_worker import AssessmentTask, AssessmentWorker
from src.modules.ai.runtime import get_default_orchestrator
from src.modules.ai.types import TaskType
from src.modules.questions.service import questions_service
from src.schemas.assessments import (
    AssessmentResultResponse,
    AssessmentSubmitResponse,
    WritingAssessmentSubmitRequest,
)
from src.schemas.auth import UserPublic


router = APIRouter(prefix="/assessments")


class _AssessmentRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    async def mark_running(self, assessment_id: str) -> None:
        row = self.db.get(AssessmentResult, int(assessment_id))
        if row:
            row.status = AssessmentStatus.RUNNING
            self.db.commit()

    async def save_result(
        self,
        assessment_id: str,
        *,
        status: str,
        output: dict,
        confidence: float | None,
        prompt_version: str,
        model_route: str,
        fallback_used: bool,
        reasons: list[str],
    ) -> None:
        row = self.db.get(AssessmentResult, int(assessment_id))
        if not row:
            return
        row.status = AssessmentStatus(status)
        row.prompt_version = prompt_version
        row.model_route = model_route
        row.confidence = Decimal(str(confidence)) if confidence is not None else None
        row.score_band = Decimal(str(output.get("score_band"))) if output.get("score_band") is not None else None
        row.result_json = output
        row.needs_review = status == AssessmentStatus.REVIEW_REQUIRED.value
        row.error_code = reasons[0] if reasons else None
        self.db.commit()


class _BadcaseSink:
    def __init__(self, db: Session, user_id: int) -> None:
        self.db = db
        self.user_id = user_id

    async def record(self, category: str, payload: dict) -> None:
        self.db.add(
            AIInteraction(
                id=(self.db.scalar(select(func.max(AIInteraction.id))) or 0) + 1,
                tenant_id=0,
                user_id=self.user_id,
                task_type=AITaskType.WRITING_SCORE,
                target_type=category,
                target_id=payload.get("assessment_id"),
                prompt_version=payload.get("prompt_version"),
                model_route=payload.get("model_route"),
                trace_id=payload.get("trace_id"),
            )
        )
        self.db.commit()


@router.post("/writing", response_model=AssessmentSubmitResponse)
async def submit_writing_assessment(
    payload: WritingAssessmentSubmitRequest,
    current_user: UserPublic = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AssessmentSubmitResponse:
    question = questions_service.get_question(db, payload.question_id)
    if question is None or question.question_type.value != "writing":
        raise ApiException(
            code="NOT_FOUND_WRITING_QUESTION",
            message="Writing question not found",
            status_code=404,
        )

    submission = db.scalar(
        select(WritingSubmission).where(
            WritingSubmission.user_id == int(current_user.user_id),
            WritingSubmission.idempotency_key == payload.idempotency_key,
        )
    )
    if submission is None:
        excerpt = payload.submission_text[:300]
        submission = WritingSubmission(
            id=(db.scalar(select(func.max(WritingSubmission.id))) or 0) + 1,
            tenant_id=0,
            user_id=int(current_user.user_id),
            prompt_id=payload.question_id,
            submission_text_ref=f"inline://question/{payload.question_id}",
            submission_excerpt=excerpt,
            source=SubmissionSource(payload.source),
            word_count=len(payload.submission_text.split()),
            idempotency_key=payload.idempotency_key,
        )
        db.add(submission)
        db.flush()

        assessment = AssessmentResult(
            id=(db.scalar(select(func.max(AssessmentResult.id))) or 0) + 1,
            tenant_id=0,
            submission_type="writing",
            submission_id=submission.id,
            status=AssessmentStatus.QUEUED,
            result_version=1,
            needs_review=False,
        )
        db.add(assessment)
        db.commit()
        db.refresh(assessment)
    else:
        assessment = db.scalar(
            select(AssessmentResult)
            .where(AssessmentResult.submission_id == submission.id)
            .order_by(AssessmentResult.result_version.desc())
        )

    worker = AssessmentWorker(
        orchestrator=get_default_orchestrator(),
        repository=_AssessmentRepository(db),
        badcase_sink=_BadcaseSink(db, int(current_user.user_id)),
    )
    await worker.process(
        AssessmentTask(
            assessment_id=str(assessment.id),
            task_type=TaskType.WRITING_SCORE,
            payload={
                "question_id": payload.question_id,
                "question_stem": question.stem,
                "question_passage": question.passage,
                "reference_answer": question.reference_answer,
                "key_points": (question.key_points_json or {}).get("key_points", []),
                "submission_text": payload.submission_text,
                "source": payload.source,
            },
            trace_id=f"assessment_{assessment.id}",
        )
    )
    db.refresh(assessment)
    return AssessmentSubmitResponse(assessment_id=str(assessment.id), status=assessment.status.value)


@router.get("/{assessment_id}", response_model=AssessmentResultResponse)
def get_assessment_result(
    assessment_id: str,
    current_user: UserPublic = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AssessmentResultResponse:
    row = db.get(AssessmentResult, int(assessment_id))
    if row is None:
        raise ValueError("Assessment not found")
    result_json = row.result_json or {}
    dimensions = result_json.get("dimensions")
    return AssessmentResultResponse(
        assessment_id=str(row.id),
        status=row.status.value,
        score_band=float(row.score_band) if row.score_band is not None else None,
        confidence=float(row.confidence) if row.confidence is not None else None,
        dimensions={k: float(v) for k, v in dimensions.items()} if isinstance(dimensions, dict) else None,
        issues=list(result_json.get("issues", [])),
        revision_suggestions=list(result_json.get("revision_suggestions", [])),
        needs_review=row.needs_review,
        result_version=row.result_version,
    )

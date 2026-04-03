from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from models.mistake_book import MistakeBook
from models.question_attempt import QuestionAttempt
from src.api.middleware.error_handler import ApiException
from src.modules.questions.service import questions_service
from src.schemas.attempts import SubmitAttemptRequest, SubmitAttemptResponse


MISTAKE_TAGS = ["审题偏差", "词汇理解错误", "语法判断偏差", "逻辑推断错误"]


class AttemptsService:
    def submit_attempt(self, db: Session, *, user_id: str, payload: SubmitAttemptRequest) -> SubmitAttemptResponse:
        question = questions_service.get_question(db, payload.question_id)
        if question is None:
            raise ApiException(
                code="NOT_FOUND_QUESTION",
                message="Question not found",
                status_code=404,
            )

        key_points = list((question.key_points_json or {}).get("key_points", []))
        covered_key_points: list[str] = []
        missed_key_points: list[str] = []
        score: float | None = None
        expected_key_points = key_points

        if (question.question_subtype or "reading_mcq") == "reading_short_answer":
            score, covered_key_points, missed_key_points = self._evaluate_short_answer(payload.user_answer, key_points)
            is_correct = score >= 0.67
        else:
            is_correct = payload.user_answer.strip().upper() == question.answer_key.strip().upper()

        mistake_tag = None if is_correct else MISTAKE_TAGS[int(user_id) % len(MISTAKE_TAGS)]
        record = QuestionAttempt(
            id=(db.scalar(select(func.max(QuestionAttempt.id))) or 0) + 1,
            tenant_id=0,
            user_id=int(user_id),
            question_id=question.id,
            user_answer=payload.user_answer,
            is_correct=is_correct,
            elapsed_seconds=payload.elapsed_seconds,
            mistake_tag=mistake_tag,
        )
        db.add(record)
        db.flush()

        if not is_correct:
            db.add(
                MistakeBook(
                    id=(db.scalar(select(func.max(MistakeBook.id))) or 0) + 1,
                    tenant_id=0,
                    user_id=int(user_id),
                    question_attempt_id=record.id,
                    mistake_tag=mistake_tag,
                    retry_status="new",
                )
            )

        db.commit()
        db.refresh(record)
        return SubmitAttemptResponse(
            attempt_id=str(record.id),
            question_subtype=question.question_subtype or "reading_mcq",
            is_correct=is_correct,
            correct_answer=question.reference_answer or question.answer_key,
            mistake_tag=mistake_tag or "none",
            mistake_book_added=not is_correct,
            score=score,
            covered_key_points=covered_key_points,
            missed_key_points=missed_key_points,
            expected_key_points=expected_key_points,
        )

    @staticmethod
    def _evaluate_short_answer(user_answer: str, key_points: list[str]) -> tuple[float, list[str], list[str]]:
        """
        Score the answer by checking each key point (and its synonyms) against the submitted text.
        """
        normalized = user_answer.lower()
        covered: list[str] = []
        missed: list[str] = []
        for point in key_points:
            synonyms = [token.strip() for token in str(point).lower().split(" / ") if token.strip()]
            if any(token in normalized for token in synonyms):
                covered.append(point)
            else:
                missed.append(point)
        denominator = max(1, len(key_points))
        score = round(len(covered) / denominator, 2)
        return score, covered, missed


attempts_service = AttemptsService()

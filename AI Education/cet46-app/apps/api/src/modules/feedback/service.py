from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from models.feedback_item import FeedbackItem
from src.schemas.feedback import FeedbackSubmitRequest, FeedbackSubmitResponse


class FeedbackService:
    def submit_feedback(self, db: Session, *, user_id: str, payload: FeedbackSubmitRequest) -> FeedbackSubmitResponse:
        record = FeedbackItem(
            id=(db.scalar(select(func.max(FeedbackItem.id))) or 0) + 1,
            tenant_id=0,
            user_id=int(user_id),
            target_type=payload.target_type.value,
            target_id=int(payload.target_id) if payload.target_id.isdigit() else 0,
            feedback_type=payload.feedback_type.value,
            comment=payload.comment,
            status="queued_for_review",
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        return FeedbackSubmitResponse(feedback_id=str(record.id), status=record.status)


feedback_service = FeedbackService()

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from models.enums import ExamType as DBExamType
from models.enums import UserRole, UserStatus
from models.user import User
from models.user_exam_profile import UserExamProfile
from src.schemas.auth import UserPublic
from src.schemas.profile import ProfileGoalUpsertRequest, ProfileGoalUpsertResponse


class UsersService:
    def create_user(self, db: Session, *, email: str, password_hash: str) -> User:
        next_id = (db.scalar(select(func.max(User.id))) or 0) + 1
        user = User(
            id=next_id,
            tenant_id=0,
            email=email.lower(),
            password_hash=password_hash,
            role=UserRole.STUDENT,
            status=UserStatus.ACTIVE,
            profile_completed=False,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        return user

    def get_user_by_email(self, db: Session, email: str) -> User | None:
        return db.scalar(select(User).where(User.email == email.lower()))

    def get_user_by_id(self, db: Session, user_id: str | int) -> User | None:
        try:
            resolved = int(user_id)
        except (TypeError, ValueError):
            return None
        return db.get(User, resolved)

    def get_public_user(self, db: Session, user_id: str | int) -> UserPublic | None:
        user = self.get_user_by_id(db, user_id)
        if user is None:
            return None
        return UserPublic(
            user_id=str(user.id),
            email=user.email,
            role=user.role.value,
            tenant_id=str(user.tenant_id),
            profile_completed=user.profile_completed,
        )

    def upsert_goal(
        self,
        db: Session,
        *,
        user_id: str,
        payload: ProfileGoalUpsertRequest,
    ) -> ProfileGoalUpsertResponse:
        now = datetime.now(timezone.utc)
        user = self.get_user_by_id(db, user_id)
        if user is None:
            raise ValueError("User not found")

        existing = db.scalar(
            select(UserExamProfile).where(
                UserExamProfile.user_id == user.id,
                UserExamProfile.exam_type == DBExamType(payload.exam_type.value),
            )
        )
        if existing is None:
            existing = UserExamProfile(
                id=(db.scalar(select(func.max(UserExamProfile.id))) or 0) + 1,
                user_id=user.id,
                exam_type=DBExamType(payload.exam_type.value),
                target_score=payload.target_score,
                exam_date=payload.exam_date,
                daily_minutes=payload.daily_minutes,
                current_level=None,
            )
            db.add(existing)
        else:
            existing.target_score = payload.target_score
            existing.exam_date = payload.exam_date
            existing.daily_minutes = payload.daily_minutes

        user.profile_completed = True
        db.commit()
        db.refresh(existing)
        return ProfileGoalUpsertResponse(
            profile_id=str(existing.id),
            updated_at=existing.updated_at or now,
        )


users_service = UsersService()

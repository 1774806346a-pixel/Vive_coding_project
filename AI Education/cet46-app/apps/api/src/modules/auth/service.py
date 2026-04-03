from __future__ import annotations

import hashlib
import secrets

from sqlalchemy.orm import Session

from src.api.middleware.error_handler import ApiException
from src.modules.users.service import users_service
from src.schemas.auth import LoginRequest, LoginResponse, RegisterRequest, RegisterResponse, UserPublic


class AuthService:
    def __init__(self) -> None:
        self._token_to_user_id: dict[str, str] = {}
        self._demo_email = "student@example.com"
        self._demo_password = "demo-pass-123"

    @staticmethod
    def _hash_password(password: str) -> str:
        # TODO: replace this placeholder with Argon2/Bcrypt in data/security layer.
        return hashlib.sha256(password.encode("utf-8")).hexdigest()

    def register(self, db: Session, payload: RegisterRequest) -> RegisterResponse:
        existing = users_service.get_user_by_email(db, payload.email)
        if existing is not None:
            raise ApiException(
                code="CONFLICT_EMAIL_EXISTS",
                message="Email already exists",
                status_code=409,
            )

        user = users_service.create_user(
            db,
            email=payload.email,
            password_hash=self._hash_password(payload.password),
        )
        access_token = self._issue_token(str(user.id))
        refresh_token = self._issue_token(str(user.id), prefix="rft")
        return RegisterResponse(
            user_id=str(user.id),
            access_token=access_token,
            refresh_token=refresh_token,
        )

    def login(self, db: Session, payload: LoginRequest) -> LoginResponse:
        self._ensure_demo_user(db)
        user = users_service.get_user_by_email(db, payload.email)
        if user is None or user.password_hash != self._hash_password(payload.password):
            raise ApiException(
                code="UNAUTHORIZED_INVALID_CREDENTIALS",
                message="Email or password is incorrect",
                status_code=401,
            )
        return LoginResponse(
            user_id=str(user.id),
            access_token=self._issue_token(str(user.id)),
            refresh_token=self._issue_token(str(user.id), prefix="rft"),
        )

    def _ensure_demo_user(self, db: Session) -> None:
        existing = users_service.get_user_by_email(db, self._demo_email)
        if existing is not None:
            return
        users_service.create_user(
            db,
            email=self._demo_email,
            password_hash=self._hash_password(self._demo_password),
        )

    def _issue_token(self, user_id: str, prefix: str = "atk") -> str:
        token = f"{prefix}_{secrets.token_hex(20)}"
        self._token_to_user_id[token] = user_id
        return token

    def get_current_user(self, db: Session, token: str) -> UserPublic | None:
        user_id = self._token_to_user_id.get(token)
        if user_id is None:
            return None
        return users_service.get_public_user(db, user_id)


auth_service = AuthService()

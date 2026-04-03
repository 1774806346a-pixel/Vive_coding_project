from __future__ import annotations

from fastapi import Depends, Header
from sqlalchemy.orm import Session

from src.api.middleware.error_handler import ApiException
from src.infra.db.session import get_db
from src.modules.auth.service import auth_service
from src.schemas.auth import UserPublic


def get_bearer_token(authorization: str | None = Header(default=None)) -> str:
    if not authorization:
        raise ApiException(
            code="UNAUTHORIZED",
            message="Missing Authorization header",
            status_code=401,
        )
    parts = authorization.split(" ", 1)
    if len(parts) != 2 or parts[0].lower() != "bearer" or not parts[1].strip():
        raise ApiException(
            code="UNAUTHORIZED",
            message="Invalid Authorization header",
            status_code=401,
        )
    return parts[1].strip()


def get_current_user(token: str = Depends(get_bearer_token), db: Session = Depends(get_db)) -> UserPublic:
    user = auth_service.get_current_user(db, token)
    if user is None:
        raise ApiException(
            code="UNAUTHORIZED",
            message="Token expired or invalid",
            status_code=401,
        )
    return user

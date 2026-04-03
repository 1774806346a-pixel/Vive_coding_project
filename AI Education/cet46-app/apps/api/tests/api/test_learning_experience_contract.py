from __future__ import annotations

import uuid
from datetime import UTC, date, datetime, timedelta

from fastapi.testclient import TestClient

from infra.db.base import Base
from infra.db.session import SessionLocal
from src.main import app


def _reset_db() -> None:
    bind = SessionLocal.kw["bind"]
    Base.metadata.drop_all(bind=bind)
    Base.metadata.create_all(bind=bind)


def _register(client: TestClient) -> str:
    email = f"student-{uuid.uuid4().hex[:8]}@example.com"
    response = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "demo-pass-123"},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def _current_week_range() -> str:
    today = datetime.now(UTC).date()
    week_start = today - timedelta(days=today.weekday())
    week_end = week_start + timedelta(days=6)
    return f"{week_start.isoformat()}/{week_end.isoformat()}"


def test_learning_plan_generation_is_stable_and_uses_weakness_order() -> None:
    _reset_db()
    with TestClient(app) as client:
        token = _register(client)
        headers = {"Authorization": f"Bearer {token}"}
        payload = {
            "exam_type": "cet6",
            "daily_minutes": 60,
            "weakness_tags": ["writing", "translation"],
        }

        first = client.post("/api/v1/learning-plans/generate", headers=headers, json=payload)
        assert first.status_code == 200
        second = client.post("/api/v1/learning-plans/generate", headers=headers, json=payload)
        assert second.status_code == 200

        first_plan = first.json()
        second_plan = second.json()

        assert first_plan["weeks"][0]["focus"] == second_plan["weeks"][0]["focus"]
        assert first_plan["weeks"][0]["tasks"] == second_plan["weeks"][0]["tasks"]
        assert "writing" in first_plan["weeks"][0]["focus"].lower()


def test_weekly_summary_uses_current_week_and_recent_reading_signal() -> None:
    _reset_db()
    with TestClient(app) as client:
        token = _register(client)
        headers = {"Authorization": f"Bearer {token}"}

        plan = client.post(
            "/api/v1/learning-plans/generate",
            headers=headers,
            json={
                "exam_type": "cet6",
                "daily_minutes": 45,
                "weakness_tags": ["writing", "translation"],
            },
        )
        assert plan.status_code == 200

        questions = client.get(
            "/api/v1/questions",
            headers=headers,
            params={
                "exam_type": "cet6",
                "question_type": "reading",
                "difficulty": "medium",
                "page": 1,
                "page_size": 20,
            },
        )
        assert questions.status_code == 200
        question_id = questions.json()["items"][0]["question_id"]

        attempt = client.post(
            "/api/v1/question-attempts",
            headers=headers,
            json={
                "question_id": question_id,
                "user_answer": "Z",
                "elapsed_seconds": 34,
            },
        )
        assert attempt.status_code == 200
        assert attempt.json()["is_correct"] is False

        summary = client.get("/api/v1/dashboard/weekly-summary", headers=headers)
        assert summary.status_code == 200
        payload = summary.json()

        assert payload["week_range"] == _current_week_range()
        assert "reading" in payload["weakness_tags"]

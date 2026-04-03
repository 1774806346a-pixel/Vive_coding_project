from __future__ import annotations

import uuid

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


def test_ai_explanation_route_returns_structured_payload() -> None:
    _reset_db()
    with TestClient(app) as client:
        token = _register(client)
        headers = {"Authorization": f"Bearer {token}"}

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
        question_id = questions.json()["items"][0]["question_id"]
        attempt = client.post(
            "/api/v1/question-attempts",
            headers=headers,
            json={"question_id": question_id, "user_answer": "B", "elapsed_seconds": 21},
        )
        attempt_id = attempt.json()["attempt_id"]

        response = client.post(
            "/api/v1/ai/explanations",
            headers=headers,
            json={
                "attempt_id": attempt_id,
                "question_id": question_id,
                "mode": "step_by_step",
                "follow_up_question": "Why is B incorrect?",
            },
        )
        assert response.status_code == 200
        payload = response.json()
        assert payload["summary"]
        assert payload["steps"]
        assert "degraded" in payload


def test_assessment_submit_and_get_flow() -> None:
    _reset_db()
    with TestClient(app) as client:
        token = _register(client)
        headers = {"Authorization": f"Bearer {token}"}

        questions = client.get(
            "/api/v1/questions",
            headers=headers,
            params={
                "exam_type": "cet6",
                "question_type": "writing",
                "difficulty": "medium",
                "page": 1,
                "page_size": 20,
            },
        )
        assert questions.status_code == 200
        question_items = questions.json()["items"]
        assert question_items
        question_id = question_items[0]["question_id"]

        submit = client.post(
            "/api/v1/assessments/writing",
            headers=headers,
            json={
                "question_id": question_id,
                "submission_text": "The importance of discipline in language learning is obvious. It helps students persist and improve over time.",
                "source": "manual_submit",
                "idempotency_key": f"idem-{uuid.uuid4().hex[:8]}",
            },
        )
        assert submit.status_code == 200
        assessment_id = submit.json()["assessment_id"]

        result = client.get(f"/api/v1/assessments/{assessment_id}", headers=headers)
        assert result.status_code == 200
        payload = result.json()
        assert payload["assessment_id"] == assessment_id
        assert payload["status"] in {"completed", "review_required", "failed", "queued", "running", "expired"}

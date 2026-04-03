from __future__ import annotations

import uuid
from typing import Any

from fastapi.testclient import TestClient

from infra.db.base import Base
from infra.db.session import SessionLocal
from src.main import app


def _reset_db() -> None:
    bind = SessionLocal.kw["bind"]
    Base.metadata.drop_all(bind=bind)
    Base.metadata.create_all(bind=bind)


def _register_and_authenticate(client: TestClient) -> dict[str, str]:
    email = f"student-{uuid.uuid4().hex[:8]}@example.com"
    password = "demo-pass-123"
    response = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password},
    )
    assert response.status_code == 200
    payload = response.json()
    token = payload["access_token"]
    return {"email": email, "password": password, "token": token}


def _fetch_sample_question_id(
    client: TestClient,
    headers: dict[str, str],
    *,
    question_subtype: str | None = None,
) -> str:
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
    items = questions.json().get("items", [])
    if question_subtype is not None:
        items = [item for item in items if item["question_subtype"] == question_subtype]
    assert items
    return items[0]["question_id"]


def _submit_question_attempt(
    client: TestClient,
    headers: dict[str, str],
    question_id: str,
    *,
    user_answer: str = "B",
) -> dict[str, Any]:
    attempt = client.post(
        "/api/v1/question-attempts",
        headers=headers,
        json={
            "question_id": question_id,
            "user_answer": user_answer,
            "elapsed_seconds": 34,
        },
    )
    assert attempt.status_code == 200
    return attempt.json()


def _generate_learning_plan(client: TestClient, headers: dict[str, str]) -> dict[str, Any]:
    response = client.post(
        "/api/v1/learning-plans/generate",
        headers=headers,
        json={
            "exam_type": "cet6",
            "daily_minutes": 45,
            "weakness_tags": ["writing", "translation"],
        },
    )
    assert response.status_code == 200
    return response.json()


def test_auth_register_login_me_flow() -> None:
    _reset_db()
    with TestClient(app) as client:
        creds = _register_and_authenticate(client)

        login = client.post(
            "/api/v1/auth/login",
            json={"email": creds["email"], "password": creds["password"]},
        )
        assert login.status_code == 200

        me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {creds['token']}"})
        assert me.status_code == 200
        assert me.json()["email"] == creds["email"]


def test_demo_credentials_can_login_in_clean_dev_db() -> None:
    _reset_db()
    with TestClient(app) as client:
        login = client.post(
            "/api/v1/auth/login",
            json={"email": "student@example.com", "password": "demo-pass-123"},
        )
        assert login.status_code == 200
        payload = login.json()
        assert payload["access_token"]


def test_profile_goal_and_learning_plan_flow() -> None:
    _reset_db()
    with TestClient(app) as client:
        creds = _register_and_authenticate(client)
        headers = {"Authorization": f"Bearer {creds['token']}"}

        goal = client.put(
            "/api/v1/profile/goal",
            headers=headers,
            json={
                "exam_type": "cet6",
                "target_score": 520,
                "exam_date": "2026-06-13",
                "daily_minutes": 45,
            },
        )
        assert goal.status_code == 200
        assert goal.json()["profile_id"]

        generated = client.post(
            "/api/v1/learning-plans/generate",
            headers=headers,
            json={
                "exam_type": "cet6",
                "daily_minutes": 45,
                "weakness_tags": ["writing", "translation"],
            },
        )
        assert generated.status_code == 200
        assert generated.json()["status"] == "active"

        current = client.get("/api/v1/learning-plans/current", headers=headers)
        assert current.status_code == 200
        assert current.json()["plan_version"] >= 1


def test_question_attempt_flow() -> None:
    _reset_db()
    with TestClient(app) as client:
        creds = _register_and_authenticate(client)
        headers = {"Authorization": f"Bearer {creds['token']}"}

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
        question_payload = questions.json()
        items = question_payload["items"]
        assert any(item["question_subtype"] == "reading_short_answer" for item in items)
        assert isinstance(items[0]["key_points"], list)
        question_id = items[0]["question_id"]

        attempt = client.post(
            "/api/v1/question-attempts",
            headers=headers,
            json={
                "question_id": question_id,
                "user_answer": "B",
                "elapsed_seconds": 34,
            },
        )
        assert attempt.status_code == 200
        payload = attempt.json()
        assert payload["attempt_id"]
        assert payload["correct_answer"]

def test_short_answer_attempt_flow() -> None:
    _reset_db()
    with TestClient(app) as client:
        creds = _register_and_authenticate(client)
        headers = {"Authorization": f"Bearer {creds['token']}"}

        question_id = _fetch_sample_question_id(
            client,
            headers,
            question_subtype="reading_short_answer",
        )
        short_answer = (
            "The planning routine combined structured planning and outlining, "
            "kept writers anticipating revisions with an editing roadmap, "
            "and delivered more coherent drafts with fewer edits."
        )
        attempt_payload = _submit_question_attempt(
            client,
            headers,
            question_id,
            user_answer=short_answer,
        )

        assert attempt_payload["question_subtype"] == "reading_short_answer"
        assert attempt_payload["score"] is not None
        assert attempt_payload["score"] >= 0.67
        assert attempt_payload["is_correct"]
        assert attempt_payload["expected_key_points"]
        assert set(attempt_payload["covered_key_points"]).issubset(set(attempt_payload["expected_key_points"]))
        assert set(attempt_payload["missed_key_points"]).issubset(set(attempt_payload["expected_key_points"]))


def test_feedback_submission_flow() -> None:
    _reset_db()
    with TestClient(app) as client:
        creds = _register_and_authenticate(client)
        headers = {"Authorization": f"Bearer {creds['token']}"}

        response = client.post(
            "/api/v1/feedback/ai-output",
            headers=headers,
            json={
                "target_type": "explanation",
                "target_id": "1",
                "feedback_type": "wrong_explanation",
                "comment": "Please double-check the reasoning for step 3.",
            },
        )
        assert response.status_code == 200
        payload = response.json()
        assert payload["feedback_id"]
        assert payload["status"] == "queued_for_review"


def test_dashboard_weekly_summary_reflects_activity() -> None:
    _reset_db()
    with TestClient(app) as client:
        creds = _register_and_authenticate(client)
        headers = {"Authorization": f"Bearer {creds['token']}"}

        plan = _generate_learning_plan(client, headers)
        assert plan["status"] == "active"

        question_id = _fetch_sample_question_id(client, headers)
        attempt_payload = _submit_question_attempt(client, headers, question_id)

        summary = client.get("/api/v1/dashboard/weekly-summary", headers=headers)
        assert summary.status_code == 200
        payload = summary.json()

        assert payload["completed_tasks"] == 1
        assert abs(payload["completion_rate"] - (1 / 3)) < 1e-9
        expected_accuracy = 1.0 if attempt_payload["is_correct"] else 0.0
        assert payload["accuracy_trend"] == expected_accuracy
        assert payload["weakness_tags"]
        assert payload["ai_summary"]
        assert payload["ai_summary_degraded"] is False

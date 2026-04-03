import uuid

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


def _list_writing_questions(
    client: TestClient,
    headers: dict[str, str],
    *,
    exam_type: str,
    difficulty: str = "medium",
) -> list[dict]:
    response = client.get(
        "/api/v1/questions",
        headers=headers,
        params={
            "exam_type": exam_type,
            "question_type": "writing",
            "difficulty": difficulty,
            "page": 1,
            "page_size": 20,
        },
    )
    assert response.status_code == 200
    return response.json().get("items", [])


def _assert_writing_question_shape(item: dict, exam_type: str) -> None:
    assert item["question_type"] == "writing"
    assert item["exam_type"] == exam_type
    assert item["question_subtype"] == "writing_essay"
    assert isinstance(item["stem"], str) and item["stem"].strip()
    assert isinstance(item.get("passage"), str) and item["passage"].strip()
    assert isinstance(item.get("key_points"), list)


def test_questions_endpoint_exposes_cet4_writing_seed() -> None:
    _reset_db()
    with TestClient(app) as client:
        creds = _register_and_authenticate(client)
        headers = {"Authorization": f"Bearer {creds['token']}"}

        items = _list_writing_questions(client, headers, exam_type="cet4")

        assert items
        for item in items:
            _assert_writing_question_shape(item, "cet4")


def test_questions_endpoint_exposes_cet6_writing_seed() -> None:
    _reset_db()
    with TestClient(app) as client:
        creds = _register_and_authenticate(client)
        headers = {"Authorization": f"Bearer {creds['token']}"}

        items = _list_writing_questions(client, headers, exam_type="cet6")

        assert items
        for item in items:
            _assert_writing_question_shape(item, "cet6")


def test_questions_endpoint_returns_writing_seed_at_hard_level() -> None:
    _reset_db()
    with TestClient(app) as client:
        creds = _register_and_authenticate(client)
        headers = {"Authorization": f"Bearer {creds['token']}"}

        items = _list_writing_questions(
            client,
            headers,
            exam_type="cet6",
            difficulty="hard",
        )

        assert items
        for item in items:
            _assert_writing_question_shape(item, "cet6")
            assert item["difficulty"] == "hard"

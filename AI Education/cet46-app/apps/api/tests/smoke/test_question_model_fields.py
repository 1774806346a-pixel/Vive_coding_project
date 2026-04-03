from models import Question


def test_question_model_fields_exist() -> None:
    columns = {column.name for column in Question.__table__.columns}
    expected = {
        "id",
        "tenant_id",
        "exam_type",
        "question_type",
        "question_subtype",
        "passage",
        "stem",
        "answer_key",
        "reference_answer",
        "key_points_json",
        "explanation_ref_id",
        "difficulty",
        "source_name",
        "license_status",
        "status",
        "created_at",
        "updated_at",
    }
    missing = expected - columns
    assert not missing, f"Question model is missing columns: {sorted(missing)}"


def test_question_key_points_is_json_or_jsonb() -> None:
    key_points_column = Question.__table__.columns["key_points_json"]
    assert key_points_column.type.__class__.__name__ in {"JSON", "JSONB"}

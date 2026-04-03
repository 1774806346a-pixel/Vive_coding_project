from infra.db.base import Base
from models import AssessmentResult, LearningPlan, Question, QuestionAttempt, User


def test_metadata_contains_core_tables() -> None:
    table_names = set(Base.metadata.tables)
    assert User.__tablename__ in table_names
    assert Question.__tablename__ in table_names
    assert QuestionAttempt.__tablename__ in table_names
    assert LearningPlan.__tablename__ in table_names
    assert AssessmentResult.__tablename__ in table_names

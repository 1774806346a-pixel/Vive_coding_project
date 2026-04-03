"""initial schema

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-04-01 21:50:00
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


user_role_enum = sa.Enum("student", "teacher", "admin", name="user_role")
user_status_enum = sa.Enum("active", "disabled", name="user_status")
exam_type_enum = sa.Enum("cet4", "cet6", name="exam_type")
question_exam_type_enum = sa.Enum("cet4", "cet6", name="question_exam_type")
question_type_enum = sa.Enum(
    "reading",
    "listening",
    "writing",
    "translation",
    "vocab",
    name="question_type",
)
question_difficulty_enum = sa.Enum("easy", "medium", "hard", name="question_difficulty")
learning_plan_status_enum = sa.Enum("draft", "active", "archived", name="learning_plan_status")
submission_source_enum = sa.Enum("manual_submit", "plan_task", "retry", name="submission_source")
assessment_status_enum = sa.Enum(
    "queued",
    "running",
    "completed",
    "review_required",
    "failed",
    "expired",
    name="assessment_status",
)
feedback_type_enum = sa.Enum(
    "incorrect_score",
    "wrong_explanation",
    "unsafe_output",
    "other",
    name="feedback_type",
)
ai_task_type_enum = sa.Enum(
    "plan_generation",
    "explanation",
    "writing_score",
    "translation_score",
    "weekly_summary",
    name="ai_task_type",
)


def upgrade() -> None:
    bind = op.get_bind()
    for enum_t in (
        user_role_enum,
        user_status_enum,
        exam_type_enum,
        question_exam_type_enum,
        question_type_enum,
        question_difficulty_enum,
        learning_plan_status_enum,
        submission_source_enum,
        assessment_status_enum,
        feedback_type_enum,
        ai_task_type_enum,
    ):
        enum_t.create(bind, checkfirst=True)

    op.create_table(
        "users",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("tenant_id", sa.BigInteger(), nullable=False, server_default=sa.text("0")),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("role", user_role_enum, nullable=False),
        sa.Column("status", user_status_enum, nullable=False, server_default=sa.text("'active'")),
        sa.Column("profile_completed", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_users")),
    )
    op.create_index(op.f("ix_users_tenant_id"), "users", ["tenant_id"], unique=False)
    op.create_index(op.f("ix_users_email"), "users", ["email"], unique=True)

    op.create_table(
        "questions",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("tenant_id", sa.BigInteger(), nullable=False, server_default=sa.text("0")),
        sa.Column("exam_type", question_exam_type_enum, nullable=False),
        sa.Column("question_type", question_type_enum, nullable=False),
        sa.Column("question_subtype", sa.String(length=64), nullable=True),
        sa.Column("passage", sa.Text(), nullable=True),
        sa.Column("stem", sa.Text(), nullable=False),
        sa.Column("answer_key", sa.Text(), nullable=False),
        sa.Column("reference_answer", sa.Text(), nullable=True),
        sa.Column("key_points_json", sa.JSON(), nullable=True),
        sa.Column("explanation_ref_id", sa.BigInteger(), nullable=True),
        sa.Column("difficulty", question_difficulty_enum, nullable=False),
        sa.Column("source_name", sa.String(length=128), nullable=True),
        sa.Column("license_status", sa.String(length=64), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False, server_default=sa.text("'active'")),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_questions")),
    )
    op.create_index(op.f("ix_questions_tenant_id"), "questions", ["tenant_id"], unique=False)
    op.create_index(
        "ix_questions_exam_type_question_type_difficulty_status",
        "questions",
        ["exam_type", "question_type", "difficulty", "status"],
        unique=False,
    )

    op.create_table(
        "user_exam_profiles",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("exam_type", exam_type_enum, nullable=False),
        sa.Column("target_score", sa.Integer(), nullable=False),
        sa.Column("exam_date", sa.Date(), nullable=False),
        sa.Column("daily_minutes", sa.Integer(), nullable=False),
        sa.Column("current_level", sa.String(length=64), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name=op.f("fk_user_exam_profiles_user_id_users"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_user_exam_profiles")),
        sa.UniqueConstraint("user_id", "exam_type", name="uq_user_exam_profiles_user_exam"),
    )
    op.create_index(op.f("ix_user_exam_profiles_user_id"), "user_exam_profiles", ["user_id"], unique=False)

    op.create_table(
        "question_attempts",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("tenant_id", sa.BigInteger(), nullable=False, server_default=sa.text("0")),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("question_id", sa.BigInteger(), nullable=False),
        sa.Column("user_answer", sa.Text(), nullable=False),
        sa.Column("is_correct", sa.Boolean(), nullable=False),
        sa.Column("elapsed_seconds", sa.Integer(), nullable=False),
        sa.Column("mistake_tag", sa.String(length=128), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(["question_id"], ["questions.id"], name=op.f("fk_question_attempts_question_id_questions"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name=op.f("fk_question_attempts_user_id_users"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_question_attempts")),
    )
    op.create_index(op.f("ix_question_attempts_tenant_id"), "question_attempts", ["tenant_id"], unique=False)
    op.create_index(op.f("ix_question_attempts_user_id"), "question_attempts", ["user_id"], unique=False)
    op.create_index(op.f("ix_question_attempts_question_id"), "question_attempts", ["question_id"], unique=False)
    op.create_index(
        "ix_question_attempts_user_created_at",
        "question_attempts",
        ["user_id", "created_at"],
        unique=False,
    )

    op.create_table(
        "mistake_books",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("tenant_id", sa.BigInteger(), nullable=False, server_default=sa.text("0")),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("question_attempt_id", sa.BigInteger(), nullable=False),
        sa.Column("mistake_tag", sa.String(length=128), nullable=True),
        sa.Column("retry_status", sa.String(length=32), nullable=False, server_default=sa.text("'new'")),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(["question_attempt_id"], ["question_attempts.id"], name=op.f("fk_mistake_books_question_attempt_id_question_attempts"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name=op.f("fk_mistake_books_user_id_users"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_mistake_books")),
        sa.UniqueConstraint("question_attempt_id", name="uq_mistake_books_attempt"),
    )
    op.create_index(op.f("ix_mistake_books_tenant_id"), "mistake_books", ["tenant_id"], unique=False)
    op.create_index(
        "ix_mistake_books_user_retry_status",
        "mistake_books",
        ["user_id", "retry_status"],
        unique=False,
    )

    op.create_table(
        "learning_plans",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("tenant_id", sa.BigInteger(), nullable=False, server_default=sa.text("0")),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("plan_version", sa.Integer(), nullable=False, server_default=sa.text("1")),
        sa.Column("status", learning_plan_status_enum, nullable=False, server_default=sa.text("'draft'")),
        sa.Column("plan_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("generated_by", sa.String(length=32), nullable=False, server_default=sa.text("'ai'")),
        sa.Column("prompt_version", sa.String(length=64), nullable=True),
        sa.Column("model_route", sa.String(length=128), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name=op.f("fk_learning_plans_user_id_users"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_learning_plans")),
    )
    op.create_index(op.f("ix_learning_plans_tenant_id"), "learning_plans", ["tenant_id"], unique=False)
    op.create_index("ix_learning_plans_user_id", "learning_plans", ["user_id"], unique=False)
    op.create_index(
        "ix_learning_plans_user_active_unique",
        "learning_plans",
        ["user_id"],
        unique=True,
        postgresql_where=sa.text("status = 'active'"),
    )

    op.create_table(
        "writing_submissions",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("tenant_id", sa.BigInteger(), nullable=False, server_default=sa.text("0")),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("prompt_id", sa.String(length=64), nullable=False),
        sa.Column("submission_text_ref", sa.String(length=255), nullable=False),
        sa.Column("submission_excerpt", sa.Text(), nullable=True),
        sa.Column("source", submission_source_enum, nullable=False, server_default=sa.text("'manual_submit'")),
        sa.Column("word_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("idempotency_key", sa.String(length=128), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name=op.f("fk_writing_submissions_user_id_users"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_writing_submissions")),
        sa.UniqueConstraint("user_id", "idempotency_key", name="uq_writing_submissions_user_idem"),
    )
    op.create_index(op.f("ix_writing_submissions_tenant_id"), "writing_submissions", ["tenant_id"], unique=False)
    op.create_index(
        "ix_writing_submissions_user_created_at",
        "writing_submissions",
        ["user_id", "created_at"],
        unique=False,
    )

    op.create_table(
        "assessment_results",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("tenant_id", sa.BigInteger(), nullable=False, server_default=sa.text("0")),
        sa.Column("submission_type", sa.String(length=32), nullable=False, server_default=sa.text("'writing'")),
        sa.Column("submission_id", sa.BigInteger(), nullable=False),
        sa.Column("status", assessment_status_enum, nullable=False, server_default=sa.text("'queued'")),
        sa.Column("model_route", sa.String(length=128), nullable=True),
        sa.Column("prompt_version", sa.String(length=64), nullable=True),
        sa.Column("score_band", sa.Numeric(precision=4, scale=1), nullable=True),
        sa.Column("confidence", sa.Numeric(precision=4, scale=3), nullable=True),
        sa.Column("result_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("needs_review", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("result_version", sa.Integer(), nullable=False, server_default=sa.text("1")),
        sa.Column("latency_ms", sa.Integer(), nullable=True),
        sa.Column("error_code", sa.String(length=64), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(["submission_id"], ["writing_submissions.id"], name=op.f("fk_assessment_results_submission_id_writing_submissions"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_assessment_results")),
        sa.UniqueConstraint("submission_id", "result_version", name="uq_assessment_results_submission_version"),
    )
    op.create_index(op.f("ix_assessment_results_tenant_id"), "assessment_results", ["tenant_id"], unique=False)
    op.create_index(op.f("ix_assessment_results_submission_id"), "assessment_results", ["submission_id"], unique=False)
    op.create_index(
        "ix_assessment_results_status_created_at",
        "assessment_results",
        ["status", "created_at"],
        unique=False,
    )

    op.create_table(
        "ai_interactions",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("tenant_id", sa.BigInteger(), nullable=False, server_default=sa.text("0")),
        sa.Column("user_id", sa.BigInteger(), nullable=True),
        sa.Column("task_type", ai_task_type_enum, nullable=False),
        sa.Column("target_type", sa.String(length=64), nullable=True),
        sa.Column("target_id", sa.BigInteger(), nullable=True),
        sa.Column("prompt_version", sa.String(length=64), nullable=True),
        sa.Column("model_route", sa.String(length=128), nullable=True),
        sa.Column("retrieval_version", sa.String(length=64), nullable=True),
        sa.Column("confidence", sa.Numeric(precision=4, scale=3), nullable=True),
        sa.Column("latency_ms", sa.Integer(), nullable=True),
        sa.Column("cost_estimate", sa.Numeric(precision=10, scale=6), nullable=True),
        sa.Column("output_ref", sa.String(length=255), nullable=True),
        sa.Column("trace_id", sa.String(length=128), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name=op.f("fk_ai_interactions_user_id_users"), ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_ai_interactions")),
    )
    op.create_index(op.f("ix_ai_interactions_tenant_id"), "ai_interactions", ["tenant_id"], unique=False)
    op.create_index(
        "ix_ai_interactions_task_created_at",
        "ai_interactions",
        ["task_type", "created_at"],
        unique=False,
    )
    op.create_index("ix_ai_interactions_trace_id", "ai_interactions", ["trace_id"], unique=False)

    op.create_table(
        "feedback_items",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("tenant_id", sa.BigInteger(), nullable=False, server_default=sa.text("0")),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("target_type", sa.String(length=64), nullable=False),
        sa.Column("target_id", sa.BigInteger(), nullable=False),
        sa.Column("feedback_type", feedback_type_enum, nullable=False),
        sa.Column("comment", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False, server_default=sa.text("'received'")),
        sa.Column("linked_interaction_id", sa.BigInteger(), nullable=True),
        sa.Column("assessment_result_id", sa.BigInteger(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(["assessment_result_id"], ["assessment_results.id"], name=op.f("fk_feedback_items_assessment_result_id_assessment_results"), ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["linked_interaction_id"], ["ai_interactions.id"], name=op.f("fk_feedback_items_linked_interaction_id_ai_interactions"), ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name=op.f("fk_feedback_items_user_id_users"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_feedback_items")),
    )
    op.create_index(op.f("ix_feedback_items_tenant_id"), "feedback_items", ["tenant_id"], unique=False)
    op.create_index(op.f("ix_feedback_items_user_id"), "feedback_items", ["user_id"], unique=False)
    op.create_index(
        "ix_feedback_items_user_created_at",
        "feedback_items",
        ["user_id", "created_at"],
        unique=False,
    )
    op.create_index(
        "ix_feedback_items_target_type_target_id",
        "feedback_items",
        ["target_type", "target_id"],
        unique=False,
    )

    op.create_table(
        "audit_logs",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("tenant_id", sa.BigInteger(), nullable=False, server_default=sa.text("0")),
        sa.Column("actor_id", sa.BigInteger(), nullable=True),
        sa.Column("action_type", sa.String(length=64), nullable=False),
        sa.Column("target_type", sa.String(length=64), nullable=True),
        sa.Column("target_id", sa.String(length=128), nullable=True),
        sa.Column("metadata_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("trace_id", sa.String(length=128), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(["actor_id"], ["users.id"], name=op.f("fk_audit_logs_actor_id_users"), ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_audit_logs")),
    )
    op.create_index(op.f("ix_audit_logs_tenant_id"), "audit_logs", ["tenant_id"], unique=False)
    op.create_index(op.f("ix_audit_logs_actor_id"), "audit_logs", ["actor_id"], unique=False)
    op.create_index(
        "ix_audit_logs_tenant_created_at",
        "audit_logs",
        ["tenant_id", "created_at"],
        unique=False,
    )
    op.create_index(
        "ix_audit_logs_action_created_at",
        "audit_logs",
        ["action_type", "created_at"],
        unique=False,
    )
    op.create_index("ix_audit_logs_trace_id", "audit_logs", ["trace_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_audit_logs_trace_id", table_name="audit_logs")
    op.drop_index("ix_audit_logs_action_created_at", table_name="audit_logs")
    op.drop_index("ix_audit_logs_tenant_created_at", table_name="audit_logs")
    op.drop_index(op.f("ix_audit_logs_actor_id"), table_name="audit_logs")
    op.drop_index(op.f("ix_audit_logs_tenant_id"), table_name="audit_logs")
    op.drop_table("audit_logs")

    op.drop_index("ix_feedback_items_target_type_target_id", table_name="feedback_items")
    op.drop_index("ix_feedback_items_user_created_at", table_name="feedback_items")
    op.drop_index(op.f("ix_feedback_items_user_id"), table_name="feedback_items")
    op.drop_index(op.f("ix_feedback_items_tenant_id"), table_name="feedback_items")
    op.drop_table("feedback_items")

    op.drop_index("ix_ai_interactions_trace_id", table_name="ai_interactions")
    op.drop_index("ix_ai_interactions_task_created_at", table_name="ai_interactions")
    op.drop_index(op.f("ix_ai_interactions_tenant_id"), table_name="ai_interactions")
    op.drop_table("ai_interactions")

    op.drop_index("ix_assessment_results_status_created_at", table_name="assessment_results")
    op.drop_index(op.f("ix_assessment_results_submission_id"), table_name="assessment_results")
    op.drop_index(op.f("ix_assessment_results_tenant_id"), table_name="assessment_results")
    op.drop_table("assessment_results")

    op.drop_index("ix_writing_submissions_user_created_at", table_name="writing_submissions")
    op.drop_index(op.f("ix_writing_submissions_tenant_id"), table_name="writing_submissions")
    op.drop_table("writing_submissions")

    op.drop_index("ix_learning_plans_user_active_unique", table_name="learning_plans")
    op.drop_index("ix_learning_plans_user_id", table_name="learning_plans")
    op.drop_index(op.f("ix_learning_plans_tenant_id"), table_name="learning_plans")
    op.drop_table("learning_plans")

    op.drop_index("ix_mistake_books_user_retry_status", table_name="mistake_books")
    op.drop_index(op.f("ix_mistake_books_tenant_id"), table_name="mistake_books")
    op.drop_table("mistake_books")

    op.drop_index("ix_question_attempts_user_created_at", table_name="question_attempts")
    op.drop_index(op.f("ix_question_attempts_question_id"), table_name="question_attempts")
    op.drop_index(op.f("ix_question_attempts_user_id"), table_name="question_attempts")
    op.drop_index(op.f("ix_question_attempts_tenant_id"), table_name="question_attempts")
    op.drop_table("question_attempts")

    op.drop_index(op.f("ix_user_exam_profiles_user_id"), table_name="user_exam_profiles")
    op.drop_table("user_exam_profiles")

    op.drop_index("ix_questions_exam_type_question_type_difficulty_status", table_name="questions")
    op.drop_index(op.f("ix_questions_tenant_id"), table_name="questions")
    op.drop_table("questions")

    op.drop_index(op.f("ix_users_email"), table_name="users")
    op.drop_index(op.f("ix_users_tenant_id"), table_name="users")
    op.drop_table("users")

    bind = op.get_bind()
    for enum_t in (
        ai_task_type_enum,
        feedback_type_enum,
        assessment_status_enum,
        submission_source_enum,
        learning_plan_status_enum,
        question_difficulty_enum,
        question_type_enum,
        question_exam_type_enum,
        exam_type_enum,
        user_status_enum,
        user_role_enum,
    ):
        enum_t.drop(bind, checkfirst=True)

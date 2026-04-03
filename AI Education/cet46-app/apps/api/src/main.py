from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import inspect

from src.api.middleware.error_handler import add_exception_handlers
from src.api.middleware.request_id import RequestIdMiddleware
from src.api.routes import api_router
from src.infra.db.session import engine
from infra.db.base import Base
import models  # noqa: F401


def _ensure_local_sqlite_schema() -> None:
    url = str(engine.url)
    if not url.startswith("sqlite"):
        return

    inspector = inspect(engine)
    if "questions" not in inspector.get_table_names():
        Base.metadata.create_all(bind=engine)
        return

    question_columns = {column["name"] for column in inspector.get_columns("questions")}
    required_question_columns = {
        "question_subtype",
        "passage",
        "reference_answer",
        "key_points_json",
        "source_name",
        "license_status",
    }
    if not required_question_columns.issubset(question_columns):
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)
        return

    Base.metadata.create_all(bind=engine)


def create_app() -> FastAPI:
    _ensure_local_sqlite_schema()

    app = FastAPI(
        title="CET46 AI Learning API",
        version="0.1.0",
        docs_url="/docs",
        openapi_url="/openapi.json",
    )

    app.add_middleware(RequestIdMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID"],
    )
    add_exception_handlers(app)

    @app.get("/healthz")
    def healthz() -> dict[str, str]:
        return {"status": "ok"}

    app.include_router(api_router, prefix="/api/v1")
    return app


app = create_app()

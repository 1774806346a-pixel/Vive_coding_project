import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.health import router as health_router
from app.api.routes.stocks import router as stocks_router
from app.core.settings import settings
from app.jobs.prewarm_hot_symbols import prewarm_hot_symbols

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    if settings.prewarm_enabled and settings.prewarm_on_startup:
        try:
            await prewarm_hot_symbols()
        except Exception:
            logger.exception("prewarm startup failed")
    yield


def create_app() -> FastAPI:
    app = FastAPI(title=settings.app_name, lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://127.0.0.1:3000",
            "http://localhost:3000",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(health_router, prefix="/api")
    app.include_router(stocks_router, prefix="/api")
    return app


app = create_app()

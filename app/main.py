"""FastAPI application entrypoint.

Run locally with::

    uvicorn app.main:app --reload

Exposes the DDR generation API under ``/api/v1`` and interactive docs at ``/docs``.
"""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.exceptions import register_exception_handlers
from app.api.routes import router as api_router
from app.config import settings
from app.services.logger import configure_logging, get_logger

log = get_logger("main")


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Initialise logging and data directories on startup."""
    configure_logging()
    settings.ensure_directories()
    log.info(f"{settings.app_name} starting (env={settings.app_env})")
    yield
    log.info(f"{settings.app_name} shutting down")


def create_app() -> FastAPI:
    """Application factory."""
    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        description=(
            "Deterministic AI evidence-fusion system that converts inspection and "
            "thermal PDFs into client-ready Detailed Damage Reports (DDR)."
        ),
        lifespan=lifespan,
    )
    register_exception_handlers(app)
    app.include_router(api_router, prefix="/api/v1")

    @app.get("/", tags=["system"])
    async def root() -> dict:
        return {
            "app": settings.app_name,
            "docs": "/docs",
            "health": "/api/v1/health",
        }

    return app


app = create_app()

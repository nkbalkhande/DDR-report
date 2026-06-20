"""FastAPI exception handlers mapping domain errors to HTTP responses."""
from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.core.exceptions import DDRError
from app.services.logger import get_logger

log = get_logger("api")


def register_exception_handlers(app: FastAPI) -> None:
    """Attach handlers translating :class:`DDRError` into JSON responses."""

    @app.exception_handler(DDRError)
    async def _handle_ddr_error(_: Request, exc: DDRError) -> JSONResponse:
        log.warning(f"{exc.code}: {exc.message}")
        return JSONResponse(
            status_code=exc.status_code,
            content={"code": exc.code, "message": exc.message, "details": exc.details},
        )

    @app.exception_handler(Exception)
    async def _handle_unexpected(_: Request, exc: Exception) -> JSONResponse:
        log.exception(f"Unhandled error: {exc}")
        return JSONResponse(
            status_code=500,
            content={
                "code": "internal_error",
                "message": "An unexpected error occurred.",
                "details": None,
            },
        )

"""
core/middleware.py
------------------
Request-level middleware:
- Request ID injection (every request gets a UUID for tracing)
- Structured access logging
- Global exception handler
"""

import time
import uuid
from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from loguru import logger

from app.core.exceptions import FingestException


def register_middleware(app: FastAPI) -> None:
    """Register all middleware on the app instance."""

    @app.middleware("http")
    async def request_id_middleware(request: Request, call_next):
        """Attach a unique request ID to every request for distributed tracing."""
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id
        start = time.perf_counter()

        response: Response = await call_next(request)

        duration_ms = (time.perf_counter() - start) * 1000
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Response-Time"] = f"{duration_ms:.1f}ms"

        logger.info(
            f"{request.method} {request.url.path} "
            f"→ {response.status_code} "
            f"({duration_ms:.0f}ms) "
            f"[{request_id[:8]}]"
        )
        return response


def register_exception_handlers(app: FastAPI) -> None:
    """Global exception handlers — converts domain exceptions to HTTP responses."""

    @app.exception_handler(FingestException)
    async def fingest_exception_handler(request: Request, exc: FingestException):
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "success": False,
                "error": exc.detail,
                "request_id": getattr(request.state, "request_id", None),
            },
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception):
        logger.exception(f"Unhandled exception on {request.method} {request.url.path}: {exc}")
        return JSONResponse(
            status_code=500,
            content={
                "success": False,
                "error": "An unexpected server error occurred.",
                "request_id": getattr(request.state, "request_id", None),
            },
        )

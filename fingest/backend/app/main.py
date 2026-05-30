"""
main.py — Phase 2
------------------
FastAPI application factory.
No Docker, no Celery, no Redis required.
Everything runs inline in a single process.
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger
import sys

from app.core.config import get_settings
from app.core.middleware import register_middleware, register_exception_handlers
from app.db.client import connect_db, disconnect_db, get_db
from app.db.indexes import create_indexes
from app.api.v1.router import router as v1_router

settings = get_settings()

# ── Logging ───────────────────────────────────────────────────────────────────
logger.remove()
logger.add(
    sys.stderr,
    format=(
        "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
        "<level>{level: <8}</level> | "
        "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - "
        "<level>{message}</level>"
    ),
    level="DEBUG" if settings.is_development else "INFO",
)


# ── Lifespan ──────────────────────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"🚀 Starting {settings.app_name} v{settings.app_version}...")
    await connect_db()
    await create_indexes(get_db())
    logger.info("✅ Ready")
    yield
    logger.info("🛑 Shutting down...")
    await disconnect_db()


# ── App ───────────────────────────────────────────────────────────────────────
app = FastAPI(
    title=f"{settings.app_name} API",
    description="AI-powered financial intelligence and tax platform",
    version=settings.app_version,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Custom middleware (request ID, structured logging, exception handling)
register_middleware(app)
register_exception_handlers(app)

# API v1 routes
app.include_router(v1_router)

# Debug routes (development only)
if settings.is_development:
    try:
        from app.routes.debug import router as debug_router
        app.include_router(debug_router, prefix="/api/v1")
        logger.info("🔧 Debug routes enabled (APP_ENV=development)")
    except ImportError:
        pass


@app.get("/", include_in_schema=False)
async def root():
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "docs": "/docs",
    }


@app.get("/api/v1/health", tags=["System"])
async def health():
    try:
        db = get_db()
        await db.command("ping")
        db_status = "connected"
    except Exception as e:
        db_status = f"error: {e}"

    return {
        "status": "ok",
        "database": db_status,
        "version": settings.app_version,
        "environment": settings.app_env,
        "groq_configured": bool(settings.groq_api_key),
    }

"""
run.py — Uvicorn entry point.

Usage:
    python run.py

No Docker, no Celery, no Redis needed.
Just MongoDB running locally + a .env file with GROQ_API_KEY.
"""

import uvicorn
from app.core.config import get_settings

settings = get_settings()

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host=settings.app_host,
        port=settings.app_port,
        reload=settings.app_env == "development",
        log_level="debug" if settings.app_env == "development" else "info",
        access_log=True,
    )

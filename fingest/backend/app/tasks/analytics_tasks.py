"""tasks/analytics_tasks.py — Celery task to recompute analytics after upload."""

import asyncio
from loguru import logger
from app.tasks.celery_app import celery_app


@celery_app.task(name="tasks.recalculate_analytics")
def recalculate_analytics_task(user_id: str, financial_year: str):
    asyncio.run(_recompute(user_id, financial_year))


async def _recompute(user_id: str, financial_year: str):
    from app.db.client import connect_db, get_db
    from app.repositories.transaction_repository import TransactionRepository
    from app.repositories.analytics_repository import AnalyticsRepository
    from app.services.analytics_service import AnalyticsService

    await connect_db()
    db = get_db()
    svc = AnalyticsService(TransactionRepository(db), AnalyticsRepository(db))
    await svc.recompute_cashflows(user_id, financial_year)
    logger.info(f"Analytics recomputed: {user_id} / {financial_year}")

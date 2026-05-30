"""
tasks/celery_app.py
--------------------
Celery application factory.
"""

from celery import Celery
from app.core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "fingest",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=[
        "app.tasks.classification_tasks",
        "app.tasks.analytics_tasks",
    ],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Kolkata",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,           # retry if worker crashes mid-task
    worker_prefetch_multiplier=1,  # process one task at a time per worker
    task_max_retries=3,
    task_default_retry_delay=60,   # 1 min before first retry
)

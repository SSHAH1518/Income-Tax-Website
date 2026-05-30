"""repositories/analytics_repository.py — Analytics and audit data access."""

from typing import Optional, List
from motor.motor_asyncio import AsyncIOMotorDatabase
from pymongo import DESCENDING

from app.repositories.base import BaseRepository, _serialize
from app.models.analytics import MonthlyCashflowModel, AIReviewQueueModel, AuditLogModel


class AnalyticsRepository(BaseRepository[MonthlyCashflowModel]):
    collection_name = "monthly_cashflows"

    def __init__(self, db: AsyncIOMotorDatabase):
        super().__init__(db, MonthlyCashflowModel)

    async def get_cashflow_for_year(
        self, user_id: str, financial_year: str
    ) -> List[MonthlyCashflowModel]:
        return await self.find_many(
            {"user_id": user_id, "financial_year": financial_year},
            sort=[("month", 1)],
            limit=12,
        )

    async def upsert_month(self, user_id: str, month: str, data: dict) -> None:
        await self.upsert(
            {"user_id": user_id, "month": month},
            data
        )


class AIReviewRepository(BaseRepository[AIReviewQueueModel]):
    collection_name = "ai_review_queue"

    def __init__(self, db: AsyncIOMotorDatabase):
        super().__init__(db, AIReviewQueueModel)

    async def get_pending(
        self, user_id: str, page: int = 1, page_size: int = 20
    ) -> tuple[List[AIReviewQueueModel], int]:
        query = {"user_id": user_id, "status": "pending"}
        total = await self.count(query)
        items = await self.find_many(
            query,
            sort=[("created_at", DESCENDING)],
            skip=(page - 1) * page_size,
            limit=page_size,
        )
        return items, total

    async def mark_reviewed(
        self, item_id: str, correction: dict, reviewed_by: str
    ) -> bool:
        from datetime import datetime, timezone
        return await self.update_by_id(
            item_id,
            {
                "status": "reviewed",
                "correction": correction,
                "reviewed_by": reviewed_by,
                "reviewed_at": datetime.now(timezone.utc),
            }
        )


class AuditRepository(BaseRepository[AuditLogModel]):
    collection_name = "audit_logs"

    def __init__(self, db: AsyncIOMotorDatabase):
        super().__init__(db, AuditLogModel)

    async def log(
        self,
        actor_id: str,
        actor_role: str,
        action: str,
        resource_type: str,
        resource_id: Optional[str] = None,
        before: Optional[dict] = None,
        after: Optional[dict] = None,
        request_id: Optional[str] = None,
    ) -> None:
        """Append an immutable audit log entry."""
        from datetime import datetime, timezone
        doc = {
            "actor_id": actor_id,
            "actor_role": actor_role,
            "action": action,
            "resource_type": resource_type,
            "resource_id": resource_id,
            "before": before,
            "after": after,
            "request_id": request_id,
            "created_at": datetime.now(timezone.utc),
        }
        await self.collection.insert_one(doc)

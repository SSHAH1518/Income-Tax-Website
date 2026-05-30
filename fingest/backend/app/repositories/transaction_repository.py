"""repositories/transaction_repository.py — Transaction data access (Phase 2)."""

from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
from motor.motor_asyncio import AsyncIOMotorDatabase
from pymongo import DESCENDING, ASCENDING
from bson import ObjectId
from loguru import logger

from app.repositories.base import BaseRepository, _serialize
from app.models.transaction import NormalizedTransactionModel, RawTransactionModel


class TransactionRepository(BaseRepository[NormalizedTransactionModel]):
    collection_name = "normalized_transactions"

    def __init__(self, db: AsyncIOMotorDatabase):
        super().__init__(db, NormalizedTransactionModel)
        self.raw_collection = db["RawTransactions"]

    # ── Core queries ──────────────────────────────────────────────────────────

    async def find_by_user_paginated(
        self,
        user_id: str,
        page: int = 1,
        page_size: int = 20,
        filters: Optional[Dict] = None,
    ) -> tuple[List[Dict], int]:
        query: Dict[str, Any] = {"user_id": user_id}
        if filters:
            if filters.get("financial_year"):
                query["financial_year"] = filters["financial_year"]
            if filters.get("month"):
                query["month"] = filters["month"]
            if filters.get("event_type"):
                query["event_type"] = filters["event_type"]
            if filters.get("bank_name"):
                query["bank_name"] = filters["bank_name"]
            if filters.get("account_no"):
                query["account_no"] = filters["account_no"]
            if filters.get("human_verified") is not None:
                query["human_verified"] = filters["human_verified"]
            if filters.get("is_recurring") is not None:
                query["is_recurring"] = filters["is_recurring"]
            if filters.get("search"):
                query["description"] = {"$regex": filters["search"], "$options": "i"}
            if filters.get("min_amount") or filters.get("max_amount"):
                credit_q: Dict = {}
                debit_q: Dict = {}
                if filters.get("min_amount"):
                    credit_q["$gte"] = filters["min_amount"]
                    debit_q["$gte"] = filters["min_amount"]
                if filters.get("max_amount"):
                    credit_q["$lte"] = filters["max_amount"]
                    debit_q["$lte"] = filters["max_amount"]

        total = await self.collection.count_documents(query)
        skip = (page - 1) * page_size
        cursor = (
            self.collection
            .find(query)
            .sort("transaction_date", DESCENDING)
            .skip(skip)
            .limit(page_size)
        )
        docs = [_serialize(doc) async for doc in cursor]
        return docs, total

    async def insert_normalized_batch(self, docs: List[Dict]) -> int:
        if not docs:
            return 0
        result = await self.collection.insert_many(docs)
        return len(result.inserted_ids)

    async def insert_raw_batch(self, docs: List[Dict]) -> int:
        if not docs:
            return 0
        result = await self.raw_collection.insert_many(docs)
        return len(result.inserted_ids)

    async def update_classification(
        self,
        transaction_id: str,
        event_type: str,
        event_subtype: str,
        event_subtype_subtype: str,
        corrected_by: str,
    ) -> bool:
        return await self.update_by_id(
            transaction_id,
            {
                "event_type": event_type,
                "event_subtype": event_subtype,
                "event_subtype_subtype": event_subtype_subtype,
                "classification_source": "manual",
                "human_verified": True,
                "updated_at": datetime.now(timezone.utc),
            }
        )

    # ── Analytics aggregations ────────────────────────────────────────────────

    async def aggregate_by_month(
        self, user_id: str, financial_year: str
    ) -> List[Dict]:
        """Aggregate totals per month for a financial year."""
        pipeline = [
            {"$match": {"user_id": user_id, "financial_year": financial_year}},
            {"$group": {
                "_id": "$month",
                "total_income": {"$sum": {"$cond": [{"$eq": ["$event_type", "Income"]}, "$credit", 0]}},
                "total_expense": {"$sum": {"$cond": [{"$eq": ["$event_type", "Expense"]}, "$debit", 0]}},
                "total_investment_debit": {"$sum": {"$cond": [{"$eq": ["$event_type", "Investment Debit"]}, "$debit", 0]}},
                "total_investment_credit": {"$sum": {"$cond": [{"$eq": ["$event_type", "Investment Credit"]}, "$credit", 0]}},
                "transaction_count": {"$sum": 1},
            }},
            {"$sort": {"_id": ASCENDING}},
        ]
        return [doc async for doc in self.collection.aggregate(pipeline)]

    async def aggregate_expense_breakdown(
        self, user_id: str, financial_year: str, month: Optional[str] = None
    ) -> List[Dict]:
        match: Dict = {
            "user_id": user_id,
            "financial_year": financial_year,
            "event_type": "Expense",
        }
        if month:
            match["month"] = month
        pipeline = [
            {"$match": match},
            {"$group": {
                "_id": {"type": "$event_type", "subtype": "$event_subtype"},
                "total_amount": {"$sum": "$debit"},
                "count": {"$sum": 1},
            }},
            {"$sort": {"total_amount": DESCENDING}},
        ]
        return [doc async for doc in self.collection.aggregate(pipeline)]

    async def get_yearly_totals(self, user_id: str, financial_year: str) -> Dict:
        # Debug: first check if ANY transactions exist for this user+FY
        count = await self.collection.count_documents({
            "user_id": user_id,
            "financial_year": financial_year,
        })
        logger.info(f"Transactions for {user_id} / {financial_year}: {count}")

        if count == 0:
            # Try without FY filter to see if FY field is the problem
            count_any = await self.collection.count_documents({"user_id": user_id})
            logger.info(f"Total transactions for user (no FY filter): {count_any}")

            # Sample a document to see what financial_year looks like
            sample = await self.collection.find_one({"user_id": user_id})
            if sample:
                logger.info(f"Sample doc financial_year: {repr(sample.get('financial_year'))}, month: {repr(sample.get('month'))}")
            return {}

        pipeline = [
            {"$match": {"user_id": user_id, "financial_year": financial_year}},
            {"$group": {
                "_id": None,
                "total_income": {"$sum": {
                    "$cond": [{"$eq": ["$event_type", "Income"]}, "$credit", 0]
                }},
                "total_expense": {"$sum": {
                    "$cond": [{"$eq": ["$event_type", "Expense"]}, "$debit", 0]
                }},
                "total_investment": {"$sum": {
                    "$cond": [{"$eq": ["$event_type", "Investment Debit"]}, "$debit", 0]
                }},
                "count": {"$sum": 1},
            }},
        ]
        results = [doc async for doc in self.collection.aggregate(pipeline)]
        return results[0] if results else {}

    async def check_duplicate_transaction(
        self,
        user_id: str,
        document_id: str,
        transaction_date: str,
        description: str,
        amount: float,
    ) -> bool:
        """Returns True if this transaction already exists for this user."""
        count = await self.collection.count_documents({
            "user_id": user_id,
            "transaction_date": transaction_date,
            "description": description,
            "$or": [{"debit": amount}, {"credit": amount}],
        })
        return count > 0

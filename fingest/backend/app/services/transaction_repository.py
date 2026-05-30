"""
services/transaction_repository.py
-------------------------------------
Data access layer for MongoDB operations.
All DB interaction goes through this module — routes and services never
touch the database directly.
"""

from datetime import datetime
from loguru import logger
from motor.motor_asyncio import AsyncIOMotorDatabase
from bson import ObjectId

from app.schemas import (
    RawTransactionCreate,
    NormalizedTransactionCreate,
    PaginatedTransactions,
    NormalizedTransactionResponse,
)


COLLECTION_RAW = "RawTransactions"
COLLECTION_NORMALIZED = "Income"


def _serialize_doc(doc: dict) -> dict:
    """Convert MongoDB ObjectId to string for serialization."""
    if doc and "_id" in doc:
        doc["_id"] = str(doc["_id"])
    return doc


class TransactionRepository:
    """
    Encapsulates all MongoDB read/write operations for transactions.
    Injected with the database instance from the connection manager.
    """

    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db

    async def insert_raw_transactions(
        self,
        transactions: list[RawTransactionCreate],
    ) -> int:
        """Bulk insert raw transactions. Returns count inserted."""
        if not transactions:
            return 0
        docs = [t.model_dump() for t in transactions]
        result = await self.db[COLLECTION_RAW].insert_many(docs)
        count = len(result.inserted_ids)
        logger.info(f"Inserted {count} raw transactions")
        return count

    async def insert_normalized_transactions(
        self,
        transactions: list[NormalizedTransactionCreate],
    ) -> int:
        """Bulk insert normalized/classified transactions. Returns count inserted."""
        if not transactions:
            return 0
        docs = [t.model_dump() for t in transactions]
        result = await self.db[COLLECTION_NORMALIZED].insert_many(docs)
        count = len(result.inserted_ids)
        logger.info(f"Inserted {count} normalized transactions")
        return count

    async def get_transactions_paginated(
        self,
        page: int = 1,
        page_size: int = 20,
        account_holder_name: str | None = None,
    ) -> PaginatedTransactions:
        """
        Paginated fetch from the Income collection.
        Optionally filter by account holder name.
        """
        query: dict = {}
        if account_holder_name:
            query["account_holder_name"] = {
                "$regex": account_holder_name,
                "$options": "i",
            }

        total = await self.db[COLLECTION_NORMALIZED].count_documents(query)
        skip = (page - 1) * page_size

        cursor = (
            self.db[COLLECTION_NORMALIZED]
            .find(query)
            .sort("transaction_date", -1)
            .skip(skip)
            .limit(page_size)
        )
        docs = [_serialize_doc(doc) async for doc in cursor]

        return PaginatedTransactions(
            total=total,
            page=page,
            page_size=page_size,
            transactions=[NormalizedTransactionResponse(**d) for d in docs],
        )

    async def get_transactions_by_account(
        self,
        account_holder_name: str,
        page: int = 1,
        page_size: int = 20,
    ) -> PaginatedTransactions:
        """Fetch all transactions for a specific account holder (case-insensitive)."""
        return await self.get_transactions_paginated(
            page=page,
            page_size=page_size,
            account_holder_name=account_holder_name,
        )

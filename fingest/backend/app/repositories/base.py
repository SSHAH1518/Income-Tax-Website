"""
repositories/base.py
--------------------
Generic async MongoDB CRUD base class.
All concrete repositories inherit from this — removes boilerplate.
"""

from typing import Optional, List, TypeVar, Type, Generic
from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase
from pydantic import BaseModel
from loguru import logger


T = TypeVar("T", bound=BaseModel)


def _serialize(doc: dict) -> dict:
    """Convert ObjectId to string for Pydantic serialization."""
    if doc and "_id" in doc:
        doc["_id"] = str(doc["_id"])
    return doc


class BaseRepository(Generic[T]):
    """
    Generic repository — provides find_by_id, find_all, insert, update, delete.
    Concrete repositories extend this with domain-specific queries.
    """

    collection_name: str = ""

    def __init__(self, db: AsyncIOMotorDatabase, model_class: Type[T]):
        self.db = db
        self.collection = db[self.collection_name]
        self.model_class = model_class

    async def find_by_id(self, doc_id: str) -> Optional[T]:
        try:
            doc = await self.collection.find_one({"_id": ObjectId(doc_id)})
            return self.model_class(**_serialize(doc)) if doc else None
        except Exception as e:
            logger.error(f"find_by_id failed for {doc_id}: {e}")
            return None

    async def find_one(self, query: dict) -> Optional[T]:
        doc = await self.collection.find_one(query)
        return self.model_class(**_serialize(doc)) if doc else None

    async def find_many(
        self,
        query: dict,
        sort: Optional[list] = None,
        skip: int = 0,
        limit: int = 20,
    ) -> List[T]:
        cursor = self.collection.find(query)
        if sort:
            cursor = cursor.sort(sort)
        cursor = cursor.skip(skip).limit(limit)
        docs = [_serialize(doc) async for doc in cursor]
        return [self.model_class(**doc) for doc in docs]

    async def count(self, query: dict) -> int:
        return await self.collection.count_documents(query)

    async def insert_one(self, data: dict) -> str:
        result = await self.collection.insert_one(data)
        return str(result.inserted_id)

    async def insert_many(self, data: List[dict]) -> int:
        if not data:
            return 0
        result = await self.collection.insert_many(data)
        return len(result.inserted_ids)

    async def update_one(self, query: dict, update: dict) -> bool:
        result = await self.collection.update_one(query, {"$set": update})
        return result.modified_count > 0

    async def update_by_id(self, doc_id: str, update: dict) -> bool:
        return await self.update_one({"_id": ObjectId(doc_id)}, update)

    async def delete_by_id(self, doc_id: str) -> bool:
        result = await self.collection.delete_one({"_id": ObjectId(doc_id)})
        return result.deleted_count > 0

    async def upsert(self, query: dict, data: dict) -> str:
        result = await self.collection.update_one(
            query, {"$set": data}, upsert=True
        )
        return str(result.upserted_id or "updated")

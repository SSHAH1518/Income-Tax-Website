"""
db/indexes.py
-------------
All MongoDB indexes — idempotent, called on every startup.
"""

from motor.motor_asyncio import AsyncIOMotorDatabase
from loguru import logger
from pymongo import ASCENDING, DESCENDING, IndexModel


async def create_indexes(db: AsyncIOMotorDatabase) -> None:
    # users
    try:
        await db["users"].create_indexes([
            IndexModel([("email", ASCENDING)], unique=True, name="users_email_unique"),
            IndexModel([("role", ASCENDING)], name="users_role"),
        ])
    except Exception as e:
        logger.warning(f"users index: {e}")

    # sessions — TTL auto-expire
    try:
        await db["sessions"].create_indexes([
            IndexModel([("refresh_token_hash", ASCENDING)], unique=True, name="sessions_token_hash"),
            IndexModel([("user_id", ASCENDING)], name="sessions_user_id"),
            IndexModel([("expires_at", ASCENDING)], expireAfterSeconds=0, name="sessions_ttl"),
        ])
    except Exception as e:
        logger.warning(f"sessions index: {e}")

    # uploaded_documents
    try:
        await db["uploaded_documents"].create_indexes([
            IndexModel([("file_hash", ASCENDING), ("user_id", ASCENDING)], name="docs_hash_user"),
            IndexModel([("user_id", ASCENDING), ("created_at", DESCENDING)], name="docs_user_date"),
            IndexModel([("status", ASCENDING)], name="docs_status"),
        ])
    except Exception as e:
        logger.warning(f"uploaded_documents index: {e}")

    # normalized_transactions — most critical
    try:
        await db["normalized_transactions"].create_indexes([
            IndexModel([("user_id", ASCENDING), ("transaction_date", DESCENDING)], name="ntxn_user_date"),
            IndexModel([("user_id", ASCENDING), ("financial_year", ASCENDING)], name="ntxn_user_fy"),
            IndexModel([("user_id", ASCENDING), ("event_type", ASCENDING)], name="ntxn_user_event"),
            IndexModel([("user_id", ASCENDING), ("ai_confidence", ASCENDING)], name="ntxn_user_confidence"),
            IndexModel([("document_id", ASCENDING)], name="ntxn_document"),
            IndexModel([("user_id", ASCENDING), ("month", ASCENDING)], name="ntxn_user_month"),
        ])
    except Exception as e:
        logger.warning(f"normalized_transactions index: {e}")

    # RawTransactions
    try:
        await db["RawTransactions"].create_indexes([
            IndexModel([("user_id", ASCENDING), ("created_at", DESCENDING)], name="raw_user_date"),
        ])
    except Exception as e:
        logger.warning(f"RawTransactions index: {e}")

    # ai_review_queue
    try:
        await db["ai_review_queue"].create_indexes([
            IndexModel([("user_id", ASCENDING), ("status", ASCENDING)], name="review_user_status"),
            IndexModel([("user_id", ASCENDING), ("created_at", DESCENDING)], name="review_user_date"),
        ])
    except Exception as e:
        logger.warning(f"ai_review_queue index: {e}")

    # audit_logs — TTL 7 years
    try:
        await db["audit_logs"].create_indexes([
            IndexModel([("actor_id", ASCENDING), ("created_at", DESCENDING)], name="audit_actor"),
            IndexModel([("resource_id", ASCENDING)], name="audit_resource"),
            IndexModel([("created_at", ASCENDING)], expireAfterSeconds=220752000, name="audit_ttl"),
        ])
    except Exception as e:
        logger.warning(f"audit_logs index: {e}")

    # monthly_cashflows
    try:
        await db["monthly_cashflows"].create_indexes([
            IndexModel([("user_id", ASCENDING), ("month", ASCENDING)], unique=True, name="cashflow_user_month"),
        ])
    except Exception as e:
        logger.warning(f"monthly_cashflows index: {e}")

    logger.info("✅ All MongoDB indexes created/verified")

"""
db/database.py
--------------
Async MongoDB connection manager using Motor.
Provides a single database client shared across the application lifecycle.
"""

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from loguru import logger
from app.config import get_settings

settings = get_settings()

# Module-level client — initialized on app startup
_client: AsyncIOMotorClient | None = None
_db: AsyncIOMotorDatabase | None = None


async def connect_db() -> None:
    """Initialize the MongoDB connection. Called at app startup."""
    global _client, _db
    try:
        _client = AsyncIOMotorClient(settings.mongo_uri)
        _db = _client[settings.mongo_db_name]
        # Verify connectivity
        await _client.admin.command("ping")
        logger.info(f"✅ MongoDB connected: {settings.mongo_db_name}")
    except Exception as e:
        logger.error(f"❌ MongoDB connection failed: {e}")
        raise


async def disconnect_db() -> None:
    """Close the MongoDB connection. Called at app shutdown."""
    global _client
    if _client:
        _client.close()
        logger.info("MongoDB connection closed.")


def get_db() -> AsyncIOMotorDatabase:
    """Return the active database instance. Raises if not connected."""
    if _db is None:
        raise RuntimeError("Database not connected. Call connect_db() first.")
    return _db

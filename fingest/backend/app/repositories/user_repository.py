"""repositories/user_repository.py — User and session data access."""

from typing import Optional
from datetime import datetime, timezone
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.repositories.base import BaseRepository
from app.models.user import UserDocument, SessionDocument


class UserRepository(BaseRepository[UserDocument]):
    collection_name = "users"

    def __init__(self, db: AsyncIOMotorDatabase):
        super().__init__(db, UserDocument)

    async def find_by_email(self, email: str) -> Optional[UserDocument]:
        return await self.find_one({"email": email.lower()})

    async def find_by_id_str(self, user_id: str) -> Optional[UserDocument]:
        return await self.find_by_id(user_id)

    async def email_exists(self, email: str) -> bool:
        count = await self.count({"email": email.lower()})
        return count > 0

    async def update_last_login(self, user_id: str) -> None:
        await self.update_by_id(
            user_id,
            {"last_login_at": datetime.now(timezone.utc)}
        )

    async def set_email_verified(self, email: str) -> None:
        await self.update_one(
            {"email": email},
            {"is_email_verified": True}
        )


class SessionRepository(BaseRepository[SessionDocument]):
    collection_name = "sessions"

    def __init__(self, db: AsyncIOMotorDatabase):
        super().__init__(db, SessionDocument)

    async def find_by_token_hash(self, token_hash: str) -> Optional[SessionDocument]:
        return await self.find_one({
            "refresh_token_hash": token_hash,
            "revoked": False,
        })

    async def revoke_token(self, token_hash: str) -> None:
        await self.update_one(
            {"refresh_token_hash": token_hash},
            {"revoked": True}
        )

    async def revoke_all_user_sessions(self, user_id: str) -> None:
        await self.collection.update_many(
            {"user_id": user_id},
            {"$set": {"revoked": True}}
        )

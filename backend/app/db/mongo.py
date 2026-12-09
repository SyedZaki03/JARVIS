from typing import Optional
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from app.core.config import settings
from app.core.logger import logger


class MongoDBManager:
    """Manages asynchronous connection lifecycle for MongoDB."""

    def __init__(self):
        self.client: Optional[AsyncIOMotorClient] = None
        self.db: Optional[AsyncIOMotorDatabase] = None

    async def connect(self) -> None:
        """Establishes connection to MongoDB."""
        connection_string = settings.MONGODB_URI or settings.MONGODB_URL
        if not connection_string:
            self.client = None
            self.db = None
            return

        try:
            logger.info("Connecting to configured MongoDB service")
            self.client = AsyncIOMotorClient(connection_string, serverSelectionTimeoutMS=3000)
            self.db = self.client[settings.MONGODB_DATABASE]
            await self.client.admin.command("ping")
            logger.info(f"Successfully initialized MongoDB database: '{settings.MONGODB_DATABASE}'")
        except Exception as e:
            logger.error("Failed to connect to configured MongoDB service (%s)", type(e).__name__)
            # Database fails grace period: allow app startup even if Mongo is offline temporarily
            if self.client:
                self.client.close()
            self.client = None
            self.db = None

    async def close(self) -> None:
        """Closes MongoDB connection pool."""
        if self.client:
            logger.info("Closing MongoDB connection pool.")
            self.client.close()
            self.client = None
            self.db = None


db_manager = MongoDBManager()

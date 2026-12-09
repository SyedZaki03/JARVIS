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
        try:
            logger.info(f"Connecting to MongoDB at {settings.MONGODB_URL}")
            self.client = AsyncIOMotorClient(settings.MONGODB_URL)
            self.db = self.client[settings.MONGODB_DATABASE]
            logger.info(f"Successfully initialized MongoDB database: '{settings.MONGODB_DATABASE}'")
        except Exception as e:
            logger.error(f"Failed to connect to MongoDB: {str(e)}")
            # Database fails grace period: allow app startup even if Mongo is offline temporarily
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

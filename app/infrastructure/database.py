# app/infrastructure/database.py
from ..domain.repositories import FileRepository
from .repositories import MongoFileRepository
from motor.motor_asyncio import AsyncIOMotorClient
from ..core.config import settings

class Database:
    def __init__(self):
        self.client = None
        self.db = None

    async def connect(self):
        """Подключиться к MongoDB"""
        self.client = AsyncIOMotorClient(settings.MONGO_URI)
        self.db = self.client[settings.DB_NAME]

    async def disconnect(self):
        """Отключиться от MongoDB"""
        if self.client:
            self.client.close()

    def get_file_repository(self) -> FileRepository:
        """Получить репозиторий файлов"""
        if not self.db:
            raise RuntimeError("Database not connected. Call connect() first.")
        return MongoFileRepository(self.db.files)
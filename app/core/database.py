# app/core/database.py
from motor.motor_asyncio import AsyncIOMotorClient
from .config import settings
# Импортируем репозиторий. Убедитесь, что путь правильный.
# Предполагается, что MongoFileRepository находится в app.infrastructure.repositories
# Используйте правильный путь к вашему MongoFileRepository
from app.infrastructure.repositories import MongoFileRepository 

class Database:
    def __init__(self):
        self.client = None
        self.db = None
    
    async def connect(self):
        self.client = AsyncIOMotorClient(settings.MONGO_URI)
        self.db = self.client[settings.DB_NAME]
        
    async def disconnect(self):
        if self.client:
            self.client.close()
            
    def get_db(self):
        """Возвращает объект базы данных (AsyncIOMotorDatabase)"""
        return self.db
        
    def get_file_repository(self):
        """Создает и возвращает экземпляр MongoFileRepository"""
        # ИСПРАВЛЕНО: Явное сравнение с None вместо if not self.db:
        # Также добавлена проверка self.client для полноты
        if self.client is None or self.db is None: 
            raise RuntimeError("Database is not connected. Call connect() first.")
        # ИСПРАВЛЕНО: Передаем коллекцию files, а не всю базу данных
        return MongoFileRepository(self.db.files)

# Глобальный экземпляр для основного приложения
db = Database()
# tests/conftest.py
import pytest
import json
import os
from io import BytesIO
# Импорты для фикстур
# Убедитесь, что путь правильный. Если Database в app.core.database, используйте его.
# from app.core.database import Database # Если Database определен тут
# ИЛИ, если у вас есть отдельный тестовый database.py в infrastructure:
# from app.infrastructure.database import Database

# Для этого примера предположим, что Database находится в app.core.database
# Если это не так, пожалуйста, уточните путь.
from app.core.database import Database

# Для mock_storage_repo
from app.domain.repositories import StorageRepository # Предполагаемый путь

@pytest.fixture
def anyio_backend():
    return 'asyncio'

# Переписываем test_db как асинхронную фикстуру с function scope
# Это гарантирует, что подключение/очистка/отключение происходят для каждого теста
@pytest.fixture(scope="function")
async def test_db():
    """Асинхронная фикстура для тестовой БД с очисткой после каждого теста."""
    # Создаём экземпляр Database
    # ВАЖНО: Создаем НОВЫЙ экземпляр для каждого теста, чтобы избежать конфликтов
    test_db_instance = Database()
    
    # Подключаемся к тестовой БД
    await test_db_instance.connect()
    
    # ИСПРАВЛЕНИЕ: Заменяем неправильную проверку на корректную
    if test_db_instance.db is None:
         pytest.fail("Failed to connect to test database")
         
    # Передаем управление тесту
    # Возвращаем объект БД (AsyncIOMotorDatabase)
    yield test_db_instance.db 

    # Teardown: Этот код выполняется ПОСЛЕ теста
    try:
        # Очищаем коллекцию после теста
        # Убедитесь, что 'files' - это правильное имя вашей коллекции
        if test_db_instance.db is not None: # ИСПРАВЛЕНИЕ: правильная проверка
            await test_db_instance.db.files.delete_many({})
    except Exception as e:
        # Логируем предупреждение, но не прерываем teardown
        print(f"Warning: Failed to clean up test database collection: {e}")
    finally:
        # Отключаемся
        await test_db_instance.disconnect()


# УДАЛЯЕМ фикстуру clean_test_db с autouse=True
# Ее функциональность перенесена в teardown test_db выше.

@pytest.fixture
def mock_storage_repo():
    """Mock репозитория для S3."""
    # Импортируем внутри фикстуры, чтобы избежать циклических импортов
    # from app.domain.repositories import StorageRepository # Уже импортирован выше
    
    class MockStorageRepository(StorageRepository):
        def __init__(self):
            self.files = {}
            
        async def upload_file(self, file_content: bytes, s3_key: str, content_type: str) -> bool:
            self.files[s3_key] = {"content": file_content, "content_type": content_type}
            return True
            
        async def download_file(self, s3_key: str) -> bytes:
            file_data = self.files.get(s3_key)
            return file_data["content"] if file_data else None
            
        async def delete_file(self, s3_key: str) -> bool:
            if s3_key in self.files:
                del self.files[s3_key]
                return True
            return False
            
        async def get_file_url(self, s3_key: str, expiry: int = 3600) -> str:
            if s3_key in self.files:
                return f"http://localhost:9000/test-bucket/{s3_key}?expires={expiry}"
            return None
            
    return MockStorageRepository()

@pytest.fixture
def load_test_data():
    """Фикстура для загрузки тестовых данных из JSON."""
    def _loader(filename: str, key: str = None):
        # Используем os.path.join для кроссплатформенной совместимости
        filepath = os.path.join(os.path.dirname(__file__), "data", filename)
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
            return data[key] if key else data
        except FileNotFoundError:
            raise FileNotFoundError(f"Test data file not found: {filepath}")
        except json.JSONDecodeError as e:
            raise ValueError(f"Error decoding JSON file {filepath}: {e}")
    return _loader

@pytest.fixture
def sample_file(load_test_data):
    """Фикстура для создания тестового файла."""
    def _create_file(file_key: str):
        file_data = load_test_data("files.json", file_key)
        # Используем os.path.join для кроссплатформенной совместимости
        file_path = os.path.join(os.path.dirname(__file__), "data", "test_files", file_data['filename'])
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Тестовый файл не найден: {file_path}")
        with open(file_path, "rb") as f:
            content = f.read()
        file_obj = BytesIO(content)
        file_obj.name = file_data['filename']
        # Убедитесь, что content_type устанавливается корректно
        file_obj.content_type = file_data.get('content_type', 'application/octet-stream') 
        file_obj.seek(0)
        return file_obj, file_data
    return _create_file
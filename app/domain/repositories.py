# app/domain/repositories.py
from abc import ABC, abstractmethod
from typing import List, Optional
from .models import FileInfo

class FileRepository(ABC):
    @abstractmethod
    async def save_file_info(self, file_info: FileInfo) -> FileInfo:
        """Сохранить метаданные файла в БД"""
        pass

    @abstractmethod
    async def get_file_info(self, file_id: str) -> Optional[FileInfo]:
        """Получить метаданные файла по ID"""
        pass

    @abstractmethod
    async def delete_file_info(self, file_id: str) -> bool:
        """Удалить метаданные файла из БД"""
        pass

    @abstractmethod
    async def list_files(self, uploaded_by: Optional[str] = None) -> List[FileInfo]:
        """Получить список файлов, опционально по пользователю"""
        pass

class StorageRepository(ABC):
    @abstractmethod
    async def upload_file(self, file_content: bytes, s3_key: str, content_type: str) -> bool:
        """Загрузить файл в S3"""
        pass

    @abstractmethod
    async def download_file(self, s3_key: str) -> Optional[bytes]:
        """Скачать файл из S3"""
        pass

    @abstractmethod
    async def delete_file(self, s3_key: str) -> bool:
        """Удалить файл из S3"""
        pass

    @abstractmethod
    async def get_file_url(self, s3_key: str, expiry: int = 3600) -> Optional[str]:
        """Получить временную ссылку для скачивания"""
        pass
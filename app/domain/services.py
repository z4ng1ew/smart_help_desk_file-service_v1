# app/domain/services.py
from .repositories import FileRepository, StorageRepository
from .models import FileInfo, FileUploadResult
from typing import List, Optional, Tuple
from datetime import datetime
import os
import uuid

class FileService:
    def __init__(self, file_repository: FileRepository, storage_repository: StorageRepository):
        self.file_repository = file_repository
        self.storage_repository = storage_repository

    def _generate_s3_key(self, filename: str, user_id: Optional[str] = None) -> str:
        """Генерировать ключ S3 с организацией по датам"""
        now = datetime.now()
        unique_id = str(uuid.uuid4())
        
        # Создаем путь: files/year/month/day/uuid_filename
        s3_key = f"files/{now.year}/{now.month:02d}/{now.day:02d}/{unique_id}_{filename}"
        return s3_key

    def _validate_file(self, filename: str, content: bytes, allowed_extensions: List[str], max_size: int) -> Tuple[bool, str]:
        """Валидация файла"""
        # Проверка размера
        if len(content) > max_size:
            return False, f"File size exceeds maximum allowed size ({max_size} bytes)"
        
        # Проверка расширения
        file_extension = filename.lower().split('.')[-1] if '.' in filename else ''
        if file_extension not in [ext.lower() for ext in allowed_extensions]:
            return False, f"File extension '{file_extension}' not allowed"
            
        return True, "Valid"

    async def upload_file(
        self, 
        filename: str, 
        content: bytes, 
        content_type: str,
        uploaded_by: Optional[str] = None,
        allowed_extensions: List[str] = None,
        max_size: int = 10485760  # 10MB default
    ) -> FileUploadResult:
        """Загрузить файл"""
        
        # Валидация
        is_valid, error_message = self._validate_file(
            filename, content, allowed_extensions or [], max_size
        )
        if not is_valid:
            raise ValueError(error_message)

        # Генерация S3 ключа
        s3_key = self._generate_s3_key(filename, uploaded_by)
        
        # Загрузка в S3
        upload_success = await self.storage_repository.upload_file(
            content, s3_key, content_type
        )
        if not upload_success:
            raise RuntimeError("Failed to upload file to storage")

        # Сохранение метаданных
        file_info = FileInfo(
            filename=filename,
            original_filename=filename,
            content_type=content_type,
            size=len(content),
            s3_key=s3_key,
            bucket_name="task-attachments",  # Можно вынести в конфиг
            uploaded_by=uploaded_by
        )
        
        saved_file = await self.file_repository.save_file_info(file_info)
        
        # Получение URL для скачивания
        download_url = await self.storage_repository.get_file_url(s3_key)
        
        return FileUploadResult(
            file_id=saved_file.id,
            filename=saved_file.filename,
            size=saved_file.size,
            download_url=download_url or f"/files/{saved_file.id}/download"
        )

    async def get_file_info(self, file_id: str) -> Optional[FileInfo]:
        """Получить информацию о файле"""
        return await self.file_repository.get_file_info(file_id)

    async def download_file(self, file_id: str) -> Optional[Tuple[bytes, str, str]]:
        """Скачать файл - возвращает (content, filename, content_type)"""
        file_info = await self.file_repository.get_file_info(file_id)
        if not file_info:
            return None
            
        content = await self.storage_repository.download_file(file_info.s3_key)
        if not content:
            return None
            
        return content, file_info.filename, file_info.content_type

    async def delete_file(self, file_id: str) -> bool:
        """Удалить файл"""
        file_info = await self.file_repository.get_file_info(file_id)
        if not file_info:
            return False
            
        # Удаление из S3
        storage_deleted = await self.storage_repository.delete_file(file_info.s3_key)
        
        # Удаление метаданных из БД  
        db_deleted = await self.file_repository.delete_file_info(file_id)
        
        return storage_deleted and db_deleted

    async def list_files(self, uploaded_by: Optional[str] = None) -> List[FileInfo]:
        """Список файлов"""
        return await self.file_repository.list_files(uploaded_by)
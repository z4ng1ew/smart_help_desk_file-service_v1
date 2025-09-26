# app/presentation/dependencies.py
from fastapi import Depends, Request
# Исправлен импорт Database - он в app.core, а не app.infrastructure
from ..core.database import Database
from ..infrastructure.repositories import MinIOStorageRepository

def get_database(request: Request) -> Database:
    """Получить Database из app.state"""
    return request.app.state.db

def get_storage_repository() -> MinIOStorageRepository:
    return MinIOStorageRepository()

def get_file_service(
    db: Database = Depends(get_database),
    storage: MinIOStorageRepository = Depends(get_storage_repository)
) -> 'FileService':
    # Импортируем FileService локально, чтобы избежать циклического импорта
    from ..domain.services import FileService
    # Теперь db.get_file_repository() должен работать правильно
    return FileService(db.get_file_repository(), storage)
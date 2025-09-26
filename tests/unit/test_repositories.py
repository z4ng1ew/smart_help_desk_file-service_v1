import pytest
from app.infrastructure.repositories import MongoFileRepository
from app.domain.models import FileInfo
import uuid
from datetime import datetime

@pytest.mark.asyncio
class TestMongoFileRepository:
    
    async def test_save_and_get_file_info(self, test_db):
        """Тест сохранения и получения файла"""
        # Arrange
        repo = MongoFileRepository(test_db.files)  # ИСПРАВЛЕНИЕ: убираем лишний .db
        file_info = FileInfo(
            filename="test.jpg",
            original_filename="my_test.jpg", 
            content_type="image/jpeg",
            size=1024,
            s3_key="files/2024/01/test.jpg",
            bucket_name="test-bucket",
            uploaded_by="user_123"
        )
        
        # Act
        saved_file = await repo.save_file_info(file_info)
        retrieved_file = await repo.get_file_info(saved_file.id)
        
        # Assert
        assert saved_file.id == file_info.id
        assert retrieved_file is not None
        assert retrieved_file.filename == "test.jpg"
        assert retrieved_file.uploaded_by == "user_123"

    async def test_delete_file_info(self, test_db):
        """Тест удаления информации о файле"""
        # Arrange
        repo = MongoFileRepository(test_db.files)  # ИСПРАВЛЕНИЕ
        file_info = FileInfo(
            filename="delete_me.pdf",
            original_filename="delete_me.pdf",
            content_type="application/pdf", 
            size=2048,
            s3_key="files/2024/01/delete_me.pdf",
            bucket_name="test-bucket"
        )
        
        saved_file = await repo.save_file_info(file_info)
        
        # Act
        deleted = await repo.delete_file_info(saved_file.id)
        retrieved_file = await repo.get_file_info(saved_file.id)
        
        # Assert
        assert deleted is True
        assert retrieved_file is None

    async def test_list_files_with_filter(self, test_db):
        """Тест получения списка файлов с фильтром"""
        # Arrange
        repo = MongoFileRepository(test_db.files)  # ИСПРАВЛЕНИЕ
        
        # Создаем файлы для разных пользователей
        file1 = FileInfo(
            filename="user1_file1.jpg", original_filename="user1_file1.jpg",
            content_type="image/jpeg", size=1024, s3_key="path1", 
            bucket_name="test", uploaded_by="user1"
        )
        file2 = FileInfo(
            filename="user1_file2.png", original_filename="user1_file2.png",
            content_type="image/png", size=2048, s3_key="path2",
            bucket_name="test", uploaded_by="user1"
        )
        file3 = FileInfo(
            filename="user2_file1.pdf", original_filename="user2_file1.pdf",
            content_type="application/pdf", size=4096, s3_key="path3",
            bucket_name="test", uploaded_by="user2"
        )
        
        await repo.save_file_info(file1)
        await repo.save_file_info(file2) 
        await repo.save_file_info(file3)
        
        # Act
        all_files = await repo.list_files()
        user1_files = await repo.list_files("user1")
        user2_files = await repo.list_files("user2")
        
        # Assert
        assert len(all_files) == 3
        assert len(user1_files) == 2
        assert len(user2_files) == 1
        
        user1_filenames = [f.filename for f in user1_files]
        assert "user1_file1.jpg" in user1_filenames
        assert "user1_file2.png" in user1_filenames

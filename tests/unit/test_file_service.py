# tests/unit/test_file_service.py
import pytest
from app.domain.services import FileService
from app.infrastructure.repositories import MongoFileRepository
from datetime import datetime

# 🆕 ВАЛИДАТОРЫ — вынесены отдельно для переиспользования

def _validate_file_upload_result(result, expected_filename: str, expected_content: bytes):
    """Валидатор результата загрузки файла."""
    assert result.filename == expected_filename
    assert result.size == len(expected_content)
    assert result.file_id is not None
    assert result.download_url is not None
    return True

def _validate_file_info(file_info, expected_data: dict):
    """Валидатор метаданных файла."""
    assert file_info.filename == expected_data["filename"]
    assert file_info.content_type == expected_data["content_type"]
    assert file_info.size == expected_data["size"]
    assert file_info.uploaded_by == expected_data.get("uploaded_by")
    return True

@pytest.mark.asyncio
class TestFileService:
    
    async def test_upload_file_success(self, test_db, mock_storage_repo, load_test_data):
        """
        Тест: Успешная загрузка файла.
        """

        # === Arrange ===
        file_repo = MongoFileRepository(test_db.db.files)
        service = FileService(file_repo, mock_storage_repo)
        
        test_data = load_test_data("files.json", "valid_txt")
        content = b"Hello, this is a test content."

        # === Act ===
        result = await service.upload_file(
            filename=test_data["filename"],
            content=content,
            content_type=test_data["content_type"],
            uploaded_by="user_123",
            allowed_extensions=test_data["allowed_extensions"],
            max_size=test_data["max_size"]
        )

        # === Assert ===
        assert _validate_file_upload_result(result, test_data["filename"], content)

    async def test_upload_file_invalid_extension(self, test_db, mock_storage_repo, load_test_data):
        """
        Тест: Загрузка файла с недопустимым расширением.
        """

        # === Arrange ===
        file_repo = MongoFileRepository(test_db.db.files)
        service = FileService(file_repo, mock_storage_repo)
        
        test_data = load_test_data("files.json", "invalid_exe")
        content = b"malicious content"

        # === Act & Assert ===
        with pytest.raises(ValueError, match="File extension"):
            await service.upload_file(
                filename=test_data["filename"],
                content=content,
                content_type=test_data["content_type"],
                allowed_extensions=test_data["allowed_extensions"],
                max_size=test_data["max_size"]
            )
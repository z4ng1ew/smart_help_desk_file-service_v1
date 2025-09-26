# app/domain/models.py
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional
from datetime import datetime
import uuid

class FileInfo(BaseModel):
    id: Optional[str] = Field(default_factory=lambda: str(uuid.uuid4()))
    filename: str
    original_filename: str
    content_type: str
    size: int
    s3_key: str  # путь в S3
    bucket_name: str
    uploaded_by: Optional[str] = None  # user ID
    created_at: datetime = Field(default_factory=datetime.now)
    
    # ✅ Pydantic V2: ConfigDict вместо class Config
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "id": "123e4567-e89b-12d3-a456-426614174000",
                "filename": "document.pdf",
                "original_filename": "my_document.pdf", 
                "content_type": "application/pdf",
                "size": 1024000,
                "s3_key": "files/2024/01/18/123e4567-e89b-12d3-a456-426614174000_document.pdf",
                "bucket_name": "task-attachments",
                "uploaded_by": "user_123"
            }
        }
    )

    # ✅ Pydantic V2: Кастомный сериализатор вместо json_encoders
    @classmethod
    def serialize_datetime(cls, v: datetime) -> str:
        return v.isoformat()

    # Если хочешь применить сериализатор ко всем полям типа datetime:
    # Можно использовать @field_serializer, но для created_at и так default_factory=datetime.now — сериализуется автоматически в ISO.

class FileUploadResult(BaseModel):
    file_id: str
    filename: str
    size: int
    download_url: str

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "file_id": "123e4567-e89b-12d3-a456-426614174000",
                "filename": "document.pdf",
                "size": 1024000,
                "download_url": "http://localhost:9000/task-attachments/files/2024/01/18/123e4567-e89b-12d3-a456-426614174000_document.pdf"
            }
        }
    )
# app/presentation/schemas.py
from pydantic import BaseModel, ConfigDict
from typing import Optional, List
from datetime import datetime


class FileUploadResponse(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "file_id": "123e4567-e89b-12d3-a456-426614174000",
                "filename": "document.pdf",
                "size": 1024000,
                "download_url": "/files/123e4567-e89b-12d3-a456-426614174000/download"
            }
        }
    )
    
    file_id: str
    filename: str
    size: int
    download_url: str


class FileInfoResponse(BaseModel):
    model_config = ConfigDict(
        json_encoders={
            datetime: lambda v: v.isoformat()
        },
        json_schema_extra={
            "example": {
                "id": "123e4567-e89b-12d3-a456-426614174000",
                "filename": "document.pdf",
                "original_filename": "my_document.pdf",
                "content_type": "application/pdf",
                "size": 1024000,
                "uploaded_by": "user_123",
                "created_at": "2024-01-18T10:30:00"
            }
        }
    )
    
    id: str
    filename: str
    original_filename: str
    content_type: str
    size: int
    uploaded_by: Optional[str] = None
    created_at: datetime


class FileListResponse(BaseModel):
    files: List[FileInfoResponse]
    total: int
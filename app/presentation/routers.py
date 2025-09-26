# app/presentation/routers.py
from fastapi import APIRouter, HTTPException, status, Depends, UploadFile, File, Form, Response
from fastapi.responses import StreamingResponse
from ..domain.services import FileService
from .schemas import FileUploadResponse, FileInfoResponse, FileListResponse
from typing import List, Optional
from .dependencies import get_file_service
from ..core.config import settings
import io

router = APIRouter(prefix="/files", tags=["files"])

@router.post("/upload", response_model=FileUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_file(
    file: UploadFile = File(...),
    uploaded_by: Optional[str] = Form(None),
    service: FileService = Depends(get_file_service)
):
    """Загрузить файл"""
    try:
        # Чтение содержимого файла
        content = await file.read()
        
        # Загрузка через сервис
        result = await service.upload_file(
            filename=file.filename,
            content=content,
            content_type=file.content_type or "application/octet-stream",
            uploaded_by=uploaded_by,
            allowed_extensions=settings.ALLOWED_EXTENSIONS,
            max_size=settings.MAX_FILE_SIZE
        )
        
        return result
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error uploading file: {str(e)}")

@router.get("/{file_id}", response_model=FileInfoResponse)
async def get_file_info(file_id: str, service: FileService = Depends(get_file_service)):
    """Получить информацию о файле"""
    try:
        file_info = await service.get_file_info(file_id)
        if not file_info:
            raise HTTPException(status_code=404, detail="File not found")
        return file_info
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting file info: {str(e)}")

@router.get("/{file_id}/download")
async def download_file(file_id: str, service: FileService = Depends(get_file_service)):
    """Скачать файл"""
    try:
        download_result = await service.download_file(file_id)
        if not download_result:
            raise HTTPException(status_code=404, detail="File not found")
            
        content, filename, content_type = download_result
        
        return StreamingResponse(
            io.BytesIO(content),
            media_type=content_type,
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error downloading file: {str(e)}")

@router.delete("/{file_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_file(file_id: str, service: FileService = Depends(get_file_service)):
    """Удалить файл"""
    try:
        deleted = await service.delete_file(file_id)
        if not deleted:
            raise HTTPException(status_code=404, detail="File not found")
        return Response(status_code=status.HTTP_204_NO_CONTENT)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error deleting file: {str(e)}")

@router.get("/", response_model=FileListResponse)
async def list_files(
    uploaded_by: Optional[str] = None, 
    service: FileService = Depends(get_file_service)
):
    """Список файлов"""
    try:
        files = await service.list_files(uploaded_by)
        return FileListResponse(files=files, total=len(files))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error listing files: {str(e)}")

def setup_routes(app):
    app.include_router(router)

    @app.get("/health")
    async def health_check():
        return {"status": "healthy", "service": "file-service"}
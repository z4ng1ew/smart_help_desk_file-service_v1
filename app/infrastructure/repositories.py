# app/infrastructure/repositories.py
import asyncio  # ДОБАВЛЕНО: импорт asyncio для использования asyncio.to_thread
from motor.motor_asyncio import AsyncIOMotorCollection
from ..domain.repositories import FileRepository, StorageRepository
from ..domain.models import FileInfo
from typing import List, Optional
from bson import ObjectId
from ..core.config import settings
import boto3
from botocore.exceptions import ClientError
import logging

logger = logging.getLogger(__name__)


class MongoFileRepository(FileRepository):
    def __init__(self, collection: AsyncIOMotorCollection):
        self.collection = collection

    async def save_file_info(self, file_info: FileInfo) -> FileInfo:
        try:
            # ✅ Pydantic V2: .dict() → .model_dump()
            file_dict = file_info.model_dump(exclude_unset=True)
            
            # ИСПРАВЛЕНИЕ: Правильная работа с ID
            # Если ID уже есть, используем его как _id, иначе MongoDB создаст новый ObjectId
            if 'id' in file_dict and file_dict['id']:
                file_dict['_id'] = file_dict.pop('id')
            else:
                # Удаляем id, чтобы MongoDB сам создал _id
                file_dict.pop('id', None)

            # ✅ Вставляем документ
            result = await self.collection.insert_one(file_dict)
            if not result.inserted_id:
                raise RuntimeError("Failed to insert document into MongoDB")

            # ИСПРАВЛЕНИЕ: Обновляем ID в объекте file_info
            file_info.id = str(result.inserted_id)
            return file_info

        except Exception as e:
            logger.error(f"Error saving file info: {e}")
            raise RuntimeError(f"Failed to save file info: {e}")

    async def get_file_info(self, file_id: str) -> Optional[FileInfo]:
        try:
            # ИСПРАВЛЕНИЕ: Поиск по _id с правильным типом
            file_doc = await self.collection.find_one({"_id": ObjectId(file_id) if ObjectId.is_valid(file_id) else file_id})
            if file_doc:
                # ИСПРАВЛЕНИЕ: Конвертируем ObjectId в строку
                file_doc["id"] = str(file_doc.pop("_id"))
                # ✅ Pydantic V2: передаём словарь как есть — конструктор сам разберётся
                return FileInfo(**file_doc)
            return None
        except Exception as e:
            logger.error(f"Error getting file info: {e}")
            return None

    async def delete_file_info(self, file_id: str) -> bool:
        try:
            # ИСПРАВЛЕНИЕ: Удаление по _id с правильным типом
            result = await self.collection.delete_one({"_id": ObjectId(file_id) if ObjectId.is_valid(file_id) else file_id})
            return result.deleted_count > 0
        except Exception as e:
            logger.error(f"Error deleting file info: {e}")
            return False

    async def list_files(self, uploaded_by: Optional[str] = None) -> List[FileInfo]:
        try:
            query = {}
            if uploaded_by:
                query["uploaded_by"] = uploaded_by

            files = []
            async for file_doc in self.collection.find(query):
                # ИСПРАВЛЕНИЕ: Конвертируем ObjectId в строку перед созданием FileInfo
                file_doc["id"] = str(file_doc.pop("_id"))
                files.append(FileInfo(**file_doc))
            return files
        except Exception as e:
            logger.error(f"Error listing files: {e}")
            return []


class MinIOStorageRepository(StorageRepository):
    def __init__(self):
        self.client = boto3.client(
            's3',
            endpoint_url=f"{'https' if settings.S3_SECURE else 'http'}://{settings.S3_ENDPOINT}",
            aws_access_key_id=settings.S3_ACCESS_KEY,
            aws_secret_access_key=settings.S3_SECRET_KEY,
            region_name='us-east-1'  # MinIO default
        )
        self.bucket_name = settings.S3_BUCKET_NAME
        self._ensure_bucket_exists()

    def _ensure_bucket_exists(self):
        """Создать bucket если не существует"""
        try:
            self.client.head_bucket(Bucket=self.bucket_name)
        except ClientError as e:
            if e.response['Error']['Code'] == '404':
                try:
                    self.client.create_bucket(Bucket=self.bucket_name)
                    logger.info(f"Created bucket: {self.bucket_name}")
                except ClientError as create_error:
                    logger.error(f"Failed to create bucket: {create_error}")
                    raise
            else:
                logger.error(f"Error checking bucket: {e}")
                raise

    async def upload_file(self, file_content: bytes, s3_key: str, content_type: str) -> bool:
        try:
            # ✅ boto3 — синхронный клиент, оборачиваем в asyncio.to_thread
            await asyncio.to_thread(
                self.client.put_object,
                Bucket=self.bucket_name,
                Key=s3_key,
                Body=file_content,
                ContentType=content_type
            )
            logger.info(f"Successfully uploaded file: {s3_key}")
            return True
        except ClientError as e:
            logger.error(f"Failed to upload file {s3_key}: {e}")
            return False
        except Exception as e:
            logger.error(f"Unexpected error uploading file {s3_key}: {e}")
            return False

    async def download_file(self, s3_key: str) -> Optional[bytes]:
        try:
            # ✅ Оборачиваем в asyncio.to_thread
            response = await asyncio.to_thread(
                self.client.get_object,
                Bucket=self.bucket_name,
                Key=s3_key
            )
            return response['Body'].read()
        except ClientError as e:
            logger.error(f"Failed to download file {s3_key}: {e}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error downloading file {s3_key}: {e}")
            return None

    async def delete_file(self, s3_key: str) -> bool:
        try:
            # ✅ Оборачиваем в asyncio.to_thread
            await asyncio.to_thread(
                self.client.delete_object,
                Bucket=self.bucket_name,
                Key=s3_key
            )
            logger.info(f"Successfully deleted file: {s3_key}")
            return True
        except ClientError as e:
            logger.error(f"Failed to delete file {s3_key}: {e}")
            return False
        except Exception as e:
            logger.error(f"Unexpected error deleting file {s3_key}: {e}")
            return False

    async def get_file_url(self, s3_key: str, expiry: int = 3600) -> Optional[str]:
        try:
            # ✅ Оборачиваем в asyncio.to_thread
            url = await asyncio.to_thread(
                self.client.generate_presigned_url,
                'get_object',
                Params={'Bucket': self.bucket_name, 'Key': s3_key},
                ExpiresIn=expiry
            )
            return url
        except ClientError as e:
            logger.error(f"Failed to generate presigned URL for {s3_key}: {e}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error generating URL for {s3_key}: {e}")
            return None
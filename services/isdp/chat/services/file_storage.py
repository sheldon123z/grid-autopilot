"""
File Storage Service

Handles file upload, storage, and retrieval.
Supports local filesystem and MinIO/S3 storage backends.
"""

import hashlib
import logging
import os
import uuid
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import BinaryIO, Optional

from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class StorageBackend(str, Enum):
    """Storage backend types."""

    LOCAL = "local"
    MINIO = "minio"
    S3 = "s3"


class FileMetadata(BaseModel):
    """File metadata."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    filename: str
    content_type: str
    size: int
    checksum: str
    storage_path: str
    storage_backend: StorageBackend = StorageBackend.LOCAL
    created_at: datetime = Field(default_factory=datetime.utcnow)
    metadata: dict = Field(default_factory=dict)


class FileStorageConfig:
    """File storage configuration."""

    def __init__(
        self,
        backend: StorageBackend = StorageBackend.LOCAL,
        local_path: str = "/tmp/chat-files",
        minio_endpoint: Optional[str] = None,
        minio_access_key: Optional[str] = None,
        minio_secret_key: Optional[str] = None,
        minio_bucket: str = "chat-files",
        minio_secure: bool = True,
        max_file_size: int = 50 * 1024 * 1024,  # 50MB
        allowed_extensions: Optional[set[str]] = None,
    ):
        self.backend = backend
        self.local_path = local_path
        self.minio_endpoint = minio_endpoint
        self.minio_access_key = minio_access_key
        self.minio_secret_key = minio_secret_key
        self.minio_bucket = minio_bucket
        self.minio_secure = minio_secure
        self.max_file_size = max_file_size
        self.allowed_extensions = allowed_extensions or {
            # Documents
            "pdf",
            "doc",
            "docx",
            "xls",
            "xlsx",
            "csv",
            "json",
            "txt",
            "md",
            # Images
            "jpg",
            "jpeg",
            "png",
            "gif",
            "webp",
            "svg",
            # CAD
            "dxf",
            "dwg",
            # Archives
            "zip",
        }


class FileStorage:
    """
    File storage service.

    Provides unified interface for file operations across different storage backends.
    """

    def __init__(self, config: Optional[FileStorageConfig] = None):
        self.config = config or FileStorageConfig()
        self._minio_client = None
        self._init_storage()

    def _init_storage(self) -> None:
        """Initialize storage backend."""
        if self.config.backend == StorageBackend.LOCAL:
            # Create local storage directory
            Path(self.config.local_path).mkdir(parents=True, exist_ok=True)
            logger.info(f"Local file storage initialized at {self.config.local_path}")

        elif self.config.backend in [StorageBackend.MINIO, StorageBackend.S3]:
            self._init_minio()

    def _init_minio(self) -> None:
        """Initialize MinIO/S3 client."""
        try:
            from minio import Minio

            self._minio_client = Minio(
                self.config.minio_endpoint,
                access_key=self.config.minio_access_key,
                secret_key=self.config.minio_secret_key,
                secure=self.config.minio_secure,
            )

            # Ensure bucket exists
            if not self._minio_client.bucket_exists(self.config.minio_bucket):
                self._minio_client.make_bucket(self.config.minio_bucket)
                logger.info(f"Created MinIO bucket: {self.config.minio_bucket}")

            logger.info(f"MinIO client initialized: {self.config.minio_endpoint}")

        except ImportError:
            logger.error("minio package not installed, falling back to local storage")
            self.config.backend = StorageBackend.LOCAL
            Path(self.config.local_path).mkdir(parents=True, exist_ok=True)

        except Exception as e:
            logger.error(f"Failed to initialize MinIO: {e}")
            raise

    async def save(
        self,
        file: BinaryIO,
        filename: str,
        content_type: str,
        metadata: Optional[dict] = None,
    ) -> FileMetadata:
        """
        Save a file to storage.

        Args:
            file: File content as binary stream
            filename: Original filename
            content_type: MIME type
            metadata: Optional additional metadata

        Returns:
            FileMetadata with storage information
        """
        # Validate extension
        ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
        if ext not in self.config.allowed_extensions:
            raise ValueError(f"File extension not allowed: {ext}")

        # Read content and calculate checksum
        content = file.read()
        size = len(content)

        # Validate size
        if size > self.config.max_file_size:
            raise ValueError(
                f"File too large: {size} bytes (max: {self.config.max_file_size})"
            )

        checksum = hashlib.sha256(content).hexdigest()

        # Generate storage path
        file_id = str(uuid.uuid4())
        date_prefix = datetime.utcnow().strftime("%Y/%m/%d")
        storage_path = f"{date_prefix}/{file_id}/{filename}"

        # Save to backend
        if self.config.backend == StorageBackend.LOCAL:
            await self._save_local(storage_path, content)
        else:
            await self._save_minio(storage_path, content, content_type)

        return FileMetadata(
            id=file_id,
            filename=filename,
            content_type=content_type,
            size=size,
            checksum=checksum,
            storage_path=storage_path,
            storage_backend=self.config.backend,
            metadata=metadata or {},
        )

    async def _save_local(self, storage_path: str, content: bytes) -> None:
        """Save file to local filesystem."""
        full_path = Path(self.config.local_path) / storage_path
        full_path.parent.mkdir(parents=True, exist_ok=True)
        full_path.write_bytes(content)
        logger.debug(f"Saved file to local: {full_path}")

    async def _save_minio(
        self, storage_path: str, content: bytes, content_type: str
    ) -> None:
        """Save file to MinIO/S3."""
        from io import BytesIO

        self._minio_client.put_object(
            self.config.minio_bucket,
            storage_path,
            BytesIO(content),
            len(content),
            content_type=content_type,
        )
        logger.debug(f"Saved file to MinIO: {storage_path}")

    async def read(self, storage_path: str) -> bytes:
        """
        Read a file from storage.

        Args:
            storage_path: Path to the file in storage

        Returns:
            File content as bytes
        """
        if self.config.backend == StorageBackend.LOCAL:
            return await self._read_local(storage_path)
        else:
            return await self._read_minio(storage_path)

    async def _read_local(self, storage_path: str) -> bytes:
        """Read file from local filesystem."""
        full_path = Path(self.config.local_path) / storage_path
        if not full_path.exists():
            raise FileNotFoundError(f"File not found: {storage_path}")
        return full_path.read_bytes()

    async def _read_minio(self, storage_path: str) -> bytes:
        """Read file from MinIO/S3."""
        try:
            response = self._minio_client.get_object(
                self.config.minio_bucket, storage_path
            )
            return response.read()
        finally:
            response.close()
            response.release_conn()

    async def delete(self, storage_path: str) -> bool:
        """
        Delete a file from storage.

        Args:
            storage_path: Path to the file in storage

        Returns:
            True if deletion succeeded
        """
        try:
            if self.config.backend == StorageBackend.LOCAL:
                return await self._delete_local(storage_path)
            else:
                return await self._delete_minio(storage_path)
        except Exception as e:
            logger.error(f"Failed to delete file {storage_path}: {e}")
            return False

    async def _delete_local(self, storage_path: str) -> bool:
        """Delete file from local filesystem."""
        full_path = Path(self.config.local_path) / storage_path
        if full_path.exists():
            full_path.unlink()
            # Try to remove empty parent directories
            try:
                full_path.parent.rmdir()
            except OSError:
                pass
            return True
        return False

    async def _delete_minio(self, storage_path: str) -> bool:
        """Delete file from MinIO/S3."""
        self._minio_client.remove_object(self.config.minio_bucket, storage_path)
        return True

    async def get_url(
        self, storage_path: str, expires_hours: int = 1
    ) -> Optional[str]:
        """
        Get a presigned URL for file access.

        Args:
            storage_path: Path to the file in storage
            expires_hours: URL expiration time in hours

        Returns:
            Presigned URL or None if not supported
        """
        if self.config.backend == StorageBackend.LOCAL:
            # Local files don't have URLs, return path
            return f"/api/v1/files/download/{storage_path}"

        from datetime import timedelta

        try:
            url = self._minio_client.presigned_get_object(
                self.config.minio_bucket,
                storage_path,
                expires=timedelta(hours=expires_hours),
            )
            return url
        except Exception as e:
            logger.error(f"Failed to generate presigned URL: {e}")
            return None

    async def exists(self, storage_path: str) -> bool:
        """
        Check if a file exists in storage.

        Args:
            storage_path: Path to the file in storage

        Returns:
            True if file exists
        """
        if self.config.backend == StorageBackend.LOCAL:
            full_path = Path(self.config.local_path) / storage_path
            return full_path.exists()
        else:
            try:
                self._minio_client.stat_object(self.config.minio_bucket, storage_path)
                return True
            except Exception:
                return False

    def get_full_path(self, storage_path: str) -> str:
        """
        Get the full filesystem path for local storage.

        Args:
            storage_path: Relative storage path

        Returns:
            Full filesystem path
        """
        if self.config.backend != StorageBackend.LOCAL:
            raise ValueError("Full path only available for local storage")
        return str(Path(self.config.local_path) / storage_path)


# Create singleton instance from environment config
def create_file_storage() -> FileStorage:
    """Create file storage instance from environment configuration."""
    backend = os.getenv("FILE_STORAGE_BACKEND", "local")

    config = FileStorageConfig(
        backend=StorageBackend(backend),
        local_path=os.getenv("FILE_STORAGE_LOCAL_PATH", "/tmp/chat-files"),
        minio_endpoint=os.getenv("MINIO_ENDPOINT"),
        minio_access_key=os.getenv("MINIO_ACCESS_KEY"),
        minio_secret_key=os.getenv("MINIO_SECRET_KEY"),
        minio_bucket=os.getenv("MINIO_BUCKET", "chat-files"),
        minio_secure=os.getenv("MINIO_SECURE", "true").lower() == "true",
        max_file_size=int(os.getenv("MAX_FILE_SIZE", str(50 * 1024 * 1024))),
    )

    return FileStorage(config)


# Singleton instance
file_storage = create_file_storage()

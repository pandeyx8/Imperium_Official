import hashlib
import uuid
from abc import ABC, abstractmethod
from pathlib import Path

import aiofiles

try:
    from app.core.config import settings
    from app.core.logging import logger
except ImportError:
    from backend.app.core.config import settings
    from backend.app.core.logging import logger


class StorageService(ABC):
    """Abstract interface for file storage operations."""

    @abstractmethod
    async def save_file(self, filename: str, content: bytes) -> tuple[str, str, int]:
        """
        Saves file content.
        Returns (relative_file_path, sha256_hash, file_size_bytes).
        """

    @abstractmethod
    async def get_file_bytes(self, file_path: str) -> bytes:
        """Retrieves raw file bytes."""

    @abstractmethod
    def get_absolute_path(self, file_path: str) -> str:
        """Returns local absolute path for libraries requiring a file system path."""

    @abstractmethod
    async def delete_file(self, file_path: str) -> bool:
        """Deletes a file from storage."""


class LocalStorageService(StorageService):
    """Local disk storage with secure UUID pathing and traversal protection."""

    def __init__(self, base_dir: str | None = None):
        self.base_dir = Path(base_dir or settings.UPLOAD_DIR).resolve()
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def _get_safe_path(self, file_path: str) -> Path:
        resolved = (self.base_dir / file_path).resolve()
        if not str(resolved).startswith(str(self.base_dir)):
            raise ValueError("Potential path traversal detected.")
        return resolved

    async def save_file(self, filename: str, content: bytes) -> tuple[str, str, int]:
        clean_ext = Path(filename).suffix.lower()
        unique_name = f"{uuid.uuid4().hex}{clean_ext}"
        destination = self.base_dir / unique_name

        hasher = hashlib.sha256()
        hasher.update(content)
        file_hash = hasher.hexdigest()
        file_size = len(content)

        async with aiofiles.open(destination, "wb") as f:
            await f.write(content)

        logger.info(f"analysis_file_stored file_type={clean_ext} file_size={file_size}")
        return unique_name, file_hash, file_size

    async def get_file_bytes(self, file_path: str) -> bytes:
        safe_path = self._get_safe_path(file_path)
        if not safe_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        async with aiofiles.open(safe_path, "rb") as f:
            return await f.read()

    def get_absolute_path(self, file_path: str) -> str:
        safe_path = self._get_safe_path(file_path)
        return str(safe_path)

    async def delete_file(self, file_path: str) -> bool:
        try:
            safe_path = self._get_safe_path(file_path)
            if safe_path.exists():
                safe_path.unlink()
                return True
            return False
        except Exception as exc:
            logger.error(f"Failed to delete file {file_path}: {exc}")
            return False


class S3StorageService(StorageService):
    """
    S3 / MinIO compatible storage implementation stub.
    Ready for cloud deployments when S3 credentials are provided.
    """

    def __init__(self):
        self.endpoint = settings.S3_ENDPOINT
        self.bucket = settings.S3_BUCKET
        self.access_key = settings.S3_ACCESS_KEY
        self.secret_key = settings.S3_SECRET_KEY
        self.region = settings.S3_REGION

    async def save_file(self, filename: str, content: bytes) -> tuple[str, str, int]:
        raise NotImplementedError("S3 storage configured for production cloud deployment.")

    async def get_file_bytes(self, file_path: str) -> bytes:
        raise NotImplementedError("S3 storage configured for production cloud deployment.")

    def get_absolute_path(self, file_path: str) -> str:
        raise NotImplementedError("S3 storage does not expose local filesystem paths.")

    async def delete_file(self, file_path: str) -> bool:
        raise NotImplementedError("S3 storage configured for production cloud deployment.")


def get_storage_service() -> StorageService:
    if settings.STORAGE_BACKEND == "s3" and settings.S3_ENDPOINT:
        return S3StorageService()
    return LocalStorageService()


storage_service = get_storage_service()

import logging
import os
from typing import Optional

from app.core.config import settings

logger = logging.getLogger(__name__)


class S3StorageService:
    """S3-compatible persistent object storage adapter (supports Neon Object Storage, Cloudflare R2, AWS S3)."""

    def __init__(self) -> None:
        self._client = None

    def is_configured(self) -> bool:
        return bool(
            settings.S3_BUCKET_NAME
            and settings.AWS_ACCESS_KEY_ID
            and settings.AWS_SECRET_ACCESS_KEY
        )

    def _get_client(self):
        if not self.is_configured():
            return None
        if self._client is not None:
            return self._client
        try:
            import boto3
            from botocore.config import Config

            kwargs = {
                "service_name": "s3",
                "aws_access_key_id": settings.AWS_ACCESS_KEY_ID,
                "aws_secret_access_key": settings.AWS_SECRET_ACCESS_KEY,
                "region_name": settings.AWS_REGION or "us-east-1",
                "config": Config(
                    signature_version="s3v4",
                    s3={"addressing_style": "path"},
                    connect_timeout=8,
                    read_timeout=30,
                ),
            }
            if settings.AWS_ENDPOINT_URL_S3:
                kwargs["endpoint_url"] = settings.AWS_ENDPOINT_URL_S3
            self._client = boto3.client(**kwargs)
            return self._client
        except Exception as exc:
            logger.warning("Failed to initialize S3 client: %s", exc)
            return None

    def check_connection(self) -> tuple[bool, str]:
        if not self.is_configured():
            return False, "Object storage credentials not configured"
        client = self._get_client()
        if not client:
            return False, "Unable to initialize boto3 S3 client"
        try:
            client.head_bucket(Bucket=settings.S3_BUCKET_NAME)
            return True, f"Connected to bucket '{settings.S3_BUCKET_NAME}'"
        except Exception as exc:
            return False, f"Bucket check failed: {exc}"

    def object_exists(self, object_key: str) -> bool:
        client = self._get_client()
        if not client:
            return False
        try:
            client.head_object(Bucket=settings.S3_BUCKET_NAME, Key=object_key)
            return True
        except Exception:
            return False

    def upload_file(self, local_path: str, object_key: str, content_type: Optional[str] = None) -> bool:
        if not os.path.exists(local_path):
            return False
        client = self._get_client()
        if not client:
            return False
        try:
            extra = {"ContentType": content_type} if content_type else {}
            client.upload_file(local_path, settings.S3_BUCKET_NAME, object_key, ExtraArgs=extra or None)
            return True
        except Exception as exc:
            logger.warning("S3 upload failed (%s -> %s): %s", local_path, object_key, exc)
            return False

    def download_file(self, object_key: str, local_path: str) -> bool:
        client = self._get_client()
        if not client:
            return False
        try:
            os.makedirs(os.path.dirname(local_path), exist_ok=True)
            client.download_file(settings.S3_BUCKET_NAME, object_key, local_path)
            return os.path.exists(local_path)
        except Exception as exc:
            logger.debug("S3 object miss (%s): %s", object_key, exc)
            return False

    def total_bucket_bytes(self) -> int:
        client = self._get_client()
        if not client:
            return -1
        try:
            total = 0
            paginator = client.get_paginator("list_objects_v2")
            for page in paginator.paginate(Bucket=settings.S3_BUCKET_NAME):
                for obj in page.get("Contents", []):
                    total += int(obj.get("Size", 0))
            return total
        except Exception as exc:
            logger.debug("S3 size tally failed: %s", exc)
            return -1


storage_service = S3StorageService()

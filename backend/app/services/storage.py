"""File storage service supporting local disk and configurable S3-compatible object storage."""

import os
import uuid
from pathlib import Path
from typing import Tuple

import boto3
from fastapi import HTTPException, UploadFile, status

from app.core.config import settings
from app.core.security import (
    ALLOWED_IMAGE_EXTS,
    ALLOWED_IMAGE_MIMES,
    ALLOWED_VIDEO_EXTS,
    ALLOWED_VIDEO_MIMES,
    validate_media_header,
)


class StorageService:
    def __init__(self) -> None:
        self.upload_root = Path(settings.UPLOAD_DIR)
        self.upload_root.mkdir(parents=True, exist_ok=True)

    async def save_upload(self, file: UploadFile, kind: str) -> Tuple[str, str, str, int]:
        """Validate and persist uploaded image or video. Returns (file_name, file_path, public_url, size_bytes)."""
        ext = Path(file.filename or "").suffix.lower()
        content_type = (file.content_type or "").lower()

        if kind == "image":
            max_bytes = settings.MAX_IMAGE_SIZE_MB * 1024 * 1024
            if ext not in ALLOWED_IMAGE_EXTS or (content_type and content_type not in ALLOWED_IMAGE_MIMES):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Unsupported image format. Allowed: JPG, PNG, WEBP.",
                )
        elif kind == "video":
            max_bytes = settings.MAX_VIDEO_SIZE_MB * 1024 * 1024
            if ext not in ALLOWED_VIDEO_EXTS or (content_type and content_type not in ALLOWED_VIDEO_MIMES):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Unsupported video format. Allowed: MP4, WEBM, MOV.",
                )
        else:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid media kind.")

        data = await file.read()
        size_bytes = len(data)
        if size_bytes == 0 or size_bytes > max_bytes:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File size must be between 1 byte and {max_bytes // (1024 * 1024)} MB.",
            )

        if not validate_media_header(data, kind):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="File content signature does not match declared media type.",
            )

        safe_name = f"{uuid.uuid4().hex}{ext}"
        rel_dir = "images" if kind == "image" else "videos"
        target_dir = self.upload_root / rel_dir
        target_dir.mkdir(parents=True, exist_ok=True)
        dest_path = target_dir / safe_name

        with open(dest_path, "wb") as f:
            f.write(data)

        public_url = f"/uploads/{rel_dir}/{safe_name}"

        if settings.STORAGE_BACKEND.lower() == "s3" and settings.S3_BUCKET_NAME:
            try:
                s3 = boto3.client(
                    "s3",
                    endpoint_url=settings.S3_ENDPOINT_URL or None,
                    aws_access_key_id=settings.S3_ACCESS_KEY or None,
                    aws_secret_access_key=settings.S3_SECRET_KEY or None,
                    region_name=settings.S3_REGION,
                )
                s3_key = f"{rel_dir}/{safe_name}"
                s3.put_object(Bucket=settings.S3_BUCKET_NAME, Key=s3_key, Body=data, ContentType=content_type)
            except Exception:
                pass  # Local copy remains available

        return safe_name, str(dest_path), public_url, size_bytes


storage_service = StorageService()

import os
import uuid
from typing import Tuple

from fastapi import HTTPException, UploadFile, status

from app.core.config import settings

ALLOWED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}
ALLOWED_CONTENT_TYPES = {"image/png", "image/jpeg", "image/jpg", "image/webp"}


def _detect_image_magic(data: bytes) -> str:
    """Verify file magic bytes rather than trusting MIME headers or extensions."""
    if len(data) < 12:
        return ""
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if data.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp"
    return ""


async def validate_image_upload(file: UploadFile, max_bytes: int = None) -> Tuple[bytes, str, str]:
    """
    Safely read and validate an uploaded image (extension, MIME, magic bytes, non-empty, size cap).
    Returns (file_bytes, detected_ext, normalized_content_type).
    """
    limit = max_bytes or settings.MAX_UPLOAD_BYTES
    filename = os.path.basename(file.filename or "")
    _, ext = os.path.splitext(filename.lower())
    content_type = (file.content_type or "").lower().split(";")[0].strip()

    if ext and ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file extension. Allowed formats: PNG, JPEG, WebP.",
        )
    if content_type and content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported MIME type. Allowed formats: image/png, image/jpeg, image/webp.",
        )

    # Read up to limit + 1 bytes to avoid unbounded memory usage on huge uploads
    data = await file.read(limit + 1)
    if not data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )
    if len(data) > limit:
        raise HTTPException(
            status_code=413,
            detail=f"File exceeds maximum allowed size of {limit // (1024 * 1024)} MB.",
        )

    magic_ext = _detect_image_magic(data)
    if not magic_ext:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or corrupted image file signature.",
        )

    normalized_mime = {
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".webp": "image/webp",
    }[magic_ext]
    return data, magic_ext, normalized_mime


def save_validated_upload(data: bytes, ext: str, subdir: str = "evidence") -> str:
    """Persist validated upload bytes using a random UUID filename inside UPLOAD_DIR."""
    base_dir = os.path.realpath(settings.UPLOAD_DIR)
    target_dir = os.path.realpath(os.path.join(base_dir, subdir))
    if not target_dir.startswith(base_dir):
        raise HTTPException(status_code=400, detail="Invalid upload destination.")

    os.makedirs(target_dir, exist_ok=True)
    safe_name = f"{uuid.uuid4().hex}{ext}"
    target_path = os.path.realpath(os.path.join(target_dir, safe_name))
    if not target_path.startswith(target_dir):
        raise HTTPException(status_code=400, detail="Invalid file path.")

    with open(target_path, "wb") as f:
        f.write(data)
    return safe_name

"""
Supabase Storage helpers for the `documents` bucket.
"""

import uuid

from app.config import settings
from app.supabase_client import get_supabase_client


class StorageError(Exception):
    """Raised when a Storage operation fails."""


def build_storage_path(filename: str) -> str:
    """Build a unique storage path so repeated uploads never collide."""
    unique_id = uuid.uuid4().hex
    return f"{unique_id}_{filename}"


def upload_file(storage_path: str, file_bytes: bytes, content_type: str) -> None:
    """Upload file bytes to the `documents` bucket."""
    client = get_supabase_client()
    try:
        client.storage.from_(settings.STORAGE_BUCKET).upload(
            path=storage_path,
            file=file_bytes,
            file_options={"content-type": content_type, "upsert": "true"},
        )
    except Exception as exc:  # supabase-py raises generic exceptions
        raise StorageError(f"Failed to upload file to storage: {exc}")


def download_file(storage_path: str) -> bytes:
    """Download file bytes from the `documents` bucket."""
    client = get_supabase_client()
    try:
        return client.storage.from_(settings.STORAGE_BUCKET).download(storage_path)
    except Exception as exc:
        raise StorageError(f"Failed to download file from storage: {exc}")


def delete_file(storage_path: str) -> None:
    """Delete a file from the `documents` bucket."""
    client = get_supabase_client()
    try:
        client.storage.from_(settings.STORAGE_BUCKET).remove([storage_path])
    except Exception as exc:
        raise StorageError(f"Failed to delete file from storage: {exc}")

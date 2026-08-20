"""
Core business logic for document CRUD operations.

Ties together: Edge Function validation, Supabase Storage, text extraction,
Groq AI analysis, and the Supabase `documents` table.
"""

from datetime import datetime, timezone
from typing import Optional

from app.config import settings
from app.supabase_client import get_supabase_client
from app import edge_function, storage, text_extractor, ai_analyzer

TABLE = "documents"


class DocumentError(Exception):
    """Base error for document operations. Carries an HTTP-appropriate status hint."""

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class DocumentNotFoundError(DocumentError):
    def __init__(self, document_id: str):
        super().__init__(f"Document '{document_id}' not found.", status_code=404)


def _validate_basic_request(filename: str, file_type: str, file_size: int) -> None:
    """Basic server-side checks performed before ever calling the Edge Function."""
    if not filename:
        raise DocumentError("filename is required.", status_code=400)
    if file_type not in settings.ALLOWED_MIME_TYPES:
        raise DocumentError(
            f"Unsupported file type '{file_type}'. Allowed: {settings.ALLOWED_MIME_TYPES}",
            status_code=400,
        )
    if file_size <= 0:
        raise DocumentError("File is empty.", status_code=400)
    if file_size > settings.MAX_FILE_SIZE:
        raise DocumentError(
            f"File exceeds maximum size of {settings.MAX_FILE_SIZE} bytes.",
            status_code=400,
        )


def _call_edge_validation(filename: str, file_type: str, file_size: int) -> None:
    try:
        result = edge_function.validate_file(filename, file_type, file_size)
    except edge_function.EdgeFunctionError as exc:
        raise DocumentError(f"File validation service error: {exc}", status_code=502)

    if not result.get("valid", False):
        raise DocumentError(
            result.get("message", "File rejected by validation."), status_code=400
        )


def _analyze_text(file_bytes: bytes, file_type: str) -> dict:
    """Extract text and run AI analysis. Returns metadata dict, degrading gracefully."""
    try:
        text = text_extractor.extract_text(file_bytes, file_type)
    except text_extractor.TextExtractionError as exc:
        raise DocumentError(f"Text extraction failed: {exc}", status_code=422)

    try:
        return ai_analyzer.analyze_document(text)
    except ai_analyzer.AIAnalysisError as exc:
        raise DocumentError(f"AI analysis failed: {exc}", status_code=502)


def create_document(filename: str, file_type: str, file_bytes: bytes) -> dict:
    """Full upload workflow: validate -> edge function -> storage -> extract -> AI -> DB."""
    file_size = len(file_bytes)

    _validate_basic_request(filename, file_type, file_size)
    _call_edge_validation(filename, file_type, file_size)

    storage_path = storage.build_storage_path(filename)

    try:
        storage.upload_file(storage_path, file_bytes, file_type)
    except storage.StorageError as exc:
        raise DocumentError(f"Storage upload failed: {exc}", status_code=502)

    metadata = _analyze_text(file_bytes, file_type)

    now = datetime.now(timezone.utc).isoformat()
    record = {
        "filename": filename,
        "storage_path": storage_path,
        "file_type": file_type,
        "file_size": file_size,
        "title": metadata["title"],
        "summary": metadata["summary"],
        "category": metadata["category"],
        "keywords": metadata["keywords"],
        "created_at": now,
        "updated_at": now,
    }

    client = get_supabase_client()
    try:
        response = client.table(TABLE).insert(record).execute()
    except Exception as exc:
        # Roll back the uploaded file if the DB insert fails, to avoid orphaned files.
        try:
            storage.delete_file(storage_path)
        except storage.StorageError:
            pass
        raise DocumentError(f"Database insert failed: {exc}", status_code=502)

    if not response.data:
        raise DocumentError("Database insert returned no data.", status_code=502)

    return response.data[0]


def list_documents() -> list[dict]:
    client = get_supabase_client()
    try:
        response = (
            client.table(TABLE).select("*").order("created_at", desc=True).execute()
        )
    except Exception as exc:
        raise DocumentError(f"Database query failed: {exc}", status_code=502)
    return response.data or []


def get_document(document_id: str) -> dict:
    client = get_supabase_client()
    try:
        response = client.table(TABLE).select("*").eq("id", document_id).execute()
    except Exception as exc:
        raise DocumentError(f"Database query failed: {exc}", status_code=502)

    if not response.data:
        raise DocumentNotFoundError(document_id)
    return response.data[0]


def download_document(document_id: str) -> tuple[bytes, dict]:
    """Returns (file_bytes, document_record)."""
    record = get_document(document_id)
    try:
        file_bytes = storage.download_file(record["storage_path"])
    except storage.StorageError as exc:
        raise DocumentError(f"Failed to download file: {exc}", status_code=502)
    return file_bytes, record


def update_document(
    document_id: str,
    filename: Optional[str],
    file_type: Optional[str],
    file_bytes: Optional[bytes],
) -> dict:
    """
    Replace the file (and re-run extraction + AI analysis) for an existing document.
    Updates the existing record rather than creating a new one.
    """
    existing = get_document(document_id)

    if file_bytes is None:
        raise DocumentError("A replacement file is required for update.", status_code=400)

    filename = filename or existing["filename"]
    file_type = file_type or existing["file_type"]
    file_size = len(file_bytes)

    _validate_basic_request(filename, file_type, file_size)
    _call_edge_validation(filename, file_type, file_size)

    old_storage_path = existing["storage_path"]
    new_storage_path = storage.build_storage_path(filename)

    try:
        storage.upload_file(new_storage_path, file_bytes, file_type)
    except storage.StorageError as exc:
        raise DocumentError(f"Storage upload failed: {exc}", status_code=502)

    metadata = _analyze_text(file_bytes, file_type)

    updated_record = {
        "filename": filename,
        "storage_path": new_storage_path,
        "file_type": file_type,
        "file_size": file_size,
        "title": metadata["title"],
        "summary": metadata["summary"],
        "category": metadata["category"],
        "keywords": metadata["keywords"],
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }

    client = get_supabase_client()
    try:
        response = (
            client.table(TABLE).update(updated_record).eq("id", document_id).execute()
        )
    except Exception as exc:
        # Roll back the newly uploaded file since the DB update failed.
        try:
            storage.delete_file(new_storage_path)
        except storage.StorageError:
            pass
        raise DocumentError(f"Database update failed: {exc}", status_code=502)

    if not response.data:
        try:
            storage.delete_file(new_storage_path)
        except storage.StorageError:
            pass
        raise DocumentError("Database update returned no data.", status_code=502)

    # Only remove the old file once the new record is safely committed.
    try:
        storage.delete_file(old_storage_path)
    except storage.StorageError:
        pass  # Old file is orphaned but the update itself succeeded; not fatal.

    return response.data[0]


def delete_document(document_id: str) -> None:
    """Delete storage object first, then the database record. Never claim
    success if deletion did not fully complete."""
    record = get_document(document_id)

    try:
        storage.delete_file(record["storage_path"])
    except storage.StorageError as exc:
        raise DocumentError(
            f"Failed to delete file from storage; database record was NOT removed: {exc}",
            status_code=502,
        )

    client = get_supabase_client()
    try:
        response = client.table(TABLE).delete().eq("id", document_id).execute()
    except Exception as exc:
        raise DocumentError(
            f"File was deleted from storage but database deletion failed: {exc}",
            status_code=502,
        )

    if not response.data:
        raise DocumentError(
            "File was deleted from storage but database record could not be confirmed deleted.",
            status_code=502,
        )

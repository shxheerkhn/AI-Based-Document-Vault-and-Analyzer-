"""
AI Document Vault & Analyzer - FastAPI backend.

Endpoints:
    GET    /health
    POST   /documents/upload
    GET    /documents
    GET    /documents/{document_id}
    GET    /documents/{document_id}/download
    PUT    /documents/{document_id}
    DELETE /documents/{document_id}
"""

import io
from pathlib import Path
from uuid import UUID

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles

from app import documents
from app.config import settings

app = FastAPI(
    title="AI Document Vault & Analyzer",
    description="Upload, analyze (via Groq), store, and manage PDF/TXT documents.",
    version="1.0.0",
)

# Allow the standalone TypeScript frontend (served from a different origin)
# to call this API. FRONTEND_ORIGINS is a comma-separated allowlist;
# defaults to "*" for local development.
_origins = [o.strip() for o in settings.FRONTEND_ORIGINS.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins or ["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
)


def _raise_http(exc: documents.DocumentError):
    raise HTTPException(status_code=exc.status_code, detail=exc.message)


@app.get("/health")
def health():
    """Used for Render health checks."""
    return {"status": "ok"}


@app.post("/documents/upload", status_code=201)
async def upload_document(file: UploadFile = File(...)):
    file_bytes = await file.read()
    content_type = file.content_type or "application/octet-stream"

    try:
        record = documents.create_document(file.filename, content_type, file_bytes)
    except documents.DocumentError as exc:
        _raise_http(exc)

    return record


@app.get("/documents")
def list_documents():
    try:
        return documents.list_documents()
    except documents.DocumentError as exc:
        _raise_http(exc)


@app.get("/documents/{document_id:uuid}")
def get_document(document_id: UUID):
    try:
        return documents.get_document(str(document_id))
    except documents.DocumentError as exc:
        _raise_http(exc)


@app.get("/documents/{document_id:uuid}/download")
def download_document(document_id: UUID):
    try:
        file_bytes, record = documents.download_document(str(document_id))
    except documents.DocumentError as exc:
        _raise_http(exc)

    return StreamingResponse(
        io.BytesIO(file_bytes),
        media_type=record["file_type"],
        headers={
            "Content-Disposition": f'attachment; filename="{record["filename"]}"'
        },
    )


@app.put("/documents/{document_id:uuid}")
async def update_document(document_id: UUID, file: UploadFile = File(...)):
    file_bytes = await file.read()
    content_type = file.content_type or "application/octet-stream"

    try:
        record = documents.update_document(
            str(document_id), file.filename, content_type, file_bytes
        )
    except documents.DocumentError as exc:
        _raise_http(exc)

    return record


@app.delete("/documents/{document_id:uuid}")
def delete_document(document_id: UUID):
    try:
        documents.delete_document(str(document_id))
    except documents.DocumentError as exc:
        _raise_http(exc)

    return {"status": "deleted", "id": str(document_id)}


frontend_dir = Path(__file__).resolve().parent.parent / "frontend"
app.mount("/", StaticFiles(directory=frontend_dir, html=True), name="frontend")

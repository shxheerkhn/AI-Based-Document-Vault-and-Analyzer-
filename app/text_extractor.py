"""
Text extraction for PDF and TXT files.

No OCR. No scanned-document processing.
"""

import io

from pypdf import PdfReader
from pypdf.errors import PdfReadError


class TextExtractionError(Exception):
    """Raised when text cannot be extracted from a document."""


def extract_text(file_bytes: bytes, file_type: str) -> str:
    """Extract text from a PDF or TXT file's raw bytes."""
    if not file_bytes:
        raise TextExtractionError("File is empty.")

    if file_type == "application/pdf":
        return _extract_pdf_text(file_bytes)
    elif file_type == "text/plain":
        return _extract_txt_text(file_bytes)
    else:
        raise TextExtractionError(f"Unsupported file type for extraction: {file_type}")


def _extract_pdf_text(file_bytes: bytes) -> str:
    try:
        reader = PdfReader(io.BytesIO(file_bytes))
    except PdfReadError as exc:
        raise TextExtractionError(f"Could not read PDF: {exc}")
    except Exception as exc:
        raise TextExtractionError(f"Unexpected error reading PDF: {exc}")

    if reader.is_encrypted:
        raise TextExtractionError("PDF is encrypted and cannot be read.")

    pages_text = []
    for page in reader.pages:
        try:
            pages_text.append(page.extract_text() or "")
        except Exception:
            # Skip pages that fail to extract rather than failing the whole document.
            continue

    text = "\n".join(pages_text).strip()

    if not text:
        raise TextExtractionError(
            "No extractable text found in PDF (it may be a scanned/image-only document)."
        )

    return text


def _extract_txt_text(file_bytes: bytes) -> str:
    for encoding in ("utf-8", "utf-16", "latin-1"):
        try:
            text = file_bytes.decode(encoding).strip()
            if not text:
                raise TextExtractionError("TXT file is empty.")
            return text
        except UnicodeDecodeError:
            continue
        except TextExtractionError:
            raise

    raise TextExtractionError("Could not decode TXT file with a supported encoding.")

"""
Client for the Supabase Edge Function `validate-file`.

FastAPI calls this Edge Function before every Storage upload, as required
by the implementation plan. The Edge Function performs the authoritative
MIME type and file size validation server-side (independent of the
FastAPI backend), so it must remain a real part of the upload/update flow.
"""

import requests

from app.config import settings


class EdgeFunctionError(Exception):
    """Raised when the Edge Function cannot be reached or returns an error."""


def validate_file(filename: str, file_type: str, file_size: int) -> dict:
    """
    Call the `validate-file` Edge Function.

    Returns the parsed JSON response, e.g. {"valid": true, "message": "..."}.
    Raises EdgeFunctionError if the function cannot be reached at all.
    """
    if not settings.SUPABASE_VALIDATE_FUNCTION_URL:
        raise EdgeFunctionError(
            "SUPABASE_VALIDATE_FUNCTION_URL is not configured."
        )

    payload = {
        "filename": filename,
        "file_type": file_type,
        "file_size": file_size,
    }

    headers = {"Content-Type": "application/json"}
    # Supabase Edge Functions expect the anon/service key as a bearer token.
    if settings.SUPABASE_KEY:
        headers["Authorization"] = f"Bearer {settings.SUPABASE_KEY}"

    try:
        response = requests.post(
            settings.SUPABASE_VALIDATE_FUNCTION_URL,
            json=payload,
            headers=headers,
            timeout=10,
        )
    except requests.exceptions.RequestException as exc:
        raise EdgeFunctionError(f"Could not reach validate-file function: {exc}")

    try:
        data = response.json()
    except ValueError:
        raise EdgeFunctionError(
            f"Edge Function returned a non-JSON response (status {response.status_code})."
        )

    if "valid" not in data:
        raise EdgeFunctionError("Edge Function response missing 'valid' field.")

    return data

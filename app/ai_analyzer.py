"""
AI document analysis using Groq (`openai/gpt-oss-120b`).

Generates: title, summary, category, keywords.
The response is strictly validated before it is ever returned to callers,
so invalid AI output can never reach the database.
"""

import json

from groq import Groq

from app.config import settings

REQUIRED_FIELDS = ("title", "summary", "category", "keywords")

SYSTEM_PROMPT = (
    "You are a document analysis assistant. Analyze the supplied document text. "
    "Generate a meaningful title, a short summary, an appropriate category, and "
    "a list of important keywords. "
    "Return ONLY a single valid JSON object with exactly these keys: "
    '"title" (string), "summary" (string), "category" (string), '
    '"keywords" (array of strings). '
    "Do not include any explanation, markdown formatting, or text outside the JSON object."
)


class AIAnalysisError(Exception):
    """Raised when AI analysis fails or returns invalid data."""


def _get_client() -> Groq:
    if not settings.GROQ_API_KEY:
        raise AIAnalysisError("GROQ_API_KEY is not configured.")
    return Groq(api_key=settings.GROQ_API_KEY)


def analyze_document(text: str) -> dict:
    """
    Send extracted document text to Groq and return validated metadata:
    {"title": str, "summary": str, "category": str, "keywords": [str, ...]}
    """
    if not text or not text.strip():
        raise AIAnalysisError("Cannot analyze empty text.")

    truncated_text = text[: settings.MAX_TEXT_LENGTH]

    client = _get_client()

    try:
        response = client.chat.completions.create(
            model=settings.GROQ_MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": truncated_text},
            ],
            temperature=0.3,
            response_format={"type": "json_object"},
        )
    except Exception as exc:
        raise AIAnalysisError(f"Groq API request failed: {exc}")

    if not response.choices:
        raise AIAnalysisError("Groq returned an empty response.")

    raw_content = response.choices[0].message.content
    if not raw_content or not raw_content.strip():
        raise AIAnalysisError("Groq returned an empty message.")

    return _parse_and_validate(raw_content)


def _parse_and_validate(raw_content: str) -> dict:
    cleaned = raw_content.strip()
    # Defensive cleanup in case the model wraps JSON in markdown fences.
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        if cleaned.lower().startswith("json"):
            cleaned = cleaned[4:]
        cleaned = cleaned.strip()

    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise AIAnalysisError(f"Groq response was not valid JSON: {exc}")

    if not isinstance(data, dict):
        raise AIAnalysisError("Groq response JSON was not an object.")

    missing = [field for field in REQUIRED_FIELDS if field not in data]
    if missing:
        raise AIAnalysisError(f"Groq response missing required fields: {missing}")

    title = data.get("title")
    summary = data.get("summary")
    category = data.get("category")
    keywords = data.get("keywords")

    if not isinstance(title, str) or not title.strip():
        raise AIAnalysisError("'title' must be a non-empty string.")
    if not isinstance(summary, str) or not summary.strip():
        raise AIAnalysisError("'summary' must be a non-empty string.")
    if not isinstance(category, str) or not category.strip():
        raise AIAnalysisError("'category' must be a non-empty string.")
    if not isinstance(keywords, list) or not all(isinstance(k, str) for k in keywords):
        raise AIAnalysisError("'keywords' must be a list of strings.")

    return {
        "title": title.strip(),
        "summary": summary.strip(),
        "category": category.strip(),
        "keywords": [k.strip() for k in keywords if k.strip()],
    }

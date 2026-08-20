"""
Centralized application configuration.

All configuration is loaded from environment variables (see .env.example).
No secrets are hardcoded anywhere in the application.
"""

import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    """Holds all environment-derived configuration values."""

    # Supabase
    SUPABASE_URL: str = os.getenv("SUPABASE_URL", "")
    SUPABASE_KEY: str = os.getenv("SUPABASE_KEY", "")

    # Groq
    GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "")
    GROQ_MODEL: str = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")

    # Edge Function
    SUPABASE_VALIDATE_FUNCTION_URL: str = os.getenv(
        "SUPABASE_VALIDATE_FUNCTION_URL", ""
    )

    # CLI
    API_BASE_URL: str = os.getenv("API_BASE_URL", "http://127.0.0.1:8000")

    # Frontend (CORS). Comma-separated list of allowed origins, e.g.
    # "http://127.0.0.1:5173,https://your-frontend.example.com".
    # Defaults to "*" (any origin) to keep local development friction-free;
    # set this explicitly in production.
    FRONTEND_ORIGINS: str = os.getenv("FRONTEND_ORIGINS", "*")

    # Limits
    MAX_TEXT_LENGTH: int = int(os.getenv("MAX_TEXT_LENGTH", "30000"))
    MAX_FILE_SIZE: int = int(os.getenv("MAX_FILE_SIZE", "10485760"))

    # Storage
    STORAGE_BUCKET: str = "documents"

    # File validation
    ALLOWED_MIME_TYPES = ("application/pdf", "text/plain")

    def validate(self) -> list[str]:
        """Return a list of missing required environment variables."""
        missing = []
        if not self.SUPABASE_URL:
            missing.append("SUPABASE_URL")
        if not self.SUPABASE_KEY:
            missing.append("SUPABASE_KEY")
        if not self.GROQ_API_KEY:
            missing.append("GROQ_API_KEY")
        if not self.SUPABASE_VALIDATE_FUNCTION_URL:
            missing.append("SUPABASE_VALIDATE_FUNCTION_URL")
        return missing


settings = Settings()

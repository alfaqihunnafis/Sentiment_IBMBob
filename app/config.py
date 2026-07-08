"""
config.py
---------
Centralised settings loaded from environment variables (or .env file).

Using Pydantic Settings so that:
  - All configuration is type-validated at startup.
  - Secrets (API keys) are never hard-coded in source files.
  - Test overrides are trivial via environment injection.

Install: `pip install pydantic-settings`
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # ------------------------------------------------------------------
    # Application
    # ------------------------------------------------------------------
    APP_NAME: str = "SentiBob"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False

    # ------------------------------------------------------------------
    # IBM Bob API  (replace mock values in .env for production)
    # ------------------------------------------------------------------
    IBM_BOB_API_URL: str = "https://api.ibmbob.example.com/v1/generate"
    IBM_BOB_API_KEY: str = "REPLACE_ME_IN_DOT_ENV"
    IBM_BOB_TIMEOUT_SECONDS: float = 5.0

    # ------------------------------------------------------------------
    # Logging
    # ------------------------------------------------------------------
    LOG_LEVEL: str = "INFO"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
    )


# Singleton – imported everywhere as `from app.config import settings`
settings = Settings()

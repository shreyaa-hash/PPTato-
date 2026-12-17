"""Application settings loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
ENV_FILE_PATH = BACKEND_DIR / ".env"


class Settings(BaseSettings):
    """Centralized configuration for the PPTato backend."""

    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE_PATH),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # Application
    app_name: str = "PPTato API"
    app_version: str = "0.1.0"
    environment: Literal["development", "staging", "production", "test"] = "development"
    debug: bool = True

    # Server
    host: str = "127.0.0.1"
    port: int = 8000

    # CORS
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    cors_allow_credentials: bool = True
    structured_logging: bool = True

    # MongoDB Atlas
    mongodb_uri: SecretStr | None = Field(default=None)
    mongodb_db_name: str = "pptato"
    mongodb_server_selection_timeout_ms: int = Field(default=5000, ge=500, le=60000)

    # Authentication & JWT
    jwt_secret_key: SecretStr | None = Field(default=None)
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = Field(default=60, ge=5, le=10080)

    # Document Upload & Extraction
    upload_dir: str = "uploads"
    max_upload_size_mb: int = Field(default=15, ge=1, le=100)
    max_extracted_chars: int = Field(default=120000, ge=1000, le=500000)

    # AI Provider settings
    ai_provider: Literal["gemini", "proxion", "ollama"] = "gemini"
    proxion_api_base_url: str = "https://api.proxion.in/v1"
    proxion_api_key: SecretStr | None = None
    proxion_model: str = "gpt-4o-mini"
    gemini_api_key: SecretStr | None = None
    gemini_model: str = "gemini-3.5-flash-lite"
    gemini_api_base_url: str = "https://generativelanguage.googleapis.com/v1beta"
    ai_timeout_seconds: float = Field(default=120.0, ge=5.0, le=600.0)
    ai_generation_timeout_seconds: float = Field(default=180.0, ge=10.0, le=600.0)
    ai_max_retries: int = Field(default=1, ge=0, le=3)
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.1"

    # Demo usage limits (0 disables a limit)
    usage_monthly_ai_limit: int = Field(default=0, ge=0)
    usage_monthly_export_limit: int = Field(default=0, ge=0)

    @field_validator("proxion_api_base_url", mode="before")
    @classmethod
    def default_proxion_base_url(cls, value: str | None) -> str:
        if value is None or not str(value).strip():
            return "https://api.proxion.in/v1"
        return str(value).strip().rstrip("/")

    @property
    def cors_origins_list(self) -> list[str]:
        """Return non-empty CORS origins parsed from comma-separated string."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def is_mongodb_configured(self) -> bool:
        """Return True when a non-empty MongoDB connection string is provided."""
        if self.mongodb_uri is None:
            return False
        return bool(self.mongodb_uri.get_secret_value().strip())

    @property
    def is_jwt_configured(self) -> bool:
        """Return True when a non-empty JWT signing secret is provided."""
        if self.jwt_secret_key is None:
            return False
        return bool(self.jwt_secret_key.get_secret_value().strip())

    @property
    def resolved_upload_dir(self) -> Path:
        """Return absolute path to the configured local upload directory."""
        path = Path(self.upload_dir)
        if not path.is_absolute():
            return (BACKEND_DIR / path).resolve()
        return path.resolve()

    @property
    def max_upload_size_bytes(self) -> int:
        """Return maximum allowed upload size in bytes."""
        return self.max_upload_size_mb * 1024 * 1024

    @property
    def is_ai_configured(self) -> bool:
        """Return True when the active AI provider has required credentials/URL."""
        if self.ai_provider == "gemini":
            return bool(
                self.gemini_api_base_url.strip()
                and self.gemini_model.strip()
                and self.gemini_api_key is not None
                and self.gemini_api_key.get_secret_value().strip()
            )
        if self.ai_provider == "proxion":
            return bool(
                self.proxion_api_base_url.strip()
                and self.proxion_api_key is not None
                and self.proxion_api_key.get_secret_value().strip()
            )
        return bool(self.ollama_base_url.strip())


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()

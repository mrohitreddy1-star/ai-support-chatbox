import os
from functools import lru_cache
from typing import Optional
from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

KNOWN_INSECURE_JWT_SECRETS = {
    "",
    "change-this-secret-key-in-production",
    "changeme",
    "secret",
}


class Settings(BaseSettings):
    APP_ENV: str = "development"
    PROJECT_NAME: str = "Cloud Counselage — AI Support Chatbot"
    VERSION: str = "2.0.0"
    API_V1_STR: str = "/api/v1"
    LOG_LEVEL: str = "INFO"

    # Database: defaults to local SQLite for zero-config startup;
    # set DATABASE_URL or POSTGRES_SERVER for PostgreSQL in production.
    DATABASE_URL: str = ""
    POSTGRES_USER: str = "postgres"
    POSTGRES_PASSWORD: str = ""
    POSTGRES_SERVER: str = ""
    POSTGRES_PORT: str = "5432"
    POSTGRES_DB: str = "chatbot_db"

    @property
    def SQLALCHEMY_DATABASE_URI(self) -> str:
        if self.DATABASE_URL:
            return self.DATABASE_URL
        if self.POSTGRES_SERVER:
            return (
                f"postgresql://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
                f"@{self.POSTGRES_SERVER}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
            )
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        db_path = os.path.join(base_dir, "chatbot.db")
        return f"sqlite:///{db_path}"

    # Redis (optional; falls back cleanly to in-memory store if offline)
    REDIS_URL: str = "redis://localhost:6379/0"

    # Security / JWT
    SECRET_KEY: str = "change-this-secret-key-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days

    # Optional initial administrator bootstrap (never hard-coded)
    ADMIN_USERNAME: Optional[str] = None
    ADMIN_PASSWORD: Optional[str] = None
    ADMIN_EMAIL: Optional[str] = None

    # Gemini AI
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.0-flash"

    # ChromaDB & RAG
    CHROMA_PERSIST_DIR: str = ""
    CHROMA_COLLECTION_NAME: str = "support_knowledge_base"
    RAG_CHUNK_SIZE: int = 500
    RAG_CHUNK_OVERLAP: int = 100
    RAG_TOP_K: int = 3
    RAG_MIN_SIMILARITY: float = 0.25

    @property
    def CHROMA_DIR(self) -> str:
        if self.CHROMA_PERSIST_DIR:
            return self.CHROMA_PERSIST_DIR
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        return os.path.join(base_dir, "chroma_db")

    # Telegram Bot
    TELEGRAM_BOT_TOKEN: str = ""
    TELEGRAM_WEBHOOK_SECRET: str = ""

    # Rate limiting & validation
    MAX_MESSAGE_LENGTH: int = 2000
    RATE_LIMIT_PER_MINUTE: int = 60

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    @model_validator(mode="after")
    def validate_security_settings(self) -> "Settings":
        env = (self.APP_ENV or "development").strip().lower()
        secret = (self.SECRET_KEY or "").strip()

        if env in {"prod", "production"}:
            if secret in KNOWN_INSECURE_JWT_SECRETS or len(secret) < 32:
                raise ValueError(
                    "In production (APP_ENV=production), SECRET_KEY must be set to a strong "
                    "non-default value of at least 32 characters."
                )

        admin_user = (self.ADMIN_USERNAME or "").strip()
        admin_pass = (self.ADMIN_PASSWORD or "").strip()
        if bool(admin_user) != bool(admin_pass):
            raise ValueError(
                "Incomplete administrator bootstrap credentials: both ADMIN_USERNAME and "
                "ADMIN_PASSWORD must be provided together."
            )
        if admin_user and len(admin_pass) < 12:
            raise ValueError(
                "ADMIN_PASSWORD must be at least 12 characters long when administrator "
                "bootstrap is configured."
            )
        return self

    @property
    def is_gemini_configured(self) -> bool:
        key = (self.GEMINI_API_KEY or "").strip()
        return bool(key) and key not in {
            "your_gemini_api_key_here",
            "YOUR_GEMINI_API_KEY",
            "changeme",
        }


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

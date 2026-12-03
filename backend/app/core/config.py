"""Application settings, read from environment variables or a local .env file."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Validated configuration. Secrets have no defaults, so startup fails if one is missing."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    environment: Literal["local", "production"] = "local"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    api_docs_enabled: bool = True

    db_host: str = "localhost"
    db_port: int = 5432
    db_name: str = "pantrycircle"
    db_user: str = "pantrycircle"
    db_password: SecretStr
    # Must be true for Azure Database for PostgreSQL.
    db_ssl: bool = False
    # Kept small because the B1ms tier allows few connections.
    db_pool_size: int = Field(default=5, ge=1, le=20)
    db_max_overflow: int = Field(default=2, ge=0, le=10)
    db_timeout_seconds: float = Field(default=5.0, gt=0)

    # Keys the hashes of short one-time codes, which would otherwise be easy to guess offline.
    secret_key: SecretStr = Field(min_length=32)
    # The address users open. It is used in email links and is always an allowed origin.
    public_base_url: str = "http://localhost:8000"
    extra_allowed_origins: list[str] = []

    session_hours: int = Field(default=12, ge=1)
    remember_device_days: int = Field(default=30, ge=1)
    minimum_age: int = Field(default=13, ge=1)
    signup_limit_per_hour: int = Field(default=5, ge=1)
    # Number of proxies in front of the app that add the visitor's address to X-Forwarded-For.
    # 0 when browsers connect directly; 1 behind the Azure Container Apps front door.
    trusted_proxy_count: int = Field(default=0, ge=0, le=5)

    smtp_host: str = "localhost"
    smtp_port: int = 1025
    smtp_username: str | None = None
    smtp_password: SecretStr | None = None
    smtp_starttls: bool = False
    mail_from: str = "PantryCircle <no-reply@pantrycircle.local>"
    worker_enabled: bool = True
    worker_poll_seconds: float = Field(default=2.0, gt=0)

    media_dir: Path = Path("media")
    max_avatar_bytes: int = 5 * 1024 * 1024

    # "azure" uses Azure AI Content Safety, the app's AI feature. "rules" is a word list.
    moderation_provider: Literal["rules", "azure"] = "rules"
    azure_content_safety_endpoint: str | None = None
    azure_content_safety_key: SecretStr | None = None
    # Azure severity (2, 4 or 6) at which content is blocked without waiting for a person.
    moderation_block_severity: Literal[2, 4, 6] = 4
    moderation_text_timeout_seconds: float = Field(default=2.0, gt=0)
    moderation_image_timeout_seconds: float = Field(default=8.0, gt=0)
    # The word list cannot see pictures. Set true only for private local use.
    moderation_rules_approve_images: bool = False
    warnings_before_suspension: int = Field(default=3, ge=1)
    suspension_days: int = Field(default=7, ge=1)

    # Folder holding the built React app. Unset during local frontend development.
    static_dir: Path | None = None

    @field_validator("azure_content_safety_endpoint", "azure_content_safety_key", mode="before")
    @classmethod
    def _empty_means_unset(cls, value: object) -> object:
        # Docker Compose passes unset variables as empty text.
        return value or None

    @model_validator(mode="after")
    def _check_moderation(self) -> "Settings":
        if self.moderation_provider == "azure" and not (
            self.azure_content_safety_endpoint and self.azure_content_safety_key
        ):
            raise ValueError("The azure moderation provider needs an endpoint and a key.")
        return self

    @property
    def cookie_secure(self) -> bool:
        return self.environment == "production"

    @property
    def allowed_origins(self) -> frozenset[str]:
        origins = [self.public_base_url, *self.extra_allowed_origins]
        if self.environment == "local":
            # Browsers treat "localhost" and "127.0.0.1" as different sites, but on a
            # development computer both mean the same program. Never done in production.
            origins += [origin.replace("//localhost", "//127.0.0.1") for origin in origins]
        return frozenset(origin.rstrip("/") for origin in origins)


@lru_cache
def get_settings() -> Settings:
    return Settings()

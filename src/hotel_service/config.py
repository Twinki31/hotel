from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class AppSettings(BaseSettings):
    """Application settings loaded from environment variables and `.env`."""

    django_secret_key: str = Field(
        default="development-only-secret-key",
        min_length=16,
    )
    django_debug: bool = False
    django_allowed_hosts: str = "localhost,127.0.0.1"

    postgres_db: str = "hotel"
    postgres_user: str = "hotel"
    postgres_password: str = "hotel"
    postgres_host: str = "db"
    postgres_port: int = Field(default=5432, ge=1, le=65535)

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @property
    def allowed_hosts(self) -> list[str]:
        return [host.strip() for host in self.django_allowed_hosts.split(",") if host.strip()]


settings = AppSettings()

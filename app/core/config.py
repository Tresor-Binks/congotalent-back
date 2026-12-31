"""Configuration lue dans les variables d'environnement (ou le fichier .env)."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[2] / ".env", extra="ignore"
    )

    app_env: str = "development"
    database_url: str
    jwt_secret: SecretStr = Field(min_length=32)
    access_token_minutes: int = 30
    refresh_token_days: int = 30
    upload_dir: Path = Path("./storage")
    max_pdf_mb: int = 8
    max_image_mb: int = 5
    cors_origins: str = ""
    admin_email: str = ""
    admin_password: SecretStr = SecretStr("")
    # E-mails (mot de passe oublié). Sans serveur SMTP, la fonction est désactivée.
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: SecretStr = SecretStr("")
    mail_from: str = ""
    # Notifications push (Web Push, gratuit) : `python -m app.cli vapid-key`.
    vapid_private_key: SecretStr = SecretStr("")
    vapid_subject: str = ""
    support_email: str = ""
    login_max_failures: int = 8
    login_window_seconds: int = 900

    @property
    def cors_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]

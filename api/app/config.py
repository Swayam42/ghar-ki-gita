from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_mode: str = "local"
    app_secret: str = "dev-only-change-me"
    app_origin: str = "http://localhost:5173"
    api_public_url: str = "http://localhost:8000"

    database_url: str = ""
    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_service_role_key: str = ""
    supabase_jwt_secret: str = ""

    sarvam_api_key: str = ""

    local_db_path: Path = ROOT / "data" / "local" / "ghar.db"
    local_storage_path: Path = ROOT / "data" / "local" / "storage"
    verses_path: Path = ROOT / "data" / "verses" / "verses.json"
    chapters_path: Path = ROOT / "data" / "verses" / "chapters.json"

    max_audio_bytes: int = 25 * 1024 * 1024
    max_audio_seconds: int = 300
    download_ttl_seconds: int = 300
    upload_ttl_seconds: int = 7200

    @property
    def is_local(self) -> bool:
        return self.app_mode.lower() != "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()

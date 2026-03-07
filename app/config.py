from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "LogWise AI"
    app_version: str = "1.0.0"
    environment: str = Field(default="dev", description="dev|staging|prod")
    log_level: str = "INFO"

    host: str = "0.0.0.0"
    port: int = 8000

    database_url: str = "sqlite:///./data/logwise.db"
    api_key: str = "change-me"
    require_api_key: bool = True

    model_dir: str = "artifacts/models"
    features_dir: str = "artifacts/features"
    artifacts_dir: str = "artifacts"
    retrain_min_datapoints: int = 20


ROOT_DIR = Path(__file__).resolve().parent.parent


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    Path(settings.artifacts_dir).mkdir(parents=True, exist_ok=True)
    Path(settings.model_dir).mkdir(parents=True, exist_ok=True)
    Path(settings.features_dir).mkdir(parents=True, exist_ok=True)
    Path("data").mkdir(parents=True, exist_ok=True)
    return settings

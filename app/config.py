from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    app_name: str = "NLQ Engine"
    app_version: str = "0.1.0"
    debug: bool = True
    vocabulary_path: Path = BASE_DIR / "data" / "domain_vocabulary.yaml"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
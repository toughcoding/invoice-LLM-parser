from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Invoice LLM Parser"
    database_url: str = Field(
        default="postgresql+asyncpg://postgres:postgres@localhost:5432/invoices",
        alias="DATABASE_URL",
    )
    openai_api_key: str = Field(..., alias="OPENAI_API_KEY")
    upload_dir: Path = Path("uploads")
    kafka_bootstrap_servers: str = Field(
        default="kafka:29092", alias="KAFKA_BOOTSTRAP_SERVERS"
    )
    minio_endpoint: str = Field(
        default="http://minio:9000", alias="MINIO_ENDPOINT"
    )
    minio_access_key: str = Field(
        default="minioadmin", alias="MINIO_ACCESS_KEY"
    )
    minio_secret_key: str = Field(
        default="minioadmin", alias="MINIO_SECRET_KEY"
    )
    ollama_base_url: str = Field(
        default="http://host.docker.internal:11434", alias="OLLAMA_BASE_URL"
    )
    ollama_model: str = Field(
        default="gpt-oss:latest", alias="OLLAMA_MODEL"
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
    )


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    return settings

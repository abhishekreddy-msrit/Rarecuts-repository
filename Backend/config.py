"""Type-safe application configuration loaded from environment variables."""

from functools import lru_cache

from typing import Annotated

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    """Central settings object — all external credentials and CORS policy live here."""

    model_config = SettingsConfigDict(
        env_file=(".env", ".env.sh"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    groq_api_key: str = ""
    shopify_admin_api_access_token: str = ""
    mongo_uri: str = "mongodb://127.0.0.1:27017"
    mongo_db_name: str = "rarecuts_atelier"
    allowed_origins: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["http://localhost:3000"]
    )

    @field_validator("mongo_uri", mode="before")
    @classmethod
    def default_mongo_uri(cls, value: str) -> str:
        if not value:
            return "mongodb://127.0.0.1:27017"
        return value

    @field_validator("allowed_origins", mode="before")
    @classmethod
    def parse_allowed_origins(cls, value: str | list[str]) -> list[str]:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()
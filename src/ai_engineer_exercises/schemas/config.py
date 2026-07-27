from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    openai_api_key: str
    model_name: str = "gpt-4o-mini"
    model_max_tokens: int = 1024

    anthropic_api_key: str | None = None

    environment: Literal["development", "production"] = "development"


settings = Settings()

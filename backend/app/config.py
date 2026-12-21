from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # TypeSafe Jev (System One)
    typesafe_api_key: str = ""
    jev_api_url: str = "https://api.typesafe.ai/v1/systemone"
    jev_model: str = "jev-latest"
    jev_mock_mode: bool = False

    # Azure AI Foundry
    azure_foundry_endpoint: str = ""
    azure_foundry_api_key: str = ""
    azure_foundry_api_version: str = "2024-12-01-preview"
    foundry_model_fast: str = "gpt-4.1-nano"
    foundry_model_balanced: str = "gpt-4.1-mini"
    foundry_model_reasoning: str = "o4-mini"

    # Azure SQL Database (if empty, local SQLite fallback is used)
    azure_sql_connection_string: str = ""
    local_sqlite_path: str = "jev_demo.db"

    # CORS
    cors_origins: str = "http://localhost:5173"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()

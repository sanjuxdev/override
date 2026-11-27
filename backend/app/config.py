from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/override"
    supabase_url: str = ""
    supabase_jwt_secret: str = ""

    llm_provider: str = "openai"
    llm_model: str = "gpt-4o-mini"
    llm_api_key: str = ""
    llm_base_url: str = "https://api.openai.com/v1"

    agent_mode: str = "llm"
    allow_scripted_agent: bool = False
    agent_step_min_duration_ms: int = 0
    stale_inventory_hours: int = 24

    cors_origins: str = "http://localhost:5173"

    # Dev-only: when non-empty, the string "dev-demo-token" is accepted as a valid
    # bearer token and resolves to this Supabase profile UUID.  Set to "" in production.
    dev_passthrough_profile_id: str = ""

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()

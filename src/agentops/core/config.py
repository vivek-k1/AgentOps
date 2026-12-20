from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "development"
    app_secret_key: str = "change-me-to-a-long-random-string"
    app_base_url: str = "http://localhost:3000"
    api_base_url: str = "http://localhost:8000"
    allow_test_provider: bool = True
    log_level: str = "INFO"

    database_url: str = "postgresql+psycopg://agentops:change-me-postgres@localhost:5432/agentops"

    @field_validator("database_url", mode="before")
    @classmethod
    def normalize_database_url(cls, value: object) -> object:
        if not isinstance(value, str):
            return value
        if value.startswith("postgres://"):
            value = "postgresql://" + value[len("postgres://") :]
        if value.startswith("postgresql://"):
            value = "postgresql+psycopg://" + value[len("postgresql://") :]
        return value
    redis_url: str = "redis://localhost:6379/0"
    celery_broker_url: str = "redis://localhost:6379/1"
    celery_result_backend: str = "redis://localhost:6379/2"

    session_cookie_name: str = "agentops_session"
    session_idle_hours: int = 12
    session_absolute_days: int = 7
    csrf_cookie_name: str = "csrf"

    upload_dir: str = "./data/uploads"
    max_upload_bytes: int = 20 * 1024 * 1024
    embedding_model: str = "local-minilm"
    embedding_dimensions: int = 384

    execution_max_steps: int = 25
    execution_deadline_seconds: int = 900
    approval_ttl_seconds: int = 86400

    mcp_allowed_hosts: str = "localhost"
    mcp_stdio_command: str = ""

    anthropic_api_key: str = ""
    openai_api_key: str = ""
    gemini_api_key: str = ""
    openrouter_api_key: str = ""
    openai_compatible_base_url: str = ""
    openai_compatible_api_key: str = ""

    langfuse_public_key: str = ""
    langfuse_secret_key: str = ""
    langfuse_host: str = ""
    otel_exporter_otlp_endpoint: str = ""


settings = Settings()

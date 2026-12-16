"""Cấu hình của Workbench v0.0, đọc từ biến môi trường tiền tố WB_."""

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="WB_", extra="ignore")

    base_url: str
    api_key: SecretStr | None = None
    connect_timeout: float = Field(default=5.0, gt=0)
    read_timeout: float = Field(default=30.0, gt=0)
    max_attempts: int = Field(default=5, ge=1, le=10)
    backoff_base: float = Field(default=0.5, ge=0)
    backoff_cap: float = Field(default=20.0, ge=0)
    max_retry_after: float = Field(default=60.0, ge=0)

"""환경설정 (Pydantic Settings). 비밀값은 SecretStr로 보관."""
from __future__ import annotations

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="GATEWAY_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # 데모 기본값은 SQLite. Postgres에서 진짜 SKIP LOCKED 동작:
    #   GATEWAY_DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/gw
    database_url: str = "sqlite+aiosqlite:///./demo.db"

    # 데모는 단일 정적 키. 실서비스는 키 저장소(해시 비교)로 교체.
    api_key: str = "demo-key"
    hmac_secret: SecretStr = SecretStr("demo-secret-change-me")
    internal_secret: SecretStr = SecretStr("demo-internal-secret")

    timestamp_window_seconds: int = 300
    nonce_ttl_seconds: int = 600


settings = Settings()

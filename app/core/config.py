"""Centralized application configuration via environment variables."""

from functools import lru_cache
from typing import Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_name: str = "Blockchain Intelligence Dashboard"
    app_env: Literal["development", "staging", "production"] = "development"
    log_level: str = "INFO"

    # API
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_base_url: str = "http://localhost:8000"

    # Streamlit
    streamlit_port: int = 8501

    # PostgreSQL
    postgres_host: str = "localhost"
    postgres_port: int = 5433
    postgres_user: str = "blockchain"
    postgres_password: str = "blockchain"
    postgres_db: str = "blockchain_intel"
    database_url: str = "postgresql://blockchain:blockchain@localhost:5433/blockchain_intel"

    # External APIs (free, no keys required)
    coingecko_base_url: str = "https://api.coingecko.com/api/v3"
    defillama_base_url: str = "https://api.llama.fi"
    api_request_timeout: int = 30

    # Tracked assets
    tracked_tokens: str = "bitcoin,ethereum,solana,chainlink,uniswap"
    tracked_protocols: str = "aave-v3,uniswap-v3,lido,curve-dex,makerdao"

    # Analytics thresholds
    whale_threshold_usd: float = 100_000.0
    price_spike_pct: float = 10.0
    volume_spike_pct: float = 50.0
    tvl_spike_pct: float = 15.0
    wallet_score_window_days: int = 30

    # Scheduler
    scheduler_enabled: bool = False
    fetch_interval_minutes: int = 15

    # Alerts
    alerts_console_enabled: bool = True
    alerts_slack_enabled: bool = False
    alerts_email_enabled: bool = False
    slack_webhook_url: str = ""
    alert_email_to: str = ""

    # Seed data
    seed_data_dir: str = "./data/seed"

    @field_validator("log_level")
    @classmethod
    def normalize_log_level(cls, v: str) -> str:
        return v.upper()

    @property
    def tracked_token_list(self) -> list[str]:
        return [t.strip().lower() for t in self.tracked_tokens.split(",") if t.strip()]

    @property
    def tracked_protocol_list(self) -> list[str]:
        return [p.strip().lower() for p in self.tracked_protocols.split(",") if p.strip()]

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()

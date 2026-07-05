"""Pydantic schemas for API request/response models."""

from typing import Any

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str
    version: str
    database: str
    scheduler_enabled: bool
    components: dict[str, bool]


class PriceResponse(BaseModel):
    token_id: str
    symbol: str
    price_usd: float
    volume_24h: float
    market_cap: float
    price_change_24h_pct: float
    fetched_at: str | None = None


class PricesListResponse(BaseModel):
    prices: list[PriceResponse]
    movers: list[PriceResponse] = []


class TvlResponse(BaseModel):
    protocol: str
    chain: str
    tvl_usd: float
    change_1d_pct: float
    fetched_at: str | None = None


class TvlListResponse(BaseModel):
    snapshots: list[TvlResponse]
    spikes: list[dict[str, Any]] = []


class WalletResponse(BaseModel):
    address: str
    label: str | None = None
    activity_score: float
    total_volume_usd: float
    tx_count: int
    last_active: str | None = None


class TransactionResponse(BaseModel):
    tx_hash: str
    wallet_address: str
    token_symbol: str
    amount_usd: float
    direction: str
    is_whale: bool
    timestamp: str


class WalletsListResponse(BaseModel):
    wallets: list[WalletResponse]
    whale_transactions: list[TransactionResponse] = []


class AlertResponse(BaseModel):
    id: int
    alert_type: str
    severity: str
    message: str
    dispatched: bool
    created_at: str | None = None


class AlertsListResponse(BaseModel):
    alerts: list[AlertResponse]
    risk_signals: list[dict[str, Any]] = []


class SyncResponse(BaseModel):
    status: str
    prices: int
    tvl: int
    transactions: int
    volume_alerts: int


class IngestRequest(BaseModel):
    mock_tx_count: int = Field(default=30, ge=1, le=500)

"""Shared pytest fixtures."""

import os
from datetime import datetime, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")
os.environ.setdefault("SCHEDULER_ENABLED", "false")
os.environ.setdefault("SEED_DATA_DIR", str(Path(__file__).resolve().parent.parent / "data" / "seed"))


@pytest.fixture
def seed_dir():
    return Path(__file__).resolve().parent.parent / "data" / "seed"


@pytest.fixture
def mock_coingecko_prices():
    return [
        {
            "token_id": "bitcoin",
            "symbol": "BTC",
            "price_usd": 65000.0,
            "volume_24h": 25_000_000_000.0,
            "market_cap": 1_200_000_000_000.0,
            "price_change_24h_pct": 5.2,
        },
        {
            "token_id": "ethereum",
            "symbol": "ETH",
            "price_usd": 3500.0,
            "volume_24h": 12_000_000_000.0,
            "market_cap": 420_000_000_000.0,
            "price_change_24h_pct": -3.1,
        },
        {
            "token_id": "solana",
            "symbol": "SOL",
            "price_usd": 150.0,
            "volume_24h": 2_000_000_000.0,
            "market_cap": 65_000_000_000.0,
            "price_change_24h_pct": 12.5,
        },
    ]


@pytest.fixture
def mock_defillama_protocols():
    return [
        {"protocol": "aave-v3", "name": "Aave V3", "chain": "multi", "tvl_usd": 10_000_000_000.0, "change_1d_pct": 2.5},
        {"protocol": "uniswap-v3", "name": "Uniswap V3", "chain": "multi", "tvl_usd": 5_000_000_000.0, "change_1d_pct": -1.2},
        {"protocol": "lido", "name": "Lido", "chain": "multi", "tvl_usd": 25_000_000_000.0, "change_1d_pct": 18.0},
    ]


class MockCoinGeckoClient:
    def __init__(self, prices=None):
        self._prices = prices or []

    def get_prices(self, token_ids, vs_currency="usd"):
        return [p for p in self._prices if p["token_id"] in token_ids]

    def get_market_chart(self, token_id, days=7):
        now = datetime.now(timezone.utc).timestamp() * 1000
        return [{"timestamp_ms": now, "price_usd": 100.0}]


class MockDefiLlamaClient:
    def __init__(self, protocols=None):
        self._protocols = protocols or []

    def get_protocols(self):
        return self._protocols

    def filter_protocols(self, slugs):
        slug_set = {s.lower() for s in slugs}
        return [p for p in self._protocols if p["protocol"] in slug_set]

    def get_protocol_tvl(self, protocol_slug):
        match = next((p for p in self._protocols if p["protocol"] == protocol_slug), None)
        return match or {"protocol": protocol_slug, "chain": "multi", "tvl_usd": 0, "change_1d_pct": 0}


@pytest.fixture
def db_session(monkeypatch, tmp_path):
    """SQLite in-memory session for isolated tests."""
    monkeypatch.setenv("DATABASE_URL", "sqlite:///:memory:")
    monkeypatch.setenv("SCHEDULER_ENABLED", "false")
    monkeypatch.setenv("SEED_DATA_DIR", str(tmp_path / "seed"))

    seed = tmp_path / "seed"
    seed.mkdir()
    src = Path(__file__).resolve().parent.parent / "data" / "seed"
    for f in src.glob("*.csv"):
        (seed / f.name).write_text(f.read_text())

    from app.core.config import get_settings
    get_settings.cache_clear()

    import app.db.session as session_mod
    session_mod.reset_engine()

    from app.db.session import get_engine, init_db
    engine = get_engine()
    init_db()
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()
    session_mod.reset_engine()
    get_settings.cache_clear()


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.setenv("DATABASE_URL", "sqlite:///:memory:")
    monkeypatch.setenv("SCHEDULER_ENABLED", "false")
    monkeypatch.setenv("SEED_DATA_DIR", str(tmp_path / "seed"))

    seed = tmp_path / "seed"
    seed.mkdir()
    src = Path(__file__).resolve().parent.parent / "data" / "seed"
    for f in src.glob("*.csv"):
        (seed / f.name).write_text(f.read_text())

    from app.core.config import get_settings
    get_settings.cache_clear()

    import app.db.session as session_mod
    session_mod.reset_engine()

    from app.api.main import create_app
    app = create_app()
    with TestClient(app) as c:
        yield c

    session_mod.reset_engine()
    get_settings.cache_clear()


@pytest.fixture
def seeded_db(db_session, mock_coingecko_prices, mock_defillama_protocols):
    """DB with ingested prices, TVL, and mock transactions."""
    from app.ingestion.pipeline import IngestionPipeline

    pipeline = IngestionPipeline(
        db_session,
        coingecko=MockCoinGeckoClient(mock_coingecko_prices),
        defillama=MockDefiLlamaClient(mock_defillama_protocols),
    )
    pipeline.run_full_sync(mock_tx_count=20)
    return db_session

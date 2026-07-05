"""Tests for data ingestion pipeline."""

from app.alerts.service import AlertService
from app.ingestion.csv_loader import load_protocols_csv, load_tokens_csv, load_wallets_csv
from app.ingestion.mock_transactions import generate_mock_transactions
from app.ingestion.pipeline import IngestionPipeline
from tests.conftest import MockCoinGeckoClient, MockDefiLlamaClient


class TestCsvLoader:
    def test_load_tokens(self, seed_dir, monkeypatch, tmp_path):
        monkeypatch.setenv("SEED_DATA_DIR", str(seed_dir))
        from app.core.config import get_settings
        get_settings.cache_clear()
        df = load_tokens_csv()
        assert len(df) == 5
        assert "bitcoin" in df["token_id"].values

    def test_load_protocols(self, seed_dir, monkeypatch):
        monkeypatch.setenv("SEED_DATA_DIR", str(seed_dir))
        from app.core.config import get_settings
        get_settings.cache_clear()
        df = load_protocols_csv()
        assert len(df) == 5
        assert "aave-v3" in df["slug"].values

    def test_load_wallets(self, seed_dir, monkeypatch):
        monkeypatch.setenv("SEED_DATA_DIR", str(seed_dir))
        from app.core.config import get_settings
        get_settings.cache_clear()
        df = load_wallets_csv()
        assert len(df) >= 1


class TestMockTransactions:
    def test_generates_deterministic_count(self, seed_dir, monkeypatch):
        monkeypatch.setenv("SEED_DATA_DIR", str(seed_dir))
        from app.core.config import get_settings
        get_settings.cache_clear()
        txs = generate_mock_transactions(count=25)
        assert len(txs) == 25
        assert all("tx_hash" in tx for tx in txs)
        assert all(tx["amount_usd"] > 0 for tx in txs)

    def test_whale_transactions_exist(self, seed_dir, monkeypatch):
        monkeypatch.setenv("SEED_DATA_DIR", str(seed_dir))
        monkeypatch.setenv("WHALE_THRESHOLD_USD", "100000")
        from app.core.config import get_settings
        get_settings.cache_clear()
        txs = generate_mock_transactions(count=100)
        whale_count = sum(1 for tx in txs if tx["amount_usd"] >= 100_000)
        assert whale_count > 0


class TestIngestionPipeline:
    def test_full_sync(self, db_session, mock_coingecko_prices, mock_defillama_protocols):
        pipeline = IngestionPipeline(
            db_session,
            coingecko=MockCoinGeckoClient(mock_coingecko_prices),
            defillama=MockDefiLlamaClient(mock_defillama_protocols),
        )
        result = pipeline.run_full_sync(mock_tx_count=20)
        assert result["prices"] == 3
        assert result["tvl"] == 3
        assert result["transactions"] == 20

    def test_whale_alerts_created(self, db_session, mock_coingecko_prices, mock_defillama_protocols):
        pipeline = IngestionPipeline(
            db_session,
            coingecko=MockCoinGeckoClient(mock_coingecko_prices),
            defillama=MockDefiLlamaClient(mock_defillama_protocols),
        )
        pipeline.ingest_mock_transactions(count=50)
        service = AlertService(db_session)
        whale_alerts = service.list_alerts(alert_type="whale_transaction")
        assert len(whale_alerts) > 0

    def test_price_spike_alerts(self, db_session, mock_defillama_protocols):
        prices = [
            {
                "token_id": "solana",
                "symbol": "SOL",
                "price_usd": 150.0,
                "volume_24h": 2e9,
                "market_cap": 65e9,
                "price_change_24h_pct": 15.0,
            }
        ]
        pipeline = IngestionPipeline(
            db_session,
            coingecko=MockCoinGeckoClient(prices),
            defillama=MockDefiLlamaClient(mock_defillama_protocols),
        )
        pipeline.ingest_prices()
        service = AlertService(db_session)
        alerts = service.list_alerts(alert_type="price_spike")
        assert len(alerts) >= 1

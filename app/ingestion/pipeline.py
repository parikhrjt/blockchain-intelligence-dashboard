"""Data ingestion pipeline — API fetches, mock txs, persistence."""

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.alerts.service import AlertService
from app.analytics.spike_detector import SpikeDetector
from app.analytics.whale_detector import WhaleDetector
from app.clients.coingecko import CoinGeckoClient
from app.clients.defillama import DefiLlamaClient
from app.core.config import get_settings
from app.core.logging import get_logger
from app.db.models import TokenPrice, Transaction, TvlSnapshot, Wallet
from app.ingestion.csv_loader import load_wallets_csv
from app.ingestion.mock_transactions import generate_mock_transactions

logger = get_logger(__name__)


class IngestionPipeline:
    """Orchestrates fetching external data and persisting to PostgreSQL."""

    def __init__(
        self,
        db: Session,
        coingecko: CoinGeckoClient | None = None,
        defillama: DefiLlamaClient | None = None,
        alert_service: AlertService | None = None,
    ):
        self.db = db
        self.coingecko = coingecko or CoinGeckoClient()
        self.defillama = defillama or DefiLlamaClient()
        self.alerts = alert_service or AlertService(db)
        self.whale_detector = WhaleDetector()
        self.spike_detector = SpikeDetector(db)
        self.settings = get_settings()

    def ingest_prices(self) -> list[TokenPrice]:
        """Fetch and persist token prices from CoinGecko."""
        token_ids = self.settings.tracked_token_list
        price_data = self.coingecko.get_prices(token_ids)
        records = []
        for item in price_data:
            record = TokenPrice(
                token_id=item["token_id"],
                symbol=item.get("symbol", item["token_id"][:3].upper()),
                price_usd=item["price_usd"],
                volume_24h=item["volume_24h"],
                market_cap=item["market_cap"],
                price_change_24h_pct=item["price_change_24h_pct"],
                fetched_at=datetime.now(timezone.utc),
            )
            self.db.add(record)
            records.append(record)
        self.db.commit()
        logger.info("prices_ingested", count=len(records))

        for record in records:
            if abs(record.price_change_24h_pct) >= self.settings.price_spike_pct:
                self.alerts.create_price_spike_alert(record)

        return records

    def ingest_tvl(self) -> list[TvlSnapshot]:
        """Fetch and persist TVL snapshots from DefiLlama."""
        protocols = self.settings.tracked_protocol_list
        tvl_data = self.defillama.filter_protocols(protocols)
        records = []
        for item in tvl_data:
            record = TvlSnapshot(
                protocol=item["protocol"],
                chain=item.get("chain", "multi"),
                tvl_usd=item["tvl_usd"],
                change_1d_pct=item.get("change_1d_pct", 0.0),
                fetched_at=datetime.now(timezone.utc),
            )
            self.db.add(record)
            records.append(record)
        self.db.commit()
        logger.info("tvl_ingested", count=len(records))

        for record in records:
            if abs(record.change_1d_pct) >= self.settings.tvl_spike_pct:
                self.alerts.create_tvl_spike_alert(record)

        return records

    def ingest_mock_transactions(self, count: int = 50) -> list[Transaction]:
        """Generate and persist mock wallet transactions."""
        wallet_labels = load_wallets_csv()
        raw_txs = generate_mock_transactions(count=count, wallet_labels=wallet_labels)
        records = []
        for tx in raw_txs:
            is_whale = self.whale_detector.is_whale(tx["amount_usd"])
            record = Transaction(
                tx_hash=tx["tx_hash"],
                wallet_address=tx["wallet_address"],
                token_symbol=tx["token_symbol"],
                amount_usd=tx["amount_usd"],
                direction=tx["direction"],
                is_whale=is_whale,
                timestamp=tx["timestamp"],
            )
            self.db.add(record)
            records.append(record)

            if is_whale:
                self.alerts.create_whale_alert(record, tx.get("wallet_label"))

        self.db.commit()
        self._update_wallet_scores(records)
        whale_count = sum(1 for r in records if r.is_whale)
        logger.info("transactions_ingested", count=len(records), whales=whale_count)
        return records

    def _update_wallet_scores(self, transactions: list[Transaction]) -> None:
        from app.analytics.wallet_scorer import WalletScorer

        scorer = WalletScorer(self.db)
        addresses = {tx.wallet_address for tx in transactions}
        wallet_labels = load_wallets_csv()
        if wallet_labels.empty:
            label_map: dict[str, str] = {}
        else:
            label_map = dict(zip(wallet_labels["address"], wallet_labels["label"]))

        for address in addresses:
            score_data = scorer.compute_score(address)
            wallet = self.db.query(Wallet).filter(Wallet.address == address).first()
            if wallet is None:
                wallet = Wallet(address=address, label=label_map.get(address))
                self.db.add(wallet)
            wallet.activity_score = score_data["activity_score"]
            wallet.total_volume_usd = score_data["total_volume_usd"]
            wallet.tx_count = score_data["tx_count"]
            wallet.last_active = score_data["last_active"]
            if label_map.get(address):
                wallet.label = label_map[address]
        self.db.commit()

    def run_full_sync(self, mock_tx_count: int = 30) -> dict:
        """Execute a complete data sync cycle."""
        prices = self.ingest_prices()
        tvl = self.ingest_tvl()
        txs = self.ingest_mock_transactions(count=mock_tx_count)
        volume_alerts = self.spike_detector.detect_volume_spikes()
        return {
            "prices": len(prices),
            "tvl": len(tvl),
            "transactions": len(txs),
            "volume_alerts": len(volume_alerts),
        }

"""Mock wallet transaction generator for demo analytics."""

import hashlib
import random
from datetime import datetime, timedelta, timezone

import pandas as pd

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)

# Deterministic seed for reproducible mock data
RNG = random.Random(42)

TOKEN_AMOUNTS = {
    "BTC": (0.1, 50.0, 65_000),
    "ETH": (1.0, 500.0, 3_500),
    "SOL": (10.0, 10_000.0, 150),
    "LINK": (100.0, 50_000.0, 15),
    "UNI": (50.0, 20_000.0, 8),
}


def _make_address(index: int) -> str:
    return f"0x{hashlib.sha256(f'wallet-{index}'.encode()).hexdigest()[:40]}"


def _make_tx_hash(wallet: str, ts: datetime, amount: float) -> str:
    raw = f"{wallet}-{ts.isoformat()}-{amount}"
    return f"0x{hashlib.sha256(raw.encode()).hexdigest()}"


def generate_mock_transactions(
    count: int = 50,
    wallet_labels: pd.DataFrame | None = None,
) -> list[dict]:
    """Generate synthetic on-chain-style transactions for analytics demos."""
    settings = get_settings()
    tokens_df = None
    try:
        from app.ingestion.csv_loader import load_tokens_csv
        tokens_df = load_tokens_csv()
    except Exception:
        pass

    symbols = (
        tokens_df["symbol"].tolist()
        if tokens_df is not None and not tokens_df.empty
        else list(TOKEN_AMOUNTS.keys())
    )

    wallets: list[tuple[str, str | None]] = []
    if wallet_labels is not None and not wallet_labels.empty:
        for _, row in wallet_labels.iterrows():
            wallets.append((row["address"], row.get("label")))
    else:
        for i in range(8):
            wallets.append((_make_address(i), f"Whale-{i + 1}" if i < 3 else None))

    now = datetime.now(timezone.utc)
    transactions = []

    for _ in range(count):
        wallet, label = RNG.choice(wallets)
        symbol = RNG.choice(symbols)
        sym_key = symbol.upper()
        if sym_key in TOKEN_AMOUNTS:
            min_amt, max_amt, price = TOKEN_AMOUNTS[sym_key]
        else:
            min_amt, max_amt, price = 1.0, 1000.0, 100.0

        # Bias some transactions toward whale territory
        if RNG.random() < 0.15:
            amount_tokens = RNG.uniform(max_amt * 0.5, max_amt * 2)
        else:
            amount_tokens = RNG.uniform(min_amt, max_amt)

        amount_usd = amount_tokens * price
        ts = now - timedelta(
            days=RNG.randint(0, settings.wallet_score_window_days),
            hours=RNG.randint(0, 23),
            minutes=RNG.randint(0, 59),
        )
        direction = RNG.choice(["in", "out"])
        tx_hash = _make_tx_hash(wallet, ts, amount_usd)

        transactions.append({
            "tx_hash": tx_hash,
            "wallet_address": wallet,
            "wallet_label": label,
            "token_symbol": sym_key,
            "amount_usd": round(amount_usd, 2),
            "direction": direction,
            "timestamp": ts,
        })

    logger.info("mock_transactions_generated", count=len(transactions))
    return transactions

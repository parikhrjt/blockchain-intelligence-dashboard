"""Load seed data from public CSV files."""

from pathlib import Path

import pandas as pd

from app.core.config import get_settings
from app.core.exceptions import IngestionError
from app.core.logging import get_logger

logger = get_logger(__name__)


def load_tokens_csv(path: Path | None = None) -> pd.DataFrame:
    """Load token metadata from seed CSV."""
    settings = get_settings()
    csv_path = path or Path(settings.seed_data_dir) / "tokens.csv"
    if not csv_path.exists():
        raise IngestionError(f"Token seed file not found: {csv_path}")
    df = pd.read_csv(csv_path)
    required = {"token_id", "symbol", "name"}
    if not required.issubset(df.columns):
        raise IngestionError(f"tokens.csv missing columns: {required - set(df.columns)}")
    logger.info("tokens_csv_loaded", rows=len(df))
    return df


def load_protocols_csv(path: Path | None = None) -> pd.DataFrame:
    """Load protocol metadata from seed CSV."""
    settings = get_settings()
    csv_path = path or Path(settings.seed_data_dir) / "protocols.csv"
    if not csv_path.exists():
        raise IngestionError(f"Protocol seed file not found: {csv_path}")
    df = pd.read_csv(csv_path)
    required = {"slug", "name", "category"}
    if not required.issubset(df.columns):
        raise IngestionError(f"protocols.csv missing columns: {required - set(df.columns)}")
    logger.info("protocols_csv_loaded", rows=len(df))
    return df


def load_wallets_csv(path: Path | None = None) -> pd.DataFrame:
    """Load wallet labels from seed CSV."""
    settings = get_settings()
    csv_path = path or Path(settings.seed_data_dir) / "wallets.csv"
    if not csv_path.exists():
        return pd.DataFrame(columns=["address", "label"])
    df = pd.read_csv(csv_path)
    logger.info("wallets_csv_loaded", rows=len(df))
    return df

"""Wallet and transaction endpoints."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.analytics.wallet_scorer import WalletScorer
from app.api.schemas import TransactionResponse, WalletResponse, WalletsListResponse
from app.db.models import Transaction, Wallet
from app.db.session import get_db

router = APIRouter()


@router.get("/wallets", response_model=WalletsListResponse)
async def list_wallets(
    db: Session = Depends(get_db),
    limit: int = Query(default=10, ge=1, le=100),
    whales_only: bool = Query(default=False),
) -> WalletsListResponse:
    scorer = WalletScorer(db)
    wallets = [WalletResponse(**w) for w in scorer.top_wallets(limit=limit)]

    whale_query = db.query(Transaction).filter(Transaction.is_whale == True)  # noqa: E712
    if whales_only:
        whale_txs = whale_query.order_by(Transaction.timestamp.desc()).limit(limit).all()
    else:
        whale_txs = whale_query.order_by(Transaction.timestamp.desc()).limit(20).all()

    whale_transactions = [
        TransactionResponse(
            tx_hash=t.tx_hash,
            wallet_address=t.wallet_address,
            token_symbol=t.token_symbol,
            amount_usd=t.amount_usd,
            direction=t.direction,
            is_whale=t.is_whale,
            timestamp=t.timestamp.isoformat(),
        )
        for t in whale_txs
    ]
    return WalletsListResponse(wallets=wallets, whale_transactions=whale_transactions)


@router.get("/wallets/{address}", response_model=WalletResponse)
async def get_wallet(address: str, db: Session = Depends(get_db)) -> WalletResponse:
    scorer = WalletScorer(db)
    wallet = db.query(Wallet).filter(Wallet.address == address).first()
    if wallet:
        return WalletResponse(
            address=wallet.address,
            label=wallet.label,
            activity_score=wallet.activity_score,
            total_volume_usd=wallet.total_volume_usd,
            tx_count=wallet.tx_count,
            last_active=wallet.last_active.isoformat() if wallet.last_active else None,
        )
    score = scorer.compute_score(address)
    return WalletResponse(
        address=score["address"],
        label=None,
        activity_score=score["activity_score"],
        total_volume_usd=score["total_volume_usd"],
        tx_count=score["tx_count"],
        last_active=score["last_active"].isoformat() if score["last_active"] else None,
    )

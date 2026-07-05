# Blockchain Intelligence Dashboard

[![CI](https://github.com/parikhrjt/blockchain-intelligence-dashboard/actions/workflows/ci.yml/badge.svg)](https://github.com/parikhrjt/blockchain-intelligence-dashboard/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

A production-grade blockchain analytics platform that ingests public crypto data, detects whale transactions and market anomalies, and surfaces insights through a FastAPI backend and Streamlit dashboard.

Built as a portfolio project demonstrating end-to-end data engineering: free API integration, PostgreSQL persistence, configurable analytics pipelines, multi-channel alerting, and containerized deployment.

> **Live demo:** Deploy API on [Render](#cloud-deployment) + UI on [Streamlit Cloud](#deploy-ui-on-streamlit-cloud). See [Demo walkthrough](#demo) below.

---

## Problem Statement

On-chain activity and DeFi metrics are scattered across multiple free data sources. Traders and analysts need a unified view of price movements, TVL shifts, whale wallet activity, and risk signals — without paid blockchain node access or proprietary APIs.

This dashboard solves that by:

1. **Fetching** live prices (CoinGecko) and TVL data (DefiLlama) from free public APIs
2. **Ingesting** mock wallet transactions for whale detection demos
3. **Analyzing** activity scores, price movers, and volume/TVL spikes
4. **Alerting** via console, Slack webhook stub, and email stub
5. **Visualizing** everything in a Streamlit dashboard backed by FastAPI

---

## Features

| Capability | Details |
|---|---|
| **Price tracking** | CoinGecko simple/price API for BTC, ETH, SOL, LINK, UNI |
| **TVL monitoring** | DefiLlama protocols endpoint for Aave, Uniswap, Lido, Curve, MakerDAO |
| **Whale detection** | Configurable USD threshold (default $100k) |
| **Wallet scoring** | 0–100 activity score from tx frequency, volume, whale count |
| **Spike detection** | Price, volume, and TVL anomaly flags |
| **Mock transactions** | Deterministic synthetic on-chain data from seed CSVs |
| **Alerts** | Console (structlog), Slack webhook, email stub |
| **API** | FastAPI — `/health`, `/prices`, `/tvl`, `/wallets`, `/alerts`, `/sync` |
| **UI** | Streamlit — prices, TVL, whales, risk signals |
| **Scheduler** | APScheduler background sync (optional) |
| **Persistence** | PostgreSQL via SQLAlchemy ORM |
| **Deployment** | Docker Compose · Render · Streamlit Cloud |
| **CI** | GitHub Actions — pytest + ruff on every push |

---

## Architecture

```mermaid
flowchart TB
    subgraph Client Layer
        UI[Streamlit UI<br/>:8501]
        API[FastAPI<br/>:8000]
    end

    subgraph Data Sources
        CG[CoinGecko API<br/>free]
        DL[DefiLlama API<br/>free]
        CSV[Seed CSVs<br/>tokens · protocols · wallets]
        MOCK[Mock Tx Generator]
    end

    subgraph Ingestion Pipeline
        FETCH[API Fetchers] --> STORE[(PostgreSQL)]
        MOCK --> WHALE[Whale Detector]
        WHALE --> STORE
        CSV --> MOCK
    end

    subgraph Analytics
        STORE --> SCORE[Wallet Scorer]
        STORE --> SPIKE[Spike Detector]
        STORE --> PRICE[Price Tracker]
        SCORE --> ALERTS[Alert Service]
        SPIKE --> ALERTS
        PRICE --> ALERTS
    end

    subgraph Alert Channels
        ALERTS --> CONSOLE[Console Log]
        ALERTS --> SLACK[Slack Webhook]
        ALERTS --> EMAIL[Email Stub]
    end

    subgraph Scheduler
        CRON[APScheduler<br/>every 15 min] --> FETCH
    end

    UI -->|HTTP| API
    API --> STORE
    API --> Analytics
    CG --> FETCH
    DL --> FETCH
```

---

## Demo

After `docker compose up -d`, the stack auto-seeds mock data. Or trigger manually:

```bash
export API_URL=http://localhost:8000
```

### Step 1 — Health check

```bash
curl -s "$API_URL/health" | python3 -m json.tool
```

### Step 2 — Sync data (prices, TVL, mock transactions)

```bash
curl -s -X POST "$API_URL/sync" \
  -H "Content-Type: application/json" \
  -d '{"mock_tx_count": 50}' | python3 -m json.tool
```

> Requires network for CoinGecko/DefiLlama. Docker Compose runs seed automatically on startup.

### Step 3 — Token prices

```bash
curl -s "$API_URL/prices" | python3 -m json.tool
```

### Step 4 — Whale wallets

```bash
curl -s "$API_URL/wallets" | python3 -m json.tool
```

### Step 5 — Active alerts

```bash
curl -s "$API_URL/alerts" | python3 -m json.tool
```

### One-liner smoke test

```bash
API_URL=http://localhost:8000 \
  curl -sf "$API_URL/health" && \
  curl -sf -X POST "$API_URL/sync" -H "Content-Type: application/json" -d '{"mock_tx_count": 10}' && \
  curl -sf "$API_URL/prices" && \
  echo "✓ All endpoints OK"
```

Open http://localhost:8501 for the dashboard.

---

## Cloud Deployment

### Deploy API on Render

1. Connect repo → uses `render.yaml`
2. Add `DATABASE_URL` (Render PostgreSQL or external)
3. No API keys required for CoinGecko/DefiLlama

### Deploy UI on Streamlit Cloud

1. Main file: `streamlit_app.py`
2. Secrets:

```toml
API_BASE_URL = "https://your-api.onrender.com"
```

See [`.env.cloud.example`](.env.cloud.example).

---

## Data Sources

| Source | Endpoint | Data | Cost |
|---|---|---|---|
| **CoinGecko** | `/simple/price` | Token prices, 24h volume, market cap, change % | Free (rate-limited) |
| **DefiLlama** | `/protocols` | Protocol TVL, 1d change % | Free, no key |
| **Seed CSVs** | `data/seed/*.csv` | Token metadata, protocol list, wallet labels | Local |
| **Mock transactions** | Generated in-app | Synthetic whale/large txs for demo analytics | N/A |

---

## Quick Start

### Prerequisites

- Python 3.11+
- PostgreSQL 16 (or use Docker Compose)
- Make (optional)

### Local Development

```bash
# Clone and enter project
cd blockchain-intelligence-dashboard

# Install dependencies
make install

# Copy environment config
cp .env.example .env

# Start PostgreSQL (or use docker compose up db -d)
# Update DATABASE_URL in .env if needed

# Run API
make run-api

# In another terminal — run UI
make run-ui

# Seed data (requires running API or direct script)
make seed
```

Open **http://localhost:8501** for the dashboard, **http://localhost:8000/docs** for API docs.

### Docker Compose

```bash
cp .env.example .env
make docker-up
```

| Service | URL |
|---|---|
| API | http://localhost:8000 |
| Streamlit UI | http://localhost:8501 |
| PostgreSQL | localhost:5433 |

Trigger initial data load:

```bash
curl -X POST http://localhost:8000/sync -H "Content-Type: application/json" -d '{"mock_tx_count": 50}'
```

---

## API Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/health` | Service health + DB connectivity |
| `GET` | `/prices` | Latest token prices + significant movers |
| `GET` | `/prices/{token_id}` | Single token price |
| `GET` | `/tvl` | Latest protocol TVL + spike flags |
| `GET` | `/wallets` | Top wallets + recent whale transactions |
| `GET` | `/wallets/{address}` | Wallet activity score |
| `GET` | `/alerts` | Recent alerts + active risk signals |
| `POST` | `/sync` | Trigger full data ingestion cycle |

---

## Configuration

Key environment variables (see `.env.example`):

| Variable | Default | Description |
|---|---|---|
| `WHALE_THRESHOLD_USD` | `100000` | Minimum USD value for whale classification |
| `PRICE_SPIKE_PCT` | `10.0` | 24h price change % to trigger alert |
| `VOLUME_SPIKE_PCT` | `50.0` | Volume increase % vs rolling avg |
| `TVL_SPIKE_PCT` | `15.0` | 1d TVL change % to trigger alert |
| `SCHEDULER_ENABLED` | `false` | Enable background periodic fetches |
| `FETCH_INTERVAL_MINUTES` | `15` | Scheduler interval |
| `TRACKED_TOKENS` | `bitcoin,ethereum,...` | CoinGecko token IDs |
| `TRACKED_PROTOCOLS` | `aave-v3,uniswap-v3,...` | DefiLlama protocol slugs |

---

## Project Structure

```
blockchain-intelligence-dashboard/
├── app/
│   ├── api/              # FastAPI routes and schemas
│   ├── analytics/        # Whale detection, scoring, spike detection
│   ├── alerts/           # Multi-channel alert dispatch
│   ├── clients/          # CoinGecko + DefiLlama HTTP clients
│   ├── core/             # Config, logging, exceptions
│   ├── db/               # SQLAlchemy models and session
│   ├── ingestion/        # Pipeline, CSV loader, mock transactions
│   ├── scheduler/        # APScheduler background jobs
│   └── ui/               # Streamlit dashboard
├── data/seed/            # Public CSV seed data
├── docker/               # PostgreSQL init scripts
├── scripts/              # Seed and startup scripts
├── tests/                # pytest suite (mocked APIs)
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
└── README.md
```

---

## Testing

Tests use SQLite in-memory and mocked HTTP clients — no live API calls required.

```bash
make test
# or
PYTHONPATH=. pytest tests/ -v
```

---

## Limitations

- **No real on-chain data** — wallet transactions are synthetically generated for demo purposes; production would require Etherscan, Alchemy, or similar (paid/freemium) APIs.
- **CoinGecko rate limits** — free tier allows ~10–30 calls/min; scheduler interval should respect this.
- **DefiLlama granularity** — protocol-level TVL only; no per-pool or per-chain drill-down in this version.
- **Alert channels** — Slack and email are stubs; wire real SMTP or Slack app for production.
- **No authentication** — API is open; add JWT/API keys for production deployment.
- **Historical depth** — price/TVL history depends on ingestion frequency; no backfill from external archives.

---

## Future Improvements

- Integrate Etherscan or Blockchair free tier for real transaction data
- Add WebSocket price feeds for sub-minute updates
- Implement Redis caching layer for API response deduplication
- Per-chain TVL breakdown and cross-chain bridge flow tracking
- Machine learning anomaly detection (Isolation Forest on volume/TVL features)
- Grafana/Prometheus observability stack
- User-defined watchlists and alert subscriptions
- GraphQL API layer for flexible frontend queries

---

## License

MIT

# Seed CSV data for blockchain intelligence dashboard

| File | Description |
|------|-------------|
| `tokens.csv` | Tracked token metadata (CoinGecko IDs) |
| `protocols.csv` | DeFi protocol slugs for DefiLlama TVL |
| `wallets.csv` | Sample wallet addresses and labels |

Mock transactions are generated at runtime via `POST /sync` or the Docker `seed` service.

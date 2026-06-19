# Canonical Data Schema

All ingested data normalizes to these schemas before analysis or storage.

## `transactions` (append-only ledger)

One row per atomic broker event.

| Field | Type | Required | Notes |
|---|---|---|---|
| `txn_id` | string | yes | Stable hash of `(date, symbol, action, quantity, price, currency, account)`. Used for dedup. |
| `date` | ISO date `YYYY-MM-DD` | yes | Trade date, not settlement. |
| `time` | ISO time `HH:MM:SS` | no | If broker provides intraday timestamps. |
| `account` | string | yes | E.g. "Degiro-Main", "Revolut-Stocks". Lets the user have multiple brokers. |
| `action` | enum | yes | `BUY` `SELL` `DIVIDEND` `INTEREST` `FEE` `DEPOSIT` `WITHDRAWAL` `FX_CONVERT` `SPLIT` `MERGER` `SPINOFF` `TAX` `OTHER` |
| `symbol` | string | for security txns | Canonical ticker after resolution (e.g. `AAPL`, `ASML.AS`). |
| `isin` | string | preferred | ISO 6166 code if broker provides it; most reliable cross-broker key. |
| `name` | string | no | Human-readable instrument name as provided by broker. |
| `asset_class` | enum | yes for security txns | `equity` `etf` `bond` `fund` `crypto` `option` `future` `cash` `other` |
| `quantity` | decimal | yes for security txns | Sign convention: positive for BUY/DIVIDEND-in-shares, negative for SELL. |
| `price` | decimal | yes for security txns | Per-unit price in `currency`. |
| `currency` | ISO 4217 | yes | Original currency of the transaction. |
| `fees` | decimal | yes | Always positive; expressed in `currency`. Zero if none. |
| `total` | decimal | yes | Net cash effect in `currency`. Negative = cash out (buys, fees), positive = cash in (sells, dividends). |
| `fx_rate` | decimal | no | If broker converted currency, the rate used. |
| `tax` | decimal | no | Withholding tax on dividends. |
| `broker` | string | yes | Source broker name. |
| `source_file` | string | yes | Filename the row came from — for audit. |
| `raw` | json | yes | Full original row, verbatim. |

Store as Parquet (`transactions.parquet`) for type fidelity and compactness. Use pandas + pyarrow.

## `holdings` (current-state snapshot)

Recomputed from `transactions` every run; not a primary source.

| Field | Type | Notes |
|---|---|---|
| `symbol` | string | Canonical ticker. |
| `isin` | string | If known. |
| `name` | string | |
| `asset_class` | enum | |
| `quantity` | decimal | Net position across all accounts. |
| `cost_basis_per_share` | decimal | FIFO weighted average in `cost_currency`. |
| `cost_currency` | ISO 4217 | Currency in which cost basis is tracked. |
| `current_price` | decimal | From `market_data.json`. |
| `current_price_currency` | ISO 4217 | |
| `market_value` | decimal | `quantity * current_price` in `current_price_currency`. |
| `market_value_reporting` | decimal | Converted to the user's reporting currency. |
| `unrealized_pnl` | decimal | |
| `unrealized_pnl_pct` | decimal | |
| `realized_pnl_alltime` | decimal | From closed FIFO lots. |
| `dividends_alltime` | decimal | Sum of DIVIDEND rows for this symbol. |
| `first_buy_date` | ISO date | |
| `last_action_date` | ISO date | |
| `account_breakdown` | json | `{account: quantity}` |

## `market_data.json`

Keyed by canonical ticker:

```json
{
  "AAPL": {
    "fetched_at": "2026-06-06T10:00:00Z",
    "name": "Apple Inc.",
    "currency": "USD",
    "current_price": 198.42,
    "sector": "Technology",
    "industry": "Consumer Electronics",
    "country": "US",
    "market_cap": 3010000000000,
    "beta": 1.21,
    "pe_ratio": 28.4,
    "pb_ratio": 41.2,
    "dividend_yield": 0.0046,
    "return_1y": 0.18,
    "return_3y_annualized": 0.21,
    "return_5y_annualized": 0.24,
    "sources": ["yfinance"]
  }
}
```

Entries older than 24h should be refreshed.

## `analysis/<date>.md` structure

Each report is a self-contained markdown file with these sections in order:

1. **Snapshot** — total market value, total cost, unrealized P&L, YTD return, since-inception return.
2. **Changes since last run** — only if a prior analysis exists.
3. **Holdings & performance** — table of positions plus allocation breakdowns.
4. **Behavioral patterns** — metrics table + 3–5 sentence narrative.
5. **Style classification** — scores on each axis + a 1–2 sentence label.
6. **Forward-looking observations** — prefixed with the not-advice disclaimer.
7. **Appendix** — data sources, asof date, ticker resolution map, anything ambiguous that was flagged.

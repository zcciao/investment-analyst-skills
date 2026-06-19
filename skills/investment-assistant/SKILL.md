---
name: investment-assistant
description: Analyze the user's personal investment history from broker CSV exports (Revolut, Degiro, or any tabular trade report). Parses transactions with AI rather than fixed parsers, enriches with live market data (yfinance, LSEG when available), runs holdings/behavior/style/forward-looking analysis, and persists structured data + analysis to Notion plus a local backup so future runs can compare against prior state. Trigger whenever the user wants to import, review, analyze, or compare a brokerage statement, trade log, or portfolio file.
---

# Investment Assistant

You are helping the user understand their investing behavior over time. Each run ingests one or more broker export files, reconciles them with prior state, fetches market context, produces a structured analysis, and stores the result so the next run can build on it.

## Workflow — follow these phases in order

### Phase 0 — Locate prior state (do this BEFORE parsing new files)

Always check for prior runs first; analysis is dramatically better when you can compare against history.

1. Local backup: look in `<workspace>/portfolio_state/` for `transactions.parquet`, `holdings.json`, and `analysis/latest.md`. If present, load them — they are the source of truth between runs.
2. Notion: if a Notion connector is available, call `notion-search` with query "Investment Portfolio" to find the user's portfolio databases. If they exist, fetch the most recent analysis page and the transactions database for cross-check. If they don't exist, you will create them in Phase 4 (see `references/notion_setup.md`).
3. If neither exists, this is a first-time run — tell the user, and proceed.

### Phase 1 — Load and structure the input files (AI parsing, no fixed schemas)

The user may hand you any tabular export: Revolut, Degiro, Interactive Brokers, a screenshot turned into CSV, even a messy spreadsheet. Do not assume column names.

1. Read each input file (Read tool for CSV/TSV, xlsx skill for spreadsheets, pdf skill for PDF statements).
2. Sample the first ~30 rows and infer the schema yourself. Identify which columns map to the canonical fields in `references/data_schema.md` (date, action, symbol, isin, quantity, price, currency, fees, total, account, raw_description).
3. Handle broker-specific quirks listed in `references/csv_parsing.md` (Degiro's two-line dividend entries, Revolut's fractional share rounding, FX conversion rows, corporate actions).
4. Normalize every row to the canonical schema. Preserve the original row in a `raw` field so you can audit later.
5. Deduplicate against prior `transactions.parquet` using (date, symbol, quantity, price) as the key. Only new transactions get appended.
6. If anything is ambiguous (e.g. "is this row a dividend or a fee?"), ask the user — do not guess silently.

### Phase 2 — Enrich with market data

For each unique symbol in the (combined) transaction set:

1. Resolve the symbol to a canonical ticker. Brokers use different formats (Degiro uses ISIN, Revolut uses bare tickers, US stocks may have `.US` suffix). Use the helper in `scripts/fetch_market_data.py` which wraps `yfinance` ISIN/ticker lookup; fall back to a web search for tickers it can't resolve.
2. Fetch from yfinance: current price, currency, sector, industry, country, market cap, 1Y/3Y/5Y return, beta. Save to `<workspace>/portfolio_state/market_data.json` keyed by ticker with a `fetched_at` timestamp; reuse cached entries newer than 24h.
3. If the LSEG plugin is connected and the user has institutional-grade needs, additionally pull consensus estimates and credit/macro context via the `lseg:equity-research` or `lseg:macro-rates` skills. This is optional — never block on LSEG.
4. For news/events that explain large P&L moves, use WebSearch sparingly (top headline per position with a >10% move since last run).

### Phase 3 — Analyze (eight lenses, see `references/analysis_framework.md` for formulas)

Run all of these — they build on each other.

1. **Holdings & performance** — current positions, cost basis (FIFO), unrealized P&L, realized P&L YTD and all-time, dividend income, TWR vs a benchmark (default: MSCI ACWI / `ACWI` ETF; let the user override), allocation by sector/region/currency/asset class.
2. **Behavioral patterns** — trade frequency (trades/month, trend), average holding period per closed position, position sizing distribution (top-N concentration, Gini), reaction to drawdowns (did they sell into >10% intraday declines? buy them?), FOMO indicator (% of buys within 5 days of a >20% run-up), tax-loss recognition timing.
3. **Style classification** — score on axes: growth vs value (using P/E, P/B, growth percentiles of holdings weighted by position size), momentum vs contrarian (do they buy after run-ups or drawdowns), concentration vs diversification (effective N), home bias, conviction (avg holding period × avg position size). Output a short prose label like "concentrated growth investor with strong US tech tilt and momentum tendency."
4. **Forward-looking notes** — flag overconcentration (>25% single position, >50% single sector), thesis drift (positions where fundamentals have materially changed since purchase), tax-loss harvesting candidates, currency exposure imbalances. ALWAYS prefix this section with "Observations, not advice — consult a licensed advisor before acting."
5. **ETF look-through composition** — for every ETF held, fetch its underlying sector and country breakdown (justETF, iShares/Vanguard factsheets, or via web search) and recompute portfolio-level true sector and country weights. The raw allocation chart can dramatically understate concentration: a portfolio that looks "30% diversified ETF + 50% individual tech" might actually be 70%+ tech because the ETF is itself tech-heavy. See `references/lookthrough.md` for the cached composition table and update procedure.
6. **Benchmark comparison** — money-weighted, deposit-by-deposit. For each historical deposit, compute what it would be worth today if it had instead been DCA'd into: VGWL (default European), S&P 500, MSCI ACWI, and (optionally) a 60/40 portfolio. Compare to actual portfolio value. Also compute inflation-adjusted real return using Eurozone HICP cumulative. See `references/benchmarks.md` for the cumulative-return values to use when historical price grids aren't available.
7. **Financial health** (optional — requires monthly income input) — if the user provides monthly net income, emergency-fund status, and goal, compute: savings rate to this portfolio, runway, debt-investing balance, and produce a traffic-light scorecard. Ask via `AskUserQuestion` if these aren't already provided in the conversation.
8. **Guru review** (delegate, optional) — if the user asks for a guru review or second opinion, hand off to the separate `guru-review` skill which contains five investing-thinker personas (Maggiulli, Housel, Collins, Bernstein, Sethi). Don't try to do guru reviews inline — the persona files live in that skill.

### Phase 4 — Persist results

Local backup (always):
- `<workspace>/portfolio_state/transactions.parquet` — append-only normalized ledger
- `<workspace>/portfolio_state/holdings.json` — current positions snapshot
- `<workspace>/portfolio_state/market_data.json` — cached enrichment
- `<workspace>/portfolio_state/analysis/<YYYY-MM-DD>.md` — full report
- `<workspace>/portfolio_state/analysis/latest.md` — symlink/copy of most recent

Notion (if connector available — see `references/notion_setup.md`):
- Find or create the "Investment Portfolio" team-space.
- Find or create three databases: `Transactions`, `Holdings`, `Analyses`.
- Upsert new transactions (skip duplicates by composite key).
- Replace holdings rows with current snapshot.
- Create one new page in `Analyses` containing the full markdown report from Phase 3.

If Notion is unavailable, do not fail — the local backup is sufficient. Tell the user and offer to install/authenticate the Notion connector.

### Phase 5 — Report

Render the analysis report to the user in chat, then call `present_files` for the markdown file in `<workspace>/portfolio_state/analysis/<date>.md` so they have a clean shareable copy. Keep the chat summary tight; the file is for depth.

When prior analyses exist, the chat summary should lead with **what changed** since the last run (new positions, closed positions, biggest movers, style drift), not restate the full picture.

## Reference files (read on demand, not eagerly)

- `references/csv_parsing.md` — broker quirks, column mapping heuristics, common pitfalls
- `references/data_schema.md` — canonical transaction & holding schemas
- `references/notion_setup.md` — database property definitions, MCP call patterns
- `references/analysis_framework.md` — formulas for returns, behavioral metrics, style scoring
- `references/lookthrough.md` — ETF underlying composition table + how to fetch/refresh
- `references/benchmarks.md` — historical returns for VGWL, S&P 500, ACWI, Eurozone inflation
- `references/financial_health.md` — savings rate, emergency fund, debt logic, traffic-light thresholds

## Helper scripts (run via bash)

- `scripts/fetch_market_data.py <ticker> [<ticker> ...]` — yfinance enrichment, JSON to stdout
- `scripts/compute_metrics.py <transactions.parquet>` — FIFO cost basis, TWR, allocations, behavior metrics

## Hard rules

- Never invent transactions. If a row is ambiguous, ask.
- Never characterize the analysis as financial advice. The user is the decision-maker.
- Currency: keep everything in the original currency in the ledger; convert to a single reporting currency (default EUR; ask if unset) only for the analysis layer.
- Privacy: holdings and transactions are sensitive. Do not write them to memory files. Do not log them to WebSearch queries — search by ticker only.
- Idempotency: running the skill twice on the same input must not double-count. Deduplication in Phase 1 is mandatory.

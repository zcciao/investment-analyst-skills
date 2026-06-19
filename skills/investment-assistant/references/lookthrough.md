# ETF Look-Through Composition

## Why this matters

A portfolio that holds 30% in a global ETF and 50% in individual tech stocks looks "diversified" in the raw sector chart — but if the global ETF is itself 25% tech, the *true* tech exposure is closer to 57%. Always recompute portfolio-level sector and country weights by decomposing every ETF into its underlying holdings.

## Procedure

1. For each ETF holding, fetch the latest factsheet sector and country breakdown. Sources, in order of preference:
   - **justETF** profile page (URL: `https://www.justetf.com/en/etf-profile.html?isin=<ISIN>`) — has sector and country breakdowns plus top-10 holdings. Reliable for European UCITS ETFs.
   - **Provider's own factsheet** (Vanguard, iShares, Amundi) — most authoritative but harder to scrape.
   - **Yahoo Finance** `.../holdings/` page — covers US-listed ETFs better.
2. Cache results in `<workspace>/portfolio_state/etf_lookthrough.json` keyed by symbol with a `fetched_at` timestamp. Refresh quarterly (ETF compositions don't shift dramatically intra-quarter).
3. Compute portfolio-level look-through: for each holding, multiply the holding's portfolio weight by each underlying sector/country weight and sum across all holdings.

## Cached composition table

Values current as of 2026-03-31 (refresh by re-fetching the source URLs above).

### VGWL — Vanguard FTSE All-World UCITS ETF (USD) Distributing
- ISIN: IE00B3RBWM25
- Top sectors: Technology 26.4%, Financials 14.9%, Industrials 10.3%, Consumer Discretionary 9.5%, Health Care 9.5%, Communication Services 7.5%, Consumer Staples 5.5%, Energy 4.0%, Materials 4.0%, Utilities 3.0%, Real Estate 2.5%
- Top countries: US 57.5%, Japan 5.8%, UK 3.0%, China 2.9%, Canada 3.5%, France 3.0%, Switzerland 2.8%, Germany 2.5%, Australia 2.0%, Taiwan 2.0%, India 2.0%
- Top holdings: NVDA 4.4%, AAPL 4.0%, MSFT 3.0%, AMZN 2.2%, GOOGL 1.8%, AVGO 1.6%, GOOG 1.5%, TSM 1.5%, META 1.4%, TSLA 1.1%
- Source: https://www.justetf.com/en/etf-profile.html?isin=IE00B3RBWM25

### QDVE — iShares S&P 500 Information Technology Sector UCITS ETF (Acc)
- ISIN: IE00B3WJKG14
- Sectors: Technology 99.4%, Communication Services 0.6%
- Countries: US 100%
- Top holdings: NVDA 22.7%, AAPL 18.1%, MSFT 16.3%, AVGO 9.4%, MU 2.8%, AMD 2.7%
- Source: https://finance.yahoo.com/quote/QDVE.DE/holdings/

### VAGE — Vanguard FTSE All-World High Dividend Yield UCITS ETF
- ISIN: IE00B8GKDB10
- Sectors: Financials 28.6%, Industrials 12.3%, Health Care 11.2%, Energy 9.4%, Consumer Staples 8.7%, Technology 7.7%, Consumer Discretionary 7.0%, Utilities 5.7%, Materials 5.1%, Communication Services 3.5%, Real Estate 0.9%
- Top countries: US ~38%, Japan ~7.5%, UK ~6%, France ~4.5%, Germany ~3.5%, Switzerland ~3.5%
- Note: ~28% financials makes VAGE the diversifier in tech-heavy portfolios

### CSF — iShares Edge MSCI World Quality Factor UCITS ETF
- ISIN: IE00BP3QZ601
- Sectors: Technology ~30.7%, Financials ~15.3%, Industrials ~11.3%, Consumer Discretionary ~11%, Health Care ~10.5%, Communication Services ~8%
- Top countries: US ~71%, Japan ~6%, UK ~4%, Switzerland ~3.5%, France ~3%

### GLDA — Amundi Physical Gold ETC
- ISIN: FR0013416716
- Single-commodity (gold) — 100% commodity asset class

## Aggregation formula

```python
true_sector_weight = sum(holding_weight * etf_sector_weight for each holding)
```

Where individual stocks contribute their own sector at 100% (e.g., MSFT contributes 100% to Technology weighted by its portfolio weight).

## When NOT to do look-through

- If the user only holds individual stocks (no ETFs), the look-through equals the raw view.
- If an ETF is <2% of the portfolio, skip it — won't move the needle.
- If you can't fetch the composition (paywall, geo-block), say so explicitly rather than guess.

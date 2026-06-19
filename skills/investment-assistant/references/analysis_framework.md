# Analysis Framework

Formulas, definitions, and interpretation guidance for the four analysis lenses. These are intentionally pragmatic — they prioritize giving the user useful signal over textbook purity.

## 1. Holdings & Performance

### Cost basis: FIFO

For each symbol, walk the transaction history chronologically:
- BUY: append `(quantity, price)` to the lot queue.
- SELL: drain lots from the front until the sold quantity is met. The drained-cost is the realized cost basis; `realized_pnl = (sell_price * qty) - drained_cost - fees`.
- Remaining lots form the open position.

`avg_cost = sum(qty_i * price_i) / sum(qty_i)` over remaining lots.

### Returns

- **Simple return per position**: `(current_value - cost_basis + realized_pnl + dividends) / cost_basis`.
- **Time-weighted return (TWR)** for the whole portfolio: chain daily (or per-cash-flow-event) sub-period returns so cash deposits don't distort performance. Formula: for each sub-period between cash flows, `R_i = (V_end - V_start - net_flow) / V_start`; total TWR = `prod(1 + R_i) - 1`.
- **Money-weighted return (IRR)**: solve for the rate that NPVs all cash flows + final value to zero. Use `numpy_financial.irr` or `scipy.optimize.brentq` on the NPV function.

Report both TWR and IRR — they answer different questions ("how well did my strategy do" vs "how much money did I actually make").

### Benchmark comparison

Default benchmark: ACWI (iShares MSCI ACWI ETF) in the user's base currency. Allow override. Compute TWR over the same period for the benchmark; show the user TWR(portfolio) − TWR(benchmark) as the alpha.

### Allocation tables

- By sector: sum `current_value_base` grouped by sector. Show as %.
- By region: same, grouped by country → region (use a hardcoded country-to-region map: US → North America, GB/DE/FR/IT/ES/NL → Europe, JP → Japan, CN/HK/TW/KR → EM Asia, etc.).
- By currency: by the security's trading currency.
- By asset class: equity / ETF / bond / crypto / cash.

## 2. Behavioral Patterns

### Trade frequency

- Count BUY+SELL events per calendar month.
- Compute rolling 3-month mean. Plot trend: is the user trading more or less over time?
- Categorize: <2 trades/month = "buy-and-hold", 2–8 = "active", >8 = "frequent trader".

### Average holding period

For each closed lot (matched buy → sell via FIFO), `holding_days = sell_date - buy_date`. Report:
- Median holding period
- Distribution: % held <30 days, 30–365 days, 1–3 years, >3 years.

Short median + high concentration of <30-day holds = day-trader / swing-trader behavior. Long median + many >1y holds = investor mindset.

### Concentration

- Top-1, top-3, top-5 share of portfolio.
- **Effective number of holdings** (inverse Herfindahl): `1 / sum(weight_i^2)`. A user with 20 positions weighted 5% each has effective N = 20; a user with one 80% position and 19 1% positions has effective N ≈ 1.5.
- **Gini coefficient** of position sizes — measures inequality.

### Drawdown response

For each day where the user's portfolio dropped >5% intraday or 1d:
- Did they trade that day or the following 3 days?
- Net direction: buys (BTFD) vs sells (panic).

Report: "Of N days with >5% drawdowns, you bought on X, sold on Y, did nothing on Z."

### FOMO indicator

For each BUY, check the 30-day price run-up of the same symbol prior to the buy. Count buys that occurred after a >20% run-up. Express as % of all buys.

High value (>30%) suggests momentum-chasing. Low value (<10%) suggests buying weakness or scheduled DCA.

### DCA detection

If the user makes recurring, similar-sized buys of the same symbol on roughly monthly cadence, flag that symbol as "DCA position" — most behavioral metrics should be evaluated separately for DCA vs discretionary trades, because DCA buys are not really decisions.

### Tax-loss recognition

For closed positions sold at a loss: was the sale in the last two months of the user's tax year? If so, that's tax-loss harvesting behavior. Count and report.

## 3. Style Classification

Each axis produces a score on [-1, +1]. Compute the position-size-weighted average of holdings' attributes (from market data).

### Growth vs value (+1 = growth)

For each holding, use trailing P/E and forward earnings growth rate from market data. Approximate score per holding:

```
growth_score = clip((forward_growth - 0.05) / 0.20, -1, 1)
value_score = clip((20 - trailing_pe) / 20, -1, 1)
combined = clip(0.5 * growth_score - 0.5 * value_score, -1, 1)
```

If P/E is missing (common for ETFs), score the ETF by its category: "tech / growth" ETFs → +0.5, "broad market" ETFs → 0, "value / dividend" ETFs → -0.3.

Portfolio score = weighted average.

### Momentum vs contrarian (+1 = momentum)

For each BUY, look at the symbol's trailing 6-month return on the buy date:
- Bought after >20% 6m gain: +1
- Bought after 0–20% gain: +0.3
- Bought after 0 to -10% drop: -0.3
- Bought after >10% drop: -1

Weight each buy by its size; average across all buys.

### Concentration vs diversification (+1 = concentrated)

Map effective N to [-1, +1]:
```
concentration_score = clip((20 - eff_N) / 20, -1, 1)
```
Eff_N of 1 → +0.95; eff_N of 20 → 0; eff_N of 40+ → -1.

### Home bias (+1 = home-heavy)

For an EU user, home = Europe. Score = `(weight_in_home - 0.30) / 0.30` clipped to [-1, +1]. The 0.30 baseline is rough market-cap weighting; adjust if the user's base country is different.

### Conviction (+1 = high conviction)

Heuristic: `conviction = z(avg_position_size) + z(median_holding_period)`. High conviction = takes bigger bets, holds longer.

### Style label

Compose a one-sentence label from the dominant axes. Example outputs:
- "Concentrated growth investor with strong US tech tilt and momentum tendency."
- "Diversified DCA-driven indexer with home bias toward European equities."
- "Active trader with value tilt and short holding periods — conviction is low."

Don't over-claim — say "leans toward" rather than "is".

## 4. Forward-Looking Observations

Prefix every Phase 3 forward-looking section with:

> *Observations, not advice — consult a licensed advisor before acting.*

Then flag:
- **Concentration**: any single position >25% of portfolio; any single sector >50%; any single country >60% (for non-US users).
- **Thesis drift**: positions where market cap dropped >40% from peak since purchase, OR where the company changed sectors / had a major business model shift in the news.
- **Tax-loss candidates**: open positions with unrealized loss > €1000 that have been held > 30 days (avoids wash-sale-like issues for jurisdictions that have them).
- **Currency exposure**: if >50% of the portfolio is in a non-base currency, flag the FX risk.
- **Cash drag**: if >15% of the portfolio is sitting in cash for >3 months.
- **Style inconsistency**: e.g. the user describes themselves as a long-term investor but median holding period is <90 days. (Only if you have stated preferences to compare against.)

Frame everything as observation, not prescription. The user is the decision-maker.

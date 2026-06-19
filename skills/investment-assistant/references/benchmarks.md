# Benchmark Comparison

## Why money-weighted matters

Comparing "your portfolio's return" to "the S&P 500's calendar return" is misleading when you DCA. A user who deposited €1000/month for 18 months hasn't been exposed to 18 months of S&P 500 returns — the average dollar has been invested for ~9 months. Always compute a *money-weighted* alternative: each deposit grows from its specific date to today using the benchmark's actual return path.

## Procedure

For each deposit row in the user's transaction ledger (`action == 'DEPOSIT'`):

1. Convert to base currency at the deposit-date FX rate.
2. Compute the benchmark's cumulative return from deposit date to today (use cached return curves below).
3. Grow the deposit amount by that return.
4. Sum across all deposits → hypothetical "all-benchmark" portfolio value.
5. Compare to actual portfolio current value + dividends received + realized P&L.

The difference is your true alpha (or shortfall) vs that benchmark.

## Cached cumulative returns (EUR-denominated)

For users with a Nov 2024+ starting period. Refresh by re-checking the sources.

### VGWL (Vanguard FTSE All-World UCITS Distributing) — EUR returns

| Period | Total return (EUR, incl. dist.) |
|---|---:|
| 2024 calendar | +24.65% |
| 2025 calendar | +8.36% |
| 2026 YTD (as of June) | ~+8.7% |
| 1-year trailing (June 2025–June 2026) | +21.41% |

Source: justETF, https://www.justetf.com/en/etf-profile.html?isin=IE00B3RBWM25

### iShares MSCI ACWI ETF (ticker ACWI) — USD returns (≈ EUR for non-hedged at year boundaries)

| Period | Total return |
|---|---:|
| 2024 calendar | +17.45% |
| 2025 calendar | +22.41% |
| 2026 YTD (mid-May) | -4.90% |

Source: financecharts.com / Morningstar

### S&P 500 — USD returns

Hold for separate fetch via `WebSearch "S&P 500 total return <year>"`. As of analysis date, typical recent figures:
- 2024 total return: ~+25%
- 2025 total return: ~+22%
- 2026 YTD: variable

### Eurozone HICP inflation

| Period | Annual rate |
|---|---:|
| 2024 average | 2.6% |
| 2025 average | 2.5% |
| 2026 (May) | 3.2% |

Cumulative Nov 2024 – Jun 2026: approximately +4.5%

Source: Eurostat, ECB

## Money-weighted shortcut

When you don't have the benchmark's daily price grid, a workable approximation is:

```
hypothetical_value = sum_over_deposits( amount * (1 + benchmark_total_return * fraction_of_period_held))
```

where `fraction_of_period_held = months_invested / total_period_months`. This linearly attributes the cumulative return — close enough for the >1-year horizons most users care about. For more accuracy, look up the actual cumulative-return-from-deposit-date.

## What to report

```
| Scenario | Final value | Total return |
| Your actual portfolio | €X | +X% |
| If every deposit went into VGWL | €Y | +Y% |
| If every deposit went into S&P 500 | €Z | +Z% |
| Cumulative inflation | — | +X% |
| Real (inflation-adjusted) return | — | +X% |
```

And one line: "Alpha vs <user's chosen benchmark>: +X.X percentage points."

## Hard rules

- Always disclose period length and method. "Past performance" caveats are not optional.
- Don't extrapolate. 18-month alpha is not skill. State this explicitly.
- If benchmark data is stale, say so. Don't pretend to a precision you don't have.

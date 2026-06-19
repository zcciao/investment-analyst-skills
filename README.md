# personal-investment

Two Claude skills that turn a brokerage CSV export into a structured portfolio review — with optional five-guru second opinion.

## What's inside

### `investment-assistant`
Imports your transactions (Revolut, Degiro, or any tabular trade export — parsed by AI, not fixed schemas), enriches with live market data, and produces:

- **Holdings & performance** — FIFO cost basis, unrealized/realized P&L, dividends, allocation by sector/region/currency/asset class
- **Behavioral patterns** — trade frequency trend, holding periods, DCA detection, drawdown response, FOMO indicator
- **Style classification** — growth vs value, momentum vs contrarian, concentration, home bias, one-line label
- **Forward-looking observations** — overconcentration, thesis drift, tax-loss harvesting candidates (not advice)
- **ETF look-through composition** — true sector/country exposure after decomposing every ETF into its underlying holdings (a portfolio that looks "diversified" with VGWL + QDVE + tech stocks often turns out to be 60%+ tech once you look through)
- **Benchmark comparison** — money-weighted return vs VGWL, S&P 500, ACWI, and Eurozone inflation, so you see your real alpha (or shortfall)
- **Financial health scorecard** — savings rate, emergency-fund check, cash drag, traffic-light grading (asks for monthly net income if not given)

Persists everything to Notion (Transactions / Holdings / Analyses databases under your "Investments" page) plus a local parquet+JSON+Markdown backup. Future runs detect prior state and report deltas instead of restating the full picture.

### `guru-review`
Five canonical personal-investment thinkers review the portfolio, each with their own voice and bias:

| Guru | Worldview |
|---|---|
| **Nick Maggiulli** ("Just Keep Buying") | Data, DCA, savings rate > allocation tweaks |
| **Morgan Housel** ("Psychology of Money") | Behavior, patience, "what's enough" |
| **JL Collins** ("Simple Path to Wealth") | One total-market index fund, stop tinkering |
| **William Bernstein** ("Four Pillars") | History, asset-class diversification, bonds force rebalancing |
| **Ramit Sethi** ("I Will Teach You to Be Rich") | Automation, conscious spending, "Rich Life" definition |

They disagree on purpose. The value is the panel, not the consensus.

## Install

In Claude Code or Cowork, you have two options:

**Install just this plugin directly** (one-off):

```
/plugin install zcciao/personal-investment
```

**Subscribe to the marketplace** (useful if you want auto-updates and to see new plugins from this author):

```
/plugin marketplace add zcciao/personal-investment
/plugin install personal-investment
```

The marketplace and the plugin currently live in the same repo — adding the marketplace gives you one plugin today, with the option to receive more later if I publish them.

## Quickstart

1. Export your broker statement (Revolut: Investments → Account statements → CSV).
2. Drop the CSV in chat and say: *"analyze my portfolio"*. The `investment-assistant` skill triggers automatically.
3. On the first run it creates three Notion databases (Transactions, Holdings, Analyses) under your "Investments" page and writes a local backup.
4. Ask for a guru review: *"give me a guru second opinion"*. The `guru-review` skill loads the five personas and runs each against your holdings.

## What you'll need

- A connected Notion account (optional — local backup works alone). The skill will ask for the parent team-space the first time.
- Python 3.10+ in the sandbox for the helper scripts (`yfinance`, `pandas`, `pyarrow`). The skill installs them on first use.
- For European-listed ETFs that yfinance can't resolve, the skill falls back to web search for current prices. Optionally connect the LSEG plugin if you have institutional-grade needs.

## Privacy

The skill **never** writes holdings or transactions to long-term memory and **never** queries WebSearch with personal data — only ticker symbols. Transactions stay in your Notion workspace and in your local working folder.

## File layout

```
personal-investment/
├── .claude-plugin/
│   └── plugin.json
├── README.md
├── LICENSE
└── skills/
    ├── investment-assistant/
    │   ├── SKILL.md
    │   ├── references/
    │   │   ├── csv_parsing.md
    │   │   ├── data_schema.md
    │   │   ├── notion_setup.md
    │   │   ├── analysis_framework.md
    │   │   ├── lookthrough.md
    │   │   ├── benchmarks.md
    │   │   └── financial_health.md
    │   └── scripts/
    │       ├── fetch_market_data.py
    │       └── compute_metrics.py
    └── guru-review/
        ├── SKILL.md
        └── references/
            ├── maggiulli.md
            ├── housel.md
            ├── collins.md
            ├── bernstein.md
            └── sethi.md
```

## Disclaimer

These skills produce **analysis and observations**, not financial advice. They are not endorsed by Nick Maggiulli, Morgan Housel, JL Collins, William Bernstein, Ramit Sethi, or any other named author. The guru personas are stylized reconstructions of publicly stated principles for illustrative purposes. Consult a licensed advisor before acting on anything you see here.

## License

MIT. See [LICENSE](LICENSE).

## Contributing

PRs welcome. The most useful contributions right now:
- Additional broker parsers (Trading 212, Interactive Brokers, eToro, Trade Republic)
- Additional guru personas (Buffett-Munger, Bogle, Ray Dalio, Howard Marks, etc.)
- Improvements to the ETF look-through cache (more ETFs, fresher data)
- Tests against your own brokerage exports — the AI-parsing approach benefits from edge cases

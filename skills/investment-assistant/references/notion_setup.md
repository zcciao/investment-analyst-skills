# Notion Setup

The skill stores three databases plus an index page. On the first run, you create them; on subsequent runs, you find them by title and upsert.

## Locating existing setup

1. `notion-search` with query `"Investment Portfolio"`, filter `data_source_type=page`. Look for a page titled exactly "Investment Portfolio" — that's the index.
2. From the index, the three databases are linked as children. If you don't find the index page, this is a first-time setup.

## First-run creation

Ask the user which team-space the index page should live under (call `notion-get-teams` to list options). Then create:

### Index page: "Investment Portfolio"

```
parent: <chosen team-space>
title: Investment Portfolio
content:
  - heading_1: "Investment Portfolio"
  - paragraph: "Tracked by Claude Investment Assistant skill. Last updated <date>."
  - heading_2: "Databases"
  - paragraph: <link to Transactions DB>
  - paragraph: <link to Holdings DB>
  - paragraph: <link to Analyses DB>
```

### Database 1: "Transactions"

Properties (use `notion-create-database`):

| Property | Type | Notes |
|---|---|---|
| Txn ID | title | The deterministic hash from `data_schema.md`. Acts as the dedupe key. |
| Date | date | UTC timestamp. |
| Broker | select | Options: Revolut, Degiro, IBKR, Other. |
| Account | rich_text | Default "default". |
| Action | select | BUY, SELL, DIVIDEND, DIVIDEND_REINVEST, INTEREST, FEE, DEPOSIT, WITHDRAWAL, FX_CONVERSION, SPLIT, CORPORATE_ACTION. |
| Symbol | rich_text | Ticker. |
| ISIN | rich_text | When available. |
| Quantity | number (number) | |
| Price | number (number) | |
| Currency | select | EUR, USD, GBP, etc. |
| Fees | number (number) | |
| Total | number (number) | Signed. |
| Total (base) | number (number) | In base currency. |
| Notes | rich_text | |

### Database 2: "Holdings"

Replace contents on every run (delete-all then re-create, or archive prior pages).

| Property | Type |
|---|---|
| Symbol | title |
| Name | rich_text |
| Quantity | number |
| Avg Cost | number |
| Current Price | number |
| Current Value (base) | number |
| Unrealized P&L (base) | number |
| Unrealized P&L % | number (percent) |
| Weight | number (percent) |
| Sector | select |
| Region | select |
| Asset Class | select |
| First Buy | date |
| Last Trade | date |

### Database 3: "Analyses"

| Property | Type |
|---|---|
| Title | title | "Portfolio Analysis — YYYY-MM-DD" |
| Date | date | |
| Portfolio Value (base) | number | |
| YTD Return % | number (percent) | |
| Since-Inception Return % | number (percent) | |
| Style Label | rich_text | The one-sentence summary |
| Source CSVs | rich_text | Comma-separated filenames imported this run |

The page body is the full markdown report from Phase 3.

## Upsert patterns

### Transactions (incremental)

For each transaction in the new ledger:
1. Search by `Txn ID` (the title property). If found, skip.
2. If not found, call `notion-create-pages` with the row's properties.

Do this in batches of ~50 per `notion-create-pages` call to stay efficient.

### Holdings (full refresh)

1. `notion-fetch` the Holdings database, get all page IDs.
2. Archive (move to trash) all existing pages — Notion's MCP doesn't have a clean "clear database" so archive-all is the workaround.
3. `notion-create-pages` with the current holdings snapshot.

### Analyses (append)

Always create a new page; never update prior ones. The page body uses Notion blocks — heading_2 for each section, paragraph blocks for prose, table blocks (or callout blocks) for the holdings table appendix.

## Failure handling

If any Notion call errors:
- Continue with the local backup — the skill must not lose data because Notion is flaky.
- Tell the user at the end: "Notion sync failed at <step> with error <X>. Local backup is complete at <path>. Want me to retry?"
- Do not retry silently in a loop — Notion rate limits are real.

If the Notion connector isn't authenticated:
- Don't try to authenticate from within the skill — point the user to the Connectors settings in their Claude app.
- Proceed with local-only storage.

# CSV / Statement Parsing — AI-First Approach

Do not write a fixed parser. Inspect the file, infer the schema, normalize. This file documents what to look for and the quirks each broker introduces.

## Step 1 — Inspect

For each input file:
1. Read the first 50 rows (or all rows if smaller).
2. Detect the delimiter (`,`, `;`, `\t`). European brokers often use `;` with `,` as decimal separator.
3. Detect the header row — sometimes brokers prepend metadata lines (account number, period). Skip until you see a row with column-like headers.
4. Detect encoding — Degiro is UTF-8, some Revolut exports are UTF-8 BOM, some legacy exports are Latin-1.

## Step 2 — Map columns to canonical fields

Canonical fields live in `data_schema.md`. Common header phrases to look for (case-insensitive, multilingual):

| Canonical | Aliases |
|---|---|
| `date` | Date, Trade Date, Datum, Fecha, Order Time, Booking Date |
| `time` | Time, Tijd, Hora |
| `action` | Type, Action, Order Type, Side, Description, Activity |
| `symbol` | Symbol, Ticker, Product, Instrument, Name |
| `isin` | ISIN, Security ID |
| `quantity` | Quantity, Qty, Shares, Aantal, Units, Cantidad |
| `price` | Price, Unit Price, Koers, Precio |
| `currency` | Currency, Ccy, Valuta |
| `fees` | Fee, Commission, Transaction Cost, Kosten |
| `total` | Total, Amount, Net Amount, Total Value, Importe |
| `account` | Account, Account ID, Portfolio |
| `fx_rate` | FX Rate, Wisselkoers, Exchange Rate |

## Step 3 — Classify `action`

Normalize to: `BUY`, `SELL`, `DIVIDEND`, `INTEREST`, `FEE`, `DEPOSIT`, `WITHDRAWAL`, `FX_CONVERT`, `SPLIT`, `MERGER`, `SPINOFF`, `TAX`, `OTHER`.

Look at the human-readable description field too — Revolut and Degiro often disambiguate via prose ("DIVIDEND - AAPL" vs "Buy AAPL").

## Broker-specific quirks

### Degiro
- Single CSV (`Account.csv` or `Transactions.csv`) mixes cash and security transactions.
- Dividends often appear as **two rows**: one for the gross dividend, one for the withholding tax. Match them by date+ISIN and combine.
- The `Order ID` column groups partial fills of a single order — sum them before treating as one trade for behavior analysis.
- FX conversions show as paired rows ("EUR to USD" / "USD to EUR"). Treat as `FX_CONVERT`, not as buy/sell.
- Cash sweep / interest entries should be `INTEREST`.
- Product names include the exchange suffix: "APPLE INC - NASDAQ".

### Revolut
- Exports may be quarterly or annual.
- Fractional shares — quantity can be a long decimal. Preserve full precision.
- Crypto and stocks may be in the same file. Crypto rows use the `Crypto` activity type — handle the price and quantity, but flag them separately in the schema (`asset_class: crypto`).
- Currency conversion is implicit in the "Total Amount (GBP)" / "Total Amount (EUR)" column; the original currency is in a separate column.
- "Cash top-up" → `DEPOSIT`. "Card payment" inside the same statement is a separate product, ignore for investment analysis.

### Interactive Brokers / Trading 212 / generic
- IBKR Activity Statement is often XLSX or HTML with multiple tables. If XLSX, use the xlsx skill. Look for the "Trades" section header.
- Trading 212 exports CSV with clean column names; the `Action` column already distinguishes "Market buy" / "Limit sell" / "Dividend".

### Screenshots or PDFs
- Use the pdf skill to extract tables. If the table extraction is poor, OCR the page and ask the user to confirm one row before processing the rest.

## Validation before normalizing

After mapping each row, sanity-check:
- `quantity * price + fees` should approximately equal `total` for buys (with sign handling). If off by >1%, suspect FX or column-mapping error.
- Sum of dividends per symbol should be positive.
- Buys reduce cash, sells increase it.

If anomalies cluster (e.g. half the trades fail the price×qty check), stop and ask the user — likely a column was mis-mapped.

## Deduplication key

Use the tuple `(date, symbol_or_isin, action, round(quantity, 6), round(price, 4), currency)`. Compare against existing `transactions.parquet` before appending. If a candidate matches but `total` differs, it's a corrected entry — log the conflict and ask the user which to keep.

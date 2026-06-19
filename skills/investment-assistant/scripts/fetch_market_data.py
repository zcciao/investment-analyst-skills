#!/usr/bin/env python3
"""
Fetch market data for a list of tickers via yfinance.

Usage:
    python fetch_market_data.py TICKER [TICKER ...]
    python fetch_market_data.py --cache <path> --base-currency EUR TICKER [TICKER ...]

Outputs JSON to stdout. Caches results in --cache (default: ./market_data.json)
for 24h to avoid hammering yfinance.

For European-listed ETFs that fail with the bare ticker, tries common suffixes:
.DE (XETRA), .AS (Euronext Amsterdam), .L (London), .PA (Euronext Paris).

Designed to be robust to network failures: a failed ticker returns null fields
rather than crashing, so the analysis layer can still run.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

try:
    import yfinance as yf
except ImportError:
    print(
        "yfinance not installed. Install with: pip install --break-system-packages yfinance",
        file=sys.stderr,
    )
    sys.exit(2)

SUFFIXES_TO_TRY = ["", ".DE", ".AS", ".L", ".PA", ".MI", ".MC", ".SW"]
CACHE_TTL_HOURS = 24


def load_cache(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text())
    except Exception:
        return {}


def save_cache(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, default=str))


def is_fresh(entry: dict) -> bool:
    fetched = entry.get("fetched_at")
    if not fetched:
        return False
    try:
        ts = datetime.fromisoformat(fetched.replace("Z", "+00:00"))
    except Exception:
        return False
    return datetime.now(timezone.utc) - ts < timedelta(hours=CACHE_TTL_HOURS)


def resolve_ticker(symbol: str) -> tuple[str, "yf.Ticker"] | tuple[None, None]:
    """Try the symbol with common suffixes until one returns usable data."""
    for suffix in SUFFIXES_TO_TRY:
        candidate = f"{symbol}{suffix}"
        try:
            t = yf.Ticker(candidate)
            info = t.info
            if info and info.get("regularMarketPrice") is not None:
                return candidate, t
            if info and info.get("previousClose") is not None:
                return candidate, t
        except Exception:
            continue
    return None, None


def fetch_one(symbol: str) -> dict:
    resolved, t = resolve_ticker(symbol)
    if t is None:
        return {
            "symbol": symbol,
            "resolved_ticker": None,
            "error": "could not resolve ticker via yfinance",
            "fetched_at": datetime.now(timezone.utc).isoformat(),
        }

    info = t.info or {}

    # Trailing returns
    try:
        hist = t.history(period="5y", interval="1d", auto_adjust=True)
        returns = {}
        if not hist.empty:
            now = float(hist["Close"].iloc[-1])
            for label, days in [("1m", 30), ("3m", 90), ("ytd", None), ("1y", 365), ("3y", 365 * 3), ("5y", 365 * 5)]:
                if label == "ytd":
                    jan1 = datetime(datetime.now().year, 1, 1, tzinfo=hist.index.tz)
                    sliced = hist[hist.index >= jan1]
                    if not sliced.empty:
                        start = float(sliced["Close"].iloc[0])
                        returns["ytd"] = (now / start) - 1
                else:
                    if len(hist) > days:
                        start = float(hist["Close"].iloc[-days])
                        returns[label] = (now / start) - 1
    except Exception as e:
        returns = {"_error": str(e)}

    return {
        "symbol": symbol,
        "resolved_ticker": resolved,
        "name": info.get("longName") or info.get("shortName"),
        "currency": info.get("currency"),
        "exchange": info.get("exchange"),
        "country": info.get("country"),
        "sector": info.get("sector"),
        "industry": info.get("industry"),
        "asset_class": "ETF" if info.get("quoteType") == "ETF" else "Equity",
        "market_cap": info.get("marketCap"),
        "current_price": info.get("regularMarketPrice") or info.get("previousClose"),
        "trailing_pe": info.get("trailingPE"),
        "forward_pe": info.get("forwardPE"),
        "price_to_book": info.get("priceToBook"),
        "dividend_yield": info.get("dividendYield"),
        "beta": info.get("beta"),
        "fifty_two_week_high": info.get("fiftyTwoWeekHigh"),
        "fifty_two_week_low": info.get("fiftyTwoWeekLow"),
        "returns": returns,
        "fetched_at": datetime.now(timezone.utc).isoformat(),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("tickers", nargs="+", help="Tickers to fetch")
    parser.add_argument("--cache", default="./market_data.json")
    parser.add_argument("--force", action="store_true", help="Ignore cache freshness")
    parser.add_argument("--base-currency", default="EUR", help="For info only; not used in fetch")
    args = parser.parse_args()

    cache_path = Path(args.cache)
    cache = load_cache(cache_path)

    results = {}
    for symbol in args.tickers:
        existing = cache.get(symbol)
        if existing and is_fresh(existing) and not args.force:
            results[symbol] = existing
            continue
        results[symbol] = fetch_one(symbol)
        time.sleep(0.5)  # be polite

    cache.update(results)
    save_cache(cache_path, cache)
    print(json.dumps(results, indent=2, default=str))


if __name__ == "__main__":
    main()

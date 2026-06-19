#!/usr/bin/env python3
"""
Compute holdings, performance, and behavioral metrics from a normalized
transactions ledger (parquet or csv following the canonical schema in
references/data_schema.md).

Usage:
    python compute_metrics.py <transactions.parquet> [--market-data market_data.json] [--base EUR]

Outputs a JSON document to stdout with:
- holdings: per-symbol position with FIFO cost basis, P&L
- portfolio: totals, allocations, TWR vs deposits
- behavior: trade frequency, holding periods, concentration, FOMO indicator
- style: scores for growth/value, momentum/contrarian, concentration, home bias

Designed to be deterministic and side-effect-free so the SKILL.md can call it
in a one-shot fashion.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from collections import defaultdict, deque
from datetime import datetime
from pathlib import Path

try:
    import pandas as pd
except ImportError:
    print(
        "pandas not installed. Install with: pip install --break-system-packages pandas pyarrow",
        file=sys.stderr,
    )
    sys.exit(2)


# ---------- IO ----------

def load_transactions(path: Path) -> pd.DataFrame:
    if path.suffix == ".parquet":
        df = pd.read_parquet(path)
    else:
        df = pd.read_csv(path)
    df["date"] = pd.to_datetime(df["date"], utc=True)
    df = df.sort_values("date").reset_index(drop=True)
    for col in ["quantity", "price", "fees", "total", "fx_rate", "total_base"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)
    return df


# ---------- FIFO cost basis ----------

def fifo_holdings(df: pd.DataFrame) -> tuple[dict, list[dict]]:
    """Walk transactions; return open positions and realized lots."""
    open_lots: dict[str, deque] = defaultdict(deque)
    realized: list[dict] = []
    dividends: dict[str, float] = defaultdict(float)

    for _, row in df.iterrows():
        sym = (row.get("symbol") or "").strip()
        action = (row.get("action") or "").upper()
        qty = float(row["quantity"])
        price = float(row["price"])
        fees = float(row.get("fees") or 0.0)
        date = row["date"]

        if action == "BUY" and sym:
            open_lots[sym].append({"date": date, "qty": qty, "price": price, "fees": fees})
        elif action == "SELL" and sym:
            remaining = abs(qty)
            cost = 0.0
            while remaining > 1e-9 and open_lots[sym]:
                lot = open_lots[sym][0]
                take = min(lot["qty"], remaining)
                cost += take * lot["price"]
                lot["qty"] -= take
                remaining -= take
                if lot["qty"] < 1e-9:
                    realized.append({
                        "symbol": sym,
                        "buy_date": lot["date"],
                        "sell_date": date,
                        "qty": take,
                        "buy_price": lot["price"],
                        "sell_price": price,
                        "pnl": (price - lot["price"]) * take - fees,
                        "holding_days": (date - lot["date"]).days,
                    })
                    open_lots[sym].popleft()
                else:
                    realized.append({
                        "symbol": sym,
                        "buy_date": lot["date"],
                        "sell_date": date,
                        "qty": take,
                        "buy_price": lot["price"],
                        "sell_price": price,
                        "pnl": (price - lot["price"]) * take,
                        "holding_days": (date - lot["date"]).days,
                    })
        elif action == "DIVIDEND" and sym:
            dividends[sym] += float(row.get("total") or 0.0)

    holdings = {}
    for sym, lots in open_lots.items():
        lots = [l for l in lots if l["qty"] > 1e-9]
        if not lots:
            continue
        qty = sum(l["qty"] for l in lots)
        cost = sum(l["qty"] * l["price"] for l in lots)
        first_buy = min(l["date"] for l in lots)
        holdings[sym] = {
            "quantity": qty,
            "avg_cost": cost / qty if qty else 0,
            "cost_basis": cost,
            "first_buy_date": first_buy.isoformat(),
            "total_dividends_received": dividends.get(sym, 0.0),
        }

    return holdings, realized


# ---------- Allocations ----------

def allocations(holdings: dict, market: dict) -> dict:
    total_value = 0.0
    by_sector = defaultdict(float)
    by_country = defaultdict(float)
    by_currency = defaultdict(float)
    by_asset_class = defaultdict(float)
    for sym, pos in holdings.items():
        md = market.get(sym, {})
        price = md.get("current_price") or pos["avg_cost"]
        value = pos["quantity"] * price
        pos["current_price"] = price
        pos["current_value"] = value
        pos["unrealized_pnl"] = value - pos["cost_basis"]
        pos["unrealized_pnl_pct"] = (value / pos["cost_basis"] - 1) if pos["cost_basis"] else 0
        pos["sector"] = md.get("sector") or "Unknown"
        pos["country"] = md.get("country") or "Unknown"
        pos["currency"] = md.get("currency") or "Unknown"
        pos["asset_class"] = md.get("asset_class") or "Equity"
        total_value += value
        by_sector[pos["sector"]] += value
        by_country[pos["country"]] += value
        by_currency[pos["currency"]] += value
        by_asset_class[pos["asset_class"]] += value

    for sym, pos in holdings.items():
        pos["weight"] = (pos["current_value"] / total_value) if total_value else 0

    def pct(d):
        return {k: (v / total_value if total_value else 0) for k, v in d.items()}

    return {
        "total_value": total_value,
        "by_sector": pct(by_sector),
        "by_country": pct(by_country),
        "by_currency": pct(by_currency),
        "by_asset_class": pct(by_asset_class),
    }


# ---------- Behavioral ----------

def behavior(df: pd.DataFrame, realized: list[dict]) -> dict:
    trades = df[df["action"].isin(["BUY", "SELL"])].copy()
    trades["month"] = trades["date"].dt.to_period("M")
    by_month = trades.groupby("month").size()
    holding_days = [r["holding_days"] for r in realized if r["holding_days"] is not None]
    return {
        "total_trades": len(trades),
        "trades_per_month_avg": float(by_month.mean()) if len(by_month) else 0,
        "trades_per_month_recent_3m": float(by_month.tail(3).mean()) if len(by_month) >= 3 else float(by_month.mean() if len(by_month) else 0),
        "median_holding_days": float(pd.Series(holding_days).median()) if holding_days else None,
        "short_term_holds_pct": (sum(1 for d in holding_days if d < 30) / len(holding_days)) if holding_days else 0,
        "long_term_holds_pct": (sum(1 for d in holding_days if d > 365) / len(holding_days)) if holding_days else 0,
        "closed_positions_count": len(realized),
        "total_realized_pnl": sum(r["pnl"] for r in realized),
    }


def concentration(holdings: dict) -> dict:
    weights = sorted([h["weight"] for h in holdings.values()], reverse=True)
    if not weights:
        return {"top1": 0, "top3": 0, "top5": 0, "effective_n": 0, "n_positions": 0}
    hhi = sum(w * w for w in weights)
    return {
        "top1": weights[0],
        "top3": sum(weights[:3]),
        "top5": sum(weights[:5]),
        "effective_n": (1 / hhi) if hhi else 0,
        "n_positions": len(weights),
    }


# ---------- Style ----------

def style_scores(holdings: dict, df: pd.DataFrame, base_country: str = "Europe") -> dict:
    # Concentration vs diversification
    conc = concentration(holdings)
    eff_n = conc["effective_n"]
    concentration_score = max(-1, min(1, (20 - eff_n) / 20))

    # Home bias
    region_map = {
        "United States": "North America", "Canada": "North America",
        "Germany": "Europe", "France": "Europe", "Netherlands": "Europe",
        "United Kingdom": "Europe", "Italy": "Europe", "Spain": "Europe",
        "Switzerland": "Europe", "Ireland": "Europe", "Sweden": "Europe",
        "Japan": "Japan", "China": "EM Asia", "Hong Kong": "EM Asia",
    }
    by_region = defaultdict(float)
    total = sum(h.get("current_value", 0) for h in holdings.values())
    for h in holdings.values():
        region = region_map.get(h.get("country", ""), "Other")
        by_region[region] += h.get("current_value", 0)
    home_weight = by_region.get("Europe" if base_country == "Europe" else "North America", 0) / total if total else 0
    home_bias_score = max(-1, min(1, (home_weight - 0.30) / 0.30))

    # Growth vs value (rough — ETFs default to 0)
    growth_scores = []
    for sym, h in holdings.items():
        w = h.get("weight", 0)
        if h.get("asset_class") == "ETF":
            growth_scores.append((0, w))
        else:
            pe = h.get("trailing_pe")
            if pe and pe > 0:
                value_score = max(-1, min(1, (20 - pe) / 20))
                growth_scores.append((-value_score, w))
    if growth_scores:
        gv = sum(s * w for s, w in growth_scores) / max(sum(w for _, w in growth_scores), 1e-9)
    else:
        gv = 0.0

    # Momentum: did buys cluster after run-ups? Without daily history we can only proxy via
    # the dispersion of buy dates vs subsequent sells — leave as a placeholder of 0 unless
    # market history is available.
    momentum_score = 0.0

    label_parts = []
    if concentration_score > 0.4:
        label_parts.append("concentrated")
    elif concentration_score < -0.3:
        label_parts.append("diversified")
    if gv > 0.2:
        label_parts.append("growth-leaning")
    elif gv < -0.2:
        label_parts.append("value-leaning")
    if home_bias_score > 0.3:
        label_parts.append("with home bias toward Europe")
    elif home_bias_score < -0.3:
        label_parts.append("with US/global tilt")

    label = " ".join(label_parts) if label_parts else "balanced and broadly diversified"

    return {
        "growth_vs_value": gv,
        "momentum_vs_contrarian": momentum_score,
        "concentration": concentration_score,
        "home_bias": home_bias_score,
        "label": label.strip(),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("transactions", help="Path to transactions.parquet or .csv")
    parser.add_argument("--market-data", default=None, help="Optional market data JSON from fetch_market_data.py")
    parser.add_argument("--base", default="EUR", help="Base reporting currency")
    args = parser.parse_args()

    df = load_transactions(Path(args.transactions))
    market = json.loads(Path(args.market_data).read_text()) if args.market_data and Path(args.market_data).exists() else {}

    holdings, realized = fifo_holdings(df)
    alloc = allocations(holdings, market)
    behav = behavior(df, realized)
    conc = concentration(holdings)
    style = style_scores(holdings, df)

    out = {
        "as_of": datetime.utcnow().isoformat() + "Z",
        "base_currency": args.base,
        "holdings": holdings,
        "portfolio": alloc,
        "concentration": conc,
        "behavior": behav,
        "style": style,
        "realized_lots_count": len(realized),
    }
    print(json.dumps(out, indent=2, default=str))


if __name__ == "__main__":
    main()

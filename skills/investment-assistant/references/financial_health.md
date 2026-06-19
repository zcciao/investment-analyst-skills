# Financial Health Analysis

This is an **optional** lens. Activate when the user provides — or you ask them for — their monthly net income, emergency-fund status, and goal. If they decline to share, skip this section gracefully.

## What to ask

Use `AskUserQuestion` with these (one shot, multi-question form):

1. **Monthly net income** — buckets: <€3K, €3–5K, €5–8K, >€8K (or user-supplied). Net of tax.
2. **Emergency fund** — fully funded (3+ months expenses), partial, or none.
3. **Investment goal** — long-term (10+ yrs), medium-term (3–10 yrs), active/learning, undefined.
4. (Optional) **High-rate debt** — any consumer debt >6% APR?

Don't ask for total net worth or assets unless the user volunteers — over-broad questions reduce response rates.

## What to compute

### Savings rate to this portfolio

```
avg_monthly_deposit = total_deposits_eur / months_covered
savings_rate = avg_monthly_deposit / monthly_net_income
```

If the user gives a range (e.g. €5–8K), compute the range of savings rates.

### Thresholds (traffic light)

| Savings rate | Light | Read |
|---|---|---|
| <5% | 🔴 | Likely insufficient for long-term goals; income lever or expense cut needed |
| 5–10% | 🟡 | Below most personal-finance recommendations; OK if other priorities (debt, mortgage) |
| 10–20% | 🟢 | Solid — within Ramit Sethi's recommendation and Maggiulli's "wealth-building zone" |
| 20–35% | 🟢🟢 | Strong — FIRE-trajectory territory |
| >35% | ⚠️ | Sustainable? Check that lifestyle isn't being sacrificed to over-invest |

### Emergency fund check

- Fully funded separate from investments: 🟢
- Partial: 🟡 — note that investments may need to be sold at bad times
- None: 🔴 — building emergency fund should precede further investing

### Cash drag

```
deposit_to_buy_lag_days = average days between DEPOSIT and next BUY
```

- 0–3 days: 🟢
- 4–14 days: 🟡
- 15+ days: 🔴 — opportunity cost / behavioral hesitation

### High-rate debt (if disclosed)

If the user has consumer debt >6% APR, the framing changes entirely: paying down debt is a guaranteed return at that rate; investing is not. Recommend a debt-first approach for any high-rate debt, without preaching.

## Output format

```
## Financial Health Scorecard

Based on your reported €X/mo net income, <emergency fund status>, and <goal>:

- **Avg monthly deposit:** €X (savings rate: X%)
- **Emergency fund:** <status> <light>
- **Cash drag:** <metric> <light>
- **Debt:** <if disclosed>

| Metric | Status |
|---|---|
| Savings rate (X%) | <light> <one-line read> |
| Emergency fund | <light> <one-line read> |
| Cash drag | <light> <one-line read> |
| Career/income leverage | ⚪ <one-line read> |
```

## Hard rules

- Never recommend specific products or actions. Frame as observations.
- Don't moralize. A user spending 40% on fixed costs has reasons.
- If the user declines to share income, skip this entire section. Don't speculate.
- The strongest lever for most €5–8K/mo earners is salary negotiation, not allocation tweaks. Mention this when relevant.

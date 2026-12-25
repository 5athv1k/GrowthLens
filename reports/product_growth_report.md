# Phase 7: Product Growth & Conversion Funnel Report

**Dataset:** `bigquery-public-data.ga4_obfuscated_sample_ecommerce` (2020-11-01 to 2021-01-31, 92 days)  
**Scope:** Strictly independent from the Cookie Cats A/B testing dataset. All findings below are **observational** unless explicitly marked as hypotheses for future randomized experiments.  
**Reproducibility:** `scripts/run_product_growth.py` | Data outputs: `data/processed/funnel_metrics.csv`, `data/processed/channel_performance.csv`

---

## Executive Summary

Across **4,295,584** GA4 events, **270,154** distinct `user_pseudo_id` users, and **360,129** sessions, the Google Merchandise Store recorded **5,692 `purchase` events** (**4,452** distinct non-null `transaction_id`, **4,419** distinct purchasers) totaling **$362,165.00** in `purchase_revenue_in_usd` (**$63.63** average per purchase event).

Key takeaways:
1. **Top-of-funnel discovery and cart-to-checkout are the largest quantitative drop-offs:** Only **22.67%** of users reach `view_item`, **20.47%** of viewers add to cart sequentially, **40.15%** of cart adders start checkout sequentially, and **56.73%** of checkout starters complete purchase sequentially (**1.06%** strict sequential user CVR vs **1.64%** any-order user CVR).
2. **No statistically significant device conversion gap exists:** Contrary to common e-commerce assumptions, mobile user conversion (`1.68%` any CVR) slightly edges desktop (`1.60%`) and tablet (`1.63%`), with chi-square **χ² = 2.32, p = 0.313** (user-level) and **χ² = 3.99, p = 0.136** (session-level).
3. **Returning sessions drive disproportionate revenue:** Returning sessions (`ga_session_number >= 2`, 27.5% of sessions) convert at **3.10%** (`any CVR`, **4.55×** higher than new sessions at **0.68%**, χ² = 3,164.23, p < 0.001) and generate **$240,497 (66.4% of total revenue)**.
4. **Strong weekday & holiday seasonality:** Peak daily revenue occurred on **Cyber Monday (2020-11-30: $11,990)**. December peaked at **$160,555** before dropping **64.3%** to **$57,350** in January 2021. Weekday revenue averages **$3,822–$4,918/day** vs weekends (**$2,955 Sat / $1,929 Sun**).
5. **Conservative-to-optimistic checkout sizing:** Each +2 pp to +8 pp lift in sequential checkout completion (from 56.73%) corresponds to **+$6,406 (+1.8%)** to **+$25,624 (+7.1%)** in illustrative 92-day revenue — an observational sizing estimate requiring A/B testing to validate causality.

---

## 1. Data & Purchase Reconciliation

| Metric | Value | Notes |
|---|---:|---|
| Total GA4 events | 4,295,584 | 92 daily tables (`20201101`–`20210131`) |
| Distinct `user_pseudo_id` | 270,154 | Pseudonymous browser/device identifiers |
| Distinct sessions | 360,129 | `user_pseudo_id \|\| '_' \|\| ga_session_id` |
| Total `purchase` events | 5,692 | Used for revenue totals to match raw GA4 export |
| Distinct non-null `transaction_id` | 4,452 | 906 purchase events have null/`(not set)` `transaction_id` |
| Distinct purchasers | 4,419 | Users with ≥1 `purchase` event |
| Total `purchase_revenue_in_usd` | $362,165.00 | 450 purchase events have null or `<= 0` revenue |
| Average revenue per purchase event | $63.63 | `$362,165 / 5,692` |

> **Data quality note:** The GA4 public sample is obfuscated. Unattributed/deleted traffic sources and missing `transaction_id` / zero-revenue purchase events are documented transparently rather than silently dropped.

---

## 2. Sequential Conversion Funnel (User-Level vs Session-Level)

Strict chronological ordering requires each subsequent funnel timestamp to occur at or after the prior completed step (`view_item → add_to_cart → begin_checkout → purchase`). Both strict sequential and unordered (`any`) counts are reported below.

| Stage | User-Level (Seq) | % of Visits | Step CVR | Session-Level (Seq) | % of Visits | Step CVR |
|---|---:|---:|---:|---:|---:|---:|
| Visit (any event) | 270,154 | 100.00% | — | 360,129 | 100.00% | — |
| `view_item` | 61,252 | 22.67% | 22.67% | 77,020 | 21.39% | 21.39% |
| `add_to_cart` (seq) | 12,538 | 4.64% | 20.47% | 15,167 | 4.21% | 19.69% |
| `begin_checkout` (seq) | 5,034 | 1.86% | 40.15% | 5,416 | 1.50% | 35.71% |
| `purchase` (seq) | 2,856 | 1.06% | 56.73% | 2,834 | 0.79% | 52.33% |
| **Unordered (`*_any`) comparison** | | | | | | |
| `add_to_cart` (any) | 12,545 | 4.64% | — | 15,188 | 4.22% | — |
| `begin_checkout` (any) | 9,715 | 3.60% | — | 11,106 | 3.08% | — |
| `purchase` (any) | 4,419 | 1.64% | — | 4,848 | 1.35% | — |

**Bottlenecks:**
- **Cart abandonment (sequential):** **77.22%** (user-level) | **81.31%** (session-level)
- **Checkout abandonment (sequential):** **43.27%** (user-level) | **47.67%** (session-level)
- **Why `seq` < `any`:** Many users proceed directly to `begin_checkout` or `purchase` from a cart persisted across sessions/window boundaries without repeating `view_item` first, or experience event ordering/instrumentation gaps in the sample export.

![Overall Conversion Funnel](charts/growth_funnel_overall.png)

---

## 3. Funnel Breakdowns & Statistical Tests

### 3.1 Device Category (User-Level)

| Device | Users | View Rate | View→Cart (seq) | Cart→Chk (seq) | Chk→Pur (seq) | Any CVR | Revenue (USD) | Rev/User |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Desktop | 156,905 | 22.75% | 20.34% | 40.08% | 56.01% | 1.60% | $207,444 | $1.32 |
| Mobile | 107,175 | 22.54% | 20.72% | 40.30% | 57.58% | 1.68% | $147,204 | $1.37 |
| Tablet | 6,074 | 22.97% | 19.35% | 39.26% | 60.38% | 1.63% | $7,517 | $1.24 |

- **Chi-square (user-level):** χ² = **2.32**, dof = 2, **p = 0.3132** (not statistically significant).
- **Chi-square (session-level):** χ² = **3.99**, dof = 2, **p = 0.1361** (not statistically significant).

![Device Category Funnel](charts/growth_funnel_by_device.png)

### 3.2 Acquisition Channel (First-Touch User-Level)

| Channel Group | Users | View→Cart (seq) | Chk→Pur (seq) | Any CVR | Revenue (USD) | Rev/User | AOV |
|---|---:|---:|---:|---:|---:|---:|---:|
| Organic Search | 101,742 | 19.78% | 56.85% | 1.53% | $123,773 | $1.22 | $62.23 |
| Direct | 64,109 | 21.34% | 55.75% | 1.58% | $83,743 | $1.31 | $63.15 |
| Referral | 40,020 | 20.45% | 57.38% | 1.86% | $62,070 | $1.55 | $64.93 |
| Other / Unclassified | 47,101 | 20.66% | 54.65% | 1.44% | $52,248 | $1.11 | $62.05 |
| Unattributed / Deleted | 2,900 | 24.66% | 70.00% | 7.21% | $22,010 | $7.59 | $70.32 |
| Paid Search (CPC) | 14,282 | 19.15% | 57.87% | 1.53% | $18,321 | $1.28 | $68.88 |

- **Chi-square (channel vs purchase):** χ² = **592.08**, dof = 5, **p = 1.04e-125**. Much of the variance comes from `Unattributed / Deleted` (privacy/obfuscation artifact where attribution was stripped on certain returning/logged-in sessions) and strong `Referral` conversion (`1.86%` vs `1.53%` Organic/Paid).

![Channel Performance](charts/growth_channel_performance.png)

### 3.3 New vs Returning Sessions (`ga_session_number`)

| Session Type | Sessions | View Rate | View→Cart (seq) | Cart→Chk (seq) | Chk→Pur (seq) | Seq CVR | Any CVR | Revenue (USD) | AOV |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| New (session #1) | 261,238 | 19.97% | 16.96% | 30.15% | 41.66% | 0.43% | 0.68% | $121,668 | $59.70 |
| Returning (session #2+) | 98,891 | 25.13% | 25.44% | 43.49% | 62.68% | 1.74% | 3.10% | $240,497 | $65.82 |

- **Chi-square (new vs returning):** χ² = **3,164.23**, dof = 1, **p < 1e-300**.
- *Interpretation:* Returning sessions reflect self-selected repeat intent (selection effect, not proof of causality). Retargeting, cart recovery, and browse-abandonment flows are strong hypotheses to test.

---

## 4. Product & Category Performance

Top 5 categories by item-level purchase revenue (`UNNEST(items)` on `purchase` events):
1. **Apparel:** **$171,727** (5,447 units, 4,984 item rows)
2. **New:** **$25,813** (2,132 units)
3. **Bags:** **$23,860** (1,053 units)
4. **Campus Collection:** **$20,061** (2,184 units)
5. **Accessories:** **$17,815** (2,006 units)

Top 5 individual items by revenue:
1. **Google Zip Hoodie F/C** (Apparel): **$13,692** (271 units)
2. **Google Men's Tech Fleece Grey** (Apparel): **$9,965** (134 units)
3. **Google Badge Heavyweight Pullover Black** (Apparel): **$9,573** (198 units)
4. **Super G Unisex Joggers** (Shop by Brand): **$8,947** (289 units)
5. **Google Crewneck Sweatshirt Green** (Apparel): **$8,118** (178 units)

---

## 5. Temporal Trends & Journey Duration

- **Monthly totals:** Nov 2020 (**$144,260**, 2,054 purchases), Dec 2020 (**$160,555**, 2,434 purchases), Jan 2021 (**$57,350**, 1,204 purchases — post-holiday drop of **-64.3%** vs Dec).
- **Peak days:** `2020-11-30` Cyber Monday (**$11,990**, 141 purchases), `2020-12-16` (**$11,509**, 143 purchases), `2020-12-09` (**$10,863**, 150 purchases).
- **Day-of-week profile:** Wednesday leads (**$4,918/day** avg), followed by Tuesday (**$4,767**), Monday (**$4,759**), Friday (**$4,560**), Thursday (**$3,822**). Weekends dip sharply: Saturday (**$2,955**), Sunday (**$1,929**).

![Temporal Trends](charts/growth_temporal_trends.png)

- **Time to purchase (`view_item → purchase`):**
  - **User-level (n = 4,380):** Median **0.65 hours** (~39 min), P25 **0.21 hrs**, P75 **47.70 hrs**, P90 **338.96 hrs** (14.1 days).
  - **Same-session (n = 4,673):** Median **12.79 min**, P25 **7.14 min**, P75 **23.57 min**, P90 **38.93 min**.

![Journey Duration](charts/growth_journey_duration.png)

---

## 6. Illustrative Growth Scenario Sizing

Baseline: **5,034** sequential user-level checkout starters, **56.73%** sequential checkout completion, **$63.63** AOV per purchase event, **$362,165** 92-day revenue.

| Scenario | Assumed Checkout CVR Lift | Est. Incremental Purchases | Est. Incremental Revenue (92d) | % of Baseline Revenue |
|---|---:|---:|---:|---:|
| Conservative | +2.0 pp (→ 58.73%) | +100.7 | +$6,406 | +1.77% |
| Moderate | +5.0 pp (→ 61.73%) | +251.7 | +$16,015 | +4.42% |
| Optimistic | +8.0 pp (→ 64.73%) | +402.7 | +$25,624 | +7.08% |

> **Caveat:** These scenarios are linear back-of-the-envelope sizing estimates holding traffic, AOV, and upstream rates constant. They are **not** causal forecasts and must be validated via randomized A/B experiments (e.g., checkout simplification, express payment options, shipping transparency).

![Growth Scenarios](charts/growth_growth_scenarios.png)

---

## 7. Limitations & Recommended Next Hypotheses

- **Observational data:** Funnel correlations (e.g., returning users, referral channel) cannot establish causality.
- **No margin/COGS or ad spend:** Revenue is gross `purchase_revenue_in_usd`; ROI/ROAS cannot be computed for Paid Search.
- **Obfuscation & cookie fragmentation:** `user_pseudo_id` resets across devices/browsers, and `(data deleted)` traffic sources skew unattributed CVR.
- **Test-worthy hypotheses:** (1) Cart/checkout abandonment email/retargeting within the 48-hour P75 user window, (2) Guest/express checkout simplification targeting the 43–48% checkout drop-off, (3) Product-detail merchandising for high-margin Apparel items.

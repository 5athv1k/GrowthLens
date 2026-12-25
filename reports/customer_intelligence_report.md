# Phase 8: Customer Intelligence, Cohort & Retention Report

**Dataset:** `bigquery-public-data.ga4_obfuscated_sample_ecommerce` (2020-11-01 to 2021-01-31, 92 days)  
**Scope:** Strictly independent from the Cookie Cats A/B testing dataset. Snapshot date for Recency = `2021-02-01` (1 day after observation window end).  
**Reproducibility:** `scripts/run_customer_intelligence.py` | Data outputs: `data/processed/cohort_metrics.csv`, `data/processed/customer_summary.csv`, `data/processed/rfm_segments.csv`

---

## Executive Summary

Across **270,154** distinct pseudonymous users (`user_pseudo_id`), customer engagement and revenue are heavily concentrated:
1. **Steep early retention decay:** **82.47%** of users (**222,790**) record only a single session in the 92-day window. Uncensored weekly cohort retention averages **4.80% at W1** and **1.23% at W4**. Monthly M1 retention drops from **5.86%** (Nov 2020 cohort) to **2.53%** (Dec 2020 cohort, reflecting post-holiday drop-off).
2. **Low repeat purchase rate:** Among **4,419** purchasers, **775 (17.54%)** log ≥2 `purchase` events (**502** with ≥2 distinct `transaction_id`). Many repeat events occur same-day (**938 of 1,273** consecutive intervals ≤1 day); excluding same-day gaps, median inter-purchase time is **11.74 days** (n = 335 intervals).
3. **Strong Pareto revenue concentration:** Among purchasers, the **top 1% generate 9.97%**, **top 5% generate 26.90%**, **top 10% generate 39.45%**, and **top 20% generate 56.53%** of total revenue (purchaser Gini = **0.5349**).
4. **High-value RFM segment clarity:** Separating the **265,735 non-purchasing visitors (98.36%)** from **4,419 purchasers (1.64%)** reveals **248 Champions / High-Value** users (**0.09%** of all users) generating **$59,987 (16.56% of total revenue)**, while **1,864 At-Risk Purchasers** represent **$141,050 (38.95% of revenue)** whose last activity occurred >50 days prior (largely holiday buyers).

---

## 1. Cohort Retention Analysis (First-Observed-Activity)

> **Censoring note:** Cohorts are defined by each user's *first observed event date* inside the 92-day window (`2020-11-01` to `2021-01-31`). Users acquired before November 2020 appear as November cohorts. Late cohorts (especially Jan 2021) are **right-censored** and cannot be observed for future weeks/months.

### 1.1 Monthly Cohort Retention Matrix

| Cohort Month | Cohort Size | M0 | M1 | M2 | Notes |
|---|---:|---:|---:|---:|---|
| 2020-11 | 79,421 | 100.00% | 5.86% (4,651) | 1.52% (1,204) | Complete 3-month observation |
| 2020-12 | 99,664 | 100.00% | 2.53% (2,517) | — (censored) | Holiday peak inflow; post-holiday M1 drop |
| 2021-01 | 91,069 | 100.00% | — (censored) | — (censored) | Observed in M0 only |

![Monthly Cohort Retention](charts/growth_cohort_retention_monthly.png)

### 1.2 Weekly Cohort Retention Matrix

Across all complete (non-censored) cohort weeks, average **W1 retention is 4.80%** and average **W4 retention is 1.23%**.

![Weekly Cohort Retention](charts/growth_cohort_retention_weekly.png)

### 1.3 W1 Retention by First-Touch Acquisition Channel (Eligible Cohorts ≤ 2020-12-14)

| Channel Group | Eligible Cohort Size | W1 Active Users | W1 Retention Rate |
|---|---:|---:|---:|
| Unattributed / Deleted | 2,253 | 351 | 15.58% *(artifact warning)* |
| Referral | 22,799 | 1,223 | 5.36% |
| Direct | 35,899 | 1,755 | 4.89% |
| Organic Search | 56,631 | 2,685 | 4.74% |
| Paid Search (CPC) | 8,003 | 361 | 4.51% |
| Other / Unclassified | 26,043 | 1,137 | 4.37% |

Excluding `Unattributed / Deleted` (which is likely enriched for privacy-stripped returning sessions), **Referral (5.36%)** and **Direct (4.89%)** retain best at W1, slightly ahead of **Organic Search (4.74%)** and **Paid Search CPC (4.51%)**.

![Retention by Channel](charts/growth_retention_by_channel.png)

---

## 2. Repeat Purchase & Inactivity Patterns

### 2.1 Purchase Event Frequency (n = 4,419 purchasers)

| Purchase Events in Window | Purchasers | % of Purchasers |
|---|---:|---:|
| 1 | 3,644 | 82.46% |
| 2 | 557 | 12.60% |
| 3 | 121 | 2.74% |
| 4+ | 97 | 2.20% |

- **Repeat purchaser rate (≥2 `purchase` events):** **17.54%** (775 users).
- **Repeat purchaser rate (≥2 distinct non-null `transaction_id`):** **11.36%** (502 users).
- **Inter-purchase time:** Of **1,273** consecutive purchase gaps, **938** occur within ≤1 day (median all-gap **0.005 days**, reflecting potential multi-order splits or duplicate/re-fired purchase events in the obfuscated stream). Among the **335 gaps >1 day**, median inter-purchase time is **11.74 days** (mean **16.68 days**, P75 **23.20 days**).

![Repeat Purchase Behavior](charts/growth_repeat_purchase.png)

### 2.2 User Engagement & Inactivity (Snapshot: 2021-02-01)

- **Single-session users:** **222,790** (**82.47%** of all users).
- **Inactive >30 days:** **177,329** (**65.64%** of all users).
- **Inactive >60 days:** **80,897** (**29.94%** of all users).

---

## 3. RFM Segmentation & Revenue Concentration

Transparent, rule-based thresholds (evaluated as of `2021-02-01`, separating zero-purchase visitors from purchasers):
- **Champions / High-Value:** `purchase_events >= 3` OR (`purchase_events >= 2` AND `monetary >= $150` AND `recency <= 30d`)
- **Loyal Repeat Purchasers:** `purchase_events >= 2` AND `recency <= 60d` (not Champion)
- **Recent Purchasers:** `purchase_events == 1` AND `recency <= 21d`
- **Occasional Purchasers:** `purchase_events == 1` AND `22d <= recency <= 50d`
- **At-Risk Purchasers:** Remaining purchasers (predominantly `recency > 50d` holiday buyers)
- **Engaged Non-Purchasers:** `0 purchases`, (`sessions >= 2` OR `total_events >= 10`)
- **Inactive / One-Time Browsers:** `0 purchases`, `sessions == 1` AND `total_events < 10`

| RFM Segment | Users | % of Users | Purchasers | Total Revenue (USD) | % of Revenue | Avg Recency (d) | Avg Freq | Avg Monetary | Avg Sessions |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| At-Risk Purchasers | 1,864 | 0.69% | 1,864 | $141,050 | 38.95% | 66.3 | 1.12 | $75.67 | 2.89 |
| Occasional Purchasers | 1,049 | 0.39% | 1,049 | $71,730 | 19.81% | 39.8 | 1.00 | $68.38 | 3.67 |
| Champions / High-Value | 248 | 0.09% | 248 | $59,987 | 16.56% | 39.6 | 4.01 | $241.88 | 5.85 |
| Recent Purchasers | 955 | 0.35% | 955 | $52,545 | 14.51% | 9.8 | 1.00 | $55.02 | 3.70 |
| Loyal Repeat Purchasers | 303 | 0.11% | 303 | $36,853 | 10.18% | 34.1 | 2.00 | $121.63 | 5.07 |
| Engaged Non-Purchasers | 87,338 | 32.33% | 0 | $0 | 0.00% | 47.1 | 0.00 | $0.00 | 1.90 |
| Inactive / One-Time Browsers | 178,397 | 66.04% | 0 | $0 | 0.00% | 43.7 | 0.00 | $0.00 | 1.00 |

### Revenue Concentration (Pareto Among Purchasers, n = 4,419)
- **Top 1% of purchasers:** **9.97%** of revenue
- **Top 5% of purchasers:** **26.90%** of revenue
- **Top 10% of purchasers:** **39.45%** of revenue
- **Top 20% of purchasers:** **56.53%** of revenue
- **Purchaser Gini coefficient:** **0.5349**

![RFM Segments and Pareto Curve](charts/growth_rfm_segments.png)

---

## 4. Analytical Limitations & Strategic Implications

1. **92-day observation window:** Insufficient for true annual LTV or long-cycle apparel replenishment modeling.
2. **Pseudonymous `user_pseudo_id`:** Cross-device browsing and cookie clearing artificially inflate "new" users and depress observed retention/repeat purchase rates.
3. **Holiday distortion:** Nov–Dec holiday buyers naturally inflate the `At-Risk Purchasers` segment (66.3 days average recency as of Feb 1) without necessarily reflecting permanent churn.
4. **Actionable hypotheses for testing:**
   - **Win-back campaign for At-Risk holiday buyers (1,864 users, $141k historical revenue):** Test seasonal/clearance offers vs control.
   - **Second-purchase nudge within 12–23 days** (aligning with the median 11.74d and P75 23.20d inter-purchase window for >1d repeat buyers).
   - **Convert Engaged Non-Purchasers (87,338 users, avg 30 events):** Target with browse-abandonment email or dynamic product recs rather than broad acquisition spend.

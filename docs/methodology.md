# GrowthLens — Analytical Methodology

This document records the end-to-end analytical methodology, statistical rigor standards, and evidence classification framework applied across GrowthLens.

---

## 1. Guiding Principles

1. **Zero Fabrication:** Every metric, chart, table, and recommendation derives strictly from real acquired datasets (`bigquery-public-data.ga4_obfuscated_sample_ecommerce` and Cookie Cats `cookie_cats.csv`).
2. **Strict Dataset Independence:** GA4 e-commerce (Google Merchandise Store, web commerce) and Cookie Cats (Tactile Entertainment, mobile gaming) are never joined, blended, or cross-filtered.
3. **Observational vs. Causal Separation:**
   - **GA4 E-commerce:** Observational behavioral data — supports **descriptive** and **correlational** findings only. Causal language is avoided unless framed as a hypothesis for a future randomized experiment.
   - **Cookie Cats A/B Test:** Randomized controlled trial — supports **causal inference** within the game context, tempered by the detected Sample Ratio Mismatch (SRM) diagnostic warning.
4. **Reproducibility:** All transformations, statistical tests, and exports are scripted and deterministic (`seed = 42` for bootstrap resampling).

---

## 2. Data Engineering & Quality Framework

1. **Acquisition & Checksum Integrity:**
   - GA4 acquired read-only from BigQuery Sandbox (`radiant-octane-471913-t2`, no paid billing) in 3 monthly Snappy Parquet files preserving nested Arrow schemas (`event_params`, `items`, `device`, `geo`, `traffic_source`, `ecommerce`). Total: **4,295,584 rows** across **92 daily tables** (`2020-11-01`–`2021-01-31`, 353.96 MB).
   - Cookie Cats acquired via direct HTTPS and verified against SHA-256 `5ab54d761fbddcd50de7b88e4eaf7837cba4569474f50c043a4d17ee342c46bd` (**90,189 rows**).
2. **Analytics Engineering (DuckDB + dbt Core):**
   - Layered medallion/dimensional modeling: `staging` → `intermediate` → `marts` (`dim_*`, `fct_*`, `mart_*`).
   - Automated dbt tests (`unique`, `not_null`, `accepted_values`, `relationships`, and singular reconciliation tests).
   - SQL style and syntax verified via **SQLFluff** (`duckdb` dialect).
3. **Cross-Layer Reconciliation:**
   - Key totals (events, users, sessions, purchase events, distinct transactions, revenue, funnel stages, Cookie Cats counts/rates) are cross-checked independently in pytest (`tests/test_reconciliation.py`, `tests/test_statistics.py`).

---

## 3. Product Growth & Conversion Funnel Methodology (Phase 7)

- **Session Key:** `user_pseudo_id || '_' || ga_session_id` (unique across pseudonymous users).
- **Strict Sequential Funnel:** Requires chronological timestamp progression `view_item ≤ add_to_cart ≤ begin_checkout ≤ purchase` within the same user (user-level) or session (session-level).
- **Unordered (`any_order`) Comparison:** Reported alongside sequential counts to expose cross-session cart persistence and event instrumentation gaps (e.g., `1.06%` sequential vs. `1.64%` any-order user CVR).
- **Hypothesis Testing for Segments:** Pearson chi-square tests of independence (`scipy.stats.chi2_contingency`) across device categories (`p = 0.313` user-level, `p = 0.136` session-level), acquisition channels (`p = 1.04e-125`), and new vs. returning sessions (`p < 1e-300`).
- **Scenario Sizing:** Transparent linear back-of-the-envelope sensitivity model holding traffic, upstream conversion, and AOV (`$63.63`) constant across +2 pp (Conservative), +5 pp (Moderate), and +8 pp (Optimistic) checkout completion lifts.

---

## 4. Customer Intelligence, Cohorts & RFM Methodology (Phase 8)

- **Cohort Definition:** First-observed-activity date inside the 92-day window (`2020-11-01`–`2021-01-31`).
- **Censoring Handling:** Cohorts lacking full observation for future weekly (`W+k`) or monthly (`M+k`) offsets are explicitly flagged and excluded from average retention calculations (e.g., Jan 2021 is M0-only; Dec 2020 M2 is censored).
- **RFM Segmentation:** Evaluated as of snapshot date `2021-02-01` using transparent rule-based thresholds that strictly separate **purchasers (`4,419`, 1.64%)** from **non-purchasing visitors (`265,735`, 98.36%)**:
  - *Champions / High-Value:* `purchase_events ≥ 3` OR (`purchase_events ≥ 2` AND `monetary ≥ $150` AND `recency ≤ 30d`)
  - *Loyal Repeat Purchasers:* `purchase_events ≥ 2` AND `recency ≤ 60d` (excluding Champions)
  - *Recent Purchasers:* `purchase_events = 1` AND `recency ≤ 21d`
  - *Occasional Purchasers:* `purchase_events = 1` AND `22d ≤ recency ≤ 50d`
  - *At-Risk Purchasers:* Remaining purchasers (predominantly `recency > 50d`)
  - *Engaged Non-Purchasers:* `0 purchases` AND (`sessions ≥ 2` OR `total_events ≥ 10`)
  - *Inactive / One-Time Browsers:* `0 purchases` AND `sessions = 1` AND `total_events < 10`
- **Revenue Concentration:** Lorenz/Pareto share percentiles (top 1%, 5%, 10%, 20% of purchasers) and Gini coefficient computed across the 4,419 purchasers (`Gini = 0.5349`).

---

## 5. Statistical A/B Testing Methodology (Phase 9 — Cookie Cats)

- **Estimand:** Intent-to-Treat (ITT) comparing assigned groups (`gate_30` control vs. `gate_40` treatment) at randomization unit `userid`.
- **Primary Outcome:** `retention_7` (two-sided α = 0.05). Secondary outcomes: `retention_1` and `sum_gamerounds`.
- **Diagnostic Gate — Sample Ratio Mismatch (SRM):** Chi-square goodness-of-fit test against expected 50/50 split (`χ² = 6.9024, p = 0.0086` — WARNING flagged).
- **Inference Suite:**
  - Binary outcomes (`retention_7`, `retention_1`): Two-proportion z-test, Wald & Wilson 95% CIs, Cohen's *h*.
  - Continuous/skewed outcome (`sum_gamerounds`): Welch's t-test (raw and `log1p`), Mann-Whitney U test (rank-biserial *r*), Cohen's *d*.
  - Non-parametric confirmation: Bootstrap resampling (**10,000 iterations**, `seed = 42`).
  - Multiple-comparison control: **Bonferroni** and **Holm-Bonferroni** across the 3 confirmatory ITT tests.
  - Sensitivity cohorts: (1) ITT full, (2) excluding extreme outlier `userid = 6390605` (49,854 rounds), (3) excluding 0-round players (n = 3,994), (4) trimmed top 1% (≤ 493 rounds).
  - Power & Planning: Achieved statistical power, 80%-power MDE, and per-arm sample size planning table.

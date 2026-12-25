# GrowthLens — Phase 4 Data Profiling, Cleaning & Validation Report

**Date:** 2026-12-25  
**Scope:** Comprehensive profiling, cleaning, Pandera schema validation, Excel EDA workbook, and exploratory notebook for **both** real-world datasets (kept strictly independent):
1. **GA4 E-commerce Sample** (`bigquery-public-data.ga4_obfuscated_sample_ecommerce`, `2020-11-01` to `2021-01-31`, 92 daily tables)
2. **Cookie Cats A/B Test** (`data/raw/experiments/cookie_cats.csv`, Tactile Entertainment)

---

## 1. Executive Summary

| Dataset | Raw Path | Total Rows | Entities / Grain | Nulls (Core Keys) | Exact Duplicates | Pandera Validation |
|---|---|---:|---|---|---:|---|
| **GA4 E-commerce (Raw)** | `data/raw/ga4/ga4_events_*.parquet` | **4,295,584** | 270,154 `user_pseudo_id` / 360,129 sessions / 17 events | 0 | 0 | Verified |
| **GA4 E-commerce (Cleaned Parquet)** | `data/parquet/cleaned_ga4_events.parquet` | **4,295,584** | Flattened 36 columns (Snappy Parquet) | 0 (`ga_session_id` incl.) | 0 | Verified |
| **GA4 Core Funnel Extract (CSV)** | `data/processed/cleaned_events.csv` | **522,681** | 6 conversion funnel event types (75.13 MB) | 0 | 0 | **PASS** |
| **Cookie Cats A/B Test (Raw)** | `data/raw/experiments/cookie_cats.csv` | **90,189** | 90,189 unique `userid` (5 columns) | 0 | 0 | **PASS** |

---

## 2. GA4 E-commerce Profiling Findings

### 2.1 Scale, Coverage & Integrity
- **Date coverage:** 92 consecutive daily tables (`2020-11-01` to `2021-01-31`), zero missing dates.
- **Volume:** **4,295,584** events | **270,154** distinct `user_pseudo_id` | **360,129** distinct `(user_pseudo_id, ga_session_id)` pairs (**0** null `ga_session_id` values!).
- **Duplicate check:** **0** exact duplicates on `(user_pseudo_id, event_timestamp, event_name, event_bundle_sequence_id)`.
- **Platform:** 100% `WEB` (no iOS/Android app streams).
- **Authenticated `user_id`:** 100% null (4,295,584 / 4,295,584) — all user analytics rely on pseudonymous `user_pseudo_id`.

### 2.2 Monthly Seasonality
| Month | Events | Users | Sessions | Purchases | Revenue (USD) |
|---|---:|---:|---:|---:|---:|
| **2020-11** | 1,472,712 | 79,421 | 105,650 | 2,054 | **$144,260.00** |
| **2020-12** | 1,612,725 | 104,315 | 141,622 | 2,434 | **$160,555.00** |
| **2021-01** | 1,210,147 | 94,790 | 112,857 | 1,204 | **$57,350.00** |
| **Total / Unique** | **4,295,584** | **270,154** | **360,129** | **5,692** | **$362,165.00** |

*Note:* Clear Q4 holiday spike (Nov–Dec account for 84.2% of revenue), followed by a sharp post-holiday normalization in Jan 2021 (−64.3% revenue vs Dec 2020).

### 2.3 Device & Geographic Distribution
- **Desktop:** 2,498,330 events (58.2%), 158,917 users
- **Mobile:** 1,704,069 events (39.7%), 109,195 users
- **Tablet:** 93,185 events (2.2%), 6,250 users
- **Top countries by events:** United States (1,910,483), India (391,859), Canada (324,261), United Kingdom (133,383), France (82,514), Spain (81,713).

### 2.4 Data Quality & Obfuscation Issues Discovered
1. **Traffic Source Obfuscation:** `<Other> / <Other>` (597,476 events), `<Other> / referral` (412,242), `(data deleted) / (data deleted)` (308,624), and `<Other> / organic` (115,950). Flagged via `is_obfuscated_source = TRUE`.
2. **Self-Referral Traffic:** `shop.googlemerchandisestore.com / referral` accounts for 365,774 events (26,065 users). Flagged via `is_self_referral = TRUE`.
3. **Transaction & Revenue Anomalies:**
   - **5,692** total `purchase` events totaling **$362,165.00** USD (`mean = $63.63`, `median = $44.00`, `min = $0.00`, `max = $1,530.00`).
   - **906** purchase events have missing or `(not set)` `transaction_id`.
   - **450** purchase events have `purchase_revenue_usd = $0.00`.
   - **4,786** purchase events pass strict validity (`valid transaction_id` AND `revenue > 0`), covering **4,451** distinct valid transaction IDs and **$330,348.00** USD.
   - `event_value_in_usd` is sparse (4,290,342 nulls) — downstream analytics should use `ecommerce.purchase_revenue_in_usd`.

---

## 3. Cookie Cats A/B Test Profiling Findings (Independent)

- **File:** `data/raw/experiments/cookie_cats.csv` (2,707,297 bytes, SHA-256 `5ab54d761fbddcd50de7b88e4eaf7837cba4569474f50c043a4d17ee342c46bd`)
- **Dimensions:** 90,189 rows × 5 columns (`userid`, `version`, `sum_gamerounds`, `retention_1`, `retention_7`)
- **Completeness:** 0 nulls, 0 exact duplicates, **90,189** unique `userid` (100% unique player grain)
- **Group balance:** `gate_30` = 44,700 (49.56%), `gate_40` = 45,489 (50.44%) — **+789 users in `gate_40`**, triggering a **Sample Ratio Mismatch (SRM) warning** (χ² = 6.9024, p = 0.0086).
- **Retention outcomes:**
  - `retention_1`: `gate_30` = **44.82%** vs `gate_40` = **44.23%** (−0.59 pp)
  - `retention_7`: `gate_30` = **19.02%** vs `gate_40` = **18.20%** (−0.82 pp)
- **Outliers & edge cases:**
  - **3,994** players (4.43%) have `sum_gamerounds = 0` over the 14-day window.
  - Extreme outlier: `userid = 6390605` in `gate_30` logged **49,854** game rounds (vs 2nd-highest value **2,961**), inflating the raw `gate_30` mean from 51.34 to 52.46.

---

## 4. Cleaning, Validation & Deliverables Produced

1. **Flattened Parquet (`data/parquet/cleaned_ga4_events.parquet`):** All 4,295,584 rows extracted via vectorized DuckDB `list_extract(list_filter(...), 1)` in 11.6s, adding parsed dates/timestamps, `ga_session_id`, `ga_session_number`, `page_location`, `is_obfuscated_source`, `is_self_referral`, and `is_valid_purchase`.
2. **Pandera-Validated Funnel CSV (`data/processed/cleaned_events.csv`):** 522,681 core funnel events (`view_item`, `add_to_cart`, `begin_checkout`, `add_shipping_info`, `add_payment_info`, `purchase`), 75.13 MB, schema-validated with `pandera`.
3. **Excel EDA & Profiling Workbook (`excel/growthlens_data_profiling_and_eda.xlsx`):** 8 polished tabs (`Executive_Summary`, `GA4_Event_Profile`, `GA4_Monthly_Daily`, `GA4_Device_Channel`, `GA4_Country_Categories`, `Data_Quality_And_Nulls`, `Cookie_Cats_Profile`, `Reconciliation_Checks`) with live Excel formulas (`SUM`, `SUMIFS`, `COUNTIFS`, `COUNTIF`, `IFERROR`, `INDEX/MATCH`, `ABS`), conditional formatting, native charts, and automated PASS/FAIL cross-tab reconciliation checks.
4. **Executed Notebook (`notebooks/01_exploratory_analysis.ipynb`):** End-to-end reproducible profiling, charts, and Pandera validation for both datasets with executed cell outputs.

---

## 5. Key Limitations Carried Forward

- **GA4:** 3-month observation window (holiday-skewed), pseudonymous `user_pseudo_id` (no cross-device identity), `<Other>` / `(data deleted)` attribution obfuscation, self-referral noise, missing `transaction_id` on 906 purchase rows, no ad spend data (no CAC/ROAS).
- **Cookie Cats:** Mobile gaming domain (never joined with GA4), no user covariates, definitional overlap between `sum_gamerounds` and retention, SRM warning (+789 users in `gate_40`).

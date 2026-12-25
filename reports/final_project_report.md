# GrowthLens — Final Project Report

**Project:** GrowthLens: Product Growth & Experimentation Analytics  
**Status:** Complete (All 12 Phases Verified)  
**Datasets:** GA4 Obfuscated Sample E-commerce (`4,295,584` events, `2020-11-01`–`2021-01-31`) · Cookie Cats Mobile Game A/B Test (`90,189` players, **strictly independent**)

---

## 1. Executive Summary

GrowthLens delivers an end-to-end, reproducible analytics engineering, product growth, customer intelligence, statistical experimentation, and executive BI platform built entirely on **real-world public data** (zero synthetic records, zero paid cloud billing, zero committed credentials).

- **GA4 E-commerce (Observational):** **4,295,584** events across **270,154** pseudonymous users, **360,129** sessions, **5,692** `purchase` events (**4,452** distinct non-null `transaction_id`, **4,419** purchasers), and **$362,165.00** gross observed purchase revenue (**$63.63** avg per purchase event).
- **Cookie Cats A/B Test (Randomized Experiment):** Moving the first progression gate from level 30 (`gate_30`, n=44,700) to level 40 (`gate_40`, n=45,489) **reduced primary `retention_7` by −0.82 pp** (19.02% → 18.20%, −4.31% rel, 95% CI `[−1.33, −0.31] pp`, *p* = 0.0016, Holm *p* = 0.0047). **Recommendation: Do NOT ship `gate_40`** and audit randomization for the detected **SRM warning** (χ² = 6.9024, *p* = 0.0086).
- **Engineering & QA Verification:** **19/19 dbt models PASS**, **92/92 `dbt test` PASS**, **35/36 `pytest` PASS** (only `sqlfluff` style-only notices: 0 parse errors), and **exact cross-layer reconciliation** across raw Parquet/CSV, DuckDB, `data/marts/`, `data/processed/`, the 8-tab Excel workbook, and all 15 Tableau extracts.

---

## 2. Business Problem & Stakeholders

The initiative addresses four core management questions across 6 stakeholders (**CEO, Product Manager, Growth Manager, Marketing Manager, Customer Retention Manager, Data Analytics Team**):
1. Where do customers enter and drop off in the purchase journey?
2. Which customers return, repurchase, and drive concentrated revenue?
3. Which acquisition channels deliver high-converting, high-retention traffic (within observational limits)?
4. Do randomized product experiments produce statistically and practically significant improvements?

Full requirements: [`docs/business_requirements.md`](../docs/business_requirements.md).

---

## 3. Data Sources, Provenance & Integrity

| Dataset | Source | Rows | Coverage | Size | SHA-256 Verified |
|---|---|---:|---|---|---|
| **GA4 E-commerce** | `bigquery-public-data.ga4_obfuscated_sample_ecommerce` (BigQuery Sandbox `radiant-octane-471913-t2`, read-only) | **4,295,584** | `2020-11-01`–`2021-01-31` (92 dates) | 353.96 MB (3 Parquets) | Yes (`ga4_acquisition_manifest.json`) |
| **Cookie Cats A/B Test** | Kaggle / DataCamp Project 184 (Tactile Entertainment) | **90,189** | First 14 days post-install | 2.7 MB CSV | Yes (`5ab54d761f...46bd`) |

**Strict Governance Rule:** GA4 and Cookie Cats come from different companies, domains, and schemas. They are **never joined** anywhere in SQL, dbt, Python, Excel, or Tableau.

---

## 4. Data Profiling, Cleaning & Quality Assurance (Phase 4)

- **Cleaned GA4 Parquet:** `data/parquet/cleaned_ga4_events.parquet` (**4,295,584** rows, 36 flattened columns, 0 null `ga_session_id`, 0 duplicate events).
- **Cleaned Core Funnel CSV:** `data/processed/cleaned_events.csv` (**522,681** core funnel events, **Pandera schema PASS**).
- **Excel Profiling Workbook:** `excel/growthlens_data_profiling_and_eda.xlsx` (**8 tabs** with structured tables, live Excel formulas, conditional formatting, native charts, and `Reconciliation_Checks`).
- **Key Data Quality Findings Documented:**
  - GA4: **906** `purchase` events have null/`(not set)` `transaction_id` (`4,452` distinct non-null `transaction_id`); **450** purchase events have null or `<= 0` revenue (`4,786` valid purchase events with both txn_id & rev > 0 totaling **$330,348.00**; gross total **$362,165.00**).
  - Cookie Cats: 0 nulls, 0 duplicate `userid`, 3,994 zero-round players (4.43%), and extreme outlier `userid = 6390605` (**49,854 rounds**, nearly 17× the 2nd highest at 2,961 rounds).

---

## 5. Data Architecture & Analytics Engineering (Phases 5–6)

- **Warehouse:** `database/growthlens.duckdb` (`raw_ga4_events`, `raw_cookie_cats`, plus 19 dbt models), built with `storage_compatibility_version: 'v1.5.0'` for cross-version compatibility between `dbt-duckdb` (2.0.1) and `.venv` (`duckdb` 1.5.6).
- **dbt Core (`analytics_engineering/`):** **19/19 models PASS (`WARN=0, ERROR=0`)** and **92/92 tests PASS** (generic `unique`, `not_null`, `accepted_values`, `relationships` + 8 custom singular reconciliation tests):
  - *Staging (3 views):* `stg_ga4_events`, `stg_ga4_items`, `stg_cookie_cats`
  - *Intermediate (3 tables):* `int_ga4_sessions`, `int_ga4_user_summary`, `int_ga4_funnel_events`
  - *Dimensions (4):* `dim_date` (92), `dim_users` (270,154), `dim_products` (1,394), `dim_channels` (12)
  - *Facts (3):* `fct_events` (4,295,584), `fct_sessions` (360,129), `fct_transactions` (4,475 deduplicated rows / `$309,035.00`)
  - *Marts (6):* `mart_executive_kpis` (92), `mart_funnel` (90), `mart_retention_cohorts` (111), `mart_rfm_segments` (7), `mart_acquisition` (15), `mart_experiment_summary` (6)
- **SQL Analytical Suite:** `sql/01_create_tables.sql`–`sql/10_business_kpis.sql` + `sql/bigquery_reference.sql` (all 21 statements in `02`–`10` validated on DuckDB; `01` & `09` pass `sqlfluff` with 0 notices).
- **Architecture Diagrams:** See [`docs/project_architecture.md`](../docs/project_architecture.md) and [`docs/source_data_model.md`](../docs/source_data_model.md).

---

## 6. Product Growth & Conversion Funnel Findings (Phase 7)

- **Strict Sequential User Funnel (any-subsequent-event ordering):** `270,154` visits → `61,252` `view_item` (`22.67%`) → `12,538` `add_to_cart` (`20.47%` step) → `5,034` `begin_checkout` (`40.15%` step) → `2,856` `purchase` (`56.73%` step; **1.06% seq CVR** vs **1.64% any-order CVR**).
- **Strict Sequential Session Funnel:** `360,129` → `77,020` → `15,167` → `5,416` → `2,834` (**0.79% seq CVR** vs **1.35% any-order CVR**).
  - *Definition reconciliation note:* `mart_funnel` uses a slightly stricter `first_*` timestamp sequence (`270,154 → 61,252 → 12,536 → 4,729 → 2,637`). Both valid definitions are documented transparently.
- **Abandonment Bottlenecks:** User seq cart abandonment **77.22%** (session **81.31%**); checkout abandonment **43.27%** (session **47.67%**).
- **Device Comparison (No Gap):** Desktop `1.60%`, Mobile `1.68%`, Tablet `1.63%` (χ² = 2.32, **p = 0.313** user-level; χ² = 3.99, **p = 0.136** session-level).
- **Returning vs. New Sessions:** Returning sessions (`#2+`) convert **4.55× higher** (`3.10%` vs `0.68%`, χ² = 3,164.23, *p* < 0.001) and generate **$240,497 (66.4% of revenue)**.
- **Channel Performance (χ² = 592.08, p = 1.04e-125):** Organic Search `$123,773` (`1.53%`), Direct `$83,743` (`1.58%`), Referral `$62,070` (**`1.86%` top clean CVR**), Paid Search CPC `$18,321` (`1.53%`). `Unattributed / Deleted` (`7.21%` CVR) flagged as a privacy/obfuscation artifact.
- **Temporal & Journey Duration:** Peak day Cyber Monday **`2020-11-30` ($11,990)**. Monthly: Nov `$144,260`, Dec `$160,555`, Jan `$57,350` (−64.3%). Time to purchase (`view_item → purchase`): user median **0.65 hrs** (P75 **47.70 hrs**); same-session median **12.79 min** (P75 **23.57 min**).

---

## 7. Customer Intelligence, Cohorts & RFM Findings (Phase 8)

- **Retention Decay:** **82.47%** single-session users (`222,790`). Weekly complete cohorts average **W1 = 4.80%**, **W4 = 1.23%**. Monthly Nov M1 **5.86%**, M2 **1.52%**; Dec M1 **2.53%** (Jan right-censored).
- **Channel W1 Retention (excl. privacy artifact):** Referral **5.36%**, Direct **4.89%**, Organic **4.74%**, Paid Search CPC **4.51%**.
- **Repeat Purchasing:** **775 users (17.54%)** with ≥2 `purchase` events (**502 / 11.36%** with ≥2 distinct `transaction_id`). Of 1,273 consecutive gaps, 938 are ≤1 day; median >1d inter-purchase time is **11.74 days** (P75 **23.20 days**).
- **RFM Segmentation & Pareto:**
  - **248 Champions / High-Value (0.09% users)** → **$59,987 (16.56% revenue)**
  - **1,864 At-Risk holiday buyers (0.69%)** → **$141,050 (38.95% revenue)**
  - **87,338 Engaged Non-Purchasers (32.33%)** | **178,397 Inactive One-Time Browsers (66.04%)**
  - Purchaser Pareto: **Top 1% = 9.97%**, **Top 5% = 26.90%**, **Top 10% = 39.45%**, **Top 20% = 56.53%** rev (**Gini = 0.5349**).

---

## 8. Statistical A/B Testing Case Study — Cookie Cats (Phase 9)

- **SRM Check (50/50):** `gate_30` **44,700 (49.56%)** vs. `gate_40` **45,489 (50.44%)** — **χ² = 6.9024, p = 0.008608 (SRM WARNING: +789 users in `gate_40`)**.
- **Primary Outcome (`retention_7`):** `19.0201%` vs. `18.2000%` (**−0.8201 pp**, −4.3119% rel, 95% Wald CI `[−1.3282, −0.3121] pp`, *z* = −3.1644, **p = 0.001554**, Holm/Bonf **p = 0.004663**, Cohen's *h* = −0.0211, power **88.58%**, MDE(80%) **0.74 pp**, bootstrap P(40>30) = **0.08%**).
- **Secondary Outcomes:**
  - `retention_1`: `44.8188%` vs. `44.2283%` (−0.5905 pp, 95% CI `[−1.2392, +0.0582] pp`, *p* = 0.074410, Holm *p* = 0.100418, power 43.03%).
  - `sum_gamerounds`: raw mean `52.46` vs. `51.30` (Welch *p* = 0.3759) collapses to `51.34` vs. `51.30` excl. `userid = 6390605` (49,854 rounds, *p* = 0.9495); Mann-Whitney U median `17` vs. `16` (*p* = 0.0502, Holm *p* = 0.1004).
- **Sensitivity:** `retention_7` stays consistently negative across excl. outlier (−0.82 pp, *p*=0.0016), excl. 0-round (−0.81 pp, *p*=0.0026), and trimmed top 1% (−0.83 pp, *p*=0.0011).

---

## 9. Business Intelligence & Tableau Portfolio Package (Phase 10)

- **`tableau/extracts/`:** **15 verified CSVs** copied from `data/marts/` and `data/processed/`.
- **`tableau/calculated_fields_and_lods.md`:** Complete Tableau parameters, dynamic metric selectors, LOD expressions, reference lines, and tooltip specs.
- **`tableau/dashboard_blueprints.md`:** Wireframes, sheet inventory, actions, color palette, typography, and number formats for all 5 dashboards (Executive Growth Overview, Conversion Funnel Intelligence, Customer Retention & Segmentation, Acquisition & Growth Intelligence, Experimentation Intelligence).
- **`tableau/TABLEAU_BUILD_GUIDE.md`:** Step-by-step instructions for assembling the `.twbx` / publishing in `Tableau Public (Apple silicon).app` (installed locally).
- **`tableau/portfolio_preview.html`:** Self-contained 56.6 KB interactive HTML/SVG/JS preview of all 5 dashboards built directly from verified extract CSVs.

---

## 10. Recommendations & Growth Scenarios (Phase 11)

- **P0 (Cookie Cats):** Do NOT ship `gate_40`; keep gate at level 30 and audit assignment/logging for SRM.
- **P1 (GA4 Checkout Test):** Illustrative 92-day uplift from `5,034` seq checkout starters × `$63.63` AOV: Conservative (+2 pp) **+$6,406 (+1.77%)**, Moderate (+5 pp) **+$16,015 (+4.42%)**, Optimistic (+8 pp) **+$25,624 (+7.08%)**.
- **P1–P2:** Cart/browse abandonment tests within 48h window, 12–23d second-purchase nudges, At-Risk holiday win-back (`1,864` users, `$141k` historical rev), and `transaction_id` / ad-spend instrumentation.

Full details: [`reports/recommendations.md`](recommendations.md) and [`reports/executive_summary.md`](executive_summary.md).

---

## 11. QA Audit, Testing & Verification Summary (Phase 12)

From [`reports/qa_audit_report.md`](qa_audit_report.md):

| Check Suite | Result | Details |
|---|---|---|
| **`dbt test`** | **92 / 92 PASS** | `WARN=0, ERROR=0, SKIP=0` (re-run independently read-only, 2.43s) |
| **`pytest tests/`** | **35 / 36 PASS** | `test_data_integrity.py` **11/11**, `test_reconciliation.py` **11/11**, `test_statistics.py` **7/7**, `test_repo_hygiene.py` **6/7** |
| **`sqlfluff lint sql/`** | Style-only notices | **0 parse/syntax errors**; `01` & `09` have **0 violations**; 71 style notices (mostly `RF03` false positives on DuckDB structs/lambdas + 2 `RF04` + 7 BigQuery ref style notices) |
| **Cross-Layer Reconciliation** | **EXACT MATCH** | Raw Parquet/CSV ↔ DuckDB ↔ `data/marts/` ↔ `data/processed/` ↔ Excel (8 tabs) ↔ 15 Tableau extracts |
| **Security & Hygiene** | **PASS** | 0 credential files, 0 secret patterns, `.gitignore` complete, SHA-256 verified, strict dataset isolation |

---

## 12. Known Limitations

- **GA4 E-commerce:** Obfuscated sample, 92-day window (right-censoring on late cohorts), pseudonymous `user_pseudo_id`, holiday distortion (Nov–Dec peak / Jan −64.3%), no ad spend/COGS (no CAC/ROAS/ROI), observational only (no causal claims).
- **Cookie Cats:** Mobile gaming domain (never joined to GA4), unresolved SRM (*p* = 0.0086), no covariates/timestamps, 14-day definitional overlap between `sum_gamerounds` and retention, no monetization data.

Full list: [`docs/dataset_limitations.md`](../docs/dataset_limitations.md).

---

## 13. Remaining Manual Actions & Reproducibility

1. **Assemble Live `.twbx` / Publish to Tableau Public:** Open `Tableau Public (Apple silicon).app` and follow [`tableau/TABLEAU_BUILD_GUIDE.md`](../tableau/TABLEAU_BUILD_GUIDE.md) using the 15 verified CSVs in `tableau/extracts/`. Capture final screenshots in `tableau/screenshots/`.
2. **Optional Repo Polish:** Tune `.sqlfluff` to ignore DuckDB struct `RF03` false positives, remove 4 legacy 0-byte CSV stubs in `data/raw/`, and run `git init` for version control.
3. **Key Reproduction Commands:**
   ```bash
   source .venv/bin/activate
   .venv/bin/python scripts/run_product_growth.py
   .venv/bin/python scripts/run_customer_intelligence.py
   .venv/bin/python scripts/run_ab_experiment.py
   dbt run --project-dir analytics_engineering --profiles-dir ~/.dbt
   dbt test --project-dir analytics_engineering --profiles-dir ~/.dbt
   .venv/bin/pytest -v
   ```

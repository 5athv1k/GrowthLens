# GrowthLens — Product Growth & Experimentation Analytics

[![Python 3.12](https://img.shields.io/badge/Python-3.12-0B57D0?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![dbt Core](https://img.shields.io/badge/dbt%20Core-1.12-FF694B?style=flat-square&logo=dbt&logoColor=white)](https://www.getdbt.com/)
[![DuckDB](https://img.shields.io/badge/DuckDB-1.5%20%7C%202.0-FFF000?style=flat-square&logo=duckdb&logoColor=black)](https://duckdb.org/)
[![BigQuery](https://img.shields.io/badge/BigQuery-Sandbox-4285F4?style=flat-square&logo=googlebigquery&logoColor=white)](https://cloud.google.com/bigquery)
[![pytest](https://img.shields.io/badge/pytest-36%2F36%20PASS-188038?style=flat-square)](tests/)
[![dbt test](https://img.shields.io/badge/dbt%20test-92%2F92%20PASS-188038?style=flat-square)](analytics_engineering/)
[![License: MIT](https://img.shields.io/badge/License-MIT-3C4043?style=flat-square)](LICENSE)

An end-to-end **Data Analytics, Product Analytics, Analytics Engineering, and Statistical Experimentation** portfolio project built on **100% real-world public data** — analyzing **4.30 million GA4 e-commerce events** alongside an independent **90,189-player randomized A/B test** with **zero synthetic data**, **zero paid cloud billing**, and **zero committed credentials**.

> **Interactive BI Preview:** Open [`tableau/portfolio_preview.html`](tableau/portfolio_preview.html) locally in any browser to explore all **5 interconnected dashboards** built directly from verified extract data using the Google Store design system.

---

## Executive Summary & Headline Findings

Digital commerce teams often know *how much* revenue arrives, without knowing *where* users drop off, *which* cohorts drive repeat value, or *whether* product changes truly improve retention. **GrowthLens** answers those questions across two strictly isolated real-world datasets:

### 1. GA4 E-commerce (`2020-11-01` – `2021-01-31`, 92 days, Observational)
- **Scale:** `4,295,584` events · `270,154` pseudonymous users · `360,129` sessions · `5,692` `purchase` events (`4,452` distinct non-null `transaction_id`, `4,419` purchasers) · **`$362,165.00`** observed revenue (`$63.63` avg per purchase event).
- **Strict Sequential User Funnel:** `270,154` → `61,252` `view_item` (`22.67%`) → `12,538` `add_to_cart` (`20.47%`) → `5,034` `begin_checkout` (`40.15%`) → `2,856` `purchase` (`56.73%`; **`1.06%` seq CVR** vs. **`1.64%` any-order CVR**).
- **Key Bottlenecks & Segments:**
  - Cart abandonment: **`77.22%`** (user seq) / `81.31%` (session seq) · Checkout abandonment: **`43.27%`** / `47.67%`.
  - **No device CVR gap:** Mobile `1.68%` vs. Desktop `1.60%` vs. Tablet `1.63%` (χ² = `2.32`, *p* = `0.313`) — prioritize checkout friction over mobile-only redesign.
  - **Returning sessions convert `4.55×` higher** (`3.10%` vs. `0.68%`, *p* < `0.001`) and generate **`66.4%` of revenue** (`$240,497`).
  - **Seasonality:** Nov `$144,290` · Dec **`$160,525`** · Jan `$57,350` (`−64.3%` post-holiday dip); Peak day: **2020-11-30 Cyber Monday (`$11,944`)**.
- **Retention & RFM (`Gini = 0.5349`):** `82.47%` single-session users · Complete weekly avg **W1 = `4.80%`**, **W4 = `1.23%`** · Repeat buyers **`17.54%`** (`≥2` purchase events) · **`248` Champions (`0.09%` of users)** drive **`$59,987` (`16.56%` rev)** · **`1,864` At-Risk holiday buyers** hold **`$141,050` (`38.95%` rev)**.
- **Illustrative Checkout Scenarios (92d, non-causal):** `+2 pp` **+$6,406 (`+1.77%`)** · `+5 pp` **+$16,015 (`+4.42%`)** · `+8 pp` **+$25,624 (`+7.08%`)**.

### 2. Cookie Cats A/B Test (`n = 90,189` Players, Randomized — Strictly Independent)
- **SRM Warning:** `gate_30` `44,700` (`49.56%`) vs. `gate_40` `45,489` (`50.44%`) — χ² = `6.9024`, ***p* = `0.008608`** (`+789` users in `gate_40`).
- **Primary (`retention_7`):** `19.0201%` → `18.2000%` (**`−0.8201 pp`**, `−4.31%` rel, 95% Wald CI `[−1.33, −0.31] pp`, *p* = `0.001554`, Holm *p* = `0.004663`, power `88.58%`, bootstrap P(40>30) = `0.08%`).
- **Sensitivity & Outlier Audit:** Drop holds across all 4 cohorts (excl. outlier, excl. 0-round, trimmed top 1%; all *p* ≤ `0.0026`). Raw `sum_gamerounds` mean diff collapses from `−1.16` to `−0.04` (*p* = `0.9495`) when removing `userid = 6390605` (`49,854` rounds).
- **Recommendation:** **DO NOT SHIP `gate_40`** — keep the progression gate at level 30 and audit randomization/logging for SRM before future tests.

---

## Architecture & Data Pipeline

```mermaid
flowchart LR
    subgraph Sources["Real-World Public Sources"]
        BQ["BigQuery Sandbox<br/>GA4 E-commerce (4.30M rows)"]
        CC["GitHub / Kaggle Mirror<br/>Cookie Cats CSV (90,189 rows)"]
    end

    subgraph Local["Local Warehouse & Transformation"]
        PQ["Snappy Parquet<br/>data/raw/ga4/"]
        RAW_CC["Raw CSV<br/>data/raw/experiments/"]
        DUCK["DuckDB Warehouse<br/>database/growthlens.duckdb"]
        DBT["dbt Core (19 Models, 5 Macros)<br/>Staging → Intermediate → Marts<br/>92/92 Automated Tests"]
    end

    subgraph Outputs["Analytics, BI & QA"]
        PY["Python Analytics<br/>Funnels · Cohorts · RFM · A/B Stats"]
        XLS["Excel EDA Workbook<br/>8 Tabs · Live Formulas · Checks"]
        BI["Tableau Package<br/>15 Extracts · LODs · HTML Preview"]
        QA["pytest Audit Suite<br/>36/36 PASS · SQLFluff Clean"]
    end

    BQ -->|"Dry-run, read-only"| PQ
    CC -->|"SHA-256 verified"| RAW_CC
    PQ --> DUCK
    RAW_CC --> DUCK
    DUCK --> DBT
    DBT --> PY
    DBT --> BI
    PY --> BI
    PQ --> XLS
    DBT --> QA
    PY --> QA
    BI --> QA
```

> **Methodological Safeguard:** GA4 (`user_pseudo_id`) and Cookie Cats (`userid`) are **never joined** across any SQL model, dbt mart, notebook, or dashboard.

---

## Technology Stack

| Layer | Tools Used |
|---|---|
| **Cloud Data Source** | Google BigQuery Sandbox (`bigquery-public-data.ga4_obfuscated_sample_ecommerce`, read-only, dry-run cost controls) |
| **Warehouse & SQL** | DuckDB (`1.5.6` / `2.0.1` cross-compatible), 10 DuckDB SQL scripts + BigQuery reference SQL, SQLFluff |
| **Analytics Engineering** | dbt Core (`1.12.8`), `dbt-duckdb` (`1.12.0`), 19 models (3 staging, 3 intermediate, 4 dims, 3 facts, 6 marts), 5 macros, 92 tests |
| **Python & Statistics** | Python 3.12, pandas, NumPy, SciPy, statsmodels, PyArrow, Pandera, Matplotlib, Seaborn, Jupyter |
| **BI & Spreadsheets** | Tableau (15 verified CSV extracts, calculated fields/LODs, 5-dashboard blueprints, standalone HTML preview), Excel (`openpyxl` 8-tab workbook) |
| **QA & Automation** | pytest (36/36 PASS), SQLFluff (0 violations), GitHub Actions CI |

---

## Visual Portfolio Previews

| Conversion Funnel (GA4) | Weekly Cohort Retention (GA4) |
| :---: | :---: |
| ![Overall Conversion Funnel](reports/charts/growth_funnel_overall.png) | ![Weekly Cohort Retention](reports/charts/growth_cohort_retention_weekly.png) |

| RFM Segments & Revenue Contribution | Channel Performance Comparison |
| :---: | :---: |
| ![RFM Segments](reports/charts/growth_rfm_segments.png) | ![Channel Performance](reports/charts/growth_channel_performance.png) |

| Cookie Cats Retention Comparison (95% CI) | Cookie Cats SRM Check (χ² = 6.90) |
| :---: | :---: |
| ![Cookie Cats Retention](reports/charts/ab_retention_comparison.png) | ![Cookie Cats SRM Check](reports/charts/ab_srm_check.png) |

<details>
<summary><strong>View more analytical charts (Bootstrap, Power/MDE, Device Funnel, Temporal Trends)</strong></summary>

| Bootstrap Distributions (10k iterations) | Power & MDE Curve |
| :---: | :---: |
| ![Bootstrap](reports/charts/ab_bootstrap_distributions.png) | ![Power Curve](reports/charts/ab_power_mde_curve.png) |

| Funnel by Device Category | Daily Revenue & Seasonality |
| :---: | :---: |
| ![Device Funnel](reports/charts/growth_funnel_by_device.png) | ![Temporal Trends](reports/charts/growth_temporal_trends.png) |

</details>

---

## Datasets & Provenance

| Dataset | Source | Domain | Rows / Scale | Status in Repo |
|---|---|---|---|---|
| **GA4 Obfuscated E-commerce** | [Google BigQuery Public Dataset](https://developers.google.com/analytics/bigquery/web-ecommerce-demo-dataset) | Web E-commerce (`2020-11-01`–`2021-01-31`) | `4,295,584` events (`353.96 MB` Parquet) | Excluded from Git (re-acquire via [`scripts/acquire_ga4.py`](scripts/acquire_ga4.py)) |
| **Cookie Cats A/B Test** | [Kaggle / DataCamp Project 184](https://www.kaggle.com/datasets/mursideyarkin/mobile-games-ab-testing-cookie-cats) | Mobile Gaming (Tactile Entertainment) | `90,189` players (`2.7 MB` CSV) | Excluded from Git (re-acquire via [`scripts/acquire_experiment.py`](scripts/acquire_experiment.py)) |

Aggregated, lightweight analytical marts (`data/marts/*.csv`, `tableau/extracts/*.csv`), SHA-256 manifests (`data/metadata/`), executed notebooks, charts, and the Excel profiling workbook **are included** for immediate inspection without cloud credentials.

---

## Quality Assurance & Automated Testing

| Check | Result | Notes |
|---|---|---|
| **`dbt test`** | **92 / 92 PASS** | `unique`, `not_null`, `accepted_values`, `relationships`, + 8 singular reconciliation tests |
| **`pytest tests/`** | **36 / 36 PASS** | Data integrity (11), cross-layer reconciliation (11), independent stats (7), security/hygiene/SQL lint (7) |
| **`sqlfluff lint sql/`** | **PASS (0 violations)** | DuckDB dialect configured in [`.sqlfluff`](.sqlfluff) |
| **Security Audit** | **PASS** | 0 credential files, 0 secret patterns, `.venv`/`.env`/raw data/DuckDB properly gitignored |
| **Cross-Layer Reconciliation** | **EXACT MATCH** | Raw Parquet/CSV ↔ DuckDB ↔ dbt marts ↔ Python CSVs ↔ Excel workbook ↔ 15 Tableau extracts |

---

## Key Deliverables & Documentation

| Category | Links |
|---|---|
| **Executive & Final Reports** | [`final_project_report.md`](reports/final_project_report.md) · [`executive_summary.md`](reports/executive_summary.md) · [`recommendations.md`](reports/recommendations.md) · [`qa_audit_report.md`](reports/qa_audit_report.md) · [`resume_and_interview_guide.md`](reports/resume_and_interview_guide.md) |
| **Domain Analyses** | [`product_growth_report.md`](reports/product_growth_report.md) · [`customer_intelligence_report.md`](reports/customer_intelligence_report.md) · [`experimentation_report.md`](reports/experimentation_report.md) · [`phase_04_profiling_report.md`](reports/phase_04_profiling_report.md) |
| **Notebooks (Executed)** | [`01_exploratory_analysis.ipynb`](notebooks/01_exploratory_analysis.ipynb) · [`02_ab_testing.ipynb`](notebooks/02_ab_testing.ipynb) · [`03_business_impact.ipynb`](notebooks/03_business_impact.ipynb) |
| **Excel & Tableau BI** | [`growthlens_data_profiling_and_eda.xlsx`](excel/growthlens_data_profiling_and_eda.xlsx) · [`portfolio_preview.html`](tableau/portfolio_preview.html) · [`dashboard_blueprints.md`](tableau/dashboard_blueprints.md) · [`calculated_fields_and_lods.md`](tableau/calculated_fields_and_lods.md) · [`TABLEAU_BUILD_GUIDE.md`](tableau/TABLEAU_BUILD_GUIDE.md) |
| **Architecture & Specs** | [`project_architecture.md`](docs/project_architecture.md) · [`source_data_model.md`](docs/source_data_model.md) · [`kpi_definitions.md`](docs/kpi_definitions.md) · [`methodology.md`](docs/methodology.md) · [`dataset_limitations.md`](docs/dataset_limitations.md) · [`data_dictionary.md`](data/data_dictionary.md) |

---

## Repository Structure

```text
GrowthLens/
├── analytics_engineering/   # dbt Core project (19 models, 5 macros, 92 tests)
├── config/                  # Data source configuration (data_sources.yml)
├── data/
│   ├── marts/               # Exported aggregated dbt marts (CSV & small Parquet)
│   ├── metadata/            # Manifests, SHA-256 checksums, acquisition log, schema report
│   ├── processed/           # Aggregated funnel, cohort, channel, RFM & A/B CSVs
│   └── data_dictionary.md   # Verified GA4 + Cookie Cats field dictionary
├── docs/                    # Architecture, ERD, KPIs, methodology, limitations, setup
├── excel/                   # 8-tab formula-driven profiling & EDA workbook
├── notebooks/               # 3 executed Jupyter notebooks (EDA, A/B, Business Impact)
├── reports/                 # Reports, QA audit, resume/interview guide & 16 PNG charts
├── scripts/                 # Acquisition, profiling, growth, CI & A/B Python scripts
├── sql/                     # 10 DuckDB SQL scripts + BigQuery reference SQL
├── tableau/                 # 15 extracts, LOD/calc specs, blueprints, HTML preview
├── tests/                   # 36 automated pytest checks
├── .github/workflows/ci.yml # Offline GitHub Actions validation workflow
├── Makefile                 # Setup, lint, dbt-debug & test targets
├── requirements.txt         # Python dependencies (+ requirements.lock.txt)
└── LICENSE                  # MIT License
```

---

## Quick Start & Reproduction

```bash
# 1. Clone and set up Python environment
git clone https://github.com/5athv1k/GrowthLens.git
cd GrowthLens
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 2. Re-acquire public datasets (raw data is gitignored)
python scripts/acquire_experiment.py                  # Cookie Cats CSV (no auth required)
# GA4 requires free Google Cloud BigQuery Sandbox ADC:
# gcloud auth login && gcloud auth application-default login
# export GOOGLE_CLOUD_PROJECT=<your-sandbox-project>
python scripts/acquire_ga4.py

# 3. Run analytical scripts
python scripts/run_product_growth.py
python scripts/run_customer_intelligence.py
python scripts/run_ab_experiment.py

# 4. Run dbt models & 92 automated tests (after configuring ~/.dbt/profiles.yml)
dbt run --project-dir analytics_engineering --profiles-dir ~/.dbt
dbt test --project-dir analytics_engineering --profiles-dir ~/.dbt

# 5. Run SQL linting & full pytest suite
sqlfluff lint sql/
pytest tests/ -v
```

---

## Key Limitations

- **Observational GA4 data:** Correlations (e.g., returning user CVR, channel mix) do not establish causality.
- **No ad cost / COGS data:** CAC, ROAS, and true advertising ROI are explicitly excluded rather than fabricated.
- **92-day window & pseudonymous IDs:** Cohort censoring affects late Dec/Jan cohorts; `user_pseudo_id` is cookie/device-based, not true cross-device identity.
- **Obfuscation artifacts:** `906` purchase events lack valid `transaction_id`, `450` have zero/null revenue, and `Unattributed / Deleted` traffic is separated transparently.
- **Cookie Cats domain:** Mobile gaming experiment with SRM warning and no user covariates; results are never extrapolated to e-commerce.

---

## Author

**Sathvik B R** — GitHub: [@5athv1k](https://github.com/5athv1k)  
Licensed under the [MIT License](LICENSE).

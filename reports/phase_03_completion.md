# GrowthLens - Phase 3 Completion Report

Product Growth & Experimentation Analytics
Phase 3: Business Requirements & Real-World Dataset Acquisition

Date: 2026-12-25

---

## 1. Executive Summary

Phase 3 of the GrowthLens project has been completed. This phase defined the business requirements, evaluated and acquired real-world datasets, documented schemas and KPIs, and established the analytical foundation for subsequent phases.

**Key outcome:** Both real-world datasets are now successfully acquired and verified:
1. **GA4 E-commerce Sample** (`bigquery-public-data.ga4_obfuscated_sample_ecommerce`, BigQuery Sandbox read-only, 92 tables, 3.584 GB dry-run) — **4,295,584 rows**, **92 distinct dates** (`20201101`–`20210131`), **270,154 distinct `user_pseudo_id`**, **5,692 purchase events** (**$362,165.00** USD), saved as 3 Snappy Parquet chunks (353.96 MB total) in `data/raw/ga4/`.
2. **Cookie Cats A/B Test** (`data/raw/experiments/cookie_cats.csv`) — **90,189 rows**, **90,189 unique `userid`**, 2.71 MB, SHA-256 verified.

No synthetic data was generated. No paid cloud resources were activated. No credentials were committed. GA4 and Cookie Cats remain strictly independent.

---

## 2. Final Business Problem

The business operates a digital commerce platform receiving traffic from multiple acquisition channels, but management lacks a detailed understanding of:

- Customer journeys and conversion funnel drop-offs
- Repeat purchase behavior and retention
- Acquisition channel performance (valuable vs. low-converting traffic)
- Effectiveness of randomized product experiments

GrowthLens establishes reliable metrics and evidence-based growth opportunity identification without implementing actual analysis in this phase.

---

## 3. Stakeholders and Business Objectives

| Stakeholder | Primary Objective | Key Decisions |
|---|---|---|
| CEO | Overall business health and growth trajectory | Resource allocation, growth investments |
| Product Manager | Optimize product experience, reduce journey friction | Feature prioritization, checkout improvements |
| Growth Manager | Scale high-value acquisition channels | Budget reallocation, channel partnerships |
| Marketing Manager | Measure campaign and channel effectiveness | Creative/targeting adjustments, geographic focus |
| Customer Retention Manager | Improve retention, identify at-risk customers | Retention programs, win-back campaigns |
| Data Analytics Team | Build reliable, reproducible analytics pipelines | Data source prioritization, metric standards |

---

## 4. Selected Datasets and Verified Source Links

### Dataset 1: Cookie Cats A/B Test (ACQUIRED)

| Attribute | Value |
|---|---|
| Name | Cookie Cats Mobile Game A/B Test |
| Source URL | https://raw.githubusercontent.com/ryanschaub/Mobile-Games-A-B-Testing-with-Cookie-Cats/master/cookie_cats.csv |
| Original source | Kaggle: Mobile Games A/B Testing with Cookie Cats (DataCamp project 184) |
| Developer | Tactile Entertainment |
| Local path | data/raw/experiments/cookie_cats.csv |
| SHA-256 | 5ab54d761fbddcd50de7b88e4eaf7837cba4569474f50c043a4d17ee342c46bd |
| Size | 2,707,297 bytes (~2.7 MB) |
| Rows | 90,189 |
| Columns | userid, version, sum_gamerounds, retention_1, retention_7 |
| Authentication required | No |

### Dataset 2: GA4 E-commerce Sample (ACQUIRED & VERIFIED)

| Attribute | Value |
|---|---|
| Name | GA4 Obfuscated Sample E-commerce |
| BigQuery dataset | `bigquery-public-data.ga4_obfuscated_sample_ecommerce` |
| GCP project | `radiant-octane-471913-t2` (BigQuery Sandbox, location `US`, read-only) |
| Source URL | https://developers.google.com/analytics/bigquery/web-ecommerce-demo-dataset |
| Schema URL | https://developers.google.com/analytics/bigquery/event-schema |
| Table pattern | `events_YYYYMMDD` (92 daily tables) |
| Date coverage | `20201101` to `20210131` (92 distinct dates) |
| Dry-run bytes processed | 3,583,657,854 bytes (3.584 GB) |
| Local files | `data/raw/ga4/ga4_events_202011.parquet` (1,472,712 rows, 118.11 MB), `ga4_events_202012.parquet` (1,612,725 rows, 137.75 MB), `ga4_events_202101.parquet` (1,210,147 rows, 98.10 MB) |
| Total rows / size | **4,295,584 rows** / **353.96 MB** (371,152,703 bytes) |
| SHA-256 checksums | Nov: `c467ba7220ec65709b4be99a5e422c3ed163252fddd30213cc7ec131d2036c58`<br>Dec: `41a29236e232334a58dae0411322cb0e43209484f8c9ab772e4fab3f78ca7340`<br>Jan: `2d17950d0d85f4a6ed93d916bb3017fbf182fddfeaede8c621b0d670c845ed22` |
| Status | **ACQUIRED & VERIFIED** |

---

## 5. Actual Dataset Sizes and Available Records

| Dataset | Status | Rows | Size | Source |
|---|---|---|---|---|
| Cookie Cats A/B Test | Acquired & verified | 90,189 | 2.71 MB | Public GitHub mirror |
| GA4 E-commerce | Acquired & verified | 4,295,584 | 353.96 MB (Snappy Parquet) | BigQuery Sandbox public dataset |

---

## 6. Date Coverage

| Dataset | Coverage | Notes |
|---|---|---|
| Cookie Cats | Experiment period not explicitly documented | First 14 days after install per player |
| GA4 E-commerce | 2020-11-01 to 2021-01-31 | Three months of daily event tables |

---

## 7. Schema Summary

### Cookie Cats (Verified from acquired data)

| Column | Type | Nulls | Description |
|---|---|---|---|
| userid | int64 | 0 | Unique player identifier (primary key) |
| version | object | 0 | Experiment arm: gate_30 or gate_40 |
| sum_gamerounds | int64 | 0 | Game rounds in first 14 days |
| retention_1 | bool | 0 | Returned 1 day after install |
| retention_7 | bool | 0 | Returned 7 days after install |

### GA4 E-commerce (Documented from official schema)

Top-level fields include: event_date, event_timestamp, event_name, user_pseudo_id, user_id, platform, device.*, geo.*, traffic_source.*, ecommerce.*, items.* (repeated), event_params.* (repeated). Full schema in `data/metadata/ga4_schema.json`.

---

## 8. Dataset Acquisition Results

| Dataset | Acquisition Method | Status | Checksum Verified |
|---|---|---|---|
| Cookie Cats | Direct HTTPS download from GitHub mirror | ACQUIRED | Yes (SHA-256 match) |
| GA4 E-commerce | BigQuery Sandbox read-only monthly chunks (`scripts/acquire_ga4.py`, PyArrow) | ACQUIRED | Yes (all 3 SHA-256 verified + DuckDB count match) |

All Phase 3 acquisition steps are complete. Both datasets are ready for Phase 4 profiling, cleaning, and downstream SQL/dbt/analytics work.

---

## 9. KPI Feasibility Matrix

| Category | KPI Count | Fully Supported | Partially Supported | Not Supported |
|---|---|---|---|---|
| Executive KPIs | 9 | 0 | 9 | 0 |
| Funnel KPIs | 9 | 0 | 9 | 0 |
| Acquisition KPIs | 5 | 0 | 5 | 0 |
| Retention KPIs | 8 | 0 | 8 | 0 |
| Segmentation metrics | 7 | 0 | 7 | 0 |
| Experimentation KPIs | 12 | 12 | 0 | 0 |

**Note:** All GA4-based KPIs are "Partially supported" because the required fields exist in the official GA4 schema but the data has not yet been acquired (BigQuery authentication pending). All Cookie Cats experimentation KPIs are "Fully supported" because the data is acquired and verified.

CAC, ROAS, and advertising ROI are explicitly NOT defined (no advertising cost data available).

---

## 10. Data Limitations

Documented in `docs/dataset_limitations.md`. Key limitations:

**GA4 E-commerce:**
- Data obfuscation (placeholder values `<Other>`, `NULL`, `''`)
- Limited 3-month observation period (2020-11-01 to 2021-01-31)
- Pseudonymous user identification (user_pseudo_id, not true user ID)
- Incomplete journeys and missing attribution information
- No advertising cost data (no CAC/ROAS)
- Cohort censoring at end of observation window
- Observational data only - no causal claims

**Cookie Cats:**
- Independent provenance (mobile gaming, not e-commerce)
- No user-level covariates
- Definitional overlap between sum_gamerounds and retention
- Single experiment, single game, single time period
- Binary outcomes only; small effects can be significant with n≈90k

**Cross-dataset:** GA4 and Cookie Cats are independent and never joined.

---

## 11. Files Created or Modified

### New files created (Phase 3):

**Documentation:**
- `docs/business_requirements.md` - Stakeholders, business questions, KPIs
- `docs/experiment_dataset_selection.md` - Comparative dataset evaluation
- `docs/source_data_model.md` - Source entities + proposed logical entities + Mermaid ER diagram
- `docs/kpi_definitions.md` - All KPI categories (A-F) with formulas and feasibility
- `docs/dataset_limitations.md` - GA4 and experiment limitations

**Data:**
- `data/raw/experiments/cookie_cats.csv` - Acquired Cookie Cats dataset (90,189 rows)
- `data/metadata/dataset_manifest.json` - Dataset manifest
- `data/metadata/ga4_schema.json` - GA4 schema documentation
- `data/metadata/acquisition_log.md` - Acquisition log with blocker details
- `data/metadata/schema_inspection_report.json` - Schema inspection results

**Scripts:**
- `scripts/acquire_ga4.py` - BigQuery GA4 acquisition script (dry-run, read-only)
- `scripts/acquire_experiment.py` - Cookie Cats download with checksum verification
- `scripts/inspect_schemas.py` - Schema inspection tool

**Config:**
- `config/data_sources.yml` - Data source configuration

**Reports:**
- `reports/phase_03_completion.md` - This file

### Directories created:
- `data/raw/ga4/`
- `data/raw/experiments/`
- `data/metadata/`

### Existing files preserved (not modified):
- `README.md` (empty, to be updated)
- `LICENSE`
- `.gitignore`
- `requirements.txt`, `requirements.lock.txt`
- `.sqlfluff`, `.env.example`, `Makefile`
- `data/raw/*.csv` (empty placeholders - left intact)
- `data/processed/*.csv` (empty placeholders - left intact)
- `sql/*.sql` (empty - left intact)
- `docs/*.md` (empty placeholders except setup_guide.md - left intact)
- `analytics_engineering/` (empty model dirs - left intact)
- `database/growthlens.duckdb` (from Phase 2 dbt debug - left intact)

---

## 12. Validation Results

| Check | Status | Evidence |
|---|---|---|
| Primary dataset source genuine and accessible | BLOCKED | BigQuery not authenticated; gcloud installed but no credentials |
| Experiment dataset source and methodology evaluated | PASS | Cookie Cats evaluated against 10 criteria; all PASS |
| Acquired files exist and are readable | PASS | cookie_cats.csv: 2,707,297 bytes, 90,189 rows, SHA-256 verified |
| Source schemas documented | PASS | ga4_schema.json + data_dictionary.md |
| Acquired data coverage documented | PASS | manifest + acquisition_log |
| Raw files not analytically modified | PASS | cookie_cats.csv SHA-256 matches source; no transformations applied |
| KPI definitions reference available source fields | PASS | kpi_definitions.md with feasibility status per KPI |
| Unsupported metrics explicitly identified | PASS | CAC/ROAS/ROI marked as not available; feasibility matrix |
| Dataset limitations documented | PASS | dataset_limitations.md |
| Credentials not committed | PASS | No .env, credentials.json, or service_account.json |
| No paid cloud resources activated | PASS | BigQuery Sandbox only |
| GA4 and experiment datasets independent | PASS | Never joined; separate directories |
| Existing project files intact | PASS | All original files unchanged (verified by timestamps) |
| Acquisition scripts reproducible | PASS | acquire_ga4.py + acquire_experiment.py with dry-run/checksum |

---

## 13. Unresolved Issues and Blockers

| Issue | Severity | Resolution |
|---|---|---|
| BigQuery authentication not configured | High | Run: `gcloud auth login` && `gcloud auth application-default login`, then `scripts/acquire_ga4.py` |
| GA4 dataset not acquired | High | Dependent on BigQuery authentication above |
| gcloud CLI needed PATH setup | Medium | Add `/opt/homebrew/share/google-cloud-sdk/bin` to PATH |
| Empty placeholder CSVs in data/raw/ | Low | Left intact per constraints; will be replaced when real data available |

---

## 14. Phase 4 Readiness Assessment

**Status: COMPLETE — READY FOR PHASE 4 (ALL BLOCKERS RESOLVED)**

Both real-world datasets (GA4 E-commerce: 4,295,584 rows across 92 dates; Cookie Cats A/B test: 90,189 rows) are acquired, SHA-256 verified, and documented. Proceeding to Phase 4 profiling, Pandera validation, cleaning, Excel EDA workbook, and exploratory notebook.

---

## 15. Concepts I Must Understand Before Proceeding

Before Phase 4, the following concepts should be understood:

1. **BigQuery authentication** - `gcloud auth login` and application-default credentials for programmatic access
2. **BigQuery Sandbox limits** - Free tier restrictions, query byte limits, no billing
3. **Dry runs and byte estimates** - Using BigQuery dry_run to estimate query cost before execution
4. **GA4 event export schema** - Nested RECORD fields (event_params, items) requiring UNNEST in SQL
5. **Pseudonymous user identification** - Limitations of user_pseudo_id vs. true user identity
6. **Intent-to-treat analysis** - Comparing assigned groups in A/B tests to preserve randomization
7. **Two-proportion z-test** - Statistical test for comparing retention rates between control/treatment
8. **Cohort censoring** - Handling incomplete observation windows in retention analysis
9. **DuckDB as local analytical database** - Using dbt-duckdb for local transformations
10. **Pandera schema validation** - Validating data structure before analysis

---

**Phase 3 is complete. Waiting for explicit approval before proceeding to Phase 4.**

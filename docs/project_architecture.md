# GrowthLens — Project Architecture

End-to-end architecture for GrowthLens: a dual-track product growth, customer intelligence, analytics engineering, and experimentation platform built on real, verified datasets (**GA4 E-commerce Export** and **Cookie Cats Mobile Game A/B Test**, strictly independent).

## 1. High-Level Data & Analytics Architecture

```mermaid
flowchart LR
    subgraph Sources["1. Verified External Sources"]
        BQ["BigQuery Public Dataset<br/>ga4_obfuscated_sample_ecommerce<br/>(92 daily tables, 2020-11-01 to 2021-01-31)"]
        CC["Cookie Cats A/B Test CSV<br/>(Tactile Entertainment, 90,189 rows)"]
    end

    subgraph Raw["2. Local Raw Layer (Immutable)"]
        P["data/raw/ga4/ga4_events_*.parquet<br/>(3 monthly Snappy Parquets, 4,295,584 rows)"]
        CSV["data/raw/experiments/cookie_cats.csv<br/>(SHA-256 verified)"]
    end

    subgraph Warehouse["3. DuckDB Warehouse (database/growthlens.duckdb)"]
        R1["raw_ga4_events"]
        R2["raw_cookie_cats"]
    end

    subgraph DBT["4. dbt Core Transformation Layer (analytics_engineering/)"]
        STG["Staging Views<br/>stg_ga4_events, stg_ga4_items,<br/>stg_cookie_cats"]
        INT["Intermediate Tables<br/>int_ga4_sessions, int_ga4_user_summary,<br/>int_ga4_funnel_events"]
        MARTS["Dimensional & Analytics Marts<br/>dim_date, dim_users, dim_products, dim_channels,<br/>fct_events, fct_sessions, fct_transactions,<br/>mart_executive_kpis, mart_funnel,<br/>mart_retention_cohorts, mart_rfm_segments,<br/>mart_acquisition, mart_experiment_summary"]
    end

    subgraph Exports["5. Serving & Analytics Layer"]
        DM["data/marts/*.csv & *.parquet"]
        PY["Python Analytics & Notebooks<br/>(Phases 4, 7, 8, 9)"]
        SQL["Validated SQL Suite<br/>sql/01–10 + bigquery_reference.sql"]
        BI["Tableau Package & Preview<br/>tableau/"]
        EX["Excel Profiling Workbook<br/>excel/"]
    end

    BQ -->|"Read-only dry-run<br/>Sandbox export"| P
    CC --> CSV
    P --> R1
    CSV --> R2
    R1 --> STG
    R2 --> STG
    STG --> INT --> MARTS
    MARTS --> DM
    P --> PY
    CSV --> PY
    R1 --> SQL
    R2 --> SQL
    DM --> BI
    PY --> BI
    PY --> EX
```

> **Governance Rule — Strict Dataset Independence:** `raw_ga4_events` (e-commerce web analytics) and `raw_cookie_cats` (mobile game A/B test) share **no foreign keys** and are **never joined** at any layer of SQL, dbt, Python, Excel, or Tableau.

## 2. dbt Lineage Graph

```mermaid
flowchart TD
    subgraph Raw
        raw_ga4["source: raw_ga4_events"]
        raw_cc["source: raw_cookie_cats"]
    end

    subgraph Staging
        stg_ev["stg_ga4_events (view)"]
        stg_it["stg_ga4_items (view)"]
        stg_cc["stg_cookie_cats (view)"]
    end

    subgraph Intermediate
        int_s["int_ga4_sessions"]
        int_u["int_ga4_user_summary"]
        int_f["int_ga4_funnel_events"]
    end

    subgraph Dimensions
        d_date["dim_date"]
        d_users["dim_users"]
        d_prod["dim_products"]
        d_chan["dim_channels"]
    end

    subgraph Facts
        f_ev["fct_events"]
        f_sess["fct_sessions"]
        f_txn["fct_transactions"]
    end

    subgraph Marts
        m_exec["mart_executive_kpis"]
        m_fun["mart_funnel"]
        m_ret["mart_retention_cohorts"]
        m_rfm["mart_rfm_segments"]
        m_acq["mart_acquisition"]
        m_exp["mart_experiment_summary"]
    end

    raw_ga4 --> stg_ev
    raw_ga4 --> stg_it
    raw_cc --> stg_cc

    stg_ev --> int_s
    int_s --> int_u
    int_s --> int_f
    int_u --> int_f

    stg_ev --> f_ev
    stg_ev --> f_txn
    int_s --> f_sess
    int_u --> d_users
    stg_it --> d_prod
    int_s --> d_chan

    d_date --> m_exec
    f_sess --> m_exec
    int_f --> m_fun
    d_users --> m_ret
    f_sess --> m_ret
    d_users --> m_rfm
    f_sess --> m_acq
    stg_cc --> m_exp
```

## 3. Repository Layer Ownership

| Layer | Path | Technology | Purpose |
|---|---|---|---|
| Raw Acquisition | `data/raw/`, `scripts/acquire_ga4.py` | BigQuery Sandbox, PyArrow, Snappy Parquet | Read-only acquisition with SHA-256 checksums |
| SQL Analytics | `sql/01_create_tables.sql` – `sql/10_business_kpis.sql`, `sql/bigquery_reference.sql` | DuckDB SQL + BigQuery reference, SQLFluff | Standalone analytical queries, sessionization, window functions, UNNEST |
| Analytics Engineering | `analytics_engineering/` | dbt Core 1.12.8 + `dbt-duckdb` 1.12.0 | Staging views, intermediate tables, star-schema dims/facts, business marts, macros, YAML docs, automated tests |
| Local Warehouse | `database/growthlens.duckdb` | DuckDB (storage compatibility `v1.5.0`) | Unified local warehouse readable by both `dbt-duckdb` (2.0.1) and `.venv` (1.5.6) |
| Mart Exports | `data/marts/` | CSV & Parquet | Validated mart outputs for Tableau, notebooks, and downstream QA |
| Statistical & Growth Analysis | `scripts/`, `notebooks/`, `reports/` | Python 3.12, pandas, scipy, statsmodels, matplotlib | EDA, funnel, cohorts, RFM, Cookie Cats A/B test |
| BI & Reporting | `tableau/`, `excel/`, `docs/` | Tableau specs/HTML preview, openpyxl, Markdown | Executive dashboards, profiling workbook, portfolio docs |
| QA & Audit | `tests/`, `reports/qa_audit_report.md` | pytest, dbt test, sqlfluff | Integrity, reconciliation, statistical recomputation, hygiene checks |

## 4. Storage Compatibility & Performance Notes

- **DuckDB Storage Version:** `~/.dbt/profiles.yml` sets `config_options: { storage_compatibility_version: 'v1.5.0' }` so `dbt-duckdb` (bundled DuckDB 2.0.1) produces a database file readable directly by `.venv` (`duckdb` 1.5.6).
- **Lambda Syntax:** DuckDB 2.0.1 requires `lambda x: ...` instead of deprecated `x -> ...` inside `LIST_FILTER`. Both `stg_ga4_events.sql` and `sql/*.sql` use `lambda x:` which is compatible with both DuckDB 1.5.6 and 2.0.1.
- **Avoiding Row Explosion:** `stg_ga4_events` extracts scalar `event_params` via `LIST_EXTRACT(LIST_FILTER(...), 1)` instead of `CROSS JOIN UNNEST(event_params)`, preserving the exact 4,295,584-row event grain without a ~15× memory blowup. Item-level expansion is isolated to `stg_ga4_items`.
- **BigQuery Equivalents:** `sql/bigquery_reference.sql` documents native BigQuery Standard SQL (`_TABLE_SUFFIX`, `PARSE_DATE`, `TIMESTAMP_MICROS`, scalar `UNNEST` subqueries, and `CROSS JOIN UNNEST(items)`).

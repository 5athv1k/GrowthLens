# GrowthLens — Source & Dimensional Data Model

Documentation of the verified source datasets and the implemented dbt star-schema dimensional model in `database/growthlens.duckdb` (`analytics_engineering/`).

## 1. Source Data Entities (Verified & Loaded)

### Entity A: GA4 E-commerce Event Export (`raw_ga4_events`)

- **Source:** `bigquery-public-data.ga4_obfuscated_sample_ecommerce` (read-only BigQuery Sandbox export)
- **Local raw files:** `data/raw/ga4/ga4_events_202011.parquet`, `ga4_events_202012.parquet`, `ga4_events_202101.parquet` (353.96 MB Snappy Parquet)
- **Date coverage:** 2020-11-01 to 2021-01-31 (92 contiguous calendar dates)
- **Volume:** **4,295,584 rows**, **270,154 distinct `user_pseudo_id`**, **17 distinct `event_name`**, **5,692 `purchase` events**, **$362,165.00** `purchase_revenue_in_usd`
- **Grain:** One row per event, with nested Arrow structs (`device`, `geo`, `traffic_source`, `ecommerce`, `user_ltv`, `privacy_info`, `app_info`, `event_dimensions`) and repeated arrays (`event_params`, `items`, `user_properties`).
- **Key limitation:** Pseudonymous `user_pseudo_id` (cookie/device level, not authenticated cross-device user ID); 3-month right-censored observation window; 450 purchase events with zero/null revenue and 906 with missing/not-set `transaction_id` in the obfuscated export.

### Entity B: Cookie Cats A/B Test (`raw_cookie_cats`)

- **Source:** `data/raw/experiments/cookie_cats.csv` (Tactile Entertainment, SHA-256 `5ab54d761fbddcd50de7b88e4eaf7837cba4569474f50c043a4d17ee342c46bd`)
- **Volume:** **90,189 rows**, **90,189 unique `userid`**, 0 missing values, 0 duplicates
- **Grain:** One row per player (`userid`)
- **Experiment arms:** `gate_30` control (44,700 players) vs `gate_40` treatment (45,489 players)
- **Key limitation:** Extreme outlier `userid=6390605` (`gate_30`, 49,854 rounds); **strictly independent** from GA4 — no join keys exist or are ever constructed.

## 2. Implemented dbt Dimensional Model (Star Schema + Business Marts)

```mermaid
erDiagram
    dim_date ||--o{ fct_events : "date_key"
    dim_date ||--o{ fct_sessions : "date_key"
    dim_date ||--o{ fct_transactions : "date_key"
    dim_date ||--o{ mart_executive_kpis : "date_day"
    dim_users ||--o{ fct_events : "user_pseudo_id"
    dim_users ||--o{ fct_sessions : "user_pseudo_id"
    dim_channels ||--o{ dim_users : "channel_key"
    dim_channels ||--o{ fct_sessions : "channel_key"
    fct_sessions ||--|{ fct_events : "session_key"
    dim_products {
        varchar item_id PK
        varchar item_name
        varchar item_category
        bigint item_views
        bigint units_sold
        double total_item_revenue_usd
    }
    stg_cookie_cats {
        bigint user_id PK
        varchar experiment_arm
        varchar arm_label
        bigint sum_gamerounds
        boolean retention_1
        boolean retention_7
    }
    mart_experiment_summary {
        varchar cohort_scope PK
        varchar experiment_arm PK
        bigint player_count
        double retention_1_rate
        double retention_7_rate
        double avg_gamerounds
    }
    stg_cookie_cats ||--o{ mart_experiment_summary : "aggregates (isolated)"
```

## 3. Model Inventory & Grains

| Layer | Model | Materialization | Grain | Primary Key |
|---|---|---|---|---|
| Staging | `stg_ga4_events` | view | 1 row per GA4 event | `event_sk` |
| Staging | `stg_ga4_items` | view | 1 row per `(event, item)` pair | (event + item) |
| Staging | `stg_cookie_cats` | view | 1 row per player | `user_id` |
| Intermediate | `int_ga4_sessions` | table | 1 row per session | `session_key` |
| Intermediate | `int_ga4_user_summary` | table | 1 row per visitor | `user_pseudo_id` |
| Intermediate | `int_ga4_funnel_events` | table | 1 row per `(grain, entity_id)` | `(grain, entity_id)` |
| Dimension | `dim_date` | table | 1 row per calendar day (92 rows) | `date_day` / `date_key` |
| Dimension | `dim_users` | table | 1 row per visitor (270,154 rows) | `user_pseudo_id` |
| Dimension | `dim_products` | table | 1 row per product (1,394 rows) | `item_id` |
| Dimension | `dim_channels` | table | 1 row per `(source, medium)` | `channel_key` |
| Fact | `fct_events` | table | 1 row per GA4 event (4,295,584 rows) | `event_sk` |
| Fact | `fct_sessions` | table | 1 row per session | `session_key` |
| Fact | `fct_transactions` | table | 1 row per deduplicated transaction | `transaction_key` |
| Mart | `mart_executive_kpis` | table | 1 row per day (92 rows) | `date_day` |
| Mart | `mart_funnel` | table | 1 row per `(grain, segment, step)` | composite |
| Mart | `mart_retention_cohorts` | table | 1 row per `(cohort_type, period, age)` | composite |
| Mart | `mart_rfm_segments` | table | 1 row per RFM segment | `rfm_segment` |
| Mart | `mart_acquisition` | table | 1 row per `(channel_group, device)` | composite |
| Mart | `mart_experiment_summary` | table | 1 row per `(cohort_scope, arm)` | composite |

## 4. Automated Data Quality & Reconciliation Tests

- **Generic dbt tests:** `unique`, `not_null`, `accepted_values`, and `relationships` across `sources.yml`, `staging/schema.yml`, `intermediate/schema.yml`, and `marts/schema.yml`.
- **Custom singular tests (`analytics_engineering/tests/`):**
  - `assert_event_count_reconciliation.sql` — `fct_events` count == `raw_ga4_events` count (4,295,584)
  - `assert_user_count_reconciliation.sql` — `dim_users` count == distinct `user_pseudo_id` (270,154)
  - `assert_revenue_reconciliation.sql` — `mart_executive_kpis` total revenue == `raw_ga4_events` purchase revenue ($362,165.00, tolerance $0.05)
  - `assert_cookie_cats_player_reconciliation.sql` — `mart_experiment_summary` (`all_players`) sum == `raw_cookie_cats` count (90,189)

## 5. Join Risks & Key Caveats

| Risk | Description | Mitigation |
|---|---|---|
| Pseudonymous user ID | `user_pseudo_id` is cookie/device scoped | Documented across all reports; cohorts framed as *first-observed-activity* |
| Missing `transaction_id` | Purchase events with blank/`(not set)` transaction IDs | `fct_transactions` assigns synthetic `missing_txn_<event_sk>` fallback and tracks `has_valid_transaction_id` |
| Repeated field explosion | `UNNEST(event_params)` multiplies row counts ~15–20× | Extracted via `LIST_FILTER` in `stg_ga4_events`; `UNNEST(items)` isolated to `stg_ga4_items` |
| Cross-dataset mixing | GA4 and Cookie Cats have unrelated populations | Enforced by separate staging/mart models and zero cross-source refs |

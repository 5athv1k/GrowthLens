# Dataset Acquisition Log

Project: GrowthLens
Phase: Phase 3 - Business Requirements & Real-World Dataset Acquisition (COMPLETE)

## Acquisition entries

### 1. Cookie Cats A/B Test Dataset

| Attribute | Value |
|---|---|
| Dataset | cookie_cats.csv |
| Source URL | https://raw.githubusercontent.com/ryanschaub/Mobile-Games-A-B-Testing-with-Cookie-Cats/master/cookie_cats.csv |
| Original source | Kaggle: Mobile Games A/B Testing with Cookie Cats (DataCamp project 184) |
| Developer | Tactile Entertainment |
| Local path | `data/raw/experiments/cookie_cats.csv` |
| Acquired at (UTC) | 2026-12-25T22:01:00Z |
| Size (bytes) | 2,707,297 (~2.58 MiB / 2.71 MB) |
| SHA-256 | `5ab54d761fbddcd50de7b88e4eaf7837cba4569474f50c043a4d17ee342c46bd` |
| Row count | 90,189 |
| Columns | `userid`, `version`, `sum_gamerounds`, `retention_1`, `retention_7` |
| Authentication required | No |
| Status | **ACQUIRED & VERIFIED** |

Verification: File downloaded via curl, SHA-256 checksum computed, row count verified (90,190 lines including header = 90,189 data rows, 90,189 unique `userid`, 0 nulls, 0 exact duplicates).

### 2. GA4 E-commerce Sample Dataset (BigQuery Sandbox)

| Attribute | Value |
|---|---|
| Dataset | `bigquery-public-data.ga4_obfuscated_sample_ecommerce` |
| GCP Project | `radiant-octane-471913-t2` (BigQuery Sandbox, location `US`, read-only) |
| Source URL | https://developers.google.com/analytics/bigquery/web-ecommerce-demo-dataset |
| Table count | 92 daily sharded tables (`events_20201101` .. `events_20210131`) |
| Date coverage | `20201101` to `20210131` (92 distinct dates) |
| Dry-run bytes processed | 3,583,657,854 bytes (3.584 GB) |
| Format | Snappy-compressed Parquet (PyArrow, exact nested Arrow schema preserved) |
| Total rows | **4,295,584** |
| Distinct `user_pseudo_id` | **270,154** |
| Distinct `event_name` | **17** |
| Purchase events / revenue | **5,692** purchase events / **$362,165.00** USD (`ecommerce.purchase_revenue_in_usd`) |
| Total local size | 371,152,703 bytes (**353.96 MB**) |
| Acquired at (UTC) | 2026-12-25T17:09:38Z |
| Manifest | `data/metadata/ga4_acquisition_manifest.json` |
| Status | **ACQUIRED & VERIFIED** |

#### Monthly Chunk Breakdown

| Month | Local Path | Rows | Dates | Size (Bytes) | Size (MB) | Dry-Run (GB) | SHA-256 |
|---|---|---:|---:|---:|---:|---:|---|
| 202011 | `data/raw/ga4/ga4_events_202011.parquet` | 1,472,712 | 30 | 123,848,452 | 118.11 | 1.178 | `c467ba7220ec65709b4be99a5e422c3ed163252fddd30213cc7ec131d2036c58` |
| 202012 | `data/raw/ga4/ga4_events_202012.parquet` | 1,612,725 | 31 | 144,436,908 | 137.75 | 1.448 | `41a29236e232334a58dae0411322cb0e43209484f8c9ab772e4fab3f78ca7340` |
| 202101 | `data/raw/ga4/ga4_events_202101.parquet` | 1,210,147 | 31 | 102,867,343 | 98.10 | 0.957 | `2d17950d0d85f4a6ed93d916bb3017fbf182fddfeaede8c621b0d670c845ed22` |
| **Total** | `data/raw/ga4/ga4_events_*.parquet` | **4,295,584** | **92** | **371,152,703** | **353.96** | **3.584** | Verified via DuckDB + PyArrow |

#### Acquisition Engineering Notes

- Initial single-query `job.to_dataframe()` run was terminated because converting 4.3M deeply nested structs into pandas objects was slow and memory-heavy.
- `scripts/acquire_ga4.py` was refactored to query in 3 monthly chunks using `job.to_arrow(create_bqstorage_client=True)` and write Snappy-compressed Parquet directly, preserving the exact nested GA4 schema (`event_params`, `items`, `device`, `geo`, `traffic_source`, `ecommerce`, etc.).
- During chunk 3 (`202101`), an initial write suffered footer corruption from a concurrent run collision; the partial file was deleted and `ga4_events_202101.parquet` was cleanly re-acquired and verified end-to-end with PyArrow and DuckDB (`4,295,584` total rows, `92` distinct dates).

## Data integrity

- No synthetic data generated
- No fabricated records
- SHA-256 checksums recorded for all acquired files
- Raw source files preserved without destructive transformation
- GA4 and experiment datasets remain strictly independent (no joining)

## Credentials

- No service account keys created
- No credentials committed to repository
- `.gitignore` excludes `.env`, `credentials.json`, `service_account.json`, `*.key`, `*.pem`
- No paid billing activated (BigQuery Sandbox only)

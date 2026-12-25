# GrowthLens — Dataset Sources & Provenance

Complete provenance registry for all real-world datasets used in GrowthLens.

---

## 1. GA4 Obfuscated Sample E-commerce Dataset

| Attribute | Value |
|---|---|
| **Official Name** | Google Analytics 4 Obfuscated Sample E-commerce |
| **BigQuery Table Pattern** | `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_YYYYMMDD` |
| **Source Documentation** | https://developers.google.com/analytics/bigquery/web-ecommerce-demo-dataset |
| **Schema Reference** | https://developers.google.com/analytics/bigquery/event-schema |
| **GCP Project (Read-Only)** | `radiant-octane-471913-t2` (BigQuery Sandbox, **no paid billing**) |
| **Date Coverage** | `2020-11-01` to `2021-01-31` (92 daily tables) |
| **Total Rows** | **4,295,584** events |
| **Distinct Users** | **270,154** `user_pseudo_id` |
| **Total Storage (Local Parquet)** | **353.96 MB** (371,152,703 bytes) |
| **BigQuery Dry-Run Scan** | 3.584 GB |
| **Acquisition Manifest** | `data/metadata/ga4_acquisition_manifest.json` |

### Verified Local Parquet Files (`data/raw/ga4/`)

| File | Rows | Dates | Size | SHA-256 |
|---|---:|---:|---:|---|
| `ga4_events_202011.parquet` | 1,472,712 | 30 (`20201101`–`20201130`) | 118.11 MB | `c467ba7220ec65709b4be99a5e422c3ed163252fddd30213cc7ec131d2036c58` |
| `ga4_events_202012.parquet` | 1,612,725 | 31 (`20201201`–`20201231`) | 137.75 MB | `41a29236e232334a58dae0411322cb0e43209484f8c9ab772e4fab3f78ca7340` |
| `ga4_events_202101.parquet` | 1,210,147 | 31 (`20210101`–`20210131`) | 98.10 MB | `2d17950d0d85f4a6ed93d916bb3017fbf182fddfeaede8c621b0d670c845ed22` |

---

## 2. Cookie Cats Mobile Game A/B Test Dataset

| Attribute | Value |
|---|---|
| **Official Name** | Mobile Games A/B Testing with Cookie Cats |
| **Developer / Domain** | Tactile Entertainment (mobile casual puzzle game) |
| **Original Source** | Kaggle / DataCamp Project 184 |
| **Download Mirror** | `https://raw.githubusercontent.com/ryanschaub/Mobile-Games-A-B-Testing-with-Cookie-Cats/master/cookie_cats.csv` |
| **Local File** | `data/raw/experiments/cookie_cats.csv` |
| **Rows** | **90,189** players (90,189 unique `userid`) |
| **Columns** | `userid`, `version`, `sum_gamerounds`, `retention_1`, `retention_7` |
| **Size** | 2,707,297 bytes (~2.7 MB) |
| **SHA-256** | `5ab54d761fbddcd50de7b88e4eaf7837cba4569474f50c043a4d17ee342c46bd` |
| **License / Use** | Public educational/portfolio dataset |

---

## 3. Independence Guarantee

The GA4 E-commerce dataset and the Cookie Cats A/B Test dataset come from different companies, domains, schemas, and time periods. **They are never joined** in SQL, dbt, Python, Excel, or Tableau.

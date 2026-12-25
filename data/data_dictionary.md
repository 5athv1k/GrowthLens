# GrowthLens - Data Dictionary

Data dictionary for all acquired and planned datasets. Separate sections for GA4 e-commerce data and the Cookie Cats experiment dataset.

**Field status key:**
- **Verified** = field confirmed in acquired data or official schema documentation
- **Expected** = field documented in official GA4 schema but data not yet acquired

---

## Part 1: GA4 E-commerce Sample Dataset

**Source:** `bigquery-public-data.ga4_obfuscated_sample_ecommerce`
**Source URL:** https://developers.google.com/analytics/bigquery/web-ecommerce-demo-dataset
**Schema URL:** https://developers.google.com/analytics/bigquery/event-schema
**Table pattern:** `events_YYYYMMDD`
**Date coverage:** 2020-11-01 to 2021-01-31
**Acquisition status:** ACQUIRED & VERIFIED (BigQuery Sandbox, 92 daily tables, 4,295,584 rows, 270,154 distinct `user_pseudo_id`, 353.96 MB Snappy Parquet in `data/raw/ga4/ga4_events_*.parquet`)
**Schema status:** Verified against acquired Parquet files (`data/metadata/schema_inspection_report.json`)

### Event-Level Fields

| Dataset | Table | Column path | Data type | Description | Example | Nullable | Grain | Unit | Key type | Analytics usage | Limitations |
|---|---|---|---|---|---|---|---|---|---|---|---|
| GA4 | events_* | event_date | STRING | Date event logged (YYYYMMDD) | 20201215 | YES | Event | Date | Dimension | Date filtering, time series | Placeholder values possible |
| GA4 | events_* | event_timestamp | INTEGER | Time in microseconds UTC | 1608000000000000 | YES | Event | Microsecond | Dimension | Event ordering, sessionization | Multiple events can share timestamp |
| GA4 | events_* | event_name | STRING | Name of the event | page_view | YES | Event | Categorical | Dimension | Funnel analysis, event counts | Limited to GA4 event taxonomy |
| GA4 | events_* | event_value_in_usd | FLOAT | Currency-converted value in USD | 29.99 | YES | Event | USD | Measure | Revenue analysis | Only for events with value parameter |
| GA4 | events_* | user_pseudo_id | STRING | Pseudonymous user ID | 1234567890.1234567890 | YES | Event | Identifier | Primary key | User-level aggregation | Not a true user ID (device/cookie-based) |
| GA4 | events_* | user_id | STRING | Authenticated user ID | user_12345 | YES | Event | Identifier | Foreign key | Cross-device user analysis | Only populated when user_id is set |
| GA4 | events_* | platform | STRING | Data stream platform | Web | YES | Event | Categorical | Dimension | Platform comparison | Web, IOS, or Android |
| GA4 | events_* | stream_id | STRING | Data stream ID | 123456789 | YES | Event | Identifier | Dimension | Stream-level analysis | N/A |
| GA4 | events_* | is_active_user | BOOLEAN | Active in calendar day | TRUE | YES | Daily | Boolean | Dimension | Active user counts | Only in daily tables |

### User Fields

| Dataset | Table | Column path | Data type | Description | Example | Nullable | Grain | Unit | Key type | Analytics usage | Limitations |
|---|---|---|---|---|---|---|---|---|---|---|---|
| GA4 | events_* | user_first_touch_timestamp | INTEGER | First app open/site visit time | 1606780800000000 | YES | User | Microsecond | Dimension | Cohort start date | Only first touch |
| GA4 | events_* | privacy_info.ads_storage | STRING | Ad targeting enabled | Yes | YES | User | Categorical | Dimension | Privacy segmentation | Yes/No/Unset values |
| GA4 | events_* | privacy_info.analytics_storage | STRING | Analytics storage enabled | Yes | YES | User | Categorical | Dimension | Privacy segmentation | Yes/No/Unset values |
| GA4 | events_* | user_ltv.revenue | FLOAT | Lifetime value revenue | 149.99 | YES | User | USD | Measure | Customer value analysis | Not in intraday tables |
| GA4 | events_* | user_ltv.currency | STRING | Lifetime value currency | USD | YES | User | Categorical | Dimension | Currency segmentation | Not in intraday tables |

### Device Fields

| Dataset | Table | Column path | Data type | Description | Example | Nullable | Grain | Unit | Key type | Analytics usage | Limitations |
|---|---|---|---|---|---|---|---|---|---|---|---|
| GA4 | events_* | device.category | STRING | Device category | mobile | YES | Event | Categorical | Dimension | Device conversion analysis | mobile/tablet/desktop |
| GA4 | events_* | device.mobile_brand_name | STRING | Device brand | Apple | YES | Event | Categorical | Dimension | Brand analysis | N/A |
| GA4 | events_* | device.mobile_model_name | STRING | Device model | iPhone | YES | Event | Categorical | Dimension | Model analysis | N/A |
| GA4 | events_* | device.operating_system | STRING | Operating system | iOS | YES | Event | Categorical | Dimension | OS analysis | N/A |
| GA4 | events_* | device.operating_system_version | STRING | OS version | 14.2 | YES | Event | Categorical | Dimension | OS version analysis | N/A |
| GA4 | events_* | device.language | STRING | OS language | en | YES | Event | Categorical | Dimension | Language analysis | N/A |
| GA4 | events_* | device.web_info.browser | STRING | Browser name | Chrome | YES | Event | Categorical | Dimension | Browser analysis | Web only |

### Geo Fields

| Dataset | Table | Column path | Data type | Description | Example | Nullable | Grain | Unit | Key type | Analytics usage | Limitations |
|---|---|---|---|---|---|---|---|---|---|---|---|
| GA4 | events_* | geo.continent | STRING | Continent | North America | YES | Event | Categorical | Dimension | Regional analysis | IP-based |
| GA4 | events_* | geo.country | STRING | Country | United States | YES | Event | Categorical | Dimension | Country analysis | IP-based |
| GA4 | events_* | geo.region | STRING | Region | CA | YES | Event | Categorical | Dimension | Regional analysis | IP-based |
| GA4 | events_* | geo.city | STRING | City | San Francisco | YES | Event | Categorical | Dimension | City analysis | IP-based |

### Traffic Source Fields

| Dataset | Table | Column path | Data type | Description | Example | Nullable | Grain | Unit | Key type | Analytics usage | Limitations |
|---|---|---|---|---|---|---|---|---|---|---|---|
| GA4 | events_* | traffic_source.source | STRING | First acquisition network | google | YES | User | Categorical | Dimension | Acquisition analysis | First-touch only |
| GA4 | events_* | traffic_source.medium | STRING | First acquisition medium | organic | YES | User | Categorical | Dimension | Channel analysis | First-touch only |
| GA4 | events_* | traffic_source.name | STRING | First acquisition campaign | (direct) | YES | User | Categorical | Dimension | Campaign analysis | First-touch only |
| GA4 | events_* | collected_traffic_source.manual_source | STRING | UTM source | newsletter | YES | Event | Categorical | Dimension | Campaign tracking | Event-level, UTM-dependent |
| GA4 | events_* | collected_traffic_source.manual_medium | STRING | UTM medium | email | YES | Event | Categorical | Dimension | Channel tracking | Event-level, UTM-dependent |
| GA4 | events_* | collected_traffic_source.manual_campaign_name | STRING | UTM campaign | summer_sale | YES | Event | Categorical | Dimension | Campaign tracking | Event-level, UTM-dependent |
| GA4 | events_* | collected_traffic_source.gclid | STRING | Google click ID | ABC123 | YES | Event | Identifier | Dimension | Google Ads joining | Requires Google Ads transfer |

### Ecommerce Fields

| Dataset | Table | Column path | Data type | Description | Example | Nullable | Grain | Unit | Key type | Analytics usage | Limitations |
|---|---|---|---|---|---|---|---|---|---|---|---|
| GA4 | events_* | ecommerce.transaction_id | STRING | Transaction ID | T12345 | YES | Event | Identifier | Foreign key | Transaction analysis | Purchase events only |
| GA4 | events_* | ecommerce.purchase_revenue_in_usd | FLOAT | Purchase revenue in USD | 89.99 | YES | Event | USD | Measure | Revenue analysis | Purchase events only |
| GA4 | events_* | ecommerce.purchase_revenue | FLOAT | Purchase revenue local currency | 89.99 | YES | Event | Local currency | Measure | Revenue analysis | Purchase events only |
| GA4 | events_* | ecommerce.total_item_quantity | INTEGER | Total items in event | 2 | YES | Event | Quantity | Measure | Basket analysis | Ecommerce events only |
| GA4 | events_* | ecommerce.unique_items | INTEGER | Unique items count | 2 | YES | Event | Quantity | Measure | Basket analysis | Ecommerce events only |
| GA4 | events_* | ecommerce.shipping_value_in_usd | FLOAT | Shipping cost in USD | 5.99 | YES | Event | USD | Measure | Shipping analysis | N/A |
| GA4 | events_* | ecommerce.tax_value_in_usd | FLOAT | Tax value in USD | 7.20 | YES | Event | USD | Measure | Tax analysis | N/A |

### Items Fields (Repeated)

| Dataset | Table | Column path | Data type | Description | Example | Nullable | Grain | Unit | Key type | Analytics usage | Limitations |
|---|---|---|---|---|---|---|---|---|---|---|---|
| GA4 | events_* | items.item_id | STRING | Item ID | GOOG-123 | YES | Item | Identifier | Foreign key | Product analysis | Repeated; requires UNNEST |
| GA4 | events_* | items.item_name | STRING | Item name | Google T-Shirt | YES | Item | Categorical | Dimension | Product analysis | Repeated; requires UNNEST |
| GA4 | events_* | items.item_brand | STRING | Item brand | Google | YES | Item | Categorical | Dimension | Brand analysis | Repeated; requires UNNEST |
| GA4 | events_* | items.item_category | STRING | Item category | Apparel | YES | Item | Categorical | Dimension | Category analysis | Repeated; requires UNNEST |
| GA4 | events_* | items.price_in_usd | FLOAT | Item price in USD | 29.99 | YES | Item | USD | Measure | Product revenue | Repeated; requires UNNEST |
| GA4 | events_* | items.price | FLOAT | Item price local currency | 29.99 | YES | Item | Local currency | Measure | Product revenue | Repeated; requires UNNEST |
| GA4 | events_* | items.quantity | INTEGER | Item quantity | 1 | YES | Item | Quantity | Measure | Basket analysis | Repeated; requires UNNEST |
| GA4 | events_* | items.item_revenue_in_usd | FLOAT | Item revenue in USD | 29.99 | YES | Item | USD | Measure | Product revenue | Purchase events only |
| GA4 | events_* | items.coupon | STRING | Coupon code | SAVE20 | YES | Item | Categorical | Dimension | Promotion analysis | Repeated; requires UNNEST |
| GA4 | events_* | items.item_list_name | STRING | Item list name | Related Products | YES | Item | Categorical | Dimension | Merchandising analysis | Repeated; requires UNNEST |

### Event Params Fields (Repeated)

| Dataset | Table | Column path | Data type | Description | Example | Nullable | Grain | Unit | Key type | Analytics usage | Limitations |
|---|---|---|---|---|---|---|---|---|---|---|---|
| GA4 | events_* | event_params.key | STRING | Parameter key | ga_session_id | YES | Event | Categorical | Dimension | Sessionization | Repeated; requires UNNEST |
| GA4 | events_* | event_params.value.string_value | STRING | Parameter string value | 12345 | YES | Event | Varies | Dimension | Parameter analysis | Repeated; requires UNNEST |
| GA4 | events_* | event_params.value.int_value | INTEGER | Parameter int value | 1 | YES | Event | Varies | Measure | Parameter analysis | Repeated; requires UNNEST |

### Obfuscation Notes (Verified in Acquired Data)

- Certain fields contain placeholder values including `<Other>`, `(data deleted)`, `(direct)`, `(none)`, and `(not set)`.
- `traffic_source.source = 'shop.googlemerchandisestore.com'` (`referral`) appears as self-referral traffic (365,774 events, 26,065 users).
- `user_id` is 100% null across all 4,295,584 rows (only pseudonymous `user_pseudo_id` is populated).
- `platform` is 100% `WEB` (no iOS/Android app streams in this export).
- 906 of 5,692 `purchase` events have missing/`(not set)` `transaction_id`, and 450 have `purchase_revenue_in_usd = 0.0`.
- Internal consistency may be somewhat limited due to obfuscation; not comparable to Google Analytics Demo Account (different data).

---

## Part 2: Cookie Cats A/B Test Dataset

**Source:** `data/raw/experiments/cookie_cats.csv`
**Original source:** Kaggle - Mobile Games A/B Testing with Cookie Cats (DataCamp project 184)
**Developer:** Tactile Entertainment
**Local path:** data/raw/experiments/cookie_cats.csv
**Size:** 2,707,297 bytes (~2.7 MB)
**SHA-256:** 5ab54d761fbddcd50de7b88e4eaf7837cba4569474f50c043a4d17ee342c46bd
**Row count:** 90,189
**Acquisition status:** ACQUIRED
**All fields below are Verified (from acquired data)**

| Dataset | Table | Column path | Data type | Description | Example | Nullable | Grain | Unit | Key type | Analytics usage | Limitations |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Cookie Cats | cookie_cats.csv | userid | INTEGER | Unique player identifier | 116 | NO | Player | Identifier | Primary key | Randomization unit, grouping | No user-level covariates |
| Cookie Cats | cookie_cats.csv | version | STRING | Experiment arm | gate_30 | NO | Player | Categorical | Dimension | Control vs treatment | Only two values: gate_30, gate_40 |
| Cookie Cats | cookie_cats.csv | sum_gamerounds | INTEGER | Game rounds in first 14 days | 3 | NO | Player | Count | Measure | Engagement analysis | Accumulated over same window as retention |
| Cookie Cats | cookie_cats.csv | retention_1 | BOOLEAN | Returned 1 day after install | True | NO | Player | Boolean | Measure | Day-1 retention analysis | Binary outcome |
| Cookie Cats | cookie_cats.csv | retention_7 | BOOLEAN | Returned 7 days after install | False | NO | Player | Boolean | Measure | Day-7 retention analysis | Primary outcome |

### Experiment Design

| Attribute | Value |
|---|---|
| Experiment name | Cookie Cats gate move |
| Developer | Tactile Entertainment |
| Control group | gate_30 (gate at level 30) |
| Treatment group | gate_40 (gate at level 40) |
| Intervention | First progression gate moved from level 30 to level 40 |
| Randomization unit | Individual player (userid) |
| Primary outcome | retention_7 (day-7 retention) |
| Secondary outcomes | retention_1 (day-1 retention), sum_gamerounds (14-day rounds) |
| Observation window | First 14 days after install |
| Sample size | 90,189 players (~50/50 split) |
| Independence | Standalone case study; never joined with GA4 data |

### Limitations

- No user-level covariates (device, geography, spend, prior experience)
- No timestamps beyond the 14-day observation window
- sum_gamerounds accumulated over same window used to define retention (definitional overlap)
- Single experiment; findings may not generalize to other games or time periods
- Very small effects can reach statistical significance with n≈90k; effect sizes matter more than p-values

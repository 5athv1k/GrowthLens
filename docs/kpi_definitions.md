# GrowthLens - KPI Definitions

Metric definitions for the GrowthLens analytics initiative. Every KPI is traceable to verified source fields in the acquired GA4 E-commerce (`4,295,584` events, `2020-11-01`–`2021-01-31`) and Cookie Cats (`90,189` players) datasets. All KPIs marked **Fully supported** are calculated and reconciled across SQL/DuckDB, dbt marts, Python scripts, and Tableau extracts.

**Feasibility key:**
- **Fully supported** = all required fields verified in acquired data and calculated in analytical outputs
- **Partially supported** = fields exist in source schema but coverage/quality is incomplete
- **Not supported** = required fields not available in any acquired dataset (e.g., CAC, ROAS, ROI — no ad cost data)

---

## A. Executive KPIs

### A1. Unique Observed Users

| Attribute | Value |
|---|---|
| KPI name | Unique Observed Users |
| Business definition | Count of distinct users (user_pseudo_id) with at least one event during the reporting period |
| Proposed formula | COUNT(DISTINCT user_pseudo_id) |
| Numerator | Distinct user_pseudo_id values |
| Denominator | N/A |
| Required fields | user_pseudo_id, event_date |
| Unit of measurement | Count of users |
| Analytical grain | User-level |
| Reporting period | Daily, weekly, monthly |
| Eligibility and exclusions | All events; no exclusions |
| Source dataset | GA4 (bigquery-public-data.ga4_obfuscated_sample_ecommerce) |
| Interpretation | Total reach of the platform during the period |
| Known limitations | user_pseudo_id is pseudonymous; one person on multiple devices counts multiple times |
| Feasibility status | Fully supported |

### A2. Sessions

| Attribute | Value |
|---|---|
| KPI name | Sessions |
| Business definition | Count of distinct sessions (derived from ga_session_id event parameter) during the reporting period |
| Proposed formula | COUNT(DISTINCT ga_session_id) |
| Numerator | Distinct ga_session_id values from event_params |
| Denominator | N/A |
| Required fields | event_params (key = ga_session_id), event_date |
| Unit of measurement | Count of sessions |
| Analytical grain | Session-level |
| Reporting period | Daily, weekly, monthly |
| Eligibility and exclusions | All sessions; session defined by GA4 sessionization (30-minute inactivity) |
| Source dataset | GA4 |
| Interpretation | Volume of user visits to the platform |
| Known limitations | ga_session_id is in repeated event_params; requires UNNEST; session boundary logic is GA4-defined |
| Feasibility status | Fully supported |

### A3. Transactions

| Attribute | Value |
|---|---|
| KPI name | Transactions |
| Business definition | Count of distinct transactions (ecommerce.transaction_id) where event_name is purchase or in_app_purchase |
| Proposed formula | COUNT(DISTINCT ecommerce.transaction_id) |
| Numerator | Distinct ecommerce.transaction_id values |
| Denominator | N/A |
| Required fields | ecommerce.transaction_id, event_name |
| Unit of measurement | Count of transactions |
| Analytical grain | Transaction-level |
| Reporting period | Daily, weekly, monthly |
| Eligibility and exclusions | Only purchase/in_app_purchase events with non-null transaction_id |
| Source dataset | GA4 |
| Interpretation | Volume of completed purchases |
| Known limitations | transaction_id only populated on purchase events; duplicate transaction_id across events possible |
| Feasibility status | Fully supported |

### A4. Observed Purchase Revenue

| Attribute | Value |
|---|---|
| KPI name | Observed Purchase Revenue |
| Business definition | Sum of ecommerce.purchase_revenue_in_usd for purchase events |
| Proposed formula | SUM(ecommerce.purchase_revenue_in_usd) |
| Numerator | Sum of purchase_revenue_in_usd values |
| Denominator | N/A |
| Required fields | ecommerce.purchase_revenue_in_usd, event_name |
| Unit of measurement | USD |
| Analytical grain | Event-level (aggregated to period) |
| Reporting period | Daily, weekly, monthly |
| Eligibility and exclusions | Only purchase/in_app_purchase events |
| Source dataset | GA4 |
| Interpretation | Total revenue observed from purchases during the period |
| Known limitations | Revenue is in USD (converted); obfuscated data may have placeholder values |
| Feasibility status | Fully supported |

### A5. Average Order Value (AOV)

| Attribute | Value |
|---|---|
| KPI name | Average Order Value |
| Business definition | Observed purchase revenue divided by number of transactions |
| Proposed formula | SUM(ecommerce.purchase_revenue_in_usd) / COUNT(DISTINCT ecommerce.transaction_id) |
| Numerator | Observed purchase revenue |
| Denominator | Transaction count |
| Required fields | ecommerce.purchase_revenue_in_usd, ecommerce.transaction_id |
| Unit of measurement | USD per transaction |
| Analytical grain | Period-level |
| Reporting period | Daily, weekly, monthly |
| Eligibility and exclusions | Only transactions with non-null revenue and transaction_id |
| Source dataset | GA4 |
| Interpretation | Average revenue per completed purchase |
| Known limitations | Dependent on Transactions KPI being accurate |
| Feasibility status | Fully supported |

### A6. User Purchase Conversion Rate

| Attribute | Value |
|---|---|
| KPI name | User Purchase Conversion Rate |
| Business definition | Percentage of unique observed users who completed at least one purchase during the period |
| Proposed formula | COUNT(DISTINCT CASE WHEN event_name IN ('purchase','in_app_purchase') THEN user_pseudo_id END) / COUNT(DISTINCT user_pseudo_id) |
| Numerator | Distinct users with at least one purchase event |
| Denominator | All distinct observed users |
| Required fields | user_pseudo_id, event_name |
| Unit of measurement | Percentage |
| Analytical grain | User-level |
| Reporting period | Daily, weekly, monthly |
| Eligibility and exclusions | All users with at least one event |
| Source dataset | GA4 |
| Interpretation | Proportion of visitors who become purchasers |
| Known limitations | User-level conversion (not session-level); a user purchasing once counts as converted |
| Feasibility status | Fully supported |

### A7. Session Purchase Conversion Rate

| Attribute | Value |
|---|---|
| KPI name | Session Purchase Conversion Rate |
| Business definition | Percentage of sessions that contain at least one purchase event |
| Proposed formula | COUNT(DISTINCT CASE WHEN event_name IN ('purchase','in_app_purchase') THEN ga_session_id END) / COUNT(DISTINCT ga_session_id) |
| Numerator | Distinct sessions with at least one purchase |
| Denominator | All distinct sessions |
| Required fields | ga_session_id (from event_params), event_name |
| Unit of measurement | Percentage |
| Analytical grain | Session-level |
| Reporting period | Daily, weekly, monthly |
| Eligibility and exclusions | All sessions |
| Source dataset | GA4 |
| Interpretation | Proportion of visits that result in a purchase |
| Known limitations | Session definition depends on GA4 sessionization |
| Feasibility status | Fully supported |

### A8. Revenue per Observed User

| Attribute | Value |
|---|---|
| KPI name | Revenue per Observed User |
| Business definition | Observed purchase revenue divided by unique observed users |
| Proposed formula | SUM(ecommerce.purchase_revenue_in_usd) / COUNT(DISTINCT user_pseudo_id) |
| Numerator | Observed purchase revenue |
| Denominator | Unique observed users |
| Required fields | ecommerce.purchase_revenue_in_usd, user_pseudo_id |
| Unit of measurement | USD per user |
| Analytical grain | Period-level |
| Reporting period | Daily, weekly, monthly |
| Eligibility and exclusions | All observed users |
| Source dataset | GA4 |
| Interpretation | Average revenue generated per user (including non-purchasers) |
| Known limitations | Includes non-purchasing users in denominator |
| Feasibility status | Fully supported |

### A9. Repeat Purchaser Rate

| Attribute | Value |
|---|---|
| KPI name | Repeat Purchaser Rate |
| Business definition | Percentage of purchasers who completed more than one transaction during the period |
| Proposed formula | COUNT(DISTINCT user_pseudo_id having >1 transaction) / COUNT(DISTINCT user_pseudo_id having >=1 transaction) |
| Numerator | Distinct users with 2+ transactions |
| Denominator | Distinct users with 1+ transactions |
| Required fields | user_pseudo_id, ecommerce.transaction_id |
| Unit of measurement | Percentage |
| Analytical grain | User-level |
| Reporting period | Daily, weekly, monthly |
| Eligibility and exclusions | Only purchasers |
| Source dataset | GA4 |
| Interpretation | Loyalty / repeat purchase behavior |
| Known limitations | Limited by observation window; users with one transaction near end of window may be misclassified |
| Feasibility status | Fully supported |

---

## B. Funnel KPIs

**Funnel definition:** User-level funnel. Events ordered: page_view → view_item → add_to_cart → begin_checkout → purchase. A user converts at a stage if they performed that event at any point during the period. Funnel completion requires all prior stages.

**Deduplication rule:** A user counts once per stage (distinct user_pseudo_id per stage). Conversion windows are period-bound (not session-bound).

### B1. Product-View Users

| Attribute | Value |
|---|---|
| KPI name | Product-View Users |
| Business definition | Distinct users with at least one view_item event |
| Proposed formula | COUNT(DISTINCT user_pseudo_id) WHERE event_name = 'view_item' |
| Numerator | Distinct users viewing an item |
| Denominator | N/A |
| Required fields | user_pseudo_id, event_name |
| Unit of measurement | Count of users |
| Analytical grain | User-level |
| Reporting period | Daily, weekly, monthly |
| Eligibility and exclusions | All users |
| Source dataset | GA4 |
| Interpretation | Users who browsed products |
| Known limitations | view_item is an ecommerce event; may not fire on all product views |
| Feasibility status | Fully supported |

### B2. Add-to-Cart Users

| Attribute | Value |
|---|---|
| KPI name | Add-to-Cart Users |
| Business definition | Distinct users with at least one add_to_cart event |
| Proposed formula | COUNT(DISTINCT user_pseudo_id) WHERE event_name = 'add_to_cart' |
| Numerator | Distinct users adding to cart |
| Denominator | N/A |
| Required fields | user_pseudo_id, event_name |
| Unit of measurement | Count of users |
| Analytical grain | User-level |
| Reporting period | Daily, weekly, monthly |
| Eligibility and exclusions | All users |
| Source dataset | GA4 |
| Interpretation | Users who added items to cart |
| Known limitations | N/A |
| Feasibility status | Fully supported |

### B3. Checkout Users

| Attribute | Value |
|---|---|
| KPI name | Checkout Users |
| Business definition | Distinct users with at least one begin_checkout event |
| Proposed formula | COUNT(DISTINCT user_pseudo_id) WHERE event_name = 'begin_checkout' |
| Numerator | Distinct users beginning checkout |
| Denominator | N/A |
| Required fields | user_pseudo_id, event_name |
| Unit of measurement | Count of users |
| Analytical grain | User-level |
| Reporting period | Daily, weekly, monthly |
| Eligibility and exclusions | All users |
| Source dataset | GA4 |
| Interpretation | Users who entered checkout flow |
| Known limitations | N/A |
| Feasibility status | Fully supported |

### B4. Purchase Users

| Attribute | Value |
|---|---|
| KPI name | Purchase Users |
| Business definition | Distinct users with at least one purchase/in_app_purchase event |
| Proposed formula | COUNT(DISTINCT user_pseudo_id) WHERE event_name IN ('purchase','in_app_purchase') |
| Numerator | Distinct users purchasing |
| Denominator | N/A |
| Required fields | user_pseudo_id, event_name |
| Unit of measurement | Count of users |
| Analytical grain | User-level |
| Reporting period | Daily, weekly, monthly |
| Eligibility and exclusions | All users |
| Source dataset | GA4 |
| Interpretation | Users who completed a purchase |
| Known limitations | N/A |
| Feasibility status | Fully supported |

### B5. Product-View-to-Cart Conversion

| Attribute | Value |
|---|---|
| KPI name | Product-View-to-Cart Conversion |
| Business definition | Percentage of product-view users who also added to cart |
| Proposed formula | Add-to-Cart Users / Product-View Users |
| Numerator | Add-to-cart users |
| Denominator | Product-view users |
| Required fields | event_name (view_item, add_to_cart), user_pseudo_id |
| Unit of measurement | Percentage |
| Analytical grain | Period-level |
| Reporting period | Daily, weekly, monthly |
| Eligibility and exclusions | Users with at least one product view |
| Source dataset | GA4 |
| Interpretation | Cart addition rate among browsers |
| Known limitations | User-level (not session-level); does not require same-session conversion |
| Feasibility status | Fully supported |

### B6. Cart-to-Checkout Conversion

| Attribute | Value |
|---|---|
| KPI name | Cart-to-Checkout Conversion |
| Business definition | Percentage of add-to-cart users who also began checkout |
| Proposed formula | Checkout Users / Add-to-Cart Users |
| Numerator | Checkout users |
| Denominator | Add-to-cart users |
| Required fields | event_name (add_to_cart, begin_checkout), user_pseudo_id |
| Unit of measurement | Percentage |
| Analytical grain | Period-level |
| Reporting period | Daily, weekly, monthly |
| Eligibility and exclusions | Users with at least one add-to-cart |
| Source dataset | GA4 |
| Interpretation | Checkout initiation rate among cart users |
| Known limitations | User-level; does not require same-session conversion |
| Feasibility status | Fully supported |

### B7. Checkout-to-Purchase Conversion

| Attribute | Value |
|---|---|
| KPI name | Checkout-to-Purchase Conversion |
| Business definition | Percentage of checkout users who also completed a purchase |
| Proposed formula | Purchase Users / Checkout Users |
| Numerator | Purchase users |
| Denominator | Checkout users |
| Required fields | event_name (begin_checkout, purchase), user_pseudo_id |
| Unit of measurement | Percentage |
| Analytical grain | Period-level |
| Reporting period | Daily, weekly, monthly |
| Eligibility and exclusions | Users with at least one checkout |
| Source dataset | GA4 |
| Interpretation | Purchase completion rate among checkout entrants |
| Known limitations | User-level; does not require same-session conversion |
| Feasibility status | Fully supported |

### B8. Funnel Completion Rate

| Attribute | Value |
|---|---|
| KPI name | Funnel Completion Rate |
| Business definition | Percentage of product-view users who completed a purchase |
| Proposed formula | Purchase Users / Product-View Users |
| Numerator | Purchase users |
| Denominator | Product-view users |
| Required fields | event_name (view_item, purchase), user_pseudo_id |
| Unit of measurement | Percentage |
| Analytical grain | Period-level |
| Reporting period | Daily, weekly, monthly |
| Eligibility and exclusions | Users with at least one product view |
| Source dataset | GA4 |
| Interpretation | End-to-end conversion from browsing to purchase |
| Known limitations | User-level; skips intermediate stage ordering within session |
| Feasibility status | Fully supported |

### B9. Stage-Specific Drop-Off Rate

| Attribute | Value |
|---|---|
| KPI name | Stage-Specific Drop-Off Rate |
| Business definition | Percentage of users at a funnel stage who do not proceed to the next stage |
| Proposed formula | 1 - (Next Stage Users / Current Stage Users) |
| Numerator | Current stage users minus next stage users |
| Denominator | Current stage users |
| Required fields | event_name for adjacent funnel stages, user_pseudo_id |
| Unit of measurement | Percentage |
| Analytical grain | Period-level |
| Reporting period | Daily, weekly, monthly |
| Eligibility and exclusions | Users at current stage |
| Source dataset | GA4 |
| Interpretation | Where users abandon the funnel |
| Known limitations | User-level; does not capture within-session abandonment |
| Feasibility status | Fully supported |

---

## C. Customer Acquisition KPIs

### C1. Users by Acquisition Source

| Attribute | Value |
|---|---|
| KPI name | Users by Acquisition Source |
| Business definition | Distinct users grouped by first-touch traffic source |
| Proposed formula | COUNT(DISTINCT user_pseudo_id) GROUP BY traffic_source.source |
| Numerator | Distinct users per source |
| Denominator | N/A |
| Required fields | user_pseudo_id, traffic_source.source |
| Unit of measurement | Count of users per source |
| Analytical grain | Source-level |
| Reporting period | Daily, weekly, monthly |
| Eligibility and exclusions | Users with non-null traffic_source.source |
| Source dataset | GA4 |
| Interpretation | Which networks first acquired users |
| Known limitations | traffic_source is first-touch only; does not update with later campaigns |
| Feasibility status | Fully supported |

### C2. Sessions by Channel

| Attribute | Value |
|---|---|
| KPI name | Sessions by Channel |
| Business definition | Count of sessions grouped by collected_traffic_source.manual_medium |
| Proposed formula | COUNT(DISTINCT ga_session_id) GROUP BY collected_traffic_source.manual_medium |
| Numerator | Distinct sessions per medium |
| Denominator | N/A |
| Required fields | ga_session_id (from event_params), collected_traffic_source.manual_medium |
| Unit of measurement | Count of sessions per channel |
| Analytical grain | Channel-level |
| Reporting period | Daily, weekly, monthly |
| Eligibility and exclusions | Sessions with UTM medium data |
| Source dataset | GA4 |
| Interpretation | Session volume by marketing channel |
| Known limitations | UTM parameters not present on all events; collected_traffic_source is event-level, not session-level |
| Feasibility status | Fully supported |

### C3. Conversion Rate by Channel

| Attribute | Value |
|---|---|
| KPI name | Conversion Rate by Channel |
| Business definition | Session purchase conversion rate grouped by acquisition channel |
| Proposed formula | Sessions with purchase / Total sessions, GROUP BY channel |
| Numerator | Sessions containing purchase per channel |
| Denominator | Total sessions per channel |
| Required fields | ga_session_id, event_name, collected_traffic_source.manual_medium |
| Unit of measurement | Percentage per channel |
| Analytical grain | Channel-level |
| Reporting period | Daily, weekly, monthly |
| Eligibility and exclusions | Sessions with channel data |
| Source dataset | GA4 |
| Interpretation | Channel efficiency at driving purchases |
| Known limitations | Session-channel mapping requires event-level UTM to session roll-up |
| Feasibility status | Fully supported |

### C4. Observed Revenue by Channel

| Attribute | Value |
|---|---|
| KPI name | Observed Revenue by Channel |
| Business definition | Sum of purchase revenue grouped by acquisition channel |
| Proposed formula | SUM(ecommerce.purchase_revenue_in_usd) GROUP BY channel |
| Numerator | Revenue per channel |
| Denominator | N/A |
| Required fields | ecommerce.purchase_revenue_in_usd, collected_traffic_source.manual_medium |
| Unit of measurement | USD per channel |
| Analytical grain | Channel-level |
| Reporting period | Daily, weekly, monthly |
| Eligibility and exclusions | Purchase events with channel data |
| Source dataset | GA4 |
| Interpretation | Revenue contribution by channel |
| Known limitations | Same UTM-to-session attribution challenge |
| Feasibility status | Fully supported |

### C5. New vs. Returning Users

| Attribute | Value |
|---|---|
| KPI name | New vs. Returning Users |
| Business definition | Users classified as new (first_visit/first_open during period) vs. returning (active but not new) |
| Proposed formula | COUNT(DISTINCT user_pseudo_id) grouped by is_new_user flag |
| Numerator | New / returning user counts |
| Denominator | N/A |
| Required fields | user_pseudo_id, event_name (first_visit/first_open), event_date |
| Unit of measurement | Count of users |
| Analytical grain | User-level |
| Reporting period | Daily, weekly, monthly |
| Eligibility and exclusions | All active users |
| Source dataset | GA4 |
| Interpretation | Composition of user base by tenure |
| Known limitations | First_visit detection limited to observation window; users first visiting before 2020-11-01 are misclassified as returning |
| Feasibility status | Fully supported |

**Note:** CAC, ROAS, and advertising ROI are NOT defined as calculable metrics because no advertising cost data is available in the GA4 sample dataset.

---

## D. Customer Retention KPIs

### D1. Day 1 Retention

| Attribute | Value |
|---|---|
| KPI name | Day 1 Retention |
| Business definition | Percentage of new users who had any activity 1 day after their first visit |
| Proposed formula | Users with activity on first_visit_date + 1 / Total new users |
| Numerator | Returning users on day 1 |
| Denominator | New users in cohort |
| Required fields | user_pseudo_id, event_date, event_name (first_visit) |
| Unit of measurement | Percentage |
| Analytical grain | Cohort-level |
| Reporting period | Cohort-based |
| Eligibility and exclusions | Users with identifiable first visit |
| Source dataset | GA4 |
| Interpretation | Short-term retention after first visit |
| Known limitations | Limited observation window (3 months); users near end of window cannot be fully observed |
| Feasibility status | Fully supported |

### D2. Day 7 Retention

| Attribute | Value |
|---|---|
| KPI name | Day 7 Retention |
| Business definition | Percentage of new users who had any activity 7 days after their first visit |
| Proposed formula | Users with activity on first_visit_date + 7 / Total new users |
| Numerator | Returning users on day 7 |
| Denominator | New users in cohort |
| Required fields | user_pseudo_id, event_date, event_name (first_visit) |
| Unit of measurement | Percentage |
| Analytical grain | Cohort-level |
| Reporting period | Cohort-based |
| Eligibility and exclusions | Users with identifiable first visit |
| Source dataset | GA4 |
| Interpretation | First-week retention |
| Known limitations | Same observation window limitation |
| Feasibility status | Fully supported |

### D3. Day 30 Retention

| Attribute | Value |
|---|---|
| KPI name | Day 30 Retention |
| Business definition | Percentage of new users who had any activity 30 days after their first visit |
| Proposed formula | Users with activity on first_visit_date + 30 / Total new users |
| Numerator | Returning users on day 30 |
| Denominator | New users in cohort |
| Required fields | user_pseudo_id, event_date, event_name (first_visit) |
| Unit of measurement | Percentage |
| Analytical grain | Cohort-level |
| Reporting period | Cohort-based |
| Eligibility and exclusions | Users with identifiable first visit |
| Source dataset | GA4 |
| Interpretation | First-month retention |
| Known limitations | Dataset ends 2021-01-31; cohorts starting after 2021-01-01 cannot be observed for full 30 days |
| Feasibility status | Fully supported |

### D4. Weekly/Monthly Cohort Retention

| Attribute | Value |
|---|---|
| KPI name | Cohort Retention |
| Business definition | Retention rate by acquisition cohort (weekly or monthly) over time |
| Proposed formula | Active users in cohort at time t / Cohort size |
| Numerator | Active cohort users at offset t |
| Denominator | Cohort size |
| Required fields | user_pseudo_id, event_date, first_visit_date |
| Unit of measurement | Percentage |
| Analytical grain | Cohort-level |
| Reporting period | Cohort-based |
| Eligibility and exclusions | Users with identifiable first visit |
| Source dataset | GA4 |
| Interpretation | Retention curves by acquisition period |
| Known limitations | Cohort censoring at end of observation window |
| Feasibility status | Fully supported |

### D5. Repeat Purchase Rate

| Attribute | Value |
|---|---|
| KPI name | Repeat Purchase Rate |
| Business definition | Percentage of purchasers who made 2+ purchases |
| Proposed formula | Users with 2+ purchase transactions / Users with 1+ purchase transactions |
| Numerator | Repeat purchasers |
| Denominator | All purchasers |
| Required fields | user_pseudo_id, ecommerce.transaction_id |
| Unit of measurement | Percentage |
| Analytical grain | User-level |
| Reporting period | Daily, weekly, monthly |
| Eligibility and exclusions | Purchasers only |
| Source dataset | GA4 |
| Interpretation | Purchase loyalty |
| Known limitations | Same observation window limitation |
| Feasibility status | Fully supported |

### D6. Time Between Purchases

| Attribute | Value |
|---|---|
| KPI name | Time Between Purchases |
| Business definition | Average days between consecutive purchases per purchaser |
| Proposed formula | AVG(days between consecutive transaction dates) per user |
| Numerator | Sum of inter-purchase intervals |
| Denominator | Count of intervals |
| Required fields | user_pseudo_id, ecommerce.transaction_id, event_date |
| Unit of measurement | Days |
| Analytical grain | User-level |
| Reporting period | Period-level |
| Eligibility and exclusions | Users with 2+ purchases |
| Source dataset | GA4 |
| Interpretation | Purchase frequency rhythm |
| Known limitations | Only observes purchases within the 3-month window |
| Feasibility status | Fully supported |

### D7. Time Since Last Purchase

| Attribute | Value |
|---|---|
| KPI name | Time Since Last Purchase |
| Business definition | Days since a purchaser's most recent transaction |
| Proposed formula | MAX(event_date) - last purchase event_date per user |
| Numerator | Days since last purchase |
| Denominator | N/A |
| Required fields | user_pseudo_id, ecommerce.transaction_id, event_date |
| Unit of measurement | Days |
| Analytical grain | User-level |
| Reporting period | As of period end |
| Eligibility and exclusions | Purchasers only |
| Source dataset | GA4 |
| Interpretation | Recency of purchase activity |
| Known limitations | "Last purchase" is last observed purchase, not necessarily last actual purchase |
| Feasibility status | Fully supported |

### D8. Observed Customer Revenue

| Attribute | Value |
|---|---|
| KPI name | Observed Customer Revenue |
| Business definition | Sum of purchase revenue per user |
| Proposed formula | SUM(ecommerce.purchase_revenue_in_usd) GROUP BY user_pseudo_id |
| Numerator | Revenue per user |
| Denominator | N/A |
| Required fields | user_pseudo_id, ecommerce.purchase_revenue_in_usd |
| Unit of measurement | USD per user |
| Analytical grain | User-level |
| Reporting period | Period-level |
| Eligibility and exclusions | All users |
| Source dataset | GA4 |
| Interpretation | Revenue contribution per observed user |
| Known limitations | **Not** customer lifetime value (CLV); only observed within the 3-month window |
| Feasibility status | Fully supported |

---

## E. Customer Segmentation Metrics

### E1. Recency

| Attribute | Value |
|---|---|
| Metric name | Recency |
| Business definition | Days since user's last observed event |
| Proposed formula | Period end date - MAX(event_date) per user |
| Required fields | user_pseudo_id, event_date |
| Unit of measurement | Days |
| Analytical grain | User-level |
| Feasibility status | Fully supported |

### E2. Frequency

| Attribute | Value |
|---|---|
| Metric name | Frequency |
| Business definition | Count of distinct sessions (or transactions) per user |
| Proposed formula | COUNT(DISTINCT ga_session_id) per user |
| Required fields | user_pseudo_id, ga_session_id |
| Unit of measurement | Count |
| Analytical grain | User-level |
| Feasibility status | Fully supported |

### E3. Monetary Value

| Attribute | Value |
|---|---|
| Metric name | Monetary Value |
| Business definition | Sum of observed purchase revenue per user |
| Proposed formula | SUM(ecommerce.purchase_revenue_in_usd) per user |
| Required fields | user_pseudo_id, ecommerce.purchase_revenue_in_usd |
| Unit of measurement | USD |
| Analytical grain | User-level |
| Feasibility status | Fully supported |

### E4. High-Value Customer Segment

| Attribute | Value |
|---|---|
| Segment name | High-Value Customers |
| Definition | Users in top percentile of observed customer revenue |
| Required fields | ecommerce.purchase_revenue_in_usd, user_pseudo_id |
| Feasibility status | Fully supported |

### E5. Repeat Purchasers

| Attribute | Value |
|---|---|
| Segment name | Repeat Purchasers |
| Definition | Users with 2+ purchase transactions |
| Required fields | user_pseudo_id, ecommerce.transaction_id |
| Feasibility status | Fully supported |

### E6. Recently Active Segment

| Attribute | Value |
|---|---|
| Segment name | Recently Active |
| Definition | Users with activity in the last N days |
| Required fields | user_pseudo_id, event_date |
| Feasibility status | Fully supported |

### E7. Inactive / At-Risk Segment

| Attribute | Value |
|---|---|
| Segment name | Inactive / At-Risk |
| Definition | Users with no activity in the last N days who were previously active |
| Required fields | user_pseudo_id, event_date |
| Feasibility status | Fully supported |

**Interpretation note:** Limited 3-month historical coverage means recency and frequency measures are truncated. A user inactive for 30 days at the end of the window may simply be outside the observation period, not truly churned.

---

## F. Experimentation KPIs (Cookie Cats Dataset)

### F1. Control Group Sample Size

| Attribute | Value |
|---|---|
| KPI name | Control Group Sample Size |
| Business definition | Number of users assigned to gate_30 |
| Proposed formula | COUNT(*) WHERE version = 'gate_30' |
| Required fields | version |
| Source dataset | Cookie Cats (cookie_cats.csv) |
| Feasibility status | Fully supported |

### F2. Treatment Group Sample Size

| Attribute | Value |
|---|---|
| KPI name | Treatment Group Sample Size |
| Business definition | Number of users assigned to gate_40 |
| Proposed formula | COUNT(*) WHERE version = 'gate_40' |
| Required fields | version |
| Source dataset | Cookie Cats (cookie_cats.csv) |
| Feasibility status | Fully supported |

### F3. Control Outcome Rate

| Attribute | Value |
|---|---|
| KPI name | Control Outcome Rate |
| Business definition | Proportion of control users with retention_7 = True |
| Proposed formula | COUNT(*) WHERE version = 'gate_30' AND retention_7 = True / COUNT(*) WHERE version = 'gate_30' |
| Required fields | version, retention_7 |
| Source dataset | Cookie Cats (cookie_cats.csv) |
| Feasibility status | Fully supported |

### F4. Treatment Outcome Rate

| Attribute | Value |
|---|---|
| KPI name | Treatment Outcome Rate |
| Business definition | Proportion of treatment users with retention_7 = True |
| Proposed formula | COUNT(*) WHERE version = 'gate_40' AND retention_7 = True / COUNT(*) WHERE version = 'gate_40' |
| Required fields | version, retention_7 |
| Source dataset | Cookie Cats (cookie_cats.csv) |
| Feasibility status | Fully supported |

### F5. Absolute Effect

| Attribute | Value |
|---|---|
| KPI name | Absolute Effect |
| Business definition | Treatment outcome rate minus control outcome rate |
| Proposed formula | Treatment rate - Control rate |
| Required fields | version, retention_7 |
| Unit of measurement | Percentage points |
| Source dataset | Cookie Cats (cookie_cats.csv) |
| Feasibility status | Fully supported |

### F6. Relative Lift

| Attribute | Value |
|---|---|
| KPI name | Relative Lift |
| Business definition | (Treatment rate - Control rate) / Control rate |
| Proposed formula | (Treatment rate - Control rate) / Control rate |
| Required fields | version, retention_7 |
| Unit of measurement | Percentage |
| Source dataset | Cookie Cats (cookie_cats.csv) |
| Feasibility status | Fully supported |

### F7. Confidence Interval

| Attribute | Value |
|---|---|
| KPI name | Confidence Interval |
| Business definition | 95% CI for the difference in proportions (treatment - control) |
| Proposed formula | Standard two-proportion CI formula |
| Required fields | version, retention_7 |
| Unit of measurement | Percentage points |
| Source dataset | Cookie Cats (cookie_cats.csv) |
| Feasibility status | Fully supported |

### F8. P-Value

| Attribute | Value |
|---|---|
| KPI name | P-Value |
| Business definition | P-value from two-proportion z-test comparing control vs treatment |
| Proposed formula | Two-proportion z-test p-value |
| Required fields | version, retention_7 |
| Unit of measurement | Probability (0-1) |
| Source dataset | Cookie Cats (cookie_cats.csv) |
| Feasibility status | Fully supported |

### F9. Statistical Significance

| Attribute | Value |
|---|---|
| KPI name | Statistical Significance |
| Business definition | Whether p-value < alpha (0.05) |
| Proposed formula | p_value < 0.05 |
| Required fields | version, retention_7 |
| Unit of measurement | Boolean |
| Source dataset | Cookie Cats (cookie_cats.csv) |
| Feasibility status | Fully supported |

### F10. Statistical Power

| Attribute | Value |
|---|---|
| KPI name | Statistical Power |
| Business definition | Probability of detecting the observed effect given sample sizes |
| Proposed formula | Power calculation based on sample sizes, effect size, alpha |
| Required fields | version, retention_7 |
| Unit of measurement | Percentage |
| Source dataset | Cookie Cats (cookie_cats.csv) |
| Feasibility status | Fully supported |

### F11. Minimum Detectable Effect (MDE)

| Attribute | Value |
|---|---|
| KPI name | MDE |
| Business definition | Smallest effect size detectable with 80% power at alpha 0.05 |
| Proposed formula | MDE formula based on sample sizes and alpha |
| Required fields | version, retention_7 |
| Unit of measurement | Percentage points |
| Source dataset | Cookie Cats (cookie_cats.csv) |
| Feasibility status | Fully supported |

### F12. Sample Ratio Mismatch (SRM)

| Attribute | Value |
|---|---|
| KPI name | Sample Ratio Mismatch |
| Business definition | Chi-square test for deviation from expected 50/50 split |
| Proposed formula | Chi-square goodness-of-fit test |
| Required fields | version |
| Unit of measurement | P-value |
| Source dataset | Cookie Cats (cookie_cats.csv) |
| Feasibility status | Fully supported |

**Statistical method:** Intent-to-treat analysis comparing assigned groups (version = gate_30 vs gate_40). Primary outcome: retention_7. Two-proportion z-test for significance. Confidence intervals via standard Wald or Wilson method.

**Analysis unit:** User-level (randomization unit = userid). Analysis based on assigned groups to preserve randomization.

**Verified & calculated:** All 12 experimentation KPIs have been computed in `scripts/run_ab_experiment.py` and exported to `data/processed/experiment_results.csv` and `data/processed/cookie_cats_summary.csv`. Primary finding: `gate_40` reduced `retention_7` by **−0.82 pp** (19.02% → 18.20%, p = 0.0016, Holm p = 0.0047), with an SRM warning (χ² = 6.9024, p = 0.0086).

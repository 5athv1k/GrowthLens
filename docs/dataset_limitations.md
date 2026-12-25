# GrowthLens - Dataset Limitations

Explicit documentation of known limitations across all datasets used in the GrowthLens project. Distinguishes descriptive findings, hypotheses, and causal evidence.

## 1. GA4 E-commerce Sample Dataset Limitations

### 1.1 Data Obfuscation

The `ga4_obfuscated_sample_ecommerce` dataset contains obfuscated data that emulates a real Google Analytics implementation. Per official documentation:

- Certain fields contain placeholder values including `<Other>`, `NULL`, and `''`
- Internal consistency of the dataset might be somewhat limited due to obfuscation
- The dataset cannot be compared to the Google Analytics Demo Account (different data)

**Implication:** Calculated metrics may not perfectly reflect real-world e-commerce behavior. All findings from GA4 data should be treated as illustrative of the analytical approach, not definitive business measurements.

### 1.2 Limited Observation Period

The dataset covers three months: 2020-11-01 to 2021-01-31.

**Implications:**
- Cohort analysis is censored at the end of the observation window
- Users whose first visit occurs near the end of the window cannot be observed for full Day 7 or Day 30 retention
- Seasonal effects (e.g., holiday shopping in December 2020) may skew results and cannot be separated from underlying trends
- Long-term retention (beyond 30 days) cannot be measured

### 1.3 Pseudonymous User Identification

Users are identified via `user_pseudo_id`, a cookie/app-instance-based identifier.

**Implications:**
- One person using multiple devices or clearing cookies appears as multiple users
- Cross-device user journeys cannot be stitched together
- `user_id` (authenticated ID) is only populated when explicitly set; many events may lack it
- Unique user counts may overstate actual unique people

### 1.4 Incomplete Journeys

Not all events are captured for all users. Some users may have events without preceding events in the funnel (e.g., a purchase without a recorded page_view).

**Implications:**
- Funnel analysis based on sequential event ordering may undercount conversions
- Sessionization relies on `ga_session_id` from `event_params`, which requires UNNEST and may not capture all session boundaries accurately
- Drop-off rates may reflect tracking gaps, not actual user abandonment

### 1.5 Missing Attribution Information

- `traffic_source` captures only first-touch acquisition; subsequent campaign interactions are not tracked
- `collected_traffic_source` (UTM parameters) is event-level and not consistently populated across all events
- No advertising cost data is available, so CAC, ROAS, and advertising ROI cannot be calculated
- Multi-touch attribution is not possible

**Implication:** Marketing performance analysis is limited to first-touch and session-level UTM where available. Channel comparison may be biased toward first-touch visible channels.

### 1.6 Revenue and Transaction Consistency

- `ecommerce.transaction_id` is only populated on purchase/refund events
- Duplicate `transaction_id` values may appear across multiple events for the same transaction
- Revenue is converted to USD (`purchase_revenue_in_usd`); local currency values are also available but exchange rates are not provided
- Refund events exist but may not perfectly offset purchase events

- **Empirical observation from acquired data:** **906 of 5,692** `purchase` events have null/`(not set)` `transaction_id` (`4,452` distinct non-null `transaction_id`), and **450** purchase events have null or `<= 0` `purchase_revenue_in_usd`. In addition, **938 of 1,273** consecutive inter-purchase gaps occur within ≤1 day, suggesting multi-order splits or re-fired purchase events.
- **Implication:** Revenue aggregation uses `SUM(purchase_revenue_in_usd)` across all `purchase` events (**$362,165.00**), while transaction-level repeat rates report both event-based (**17.54%**, 775 users) and distinct `transaction_id`-based (**11.36%**, 502 users) figures transparently.

### 1.7 Cohort Censoring

Because the observation window ends 2021-01-31:

- Cohorts starting after ~2021-01-01 cannot be observed for Day 30 retention
- Cohorts starting after ~2021-01-24 cannot be observed for Day 7 retention
- Retention curves will appear to decline near the end of the window due to censoring, not actual churn

**Implication:** Cohort retention analysis must account for censoring (e.g., by only analyzing cohorts with complete observation windows).

### 1.8 Observational Data - No Causality

GA4 e-commerce data is observational. Users are not randomly assigned to experiences.

**Implication:** No causal claims can be made from GA4 data alone. For example:
- Do not claim checkout abandonment is caused by delivery charges
- Do not claim a specific device causes lower conversion
- All GA4 findings are descriptive (what happened) or correlational (associated with), not causal

## 2. Cookie Cats Experiment Dataset Limitations

### 2.1 Independent Provenance

The Cookie Cats dataset is from Tactile Entertainment (mobile gaming), not from the Google Merchandise Store (e-commerce).

**Implication:** Experiment findings from Cookie Cats cannot be directly applied to the e-commerce business. The experiment is a standalone case study demonstrating A/B testing methodology.

### 2.2 No User-Level Covariates

The dataset contains only: userid, version, sum_gamerounds, retention_1, retention_7.

**Implication:** Segmented analysis (by device, geography, acquisition source) is not possible. Heterogeneous treatment effects across user segments cannot be investigated.

### 2.3 Definitional Overlap

`sum_gamerounds` is accumulated over the same 14-day window used to define retention outcomes.

**Implication:** Regression models including both `sum_gamerounds` and retention as variables may have inflated predictive power due to definitional overlap, not genuine predictive signal.

### 2.4 Single Experiment, Single Game

One experiment (gate moved from level 30 to level 40) in one game (Cookie Cats) during one time period.

**Implication:** Results may not generalize to other games, other gate positions, or other time periods. The effect observed is specific to this context.

### 2.5 Large Sample Size - Small Effects Become Significant

With approximately 90,000 players, very small effect sizes can reach statistical significance (p < 0.05).

**Empirical observation from acquired data:** A **Sample Ratio Mismatch (SRM)** was detected between `gate_30` (n = 44,700, 49.56%) and `gate_40` (n = 45,489, 50.44%) — a 789-user imbalance (**χ² = 6.9024, p = 0.0086**). Additionally, a single `gate_30` player (`userid = 6390605`) logged **49,854 game rounds** (nearly 17× higher than the 2nd highest at 2,961 rounds), inflating `gate_30`'s mean by +1.11 rounds and more than doubling its standard deviation.

**Implication:** Statistical significance alone is not sufficient for business decisions. Effect size (absolute lift, relative lift, confidence interval width), practical significance, SRM diagnostics, and outlier sensitivity checks must all be considered alongside p-values.

### 2.6 Binary Outcomes Only

Primary outcomes (retention_1, retention_7) are binary (returned / did not return).

**Implication:** Degree of retention (how many sessions, how much time played) is only partially captured by `sum_gamerounds`. Richer engagement measures are not available.

## 3. Cross-Dataset Limitations

### 3.1 GA4 and Cookie Cats Are Independent

The two datasets:
- Come from different companies (Google Merchandise Store vs. Tactile Entertainment)
- Cover different domains (e-commerce vs. mobile gaming)
- Have different schemas, grains, and identifiers

**Strict rule:** GA4 and Cookie Cats data are NEVER joined. They remain completely independent throughout the project.

## 4. Evidence Classification Framework

Throughout the project, all findings must be classified as:

| Classification | Definition | Example |
|---|---|---|
| Descriptive | What the data shows, no causal claim | "45% of users who viewed a product also added to cart" |
| Correlational | Two variables are associated | "Mobile users have lower conversion than desktop users" |
| Causal | One variable directly causes another (requires randomization) | "Moving the gate from level 30 to level 40 reduced 7-day retention" (Cookie Cats only) |

GA4 data supports descriptive and correlational findings only. Cookie Cats data supports causal findings (within the experiment context).

## 5. What This Project Does NOT Claim

- No claimed causal relationships from GA4 observational data
- No CAC, ROAS, or advertising ROI (no cost data)
- No customer lifetime value (only observed revenue within 3 months)
- No cross-device user identity resolution
- No generalization of Cookie Cats results to the e-commerce business
- No checkout abandonment root-cause attribution (e.g., "caused by delivery charges")

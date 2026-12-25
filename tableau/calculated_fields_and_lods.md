# GrowthLens — Tableau Calculated Fields, LOD Expressions & Parameters

This specification provides exact, copy-paste-ready Tableau formulas, Level of Detail (LOD) expressions, parameters, reference lines, and dynamic tooltips for all 5 interconnected dashboards in the GrowthLens workbook.

> **Data Source Governance:**
> - **GA4 E-commerce extracts** (`2020-11-01` to `2021-01-31`, 92 days) power Dashboards 1–4.
> - **Cookie Cats A/B test extracts** (`n = 90,189` players) power Dashboard 5.
> - **Strict Independence Rule:** Never join or blend GA4 extracts with Cookie Cats extracts inside Tableau.

---

## 1. Parameters

| Parameter Name | Data Type | Allowable Values | Current Value | Used In |
|---|---|---|---|---|
| `p_Metric_Selector` | String | List: `Revenue`, `Purchases`, `Conversion Rate`, `AOV`, `Users`, `Sessions` | `Revenue` | Dashboard 1 (Trend KPI switcher), Dashboard 4 (Channel switcher) |
| `p_Funnel_Grain` | String | List: `User-Level (Sequential)`, `Session-Level (Sequential)`, `User-Level (Any Order)` | `User-Level (Sequential)` | Dashboard 2 (Funnel view toggle) |
| `p_Cohort_Grain` | String | List: `Weekly`, `Monthly` | `Monthly` | Dashboard 3 (Cohort matrix toggle) |
| `p_Checkout_Uplift_pp` | Float | Range: `0.0` to `15.0`, Step: `0.5` | `5.0` | Dashboard 2 & 1 (Interactive scenario slider; default = Moderate +5.0 pp) |
| `p_Significance_Alpha` | Float | List: `0.01`, `0.05`, `0.10` | `0.05` | Dashboard 5 (Significance threshold reference line) |
| `p_Show_Sensitivity_Cohort` | String | List: `itt_full`, `excl_outlier`, `excl_zero_rounds`, `trimmed_top_1pct` | `itt_full` | Dashboard 5 (Cookie Cats sensitivity filter) |

---

## 2. Executive KPIs & Dynamic Selectors (Dashboard 1)

*Data sources: `mart_executive_kpis.csv`, `channel_performance.csv`*

```tableau
// [Total Revenue (USD)]
SUM([purchase_revenue_usd])

// [Unique Users]
SUM([unique_users])

// [Total Sessions]
SUM([total_sessions])

// [Total Purchase Events]
SUM([purchase_events])

// [Distinct Transactions]
SUM([distinct_transactions])

// [Avg Revenue per Purchase Event (AOV)]
SUM([purchase_revenue_usd]) / NULLIF(SUM([purchase_events]), 0)

// [Revenue per Observed User]
SUM([purchase_revenue_usd]) / NULLIF(SUM([unique_users]), 0)

// [Overall User Conversion Rate]
SUM([distinct_purchasers]) / NULLIF(SUM([unique_users]), 0)

// [Dynamic Selected KPI]
CASE [p_Metric_Selector]
    WHEN "Revenue" THEN SUM([purchase_revenue_usd])
    WHEN "Purchases" THEN SUM([purchase_events])
    WHEN "Conversion Rate" THEN [Overall User Conversion Rate]
    WHEN "AOV" THEN [Avg Revenue per Purchase Event (AOV)]
    WHEN "Users" THEN SUM([unique_users])
    WHEN "Sessions" THEN SUM([total_sessions])
END

// [Dynamic Selected KPI Label]
CASE [p_Metric_Selector]
    WHEN "Revenue" THEN "Observed Purchase Revenue ($)"
    WHEN "Purchases" THEN "Purchase Events"
    WHEN "Conversion Rate" THEN "User Conversion Rate (%)"
    WHEN "AOV" THEN "Avg Revenue per Purchase ($)"
    WHEN "Users" THEN "Unique Observed Users"
    WHEN "Sessions" THEN "Total Sessions"
END

// [7-Day Rolling Revenue]
WINDOW_AVG(SUM([purchase_revenue_usd]), -6, 0)

// [Month-over-Month Revenue % Change]
(SUM([purchase_revenue_usd]) - LOOKUP(SUM([purchase_revenue_usd]), -1))
/ NULLIF(ABS(LOOKUP(SUM([purchase_revenue_usd]), -1)), 0)

// [Period Peak Day Flag] (Highlight Cyber Monday 2020-11-30: $11,990)
SUM([purchase_revenue_usd]) = WINDOW_MAX(SUM([purchase_revenue_usd]))
```

---

## 3. Funnel & Scenario Modeling Calculations (Dashboard 2)

*Data source: `funnel_metrics.csv`*

```tableau
// [Selected Stage Count]
CASE [p_Funnel_Grain]
    WHEN "User-Level (Sequential)" THEN SUM(IF [grain] = "user" AND [funnel_type] = "sequential" THEN [stage_count] END)
    WHEN "Session-Level (Sequential)" THEN SUM(IF [grain] = "session" AND [funnel_type] = "sequential" THEN [stage_count] END)
    WHEN "User-Level (Any Order)" THEN SUM(IF [grain] = "user" AND [funnel_type] = "any_order" THEN [stage_count] END)
END

// [Funnel Top-of-Funnel Baseline (LOD)]
{ FIXED [grain], [funnel_type] : MAX(IF [stage_order] = 1 THEN [stage_count] END) }

// [Pct of Visits]
SUM([stage_count]) / NULLIF(MAX([Funnel Top-of-Funnel Baseline (LOD)]), 0)

// [Step-to-Step Conversion Rate]
SUM([stage_count]) / NULLIF(LOOKUP(SUM([stage_count]), -1), 0)

// [Step Drop-Off Rate]
1 - [Step-to-Step Conversion Rate]

// [Step Drop-Off Users/Sessions]
LOOKUP(SUM([stage_count]), -1) - SUM([stage_count])

// [Cart Abandonment Rate]
// Verified baseline: 77.22% user-level sequential | 81.31% session-level sequential
1 - (SUM(IF [stage_name] = "begin_checkout" THEN [stage_count] END)
     / NULLIF(SUM(IF [stage_name] = "add_to_cart" THEN [stage_count] END), 0))

// [Checkout Abandonment Rate]
// Verified baseline: 43.27% user-level sequential | 47.67% session-level sequential
1 - (SUM(IF [stage_name] = "purchase" THEN [stage_count] END)
     / NULLIF(SUM(IF [stage_name] = "begin_checkout" THEN [stage_count] END), 0))

// [Scenario: Incremental Purchases (92d)]
// Uses verified GA4 baseline: 5,034 sequential user checkout starters, $63.63 avg rev/purchase event
5034 * ([p_Checkout_Uplift_pp] / 100.0)

// [Scenario: Incremental Revenue (92d, USD)]
[Scenario: Incremental Purchases (92d)] * (362165.0 / 5692.0)

// [Scenario: Projected Total Revenue (92d, USD)]
362165.0 + [Scenario: Incremental Revenue (92d, USD)]

// [Scenario: % Uplift vs Baseline]
[Scenario: Incremental Revenue (92d, USD)] / 362165.0
```

> **Scenario Reference Benchmarks (verified):**
> - Conservative (`+2.0 pp` → 58.73%): **+100.7 purchases**, **+$6,406 (+1.77%)**
> - Moderate (`+5.0 pp` → 61.73%): **+251.7 purchases**, **+$16,015 (+4.42%)**
> - Optimistic (`+8.0 pp` → 64.73%): **+402.7 purchases**, **+$25,624 (+7.08%)**

---

## 4. Cohort Retention & RFM LOD Expressions (Dashboard 3)

*Data sources: `cohort_metrics.csv`, `rfm_segments.csv`*

```tableau
// [Cohort Size (FIXED LOD)]
{ FIXED [cohort_period], [cohort_type] : MAX([cohort_size]) }

// [Retention Rate (%)]
SUM([active_users]) / NULLIF(MAX([Cohort Size (FIXED LOD)]), 0)

// [Censoring Flag]
IF [is_censored] = TRUE THEN "Censored (Incomplete Window)"
ELSE "Complete Observation"
END

// [Segment Share of Total Users (LOD)]
SUM([users]) / SUM({ FIXED : SUM([users]) })

// [Segment Share of Total Revenue (LOD)]
SUM([total_revenue_usd]) / SUM({ FIXED : SUM([total_revenue_usd]) })

// [Revenue-to-User Concentration Index]
// > 1.0 means segment contributes disproportionately more revenue than its user share
// Champions/High-Value: 16.56% / 0.09% = 184x concentration!
[Segment Share of Total Revenue (LOD)] / NULLIF([Segment Share of Total Users (LOD)], 0)

// [Avg Monetary per Purchaser]
SUM([total_revenue_usd]) / NULLIF(SUM([purchasers]), 0)

// [Purchaser Flag Group]
IF [purchasers] > 0 THEN "Purchaser (1.64% of users)"
ELSE "Non-Purchaser Visitor (98.36% of users)"
END

// [Pareto Running % of Revenue]
RUNNING_SUM(SUM([total_revenue_usd])) / TOTAL(SUM([total_revenue_usd]))
```

---

## 5. Acquisition Channel Efficiency (Dashboard 4)

*Data source: `channel_performance.csv`*

```tableau
// [Channel User Conversion Rate (Any Order)]
SUM([purchasers]) / NULLIF(SUM([users]), 0)

// [Channel Revenue Share (LOD)]
SUM([revenue_usd]) / SUM({ FIXED : SUM([revenue_usd]) })

// [Channel User Share (LOD)]
SUM([users]) / SUM({ FIXED : SUM([users]) })

// [Channel Revenue per User]
SUM([revenue_usd]) / NULLIF(SUM([users]), 0)

// [Channel AOV]
SUM([revenue_usd]) / NULLIF(SUM([purchase_events]), 0)

// [Exclude Privacy Artifact Filter]
[channel_group] != "Unattributed / Deleted"

// [Channel Quadrant Classification] (Relative to Portfolio Average)
IF [Channel User Conversion Rate (Any Order)] >= { FIXED : SUM([purchasers]) / SUM([users]) }
   AND SUM([users]) >= { FIXED : AVG([users]) }
   THEN "Scale (High Vol / High CVR)"
ELSEIF [Channel User Conversion Rate (Any Order)] >= { FIXED : SUM([purchasers]) / SUM([users]) }
   THEN "Nurture (Low Vol / High CVR)"
ELSEIF SUM([users]) >= { FIXED : AVG([users]) }
   THEN "Optimize (High Vol / Low CVR)"
ELSE "Monitor (Low Vol / Low CVR)"
END

// [New vs Returning CVR Ratio]
// Verified: Returning 3.10% vs New 0.68% = 4.55x
SUM(IF [session_type] = "Returning (session #2+)" THEN [converting_sessions] END)
/ NULLIF(SUM(IF [session_type] = "New (session #1)" THEN [sessions] END), 0)
```

---

## 6. Experimentation & Statistical Rigor (Dashboard 5 — Cookie Cats)

*Data sources: `experiment_results.csv`, `cookie_cats_summary.csv` (INDEPENDENT from GA4)*

```tableau
// [Selected Cohort Filter]
[cohort] = [p_Show_Sensitivity_Cohort]

// [SRM Status Badge]
IF [metric] = "srm_check" AND [p_value] < 0.01 THEN "SRM WARNING (p = " + STR(ROUND([p_value], 4)) + ")"
ELSEIF [metric] = "srm_check" THEN "SRM PASS"
END

// [Significance Label (Holm-Bonferroni Adjusted)]
IF ISNULL([p_value_holm]) THEN
    IF [p_value] < [p_Significance_Alpha] THEN "Significant (Unadjusted)"
    ELSE "Not Significant"
    END
ELSE
    IF [p_value_holm] < [p_Significance_Alpha] THEN "Significant (Holm-Adjusted)"
    ELSE "Not Significant (Holm-Adjusted)"
    END
END

// [Ship Recommendation Indicator]
// Primary outcome: retention_7 in itt_full
IF [metric] = "retention_7" AND [abs_diff] < 0 AND [p_value] < [p_Significance_Alpha]
    THEN "DO NOT SHIP gate_40 (Keep gate_30)"
ELSEIF [metric] = "retention_7" AND [abs_diff] > 0 AND [p_value] < [p_Significance_Alpha]
    THEN "Consider Shipping gate_40 (Pending SRM Audit)"
ELSE "Inconclusive / Hold"
END

// [CI Lower Error Bar (pp)]
[abs_diff_pp] - [ci_lower_pp]

// [CI Upper Error Bar (pp)]
[ci_upper_pp] - [abs_diff_pp]

// [Expected 50/50 Arm Count]
{ FIXED [cohort] : SUM([n_users]) } / 2.0

// [SRM Deviation from 50/50]
[n_users] - [Expected 50/50 Arm Count]

// [Estimated Players Impact per 100k Installs]
// retention_7 diff = -0.8201 pp -> -820 fewer retained players per 100k installs
ROUND([abs_diff] * 100000, 0)
```

---

## 7. Reference Lines & Dynamic Tooltips

### Key Reference Lines
- **Dashboard 1 (Daily Revenue):** Mean daily revenue line (`$3,936.58/day` across 92 days) + annotation pin on Cyber Monday `2020-11-30` (`$11,990`).
- **Dashboard 2 (Device Funnel):** Portfolio average any-order user CVR (`1.64%`) with annotation: *"χ² = 2.32, p = 0.313 — no significant device gap."*
- **Dashboard 4 (Channel Scatter):** Crosshair reference lines at avg user CVR (`1.64%`) and avg users/channel (`45,026`).
- **Dashboard 5 (Forest Plot / CI Chart):** Vertical zero-effect line (`0.00 pp`) separating harmful (`gate_40 < gate_30`, coral `#D9534F`) from beneficial (`gate_40 > gate_30`, teal `#1B998B`).
- **Dashboard 5 (SRM Bar):** Expected 50/50 split line at `45,094.5` users per arm (`±294` 95% binomial band).

### Dynamic Tooltip Pattern (Example: Funnel Stage Tooltip)
```
<stage_name> (<p_Funnel_Grain>)
━━━━━━━━━━━━━━━━━━━━━━━
Volume:           <AGG(Selected Stage Count)>
% of Visits:      <AGG(Pct of Visits)>
Step CVR:         <AGG(Step-to-Step Conversion Rate)>
Drop-Off Rate:    <AGG(Step Drop-Off Rate)> (<AGG(Step Drop-Off Users/Sessions)> lost)
━━━━━━━━━━━━━━━━━━━━━━━
Evidence note: Observational GA4 data (2020-11-01 to 2021-01-31).
```

### Tooltip Pattern (Dashboard 5: Experimentation Result)
```
Metric: <metric> | Cohort: <cohort>
━━━━━━━━━━━━━━━━━━━━━━━
gate_30 (Control):   <control_value>
gate_40 (Treatment): <treatment_value>
Absolute Lift:       <abs_diff_pp> pp (95% CI: [<ci_lower_pp>, <ci_upper_pp>] pp)
Relative Lift:       <rel_lift_pct>%
Raw p-value:         <p_value> | Holm p: <p_value_holm>
Effect Size:         <effect_size>
Decision:            <Significance Label (Holm-Adjusted)>
━━━━━━━━━━━━━━━━━━━━━━━
Note: Independent Cookie Cats dataset (n=90,189). SRM warning p=0.0086.
```

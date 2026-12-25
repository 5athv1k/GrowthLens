# GrowthLens — 5-Dashboard Blueprint & Design System

This blueprint specifies the layout, sheet inventory, interactivity, filters, actions, visual hierarchy, color palette, typography, and number formatting for the 5 interconnected dashboards in the **GrowthLens** Tableau workbook.

> **Strict Separation:** Dashboards 1–4 visualize the **GA4 E-commerce** dataset (`2020-11-01` to `2021-01-31`, 92 days, 4,295,584 events). Dashboard 5 visualizes the **Cookie Cats A/B Test** dataset (`n = 90,189` players). Never join or cross-filter them.

---

## Global Design System

- **Canvas Size:** Fixed `1440 × 900 px` (16:10 widescreen executive desktop) with subtle `16 px` outer padding and `12 px` card gutters.
- **Navigation Bar:** Top persistent horizontal tab bar (`44 px` height) linking all 5 dashboards via Tableau **Navigation Buttons** (`Overview | Funnel | Retention | Acquisition | Experiments`).
- **Color Palette (Colorblind-Safe, Executive Slate):**

| Role | Name | Hex Code | Usage |
|---|---|---|---|
| Primary Navy | Deep Slate | `#0F2744` | Headers, navigation bar, primary bars |
| Accent Teal | Growth Teal | `#1B998B` | Positive lifts, top cohorts, target benchmarks, Champions |
| Accent Blue | Steel Blue | `#3A7CA5` | Secondary series, desktop, returning users, `gate_30` control |
| Neutral Amber | Signal Amber | `#E9A03B` | Warnings, SRM flag, At-Risk segment, `gate_40` treatment |
| Alert Coral | Risk Coral | `#D9534F` | Negative lifts, drop-offs, harmful A/B effects |
| Surface | Soft Canvas | `#F5F7FA` | Dashboard background |
| Card | Pure White | `#FFFFFF` | KPI cards and chart containers |
| Border | Mist Grey | `#DCE3EC` | Subtle dividers and borders |
| Text Primary | Charcoal | `#1E293B` | Titles and KPI values |
| Text Muted | Slate Grey | `#64748B` | Subtitles, footnotes, data caveats |

- **Typography:** `Inter` or `Tableau Regular / Semibold` fallback.
  - Dashboard Title: `20 pt Bold` (`#0F2744`)
  - Subtitle / Period Badge: `10 pt Regular` (`#64748B`)
  - KPI Card Big Number (BAN): `24 pt Bold` (`#0F2744`)
  - KPI Card Label: `9 pt Uppercase Semibold` (`#64748B`)
  - Chart Title: `12 pt Semibold` (`#1E293B`)
  - Axis & Data Labels: `9 pt Regular` (`#334155`)
  - Footnote / Evidence Badge: `8 pt Italic` (`#64748B`)

- **Number Formats:**
  - Revenue / Currency: `$#,##0` (totals), `$#,##0.00` (AOV, rev/user)
  - Counts: `#,##0` (exact), `$#,##0.0K` (annotations)
  - Rates & Conversion: `0.00%` (funnel/A/B precision), `0.0%` (axis ticks)
  - Lift: `+0.00" pp";-0.00" pp";0.00" pp"`
  - P-values: `0.0000` (or `<0.001` in annotations)

---

## Dashboard 1: Executive Growth Overview

**Audience:** CEO, VP Product, VP Growth  
**Primary Question:** *How is the digital commerce business performing overall across reach, conversion, revenue, and seasonality?*  
**Data Sources:** `mart_executive_kpis.csv`, `channel_performance.csv`, `rfm_segments.csv`

### Wireframe Layout (`1440 × 900`)
```
+-------------------------------------------------------------------+
| [Nav: Overview* | Funnel | Retention | Acquisition | Experiments] |
| GrowthLens: Executive Growth Overview     [GA4: Nov '20–Jan '21]  |
+------------+------------+------------+------------+---------------+
|  $362,165  |  270,154   |  360,129   |   1.64%    |    $63.63     |
|  Revenue   |   Users    |  Sessions  | Any CVR    |  Rev/Purchase |
+------------+------------+------------+------------+---------------+
| [p_Metric_Selector: Revenue v]                                    |
| +-----------------------------------+ +-------------------------+ |
| | Sheet 1.1: Daily Trend + 7d Avg   | | Sheet 1.2: Monthly      | |
| | (Line + Peak Pin: Nov 30 $11,990) | | Revenue Bar             | |
| |                                   | | (Nov/Dec/Jan -64.3%)    | |
| +-----------------------------------+ +-------------------------+ |
| +-----------------------+ +---------------------+ +-------------+ |
| | Sheet 1.3: Revenue    | | Sheet 1.4: Funnel   | | Sheet 1.5:  | |
| | by Channel (H-Bar)    | | Snapshot (4 stages) | | Key Insights| |
| +-----------------------+ +---------------------+ +-------------+ |
| Footnote: Observational GA4 sample (4,295,584 events). No ad cost.|
+-------------------------------------------------------------------+
```

### Sheet Inventory & Actions
- **Sheet 1.0 (KPI Strip — 5 BANs):** Revenue (`$362,165`), Unique Users (`270,154`), Sessions (`360,129`), User CVR (`1.64%` any / `1.06%` seq), Avg Rev/Purchase Event (`$63.63`).
- **Sheet 1.1 (Daily Trend):** Continuous line chart with `p_Metric_Selector` dynamic Y-axis, 7-day moving average dashed overlay, and Cyber Monday (`2020-11-30`, `$11,990`) annotation.
- **Sheet 1.2 (Monthly Bars):** Nov `$144,260`, Dec `$160,555`, Jan `$57,350` (`-64.3%` post-holiday callout).
- **Sheet 1.3 (Channel Revenue):** Sorted horizontal bar chart; click filters Sheets 1.1 & 1.4 (Dashboard Action: `Filter on Select`).
- **Sheet 1.4 (Funnel Snapshot):** Compact 4-stage visual linking via **Go to Sheet** action to Dashboard 2.
- **Sheet 1.5 (Executive Callout Panel):** Concise bulleted takeaways (returning sessions 4.55× CVR, no device gap p=0.313, top 10% purchasers = 39.45% revenue).

---

## Dashboard 2: Conversion Funnel Intelligence

**Audience:** Product Manager, UX Lead, CRO Team  
**Primary Question:** *Where do users drop off sequentially, do devices differ, and what is the revenue sizing of checkout improvements?*  
**Data Source:** `funnel_metrics.csv`

### Wireframe Layout (`1440 × 900`)
```
+-------------------------------------------------------------------+
| [Nav: Overview | Funnel* | Retention | Acquisition | Experiments] |
| Conversion Funnel Intelligence       [p_Funnel_Grain: User Seq v] |
+--------------------+--------------------+-------------------------+
|    77.22%          |     43.27%         |   1.06% seq / 1.64% any |
|  Cart Abandonment  | Checkout Abandon   |   End-to-End User CVR   |
+--------------------+--------------------+-------------------------+
| +--------------------------------------+ +----------------------+ |
| | Sheet 2.1: Sequential Funnel Bars    | | Sheet 2.2: Step      | |
| | Visit → View → Cart → Checkout → Pur | | Drop-Off Waterfall   | |
| +--------------------------------------+ +----------------------+ |
| +------------------------+ +------------------------------------+ |
| | Sheet 2.3: Device CVR  | | Sheet 2.4: Interactive Checkout    | |
| | (χ²=2.32, p=0.313 NS)  | | Uplift Scenario Simulator          | |
| +------------------------+ | [Slider: p_Checkout_Uplift_pp 5.0] | |
|                            | +2pp: +$6.4k | +5pp: +$16.0k       | |
|                            | +8pp: +$25.6k (illustrative 92d)   | |
|                            +------------------------------------+ |
+-------------------------------------------------------------------+
```

### Sheet Inventory & Key Annotations
- **Sheet 2.1 (Sequential Funnel):** Horizontal tapered bar chart with dual labels (`count` + `% of visits` + `step CVR`). Controlled by `p_Funnel_Grain`.
- **Sheet 2.2 (Drop-Off Waterfall):** Shows exact user/session loss per transition (`208,902` Visit→View, `48,714` View→Cart, `7,504` Cart→Checkout, `2,178` Checkout→Purchase).
- **Sheet 2.3 (Device Breakdown):** Side-by-side comparison of Desktop (`1.60%`), Mobile (`1.68%`), Tablet (`1.63%`) with reference line at `1.64%` and explicit **NS statistical note** (`χ² = 2.32, p = 0.313`).
- **Sheet 2.4 (Checkout Scenario Model):** Parameter slider `p_Checkout_Uplift_pp` dynamically computes incremental purchases and 92-day revenue from verified baseline (`5,034` seq checkout starters × `$63.63` AOV). Includes prominent disclaimer: *"Observational sizing — validate via A/B test."*

---

## Dashboard 3: Customer Retention & Segmentation

**Audience:** Customer Retention Manager, CRM Team, Growth Lead  
**Primary Question:** *How quickly do cohorts decay, who are our highest-value segments, and where is revenue concentrated?*  
**Data Sources:** `cohort_metrics.csv`, `rfm_segments.csv`

### Wireframe Layout (`1440 × 900`)
```
+-------------------------------------------------------------------+
| [Nav: Overview | Funnel | Retention* | Acquisition | Experiments] |
| Customer Retention & RFM Segmentation  [p_Cohort_Grain: Monthly]  |
+--------------+--------------+--------------+----------------------+
|    82.47%    |    4.80%     |    17.54%    |    0.5349 Gini       |
|  1-Session   |  Avg W1 Ret  |  Repeat Rate |  Purchaser Pareto    |
+--------------+--------------+--------------+----------------------+
| +--------------------------------------+ +----------------------+ |
| | Sheet 3.1: Cohort Retention Heatmap  | | Sheet 3.2: Retention | |
| | (Nov M1: 5.86%, Dec M1: 2.53%;       | | Decay Curve by       | |
| |  Jan right-censored greyed out)      | | Cohort (Week/Month)  | |
| +--------------------------------------+ +----------------------+ |
| +-----------------------------------+ +-------------------------+ |
| | Sheet 3.3: RFM Segment Matrix     | | Sheet 3.4: Purchaser    | |
| | (Users % vs Revenue % — 248       | | Pareto Concentration      | |
| |  Champions = 16.56% rev;          | | (Top 10% = 39.45%,      | |
| |  1,864 At-Risk = 38.95% rev)      | |  Top 20% = 56.53% rev)  | |
| +-----------------------------------+ +-------------------------+ |
+-------------------------------------------------------------------+
```

### Key Visual Rules
- **Right-censoring treatment:** Explicitly shade censored cohort cells (e.g., Jan 2021 M1/M2, Dec 2020 M2) in light hatched grey `#E2E8F0` with label `Censored` so reviewers never mistake missing future periods for `0%` churn.
- **RFM separation:** Show a toggle/filter separating `Purchasers (4,419 | 1.64%)` from `Non-Purchaser Visitors (265,735 | 98.36%)` so bar scales remain readable.

---

## Dashboard 4: Acquisition & Growth Intelligence

**Audience:** Growth Manager, Marketing Manager  
**Primary Question:** *Which channels drive quality traffic and retention vs high volume with low conversion?*  
**Data Sources:** `channel_performance.csv`, `cohort_metrics.csv`

### Wireframe Layout (`1440 × 900`)
```
+-------------------------------------------------------------------+
| [Nav: Overview | Funnel | Retention | Acquisition* | Experiments] |
| Acquisition & Channel Intelligence  [Filter: Excl. Unattributed]  |
+------------------+------------------+-----------------------------+
|  Organic: $124k  |  Referral: 1.86% |  Returning: 4.55x CVR       |
|  Top Rev Channel |  Top Clean CVR   |  ($240.5k / 66.4% of Rev)   |
+------------------+------------------+-----------------------------+
| +-----------------------------------+ +-------------------------+ |
| | Sheet 4.1: Volume vs CVR Quadrant | | Sheet 4.2: W1 Retention | |
| | Bubble Scatter (Size = Revenue)   | | by Channel (Clean vs    | |
| | Organic / Direct / Referral / CPC | | Unattributed Artifact)  | |
| +-----------------------------------+ +-------------------------+ |
| +-----------------------------------+ +-------------------------+ |
| | Sheet 4.3: New vs Returning       | | Sheet 4.4: Channel KPI  | |
| | Sessions Funnel & Revenue Share   | | Scorecard Table         | |
| +-----------------------------------+ +-------------------------+ |
| Note: No ad cost data available — CAC, ROAS, and ROI NOT reported.|
+-------------------------------------------------------------------+
```

### Interactive Controls
- **Checkbox / Toggle Filter:** `Exclude "Unattributed / Deleted" (privacy artifact)` — defaulted to **ON** for fair channel comparison, with a clear note explaining why its CVR (`7.21%`) and W1 retention (`15.58%`) are artificially inflated.
- **Cross-highlight Action:** Selecting a channel bubble in Sheet 4.1 highlights its row in Sheet 4.2 and Sheet 4.4.

---

## Dashboard 5: Experimentation Intelligence (Cookie Cats A/B Test)

**Audience:** Data Science, Product Leadership, Experimentation Team  
**Primary Question:** *Should Cookie Cats move its first progression gate from level 30 (`gate_30`) to level 40 (`gate_40`)?*  
**Data Sources:** `experiment_results.csv`, `cookie_cats_summary.csv` (**STRICTLY INDEPENDENT from GA4**)

### Wireframe Layout (`1440 × 900`)
```
+-------------------------------------------------------------------+
| [Nav: Overview | Funnel | Retention | Acquisition | Experiments*] |
| Cookie Cats A/B Test: gate_30 vs gate_40   [Cohort: itt_full v]   |
+-------------------------------------------------------------------+
| ⛔ RECOMMENDATION: DO NOT SHIP gate_40 (Keep level 30)             |
| ⚠ SRM WARNING: +789 users in gate_40 (χ² = 6.9024, p = 0.0086)   |
+---------------+---------------+---------------+-------------------+
|  -0.82 pp     |  p = 0.0016   |    88.6%      |   -820 players    |
|  ret_7 Lift   |  Holm: 0.0047 |  Power (MDE   |   per 100k inst.  |
|  [-1.33,-0.31]|  (Sig.)       |  = 0.74 pp)   |   (Practical Imp) |
+---------------+---------------+---------------+-------------------+
| +--------------------------------+ +----------------------------+ |
| | Sheet 5.1: Retention Rates     | | Sheet 5.2: Forest Plot     | |
| | gate_30 vs gate_40 (95% CI)    | | Lift & 95% CI Across All   | |
| | retention_7 & retention_1      | | 4 Sensitivity Cohorts      | |
| +--------------------------------+ +----------------------------+ |
| +--------------------------------+ +----------------------------+ |
| | Sheet 5.3: SRM Split Check     | | Sheet 5.4: Outlier Impact  | |
| | Observed vs Expected 50/50     | | userid=6390605 (49,854 rds)| |
| | (44,700 vs 45,489; ±294 band)  | | Mean: -1.16 → -0.04 rounds | |
| +--------------------------------+ +----------------------------+ |
| Note: Independent mobile gaming dataset (n=90,189). Never joined. |
+-------------------------------------------------------------------+
```

### Sheet Inventory & Governance
- **Top Decision Banner:** Amber/Coral executive banner communicating both the **product decision** (`DO NOT SHIP gate_40`) and the **data integrity gate** (`SRM WARNING p = 0.0086`).
- **Sensitivity Switcher (`p_Show_Sensitivity_Cohort`):** Allows reviewers to toggle between `itt_full`, `excl_outlier`, `excl_zero_rounds`, and `trimmed_top_1pct` to verify visually that `retention_7` stays negative (`-0.81 pp` to `-0.83 pp`, all `p <= 0.0026`) while `sum_gamerounds` mean collapses without `userid=6390605`.
- **No cross-dashboard filters** leak from GA4 dashboards into Dashboard 5.

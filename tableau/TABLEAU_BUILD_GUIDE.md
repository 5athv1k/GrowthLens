# GrowthLens — Tableau Desktop / Public Build Guide

This step-by-step guide walks through assembling the packaged Tableau workbook (`GrowthLens_Analytics.twbx`) or publishing to **Tableau Public** using the verified extracts in `tableau/extracts/`.

> **Local Environment Note:** `Tableau Public (Apple silicon).app` is installed on this macOS machine in `/Applications`. Because Tableau Public Desktop cannot be reliably scripted end-to-end to emit `.twbx` XML archives, this project ships **verified CSV extracts**, **exact calculated fields/LODs**, **5-dashboard blueprints**, and an **interactive standalone HTML preview** (`tableau/portfolio_preview.html`). Follow the steps below (~45–60 minutes) to assemble the live Tableau workbook manually.

---

## Step 1: Prepare & Verify Extracts

All Tableau-ready CSV files live in `tableau/extracts/`:
- **GA4 E-commerce (Dashboards 1–4):**
  - `mart_executive_kpis.csv` *(copied from `data/marts/`)*
  - `funnel_metrics.csv`
  - `channel_performance.csv`
  - `cohort_metrics.csv`
  - `rfm_segments.csv`
- **Cookie Cats A/B Test (Dashboard 5 — INDEPENDENT data source):**
  - `experiment_results.csv`
  - `cookie_cats_summary.csv`

Verify file presence and row counts before opening Tableau:
```bash
wc -l tableau/extracts/*.csv
```

---

## Step 2: Connect Data Sources (Keep GA4 & Cookie Cats Separate!)

1. Open **Tableau Public (Apple silicon)** (or Tableau Desktop).
2. Click **Connect → Text File** and add the GA4 extracts as **separate logical data sources** (do NOT join `experiment_results.csv` or `cookie_cats_summary.csv` to any GA4 table!).
   - Recommended connection structure:
     - Data Source 1: `GA4_Executive_KPIs` (`mart_executive_kpis.csv`)
     - Data Source 2: `GA4_Funnel` (`funnel_metrics.csv`)
     - Data Source 3: `GA4_Channels` (`channel_performance.csv`)
     - Data Source 4: `GA4_Cohorts` (`cohort_metrics.csv`)
     - Data Source 5: `GA4_RFM` (`rfm_segments.csv`)
     - Data Source 6: `CookieCats_Results` (`experiment_results.csv`)
     - Data Source 7: `CookieCats_Summary` (`cookie_cats_summary.csv`)
3. Double-check column data types on each Data Source tab:
   - Dates (`event_date`, `cohort_period`) → `Date`
   - Numeric metrics (`revenue`, `users`, `p_value`, `abs_diff`, etc.) → `Number (decimal)` or `Number (whole)`
   - Booleans (`is_censored`, `significant`) → `Boolean`
   - IDs / Labels (`channel_group`, `stage_name`, `metric`, `cohort`) → `String`

---

## Step 3: Create Parameters & Calculated Fields

1. Open a blank worksheet and create the 6 parameters listed in Section 1 of [`calculated_fields_and_lods.md`](calculated_fields_and_lods.md):
   - `p_Metric_Selector`
   - `p_Funnel_Grain`
   - `p_Cohort_Grain`
   - `p_Checkout_Uplift_pp`
   - `p_Significance_Alpha`
   - `p_Show_Sensitivity_Cohort`
2. On each respective data source, create the calculated fields and LOD expressions verbatim from Sections 2–6 of [`calculated_fields_and_lods.md`](calculated_fields_and_lods.md).
3. Apply default number formats:
   - Currency: `$#,##0` (or `$#,##0.00` for AOV / Rev per User)
   - Percentages: `0.00%` (funnel & A/B rates), `0.0%` (axes)
   - Percentage points: `+0.00" pp";-0.00" pp";0.00" pp"`

---

## Step 4: Build Worksheets & Configure Design System

For each dashboard in [`dashboard_blueprints.md`](dashboard_blueprints.md):
1. Set workbook formatting (**Format → Workbook**):
   - Font: `Inter` (or `Tableau Book`), base text `#1E293B`
   - Gridlines: Off or faint `#E2E8F0`
2. Configure custom colors using the hex palette in `dashboard_blueprints.md`:
   - Navy `#0F2744`, Teal `#1B998B`, Blue `#3A7CA5`, Amber `#E9A03B`, Coral `#D9534F`
3. Build every sheet listed in the Sheet Inventory (Sheets 1.0–1.5, 2.1–2.4, 3.1–3.4, 4.1–4.4, 5.1–5.4).
4. Add reference lines (Section 7 of `calculated_fields_and_lods.md`), especially:
   - Cyber Monday (`2020-11-30`, `$11,990`) pin on Sheet 1.1
   - `0.00 pp` zero-effect vertical line on Sheet 5.2 (Forest Plot)
   - `45,094.5` expected 50/50 split line on Sheet 5.3 (SRM)
5. Customize tooltips using the templates in Section 7 of `calculated_fields_and_lods.md`.

---

## Step 5: Assemble the 5 Interconnected Dashboards

1. Create 5 dashboards named:
   1. `Executive Growth Overview`
   2. `Conversion Funnel Intelligence`
   3. `Customer Retention & Segmentation`
   4. `Acquisition & Growth Intelligence`
   5. `Experimentation Intelligence`
2. Set every dashboard size to **Fixed: `1440 × 900`**.
3. Use **Horizontal / Vertical Layout Containers** with `#F5F7FA` dashboard background, `#FFFFFF` inner card backgrounds, `12 px` inner padding, and `1 px` `#DCE3EC` borders.
4. Add a **top navigation bar** of 5 **Navigation Objects** pointing to each dashboard, styling the active tab with `#0F2744` fill and white text.
5. Configure **Dashboard Actions**:
   - Dashboard 1: `Filter` action from Sheet 1.3 (Channel bar) → Sheets 1.1 & 1.4.
   - Dashboard 1: `Go to Sheet` action from Sheet 1.4 (Funnel snapshot) → Dashboard 2.
   - Dashboard 4: `Highlight` action from Sheet 4.1 (Channel bubble) → Sheets 4.2 & 4.4.
   - Verify **NO** actions or global filters cross between Dashboards 1–4 (GA4) and Dashboard 5 (Cookie Cats).

---

## Step 6: Save, Export & Capture Screenshots

1. Verify every dashboard displays zero broken fields, zero overlapping labels, and clean tooltips.
2. Check that **SRM warning (`χ² = 6.90, p = 0.0086`)** and **device NS test (`χ² = 2.32, p = 0.313`)** annotations are visible without hovering.
3. Save/Publish:
   - **Tableau Public:** `File → Save to Tableau Public...` (copy public URL into `README.md`).
   - **Tableau Desktop:** `File → Save As...` → `tableau/GrowthLens_Analytics.twbx` (Packaged Workbook).
4. Export high-resolution PNG screenshots (`Dashboard → Export Image...`) to `tableau/screenshots/`:
   - `01_executive_growth_overview.png`
   - `02_conversion_funnel_intelligence.png`
   - `03_customer_retention_segmentation.png`
   - `04_acquisition_growth_intelligence.png`
   - `05_experimentation_intelligence.png`

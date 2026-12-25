# GrowthLens — Resume Bullets & Technical Interview Guide

Evidence-based portfolio bullets and concise technical Q&A grounded strictly in verified GrowthLens deliverables.

---

## 1. Resume-Ready Project Bullets

> **GrowthLens — Product Growth & Experimentation Analytics Platform** | *SQL, DuckDB, dbt Core, Python, BigQuery, Excel, Tableau*
> - Engineered an end-to-end medallion analytics warehouse in **DuckDB + dbt Core** over **4.30M real GA4 e-commerce events** (`270K` users, `360K` sessions, `$362K` revenue), building **19 SQL/dbt models**, **5 macros**, and **92 automated data-quality & reconciliation tests** (100% passing).
> - Analyzed strict sequential user/session conversion funnels, revealing **77.2% cart** and **43.3% checkout abandonment**, **4.55× higher CVR** on returning sessions (`66.4%` of revenue), and **no significant device conversion gap** (χ² = 2.32, *p* = 0.313); sized checkout uplift scenarios at **+$6.4K–$25.6K** per 92 days.
> - Conducted cohort retention & rule-based RFM segmentation (`Gini = 0.535`), identifying **248 Champions (0.09% of users)** driving **16.6% of revenue** and **1,864 At-Risk holiday buyers** holding **39.0% of revenue**.
> - Executed a rigorous **Cookie Cats A/B test** (`n = 90,189` players): flagged an **SRM warning** (χ² = 6.90, *p* = 0.0086), applied two-proportion z-tests, **10,000-iter bootstrap**, Holm-Bonferroni correction, power/MDE sizing, and outlier sensitivity (49,854-round player), recommending **HOLD on `gate_40`** after a **−0.82 pp `retention_7` drop** (*p* = 0.0016, Holm *p* = 0.0047).
> - Built executive BI deliverables including an **8-tab formula-driven Excel workbook**, **5-dashboard Tableau specification & LOD package** with **15 verified extracts**, an interactive standalone HTML BI preview, and a **35/36 passing pytest audit suite**.

---

## 2. Technical Interview Prep Q&A

### Q1: Why did you keep GA4 and Cookie Cats completely separate?
They come from different companies (Google Merchandise Store vs. Tactile Entertainment), domains (web e-commerce vs. mobile gaming), schemas, and time periods. Joining them would be methodologically invalid. GrowthLens treats GA4 as an **observational product/customer intelligence case study** and Cookie Cats as an **independent randomized experimentation case study**.

### Q2: Why did you report *both* strict sequential and unordered (`any_order`) funnels?
In real GA4 exports, users persist carts across sessions or experience missing upstream events. Reporting only unordered counts overstates funnel conversion (**1.64%** user CVR vs. **1.06%** strict sequential), while hiding the gap obscures cross-session behavior. Presenting both gives stakeholders exact precision and full transparency.

### Q3: How did you handle data quality discrepancies like gross vs. deduplicated revenue?
Raw GA4 has **5,692 `purchase` events** totaling **$362,165.00**, but **906** events lack valid `transaction_id` and **450** have zero/null revenue. Rather than silently dropping rows, I reconciled every layer explicitly: `mart_executive_kpis` matches gross event totals (**$362,165.00**), Phase 4 reports valid txn_id + rev > 0 (**4,786 events / $330,348.00**), and `fct_transactions` deduplicates on `transaction_id` (**4,475 rows / $309,035.00**).

### Q4: Why did you flag SRM in Cookie Cats, and does it invalidate the test?
SRM (`gate_30`: 44,700 vs. `gate_40`: 45,489; χ² = 6.9024, *p* = 0.0086) means a 789-user imbalance would happen <1% of the time under a true 50/50 split. In production, SRM is a **ship-blocker** because it can signal a randomization bug, client crash bias, or differential filtering. Even though `retention_7` drops sharply (−0.82 pp, *p* = 0.0016) across all 3 sensitivity cuts, the right recommendation is: **do not ship `gate_40` AND audit the assignment pipeline before running follow-up experiments**.

### Q5: How did the extreme outlier (`userid = 6390605`, 49,854 rounds) affect your conclusion?
That single `gate_30` player logged nearly **17×** more rounds than the 2nd highest user (2,961). Removing that single row collapsed the raw mean difference in `sum_gamerounds` from **−1.16** to **−0.04 rounds** (*p* = 0.376 → 0.950), demonstrating why skewed engagement metrics require non-parametric tests (Mann-Whitney U), log transforms, and outlier sensitivity audits. Importantly, `retention_7` remained virtually identical (−0.82 pp, *p* = 0.0016).

### Q6: Why didn't you report CAC, ROAS, or LTV?
The GA4 sample dataset contains **no advertising spend, COGS, or multi-year history** (only a 92-day window with pseudonymous `user_pseudo_id`). Reporting fabricated CAC/ROAS or calling 3-month revenue "LTV" would mislead decision-makers. Instead, I reported **observed revenue**, **revenue per user**, and **channel conversion/W1 retention**, while documenting cost instrumentation as a P2 engineering recommendation.

### Q7: How did you guarantee your numbers were trustworthy across SQL, dbt, Python, Excel, and Tableau?
I built an independent automated `pytest` suite (`tests/test_data_integrity.py`, `test_reconciliation.py`, `test_statistics.py`, `test_repo_hygiene.py`) plus **92 dbt tests** (including 8 custom singular reconciliation tests). Key totals and Cookie Cats statistics were independently recomputed from raw files and verified to match across all layers.

# GrowthLens — Executive Summary

**Project:** GrowthLens Product Growth & Experimentation Analytics  
**Reporting Period (GA4):** `2020-11-01` to `2021-01-31` (92 days, Google Merchandise Store obfuscated sample)  
**Experimentation Case Study:** Cookie Cats Mobile Game A/B Test (`n = 90,189` players, **strictly independent** from GA4)

---

## Business Headline

Across **4,295,584 GA4 events**, **270,154 unique pseudonymous users**, and **360,129 sessions**, the platform generated **$362,165.00** in observed purchase revenue from **5,692 `purchase` events** (**4,452** distinct non-null `transaction_id`, **4,419** distinct purchasers, **$63.63** average revenue per purchase event).

Separately, in the randomized **Cookie Cats** A/B test, moving the first progression gate from level 30 (`gate_30`) to level 40 (`gate_40`) **significantly decreased Day 7 retention by −0.82 percentage points** (19.02% → 18.20%, *p* = 0.0016, Holm-Bonferroni *p* = 0.0047). **Recommendation: Do NOT ship `gate_40`; keep the gate at level 30 and audit the assignment pipeline for an observed Sample Ratio Mismatch (*p* = 0.0086).**

---

## Key Verified Metrics at a Glance

### GA4 E-Commerce (Observational)

| KPI | Verified Value | Analytical Context |
|---|---:|---|
| Total Events | **4,295,584** | 92 daily tables (`20201101`–`20210131`) |
| Unique Users (`user_pseudo_id`) | **270,154** | Pseudonymous browser/app identifiers |
| Total Sessions | **360,129** | 82.47% of users record only 1 session |
| Purchase Events / Distinct `transaction_id` | **5,692 / 4,452** | 906 missing/`(not set)` `transaction_id` |
| Distinct Purchasers | **4,419** | 1.64% any-order user CVR |
| Observed Purchase Revenue | **$362,165.00** | Nov $144,260 · Dec $160,555 · Jan $57,350 (−64.3%) |
| Avg Revenue per Purchase Event | **$63.63** | Peak day: Cyber Monday `2020-11-30` ($11,990) |
| Strict Sequential User CVR | **1.06%** | 270,154 → 61,252 view → 12,538 cart → 5,034 chk → 2,856 pur |
| Cart / Checkout Abandonment (User Seq) | **77.22% / 43.27%** | Session seq: 81.31% / 47.67% |
| Returning vs. New Session CVR (any) | **3.10% vs. 0.68%** | **4.55×** higher; **66.4% of revenue** ($240,497) |
| Device User CVR (Desktop / Mobile / Tablet) | **1.60% / 1.68% / 1.63%** | **No significant gap** (χ² = 2.32, *p* = 0.313) |
| Avg Weekly W1 / W4 Retention | **4.80% / 1.23%** | Complete (non-censored) cohorts only |
| Repeat Purchaser Rate | **17.54%** (events) | 775 ≥2 purchase events · 502 (11.36%) ≥2 distinct tx_id |
| Purchaser Revenue Concentration | **Gini = 0.5349** | Top 10% = **39.45%** · Top 20% = **56.53%** rev |

### Cookie Cats A/B Test (Randomized Experiment — Independent)

| Metric | `gate_30` (Ctrl) | `gate_40` (Treat) | Lift (`40 − 30`) | 95% CI | Raw *p* (Holm *p*) | Decision |
|---|---:|---:|---:|---:|---:|---|
| Sample Size (SRM Check) | 44,700 (49.56%) | 45,489 (50.44%) | +789 users | ±294 band | χ² = 6.90, *p* = **0.0086** | **SRM WARNING** |
| **`retention_7` (Primary)** | **19.02%** | **18.20%** | **−0.82 pp (−4.31%)** | `[−1.33, −0.31]` pp | **0.0016 (0.0047)** | **DO NOT SHIP** |
| `retention_1` (Secondary) | 44.82% | 44.23% | −0.59 pp (−1.32%) | `[−1.24, +0.06]` pp | 0.0744 (0.1004) | Not significant |
| `sum_gamerounds` (MW U) | Median 17 | Median 16 | −1.0 round | — | 0.0502 (0.1004) | Borderline / NS |

---

## Five Most Important Findings

1. **Funnel friction is concentrated in discovery, cart-to-checkout, and checkout — NOT mobile UX.** Only **22.67%** of users view a product, **77.22%** of cart adders do not reach checkout sequentially, and **43.27%** abandon checkout. Meanwhile, mobile user conversion (`1.68%`) matches or slightly exceeds desktop (`1.60%`, *p* = 0.313).
2. **Returning intent and Referral traffic outperform broad acquisition.** Returning sessions convert **4.55×** higher than first sessions (`$240,497`, 66.4% of revenue), and **Referral** delivers the strongest clean channel CVR (`1.86%` vs. `1.53%` Organic/Paid) and W1 retention (`5.36%`).
3. **Revenue is highly concentrated among a small purchaser core.** Just **248 Champions / High-Value users (0.09% of all users)** generate **$59,987 (16.56% of total revenue)**, while **1,864 At-Risk holiday purchasers** account for **$141,050 (38.95% of revenue)**.
4. **Checkout optimization represents meaningful illustrative upside.** Lifting sequential checkout completion from `56.73%` by **+2 to +8 pp** corresponds to **+$6,406 (+1.77%) to +$25,624 (+7.08%)** per 92 days (holding traffic and `$63.63` AOV constant — requires A/B validation).
5. **Cookie Cats proves why effect size, SRM checks, and outlier audits matter.** `gate_40`'s Day 7 retention drop holds across every sensitivity cut (`−0.81 pp` to `−0.83 pp`, all *p* ≤ 0.0026), representing **~820 fewer retained players per 100k installs**, while a single outlier (`userid = 6390605`, **49,854 rounds**) distorted raw mean engagement from `−0.04` to `−1.16` rounds.

---

## Immediate Strategic Actions

1. **Keep `gate_30` in production** (Cookie Cats) and audit the randomization/logging pipeline for the observed SRM (`p = 0.0086`).
2. **Run a Checkout Simplification A/B Test** (GA4 e-commerce) targeting the **43.27%** sequential user checkout drop-off (express payment, shipping transparency, guest checkout).
3. **Launch Segmented Cart-Recovery & Win-Back Tests** timed to verified customer rhythms: cart/browse nudges within **48 hours** (P75 user time-to-purchase = `47.70 hrs`), second-purchase nudges at **12–23 days** (median >1d gap = `11.74 days`), and win-back campaigns for **1,864 At-Risk buyers (`$141,050` historical revenue)**.
4. **Instrument Advertising Cost & Transaction ID Integrity** before making CAC/ROAS budget reallocation decisions (`906` purchase events currently lack valid `transaction_id`).

*For detailed action plans, risk registers, sensitivity scenarios, and the experimentation roadmap, see [`recommendations.md`](recommendations.md).*

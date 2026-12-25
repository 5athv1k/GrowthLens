# GrowthLens — Prioritized Recommendations, Growth Scenarios & Experimentation Roadmap

Every recommendation below is grounded strictly in verified GrowthLens metrics and explicitly separates **observational findings / hypotheses** (GA4 E-commerce) from **causal randomized evidence** (Cookie Cats A/B Test).

---

## 1. Prioritized Action Matrix

| Priority | Initiative | Domain | Evidence Type | Effort | Est. Impact (92d / Scale) | Risk |
|---|---|---|---|---|---|---|
| **P0** | Keep `gate_30`; Do NOT ship `gate_40` & audit SRM pipeline | Cookie Cats | **Causal** (w/ SRM flag) | Low | Saves **~820 Day-7 retained players per 100k installs** | Low |
| **P1** | Checkout Flow Simplification A/B Test | GA4 E-commerce | Observational → Test | Medium | **+$6,406 to +$25,624** (+1.77% to +7.08% rev) | Low |
| **P1** | Cart & Browse Abandonment Recovery (48-hr window) | GA4 E-commerce | Observational → Test | Medium | Targets **77.22% cart drop-off** & **87,338 Engaged Non-Purchasers** | Low–Med |
| **P2** | At-Risk Holiday Buyer Win-Back & Second-Purchase Nudges | GA4 E-commerce | Observational → Test | Low–Med | Targets **1,864 At-Risk ($141,050)** & **248 Champions ($59,987)** | Medium |
| **P2** | Fix `transaction_id` & Cost Data Instrumentation | GA4 Analytics Eng | Data Quality Audit | Medium | Unlocks true CAC/ROAS & resolves **906 null tx_id / 450 $0 rev** | Low |
| **P3** | Shift Testing Focus Away from Mobile-Only Redesigns | GA4 Product | Observational (χ² NS) | Low | Avoids wasted eng effort (no device gap, *p* = 0.313) | Low |

---

## 2. Detailed Recommendations

### R1 (P0 — Cookie Cats): Hold `gate_30` & Audit Randomization for SRM
- **Problem:** Should the product team move the first forced progression gate from level 30 to level 40?
- **Evidence:** In `n = 90,189` players, `gate_40` reduced primary outcome `retention_7` from **19.02% → 18.20%** (**−0.82 pp**, −4.31% rel, 95% CI `[−1.33, −0.31] pp`, z = −3.16, *p* = 0.0016, Holm *p* = 0.0047). Sensitivity checks confirm this across all 3 cuts (excl. outlier −0.82 pp, excl. 0-round −0.81 pp, trimmed top 1% −0.83 pp). However, an **SRM warning** exists (`gate_30`: 44,700 vs. `gate_40`: 45,489; χ² = 6.9024, *p* = 0.0086).
- **Interpretation:** Keeping players waiting earlier (level 30) may prevent early-session fatigue (hedonic adaptation prevention). Regardless, the SRM signals a possible assignment/logging defect.
- **Action:** Retain `gate_30` in production; audit hash-based assignment, client-version filters, and bot/QA exclusion rules before launching future experiments.
- **Impact:** Prevents losing ~820 retained Day-7 players per 100,000 new installs.
- **Measurement & Success Criteria:** Post-fix A/A test shows SRM *p* > 0.05 across ≥50k installs before running any new gate test (e.g., level 25 vs. 30 vs. 35).

### R2 (P1 — GA4): Checkout Flow Simplification A/B Test
- **Problem:** **43.27%** of sequential user-level checkout starters (`2,178` of `5,034`) and **47.67%** of session-level checkout starters fail to complete a purchase.
- **Evidence:** Strict sequential user CVR drops from `5,034` (`begin_checkout`) to `2,856` (`purchase`), a `56.73%` step completion rate.
- **Interpretation:** Observational data cannot identify *why* users abandon (e.g., shipping costs vs. account creation vs. payment friction) — never attribute abandonment to an unmeasured cause.
- **Action:** Run a randomized A/B test comparing current checkout against a streamlined variant (guest checkout default, upfront shipping estimate, express pay buttons).
- **Estimated Impact (Illustrative 92d):** **+$6,406 (+1.77%)** at +2 pp to **+$25,624 (+7.08%)** at +8 pp lift (see Section 3).
- **Risks:** Express payment could slightly change AOV or refund rate; monitor payment error rates as guardrails.
- **Measurement & Success Criteria:** Primary metric = Checkout-to-Purchase CVR (`begin_checkout → purchase`). Guardrails = AOV (`$63.63`), page load latency, payment failure rate. Ship only if positive *p* < 0.05, no SRM, and non-inferior AOV.

### R3 (P1 — GA4): Cart & Browse Abandonment Recovery Within 48 Hours
- **Problem:** **77.22%** of sequential cart adders never begin checkout, and **87,338 Engaged Non-Purchasers** (32.33% of all users) average 1.90 sessions without purchasing.
- **Evidence:** Same-session `view_item → purchase` median is **12.79 min** (P75 **23.57 min**); user-level median is **0.65 hrs** (P75 **47.70 hrs**, P90 **14.1 days**). Returning sessions convert **4.55×** higher than new sessions (`3.10%` vs. `0.68%`, χ² = 3,164.23, *p* < 0.001).
- **Interpretation:** Users who miss the initial ~13-minute impulse window rarely convert unless they return within 2 days.
- **Action:** Test automated cart-reminder email/onsite banner triggered at `T+2 hrs` and `T+24 hrs` (vs. holdout control).
- **Measurement & Success Criteria:** Primary metric = 7-day incremental conversion rate among cart abandoners (holdout comparison). Guardrail = unsubscribe/spam complaint rate.

### R4 (P2 — GA4): Lifecycle Retention — Champions VIP, 12–23d Re-engagement & Holiday Win-Back
- **Problem:** **82.47%** of users visit only once; monthly M1 retention falls from **5.86%** (Nov) to **2.53%** (Dec); **1,864 At-Risk purchasers** hold **$141,050 (38.95% of revenue)**.
- **Evidence:** Repeat buyers represent **17.54%** (775 users, ≥2 purchase events) with **11.74 days** median >1d inter-purchase time (P75 **23.20 days**). **248 Champions (0.09% of users)** generate **$59,987 (16.56% of revenue)**; purchaser Gini = **0.5349**.
- **Action:**
  - **Champions (248 users):** Early access / loyalty perks (protect high-LTV core).
  - **First-time buyers (Recent 955 + Occasional 1,049):** Trigger personalized cross-sell **12–23 days** post-purchase (aligned to observed Apparel dominance: `$171,727` item revenue).
  - **At-Risk holiday buyers (1,864 users):** Run a holdout-tested seasonal clearance/win-back campaign.
- **Risks:** Holiday-only gift shoppers may naturally ignore off-season emails; discount sensitivity can erode margin (unmeasured without COGS).
- **Success Criteria:** Incremental 30-day repeat purchase rate vs. randomized holdout group (no promo fatigue).

### R5 (P2 — Analytics Engineering): Repair Tracking & Add Cost Feeds
- **Problem:** **906 of 5,692** purchase events have null/`(not set)` `transaction_id`, **450** have zero/null revenue, and **no advertising cost or COGS data** exists.
- **Action:** Enforce server-side `transaction_id` generation, deduplicate re-fired client purchase events (`938 of 1,273` inter-purchase gaps ≤1 day), and join ad-platform spend exports (`google_ads`, etc.) into a future `fct_ad_spend` table.
- **Success Criteria:** <1% null `transaction_id` rate; unlocks true **CAC, ROAS, and net-margin ROI**.

### R6 (P3 — Product Strategy): Avoid Prioritizing Mobile-Only Conversion Overhauls
- **Evidence:** Mobile user CVR (**1.68%**) slightly exceeds desktop (**1.60%**) and tablet (**1.63%**); chi-square **χ² = 2.32, *p* = 0.313** (user) and **χ² = 3.99, *p* = 0.136** (session).
- **Action:** Keep routine mobile QA, but direct scarce experimentation bandwidth toward cross-device checkout completion and repeat-buyer retention rather than a mobile-specific conversion rescue.

---

## 3. Transparent Growth Scenarios & Sensitivity Analysis (GA4 — 92-Day Baseline)

**Baseline Assumptions (verified):** `5,034` sequential user-level checkout starters · `56.73%` completion rate (`2,856` seq purchasers) · `$63.63` avg rev/purchase event · `$362,165` total 92-day revenue. *Assumes traffic, upstream funnel rates, and AOV remain constant (linear, non-causal sizing).*

| Scenario | Assumed Checkout Lift | Resulting Chk→Pur CVR | Incremental Purchases (92d) | Incremental Revenue (92d) | Total Projected Revenue | % Revenue Lift |
|---|---:|---:|---:|---:|---:|---:|
| **Baseline** | +0.0 pp | 56.73% | 0.0 | $0 | $362,165 | 0.00% |
| **Conservative** | +2.0 pp | 58.73% | +100.7 | **+$6,406** | $368,571 | +1.77% |
| **Moderate** | +5.0 pp | 61.73% | +251.7 | **+$16,015** | $378,180 | +4.42% |
| **Optimistic** | +8.0 pp | 64.73% | +402.7 | **+$25,624** | $387,789 | +7.08% |

> **Sensitivity Note:** If a checkout optimization also shifted AOV by −5% (e.g., due to removing upsell friction), the Moderate (+5 pp) scenario would net **+$15,214** incremental purchases before any margin effect on existing orders. Always validate **total revenue per session** (RPV), not just conversion rate.

---

## 4. Future A/B Experimentation Roadmap

Using `statsmodels` two-proportion power sizing (two-sided α = 0.05, 80% power, 50/50 split):

| Quarter / Wave | Hypothesis | Primary Metric | Target MDE | Est. Sample Size (Per Arm) | Prerequisite |
|---|---|---|---:|---:|---|
| **Wave 1** | Cookie Cats A/A Assignment Audit | SRM χ² p-value | 0.00 pp (balance) | ~25,000 / arm | Pipeline log audit |
| **Wave 2** | Guest / Express Checkout reduces abandonment | Checkout→Purchase CVR (`56.73%` base) | +3.0 pp | **~4,180 / arm** | Clean `transaction_id` |
| **Wave 3** | 2h / 24h Cart Abandonment Email lifts recovery | 7d Cart→Purchase CVR | +2.0 pp | **~9,000 / arm** | Email consent flags |
| **Wave 4** | Apparel PDP Social Proof / Sizing Guide | `view_item → add_to_cart` (`20.47%` base) | +1.5 pp | **~11,900 / arm** | Event schema QA |
| **Wave 5** | Cookie Cats Intermediate Gate (`gate_30` vs `gate_35`) | `retention_7` (`19.02%` base) | +0.82 pp | **~36,544 / arm** | Passing Wave 1 A/A |

*Note: GA4 Wave 2–4 estimates illustrate required traffic under typical weekly volumes; exact duration depends on seasonal run-rate (Nov–Dec peak vs. Jan trough).*

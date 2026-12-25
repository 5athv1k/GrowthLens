# GrowthLens — Cookie Cats A/B Testing & Experimentation Report

> **Dataset Independence Notice:** This report analyzes the real-world **Cookie Cats** mobile game A/B test (`data/raw/experiments/cookie_cats.csv`, SHA-256 `5ab54d761fbddcd50de7b88e4eaf7837cba4569474f50c043a4d17ee342c46bd`). It is **strictly independent** from the GA4 e-commerce analytics pipeline and serves as a standalone experimentation case study.

---

## Executive Summary & Recommendation

**Business Recommendation: DO NOT SHIP `gate_40` (Keep Progression Gate at Level 30) — and Audit Randomization Before Running Follow-Up Tests.**

Moving the first forced progression gate in Cookie Cats from **level 30 (`gate_30`, control)** to **level 40 (`gate_40`, treatment)** produced a **statistically significant decrease in Day 7 retention**, our primary outcome:

- **Primary Outcome (`retention_7`):** `gate_40` dropped from **19.02%** to **18.20%** — an absolute lift of **−0.82 percentage points** (95% Wald CI: `[−1.33 pp, −0.31 pp]`, relative lift **−4.31%**, two-proportion z = −3.16, **p = 0.0016**, Holm-Bonferroni **p = 0.0047**, Cohen's *h* = −0.0211).
- **Bootstrap Confirmation (10,000 resamples):** Only **0.08%** of bootstrap draws favored `gate_40` (`P(gate_30 > gate_40) = 99.92%`, 95% percentile CI: `[−1.34 pp, −0.31 pp]`).
- **Secondary Outcomes:** Day 1 retention (`retention_1`: 44.82% vs. 44.23%, −0.59 pp, p = 0.0744) and game rounds (`sum_gamerounds`: median 17 vs. 16, Mann-Whitney U p = 0.0502) both trend negatively for `gate_40` but do not cross α = 0.05 under Holm-Bonferroni correction.
- **Critical Diagnostic Flag (SRM):** A **Sample Ratio Mismatch (SRM)** is present between `gate_30` (n = 44,700, 49.56%) and `gate_40` (n = 45,489, 50.44%) — a 789-user imbalance (χ² = 6.90, **p = 0.0086**). Because SRM indicates a potential randomization, exposure, or logging defect, the estimated effect should be treated with **caution** until engineering audits the assignment pipeline.

At scale (e.g., per 100,000 newly installed players), a −0.82 pp decline in Day 7 retention translates to **~820 fewer retained players after one week**, making this finding **practically meaningful** for a free-to-play mobile game where retention drives ad impressions and in-app purchase LTV.

---

## 1. Data Audit & Integrity Validation

| Check | Result | Notes |
|---|---|---|
| Source file | `data/raw/experiments/cookie_cats.csv` | Real-world public A/B test dataset |
| SHA-256 | `5ab54d761fbddcd50de7b88e4eaf7837cba4569474f50c043a4d17ee342c46bd` | Verified programmatically in `scripts/run_ab_experiment.py` |
| Row count | **90,189** | Matches expected population |
| Unique `userid` | **90,189** | 0 duplicate users, 0 duplicate rows |
| Missing values | **0** | Complete across all 5 columns |
| Control arm (`gate_30`) | **44,700** (49.56%) | Gate at level 30 |
| Treatment arm (`gate_40`) | **45,489** (50.44%) | Gate at level 40 |
| Negative `sum_gamerounds` | **0** | Valid non-negative counts |
| Zero-round players | **3,994** (4.43%) | `gate_30`: 1,937 (4.33%); `gate_40`: 2,057 (4.52%) |
| Extreme outlier | `userid = 6390605` (`gate_30`) | **49,854 rounds** (`retention_1=False`, `retention_7=True`); 2nd highest is **2,961 rounds** |

> **Data Quality Note on Zero-Round Players:** A small fraction of players with `sum_gamerounds = 0` still record `retention_1 = True` (2.12% in `gate_30`, 2.24% in `gate_40`) or `retention_7 = True` (0.83% vs. 0.63%). This reflects a benign logging boundary (e.g., reopening the app without completing a round) rather than an error, and we explicitly test sensitivity with these users excluded.

---

## 2. Experiment Design Review

- **Randomization Unit:** Individual player (`userid`), assigned at install.
- **Intervention:** Moving the first progression gate (a forced waiting period or in-app purchase prompt) from **level 30** (`gate_30`, control) to **level 40** (`gate_40`, treatment).
- **Observation Window:** First 14 days after install (`sum_gamerounds`), with binary retention indicators at Day 1 and Day 7.
- **Primary Outcome:** `retention_7` — chosen as primary because Day 7 retention better captures durable habit formation and long-term LTV impact than Day 1 retention, and avoids diluting statistical power with excessive primary metrics.
- **Secondary Outcomes:** `retention_1` (early onboarding retention) and `sum_gamerounds` (14-day engagement intensity).
- **Hypotheses (two-sided, α = 0.05):**
  - **H₀:** $p_{40} - p_{30} = 0$ (moving the gate from level 30 to level 40 has no effect on Day 7 retention).
  - **H₁:** $p_{40} - p_{30} \neq 0$ (moving the gate changes Day 7 retention).

---

## 3. Diagnostic Check: Sample Ratio Mismatch (SRM)

Under an intended **50/50 split** across $N = 90,189$ players, each arm should contain **45,094.5** users (95% expected binomial band: ±294 users).

- Observed `gate_30`: **44,700** (−394.5 vs. expected)
- Observed `gate_40`: **45,489** (+394.5 vs. expected)
- Chi-square goodness-of-fit: **χ² = 6.9024, p = 0.0086**

![Sample Ratio Mismatch Check](charts/ab_srm_check.png)

**Interpretation:** An imbalance this large would occur less than **1% of the time** by chance under a true 50/50 randomization. Common causes in mobile game tests include client-version gating, differential caching/crash rates, or asymmetric bot/filtered-user exclusion. While the negative `retention_7` effect is strong (p = 0.0016), **a real-world experimentation team should treat SRM as a ship-blocker** for launching any treatment and inspect assignment logs before trusting the causal estimate at face value.

---

## 4. Core Statistical Results (Intent-to-Treat, Full Cohort)

| Metric (Role) | Test | `gate_30` (Ctrl) | `gate_40` (Treat) | Abs. Diff (`40−30`) | Rel. Lift | 95% CI | Raw p-value | Bonferroni p | Holm p | Effect Size |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `retention_7` (Primary) | Two-prop z-test | 19.02% | 18.20% | **−0.82 pp** | −4.31% | `[−1.33, −0.31] pp` | **0.0016** | **0.0047** | **0.0047** | Cohen's *h* = −0.0211 |
| `retention_7` (Primary) | Bootstrap (10k) | 19.02% | 18.20% | −0.82 pp | −4.32% | `[−1.34, −0.31] pp` | 0.0016 | — | — | P(40>30) = 0.08% |
| `retention_1` (Secondary) | Two-prop z-test | 44.82% | 44.23% | −0.59 pp | −1.32% | `[−1.24, +0.06] pp` | 0.0744 | 0.2232 | 0.1004 | Cohen's *h* = −0.0119 |
| `retention_1` (Secondary) | Bootstrap (10k) | 44.82% | 44.23% | −0.59 pp | −1.32% | `[−1.25, +0.07] pp` | 0.0744 | — | — | P(40>30) = 3.72% |
| `sum_gamerounds` mean (Secondary) | Welch's t-test | 52.46 | 51.30 | −1.16 | −2.21% | `[−3.72, +1.40]` | 0.3759 | — | — | Cohen's *d* = −0.0059 |
| `sum_gamerounds` log1p (Secondary) | Welch's t-test | 2.8889 | 2.8707 | −0.0182 | −1.80% | `[−0.0378, +0.0015]` | 0.0696 | — | — | Cohen's *d* = −0.0121 |
| `sum_gamerounds` rank (Secondary) | Mann-Whitney U | Median 17 | Median 16 | −1.0 | −5.88% | — | 0.0502 | 0.1506 | 0.1004 | Rank-biserial *r* = −0.0075 |
| `sum_gamerounds` median (Secondary) | Bootstrap (10k) | 17 | 16 | −0.92 | −5.44% | `[−1.0, 0.0]` | 0.0028 | — | — | P(40>30) = 0.14% |

*Multiple-comparison adjustment (Bonferroni & Holm-Bonferroni) is applied across the 3 confirmatory ITT tests: `retention_7` (z-test), `retention_1` (z-test), and `sum_gamerounds` (Mann-Whitney U).*

### Retention Rates & Treatment Lift
![Retention Comparison with 95% CIs](charts/ab_retention_comparison.png)

### Bootstrap Resampling (10,000 Iterations, Seed = 42)
![Bootstrap Distributions](charts/ab_bootstrap_distributions.png)

---

## 5. Outlier Impact & Sensitivity Analyses

A single `gate_30` player (`userid = 6390605`) recorded **49,854 game rounds** — nearly **17× higher** than the second-highest player (2,961 rounds). That single record more than doubles `gate_30`'s standard deviation (from **102.06** to **256.72**) and inflates its mean by **+1.11 rounds** (from **51.34** to **52.46**).

![Game Rounds Distribution and Outlier Sensitivity](charts/ab_gamerounds_distribution.png)

| Cohort | `gate_30` n | `gate_40` n | `retention_7` Lift (p) | `retention_1` Lift (p) | Mean Rounds Lift (p) | Mann-Whitney U p |
|---|---:|---:|---:|---:|---:|---:|
| **ITT Full (with 49,854)** | 44,700 | 45,489 | **−0.82 pp (0.0016)** | −0.59 pp (0.0744) | −1.16 (0.3759) | 0.0502 |
| **Excl. Outlier (< 40,000)** | 44,699 | 45,489 | **−0.82 pp (0.0016)** | −0.59 pp (0.0739) | −0.04 (0.9495) | 0.0509 |
| **Excl. 0-Round Players** | 42,763 | 43,432 | **−0.81 pp (0.0026)** | −0.54 pp (0.1147) | −1.10 (0.4185) | 0.1163 |
| **Trimmed Top 1% (≤ 493)** | 44,254 | 45,037 | **−0.83 pp (0.0011)** | −0.60 pp (0.0703) | −0.27 (0.5799) | **0.0479** |

**Key Takeaway:** The **Day 7 retention drop is remarkably robust** across every sensitivity cut (−0.81 pp to −0.83 pp, all p ≤ 0.0026). Meanwhile, the raw mean difference in `sum_gamerounds` collapses from **−1.16** to **−0.04** once the single outlier is removed — demonstrating why non-parametric tests (Mann-Whitney U), log-transformed tests, and outlier sensitivity checks are essential for heavy-tailed engagement data.

---

## 6. Statistical Power, MDE & Future Sample Size Planning

With ~44,700 users per arm (two-sided α = 0.05):
- **`retention_7` MDE at 80% power:** **0.74 pp** (achieved power for the observed −0.82 pp effect: **88.6%**).
- **`retention_1` MDE at 80% power:** **0.93 pp** (achieved power for the observed −0.59 pp effect: **43.0%** — underpowered to detect effects smaller than ~0.9 pp).

![Power Analysis and MDE Curve](charts/ab_power_mde_curve.png)

### Sample Size Planning Table (Per Arm, 50/50 Split, 80% Power, α = 0.05)

| Target Absolute MDE | `retention_7` (baseline 19.02%) | `retention_1` (baseline 44.82%) |
|---:|---:|---:|
| **0.50 pp** | 97,679 / arm | 155,449 / arm |
| **0.82 pp** *(observed)* | 36,544 / arm | 57,832 / arm |
| **1.00 pp** | 24,658 / arm | 38,899 / arm |
| **1.50 pp** | 11,063 / arm | 17,304 / arm |
| **2.00 pp** | 6,281 / arm | 9,742 / arm |

---

## 7. Practical Significance, Limitations & Next Steps

### Why Might an Earlier Gate Improve Day 7 Retention?
While counterintuitive, a forced break at level 30 can benefit retention through **hedonic adaptation prevention**: short enforced pauses slow players down before burnout, keeping gameplay fresh and encouraging return visits over the first week. Delaying the gate to level 40 may allow early binges that accelerate fatigue before the player returns on Day 7.

### Limitations to Communicate to Stakeholders
1. **Unresolved SRM (p = 0.0086):** The 789-user imbalance means we cannot completely rule out an assignment or logging bug.
2. **No covariates or segmentation:** The dataset lacks install date, device/OS, country, acquisition channel, and session-level timestamps, so we cannot check covariate balance, run CUPED variance reduction, or test novelty/time-trend effects.
3. **Definitional overlap:** `sum_gamerounds` is accumulated over 14 days, which includes Days 1 and 7 — players who retain naturally play more rounds, so rounds and retention are mechanically correlated rather than independent checks.
4. **No monetization data:** Without ad revenue or IAP data, we cannot quantify whether `gate_40` offsets its retention loss with higher short-term conversion or vice versa.
5. **Context boundary:** Cookie Cats is a mobile casual puzzle game, and findings are **not** directly transferable to the GA4 e-commerce dataset in GrowthLens.

### Recommended Action Plan
1. **Hold / Keep `gate_30` in production** — do not roll out `gate_40`.
2. **Investigate the SRM** in the assignment/logging pipeline (check randomization hash, client version filters, and bot/QA exclusion rules).
3. **Design a follow-up test** with pre-registered primary metrics, guardrail metrics (revenue per install, crash rate, session length), and SRM monitoring alerting at p < 0.01 before shipping any gate-placement change (e.g., testing intermediate gates such as level 25 or level 35 if further tuning is desired).

---

## Generated Artifacts

- Script: [`scripts/run_ab_experiment.py`](../scripts/run_ab_experiment.py)
- Structured test results: [`data/processed/experiment_results.csv`](../data/processed/experiment_results.csv) (32 rows)
- Cohort summary table: [`data/processed/cookie_cats_summary.csv`](../data/processed/cookie_cats_summary.csv) (8 rows)
- Analysis notebook: [`notebooks/02_ab_testing.ipynb`](../notebooks/02_ab_testing.ipynb)
- Charts:
  - `reports/charts/ab_srm_check.png`
  - `reports/charts/ab_retention_comparison.png`
  - `reports/charts/ab_bootstrap_distributions.png`
  - `reports/charts/ab_gamerounds_distribution.png`
  - `reports/charts/ab_power_mde_curve.png`

#!/usr/bin/env python3
"""
GrowthLens Phase 9 — Cookie Cats A/B Testing Statistical Suite.

Independently analyzes the real-world Cookie Cats mobile game A/B test
(gate_30 control vs. gate_40 treatment). Never mixes with GA4 data.

Outputs:
  - data/processed/experiment_results.csv
  - data/processed/cookie_cats_summary.csv
  - reports/charts/ab_srm_check.png
  - reports/charts/ab_retention_comparison.png
  - reports/charts/ab_bootstrap_distributions.png
  - reports/charts/ab_gamerounds_distribution.png
  - reports/charts/ab_power_mde_curve.png
"""

from __future__ import annotations

import hashlib
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np
import pandas as pd
import seaborn as sns
from scipy import stats
from statsmodels.stats.multitest import multipletests
from statsmodels.stats.power import NormalIndPower
from statsmodels.stats.proportion import proportion_confint, proportions_ztest

# ---------------------------------------------------------------------------
# Configuration & Constants
# ---------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parent.parent
RAW_PATH = ROOT / "data" / "raw" / "experiments" / "cookie_cats.csv"
EXPECTED_SHA256 = "5ab54d761fbddcd50de7b88e4eaf7837cba4569474f50c043a4d17ee342c46bd"

OUT_RESULTS = ROOT / "data" / "processed" / "experiment_results.csv"
OUT_SUMMARY = ROOT / "data" / "processed" / "cookie_cats_summary.csv"
CHARTS_DIR = ROOT / "reports" / "charts"

CONTROL_GROUP = "gate_30"
TREATMENT_GROUP = "gate_40"
ALPHA = 0.05
TARGET_POWER = 0.80
BOOTSTRAP_ITERS = 10_000
SEED = 42

# Palette (colorblind-safe, publication quality)
COLOR_CONTROL = "#1f4e79"    # deep blue (gate_30)
COLOR_TREATMENT = "#d95f02"  # warm amber-orange (gate_40)
COLOR_NEUTRAL = "#4d5b6a"
COLOR_WARN = "#b03030"
COLOR_PASS = "#2a7b4f"


# ---------------------------------------------------------------------------
# Helper Functions
# ---------------------------------------------------------------------------
def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def cohens_h(p_treat: float, p_ctrl: float) -> float:
    """Cohen's h effect size for two proportions (treatment minus control)."""
    return 2.0 * (math.asin(math.sqrt(p_treat)) - math.asin(math.sqrt(p_ctrl)))


def cohens_d_welch(x_treat: np.ndarray, x_ctrl: np.ndarray) -> float:
    """Standardized mean difference using pooled average variance."""
    v1, v2 = np.var(x_treat, ddof=1), np.var(x_ctrl, ddof=1)
    pooled_sd = math.sqrt((v1 + v2) / 2.0)
    return (float(np.mean(x_treat)) - float(np.mean(x_ctrl))) / pooled_sd if pooled_sd > 0 else 0.0


def wald_diff_ci(
    x_treat: int, n_treat: int, x_ctrl: int, n_ctrl: int, alpha: float = ALPHA
) -> tuple[float, float]:
    p_t = x_treat / n_treat
    p_c = x_ctrl / n_ctrl
    diff = p_t - p_c
    se = math.sqrt(p_t * (1.0 - p_t) / n_treat + p_c * (1.0 - p_c) / n_ctrl)
    z = stats.norm.ppf(1.0 - alpha / 2.0)
    return diff - z * se, diff + z * se


def wilson_ci(x: int, n: int, alpha: float = ALPHA) -> tuple[float, float]:
    lo, hi = proportion_confint(x, n, alpha=alpha, method="wilson")
    return float(lo), float(hi)


def bootstrap_prop_diff(
    arr_ctrl: np.ndarray,
    arr_treat: np.ndarray,
    n_iter: int = BOOTSTRAP_ITERS,
    rng: np.random.Generator | None = None,
) -> np.ndarray:
    """Vectorized parametric-equivalent bootstrap using Binomial draws (exact for binary outcomes)."""
    if rng is None:
        rng = np.random.default_rng(SEED)
    n_c, p_c = len(arr_ctrl), float(np.mean(arr_ctrl))
    n_t, p_t = len(arr_treat), float(np.mean(arr_treat))
    boot_c = rng.binomial(n_c, p_c, size=n_iter) / n_c
    boot_t = rng.binomial(n_t, p_t, size=n_iter) / n_t
    return boot_t - boot_c


def bootstrap_stat_diff(
    arr_ctrl: np.ndarray,
    arr_treat: np.ndarray,
    stat: str = "mean",
    n_iter: int = BOOTSTRAP_ITERS,
    rng: np.random.Generator | None = None,
    batch_size: int = 1000,
) -> np.ndarray:
    """Non-parametric bootstrap for difference (treatment - control) in mean or median."""
    if rng is None:
        rng = np.random.default_rng(SEED)
    n_c, n_t = len(arr_ctrl), len(arr_treat)
    out = np.empty(n_iter, dtype=np.float64)
    for start in range(0, n_iter, batch_size):
        b = min(batch_size, n_iter - start)
        idx_c = rng.integers(0, n_c, size=(b, n_c))
        idx_t = rng.integers(0, n_t, size=(b, n_t))
        if stat == "mean":
            out[start : start + b] = arr_treat[idx_t].mean(axis=1) - arr_ctrl[idx_c].mean(axis=1)
        elif stat == "median":
            out[start : start + b] = (
                np.median(arr_treat[idx_t], axis=1) - np.median(arr_ctrl[idx_c], axis=1)
            )
        else:
            raise ValueError(f"Unsupported stat: {stat}")
    return out


def compute_mde_proportion(
    p_baseline: float, n_ctrl: int, n_treat: int, alpha: float = ALPHA, power: float = TARGET_POWER
) -> tuple[float, float]:
    """Return (MDE in absolute proportion points, Cohen's h MDE) for two-sided test."""
    analysis = NormalIndPower()
    ratio = n_treat / n_ctrl
    h_mde = float(
        analysis.solve_power(effect_size=None, nobs1=n_ctrl, alpha=alpha, power=power, ratio=ratio)
    )
    # Invert Cohen's h around p_baseline (positive direction)
    phi_t = math.asin(math.sqrt(p_baseline)) + h_mde / 2.0
    p_t = math.sin(phi_t) ** 2
    return p_t - p_baseline, h_mde


def compute_sample_size_for_mde(
    p_baseline: float, abs_mde: float, alpha: float = ALPHA, power: float = TARGET_POWER
) -> int:
    analysis = NormalIndPower()
    h = abs(cohens_h(p_baseline + abs_mde, p_baseline))
    n_per_arm = analysis.solve_power(effect_size=h, nobs1=None, alpha=alpha, power=power, ratio=1.0)
    return int(math.ceil(n_per_arm))


def build_cohorts(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Define Intent-to-Treat and sensitivity analysis cohorts."""
    outlier_thresh = 40_000  # removes only userid 6390605 (49,854 rounds)
    p99 = float(df["sum_gamerounds"].quantile(0.99))
    return {
        "itt_full": df.copy(),
        "excl_outlier": df[df["sum_gamerounds"] < outlier_thresh].copy(),
        "excl_zero_rounds": df[df["sum_gamerounds"] > 0].copy(),
        "trimmed_top_1pct": df[df["sum_gamerounds"] <= p99].copy(),
    }


# ---------------------------------------------------------------------------
# Summary Table Builder
# ---------------------------------------------------------------------------
def build_summary_table(cohorts: dict[str, pd.DataFrame]) -> pd.DataFrame:
    rows: list[dict] = []
    for cohort_name, cdf in cohorts.items():
        for version in (CONTROL_GROUP, TREATMENT_GROUP):
            sub = cdf[cdf["version"] == version]
            n = len(sub)
            r1_sum = int(sub["retention_1"].sum())
            r7_sum = int(sub["retention_7"].sum())
            r1_rate = r1_sum / n
            r7_rate = r7_sum / n
            r1_lo, r1_hi = wilson_ci(r1_sum, n)
            r7_lo, r7_hi = wilson_ci(r7_sum, n)
            gr = sub["sum_gamerounds"]
            rows.append(
                {
                    "cohort": cohort_name,
                    "version": version,
                    "n_users": n,
                    "share_of_cohort": round(n / len(cdf), 6),
                    "zero_round_users": int((gr == 0).sum()),
                    "zero_round_pct": round(float((gr == 0).mean()), 6),
                    "retention_1_count": r1_sum,
                    "retention_1_rate": round(r1_rate, 6),
                    "retention_1_wilson_lo": round(r1_lo, 6),
                    "retention_1_wilson_hi": round(r1_hi, 6),
                    "retention_7_count": r7_sum,
                    "retention_7_rate": round(r7_rate, 6),
                    "retention_7_wilson_lo": round(r7_lo, 6),
                    "retention_7_wilson_hi": round(r7_hi, 6),
                    "gamerounds_mean": round(float(gr.mean()), 4),
                    "gamerounds_std": round(float(gr.std(ddof=1)), 4),
                    "gamerounds_median": round(float(gr.median()), 4),
                    "gamerounds_iqr": round(float(gr.quantile(0.75) - gr.quantile(0.25)), 4),
                    "gamerounds_p90": round(float(gr.quantile(0.90)), 4),
                    "gamerounds_p99": round(float(gr.quantile(0.99)), 4),
                    "gamerounds_max": int(gr.max()),
                }
            )
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Statistical Analysis Suite
# ---------------------------------------------------------------------------
def analyze_cohort(
    cohort_name: str,
    cdf: pd.DataFrame,
    run_bootstrap: bool = False,
    rng: np.random.Generator | None = None,
) -> tuple[list[dict], dict[str, np.ndarray]]:
    ctrl = cdf[cdf["version"] == CONTROL_GROUP]
    treat = cdf[cdf["version"] == TREATMENT_GROUP]
    n_c, n_t = len(ctrl), len(treat)
    results: list[dict] = []
    boot_samples: dict[str, np.ndarray] = {}

    # 1. Sample Ratio Mismatch (SRM)
    chi2_srm, p_srm = stats.chisquare(f_obs=[n_c, n_t], f_exp=[(n_c + n_t) / 2, (n_c + n_t) / 2])
    results.append(
        {
            "cohort": cohort_name,
            "metric": "sample_ratio_mismatch",
            "metric_role": "diagnostic",
            "test_name": "chi_square_goodness_of_fit",
            "control_group": CONTROL_GROUP,
            "treatment_group": TREATMENT_GROUP,
            "n_control": n_c,
            "n_treatment": n_t,
            "control_value": round(n_c / (n_c + n_t), 6),
            "treatment_value": round(n_t / (n_c + n_t), 6),
            "abs_diff": round((n_t - n_c) / (n_c + n_t), 6),
            "rel_lift_pct": round((n_t - n_c) / n_c * 100, 4),
            "ci_95_low": np.nan,
            "ci_95_high": np.nan,
            "test_statistic": round(float(chi2_srm), 6),
            "p_value": round(float(p_srm), 8),
            "effect_size_type": "user_delta",
            "effect_size": float(n_t - n_c),
            "achieved_power": np.nan,
            "mde_80pct_abs": np.nan,
            "notes": (
                "SRM detected (p < 0.05); investigate randomization/logging pipeline."
                if p_srm < ALPHA
                else "No SRM detected at alpha=0.05."
            ),
        }
    )

    # 2. Binary Retention Outcomes: retention_7 (primary), retention_1 (secondary)
    for metric, role in (("retention_7", "primary"), ("retention_1", "secondary")):
        x_c = int(ctrl[metric].sum())
        x_t = int(treat[metric].sum())
        p_c = x_c / n_c
        p_t = x_t / n_t
        abs_diff = p_t - p_c
        rel_lift = (p_t - p_c) / p_c * 100.0
        z_stat, p_val = proportions_ztest([x_t, x_c], [n_t, n_c], alternative="two-sided")
        ci_lo, ci_hi = wald_diff_ci(x_t, n_t, x_c, n_c)
        h_eff = cohens_h(p_t, p_c)
        mde_abs, _ = compute_mde_proportion(p_c, n_c, n_t)
        power_obs = float(
            NormalIndPower().solve_power(
                effect_size=abs(h_eff), nobs1=n_c, alpha=ALPHA, power=None, ratio=n_t / n_c
            )
        )
        results.append(
            {
                "cohort": cohort_name,
                "metric": metric,
                "metric_role": role,
                "test_name": "two_proportion_z_test",
                "control_group": CONTROL_GROUP,
                "treatment_group": TREATMENT_GROUP,
                "n_control": n_c,
                "n_treatment": n_t,
                "control_value": round(p_c, 6),
                "treatment_value": round(p_t, 6),
                "abs_diff": round(abs_diff, 6),
                "rel_lift_pct": round(rel_lift, 4),
                "ci_95_low": round(ci_lo, 6),
                "ci_95_high": round(ci_hi, 6),
                "test_statistic": round(float(z_stat), 6),
                "p_value": round(float(p_val), 8),
                "effect_size_type": "cohens_h",
                "effect_size": round(h_eff, 6),
                "achieved_power": round(power_obs, 4),
                "mde_80pct_abs": round(mde_abs, 6),
                "notes": f"Wald 95% CI for diff (gate_40 - gate_30); Cohen's h={h_eff:.4f}.",
            }
        )

        if run_bootstrap:
            diffs = bootstrap_prop_diff(
                ctrl[metric].to_numpy(dtype=np.float64),
                treat[metric].to_numpy(dtype=np.float64),
                n_iter=BOOTSTRAP_ITERS,
                rng=rng,
            )
            boot_samples[metric] = diffs
            b_lo, b_hi = np.percentile(diffs, [2.5, 97.5])
            p_treat_gt_ctrl = float(np.mean(diffs > 0))
            results.append(
                {
                    "cohort": cohort_name,
                    "metric": metric,
                    "metric_role": role,
                    "test_name": f"bootstrap_diff_{BOOTSTRAP_ITERS}",
                    "control_group": CONTROL_GROUP,
                    "treatment_group": TREATMENT_GROUP,
                    "n_control": n_c,
                    "n_treatment": n_t,
                    "control_value": round(p_c, 6),
                    "treatment_value": round(p_t, 6),
                    "abs_diff": round(float(np.mean(diffs)), 6),
                    "rel_lift_pct": round(float(np.mean(diffs)) / p_c * 100.0, 4),
                    "ci_95_low": round(float(b_lo), 6),
                    "ci_95_high": round(float(b_hi), 6),
                    "test_statistic": round(p_treat_gt_ctrl, 6),
                    "p_value": round(float(2 * min(p_treat_gt_ctrl, 1 - p_treat_gt_ctrl)), 8),
                    "effect_size_type": "prob_treat_gt_ctrl",
                    "effect_size": round(p_treat_gt_ctrl, 6),
                    "achieved_power": np.nan,
                    "mde_80pct_abs": np.nan,
                    "notes": f"P(gate_40 > gate_30)={p_treat_gt_ctrl:.4%}; 95% percentile bootstrap CI.",
                }
            )

    # 3. Continuous Secondary Outcome: sum_gamerounds
    gr_c = ctrl["sum_gamerounds"].to_numpy(dtype=np.float64)
    gr_t = treat["sum_gamerounds"].to_numpy(dtype=np.float64)

    # 3a. Welch's t-test (raw)
    t_stat, p_t_raw = stats.ttest_ind(gr_t, gr_c, equal_var=False)
    diff_mean = float(np.mean(gr_t) - np.mean(gr_c))
    se_mean = math.sqrt(np.var(gr_t, ddof=1) / n_t + np.var(gr_c, ddof=1) / n_c)
    z_crit = stats.norm.ppf(1.0 - ALPHA / 2.0)
    d_eff = cohens_d_welch(gr_t, gr_c)
    results.append(
        {
            "cohort": cohort_name,
            "metric": "sum_gamerounds_mean",
            "metric_role": "secondary",
            "test_name": "welch_t_test",
            "control_group": CONTROL_GROUP,
            "treatment_group": TREATMENT_GROUP,
            "n_control": n_c,
            "n_treatment": n_t,
            "control_value": round(float(np.mean(gr_c)), 4),
            "treatment_value": round(float(np.mean(gr_t)), 4),
            "abs_diff": round(diff_mean, 4),
            "rel_lift_pct": round(diff_mean / float(np.mean(gr_c)) * 100.0, 4),
            "ci_95_low": round(diff_mean - z_crit * se_mean, 4),
            "ci_95_high": round(diff_mean + z_crit * se_mean, 4),
            "test_statistic": round(float(t_stat), 6),
            "p_value": round(float(p_t_raw), 8),
            "effect_size_type": "cohens_d",
            "effect_size": round(d_eff, 6),
            "achieved_power": np.nan,
            "mde_80pct_abs": np.nan,
            "notes": "Welch's unequal-variance t-test on raw sum_gamerounds.",
        }
    )

    # 3b. Welch's t-test on log1p(sum_gamerounds) (handles extreme right skew)
    log_c, log_t = np.log1p(gr_c), np.log1p(gr_t)
    t_log, p_log = stats.ttest_ind(log_t, log_c, equal_var=False)
    diff_log = float(np.mean(log_t) - np.mean(log_c))
    se_log = math.sqrt(np.var(log_t, ddof=1) / n_t + np.var(log_c, ddof=1) / n_c)
    results.append(
        {
            "cohort": cohort_name,
            "metric": "sum_gamerounds_log1p",
            "metric_role": "secondary",
            "test_name": "welch_t_test_log1p",
            "control_group": CONTROL_GROUP,
            "treatment_group": TREATMENT_GROUP,
            "n_control": n_c,
            "n_treatment": n_t,
            "control_value": round(float(np.mean(log_c)), 6),
            "treatment_value": round(float(np.mean(log_t)), 6),
            "abs_diff": round(diff_log, 6),
            "rel_lift_pct": round((math.exp(diff_log) - 1.0) * 100.0, 4),
            "ci_95_low": round(diff_log - z_crit * se_log, 6),
            "ci_95_high": round(diff_log + z_crit * se_log, 6),
            "test_statistic": round(float(t_log), 6),
            "p_value": round(float(p_log), 8),
            "effect_size_type": "cohens_d_log1p",
            "effect_size": round(cohens_d_welch(log_t, log_c), 6),
            "achieved_power": np.nan,
            "mde_80pct_abs": np.nan,
            "notes": "Welch's t-test on log1p(sum_gamerounds); rel_lift_pct is geometric mean ratio - 1.",
        }
    )

    # 3c. Mann-Whitney U test (non-parametric rank test)
    u_stat, p_u = stats.mannwhitneyu(gr_t, gr_c, alternative="two-sided")
    # Rank-biserial correlation: r = 1 - 2U/(n1*n2) (negative if treat < ctrl)
    rb_corr = 2.0 * float(u_stat) / (n_t * n_c) - 1.0
    results.append(
        {
            "cohort": cohort_name,
            "metric": "sum_gamerounds_rank",
            "metric_role": "secondary",
            "test_name": "mann_whitney_u",
            "control_group": CONTROL_GROUP,
            "treatment_group": TREATMENT_GROUP,
            "n_control": n_c,
            "n_treatment": n_t,
            "control_value": round(float(np.median(gr_c)), 4),
            "treatment_value": round(float(np.median(gr_t)), 4),
            "abs_diff": round(float(np.median(gr_t) - np.median(gr_c)), 4),
            "rel_lift_pct": round(
                (float(np.median(gr_t)) - float(np.median(gr_c))) / float(np.median(gr_c)) * 100.0, 4
            ),
            "ci_95_low": np.nan,
            "ci_95_high": np.nan,
            "test_statistic": round(float(u_stat), 2),
            "p_value": round(float(p_u), 8),
            "effect_size_type": "rank_biserial_r",
            "effect_size": round(rb_corr, 6),
            "achieved_power": np.nan,
            "mde_80pct_abs": np.nan,
            "notes": "Two-sided Mann-Whitney U test; positive r favors gate_40.",
        }
    )

    if run_bootstrap:
        # Bootstrap mean & median differences for sum_gamerounds
        for stat_name in ("mean", "median"):
            diffs = bootstrap_stat_diff(
                gr_c, gr_t, stat=stat_name, n_iter=BOOTSTRAP_ITERS, rng=rng, batch_size=500
            )
            boot_samples[f"sum_gamerounds_{stat_name}"] = diffs
            b_lo, b_hi = np.percentile(diffs, [2.5, 97.5])
            p_pos = float(np.mean(diffs > 0))
            base_val = float(np.mean(gr_c) if stat_name == "mean" else np.median(gr_c))
            trt_val = float(np.mean(gr_t) if stat_name == "mean" else np.median(gr_t))
            results.append(
                {
                    "cohort": cohort_name,
                    "metric": f"sum_gamerounds_{stat_name}",
                    "metric_role": "secondary",
                    "test_name": f"bootstrap_diff_{BOOTSTRAP_ITERS}",
                    "control_group": CONTROL_GROUP,
                    "treatment_group": TREATMENT_GROUP,
                    "n_control": n_c,
                    "n_treatment": n_t,
                    "control_value": round(base_val, 4),
                    "treatment_value": round(trt_val, 4),
                    "abs_diff": round(float(np.mean(diffs)), 4),
                    "rel_lift_pct": round(float(np.mean(diffs)) / base_val * 100.0, 4),
                    "ci_95_low": round(float(b_lo), 4),
                    "ci_95_high": round(float(b_hi), 4),
                    "test_statistic": round(p_pos, 6),
                    "p_value": round(float(2 * min(p_pos, 1 - p_pos)), 8),
                    "effect_size_type": "prob_treat_gt_ctrl",
                    "effect_size": round(p_pos, 6),
                    "achieved_power": np.nan,
                    "mde_80pct_abs": np.nan,
                    "notes": f"P(gate_40 > gate_30)={p_pos:.4%}; 95% percentile bootstrap CI.",
                }
            )

    return results, boot_samples


def apply_multiple_testing(df_res: pd.DataFrame) -> pd.DataFrame:
    """Apply Bonferroni & Holm-Bonferroni corrections across the 3 core ITT hypothesis tests."""
    df_res = df_res.copy()
    df_res["p_bonferroni"] = np.nan
    df_res["p_holm"] = np.nan
    df_res["significant_alpha_05"] = df_res["p_value"] < ALPHA
    df_res["significant_holm_05"] = pd.NA

    # Family of 3 confirmatory tests in full ITT cohort:
    # retention_7 (two-prop z), retention_1 (two-prop z), sum_gamerounds_rank (Mann-Whitney U)
    family_mask = (
        (df_res["cohort"] == "itt_full")
        & (
            (df_res["metric"].isin(["retention_7", "retention_1"]) & (df_res["test_name"] == "two_proportion_z_test"))
            | ((df_res["metric"] == "sum_gamerounds_rank") & (df_res["test_name"] == "mann_whitney_u"))
        )
    )
    pvals = df_res.loc[family_mask, "p_value"].to_numpy(dtype=np.float64)
    _, p_bonf, _, _ = multipletests(pvals, alpha=ALPHA, method="bonferroni")
    rej_holm, p_holm, _, _ = multipletests(pvals, alpha=ALPHA, method="holm")

    df_res.loc[family_mask, "p_bonferroni"] = np.round(p_bonf, 8)
    df_res.loc[family_mask, "p_holm"] = np.round(p_holm, 8)
    df_res.loc[family_mask, "significant_holm_05"] = rej_holm
    return df_res


# ---------------------------------------------------------------------------
# Plotting Functions
# ---------------------------------------------------------------------------
def setup_style() -> None:
    sns.set_theme(style="whitegrid", context="notebook")
    plt.rcParams.update(
        {
            "figure.dpi": 150,
            "savefig.dpi": 200,
            "font.family": "sans-serif",
            "axes.titleweight": "bold",
            "axes.titlesize": 12,
            "axes.labelsize": 10.5,
            "axes.spines.top": False,
            "axes.spines.right": False,
        }
    )


def plot_srm_check(n_ctrl: int, n_treat: int, chi2_val: float, p_val: float, out_path: Path) -> None:
    total = n_ctrl + n_treat
    expected = total / 2.0
    se = math.sqrt(total * 0.5 * 0.5)
    ci_95 = 1.96 * se

    fig, ax = plt.subplots(figsize=(7.5, 4.8))
    groups = ["Control\n(gate_30)", "Treatment\n(gate_40)"]
    counts = [n_ctrl, n_treat]
    colors = [COLOR_CONTROL, COLOR_TREATMENT]
    bars = ax.bar(groups, counts, color=colors, width=0.52, edgecolor="white", linewidth=1.2, zorder=3)

    ax.axhline(expected, color=COLOR_NEUTRAL, linestyle="--", linewidth=1.6, zorder=4, label=f"Expected 50/50 split ({expected:,.0f})")
    ax.axhspan(expected - ci_95, expected + ci_95, color="#cbd5e1", alpha=0.4, zorder=1, label=f"95% expected range (±{ci_95:,.0f})")

    for bar, cnt in zip(bars, counts):
        pct = cnt / total * 100
        delta = cnt - expected
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            cnt + 140,
            f"{cnt:,}\n({pct:.2f}%, {delta:+.0f})",
            ha="center",
            va="bottom",
            fontsize=10,
            fontweight="bold",
            color="#1e293b",
        )

    ax.set_ylim(43_000, 47_200)
    ax.set_ylabel("Assigned Users (n)")
    ax.yaxis.set_major_formatter(mtick.StrMethodFormatter("{x:,.0f}"))
    status = "SRM WARNING (p < 0.05)" if p_val < ALPHA else "PASS (No SRM)"
    status_color = COLOR_WARN if p_val < ALPHA else COLOR_PASS
    ax.set_title(
        f"Sample Ratio Mismatch (SRM) Check — Cookie Cats (N = {total:,})",
        pad=18,
    )
    ax.text(
        0.5,
        1.01,
        f"χ² = {chi2_val:.2f}, p = {p_val:.4f}  |  {status}",
        transform=ax.transAxes,
        ha="center",
        va="bottom",
        fontsize=10,
        fontweight="bold",
        color=status_color,
    )
    ax.legend(loc="lower right", frameon=True, facecolor="white", edgecolor="#e2e8f0", fontsize=9)
    fig.text(
        0.01,
        0.005,
        "Source: Cookie Cats dataset (data/raw/experiments/cookie_cats.csv) | Expected allocation: 50% / 50%",
        fontsize=7.5,
        color="#64748b",
    )
    fig.tight_layout(rect=[0, 0.03, 1, 1])
    fig.savefig(out_path)
    plt.close(fig)


def plot_retention_comparison(df_res: pd.DataFrame, out_path: Path) -> None:
    sub = df_res[(df_res["cohort"] == "itt_full") & (df_res["test_name"] == "two_proportion_z_test")].copy()
    sub = sub.sort_values("metric")  # retention_1, retention_7

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.9), gridspec_kw={"width_ratios": [1.3, 1]})

    # Panel A: Group retention rates with 95% Wilson CI
    labels = ["Day 1 Retention\n(Secondary)", "Day 7 Retention\n(Primary)"]
    x = np.arange(len(labels))
    w = 0.34

    for idx, (ver, col, leg) in enumerate([(CONTROL_GROUP, COLOR_CONTROL, "gate_30 (Control)"), (TREATMENT_GROUP, COLOR_TREATMENT, "gate_40 (Treatment)")]):
        vals, lo_err, hi_err = [], [], []
        for metric in ("retention_1", "retention_7"):
            row = sub[sub["metric"] == metric].iloc[0]
            p = row["control_value"] if ver == CONTROL_GROUP else row["treatment_value"]
            n = int(row["n_control"] if ver == CONTROL_GROUP else row["n_treatment"])
            lo, hi = wilson_ci(round(p * n), n)
            vals.append(p * 100)
            lo_err.append((p - lo) * 100)
            hi_err.append((hi - p) * 100)
        offset = -w / 2 if idx == 0 else w / 2
        bars = ax1.bar(
            x + offset,
            vals,
            width=w,
            color=col,
            yerr=[lo_err, hi_err],
            capsize=4,
            error_kw={"elinewidth": 1.4, "ecolor": "#1e293b"},
            label=leg,
            zorder=3,
        )
        for bar, v in zip(bars, vals):
            ax1.text(
                bar.get_x() + bar.get_width() / 2,
                v + 1.3,
                f"{v:.2f}%",
                ha="center",
                va="bottom",
                fontsize=9.5,
                fontweight="bold",
                color="#1e293b",
            )

    ax1.set_xticks(x)
    ax1.set_xticklabels(labels)
    ax1.set_ylabel("Retention Rate (%)")
    ax1.set_ylim(0, 54)
    ax1.set_title("A. Retention Rates with 95% Wilson CIs")
    ax1.legend(loc="upper right", frameon=True, facecolor="white", fontsize=9)

    # Panel B: Absolute lift (gate_40 - gate_30) with 95% Wald CI
    y_pos = np.array([1, 0])
    for yp, metric, label in zip(y_pos, ("retention_1", "retention_7"), ("Day 1 Retention", "Day 7 Retention")):
        row = sub[sub["metric"] == metric].iloc[0]
        diff_pp = row["abs_diff"] * 100
        lo_pp = row["ci_95_low"] * 100
        hi_pp = row["ci_95_high"] * 100
        pval = row["p_value"]
        col = COLOR_WARN if hi_pp < 0 else COLOR_NEUTRAL
        ax2.errorbar(
            diff_pp,
            yp,
            xerr=[[diff_pp - lo_pp], [hi_pp - diff_pp]],
            fmt="o",
            color=col,
            ecolor=col,
            markersize=8,
            elinewidth=2.2,
            capsize=6,
            zorder=4,
        )
        ax2.text(
            diff_pp,
            yp + 0.16,
            f"{diff_pp:+.2f} pp  [95% CI: {lo_pp:+.2f}, {hi_pp:+.2f}]\np = {pval:.4f} (rel: {row['rel_lift_pct']:+.2f}%)",
            ha="center",
            va="bottom",
            fontsize=8.8,
            fontweight="bold",
            color=col,
        )

    ax2.axvline(0, color="#334155", linestyle="--", linewidth=1.3, zorder=2)
    ax2.set_yticks(y_pos)
    ax2.set_yticklabels(["Day 1\n(Secondary)", "Day 7\n(Primary)"])
    ax2.set_ylim(-0.55, 1.65)
    ax2.set_xlim(-1.6, 0.5)
    ax2.set_xlabel("Absolute Lift: gate_40 − gate_30 (percentage points)")
    ax2.set_title("B. Treatment Lift (95% Wald CI)")

    fig.suptitle(
        "Cookie Cats A/B Test: Moving Gate 30 → 40 Hurts Day 7 Retention",
        fontsize=13,
        fontweight="bold",
        y=0.99,
    )
    fig.text(
        0.01,
        0.005,
        "Source: Cookie Cats ITT cohort (gate_30 n=44,700 | gate_40 n=45,489) | Negative lift favors keeping gate at level 30",
        fontsize=7.5,
        color="#64748b",
    )
    fig.tight_layout(rect=[0, 0.03, 1, 0.94])
    fig.savefig(out_path)
    plt.close(fig)


def plot_bootstrap_distributions(
    boot_itt: dict[str, np.ndarray],
    boot_excl_outlier: dict[str, np.ndarray],
    out_path: Path,
) -> None:
    panels = [
        ("Day 1 Retention Lift\n(gate_40 − gate_30, pp)", boot_itt["retention_1"] * 100, "pp"),
        ("Day 7 Retention Lift\n(gate_40 − gate_30, pp)", boot_itt["retention_7"] * 100, "pp"),
        (
            "Mean Game Rounds Lift\n(excl. 49,854 outlier)",
            boot_excl_outlier["sum_gamerounds_mean"],
            "rounds",
        ),
        ("Median Game Rounds Lift\n(ITT full cohort)", boot_itt["sum_gamerounds_median"], "rounds"),
    ]

    fig, axes = plt.subplots(2, 2, figsize=(11.5, 7.6))
    for ax, (title, arr, unit) in zip(axes.ravel(), panels):
        lo, hi = np.percentile(arr, [2.5, 97.5])
        mean_val = float(np.mean(arr))
        p_pos = float(np.mean(arr > 0))
        p_neg = float(np.mean(arr < 0))

        if unit == "rounds" and len(np.unique(arr)) <= 10:
            vals, cnts = np.unique(arr, return_counts=True)
            ax.bar(vals, cnts / len(arr), width=0.55, color=COLOR_CONTROL, alpha=0.82, edgecolor="white")
            ax.set_ylabel("Bootstrap Share")
        else:
            sns.histplot(arr, bins=55, stat="density", color=COLOR_CONTROL, alpha=0.35, edgecolor="none", ax=ax)
            sns.kdeplot(arr, color=COLOR_CONTROL, linewidth=2.0, ax=ax)
            ax.set_ylabel("Density")

        ax.axvline(0, color=COLOR_WARN, linestyle="--", linewidth=1.6, label="No effect (0)")
        ax.axvline(mean_val, color="#0f172a", linestyle="-", linewidth=1.5, label=f"Mean: {mean_val:+.2f}")
        ax.axvline(lo, color=COLOR_NEUTRAL, linestyle=":", linewidth=1.3, label=f"95% CI: [{lo:+.2f}, {hi:+.2f}]")
        ax.axvline(hi, color=COLOR_NEUTRAL, linestyle=":", linewidth=1.3)

        ax.set_title(title)
        ax.set_xlabel(f"Difference: gate_40 − gate_30 ({unit})")
        ax.text(
            0.03,
            0.94,
            f"P(gate_40 > gate_30) = {p_pos:.1%}\nP(gate_30 > gate_40) = {p_neg:.1%}",
            transform=ax.transAxes,
            ha="left",
            va="top",
            fontsize=8.6,
            bbox={"boxstyle": "round,pad=0.3", "facecolor": "white", "edgecolor": "#cbd5e1", "alpha": 0.92},
        )
        ax.legend(loc="upper right", fontsize=8, frameon=True, facecolor="white")

    fig.suptitle(
        f"Bootstrap Distributions of Treatment Lift ({BOOTSTRAP_ITERS:,} Resamples, Seed = {SEED})",
        fontsize=13,
        fontweight="bold",
        y=0.99,
    )
    fig.text(
        0.01,
        0.005,
        "Source: Cookie Cats dataset | Binomial bootstrap for binary retention; non-parametric bootstrap for game rounds",
        fontsize=7.5,
        color="#64748b",
    )
    fig.tight_layout(rect=[0, 0.025, 1, 0.95])
    fig.savefig(out_path)
    plt.close(fig)


def plot_gamerounds_distribution(df: pd.DataFrame, summary_df: pd.DataFrame, out_path: Path) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.9), gridspec_kw={"width_ratios": [1.35, 1]})

    # Panel A: Distribution of sum_gamerounds (0..100 rounds)
    sub = df[df["sum_gamerounds"] <= 100]
    bins = np.arange(0, 102, 2)
    for ver, col, lbl in [(CONTROL_GROUP, COLOR_CONTROL, "gate_30 (Control)"), (TREATMENT_GROUP, COLOR_TREATMENT, "gate_40 (Treatment)")]:
        vals = sub.loc[sub["version"] == ver, "sum_gamerounds"]
        ax1.hist(vals, bins=bins, density=True, alpha=0.42, color=col, label=lbl, edgecolor="white", linewidth=0.3)
    ax1.axvline(30, color=COLOR_CONTROL, linestyle="--", linewidth=1.3, alpha=0.85, label="Gate 30")
    ax1.axvline(40, color=COLOR_TREATMENT, linestyle="--", linewidth=1.3, alpha=0.85, label="Gate 40")
    ax1.set_title("A. Distribution of Game Rounds (0–100 Rounds, Zoomed)")
    ax1.set_xlabel("Game Rounds Played in First 14 Days")
    ax1.set_ylabel("Density")
    ax1.legend(loc="upper right", fontsize=8.5, frameon=True, facecolor="white")

    # Panel B: Mean sum_gamerounds across sensitivity cohorts (highlighting the 49,854 outlier)
    cohort_order = ["itt_full", "excl_outlier", "excl_zero_rounds", "trimmed_top_1pct"]
    cohort_labels = ["ITT Full\n(with 49,854)", "Excl. Outlier\n(< 40,000)", "Excl. 0-Round\nPlayers", "Trimmed Top 1%\n(≤ 493)"]
    x = np.arange(len(cohort_order))
    w = 0.34
    for idx, (ver, col, lbl) in enumerate([(CONTROL_GROUP, COLOR_CONTROL, "gate_30"), (TREATMENT_GROUP, COLOR_TREATMENT, "gate_40")]):
        means = [
            float(summary_df[(summary_df["cohort"] == c) & (summary_df["version"] == ver)]["gamerounds_mean"].iloc[0])
            for c in cohort_order
        ]
        offset = -w / 2 if idx == 0 else w / 2
        bars = ax2.bar(x + offset, means, width=w, color=col, label=lbl, zorder=3)
        for bar, m in zip(bars, means):
            ax2.text(
                bar.get_x() + bar.get_width() / 2,
                m + 0.8,
                f"{m:.1f}",
                ha="center",
                va="bottom",
                fontsize=8.2,
                fontweight="bold",
                color="#1e293b",
            )
    ax2.set_xticks(x)
    ax2.set_xticklabels(cohort_labels, fontsize=8.8)
    ax2.set_ylabel("Mean Game Rounds")
    ax2.set_ylim(0, 62)
    ax2.set_title("B. Outlier Sensitivity: Mean Game Rounds")
    ax2.legend(loc="upper right", fontsize=8.5, frameon=True, facecolor="white")

    fig.suptitle(
        "Cookie Cats Game Rounds: Heavy Right Skew & Single 49,854-Round Outlier",
        fontsize=13,
        fontweight="bold",
        y=0.99,
    )
    fig.text(
        0.01,
        0.005,
        "Source: Cookie Cats dataset | Note: userid 6390605 (gate_30) recorded 49,854 rounds vs. 2nd highest of 2,961 rounds",
        fontsize=7.5,
        color="#64748b",
    )
    fig.tight_layout(rect=[0, 0.03, 1, 0.94])
    fig.savefig(out_path)
    plt.close(fig)


def plot_power_mde_curve(p_r1: float, p_r7: float, n_ctrl: int, n_treat: int, obs_diff_r7: float, out_path: Path) -> None:
    analysis = NormalIndPower()
    sample_sizes = np.linspace(5_000, 120_000, 120)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.8))

    # Panel A: Power vs. Sample Size per Arm for several absolute lifts on retention_7
    for lift_pp, color in [(0.005, "#64748b"), (abs(obs_diff_r7), COLOR_WARN), (0.010, COLOR_CONTROL), (0.015, COLOR_PASS)]:
        h = abs(cohens_h(p_r7 + lift_pp, p_r7))
        powers = [analysis.power(effect_size=h, nobs1=n, alpha=ALPHA, ratio=1.0) for n in sample_sizes]
        lbl = (
            f"Observed |Δ| = {lift_pp*100:.2f} pp"
            if abs(lift_pp - abs(obs_diff_r7)) < 1e-6
            else f"Δ = {lift_pp*100:.2f} pp"
        )
        ax1.plot(sample_sizes / 1000, powers, linewidth=2.2, color=color, label=lbl)

    ax1.axhline(0.80, color="#0f172a", linestyle="--", linewidth=1.2, label="80% target power")
    ax1.axvline(n_ctrl / 1000, color=COLOR_TREATMENT, linestyle=":", linewidth=1.6, label=f"Current arm (n≈{n_ctrl/1000:.1f}k)")
    ax1.set_title("A. Statistical Power Curves — Day 7 Retention")
    ax1.set_xlabel("Sample Size per Arm (thousands)")
    ax1.set_ylabel("Statistical Power (1 − β)")
    ax1.yaxis.set_major_formatter(mtick.PercentFormatter(1.0))
    ax1.set_ylim(0, 1.03)
    ax1.legend(loc="lower right", fontsize=8.3, frameon=True, facecolor="white")

    # Panel B: MDE (80% power, alpha=0.05) vs. Sample Size per Arm
    for baseline, name, col in [(p_r7, "Day 7 Retention (base 19.0%)", COLOR_CONTROL), (p_r1, "Day 1 Retention (base 44.8%)", COLOR_TREATMENT)]:
        mdes = [compute_mde_proportion(baseline, int(n), int(n))[0] * 100 for n in sample_sizes]
        ax2.plot(sample_sizes / 1000, mdes, linewidth=2.2, color=col, label=name)

    mde_r7_now = compute_mde_proportion(p_r7, n_ctrl, n_treat)[0] * 100
    mde_r1_now = compute_mde_proportion(p_r1, n_ctrl, n_treat)[0] * 100
    ax2.axvline(n_ctrl / 1000, color="#334155", linestyle=":", linewidth=1.4)
    ax2.scatter([n_ctrl / 1000, n_ctrl / 1000], [mde_r7_now, mde_r1_now], color=[COLOR_CONTROL, COLOR_TREATMENT], s=55, zorder=5)
    ax2.annotate(f"MDE = {mde_r7_now:.2f} pp", (n_ctrl / 1000, mde_r7_now), xytext=(10, -14), textcoords="offset points", fontsize=8.5, fontweight="bold", color=COLOR_CONTROL)
    ax2.annotate(f"MDE = {mde_r1_now:.2f} pp", (n_ctrl / 1000, mde_r1_now), xytext=(10, 8), textcoords="offset points", fontsize=8.5, fontweight="bold", color=COLOR_TREATMENT)

    ax2.set_title("B. Minimum Detectable Effect (80% Power, α = 0.05)")
    ax2.set_xlabel("Sample Size per Arm (thousands)")
    ax2.set_ylabel("MDE (percentage points, two-sided)")
    ax2.legend(loc="upper right", fontsize=8.5, frameon=True, facecolor="white")

    fig.suptitle(
        "Power Analysis & Future Sample Size Planning (Two-Sided, α = 0.05)",
        fontsize=13,
        fontweight="bold",
        y=0.99,
    )
    fig.text(
        0.01,
        0.005,
        "Source: Analytical normal approximation (statsmodels NormalIndPower) anchored to Cookie Cats gate_30 baselines",
        fontsize=7.5,
        color="#64748b",
    )
    fig.tight_layout(rect=[0, 0.03, 1, 0.94])
    fig.savefig(out_path)
    plt.close(fig)


# ---------------------------------------------------------------------------
# Main Execution
# ---------------------------------------------------------------------------
def main() -> None:
    print(f"Loading Cookie Cats dataset from {RAW_PATH} ...")
    actual_sha = sha256_file(RAW_PATH)
    assert actual_sha == EXPECTED_SHA256, f"SHA-256 mismatch! Got {actual_sha}, expected {EXPECTED_SHA256}"
    print(f"SHA-256 verified: {actual_sha}")

    df = pd.read_csv(RAW_PATH)
    assert len(df) == 90_189, f"Expected 90,189 rows, got {len(df)}"
    assert df["userid"].nunique() == len(df), "Duplicate userid values found!"
    assert df.isna().sum().sum() == 0, "Missing values found!"
    assert set(df["version"].unique()) == {CONTROL_GROUP, TREATMENT_GROUP}, "Unexpected versions!"

    cohorts = build_cohorts(df)
    summary_df = build_summary_table(cohorts)

    rng = np.random.default_rng(SEED)
    all_results: list[dict] = []
    boot_itt: dict[str, np.ndarray] = {}
    boot_excl: dict[str, np.ndarray] = {}

    for cohort_name, cdf in cohorts.items():
        run_boot = cohort_name in ("itt_full", "excl_outlier")
        res_rows, boot_samples = analyze_cohort(cohort_name, cdf, run_bootstrap=run_boot, rng=rng)
        all_results.extend(res_rows)
        if cohort_name == "itt_full":
            boot_itt = boot_samples
        elif cohort_name == "excl_outlier":
            boot_excl = boot_samples

    results_df = pd.DataFrame(all_results)
    results_df = apply_multiple_testing(results_df)

    # Save CSV outputs
    OUT_RESULTS.parent.mkdir(parents=True, exist_ok=True)
    results_df.to_csv(OUT_RESULTS, index=False)
    summary_df.to_csv(OUT_SUMMARY, index=False)
    print(f"Wrote {len(results_df)} test rows to {OUT_RESULTS}")
    print(f"Wrote {len(summary_df)} summary rows to {OUT_SUMMARY}")

    # Generate charts
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    setup_style()

    srm_row = results_df[(results_df["cohort"] == "itt_full") & (results_df["metric"] == "sample_ratio_mismatch")].iloc[0]
    r7_row = results_df[(results_df["cohort"] == "itt_full") & (results_df["metric"] == "retention_7") & (results_df["test_name"] == "two_proportion_z_test")].iloc[0]
    r1_row = results_df[(results_df["cohort"] == "itt_full") & (results_df["metric"] == "retention_1") & (results_df["test_name"] == "two_proportion_z_test")].iloc[0]

    plot_srm_check(
        int(srm_row["n_control"]),
        int(srm_row["n_treatment"]),
        float(srm_row["test_statistic"]),
        float(srm_row["p_value"]),
        CHARTS_DIR / "ab_srm_check.png",
    )
    plot_retention_comparison(results_df, CHARTS_DIR / "ab_retention_comparison.png")
    plot_bootstrap_distributions(boot_itt, boot_excl, CHARTS_DIR / "ab_bootstrap_distributions.png")
    plot_gamerounds_distribution(df, summary_df, CHARTS_DIR / "ab_gamerounds_distribution.png")
    plot_power_mde_curve(
        float(r1_row["control_value"]),
        float(r7_row["control_value"]),
        int(r7_row["n_control"]),
        int(r7_row["n_treatment"]),
        float(r7_row["abs_diff"]),
        CHARTS_DIR / "ab_power_mde_curve.png",
    )
    print(f"Generated 5 charts in {CHARTS_DIR}")

    # Print sample size planning table for future experiments
    print("\n=== Key ITT Results ===")
    show = results_df[
        (results_df["cohort"] == "itt_full")
        & (results_df["test_name"].isin(["chi_square_goodness_of_fit", "two_proportion_z_test", "mann_whitney_u", "welch_t_test", "welch_t_test_log1p"]))
    ][["metric", "test_name", "control_value", "treatment_value", "abs_diff", "rel_lift_pct", "p_value", "p_bonferroni", "p_holm", "effect_size"]]
    print(show.to_string(index=False))

    print("\n=== Sample Size Planning Table (per arm, 50/50, 80% power, alpha=0.05) ===")
    for mde_pp in (0.005, 0.0082, 0.010, 0.015, 0.020):
        n_r7 = compute_sample_size_for_mde(float(r7_row["control_value"]), mde_pp)
        n_r1 = compute_sample_size_for_mde(float(r1_row["control_value"]), mde_pp)
        print(f"  Abs MDE = {mde_pp*100:.2f} pp | retention_7: {n_r7:>8,}/arm | retention_1: {n_r1:>8,}/arm")


if __name__ == "__main__":
    main()

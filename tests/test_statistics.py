"""Independent statistical verification of Cookie Cats A/B experiment results."""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pytest
from scipy import stats

from tests.conftest import PROCESSED_DIR

EXP_RESULTS_PATH = PROCESSED_DIR / "experiment_results.csv"


def two_proportion_z_test(
    x_ctrl: int, n_ctrl: int, x_trt: int, n_trt: int
) -> dict[str, float]:
    """Compute independent two-sided two-proportion z-test and 95% Wald CI."""
    p_ctrl = x_ctrl / n_ctrl
    p_trt = x_trt / n_trt
    diff = p_trt - p_ctrl
    rel_lift = diff / p_ctrl

    p_pool = (x_ctrl + x_trt) / (n_ctrl + n_trt)
    se_pool = math.sqrt(p_pool * (1.0 - p_pool) * (1.0 / n_ctrl + 1.0 / n_trt))
    z_stat = diff / se_pool
    p_value = 2.0 * (1.0 - stats.norm.cdf(abs(z_stat)))

    se_unpooled = math.sqrt(
        p_ctrl * (1.0 - p_ctrl) / n_ctrl + p_trt * (1.0 - p_trt) / n_trt
    )
    z_crit = stats.norm.ppf(0.975)
    ci_low = diff - z_crit * se_unpooled
    ci_high = diff + z_crit * se_unpooled

    return {
        "control_rate": p_ctrl,
        "treatment_rate": p_trt,
        "abs_lift": diff,
        "rel_lift": rel_lift,
        "z_stat": z_stat,
        "p_value": p_value,
        "ci_low": ci_low,
        "ci_high": ci_high,
    }


def _find_metric_row(df: pd.DataFrame, metric_name: str) -> pd.Series | None:
    """Locate the primary ITT row for a given metric name in experiment_results.csv."""
    lower_cols = {c.lower(): c for c in df.columns}
    metric_col = next(
        (lower_cols[k] for k in ("metric", "metric_name", "outcome") if k in lower_cols),
        None,
    )
    if metric_col is None:
        return None
    matches = df[df[metric_col].astype(str).str.lower().str.contains(metric_name, na=False)]
    if matches.empty:
        return None
    # Prefer full/ITT/primary row if there are sensitivity rows
    for col in ("cohort", "analysis", "subset", "variant", "sample", "scope"):
        if col in lower_cols:
            c = lower_cols[col]
            itt = matches[
                matches[c].astype(str).str.lower().str.contains("itt|full|all|primary", na=False)
            ]
            if not itt.empty:
                matches = itt
                break
    if "test_name" in lower_cols:
        z_rows = matches[
            matches[lower_cols["test_name"]]
            .astype(str)
            .str.lower()
            .str.contains("two_proportion_z_test|chi_square", na=False)
        ]
        if not z_rows.empty:
            return z_rows.iloc[0]
    return matches.iloc[0]


def _get_val(row: pd.Series, candidates: tuple[str, ...]) -> float | None:
    lower_map = {str(k).lower(): k for k in row.index}
    for cand in candidates:
        if cand in lower_map:
            val = row[lower_map[cand]]
            if pd.notna(val):
                return float(val)
    return None


class TestIndependentCookieCatsStats:
    """Verify baseline statistics directly from raw cookie_cats.csv."""

    def test_sample_counts_and_srm(self, cookie_cats_df):
        counts = cookie_cats_df["version"].value_counts()
        n_ctrl = int(counts["gate_30"])
        n_trt = int(counts["gate_40"])
        assert n_ctrl == 44_700
        assert n_trt == 45_489

        chi2, p_srm = stats.chisquare([n_ctrl, n_trt], f_exp=[(n_ctrl + n_trt) / 2] * 2)
        assert chi2 == pytest.approx(6.9024, abs=1e-3)
        assert p_srm == pytest.approx(0.008608, abs=1e-5)
        assert p_srm < 0.01, "SRM should be detected (p < 0.01) in Cookie Cats"

    def test_known_extreme_outlier_exists(self, cookie_cats_df):
        max_rounds = int(cookie_cats_df["sum_gamerounds"].max())
        assert max_rounds == 49_854
        assert int((cookie_cats_df["sum_gamerounds"] > 10_000).sum()) == 1

    def test_retention_1_and_7_independent_values(self, cookie_cats_df):
        ctrl = cookie_cats_df[cookie_cats_df["version"] == "gate_30"]
        trt = cookie_cats_df[cookie_cats_df["version"] == "gate_40"]

        r1 = two_proportion_z_test(
            int(ctrl["retention_1"].sum()), len(ctrl), int(trt["retention_1"].sum()), len(trt)
        )
        assert r1["control_rate"] == pytest.approx(0.448188, abs=1e-5)
        assert r1["treatment_rate"] == pytest.approx(0.442283, abs=1e-5)
        assert r1["abs_lift"] == pytest.approx(-0.005905, abs=1e-5)
        assert r1["p_value"] == pytest.approx(0.07441, abs=1e-4)

        r7 = two_proportion_z_test(
            int(ctrl["retention_7"].sum()), len(ctrl), int(trt["retention_7"].sum()), len(trt)
        )
        assert r7["control_rate"] == pytest.approx(0.190201, abs=1e-5)
        assert r7["treatment_rate"] == pytest.approx(0.182000, abs=1e-5)
        assert r7["abs_lift"] == pytest.approx(-0.008201, abs=1e-5)
        assert r7["p_value"] == pytest.approx(0.001554, abs=1e-5)


class TestExperimentResultsMatchesRaw:
    """Cross-check data/processed/experiment_results.csv against independent calculations."""

    def test_experiment_results_exists_and_non_empty(self):
        assert EXP_RESULTS_PATH.exists(), f"Missing {EXP_RESULTS_PATH}"
        assert EXP_RESULTS_PATH.stat().st_size > 0, (
            f"{EXP_RESULTS_PATH} is empty (0 bytes)"
        )

    @pytest.mark.parametrize("metric", ["retention_1", "retention_7"])
    def test_retention_metrics_reconcile(self, cookie_cats_df, metric: str):
        assert EXP_RESULTS_PATH.exists() and EXP_RESULTS_PATH.stat().st_size > 0
        df = pd.read_csv(EXP_RESULTS_PATH)
        row = _find_metric_row(df, metric)
        assert row is not None, f"Could not find row for {metric} in {EXP_RESULTS_PATH}"

        ctrl = cookie_cats_df[cookie_cats_df["version"] == "gate_30"]
        trt = cookie_cats_df[cookie_cats_df["version"] == "gate_40"]
        expected = two_proportion_z_test(
            int(ctrl[metric].sum()), len(ctrl), int(trt[metric].sum()), len(trt)
        )

        ctrl_rate = _get_val(row, ("control_value", "control_rate", "gate_30_rate", "p_control"))
        trt_rate = _get_val(row, ("treatment_value", "treatment_rate", "gate_40_rate", "p_treatment"))
        abs_lift = _get_val(row, ("abs_diff", "abs_lift", "absolute_lift", "diff"))
        rel_lift = _get_val(row, ("rel_lift_pct", "rel_lift", "relative_lift", "pct_lift"))
        p_val = _get_val(row, ("p_value", "pvalue", "z_p_value"))
        ci_low = _get_val(row, ("ci_95_low", "ci_low", "ci_lower", "wald_ci_low"))
        ci_high = _get_val(row, ("ci_95_high", "ci_high", "ci_upper", "wald_ci_high"))
        z_stat = _get_val(row, ("test_statistic", "z_stat"))

        assert ctrl_rate is not None and ctrl_rate == pytest.approx(expected["control_rate"], abs=1e-5)
        assert trt_rate is not None and trt_rate == pytest.approx(expected["treatment_rate"], abs=1e-5)
        assert abs_lift is not None and abs_lift == pytest.approx(expected["abs_lift"], abs=1e-5)
        assert rel_lift is not None and (
            math.isclose(rel_lift, expected["rel_lift"], abs_tol=1e-4)
            or math.isclose(rel_lift, expected["rel_lift"] * 100, abs_tol=1e-2)
        ), f"{metric} rel_lift mismatch: {rel_lift} vs {expected['rel_lift']}"
        assert p_val is not None and p_val == pytest.approx(expected["p_value"], abs=1e-5)
        assert ci_low is not None and ci_low == pytest.approx(expected["ci_low"], abs=1e-5)
        assert ci_high is not None and ci_high == pytest.approx(expected["ci_high"], abs=1e-5)
        assert z_stat is not None and z_stat == pytest.approx(expected["z_stat"], abs=1e-4)

    def test_srm_reconciles_if_present(self, cookie_cats_df):
        assert EXP_RESULTS_PATH.exists() and EXP_RESULTS_PATH.stat().st_size > 0
        df = pd.read_csv(EXP_RESULTS_PATH)
        row = _find_metric_row(df, "sample_ratio_mismatch")
        if row is None:
            row = _find_metric_row(df, "srm")
        assert row is not None, f"Could not find SRM row in {EXP_RESULTS_PATH}"

        counts = cookie_cats_df["version"].value_counts()
        chi2, p_srm = stats.chisquare(
            [int(counts["gate_30"]), int(counts["gate_40"])],
            f_exp=[len(cookie_cats_df) / 2] * 2,
        )
        p_val = _get_val(row, ("p_value", "pvalue", "chi2_p_value"))
        stat_val = _get_val(row, ("test_statistic", "statistic", "chi2", "chi2_stat"))
        assert p_val is not None and p_val == pytest.approx(p_srm, abs=1e-5)
        assert stat_val is not None and stat_val == pytest.approx(chi2, abs=1e-3)

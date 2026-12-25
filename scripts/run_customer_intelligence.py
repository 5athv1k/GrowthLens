"""Phase 8: Customer Intelligence, Cohort & Retention Analytics on real GA4 e-commerce data.

Reads verified Parquet files from data/raw/ga4/ga4_events_*.parquet using DuckDB.
Strictly independent from the Cookie Cats A/B test dataset.
Outputs:
  - data/processed/cohort_metrics.csv
  - data/processed/customer_summary.csv
  - data/processed/rfm_segments.csv
  - reports/charts/growth_cohort_retention_weekly.png
  - reports/charts/growth_cohort_retention_monthly.png
  - reports/charts/growth_retention_by_channel.png
  - reports/charts/growth_rfm_segments.png
  - reports/charts/growth_repeat_purchase.png
"""

from __future__ import annotations

import json
from pathlib import Path

import duckdb
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

ROOT = Path(__file__).resolve().parent.parent
GA4_GLOB = str(ROOT / "data" / "raw" / "ga4" / "ga4_events_*.parquet")
PROCESSED_DIR = ROOT / "data" / "processed"
CHARTS_DIR = ROOT / "reports" / "charts"

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
CHARTS_DIR.mkdir(parents=True, exist_ok=True)

sns.set_theme(style="whitegrid", context="notebook")
PALETTE = {
    "primary": "#1B4F72",
    "secondary": "#2E86C1",
    "accent": "#E67E22",
    "success": "#1E8449",
    "danger": "#C0392B",
    "muted": "#7F8C8D",
    "purple": "#7D3C98",
}

CHANNEL_CASE_SQL = """
CASE
    WHEN traffic_source.source = 'google' AND traffic_source.medium = 'organic' THEN 'Organic Search'
    WHEN traffic_source.source = '(direct)' AND traffic_source.medium = '(none)' THEN 'Direct'
    WHEN traffic_source.source = 'google' AND traffic_source.medium = 'cpc' THEN 'Paid Search (CPC)'
    WHEN traffic_source.medium = 'referral' THEN 'Referral'
    WHEN traffic_source.medium = 'organic' THEN 'Organic Search'
    WHEN traffic_source.medium = 'cpc' THEN 'Paid Search (CPC)'
    WHEN traffic_source.source = '(data deleted)' OR traffic_source.medium = '(data deleted)' THEN 'Unattributed / Deleted'
    ELSE 'Other / Unclassified'
END
"""

SNAPSHOT_DATE = "2021-02-01"  # Day immediately after window end (2021-01-31)


def gini_coefficient(values: np.ndarray) -> float:
    """Compute Gini coefficient for non-negative array."""
    v = np.sort(values[values >= 0])
    if len(v) == 0 or v.sum() == 0:
        return 0.0
    n = len(v)
    idx = np.arange(1, n + 1)
    return float((2.0 * np.sum(idx * v) / (n * np.sum(v))) - (n + 1.0) / n)


def build_base_views(con: duckdb.DuckDBPyConnection) -> None:
    con.execute(f"""
        CREATE OR REPLACE TEMP VIEW ga4_events AS
        SELECT
            event_date,
            STRPTIME(event_date, '%Y%m%d')::DATE AS dt,
            event_timestamp,
            event_name,
            user_pseudo_id,
            CONCAT(
                user_pseudo_id, '_',
                COALESCE(CAST(list_extract(
                    list_transform(
                        list_filter(event_params, x -> x.key = 'ga_session_id'),
                        x -> x.value.int_value
                    ), 1
                ) AS VARCHAR), 'nosession')
            ) AS session_key,
            COALESCE(device.category, 'unknown') AS device_category,
            {CHANNEL_CASE_SQL} AS channel_group,
            ecommerce.transaction_id AS transaction_id,
            ecommerce.purchase_revenue_in_usd AS purchase_revenue_in_usd
        FROM read_parquet('{GA4_GLOB}')
    """)


def assign_rfm_segment(row: pd.Series) -> str:
    """Transparent, rule-based RFM segmentation separating purchasers vs non-purchasers."""
    f = row["purchase_events"]
    r = row["recency_days"]
    m = row["monetary_usd"]
    if f == 0:
        if row["sessions"] >= 2 or row["total_events"] >= 10:
            return "Engaged Non-Purchasers"
        return "Inactive / One-Time Browsers"
    # Purchasers (explicit thresholds documented in report)
    if f >= 3 or (f >= 2 and m >= 150 and r <= 30):
        return "Champions / High-Value"
    if f >= 2 and r <= 60:
        return "Loyal Repeat Purchasers"
    if r <= 21 and f == 1:
        return "Recent Purchasers"
    if r <= 50 and f == 1:
        return "Occasional Purchasers"
    return "At-Risk Purchasers"


def make_charts(
    weekly_coh: pd.DataFrame,
    monthly_coh: pd.DataFrame,
    chan_ret: pd.DataFrame,
    rfm_agg: pd.DataFrame,
    purchasers_rev_sorted: np.ndarray,
    freq_df: pd.DataFrame,
    ipt_days: pd.Series,
) -> None:
    # 1. Weekly Cohort Retention Heatmap
    wpiv = weekly_coh.pivot(index="cohort_period", columns="period_index", values="retention_rate") * 100
    sizes = weekly_coh.groupby("cohort_period")["cohort_size"].first()
    wpiv.index = [f"{idx} (n={int(sizes[idx]):,})" for idx in wpiv.index]
    fig, ax = plt.subplots(figsize=(13.5, 7.2))
    sns.heatmap(
        wpiv, annot=True, fmt=".1f", cmap="YlGnBu", cbar_kws={"label": "Retention Rate (%)"},
        vmin=0, vmax=20, linewidths=0.4, linecolor="white", ax=ax, annot_kws={"size": 7.5},
    )
    # Show W0 clearly as 100% text without overwhelming color scale
    ax.set_title("Weekly First-Observed-Activity Cohort Retention (%)\nRight-Censored Triangular Matrix (2020-11-01 to 2021-01-31; W0 = 100%)",
                 fontsize=12.5, fontweight="bold", pad=12)
    ax.set_xlabel("Weeks Since First Observed Activity (W0 = Cohort Week)")
    ax.set_ylabel("Cohort Week Start (Size)")
    plt.tight_layout()
    fig.savefig(CHARTS_DIR / "growth_cohort_retention_weekly.png", dpi=180, bbox_inches="tight")
    plt.close(fig)

    # 2. Monthly Cohort Retention Heatmap + Curves
    mpiv = monthly_coh.pivot(index="cohort_period", columns="period_index", values="retention_rate") * 100
    msizes = monthly_coh.groupby("cohort_period")["cohort_size"].first()
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.6))
    mpiv_disp = mpiv.copy()
    mpiv_disp.index = [f"{idx} (n={int(msizes[idx]):,})" for idx in mpiv_disp.index]
    sns.heatmap(
        mpiv_disp, annot=True, fmt=".2f", cmap="Blues", vmin=0, vmax=15,
        cbar_kws={"label": "Retention (%)"}, linewidths=0.8, linecolor="white", ax=axes[0],
    )
    axes[0].set_title("Monthly Cohort Retention Matrix (%)", fontsize=11.5, fontweight="bold")
    axes[0].set_xlabel("Months Since First Activity (M0 = Acquisition Month)")
    axes[0].set_ylabel("Cohort Month")

    for cohort, row in mpiv.iterrows():
        valid = row.dropna()
        axes[1].plot(valid.index, valid.values, marker="o", linewidth=2.2, label=f"{cohort} (n={int(msizes[cohort]):,})")
    axes[1].set_xticks([0, 1, 2])
    axes[1].set_xticklabels(["M0", "M1", "M2"])
    axes[1].set_ylabel("Retention Rate (%)")
    axes[1].set_title("Monthly Retention Decay Curves\n(2021-01 censored after M0)", fontsize=11.5, fontweight="bold")
    axes[1].set_ylim(0, 108)
    axes[1].legend(fontsize=8.5)
    axes[1].grid(alpha=0.3)
    plt.tight_layout()
    fig.savefig(CHARTS_DIR / "growth_cohort_retention_monthly.png", dpi=180, bbox_inches="tight")
    plt.close(fig)

    # 3. Retention by Channel (W1..W4)
    fig, ax = plt.subplots(figsize=(10.5, 5))
    top_chans = chan_ret["channel_group"].unique()
    for ch in top_chans:
        sub = chan_ret[chan_ret["channel_group"] == ch].sort_values("period_index")
        if sub["period_index"].max() >= 1:
            ax.plot(sub["period_index"], sub["retention_rate"] * 100, marker="o", linewidth=2, label=ch)
    ax.set_xticks(sorted(chan_ret["period_index"].unique()))
    ax.set_xticklabels([f"W{i}" for i in sorted(chan_ret["period_index"].unique())])
    ax.set_ylabel("Weekly Retention Rate (%)")
    ax.set_xlabel("Weeks Since First Observed Activity (eligible cohorts only)")
    ax.set_title("Weekly User Retention (W1–W6) by First-Touch Acquisition Channel", fontsize=12, fontweight="bold")
    ax.legend(fontsize=8.5, frameon=True)
    ax.grid(alpha=0.3)
    plt.tight_layout()
    fig.savefig(CHARTS_DIR / "growth_retention_by_channel.png", dpi=180, bbox_inches="tight")
    plt.close(fig)

    # 4. RFM Segments & Pareto Revenue Concentration
    fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.2))
    purch_rfm = rfm_agg[rfm_agg["purchaser_count"] > 0].sort_values("total_revenue", ascending=True)
    bars = axes[0].barh(purch_rfm["rfm_segment"], purch_rfm["total_revenue"], color=PALETTE["primary"], alpha=0.9)
    axes[0].set_title("Purchaser RFM Segments: Revenue Contribution (USD)", fontsize=11.5, fontweight="bold")
    axes[0].set_xlabel("Total Revenue (USD)")
    for b, rev, pct, n in zip(bars, purch_rfm["total_revenue"], purch_rfm["pct_of_total_revenue"], purch_rfm["user_count"]):
        axes[0].text(rev + max(purch_rfm["total_revenue"]) * 0.02, b.get_y() + b.get_height() / 2,
                     f"${rev:,.0f} ({pct:.1f}% | n={int(n):,})", va="center", fontsize=8.3)
    axes[0].set_xlim(0, max(purch_rfm["total_revenue"]) * 1.48)

    cum_rev = np.cumsum(purchasers_rev_sorted) / purchasers_rev_sorted.sum() * 100
    pct_users = np.arange(1, len(purchasers_rev_sorted) + 1) / len(purchasers_rev_sorted) * 100
    axes[1].plot(pct_users, cum_rev, color=PALETTE["accent"], linewidth=2.4, label="Actual Purchaser Lorenz/Pareto")
    axes[1].plot([0, 100], [0, 100], linestyle="--", color=PALETTE["muted"], label="Perfect Equality")
    for p in [10, 20, 50]:
        idx = min(int(len(cum_rev) * p / 100) - 1, len(cum_rev) - 1)
        axes[1].scatter([p], [cum_rev[idx]], color=PALETTE["danger"], zorder=5)
        axes[1].annotate(f"Top {p}% → {cum_rev[idx]:.1f}% rev", (p, cum_rev[idx]),
                         xytext=(p + 4, cum_rev[idx] - 7), fontsize=8.2,
                         arrowprops=dict(arrowstyle="->", color=PALETTE["danger"], lw=0.8))
    axes[1].set_title("Revenue Concentration Among Purchasers (Pareto Curve)", fontsize=11.5, fontweight="bold")
    axes[1].set_xlabel("Cumulative % of Purchasers (Ranked High → Low Revenue)")
    axes[1].set_ylabel("Cumulative % of Revenue")
    axes[1].legend(loc="lower right", fontsize=8.5)
    axes[1].grid(alpha=0.3)
    plt.tight_layout()
    fig.savefig(CHARTS_DIR / "growth_rfm_segments.png", dpi=180, bbox_inches="tight")
    plt.close(fig)

    # 5. Repeat Purchase Frequency & Inter-Purchase Time
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.8))
    bars = axes[0].bar(freq_df["bucket"], freq_df["purchasers"], color=PALETTE["secondary"], alpha=0.9)
    axes[0].set_title("Purchase Event Frequency Among Purchasers\n(n = 4,419 distinct user_pseudo_id)", fontsize=11.5, fontweight="bold")
    axes[0].set_xlabel("Purchase Events in 92-Day Window")
    axes[0].set_ylabel("Purchasers")
    for b, cnt, pct in zip(bars, freq_df["purchasers"], freq_df["pct_of_purchasers"]):
        axes[0].text(b.get_x() + b.get_width() / 2, cnt + max(freq_df["purchasers"]) * 0.02,
                     f"{int(cnt):,}\n({pct:.1f}%)", ha="center", va="bottom", fontsize=8.8)
    axes[0].set_ylim(0, max(freq_df["purchasers"]) * 1.2)

    if len(ipt_days) > 0:
        axes[1].hist(ipt_days, bins=30, color=PALETTE["success"], alpha=0.85, edgecolor="white")
        axes[1].axvline(ipt_days.median(), color=PALETTE["danger"], linestyle="--", linewidth=1.8,
                        label=f"Median: {ipt_days.median():.1f} days")
        axes[1].set_title(f"Inter-Purchase Time (Repeat Purchasers, >0d gap)\n(n = {len(ipt_days):,} consecutive repeat intervals)", fontsize=11, fontweight="bold")
        axes[1].set_xlabel("Days Between Consecutive Purchases")
        axes[1].set_ylabel("Intervals")
        axes[1].legend()
    plt.tight_layout()
    fig.savefig(CHARTS_DIR / "growth_repeat_purchase.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    con = duckdb.connect()
    build_base_views(con)

    # 1. Weekly Cohort Retention (first-observed-activity cohort)
    weekly_coh = con.execute("""
        WITH user_first AS (
            SELECT
                user_pseudo_id,
                DATE_TRUNC('week', MIN(dt))::DATE AS cohort_week
            FROM ga4_events
            GROUP BY 1
        ),
        user_weeks AS (
            SELECT DISTINCT
                e.user_pseudo_id,
                uf.cohort_week,
                DATE_TRUNC('week', e.dt)::DATE AS active_week
            FROM ga4_events e
            JOIN user_first uf ON e.user_pseudo_id = uf.user_pseudo_id
        ),
        cohort_sizes AS (
            SELECT cohort_week, COUNT(*) AS cohort_size
            FROM user_first
            GROUP BY 1
        )
        SELECT
            'weekly' AS cohort_grain,
            CAST(uw.cohort_week AS VARCHAR) AS cohort_period,
            CAST(DATEDIFF('day', uw.cohort_week, uw.active_week) / 7 AS INT) AS period_index,
            cs.cohort_size,
            COUNT(DISTINCT uw.user_pseudo_id) AS active_users,
            ROUND(COUNT(DISTINCT uw.user_pseudo_id)::DOUBLE / cs.cohort_size, 6) AS retention_rate
        FROM user_weeks uw
        JOIN cohort_sizes cs ON uw.cohort_week = cs.cohort_week
        GROUP BY 1, 2, 3, 4
        ORDER BY 2, 3
    """).df()
    # Mark right-censored cells (cohort_week + period_index*7 + 6 > 2021-01-31)
    max_dt = pd.Timestamp("2021-01-31")
    weekly_coh["is_partial_or_censored"] = (
        pd.to_datetime(weekly_coh["cohort_period"]) + pd.to_timedelta(weekly_coh["period_index"] * 7 + 6, unit="D") > max_dt
    )

    # 2. Monthly Cohort Retention
    monthly_coh = con.execute("""
        WITH user_first AS (
            SELECT
                user_pseudo_id,
                DATE_TRUNC('month', MIN(dt))::DATE AS cohort_month
            FROM ga4_events
            GROUP BY 1
        ),
        user_months AS (
            SELECT DISTINCT
                e.user_pseudo_id,
                uf.cohort_month,
                DATE_TRUNC('month', e.dt)::DATE AS active_month
            FROM ga4_events e
            JOIN user_first uf ON e.user_pseudo_id = uf.user_pseudo_id
        ),
        cohort_sizes AS (
            SELECT cohort_month, COUNT(*) AS cohort_size
            FROM user_first
            GROUP BY 1
        )
        SELECT
            'monthly' AS cohort_grain,
            STRFTIME(um.cohort_month, '%Y-%m') AS cohort_period,
            DATEDIFF('month', um.cohort_month, um.active_month) AS period_index,
            cs.cohort_size,
            COUNT(DISTINCT um.user_pseudo_id) AS active_users,
            ROUND(COUNT(DISTINCT um.user_pseudo_id)::DOUBLE / cs.cohort_size, 6) AS retention_rate
        FROM user_months um
        JOIN cohort_sizes cs ON um.cohort_month = cs.cohort_month
        GROUP BY 1, 2, 3, 4
        ORDER BY 2, 3
    """).df()
    monthly_coh["is_partial_or_censored"] = False

    cohort_all = pd.concat([weekly_coh, monthly_coh], ignore_index=True)
    cohort_all.to_csv(PROCESSED_DIR / "cohort_metrics.csv", index=False)

    # 3. Retention by Channel (eligible cohorts with at least 6 weeks observation: first_date <= 2020-12-20)
    chan_ret = con.execute("""
        WITH user_first AS (
            SELECT
                user_pseudo_id,
                DATE_TRUNC('week', MIN(dt))::DATE AS cohort_week,
                ARG_MIN(channel_group, event_timestamp) AS channel_group
            FROM ga4_events
            GROUP BY 1
        ),
        eligible AS (
            SELECT * FROM user_first WHERE cohort_week <= DATE '2020-12-14'
        ),
        cs AS (
            SELECT channel_group, COUNT(*) AS cohort_size
            FROM eligible GROUP BY 1
        ),
        activity AS (
            SELECT DISTINCT
                el.channel_group,
                el.user_pseudo_id,
                CAST(DATEDIFF('day', el.cohort_week, DATE_TRUNC('week', e.dt)::DATE) / 7 AS INT) AS period_index
            FROM eligible el
            JOIN ga4_events e ON el.user_pseudo_id = e.user_pseudo_id
        )
        SELECT
            a.channel_group,
            a.period_index,
            cs.cohort_size,
            COUNT(DISTINCT a.user_pseudo_id) AS active_users,
            ROUND(COUNT(DISTINCT a.user_pseudo_id)::DOUBLE / cs.cohort_size, 6) AS retention_rate
        FROM activity a
        JOIN cs ON a.channel_group = cs.channel_group
        WHERE a.period_index BETWEEN 1 AND 6
        GROUP BY 1, 2, 3
        ORDER BY 1, 2
    """).df()

    # 4. Customer Summary & RFM Segmentation
    cust_df = con.execute(f"""
        SELECT
            user_pseudo_id,
            MIN(dt) AS first_date,
            MAX(dt) AS last_date,
            DATEDIFF('day', MAX(dt), DATE '{SNAPSHOT_DATE}') AS recency_days,
            DATEDIFF('day', MIN(dt), MAX(dt)) AS tenure_days,
            COUNT(DISTINCT session_key) AS sessions,
            COUNT(*) AS total_events,
            COUNT(*) FILTER (WHERE event_name = 'purchase') AS purchase_events,
            COUNT(DISTINCT transaction_id) FILTER (WHERE event_name = 'purchase') AS distinct_transactions,
            ROUND(COALESCE(SUM(purchase_revenue_in_usd) FILTER (WHERE event_name = 'purchase'), 0.0), 2) AS monetary_usd,
            ARG_MIN(device_category, event_timestamp) AS first_device,
            ARG_MIN(channel_group, event_timestamp) AS first_channel
        FROM ga4_events
        GROUP BY 1
    """).df()

    cust_df["is_purchaser"] = cust_df["purchase_events"] > 0
    cust_df["rfm_segment"] = cust_df.apply(assign_rfm_segment, axis=1)
    cust_df.to_csv(PROCESSED_DIR / "customer_summary.csv", index=False)

    total_users = len(cust_df)
    total_rev = float(cust_df["monetary_usd"].sum())

    rfm_agg = (
        cust_df.groupby("rfm_segment", as_index=False)
        .agg(
            user_count=("user_pseudo_id", "count"),
            purchaser_count=("is_purchaser", "sum"),
            total_purchase_events=("purchase_events", "sum"),
            total_revenue=("monetary_usd", "sum"),
            avg_recency_days=("recency_days", "mean"),
            avg_frequency=("purchase_events", "mean"),
            avg_monetary=("monetary_usd", "mean"),
            avg_sessions=("sessions", "mean"),
            avg_events=("total_events", "mean"),
        )
    )
    rfm_agg["pct_of_users"] = rfm_agg["user_count"] / total_users * 100.0
    rfm_agg["pct_of_total_revenue"] = rfm_agg["total_revenue"] / total_rev * 100.0
    rfm_agg = rfm_agg.sort_values(["total_revenue", "user_count"], ascending=[False, False]).reset_index(drop=True)
    rfm_agg.to_csv(PROCESSED_DIR / "rfm_segments.csv", index=False)

    # 5. Repeat purchase & inter-purchase time
    purchasers = cust_df[cust_df["is_purchaser"]].copy()
    purchasers_rev_sorted = np.sort(purchasers["monetary_usd"].to_numpy())[::-1]
    gini_purch = gini_coefficient(purchasers_rev_sorted)

    def top_share(arr: np.ndarray, pct: float) -> float:
        k = max(1, int(np.ceil(len(arr) * pct / 100.0)))
        return round(float(arr[:k].sum() / arr.sum() * 100.0), 2)

    freq_buckets = pd.cut(
        purchasers["purchase_events"],
        bins=[0, 1, 2, 3, 1000],
        labels=["1", "2", "3", "4+"],
    )
    freq_df = (
        freq_buckets.value_counts()
        .sort_index()
        .rename_axis("bucket")
        .reset_index(name="purchasers")
    )
    freq_df["pct_of_purchasers"] = freq_df["purchasers"] / len(purchasers) * 100.0

    ipt_df = con.execute("""
        WITH p AS (
            SELECT
                user_pseudo_id,
                event_timestamp,
                LAG(event_timestamp) OVER (PARTITION BY user_pseudo_id ORDER BY event_timestamp) AS prev_ts
            FROM ga4_events
            WHERE event_name = 'purchase'
        )
        SELECT (event_timestamp - prev_ts) / 86400000000.0 AS gap_days
        FROM p
        WHERE prev_ts IS NOT NULL AND (event_timestamp - prev_ts) > 86400000000.0
    """).df()

    ipt_all_df = con.execute("""
        WITH p AS (
            SELECT
                user_pseudo_id,
                event_timestamp,
                LAG(event_timestamp) OVER (PARTITION BY user_pseudo_id ORDER BY event_timestamp) AS prev_ts
            FROM ga4_events
            WHERE event_name = 'purchase'
        )
        SELECT (event_timestamp - prev_ts) / 86400000000.0 AS gap_days
        FROM p
        WHERE prev_ts IS NOT NULL
    """).df()

    # Inactivity summary
    inactive_30 = int((cust_df["recency_days"] > 30).sum())
    inactive_60 = int((cust_df["recency_days"] > 60).sum())
    single_session_users = int((cust_df["sessions"] == 1).sum())

    # Charts
    make_charts(
        weekly_coh, monthly_coh, chan_ret, rfm_agg,
        purchasers_rev_sorted, freq_df, ipt_df["gap_days"],
    )

    summary = {
        "total_users": total_users,
        "total_purchasers": int(len(purchasers)),
        "total_revenue_usd": round(total_rev, 2),
        "single_session_users": single_session_users,
        "single_session_pct": round(single_session_users / total_users * 100.0, 2),
        "inactive_over_30d_users": inactive_30,
        "inactive_over_60d_users": inactive_60,
        "repeat_purchasers_2plus_events": int((purchasers["purchase_events"] >= 2).sum()),
        "repeat_purchase_rate_events_pct": round((purchasers["purchase_events"] >= 2).mean() * 100.0, 2),
        "repeat_purchasers_2plus_distinct_tx": int((purchasers["distinct_transactions"] >= 2).sum()),
        "purchase_freq_distribution": freq_df.to_dict(orient="records"),
        "inter_purchase_time_gt1d": {
            "n_intervals": int(len(ipt_df)),
            "median_days": round(float(ipt_df["gap_days"].median()), 2) if len(ipt_df) else None,
            "mean_days": round(float(ipt_df["gap_days"].mean()), 2) if len(ipt_df) else None,
            "p75_days": round(float(ipt_df["gap_days"].quantile(0.75)), 2) if len(ipt_df) else None,
        },
        "inter_purchase_time_all_gaps": {
            "n_intervals": int(len(ipt_all_df)),
            "same_day_intervals": int((ipt_all_df["gap_days"] <= 1.0).sum()),
            "median_days": round(float(ipt_all_df["gap_days"].median()), 3) if len(ipt_all_df) else None,
        },
        "pareto_purchasers": {
            "top_1_pct_rev_share": top_share(purchasers_rev_sorted, 1),
            "top_5_pct_rev_share": top_share(purchasers_rev_sorted, 5),
            "top_10_pct_rev_share": top_share(purchasers_rev_sorted, 10),
            "top_20_pct_rev_share": top_share(purchasers_rev_sorted, 20),
            "gini_among_purchasers": round(gini_purch, 4),
        },
        "monthly_cohorts": monthly_coh.to_dict(orient="records"),
        "weekly_w1_avg_retention": round(
            float(weekly_coh[(weekly_coh["period_index"] == 1) & (~weekly_coh["is_partial_or_censored"])]["retention_rate"].mean() * 100.0), 2
        ),
        "weekly_w4_avg_retention": round(
            float(weekly_coh[(weekly_coh["period_index"] == 4) & (~weekly_coh["is_partial_or_censored"])]["retention_rate"].mean() * 100.0), 2
        ),
        "channel_w1_retention": chan_ret[chan_ret["period_index"] == 1].sort_values("retention_rate", ascending=False).to_dict(orient="records"),
        "rfm_segments": rfm_agg.round(2).to_dict(orient="records"),
    }
    print(json.dumps(summary, indent=2, default=str))


if __name__ == "__main__":
    main()

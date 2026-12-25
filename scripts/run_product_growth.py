"""Phase 7: Product Growth & Conversion Funnel Analytics on real GA4 e-commerce data.

Reads verified Parquet files from data/raw/ga4/ga4_events_*.parquet using DuckDB.
Strictly independent from the Cookie Cats A/B test dataset.
Outputs:
  - data/processed/funnel_metrics.csv
  - data/processed/channel_performance.csv
  - reports/charts/growth_funnel_overall.png
  - reports/charts/growth_funnel_by_device.png
  - reports/charts/growth_channel_performance.png
  - reports/charts/growth_temporal_trends.png
  - reports/charts/growth_journey_duration.png
  - reports/charts/growth_growth_scenarios.png
"""

from __future__ import annotations

import json
from pathlib import Path

import duckdb
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy import stats

ROOT = Path(__file__).resolve().parent.parent
GA4_GLOB = str(ROOT / "data" / "raw" / "ga4" / "ga4_events_*.parquet")
PROCESSED_DIR = ROOT / "data" / "processed"
CHARTS_DIR = ROOT / "reports" / "charts"

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
CHARTS_DIR.mkdir(parents=True, exist_ok=True)

# Clean publication styling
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


def build_base_views(con: duckdb.DuckDBPyConnection) -> None:
    """Create reusable DuckDB temp views with extracted session_id, session_number, and channel."""
    con.execute(f"""
        CREATE OR REPLACE TEMP VIEW ga4_events AS
        SELECT
            event_date,
            STRPTIME(event_date, '%Y%m%d')::DATE AS dt,
            event_timestamp,
            TO_TIMESTAMP(event_timestamp / 1000000.0) AS event_ts,
            event_name,
            user_pseudo_id,
            list_extract(
                list_transform(
                    list_filter(event_params, x -> x.key = 'ga_session_id'),
                    x -> x.value.int_value
                ), 1
            ) AS ga_session_id,
            list_extract(
                list_transform(
                    list_filter(event_params, x -> x.key = 'ga_session_number'),
                    x -> x.value.int_value
                ), 1
            ) AS ga_session_number,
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
            COALESCE(traffic_source.source, '(not set)') AS traffic_source_name,
            COALESCE(traffic_source.medium, '(not set)') AS traffic_medium,
            {CHANNEL_CASE_SQL} AS channel_group,
            COALESCE(geo.country, '(not set)') AS country,
            ecommerce.transaction_id AS transaction_id,
            ecommerce.purchase_revenue_in_usd AS purchase_revenue_in_usd,
            ecommerce.total_item_quantity AS total_item_quantity
        FROM read_parquet('{GA4_GLOB}')
    """)


def compute_sequential_funnel(con: duckdb.DuckDBPyConnection, grain: str, group_col: str | None = None) -> pd.DataFrame:
    """Compute strict chronological sequential funnel and unordered funnel at user or session grain."""
    id_col = "user_pseudo_id" if grain == "user" else "session_key"
    if group_col:
        grp_select = f"ANY_VALUE({group_col}) AS segment," if grain == "session" else f"MIN_BY({group_col}, event_timestamp) AS segment,"
        grp_group = "segment,"
        grp_outer = "segment"
        # For user-level device/channel, attribute using first observed event timestamp (acquisition/entry).
        if grain == "user":
            grp_cte = f"""
                SELECT
                    {id_col} AS entity_id,
                    ARG_MIN({group_col}, event_timestamp) AS segment,
                    MIN(event_timestamp) AS t_visit,
                    MIN(CASE WHEN event_name = 'view_item' THEN event_timestamp END) AS t_view,
                    MIN(CASE WHEN event_name = 'add_to_cart' THEN event_timestamp END) AS t_cart,
                    MIN(CASE WHEN event_name = 'begin_checkout' THEN event_timestamp END) AS t_checkout,
                    MIN(CASE WHEN event_name = 'purchase' THEN event_timestamp END) AS t_purchase,
                    COUNT(CASE WHEN event_name = 'purchase' THEN 1 END) AS purchase_events,
                    COALESCE(SUM(CASE WHEN event_name = 'purchase' THEN purchase_revenue_in_usd END), 0.0) AS revenue_usd
                FROM ga4_events
                GROUP BY 1
            """
        else:
            grp_cte = f"""
                SELECT
                    {id_col} AS entity_id,
                    ARG_MIN({group_col}, event_timestamp) AS segment,
                    MIN(event_timestamp) AS t_visit,
                    MIN(CASE WHEN event_name = 'view_item' THEN event_timestamp END) AS t_view,
                    MIN(CASE WHEN event_name = 'add_to_cart' THEN event_timestamp END) AS t_cart,
                    MIN(CASE WHEN event_name = 'begin_checkout' THEN event_timestamp END) AS t_checkout,
                    MIN(CASE WHEN event_name = 'purchase' THEN event_timestamp END) AS t_purchase,
                    COUNT(CASE WHEN event_name = 'purchase' THEN 1 END) AS purchase_events,
                    COALESCE(SUM(CASE WHEN event_name = 'purchase' THEN purchase_revenue_in_usd END), 0.0) AS revenue_usd
                FROM ga4_events
                GROUP BY 1
            """
    else:
        grp_cte = f"""
            SELECT
                {id_col} AS entity_id,
                'All' AS segment,
                MIN(event_timestamp) AS t_visit,
                MIN(CASE WHEN event_name = 'view_item' THEN event_timestamp END) AS t_view,
                MIN(CASE WHEN event_name = 'add_to_cart' THEN event_timestamp END) AS t_cart,
                MIN(CASE WHEN event_name = 'begin_checkout' THEN event_timestamp END) AS t_checkout,
                MIN(CASE WHEN event_name = 'purchase' THEN event_timestamp END) AS t_purchase,
                COUNT(CASE WHEN event_name = 'purchase' THEN 1 END) AS purchase_events,
                COALESCE(SUM(CASE WHEN event_name = 'purchase' THEN purchase_revenue_in_usd END), 0.0) AS revenue_usd
            FROM ga4_events
            GROUP BY 1
        """

    # Strict chronological ordering using step-by-step MIN timestamps after prior step
    # (more exact than comparing global MINs when a user repeats steps out of order).
    seg_expr = f"ARG_MIN({group_col}, event_timestamp)" if group_col else "'All'"
    sql = f"""
        WITH step1 AS (
            SELECT
                {id_col} AS entity_id,
                {seg_expr} AS segment,
                MIN(event_timestamp) AS t_visit,
                MIN(CASE WHEN event_name = 'view_item' THEN event_timestamp END) AS t_view_any,
                MIN(CASE WHEN event_name = 'add_to_cart' THEN event_timestamp END) AS t_cart_any,
                MIN(CASE WHEN event_name = 'begin_checkout' THEN event_timestamp END) AS t_chk_any,
                MIN(CASE WHEN event_name = 'purchase' THEN event_timestamp END) AS t_pur_any,
                COUNT(CASE WHEN event_name = 'purchase' THEN 1 END) AS purchase_events,
                COALESCE(SUM(CASE WHEN event_name = 'purchase' THEN purchase_revenue_in_usd END), 0.0) AS revenue_usd
            FROM ga4_events
            GROUP BY 1
        ),
        e_with_first AS (
            SELECT
                e.{id_col} AS entity_id,
                e.event_name,
                e.event_timestamp,
                s.t_view_any
            FROM ga4_events e
            JOIN step1 s ON e.{id_col} = s.entity_id
            WHERE e.event_name IN ('add_to_cart', 'begin_checkout', 'purchase')
              AND s.t_view_any IS NOT NULL
        ),
        step2 AS (
            SELECT
                entity_id,
                MIN(CASE WHEN event_name = 'add_to_cart' AND event_timestamp >= t_view_any THEN event_timestamp END) AS t_cart_seq
            FROM e_with_first
            GROUP BY 1
        ),
        step3 AS (
            SELECT
                f.entity_id,
                MIN(CASE WHEN f.event_name = 'begin_checkout' AND f.event_timestamp >= s2.t_cart_seq THEN f.event_timestamp END) AS t_chk_seq
            FROM e_with_first f
            JOIN step2 s2 ON f.entity_id = s2.entity_id
            WHERE s2.t_cart_seq IS NOT NULL
            GROUP BY 1
        ),
        step4 AS (
            SELECT
                f.entity_id,
                MIN(CASE WHEN f.event_name = 'purchase' AND f.event_timestamp >= s3.t_chk_seq THEN f.event_timestamp END) AS t_pur_seq
            FROM e_with_first f
            JOIN step3 s3 ON f.entity_id = s3.entity_id
            WHERE s3.t_chk_seq IS NOT NULL
            GROUP BY 1
        ),
        joined AS (
            SELECT
                s1.*,
                s2.t_cart_seq,
                s3.t_chk_seq,
                s4.t_pur_seq
            FROM step1 s1
            LEFT JOIN step2 s2 ON s1.entity_id = s2.entity_id
            LEFT JOIN step3 s3 ON s1.entity_id = s3.entity_id
            LEFT JOIN step4 s4 ON s1.entity_id = s4.entity_id
        )
        SELECT
            segment,
            COUNT(*) AS visit,
            COUNT(t_view_any) AS view_item,
            COUNT(t_cart_seq) AS add_to_cart_seq,
            COUNT(t_chk_seq) AS begin_checkout_seq,
            COUNT(t_pur_seq) AS purchase_seq,
            COUNT(t_cart_any) AS add_to_cart_any,
            COUNT(t_chk_any) AS begin_checkout_any,
            COUNT(t_pur_any) AS purchase_any,
            SUM(purchase_events) AS purchase_events,
            ROUND(SUM(revenue_usd), 2) AS revenue_usd
        FROM joined
        GROUP BY 1
        ORDER BY visit DESC
    """
    df = con.execute(sql).df()
    df["grain"] = grain
    df["dimension"] = group_col if group_col else "overall"
    df["visit_to_view_rate"] = df["view_item"] / df["visit"].replace(0, np.nan)
    df["view_to_cart_rate"] = df["add_to_cart_seq"] / df["view_item"].replace(0, np.nan)
    df["cart_to_checkout_rate"] = df["begin_checkout_seq"] / df["add_to_cart_seq"].replace(0, np.nan)
    df["checkout_to_purchase_rate"] = df["purchase_seq"] / df["begin_checkout_seq"].replace(0, np.nan)
    df["overall_seq_cvr"] = df["purchase_seq"] / df["visit"].replace(0, np.nan)
    df["overall_any_cvr"] = df["purchase_any"] / df["visit"].replace(0, np.nan)
    df["cart_abandonment_rate"] = 1.0 - (df["purchase_seq"] / df["add_to_cart_seq"].replace(0, np.nan))
    df["checkout_abandonment_rate"] = 1.0 - df["checkout_to_purchase_rate"]
    df["revenue_per_entity"] = df["revenue_usd"] / df["visit"].replace(0, np.nan)
    df["aov_per_purchase_event"] = df["revenue_usd"] / df["purchase_events"].replace(0, np.nan)
    return df


def compute_new_vs_returning_funnel(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    """Session-level sequential funnel split by ga_session_number == 1 (new) vs > 1 (returning)."""
    sql = """
        WITH session_flags AS (
            SELECT
                session_key,
                MIN(ga_session_number) AS sess_num,
                CASE
                    WHEN MIN(ga_session_number) = 1 THEN 'New (session #1)'
                    WHEN MIN(ga_session_number) > 1 THEN 'Returning (session #2+)'
                    ELSE 'Unknown'
                END AS segment,
                MIN(CASE WHEN event_name = 'view_item' THEN event_timestamp END) AS t_view_any,
                COUNT(CASE WHEN event_name = 'purchase' THEN 1 END) AS purchase_events,
                COALESCE(SUM(CASE WHEN event_name = 'purchase' THEN purchase_revenue_in_usd END), 0.0) AS revenue_usd,
                MAX(CASE WHEN event_name = 'purchase' THEN 1 ELSE 0 END) AS has_pur_any,
                MAX(CASE WHEN event_name = 'add_to_cart' THEN 1 ELSE 0 END) AS has_cart_any,
                MAX(CASE WHEN event_name = 'begin_checkout' THEN 1 ELSE 0 END) AS has_chk_any
            FROM ga4_events
            GROUP BY 1
        ),
        e_with_first AS (
            SELECT e.session_key, e.event_name, e.event_timestamp, s.t_view_any
            FROM ga4_events e
            JOIN session_flags s ON e.session_key = s.session_key
            WHERE e.event_name IN ('add_to_cart', 'begin_checkout', 'purchase')
              AND s.t_view_any IS NOT NULL
        ),
        s2 AS (
            SELECT session_key,
                   MIN(CASE WHEN event_name = 'add_to_cart' AND event_timestamp >= t_view_any THEN event_timestamp END) AS t_cart_seq
            FROM e_with_first GROUP BY 1
        ),
        s3 AS (
            SELECT f.session_key,
                   MIN(CASE WHEN f.event_name = 'begin_checkout' AND f.event_timestamp >= s2.t_cart_seq THEN f.event_timestamp END) AS t_chk_seq
            FROM e_with_first f JOIN s2 ON f.session_key = s2.session_key
            WHERE s2.t_cart_seq IS NOT NULL GROUP BY 1
        ),
        s4 AS (
            SELECT f.session_key,
                   MIN(CASE WHEN f.event_name = 'purchase' AND f.event_timestamp >= s3.t_chk_seq THEN f.event_timestamp END) AS t_pur_seq
            FROM e_with_first f JOIN s3 ON f.session_key = s3.session_key
            WHERE s3.t_chk_seq IS NOT NULL GROUP BY 1
        )
        SELECT
            sf.segment,
            COUNT(*) AS visit,
            COUNT(sf.t_view_any) AS view_item,
            COUNT(s2.t_cart_seq) AS add_to_cart_seq,
            COUNT(s3.t_chk_seq) AS begin_checkout_seq,
            COUNT(s4.t_pur_seq) AS purchase_seq,
            SUM(sf.has_cart_any) AS add_to_cart_any,
            SUM(sf.has_chk_any) AS begin_checkout_any,
            SUM(sf.has_pur_any) AS purchase_any,
            SUM(sf.purchase_events) AS purchase_events,
            ROUND(SUM(sf.revenue_usd), 2) AS revenue_usd
        FROM session_flags sf
        LEFT JOIN s2 ON sf.session_key = s2.session_key
        LEFT JOIN s3 ON sf.session_key = s3.session_key
        LEFT JOIN s4 ON sf.session_key = s4.session_key
        GROUP BY 1
        ORDER BY visit DESC
    """
    df = con.execute(sql).df()
    df["grain"] = "session"
    df["dimension"] = "new_vs_returning"
    df["visit_to_view_rate"] = df["view_item"] / df["visit"].replace(0, np.nan)
    df["view_to_cart_rate"] = df["add_to_cart_seq"] / df["view_item"].replace(0, np.nan)
    df["cart_to_checkout_rate"] = df["begin_checkout_seq"] / df["add_to_cart_seq"].replace(0, np.nan)
    df["checkout_to_purchase_rate"] = df["purchase_seq"] / df["begin_checkout_seq"].replace(0, np.nan)
    df["overall_seq_cvr"] = df["purchase_seq"] / df["visit"].replace(0, np.nan)
    df["overall_any_cvr"] = df["purchase_any"] / df["visit"].replace(0, np.nan)
    df["cart_abandonment_rate"] = 1.0 - (df["purchase_seq"] / df["add_to_cart_seq"].replace(0, np.nan))
    df["checkout_abandonment_rate"] = 1.0 - df["checkout_to_purchase_rate"]
    df["revenue_per_entity"] = df["revenue_usd"] / df["visit"].replace(0, np.nan)
    df["aov_per_purchase_event"] = df["revenue_usd"] / df["purchase_events"].replace(0, np.nan)
    return df


def compute_chi_square(df: pd.DataFrame, conv_col: str, total_col: str, label: str) -> dict:
    """Chi-square test of independence across segments for conversion."""
    sub = df[df[total_col] > 0].copy()
    sub["non_conv"] = sub[total_col] - sub[conv_col]
    table = sub[[conv_col, "non_conv"]].to_numpy()
    chi2, p_val, dof, _ = stats.chi2_contingency(table)
    return {
        "test": label,
        "chi2": round(float(chi2), 4),
        "p_value": float(p_val),
        "dof": int(dof),
        "segments": list(sub["segment"]),
    }


def make_charts(
    user_overall: pd.DataFrame,
    sess_overall: pd.DataFrame,
    user_device: pd.DataFrame,
    sess_device: pd.DataFrame,
    chan_df: pd.DataFrame,
    daily_df: pd.DataFrame,
    dow_df: pd.DataFrame,
    dur_user: pd.Series,
    dur_sess: pd.Series,
    scenarios_df: pd.DataFrame,
) -> None:
    # 1. Overall Funnel (User vs Session)
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.2))
    steps = ["Visit", "View Item", "Add to Cart\n(seq)", "Begin Checkout\n(seq)", "Purchase\n(seq)"]
    for ax, df, title, color in [
        (axes[0], user_overall, "User-Level Sequential Funnel\n(n = 270,154 users)", PALETTE["primary"]),
        (axes[1], sess_overall, "Session-Level Sequential Funnel\n(n = 360,129 sessions)", PALETTE["secondary"]),
    ]:
        r = df.iloc[0]
        vals = [r["visit"], r["view_item"], r["add_to_cart_seq"], r["begin_checkout_seq"], r["purchase_seq"]]
        y = np.arange(len(steps))[::-1]
        bars = ax.barh(y, vals, color=color, alpha=0.9, height=0.6)
        ax.set_yticks(y)
        ax.set_yticklabels(steps, fontsize=10)
        ax.set_xscale("log")
        ax.set_xlabel("Count (log scale)", fontsize=10)
        ax.set_title(title, fontsize=12, fontweight="bold", pad=10)
        max_v = max(vals)
        for idx, (bar, v) in enumerate(zip(bars, vals)):
            pct_all = 100.0 * v / vals[0]
            if idx == 0:
                lbl = f"{int(v):,} (100%)"
            else:
                pct_prev = 100.0 * v / vals[idx - 1]
                lbl = f"{int(v):,} ({pct_all:.2f}% | {pct_prev:.1f}% step)"
            ax.text(v * 1.12, bar.get_y() + bar.get_height() / 2, lbl, va="center", fontsize=8.8)
        ax.set_xlim(right=max_v * 14)
        ax.grid(axis="x", alpha=0.3)
    plt.suptitle("GA4 E-Commerce Sequential Conversion Funnel (Nov 2020 – Jan 2021)", fontsize=13.5, fontweight="bold", y=1.01)
    plt.tight_layout()
    fig.savefig(CHARTS_DIR / "growth_funnel_overall.png", dpi=180, bbox_inches="tight")
    plt.close(fig)

    # 2. Funnel by Device
    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    stage_labels = ["Visit→View", "View→Cart", "Cart→Checkout", "Checkout→Purchase"]
    cols = ["visit_to_view_rate", "view_to_cart_rate", "cart_to_checkout_rate", "checkout_to_purchase_rate"]
    x = np.arange(len(stage_labels))
    width = 0.25
    dev_colors = [PALETTE["primary"], PALETTE["accent"], PALETTE["success"]]
    for ax, df, title in [
        (axes[0], user_device, "Step Conversion Rate by Device (User-Level)"),
        (axes[1], sess_device, "Step Conversion Rate by Device (Session-Level)"),
    ]:
        for i, (_, row) in enumerate(df.iterrows()):
            vals = [row[c] * 100 for c in cols]
            bars = ax.bar(x + (i - 1) * width, vals, width, label=f"{row['segment'].title()} (n={int(row['visit']):,})", color=dev_colors[i % 3])
            for bar, v in zip(bars, vals):
                ax.text(bar.get_x() + bar.get_width() / 2, v + 0.8, f"{v:.1f}%", ha="center", va="bottom", fontsize=7.5)
        ax.set_xticks(x)
        ax.set_xticklabels(stage_labels, fontsize=9.5)
        ax.set_ylabel("Step Conversion Rate (%)")
        ax.set_title(title, fontsize=11.5, fontweight="bold")
        ax.set_ylim(0, 88)
        ax.legend(fontsize=8.5, frameon=True)
        ax.grid(axis="y", alpha=0.3)
    plt.suptitle("Device Category Funnel Comparison (No Significant Conversion Gap: User p = 0.31, Session p = 0.14)", fontsize=12.5, fontweight="bold", y=1.01)
    plt.tight_layout()
    fig.savefig(CHARTS_DIR / "growth_funnel_by_device.png", dpi=180, bbox_inches="tight")
    plt.close(fig)

    # 3. Channel Performance
    cplot = chan_df.sort_values("revenue_usd", ascending=True).copy()
    fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.2))
    bars1 = axes[0].barh(cplot["segment"], cplot["revenue_usd"], color=PALETTE["primary"], alpha=0.9)
    axes[0].set_title("Total Purchase Revenue by Channel (USD)", fontsize=11.5, fontweight="bold")
    axes[0].set_xlabel("Revenue (USD)")
    for b, v, u in zip(bars1, cplot["revenue_usd"], cplot["visit"]):
        axes[0].text(v + max(cplot["revenue_usd"]) * 0.015, b.get_y() + b.get_height() / 2,
                     f"${v:,.0f} ({int(u):,} users)", va="center", fontsize=8.5)
    axes[0].set_xlim(0, max(cplot["revenue_usd"]) * 1.42)

    bars2 = axes[1].barh(cplot["segment"], cplot["overall_any_cvr"] * 100, color=PALETTE["accent"], alpha=0.9)
    axes[1].set_title("User Purchase Conversion Rate by Channel (%)", fontsize=11.5, fontweight="bold")
    axes[1].set_xlabel("Any-Purchase User CVR (%)")
    for b, v in zip(bars2, cplot["overall_any_cvr"] * 100):
        axes[1].text(v + 0.05, b.get_y() + b.get_height() / 2, f"{v:.2f}%", va="center", fontsize=8.5)
    axes[1].set_xlim(0, max(cplot["overall_any_cvr"] * 100) * 1.25)
    plt.suptitle("Acquisition Channel Revenue & Conversion Efficiency (User-Level)", fontsize=13, fontweight="bold", y=1.01)
    plt.tight_layout()
    fig.savefig(CHARTS_DIR / "growth_channel_performance.png", dpi=180, bbox_inches="tight")
    plt.close(fig)

    # 4. Temporal Trends
    fig, axes = plt.subplots(2, 1, figsize=(13, 7.6), gridspec_kw={"height_ratios": [1.35, 1]})
    ax = axes[0]
    ax.bar(daily_df["dt"], daily_df["revenue_usd"], color=PALETTE["secondary"], alpha=0.35, label="Daily Revenue ($)")
    ax.plot(daily_df["dt"], daily_df["rev_7d_ma"], color=PALETTE["primary"], linewidth=2.2, label="7-Day Rolling Avg Revenue ($)")
    ax.set_ylabel("Revenue (USD)", color=PALETTE["primary"])
    ax.set_title("Daily Purchase Revenue & Active Users (2020-11-01 to 2021-01-31)", fontsize=12, fontweight="bold")
    ax2 = ax.twinx()
    ax2.plot(daily_df["dt"], daily_df["active_users"].rolling(7, min_periods=1).mean(), color=PALETTE["accent"], linewidth=1.8, linestyle="--", label="7-Day Avg Active Users")
    ax2.set_ylabel("Active Users / Day", color=PALETTE["accent"])
    lines1, labels1 = ax.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax.legend(lines1 + lines2, labels1 + labels2, loc="upper left", fontsize=9)

    ax3 = axes[1]
    dow_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    dp = dow_df.set_index("dow_name").reindex(dow_order).reset_index()
    bars = ax3.bar(dp["dow_name"], dp["avg_daily_revenue"], color=PALETTE["success"], alpha=0.85)
    ax3.set_title("Average Daily Revenue by Day of Week (USD)", fontsize=11.5, fontweight="bold")
    ax3.set_ylabel("Avg Daily Revenue ($)")
    for b, v in zip(bars, dp["avg_daily_revenue"]):
        ax3.text(b.get_x() + b.get_width() / 2, v + 80, f"${v:,.0f}", ha="center", va="bottom", fontsize=9)
    plt.tight_layout()
    fig.savefig(CHARTS_DIR / "growth_temporal_trends.png", dpi=180, bbox_inches="tight")
    plt.close(fig)

    # 5. Journey Duration
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.8))
    u_hrs = dur_user.clip(upper=dur_user.quantile(0.95))
    axes[0].hist(u_hrs, bins=40, color=PALETTE["primary"], alpha=0.85, edgecolor="white")
    axes[0].axvline(dur_user.median(), color=PALETTE["danger"], linestyle="--", linewidth=1.8, label=f"Median: {dur_user.median():.2f} hrs")
    axes[0].set_title("User-Level Time: First View Item → Purchase\n(clipped at P95 for visibility)", fontsize=11, fontweight="bold")
    axes[0].set_xlabel("Hours")
    axes[0].set_ylabel("Purchasers")
    axes[0].legend()

    s_min = dur_sess.clip(upper=dur_sess.quantile(0.95))
    axes[1].hist(s_min, bins=40, color=PALETTE["accent"], alpha=0.85, edgecolor="white")
    axes[1].axvline(dur_sess.median(), color=PALETTE["primary"], linestyle="--", linewidth=1.8, label=f"Median: {dur_sess.median():.1f} min")
    axes[1].set_title("Same-Session Time: First View Item → Purchase\n(clipped at P95 for visibility)", fontsize=11, fontweight="bold")
    axes[1].set_xlabel("Minutes")
    axes[1].set_ylabel("Purchasing Sessions")
    axes[1].legend()
    plt.suptitle("Purchase Journey Duration Distribution (GA4 Sequential Converters)", fontsize=13, fontweight="bold", y=1.01)
    plt.tight_layout()
    fig.savefig(CHARTS_DIR / "growth_journey_duration.png", dpi=180, bbox_inches="tight")
    plt.close(fig)

    # 6. Growth Scenario Sizing
    fig, ax = plt.subplots(figsize=(10.5, 5))
    labels = scenarios_df["scenario"]
    x = np.arange(len(labels))
    bars = ax.bar(x, scenarios_df["incremental_revenue_usd"], color=[PALETTE["secondary"], PALETTE["accent"], PALETTE["success"]], alpha=0.9, width=0.55)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=10)
    ax.set_ylabel("Estimated Incremental 92-Day Revenue (USD)")
    ax.set_title("Illustrative Growth Scenario Sizing (Checkout Abandonment Reduction)\nObservational Estimate — Requires A/B Testing to Validate Causality", fontsize=12, fontweight="bold")
    for b, v, pct in zip(bars, scenarios_df["incremental_revenue_usd"], scenarios_df["pct_of_baseline_rev"]):
        ax.text(b.get_x() + b.get_width() / 2, v + max(scenarios_df["incremental_revenue_usd"]) * 0.02,
                f"+${v:,.0f}\n(+{pct:.1f}%)", ha="center", va="bottom", fontsize=10, fontweight="bold")
    ax.set_ylim(0, max(scenarios_df["incremental_revenue_usd"]) * 1.25)
    ax.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    fig.savefig(CHARTS_DIR / "growth_growth_scenarios.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    con = duckdb.connect()
    build_base_views(con)

    # Overall & breakdown funnels
    user_overall = compute_sequential_funnel(con, "user")
    sess_overall = compute_sequential_funnel(con, "session")
    user_device = compute_sequential_funnel(con, "user", "device_category")
    sess_device = compute_sequential_funnel(con, "session", "device_category")
    user_channel = compute_sequential_funnel(con, "user", "channel_group")
    sess_channel = compute_sequential_funnel(con, "session", "channel_group")
    sess_nvr = compute_new_vs_returning_funnel(con)

    funnel_all = pd.concat(
        [user_overall, sess_overall, user_device, sess_device, user_channel, sess_channel, sess_nvr],
        ignore_index=True,
    )
    funnel_all.to_csv(PROCESSED_DIR / "funnel_metrics.csv", index=False)

    # Channel performance export (user-level enriched with raw purchase counts & avg sessions)
    chan_extra = con.execute("""
        WITH user_attr AS (
            SELECT
                user_pseudo_id,
                ARG_MIN(channel_group, event_timestamp) AS segment,
                COUNT(DISTINCT session_key) AS sessions,
                COUNT(*) AS events
            FROM ga4_events
            GROUP BY 1
        )
        SELECT
            segment,
            COUNT(*) AS users_check,
            ROUND(AVG(sessions), 3) AS avg_sessions_per_user,
            ROUND(AVG(events), 2) AS avg_events_per_user
        FROM user_attr
        GROUP BY 1
    """).df()
    chan_perf = user_channel.merge(chan_extra, on="segment", how="left")
    chan_perf.to_csv(PROCESSED_DIR / "channel_performance.csv", index=False)

    # Purchase quality reconciliation
    pur_recon = con.execute("""
        SELECT
            COUNT(*) AS purchase_events,
            COUNT(DISTINCT transaction_id) AS distinct_tx_id,
            COUNT(DISTINCT user_pseudo_id) AS distinct_purchasers,
            ROUND(SUM(purchase_revenue_in_usd), 2) AS total_revenue_usd,
            ROUND(AVG(purchase_revenue_in_usd), 2) AS avg_purchase_event_rev,
            COUNT(*) FILTER (WHERE transaction_id IS NULL OR transaction_id = '(not set)') AS missing_tx_id,
            COUNT(*) FILTER (WHERE purchase_revenue_in_usd IS NULL OR purchase_revenue_in_usd <= 0) AS zero_or_null_rev
        FROM ga4_events
        WHERE event_name = 'purchase'
    """).df().to_dict(orient="records")[0]

    # Top categories & items
    top_categories = con.execute(f"""
        SELECT
            COALESCE(NULLIF(i.item_category, ''), '(not set)') AS item_category,
            COUNT(*) AS item_purchase_rows,
            SUM(COALESCE(i.quantity, 0)) AS units_sold,
            ROUND(SUM(COALESCE(i.item_revenue_in_usd, 0.0)), 2) AS item_revenue_usd
        FROM read_parquet('{GA4_GLOB}'), UNNEST(items) AS t(i)
        WHERE event_name = 'purchase'
        GROUP BY 1
        ORDER BY item_revenue_usd DESC
        LIMIT 12
    """).df()

    top_items = con.execute(f"""
        SELECT
            i.item_name,
            COALESCE(NULLIF(i.item_category, ''), '(not set)') AS item_category,
            SUM(COALESCE(i.quantity, 0)) AS units_sold,
            ROUND(SUM(COALESCE(i.item_revenue_in_usd, 0.0)), 2) AS item_revenue_usd
        FROM read_parquet('{GA4_GLOB}'), UNNEST(items) AS t(i)
        WHERE event_name = 'purchase'
        GROUP BY 1, 2
        ORDER BY item_revenue_usd DESC
        LIMIT 10
    """).df()

    # Temporal trends
    daily_df = con.execute("""
        SELECT
            dt,
            COUNT(DISTINCT user_pseudo_id) AS active_users,
            COUNT(DISTINCT session_key) AS sessions,
            COUNT(*) FILTER (WHERE event_name = 'purchase') AS purchases,
            ROUND(COALESCE(SUM(purchase_revenue_in_usd) FILTER (WHERE event_name = 'purchase'), 0.0), 2) AS revenue_usd
        FROM ga4_events
        GROUP BY 1
        ORDER BY 1
    """).df()
    daily_df["rev_7d_ma"] = daily_df["revenue_usd"].rolling(7, min_periods=1).mean()

    weekly_df = con.execute("""
        SELECT
            DATE_TRUNC('week', dt)::DATE AS week_start,
            COUNT(DISTINCT user_pseudo_id) AS active_users,
            COUNT(DISTINCT session_key) AS sessions,
            COUNT(*) FILTER (WHERE event_name = 'purchase') AS purchases,
            ROUND(COALESCE(SUM(purchase_revenue_in_usd) FILTER (WHERE event_name = 'purchase'), 0.0), 2) AS revenue_usd
        FROM ga4_events
        GROUP BY 1
        ORDER BY 1
    """).df()

    dow_df = con.execute("""
        WITH daily AS (
            SELECT
                dt,
                DAYNAME(dt) AS dow_name,
                COUNT(DISTINCT user_pseudo_id) AS active_users,
                COUNT(*) FILTER (WHERE event_name = 'purchase') AS purchases,
                COALESCE(SUM(purchase_revenue_in_usd) FILTER (WHERE event_name = 'purchase'), 0.0) AS revenue_usd
            FROM ga4_events
            GROUP BY 1, 2
        )
        SELECT
            dow_name,
            COUNT(*) AS days,
            ROUND(AVG(active_users), 1) AS avg_daily_users,
            ROUND(AVG(purchases), 2) AS avg_daily_purchases,
            ROUND(AVG(revenue_usd), 2) AS avg_daily_revenue
        FROM daily
        GROUP BY 1
    """).df()

    # Journey durations
    dur_user_df = con.execute("""
        SELECT
            (MIN(CASE WHEN event_name = 'purchase' THEN event_timestamp END)
             - MIN(CASE WHEN event_name = 'view_item' THEN event_timestamp END)) / 3600000000.0 AS hours_to_purchase
        FROM ga4_events
        GROUP BY user_pseudo_id
        HAVING MIN(CASE WHEN event_name = 'purchase' THEN event_timestamp END) IS NOT NULL
           AND MIN(CASE WHEN event_name = 'view_item' THEN event_timestamp END) IS NOT NULL
           AND MIN(CASE WHEN event_name = 'purchase' THEN event_timestamp END) >= MIN(CASE WHEN event_name = 'view_item' THEN event_timestamp END)
    """).df()

    dur_sess_df = con.execute("""
        SELECT
            (MIN(CASE WHEN event_name = 'purchase' THEN event_timestamp END)
             - MIN(CASE WHEN event_name = 'view_item' THEN event_timestamp END)) / 60000000.0 AS mins_to_purchase
        FROM ga4_events
        GROUP BY session_key
        HAVING MIN(CASE WHEN event_name = 'purchase' THEN event_timestamp END) IS NOT NULL
           AND MIN(CASE WHEN event_name = 'view_item' THEN event_timestamp END) IS NOT NULL
           AND MIN(CASE WHEN event_name = 'purchase' THEN event_timestamp END) >= MIN(CASE WHEN event_name = 'view_item' THEN event_timestamp END)
    """).df()

    # Chi-square tests
    chi_dev_user = compute_chi_square(user_device, "purchase_any", "visit", "Device Category vs Purchase (User-Level)")
    chi_dev_sess = compute_chi_square(sess_device, "purchase_any", "visit", "Device Category vs Purchase (Session-Level)")
    chi_chan_user = compute_chi_square(user_channel, "purchase_any", "visit", "Channel Group vs Purchase (User-Level)")
    chi_nvr_sess = compute_chi_square(sess_nvr[sess_nvr["segment"] != "Unknown"], "purchase_any", "visit", "New vs Returning vs Purchase (Session-Level)")

    # Scenario sizing (checkout abandonment reduction on sequential user checkout cohorts)
    uo = user_overall.iloc[0]
    baseline_rev = float(uo["revenue_usd"])
    aov = float(uo["revenue_usd"]) / float(uo["purchase_events"])
    seq_checkout_users = float(uo["begin_checkout_seq"])
    seq_purchase_users = float(uo["purchase_seq"])
    current_chk_cvr = seq_purchase_users / seq_checkout_users

    # Conservative: +2 pp checkout completion; Moderate: +5 pp; Optimistic: +8 pp
    scenarios = []
    for name, pp_lift in [
        ("Conservative\n(+2 pp chk CVR)", 0.02),
        ("Moderate\n(+5 pp chk CVR)", 0.05),
        ("Optimistic\n(+8 pp chk CVR)", 0.08),
    ]:
        inc_purch = seq_checkout_users * pp_lift
        inc_rev = inc_purch * aov
        scenarios.append({
            "scenario": name,
            "pp_lift": pp_lift * 100,
            "incremental_purchases": round(inc_purch, 1),
            "incremental_revenue_usd": round(inc_rev, 2),
            "pct_of_baseline_rev": round(100.0 * inc_rev / baseline_rev, 2),
        })
    scenarios_df = pd.DataFrame(scenarios)

    # Charts
    make_charts(
        user_overall, sess_overall, user_device, sess_device,
        user_channel, daily_df, dow_df,
        dur_user_df["hours_to_purchase"], dur_sess_df["mins_to_purchase"],
        scenarios_df,
    )

    summary = {
        "purchase_reconciliation": pur_recon,
        "user_funnel_overall": user_overall.iloc[0].to_dict(),
        "session_funnel_overall": sess_overall.iloc[0].to_dict(),
        "user_funnel_by_device": user_device.to_dict(orient="records"),
        "session_funnel_by_device": sess_device.to_dict(orient="records"),
        "user_funnel_by_channel": user_channel.to_dict(orient="records"),
        "session_new_vs_returning": sess_nvr.to_dict(orient="records"),
        "chi_square_tests": [chi_dev_user, chi_dev_sess, chi_chan_user, chi_nvr_sess],
        "journey_duration_user_hours": {
            "n": int(len(dur_user_df)),
            "median": round(float(dur_user_df["hours_to_purchase"].median()), 3),
            "p25": round(float(dur_user_df["hours_to_purchase"].quantile(0.25)), 3),
            "p75": round(float(dur_user_df["hours_to_purchase"].quantile(0.75)), 3),
            "p90": round(float(dur_user_df["hours_to_purchase"].quantile(0.90)), 3),
        },
        "journey_duration_session_mins": {
            "n": int(len(dur_sess_df)),
            "median": round(float(dur_sess_df["mins_to_purchase"].median()), 2),
            "p25": round(float(dur_sess_df["mins_to_purchase"].quantile(0.25)), 2),
            "p75": round(float(dur_sess_df["mins_to_purchase"].quantile(0.75)), 2),
            "p90": round(float(dur_sess_df["mins_to_purchase"].quantile(0.90)), 2),
        },
        "top_categories": top_categories.to_dict(orient="records"),
        "top_items": top_items.to_dict(orient="records"),
        "daily_peak": daily_df.sort_values("revenue_usd", ascending=False).head(3).assign(dt=lambda d: d["dt"].astype(str)).to_dict(orient="records"),
        "monthly_totals": (
            daily_df.assign(month=daily_df["dt"].dt.to_period("M").astype(str))
            .groupby("month", as_index=False)[["purchases", "revenue_usd"]]
            .sum()
            .to_dict(orient="records")
        ),
        "dow_summary": dow_df.to_dict(orient="records"),
        "scenarios": scenarios,
        "baseline_checkout_cvr_seq": round(current_chk_cvr, 4),
        "aov_per_purchase_event": round(aov, 2),
    }
    print(json.dumps(summary, indent=2, default=str))


if __name__ == "__main__":
    main()

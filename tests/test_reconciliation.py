"""Cross-layer metric reconciliation tests for GrowthLens.

Verifies agreement across:
- Raw Parquet / CSV datasets
- DuckDB warehouse tables (raw + dbt marts)
- Exported dbt marts (data/marts/)
- Python processed analytics CSVs (data/processed/)
- Tableau extracts (tableau/extracts/)
- Excel profiling workbook (excel/growthlens_data_profiling_and_eda.xlsx)
"""

from __future__ import annotations

import duckdb
import pandas as pd
import pytest

from tests.conftest import (
    COOKIE_CATS_PATH,
    DB_PATH,
    EXCEL_PATH,
    MARTS_DIR,
    PROCESSED_DIR,
    RAW_GA4_DIR,
    TABLEAU_EXTRACTS_DIR,
)

EXPECTED_GA4_EVENTS = 4_295_584
EXPECTED_GA4_DATES = 92
EXPECTED_GA4_USERS = 270_154
EXPECTED_GA4_SESSIONS = 360_129
EXPECTED_GA4_PURCHASES = 5_692
EXPECTED_GA4_PURCHASERS = 4_419
EXPECTED_GA4_REVENUE = 362_165.0


def _duckdb_con():
    if not DB_PATH.exists():
        pytest.skip(f"DuckDB database not found: {DB_PATH}")
    return duckdb.connect(str(DB_PATH), read_only=True)


class TestGA4WarehouseAndMartReconciliation:
    """Reconcile GA4 totals across raw Parquet, DuckDB, dbt marts, and Python CSVs."""

    def test_raw_parquet_matches_expected_totals(self):
        parquet_glob = str(RAW_GA4_DIR / "ga4_events_*.parquet")
        con = duckdb.connect()
        try:
            events, dates, users, purchases, revenue = con.execute(
                f"""
                SELECT
                    COUNT(*),
                    COUNT(DISTINCT event_date),
                    COUNT(DISTINCT user_pseudo_id),
                    SUM(CASE WHEN event_name = 'purchase' THEN 1 ELSE 0 END),
                    ROUND(SUM(COALESCE(ecommerce.purchase_revenue_in_usd, 0)), 2)
                FROM read_parquet('{parquet_glob}')
                """
            ).fetchone()
        finally:
            con.close()

        assert events == EXPECTED_GA4_EVENTS
        assert dates == EXPECTED_GA4_DATES
        assert users == EXPECTED_GA4_USERS
        assert purchases == EXPECTED_GA4_PURCHASES
        assert revenue == pytest.approx(EXPECTED_GA4_REVENUE, abs=0.01)

    def test_duckdb_raw_and_fct_tables_reconcile(self):
        con = _duckdb_con()
        try:
            tables = {r[0] for r in con.execute("SHOW TABLES").fetchall()}
            assert "raw_ga4_events" in tables
            assert "fct_events" in tables
            assert "dim_users" in tables
            assert "fct_sessions" in tables

            raw_cnt = con.execute("SELECT COUNT(*) FROM raw_ga4_events").fetchone()[0]
            fct_cnt = con.execute("SELECT COUNT(*) FROM fct_events").fetchone()[0]
            dim_u_cnt = con.execute("SELECT COUNT(*) FROM dim_users").fetchone()[0]
            fct_s_cnt = con.execute("SELECT COUNT(*) FROM fct_sessions").fetchone()[0]

            assert raw_cnt == EXPECTED_GA4_EVENTS
            assert fct_cnt == EXPECTED_GA4_EVENTS
            assert dim_u_cnt == EXPECTED_GA4_USERS
            assert fct_s_cnt == EXPECTED_GA4_SESSIONS
        finally:
            con.close()

    def test_mart_executive_kpis_totals_reconcile(self):
        kpi_path = MARTS_DIR / "mart_executive_kpis.csv"
        assert kpi_path.exists(), f"Missing {kpi_path}"
        df = pd.read_csv(kpi_path)

        assert len(df) == EXPECTED_GA4_DATES
        assert int(df["total_events"].sum()) == EXPECTED_GA4_EVENTS
        assert int(df["sessions"].sum()) == EXPECTED_GA4_SESSIONS
        assert int(df["orders"].sum()) == EXPECTED_GA4_PURCHASES
        assert float(df["revenue_usd"].sum()) == pytest.approx(EXPECTED_GA4_REVENUE, abs=0.01)

    def test_rfm_totals_match_between_dbt_mart_and_python_processed(self):
        mart_rfm = pd.read_csv(MARTS_DIR / "mart_rfm_segments.csv")
        py_rfm = pd.read_csv(PROCESSED_DIR / "rfm_segments.csv")

        assert int(mart_rfm["user_count"].sum()) == EXPECTED_GA4_USERS
        assert int(py_rfm["user_count"].sum()) == EXPECTED_GA4_USERS

        mart_purchasers = int(
            mart_rfm.loc[mart_rfm["is_purchaser_segment"] == True, "user_count"].sum()  # noqa: E712
        )
        py_purchasers = int(py_rfm["purchaser_count"].sum())
        assert mart_purchasers == EXPECTED_GA4_PURCHASERS
        assert py_purchasers == EXPECTED_GA4_PURCHASERS

        assert float(mart_rfm["total_revenue_usd"].sum()) == pytest.approx(
            EXPECTED_GA4_REVENUE, abs=0.01
        )
        assert float(py_rfm["total_revenue"].sum()) == pytest.approx(
            EXPECTED_GA4_REVENUE, abs=0.01
        )

    def test_funnel_and_channel_totals_reconcile(self):
        py_funnel = pd.read_csv(PROCESSED_DIR / "funnel_metrics.csv")
        overall_user = py_funnel[
            (py_funnel["grain"] == "user") & (py_funnel["dimension"] == "overall")
        ].iloc[0]
        overall_sess = py_funnel[
            (py_funnel["grain"] == "session") & (py_funnel["dimension"] == "overall")
        ].iloc[0]

        assert int(overall_user["visit"]) == EXPECTED_GA4_USERS
        assert int(overall_user["purchase_any"]) == EXPECTED_GA4_PURCHASERS
        assert int(overall_user["purchase_events"]) == EXPECTED_GA4_PURCHASES
        assert float(overall_user["revenue_usd"]) == pytest.approx(EXPECTED_GA4_REVENUE, abs=0.01)
        assert int(overall_sess["visit"]) == EXPECTED_GA4_SESSIONS
        assert float(overall_sess["revenue_usd"]) == pytest.approx(EXPECTED_GA4_REVENUE, abs=0.01)

        mart_funnel = pd.read_csv(MARTS_DIR / "mart_funnel.csv")
        mf_user = mart_funnel[
            (mart_funnel["grain"] == "user")
            & (mart_funnel["segment_type"] == "overall")
        ].set_index("step_name")["entities"]
        assert int(mf_user["visit"]) == EXPECTED_GA4_USERS
        assert int(mf_user["view_item"]) == int(overall_user["view_item"])

        py_chan = pd.read_csv(PROCESSED_DIR / "channel_performance.csv")
        assert int(py_chan["visit"].sum()) == EXPECTED_GA4_USERS
        assert float(py_chan["revenue_usd"].sum()) == pytest.approx(EXPECTED_GA4_REVENUE, abs=0.01)

    def test_customer_summary_totals_reconcile(self):
        cs_path = PROCESSED_DIR / "customer_summary.csv"
        assert cs_path.exists() and cs_path.stat().st_size > 0
        cs = pd.read_csv(cs_path)
        assert len(cs) == EXPECTED_GA4_USERS
        assert int(cs["sessions"].sum()) == EXPECTED_GA4_SESSIONS
        assert int(cs["purchase_events"].sum()) == EXPECTED_GA4_PURCHASES
        assert int(cs["is_purchaser"].sum()) == EXPECTED_GA4_PURCHASERS
        assert float(cs["monetary_usd"].sum()) == pytest.approx(EXPECTED_GA4_REVENUE, abs=0.01)

    def test_cohort_w0_sizes_sum_to_total_users(self):
        py_coh = pd.read_csv(PROCESSED_DIR / "cohort_metrics.csv")
        w0_py = py_coh[(py_coh["cohort_grain"] == "weekly") & (py_coh["period_index"] == 0)]
        assert int(w0_py["cohort_size"].sum()) == EXPECTED_GA4_USERS

        mart_coh = pd.read_csv(MARTS_DIR / "mart_retention_cohorts.csv")
        if "cohort_grain" in mart_coh.columns:
            w0_mart = mart_coh[
                (mart_coh["cohort_grain"] == "weekly") & (mart_coh["period_index"] == 0)
            ]
            assert int(w0_mart["cohort_size"].sum()) == EXPECTED_GA4_USERS


class TestCookieCatsReconciliation:
    """Reconcile Cookie Cats counts and retention rates across raw, DuckDB, dbt, and CSVs."""

    def test_raw_vs_dbt_mart_vs_python_summary(self, cookie_cats_df):
        mart_exp = pd.read_csv(MARTS_DIR / "mart_experiment_summary.csv")
        py_exp = pd.read_csv(PROCESSED_DIR / "cookie_cats_summary.csv")

        mart_all = mart_exp[mart_exp["cohort_scope"] == "all_players"].set_index("experiment_arm")
        py_all = py_exp[py_exp["cohort"] == "itt_full"].set_index("version")

        for arm in ("gate_30", "gate_40"):
            sub = cookie_cats_df[cookie_cats_df["version"] == arm]
            n_raw = len(sub)
            r1_raw = float(sub["retention_1"].mean())
            r7_raw = float(sub["retention_7"].mean())
            avg_rnd_raw = float(sub["sum_gamerounds"].mean())
            zero_raw = int((sub["sum_gamerounds"] == 0).sum())

            assert int(mart_all.loc[arm, "player_count"]) == n_raw
            assert float(mart_all.loc[arm, "retention_1_rate"]) == pytest.approx(r1_raw, abs=1e-5)
            assert float(mart_all.loc[arm, "retention_7_rate"]) == pytest.approx(r7_raw, abs=1e-5)
            assert float(mart_all.loc[arm, "avg_gamerounds"]) == pytest.approx(avg_rnd_raw, abs=1e-3)
            assert int(mart_all.loc[arm, "zero_rounds_players"]) == zero_raw

            assert int(py_all.loc[arm, "n_users"]) == n_raw
            assert float(py_all.loc[arm, "retention_1_rate"]) == pytest.approx(r1_raw, abs=1e-5)
            assert float(py_all.loc[arm, "retention_7_rate"]) == pytest.approx(r7_raw, abs=1e-5)
            assert float(py_all.loc[arm, "gamerounds_mean"]) == pytest.approx(avg_rnd_raw, abs=1e-3)

    def test_duckdb_raw_cookie_cats_matches_csv(self):
        con = _duckdb_con()
        try:
            row_count, distinct_users = con.execute(
                "SELECT COUNT(*), COUNT(DISTINCT userid) FROM raw_cookie_cats"
            ).fetchone()
            assert row_count == 90_189
            assert distinct_users == 90_189
        finally:
            con.close()


class TestTableauAndExcelReconciliation:
    """Verify Tableau extracts and Excel profiling workbook match source outputs."""

    def test_tableau_extracts_match_source_csvs(self):
        if not TABLEAU_EXTRACTS_DIR.exists():
            pytest.skip("tableau/extracts/ not yet created")
        extract_files = sorted(TABLEAU_EXTRACTS_DIR.glob("*.csv"))
        assert extract_files, "No CSV extracts found in tableau/extracts/"

        checked = 0
        for ext in extract_files:
            src = MARTS_DIR / ext.name
            if not src.exists():
                src = PROCESSED_DIR / ext.name
            if src.exists():
                df_ext = pd.read_csv(ext)
                df_src = pd.read_csv(src)
                assert len(df_ext) == len(df_src), f"Row mismatch for {ext.name}"
                assert list(df_ext.columns) == list(df_src.columns), (
                    f"Column mismatch for {ext.name}"
                )
                checked += 1
        assert checked >= 2, f"Expected >=2 Tableau extract comparisons, got {checked}"

    def test_excel_workbook_exists_and_has_sheets(self):
        if not EXCEL_PATH.exists():
            pytest.skip(f"Excel workbook not yet created: {EXCEL_PATH}")
        import openpyxl

        assert EXCEL_PATH.stat().st_size > 10_000
        wb = openpyxl.load_workbook(EXCEL_PATH, read_only=True, data_only=True)
        try:
            assert len(wb.sheetnames) >= 5, f"Too few sheets in workbook: {wb.sheetnames}"
        finally:
            wb.close()

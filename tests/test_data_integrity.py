"""Data integrity tests for GrowthLens raw datasets and manifests."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from tests.conftest import (
    COOKIE_CATS_PATH,
    DB_PATH,
    METADATA_DIR,
    PARQUET_DIR,
    RAW_DIR,
    RAW_GA4_DIR,
    REPO_ROOT,
    load_json,
    sha256_file,
)

EXPECTED_COOKIE_CATS_SHA256 = (
    "5ab54d761fbddcd50de7b88e4eaf7837cba4569474f50c043a4d17ee342c46bd"
)
EXPECTED_COOKIE_CATS_ROWS = 90_189
EXPECTED_COOKIE_CATS_COLS = [
    "userid",
    "version",
    "sum_gamerounds",
    "retention_1",
    "retention_7",
]


class TestCookieCatsIntegrity:
    """Verify Cookie Cats raw A/B test dataset integrity."""

    def test_file_exists_and_non_empty(self):
        assert COOKIE_CATS_PATH.exists(), f"Missing {COOKIE_CATS_PATH}"
        assert COOKIE_CATS_PATH.stat().st_size > 1_000_000

    def test_sha256_matches_manifest_and_expected(self, dataset_manifest):
        actual = sha256_file(COOKIE_CATS_PATH)
        manifest_sha = dataset_manifest["datasets"]["cookie_cats_ab_test"]["sha256"]
        assert actual == EXPECTED_COOKIE_CATS_SHA256
        assert actual == manifest_sha

    def test_row_count_columns_and_uniqueness(self, cookie_cats_df, dataset_manifest):
        manifest_rows = dataset_manifest["datasets"]["cookie_cats_ab_test"]["row_count"]
        assert len(cookie_cats_df) == EXPECTED_COOKIE_CATS_ROWS
        assert len(cookie_cats_df) == manifest_rows
        assert list(cookie_cats_df.columns) == EXPECTED_COOKIE_CATS_COLS
        assert cookie_cats_df["userid"].is_unique, "Duplicate userids found in Cookie Cats"
        assert cookie_cats_df.isna().sum().sum() == 0, "Unexpected NULLs in Cookie Cats"

    def test_valid_groups_and_booleans(self, cookie_cats_df):
        assert set(cookie_cats_df["version"].unique()) == {"gate_30", "gate_40"}
        assert cookie_cats_df["sum_gamerounds"].min() >= 0
        assert set(cookie_cats_df["retention_1"].unique()) == {True, False}
        assert set(cookie_cats_df["retention_7"].unique()) == {True, False}


class TestGA4Integrity:
    """Verify GA4 e-commerce dataset files, manifest metadata, and date coverage."""

    def test_ga4_acquired_and_manifest_updated(self, dataset_manifest):
        ga4_meta = dataset_manifest["datasets"]["ga4_ecommerce"]
        assert ga4_meta.get("status") == "ACQUIRED", (
            f"GA4 status is {ga4_meta.get('status')!r}, expected 'ACQUIRED'"
        )
        assert ga4_meta.get("row_count") and ga4_meta["row_count"] > 0

    def test_ga4_files_exist_on_disk(self):
        ga4_files = list(RAW_GA4_DIR.glob("*.parquet")) + list(RAW_GA4_DIR.glob("*.csv"))
        parquet_files = list(PARQUET_DIR.glob("*.parquet"))
        all_files = [f for f in ga4_files + parquet_files if f.stat().st_size > 0]
        assert all_files, (
            f"No non-empty GA4 data files found in {RAW_GA4_DIR} or {PARQUET_DIR}"
        )

    def test_ga4_manifest_checksums_if_present(self, dataset_manifest):
        ga4_manifest_path = METADATA_DIR / "ga4_acquisition_manifest.json"
        checked = 0
        if ga4_manifest_path.exists():
            gm = load_json(ga4_manifest_path)
            for list_key in ("chunks", "files"):
                entries = gm.get(list_key)
                if isinstance(entries, list):
                    for entry in entries:
                        rel_path = entry.get("local_path") or entry.get("path") or entry.get("file")
                        expected_sha = entry.get("sha256")
                        if rel_path and expected_sha:
                            p = REPO_ROOT / rel_path
                            assert p.exists(), f"Manifest file missing: {p}"
                            assert sha256_file(p) == expected_sha, f"SHA-256 mismatch: {p}"
                            checked += 1
                elif isinstance(entries, dict):
                    for rel_path, entry in entries.items():
                        if isinstance(entry, dict) and entry.get("sha256"):
                            p = REPO_ROOT / rel_path
                            assert p.exists(), f"Manifest file missing: {p}"
                            assert sha256_file(p) == entry["sha256"], f"SHA-256 mismatch: {p}"
                            checked += 1

        ga4_meta = dataset_manifest["datasets"]["ga4_ecommerce"]
        for chunk in ga4_meta.get("chunks", []):
            rel_path = chunk.get("path") or chunk.get("local_path")
            expected_sha = chunk.get("sha256")
            if rel_path and expected_sha:
                p = REPO_ROOT / rel_path
                assert p.exists(), f"Dataset manifest chunk missing: {p}"
                assert sha256_file(p) == expected_sha, f"SHA-256 mismatch: {p}"
                checked += 1

        assert checked >= 3, f"Expected >=3 GA4 SHA-256 checksum checks, got {checked}"

    def test_ga4_date_coverage_and_row_count_in_duckdb(self, dataset_manifest):
        if not DB_PATH.exists():
            pytest.skip(f"DuckDB database not yet built: {DB_PATH}")
        import duckdb

        con = duckdb.connect(str(DB_PATH), read_only=True)
        try:
            tables = {row[0] for row in con.execute("SHOW TABLES").fetchall()}
            ga4_table = next(
                (t for t in ("raw_ga4_events", "ga4_events") if t in tables), None
            )
            assert ga4_table is not None, f"No raw GA4 table found in DuckDB. Tables: {tables}"

            cols = {
                row[0].lower()
                for row in con.execute(f"DESCRIBE {ga4_table}").fetchall()
            }
            date_col = "event_date" if "event_date" in cols else None
            assert date_col is not None, f"No event_date column in {ga4_table}: {cols}"

            row_count, min_dt, max_dt = con.execute(
                f"SELECT COUNT(*), MIN({date_col})::VARCHAR, MAX({date_col})::VARCHAR FROM {ga4_table}"
            ).fetchone()
            assert row_count > 100_000, f"Unexpectedly low GA4 row count: {row_count}"

            manifest_rows = dataset_manifest["datasets"]["ga4_ecommerce"].get("row_count")
            if manifest_rows:
                assert row_count == manifest_rows, (
                    f"DuckDB {ga4_table} row count ({row_count}) != manifest ({manifest_rows})"
                )

            min_compact = min_dt.replace("-", "")[:8]
            max_compact = max_dt.replace("-", "")[:8]
            assert min_compact == "20201101", f"Expected start 20201101, got {min_dt}"
            assert max_compact == "20210131", f"Expected end 20210131, got {max_dt}"
        finally:
            con.close()


class TestDatasetGovernance:
    """Ensure governance flags and strict separation of GA4 and Cookie Cats."""

    def test_governance_flags_true(self, dataset_manifest):
        gov = dataset_manifest.get("data_governance", {})
        assert gov.get("no_synthetic_data") is True
        assert gov.get("no_fabricated_records") is True
        assert gov.get("ga4_and_experiment_independent") is True
        assert gov.get("credentials_not_committed") is True
        assert gov.get("no_paid_billing_activated") is True

    def test_no_placeholder_raw_csvs_nonempty_confusion(self):
        legacy_placeholders = [
            "ab_experiment.csv",
            "orders.csv",
            "user_events.csv",
            "users.csv",
        ]
        # Verify none contain synthetic data; if any exist, they should remain 0 bytes or be removed.
        for name in legacy_placeholders:
            p = RAW_DIR / name
            if p.exists():
                assert p.stat().st_size == 0, (
                    f"Unexpected data in legacy placeholder file {p} ({p.stat().st_size} bytes)"
                )

    def test_cookie_cats_and_ga4_user_ids_not_joined_in_marts(self):
        if not DB_PATH.exists():
            pytest.skip(f"DuckDB database not yet built: {DB_PATH}")
        import duckdb

        con = duckdb.connect(str(DB_PATH), read_only=True)
        try:
            tables = [row[0] for row in con.execute("SHOW TABLES").fetchall()]
            exp_tables = [t for t in tables if "cookie" in t.lower() or "experiment" in t.lower()]
            assert exp_tables, "Expected at least one Cookie Cats / experiment table in DuckDB"
            for t in exp_tables:
                cols = {r[0].lower() for r in con.execute(f"DESCRIBE {t}").fetchall()}
                assert "user_pseudo_id" not in cols, (
                    f"Experiment table {t} unexpectedly contains GA4 user_pseudo_id!"
                )
        finally:
            con.close()

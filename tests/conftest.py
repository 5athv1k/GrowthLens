"""Shared fixtures and path helpers for the GrowthLens QA test suite."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = REPO_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
RAW_EXPERIMENTS_DIR = RAW_DIR / "experiments"
RAW_GA4_DIR = RAW_DIR / "ga4"
METADATA_DIR = DATA_DIR / "metadata"
PARQUET_DIR = DATA_DIR / "parquet"
PROCESSED_DIR = DATA_DIR / "processed"
MARTS_DIR = DATA_DIR / "marts"
DB_PATH = REPO_ROOT / "database" / "growthlens.duckdb"
SQL_DIR = REPO_ROOT / "sql"
SCRIPTS_DIR = REPO_ROOT / "scripts"
DBT_DIR = REPO_ROOT / "analytics_engineering"
EXCEL_PATH = REPO_ROOT / "excel" / "growthlens_data_profiling_and_eda.xlsx"
TABLEAU_EXTRACTS_DIR = REPO_ROOT / "tableau" / "extracts"
COOKIE_CATS_PATH = RAW_EXPERIMENTS_DIR / "cookie_cats.csv"


def sha256_file(path: Path, chunk_size: int = 1024 * 1024) -> str:
    """Compute SHA-256 hex digest of a file."""
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_json(path: Path) -> dict:
    """Load and parse a JSON file."""
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


@pytest.fixture(scope="session")
def repo_root() -> Path:
    return REPO_ROOT


@pytest.fixture(scope="session")
def dataset_manifest() -> dict:
    manifest_path = METADATA_DIR / "dataset_manifest.json"
    assert manifest_path.exists(), f"Missing dataset manifest: {manifest_path}"
    return load_json(manifest_path)


@pytest.fixture(scope="session")
def cookie_cats_df():
    import pandas as pd

    assert COOKIE_CATS_PATH.exists(), f"Missing Cookie Cats dataset: {COOKIE_CATS_PATH}"
    return pd.read_csv(COOKIE_CATS_PATH)

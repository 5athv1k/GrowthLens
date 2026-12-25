#!/usr/bin/env python3
"""
inspect_schemas.py - Inspect acquired datasets without analytical transformation.

Performs limited metadata checks: file names, row counts, column names,
data types, nullability, and representative samples. Does NOT perform
comprehensive exploratory analysis, missing-value treatment, or
outlier analysis.

Safe to run on acquired data only. Does not modify source files.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

RAW_DIR = Path("data/raw")
METADATA_DIR = Path("data/metadata")


def inspect_csv(path: Path) -> dict:
    """Inspect a CSV file: columns, dtypes, nulls, row count, sample."""
    if path.stat().st_size == 0:
        return {
            "file": str(path),
            "row_count": 0,
            "column_count": 0,
            "columns": {},
            "sample": [],
            "empty_placeholder": True,
        }
    df = pd.read_csv(path)
    info = {
        "file": str(path),
        "row_count": len(df),
        "column_count": len(df.columns),
        "columns": {},
        "sample": df.head(3).to_dict(orient="records"),
    }
    for col in df.columns:
        info["columns"][col] = {
            "dtype": str(df[col].dtype),
            "null_count": int(df[col].isna().sum()),
            "null_pct": round(float(df[col].isna().mean() * 100), 2),
            "unique_count": int(df[col].nunique()),
        }
    return info


def inspect_parquet(path: Path) -> dict:
    """Inspect a Parquet file: columns, dtypes, row count, sample."""
    df = pd.read_parquet(path)
    info = {
        "file": str(path),
        "row_count": len(df),
        "column_count": len(df.columns),
        "columns": {},
        "sample": df.head(3).to_dict(orient="records"),
    }
    for col in df.columns:
        info["columns"][col] = {
            "dtype": str(df[col].dtype),
            "null_count": int(df[col].isna().sum()),
            "null_pct": round(float(df[col].isna().mean() * 100), 2),
            "unique_count": int(df[col].nunique()),
        }
    return info


def main() -> None:
    METADATA_DIR.mkdir(parents=True, exist_ok=True)
    results = {}

    # Inspect all CSV files in raw/experiments
    experiments_dir = RAW_DIR / "experiments"
    if experiments_dir.exists():
        results["experiments"] = {}
        for csv_file in sorted(experiments_dir.glob("*.csv")):
            results["experiments"][csv_file.name] = inspect_csv(csv_file)

    # Inspect all Parquet files in raw/ga4
    ga4_dir = RAW_DIR / "ga4"
    if ga4_dir.exists():
        results["ga4"] = {}
        for parquet_file in sorted(ga4_dir.glob("*.parquet")):
            results["ga4"][parquet_file.name] = inspect_parquet(parquet_file)

    # Also inspect raw root-level CSVs (existing placeholders)
    results["raw_root"] = {}
    for csv_file in sorted(RAW_DIR.glob("*.csv")):
        results["raw_root"][csv_file.name] = inspect_csv(csv_file)

    output_path = METADATA_DIR / "schema_inspection_report.json"
    with open(output_path, "w") as f:
        json.dump(results, f, indent=2)

    print(json.dumps(results, indent=2))
    print(f"\n[REPORT] Written to {output_path}")


if __name__ == "__main__":
    main()

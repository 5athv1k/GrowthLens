#!/usr/bin/env python3
"""
acquire_ga4.py - Acquire GA4 e-commerce sample data from BigQuery Sandbox.

Performs read-only queries against
`bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
in monthly chunks with dry-run byte estimates before execution.
Uses PyArrow directly (via BigQuery Storage API) to preserve exact nested
schemas and avoid slow pandas object conversion.

No paid billing is activated. BigQuery Sandbox is used.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq
from google.cloud import bigquery

PROJECT_ID = os.environ.get("GOOGLE_CLOUD_PROJECT", "radiant-octane-471913-t2")
LOCATION = "US"
DATASET_ID = "ga4_obfuscated_sample_ecommerce"
TABLE_PATTERN = "events_*"
MAX_BYTES_PER_CHUNK = 2_000_000_000  # 2 GB safety limit per monthly chunk
MAX_BYTES_TOTAL = 5_000_000_000      # 5 GB total safety limit

MONTHLY_CHUNKS = [
    ("202011", "20201101", "20201130"),
    ("202012", "20201201", "20201231"),
    ("202101", "20210101", "20210131"),
]

REPO_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = REPO_ROOT / "data" / "raw" / "ga4"
METADATA_DIR = REPO_ROOT / "data" / "metadata"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def dry_run_query(client: bigquery.Client, sql: str) -> dict:
    """Run a dry run to estimate bytes processed without executing."""
    job_config = bigquery.QueryJobConfig(dry_run=True, use_query_cache=False)
    job = client.query(sql, job_config=job_config)
    return {
        "bytes_processed": int(job.total_bytes_processed or 0),
        "bytes_billed": int(job.total_bytes_billed or 0),
    }


def list_event_tables(client: bigquery.Client) -> list[str]:
    tables = list(client.list_tables(f"bigquery-public-data.{DATASET_ID}"))
    return sorted(t.table_id for t in tables if t.table_id.startswith("events_"))


def acquire_chunk(
    client: bigquery.Client,
    label: str,
    start_date: str,
    end_date: str,
    skip_existing: bool = True,
) -> dict:
    """Acquire one monthly chunk of GA4 events as Snappy-compressed Parquet."""
    output_path = RAW_DIR / f"ga4_events_{label}.parquet"

    sql = f"""
    SELECT *
    FROM `bigquery-public-data.{DATASET_ID}.{TABLE_PATTERN}`
    WHERE _TABLE_SUFFIX BETWEEN '{start_date}' AND '{end_date}'
    """

    estimate = dry_run_query(client, sql)
    print(
        f"[{label}] Dry run: {estimate['bytes_processed']:,} bytes "
        f"({estimate['bytes_processed'] / 1e9:.3f} GB)"
    )

    if estimate["bytes_processed"] > MAX_BYTES_PER_CHUNK:
        raise RuntimeError(
            f"[{label}] Estimated bytes ({estimate['bytes_processed']:,}) "
            f"exceed per-chunk safety limit ({MAX_BYTES_PER_CHUNK:,})."
        )

    if skip_existing and output_path.exists() and output_path.stat().st_size > 0:
        print(f"[{label}] Existing file found at {output_path}; verifying...")
        table = pq.read_table(output_path)
        elapsed_sec = 0.0
    else:
        t0 = time.time()
        print(f"[{label}] Executing read-only BigQuery query ({start_date}..{end_date})...")
        job = client.query(sql)
        # Convert directly to PyArrow table (preserves nested structs/lists, fast)
        try:
            table = job.to_arrow(create_bqstorage_client=True)
        except Exception as e:
            print(f"[{label}] BQ Storage client fallback ({e}); using REST arrow...")
            table = job.to_arrow(create_bqstorage_client=False)

        pq.write_table(table, output_path, compression="snappy")
        elapsed_sec = round(time.time() - t0, 2)
        print(
            f"[{label}] Saved {table.num_rows:,} rows, {table.num_columns} cols "
            f"to {output_path} in {elapsed_sec}s"
        )

    dates_col = table.column("event_date")
    unique_dates = pc.unique(dates_col).to_pylist()
    unique_dates_sorted = sorted(d for d in unique_dates if d is not None)
    size_bytes = output_path.stat().st_size
    checksum = sha256_file(output_path)

    return {
        "month": label,
        "date_range": {"start": start_date, "end": end_date},
        "local_path": str(output_path.relative_to(REPO_ROOT)),
        "row_count": int(table.num_rows),
        "column_count": int(table.num_columns),
        "distinct_event_dates": len(unique_dates_sorted),
        "min_event_date": unique_dates_sorted[0] if unique_dates_sorted else None,
        "max_event_date": unique_dates_sorted[-1] if unique_dates_sorted else None,
        "size_bytes": int(size_bytes),
        "size_mb": round(size_bytes / (1024 * 1024), 2),
        "sha256": checksum,
        "dry_run_bytes_processed": estimate["bytes_processed"],
        "elapsed_seconds": elapsed_sec,
        "compression": "snappy",
    }


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    METADATA_DIR.mkdir(parents=True, exist_ok=True)

    print(f"Using GCP project: {PROJECT_ID} (location={LOCATION}, BigQuery Sandbox read-only)")
    client = bigquery.Client(project=PROJECT_ID, location=LOCATION)

    event_tables = list_event_tables(client)
    print(
        f"Discovered {len(event_tables)} event tables: "
        f"{event_tables[0]} .. {event_tables[-1]}"
    )

    chunk_results: list[dict] = []
    total_dry_run_bytes = 0

    for label, start_date, end_date in MONTHLY_CHUNKS:
        res = acquire_chunk(client, label, start_date, end_date, skip_existing=True)
        total_dry_run_bytes += res["dry_run_bytes_processed"]
        if total_dry_run_bytes > MAX_BYTES_TOTAL:
            raise RuntimeError(
                f"Total dry-run bytes ({total_dry_run_bytes:,}) exceed limit ({MAX_BYTES_TOTAL:,})."
            )
        chunk_results.append(res)

    total_rows = sum(c["row_count"] for c in chunk_results)
    total_size_bytes = sum(c["size_bytes"] for c in chunk_results)
    total_dates = sum(c["distinct_event_dates"] for c in chunk_results)
    all_min = min(c["min_event_date"] for c in chunk_results if c["min_event_date"])
    all_max = max(c["max_event_date"] for c in chunk_results if c["max_event_date"])

    manifest = {
        "dataset": f"bigquery-public-data.{DATASET_ID}",
        "table_pattern": TABLE_PATTERN,
        "project_id": PROJECT_ID,
        "location": LOCATION,
        "billing_tier": "sandbox",
        "read_only": True,
        "table_count": len(event_tables),
        "date_range": {"start": all_min, "end": all_max},
        "distinct_event_dates": total_dates,
        "total_row_count": total_rows,
        "total_size_bytes": total_size_bytes,
        "total_size_mb": round(total_size_bytes / (1024 * 1024), 2),
        "total_dry_run_bytes_processed": total_dry_run_bytes,
        "acquired_at_utc": datetime.now(timezone.utc).isoformat(),
        "format": "parquet (pyarrow, snappy)",
        "chunks": chunk_results,
    }

    manifest_path = METADATA_DIR / "ga4_acquisition_manifest.json"
    with open(manifest_path, "w") as f:
        json.dump(manifest, f, indent=2)

    print("\n=== GA4 ACQUISITION COMPLETE ===")
    print(f"Total rows: {total_rows:,}")
    print(f"Total dates: {total_dates} ({all_min} .. {all_max})")
    print(f"Total size: {manifest['total_size_mb']} MB ({total_size_bytes:,} bytes)")
    print(f"Manifest: {manifest_path}")


if __name__ == "__main__":
    main()

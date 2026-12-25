#!/usr/bin/env python3
"""
acquire_experiment.py - Acquire the Cookie Cats A/B test dataset.

Downloads the Cookie Cats dataset from a public GitHub mirror,
verifies its SHA-256 checksum, and records acquisition metadata.

No authentication required. No synthetic data is generated.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import requests

SOURCE_URL = (
    "https://raw.githubusercontent.com/"
    "ryanschaub/Mobile-Games-A-B-Testing-with-Cookie-Cats/"
    "master/cookie_cats.csv"
)
EXPECTED_SHA256 = (
    "5ab54d761fbddcd50de7b88e4eaf7837cba4569474f50c043a4d17ee342c46bd"
)

RAW_DIR = Path("data/raw/experiments")
METADATA_DIR = Path("data/metadata")
OUTPUT_FILENAME = "cookie_cats.csv"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    METADATA_DIR.mkdir(parents=True, exist_ok=True)

    output_path = RAW_DIR / OUTPUT_FILENAME

    # Skip re-download if file exists with matching checksum
    if output_path.exists():
        existing_checksum = sha256_file(output_path)
        if existing_checksum == EXPECTED_SHA256:
            print(f"[SKIP] {output_path} already exists with verified checksum.")
        else:
            print(
                f"[WARN] {output_path} exists but checksum mismatch. "
                f"Expected {EXPECTED_SHA256}, got {existing_checksum}. Re-downloading.",
                file=sys.stderr,
            )
    else:
        print(f"[DOWNLOAD] Fetching from {SOURCE_URL}")
        try:
            response = requests.get(SOURCE_URL, timeout=120)
            response.raise_for_status()
        except requests.RequestException as exc:
            print(f"[ERROR] Download failed: {exc}", file=sys.stderr)
            sys.exit(1)

        with open(output_path, "wb") as f:
            f.write(response.content)
        print(f"[DOWNLOAD] Saved to {output_path}")

    # Verify checksum
    actual_checksum = sha256_file(output_path)
    if actual_checksum != EXPECTED_SHA256:
        print(
            f"[ERROR] Checksum verification failed.\n"
            f"  Expected: {EXPECTED_SHA256}\n"
            f"  Actual:   {actual_checksum}",
            file=sys.stderr,
        )
        sys.exit(1)

    # Count rows
    row_count = 0
    with open(output_path, "r") as f:
        for _ in f:
            row_count += 1
    row_count -= 1  # subtract header

    size_bytes = output_path.stat().st_size

    # Record acquisition metadata
    manifest = {
        "dataset": "Cookie Cats A/B Test",
        "source_url": SOURCE_URL,
        "original_source": (
            "Kaggle: Mobile Games A/B Testing with Cookie Cats (DataCamp project 184)"
        ),
        "developer": "Tactile Entertainment",
        "acquired_at_utc": datetime.now(timezone.utc).isoformat(),
        "local_path": str(output_path),
        "size_bytes": size_bytes,
        "sha256": actual_checksum,
        "row_count": row_count,
        "columns": ["userid", "version", "sum_gamerounds", "retention_1", "retention_7"],
        "authentication_required": False,
        "synthetic_data": False,
    }

    manifest_path = METADATA_DIR / "experiment_acquisition_manifest.json"
    with open(manifest_path, "w") as f:
        json.dump(manifest, f, indent=2)

    print(f"[VERIFIED] SHA-256: {actual_checksum}")
    print(f"[ROWS] {row_count:,} data rows")
    print(f"[SIZE] {size_bytes:,} bytes")
    print(f"[MANIFEST] Written to {manifest_path}")
    print("[SUCCESS] Cookie Cats dataset acquired and verified.")


if __name__ == "__main__":
    main()

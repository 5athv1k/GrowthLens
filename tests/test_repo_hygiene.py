"""Repository hygiene, security, script integrity, and SQL lint checks."""

from __future__ import annotations

import re
import shutil
import subprocess
import sys
from pathlib import Path

from tests.conftest import REPO_ROOT, SCRIPTS_DIR, SQL_DIR

SKIP_DIRS = {".venv", "__pycache__", ".pytest_cache", ".git", "target", "dbt_packages", "logs"}

FORBIDDEN_SECRET_FILENAMES = {
    ".env",
    ".env.local",
    "credentials.json",
    "service_account.json",
    "gcp-credentials.json",
}
FORBIDDEN_SECRET_SUFFIXES = {".key", ".pem", ".secret", ".p12", ".pfx"}

SECRET_CONTENT_PATTERNS = [
    re.compile(r"-----BEGIN (?:RSA |EC |DSA )?PRIVATE KEY-----"),
    re.compile(r"AIza[0-9A-Za-z\-_]{35}"),  # Google API key
    re.compile(r"\"type\"\s*:\s*\"service_account\""),
    re.compile(r"AKIA[0-9A-Z]{16}"),  # AWS access key
]


def _iter_repo_files(root: Path):
    for p in root.rglob("*"):
        if any(part in SKIP_DIRS for part in p.parts):
            continue
        if p.is_file():
            yield p


class TestSecurityAndHygiene:
    """Verify no credentials or secret patterns exist in the repository."""

    def test_no_credential_files_present(self):
        offenders = []
        for p in _iter_repo_files(REPO_ROOT):
            if p.name in FORBIDDEN_SECRET_FILENAMES or p.suffix in FORBIDDEN_SECRET_SUFFIXES:
                offenders.append(str(p.relative_to(REPO_ROOT)))
        assert not offenders, f"Forbidden credential files found: {offenders}"

    def test_no_hardcoded_secret_patterns_in_code_or_docs(self):
        text_suffixes = {".py", ".sql", ".yml", ".yaml", ".md", ".json", ".toml", ".sh"}
        hits = []
        for p in _iter_repo_files(REPO_ROOT):
            if p.suffix not in text_suffixes or p.stat().st_size > 2_000_000:
                continue
            if p.name == "test_repo_hygiene.py":
                continue
            try:
                content = p.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            for pat in SECRET_CONTENT_PATTERNS:
                if pat.search(content):
                    hits.append((str(p.relative_to(REPO_ROOT)), pat.pattern))
        assert not hits, f"Potential secret patterns found: {hits}"

    def test_gitignore_blocks_secrets_and_venv(self):
        gitignore = (REPO_ROOT / ".gitignore").read_text(encoding="utf-8")
        for token in (".venv/", ".env", "*.key", "*.pem", "service_account.json", "credentials.json"):
            assert token in gitignore, f".gitignore missing required pattern: {token}"


class TestScriptsAndSQL:
    """Verify scripts and SQL files are non-empty, syntactically valid, and lint-clean."""

    def test_no_empty_python_scripts(self):
        py_files = sorted(SCRIPTS_DIR.glob("*.py"))
        assert py_files, f"No Python scripts found in {SCRIPTS_DIR}"
        empty = [p.name for p in py_files if p.stat().st_size == 0]
        assert not empty, f"Empty Python scripts found: {empty}"

    def test_no_empty_sql_files(self):
        sql_files = sorted(SQL_DIR.glob("*.sql"))
        assert sql_files, f"No SQL files found in {SQL_DIR}"
        empty = [p.name for p in sql_files if p.stat().st_size == 0]
        assert not empty, f"Empty SQL files found: {empty}"

    def test_python_scripts_compile(self):
        py_files = sorted(SCRIPTS_DIR.glob("*.py"))
        venv_py = REPO_ROOT / ".venv" / "bin" / "python"
        py_bin = str(venv_py) if venv_py.exists() else sys.executable
        res = subprocess.run(
            [py_bin, "-m", "py_compile", *map(str, py_files)],
            capture_output=True,
            text=True,
        )
        assert res.returncode == 0, f"Python compile errors:\n{res.stderr}"

    def test_sqlfluff_lint_passes(self):
        venv_sqlfluff = REPO_ROOT / ".venv" / "bin" / "sqlfluff"
        sqlfluff_bin = str(venv_sqlfluff) if venv_sqlfluff.exists() else (shutil.which("sqlfluff") or "sqlfluff")
        cmd = [sqlfluff_bin, "lint", "sql/"]
        res = subprocess.run(
            cmd,
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
        )
        assert res.returncode == 0, (
            f"sqlfluff lint failed (exit {res.returncode}):\n{res.stdout}\n{res.stderr}"
        )

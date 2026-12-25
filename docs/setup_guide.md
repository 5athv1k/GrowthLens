# GrowthLens - Setup Guide

Product Growth & Experimentation Analytics - Development Environment

## 1. Overview

This guide documents the reproducible, industry-oriented analytics engineering environment for the GrowthLens project. It covers local tooling only. No business models, synthetic data, dashboards, or paid cloud resources are created here.

## 2. Environment inspected

| Item | Value |
|------|-------|
| Project root | `~/Desktop/GrowthLens` |
| macOS | 27.0 (Build 26A428) |
| CPU architecture | arm64 (Apple Silicon) |
| Python | 3.12.4 |
| pip | 26.3.1 |
| Homebrew | 7.0.20 |
| Git | 2.54.0 (Apple Git-157) |

Python 3.12 was reused. An isolated virtual environment was created at `.venv` using `python3.12 -m venv .venv`. System Python was not modified and no `sudo pip` was used.

## 3. Directory structure (added)

Existing files and folders were preserved. The following were added:

```
GrowthLens/
├── analytics_engineering/
│   ├── models/
│   │   ├── staging/
│   │   ├── intermediate/
│   │   └── marts/
│   ├── macros/
│   ├── tests/
│   ├── seeds/
│   └── dbt_project.yml
├── database/
├── data/parquet/
├── scripts/
├── tests/
├── config/
├── .github/workflows/
├── .env.example
├── .sqlfluff
├── Makefile
└── requirements.lock.txt
```

Existing `data/raw`, `data/processed`, `sql/`, `notebooks/`, `docs/`, etc. were left untouched.

## 4. Python dependencies

`requirements.txt` was configured with stable, Python 3.12-compatible version ranges and installed into `.venv`. A reproducible lock file was generated with `pip freeze > requirements.lock.txt`.

Installed package versions:

| Package | Version |
|---------|---------|
| pandas | 2.3.3 |
| numpy | 2.0.2 |
| scipy | 1.18.1 |
| statsmodels | 0.14.6 |
| matplotlib | 3.11.2 |
| seaborn | 0.13.2 |
| jupyterlab | 4.7.0 |
| ipykernel | 6.31.0 |
| duckdb | 1.5.6 |
| pyarrow | 17.0.0 |
| google-cloud-bigquery | 3.47.2 |
| google-cloud-bigquery-storage | 2.44.0 |
| db-dtypes | 1.9.0 |
| openpyxl | 3.1.5 |
| pandera | 0.20.4 |
| pytest | 8.4.2 |
| sqlfluff | 3.5.0 |

To reinstall from the lock file in a fresh venv:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.lock.txt
```

Or from `requirements.txt` (ranges, resolves latest compatible):

```bash
pip install -r requirements.txt
```

## 5. dbt (data build tool)

A stable, isolated dbt setup was installed with `pipx` into a dedicated virtual environment (not the project `.venv`), following the current official documentation:

```bash
brew install pipx
pipx install dbt-duckdb --include-deps --python /opt/anaconda3/bin/python3.12
```

Versions:

| Tool | Version |
|------|---------|
| dbt Core | 1.12.8 |
| dbt-duckdb adapter | 1.12.0 |

The `dbt` executable is exposed at `~/.local/bin/dbt` (pipx-managed, isolated from the project venv).

### dbt project initialization

The dbt project was initialized under `analytics_engineering/` with `dbt_project.yml` (config-version 2, profile `growthlens`). The model directories `staging/`, `intermediate/`, `marts/` exist but are intentionally empty - no fabricated models or business data were created.

### DuckDB profile

`~/.dbt/profiles.yml` was configured for local DuckDB:

```yaml
growthlens:
  target: dev
  outputs:
    dev:
      type: duckdb
      path: /path/to/GrowthLens/database/growthlens.duckdb
      threads: 4
```

The local analytical database file will be created at `database/growthlens.duckdb` on first use. Validate with:

```bash
dbt debug --project-dir analytics_engineering --profiles-dir ~/.dbt
```

## 6. Configuration files added

- `.sqlfluff` - SQLFluff config, default dialect `duckdb` (local analytical SQL).
- `.env.example` - environment variable template. Copy to `.env` locally; never commit `.env`. No credentials are stored here.
- `Makefile` - targets for `setup`, `install`, `validate`, `test`, `lint`, `dbt-debug`, `jupyter-kernel`, `clean`.
- `.github/workflows/ci.yml` - GitHub Actions offline validation (install deps, SQLFluff lint, pytest, `pip check`). No cloud resources, no credentials.
- `.gitignore` - rules for `.venv`, `__pycache__`, dbt `target/`, DuckDB `*.duckdb`, credentials (`*.json` keys, `.env`), large datasets, `.DS_Store`, Jupyter checkpoints.
- `requirements.lock.txt` - reproducible pinned dependency list.

## 7. Jupyter kernel

Registered a user-level kernel so the environment is usable from JupyterLab:

```bash
.venv/bin/python -m ipykernel install --user --name growthlens --display-name "GrowthLens (Python 3.12)"
```

Kernel spec installed at `~/Library/Jupyter/kernels/growthlens`. Launch JupyterLab with `.venv/bin/jupyter lab` and select the "GrowthLens (Python 3.12)" kernel.

## 8. Google Cloud / BigQuery (manual setup required)

BigQuery read-only connectivity was NOT completed because it requires interactive authentication. Complete these steps manually:

1. Open Google Cloud Console (console.cloud.google.com).
2. Create a project named `growthlens-analytics` (subject to ID availability).
3. Enable the BigQuery API and use the BigQuery Sandbox (do NOT activate a paid billing account).
4. Locate the public dataset `bigquery-public-data.ga4_obfuscated_sample_ecommerce`.
5. Check the dataset location and your IAM permissions (read access to the public dataset is typically granted to all authenticated users).
6. For Python authentication, run `gcloud auth application-default login` only if you need programmatic access. Do NOT create or commit service account keys.
7. Test read-only connectivity with a minimal, cost-controlled query (e.g. `SELECT COUNT(*) FROM bigquery-public-data.ga4_obfuscated_sample_ecommerce.* LIMIT 1`).
8. Use query dry runs and processed-byte estimates before executing; set query quota controls to avoid unexpected costs.

BigQuery Sandbox restrictions apply (storage and query limits without billing). Use DuckDB as the local transformation and testing environment where necessary.

## 9. Web platforms (verify access manually)

Verify existing access to:
- Google BigQuery
- Tableau Public
- Excel Online
- Kaggle
- GitHub

Use existing accounts. Do not create accounts, enable subscriptions, or upload data. Tableau Public may receive validated CSV extracts from analytical data marts in a later phase.

## 10. Data quality and automation foundations

- Pandera schema validation: `pandera` installed; configure schemas in `config/` or `tests/`.
- dbt data quality tests: place test SQL/YAML in `analytics_engineering/tests/`.
- pytest: test suite in `tests/`; run `make test`.
- SQLFluff: dialect `duckdb`; run `make lint`.
- GitHub Actions: `.github/workflows/ci.yml` runs offline validation on push/PR.
- Jupyter kernel: registered as `growthlens`.
- Makefile: see `make help` for available commands.

## 11. Known limitations

- BigQuery read-only connectivity requires manual `gcloud` authentication and is not yet verified.
- dbt is installed via pipx (isolated); ensure `~/.local/bin` is on your `PATH` to use the `dbt` command directly.
- No models, seeds, seeds data, or business metrics have been created (by design).
- No paid cloud resources were provisioned.

## 12. Reproducibility

1. Clone or copy the project tree.
2. `python3.12 -m venv .venv && source .venv/bin/activate`
3. `pip install -r requirements.lock.txt`
4. `brew install pipx && pipx install dbt-duckdb --include-deps --python /opt/anaconda3/bin/python3.12`
5. Copy `.env.example` to `.env` and fill in local-only values (do not commit).
6. `make validate` to confirm imports, SQLFluff, pytest, and dbt debug.

## 13. Smoke test results

| Check | Status |
|-------|--------|
| Python imports (pandas, numpy, scipy, statsmodels, matplotlib, seaborn, duckdb, pyarrow, pandera, sqlfluff, jupyterlab, ipykernel, pytest, openpyxl, db_dtypes, google-cloud-bigquery, google-cloud-bigquery-storage) | Passed |
| DuckDB query execution (`SELECT 1`) | Passed |
| dbt debug (project + DuckDB profile + connection) | Passed |
| SQLFluff availability (3.5.0) | Passed |
| pytest availability (8.4.2) | Passed |
| Jupyter kernel `growthlens` registered | Passed |
| BigQuery read-only connectivity | Not tested (requires manual auth) |

## 14. Post-Setup Status (Updated)

- **BigQuery authentication & GA4 acquisition:** COMPLETE (read-only BigQuery Sandbox, project `radiant-octane-471913-t2`, no paid billing). All 3 monthly Snappy Parquet files (`4,295,584` rows) verified in `data/raw/ga4/`.
- **Local BI tool:** `Tableau Public (Apple silicon).app` is installed in `/Applications`. See [`tableau/TABLEAU_BUILD_GUIDE.md`](../tableau/TABLEAU_BUILD_GUIDE.md) for manual `.twbx`/Tableau Public assembly instructions, or open [`tableau/portfolio_preview.html`](../tableau/portfolio_preview.html) directly in any browser for an immediate interactive preview of all 5 dashboards.

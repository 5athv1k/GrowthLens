# GrowthLens - Experiment Dataset Selection

Comparative evaluation of publicly available randomized experiment datasets for the GrowthLens A/B testing case study.

## 1. Evaluation Criteria

Each candidate dataset was evaluated against 10 criteria:

| # | Criterion | Description |
|---|---|---|
| 1 | Verified source and provenance | Dataset comes from a documented, traceable source |
| 2 | Evidence of randomized treatment assignment | Treatment/control assignment is explicitly random |
| 3 | Clearly defined control and treatment groups | Two (or more) distinct groups with clear labels |
| 4 | Available outcome variables | At least one measurable outcome per unit |
| 5 | Adequate sample size | Sufficient rows for statistical hypothesis testing |
| 6 | Suitability for statistical testing | Binary/continuous outcomes appropriate for t-tests, z-tests, etc. |
| 7 | Data quality and completeness | Low missingness, well-documented schema |
| 8 | Documented experiment context | Purpose, intervention, and timeframe documented |
| 9 | Permitted educational/portfolio use | License allows reuse for learning and portfolio projects |
| 10 | Reasonable storage/compute requirements | File size manageable on local hardware |

## 2. Candidate Datasets Evaluated

### Candidate A: Cookie Cats Mobile Game A/B Test

| Attribute | Value |
|---|---|
| Source | Kaggle: Mobile Games A/B Testing with Cookie Cats (DataCamp project 184); public GitHub mirror |
| Developer | Tactile Entertainment |
| Format | CSV |
| Size | ~2.7 MB (compressed: smaller) |
| Rows | 90,189 players |
| Columns | userid, version, sum_gamerounds, retention_1, retention_7 |
| Control group | gate_30 (gate at level 30) |
| Treatment group | gate_40 (gate at level 40) |
| Intervention | First game gate moved from level 30 to level 40 |
| Randomization unit | Individual player (userid) |
| Outcome metrics | retention_1 (day-1 retention), retention_7 (day-7 retention), sum_gamerounds (rounds in first 14 days) |
| License | Public dataset used for education; not proprietary studio production data |
| Download method | Direct HTTPS (no authentication required) |

**Criterion evaluation:**
1. Verified source: PASS (Kaggle + GitHub mirror, documented)
2. Randomized assignment: PASS (explicitly documented as random assignment)
3. Control/treatment groups: PASS (gate_30 vs gate_40)
4. Outcome variables: PASS (retention_1, retention_7, sum_gamerounds)
5. Adequate sample size: PASS (90,189 players)
6. Statistical testing suitability: PASS (binary retention outcomes, continuous rounds)
7. Data quality: PASS (no missing values in key columns, documented schema)
8. Experiment context: PASS (well-documented gate-moving experiment)
9. Educational use: PASS (widely used in data science education)
10. Storage/compute: PASS (2.7 MB, trivial on local hardware)

### Candidate B: Criteo Uplift Prediction Dataset (CRITEO-UPLIFTv2)

| Attribute | Value |
|---|---|
| Source | Criteo AI Lab (ailab.criteo.com) |
| Format | CSV (gzipped) |
| Size | ~311 MB compressed (~3.5 GB uncompressed) |
| Rows | ~14,000,000 |
| Columns | f0-f11 (anonymized features), treatment, conversion, visit, exposure |
| Control group | treatment = 0 |
| Treatment group | treatment = 1 |
| Intervention | Online advertising exposure (incrementality tests) |
| Randomization unit | User cookie |
| Outcome metrics | visit (binary), conversion (binary) |
| License | Creative Commons BY-SA 4.0 |
| Download method | Direct HTTP from go.criteo.net |

**Criterion evaluation:**
1. Verified source: PASS (Criteo AI Lab, peer-reviewed paper)
2. Randomized assignment: PASS (incrementality tests / RCTs)
3. Control/treatment groups: PASS (treatment flag)
4. Outcome variables: PASS (visit, conversion)
5. Adequate sample size: PASS (14M rows)
6. Statistical testing suitability: PARTIAL (binary outcomes, but massive scale makes trivial significance likely)
7. Data quality: PARTIAL (features anonymized as f0-f11, values randomly projected)
8. Experiment context: PASS (documented in paper and repo)
9. Educational use: PASS (CC BY-SA 4.0)
10. Storage/compute: FAIL (311 MB compressed, 3.5 GB uncompressed; excessive for a portfolio project)

### Candidate C: Hillstrom Email Marketing Dataset (considered but not fully evaluated)

| Attribute | Value |
|---|---|
| Source | Kevin Hillstrom (MineThatData) |
| Format | CSV |
| Rows | ~64,000 |
| Known issue | Not a pure A/B test (multiple treatment arms, observational elements) |

Not selected due to complexity of treatment arms and less clean randomization structure compared to Cookie Cats.

## 3. Comparison Summary

| Criterion | Cookie Cats | Criteo Upliftv2 |
|---|---|---|
| Verified source | PASS | PASS |
| Randomized assignment | PASS | PASS |
| Control/treatment groups | PASS | PASS |
| Outcome variables | PASS | PASS |
| Adequate sample size | PASS | PASS |
| Statistical testing suitability | PASS | PARTIAL |
| Data quality & completeness | PASS | PARTIAL |
| Documented experiment context | PASS | PASS |
| Educational/portfolio use | PASS | PASS |
| Storage/compute requirements | PASS | FAIL |
| **Overall** | **SELECTED** | **REJECTED** |

## 4. Selected Dataset: Cookie Cats

**Selection:** Cookie Cats mobile game A/B test dataset.

**Justification:**
- Meets all 10 evaluation criteria, including reasonable storage requirements (2.7 MB)
- Clear, interpretable experiment: gate moved from level 30 to level 40, measuring impact on retention
- Binary outcome variables (retention_1, retention_7) suitable for straightforward hypothesis testing (two-proportion z-test)
- Continuous outcome (sum_gamerounds) suitable for t-test / Mann-Whitney U test
- 50/50 split between control and treatment (approximately 45k each), ideal for sample ratio mismatch checks
- No authentication required for download
- Documented provenance from DataCamp project 184 / Tactile Entertainment
- Widely used in data science education, appropriate for portfolio demonstration

**Original research question:** Does moving the first gate in Cookie Cats from level 30 to level 40 improve player retention (day 1 and day 7) and game engagement (sum of game rounds in first 14 days)?

**Experiment design:** Randomized controlled trial. Each new player was randomly assigned to either gate_30 (control, gate at level 30) or gate_40 (treatment, gate at level 40) at install time. Players were observed for 14 days after install.

**Intervention:** Relocation of the first progression gate from level 30 to level 40. The gate enforces a wait or in-app purchase to continue playing.

**Randomization unit:** Individual player (userid).

**Outcome metrics:**
- Primary: retention_7 (did the player return 7 days after install?)
- Secondary: retention_1 (day-1 retention), sum_gamerounds (total rounds in first 14 days)

**Observation window:** First 14 days after install.

**Local file:** `data/raw/experiments/cookie_cats.csv`
**SHA-256:** 5ab54d761fbddcd50de7b88e4eaf7837cba4569474f50c043a4d17ee342c46bd
**Row count:** 90,189

## 5. Independence Guarantee

The Cookie Cats experiment dataset is a standalone case study. It is:
- From a different company (Tactile Entertainment) than the GA4 data (Google Merchandise Store)
- A different domain (mobile gaming vs. e-commerce)
- Never joined with GA4 data
- Analyzed independently for experimentation methodology demonstration

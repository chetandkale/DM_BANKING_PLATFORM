# Banking Data Platform

Production-structured reference implementation of an end-to-end banking data pipeline:

**MySQL 8 (OLTP ledger) -> S3 (Parquet) -> Snowflake (Bronze/Silver/Gold) -> dbt Core -> Snowpark ML -> Apache Airflow**,
with dynamic data masking, row-level jurisdiction security, key-pair auth, SLA monitoring and incident alerting.

Derived from the *End-to-End Snowflake Banking Data Pipeline Implementation Guide* (SKTM Academy, v2.4); every
correction made while productionizing it is listed in [`docs/guide-deviations.md`](docs/guide-deviations.md).

```mermaid
flowchart LR
  MY[(MySQL ledger)] -->|extract| S3[(S3 Parquet)] -->|Snowpipe| B[Bronze] -->|dbt| S[Silver] -->|dbt| G[Gold]
  G --> ML[Snowpark: AML features + fraud ML] --> G
  AF{{Airflow 15 min}} -.-> MY & B & S & G & ML
```

## Repository layout
```
.
├── airflow/                 # DAGs, Dockerfile, provider requirements          (M16-M18)
├── dbt/banking_analytics/   # Medallion models, tests, macros, docs             (M5-M11, M20-M21)
├── infra/
│   ├── aws/                 # IAM / S3 notification policy templates             (M2)
│   ├── mysql/               # Ledger DDL, seed data, binlog config               (M1)
│   └── snowflake/           # Ordered, idempotent account bootstrap scripts      (M3, M4, M22)
├── snowpark/                # Stored procedure / UDF handlers + deploy SQL        (M14, M15)
├── src/banking_platform/    # Installable package: ingestion, Snowpark, alerting  (M2, M12, M13, M19)
├── tests/                   # Unit + integration tests
├── docs/                    # Architecture, runbook, ADRs, go-live checklist       (M23, M24)
├── scripts/                 # Bootstrap / deploy helpers
└── .github/                 # CI, dbt deploy pipeline, templates, CODEOWNERS
```
Full module-to-path table: [`docs/module-map.md`](docs/module-map.md).

## Quick start (local, no cloud)
```bash
cp .env.example .env            # fill in values; never commit
make install                    # deps + pre-commit hooks
make up                         # MySQL 8 with ROW binlogs, seeded
make lint test                  # ruff + yamllint + unit tests
make dbt-parse                  # validates the dbt project offline
```

## Deploying to Snowflake (dev account first)
```bash
# 1. AWS: create bucket + IAM role  (infra/aws/README.md)
# 2. Account objects (roles, warehouses, DB, integration, Bronze, grants, policies, service users)
make snowflake-bootstrap        # needs SNOWFLAKE_CONNECTION, AWS_ROLE_ARN, DATA_LAKE_BUCKET, ... (see script)
# 3. Point S3 ObjectCreated events at the Snowpipe SQS ARN (SHOW PIPES -> notification_channel)
# 4. dbt
cd dbt/banking_analytics && cp profiles.yml.example ~/.dbt/profiles.yml && dbt deps && dbt build
dbt run-operation apply_governance_policies
# 5. Snowpark objects
make deploy-snowpark
# 6. Airflow image + DAG
make airflow-image
```

## Pipeline behaviour
| Stage | Guarantee |
|---|---|
| Extract | Read-only, no locks; deterministic S3 key per window => idempotent retries |
| Snowpipe | Sensor confirms each file is `Loaded` before dbt starts |
| dbt | Dedup by latest ingestion; incremental MERGE with 24 h lookback; tests gate promotion |
| ML | Features: true trailing-30-day windows. Fraud model trained on 30 d, scores latest hour, alerts de-duplicated |
| Governance | Masking on SSN/account number; row access by jurisdiction; policies re-attached after rebuilds |
| Ops | 3 retries w/ exponential backoff, 25-min SLA, Slack + PagerDuty on final failure |

## Validation status (honest)
Verified in CI-equivalent runs: `ruff` clean, 28 unit tests (extractor against mocked S3, fraud model,
vectorized UDF logic, session pool, alerting), Airflow DAG import/shape tests on Airflow 2.10.5, and
`dbt parse` on dbt-core 1.12 / Snowflake adapter (zero warnings).
**Not executed here (needs real accounts):** Snowflake DDL/Snowpipe/policies, dbt runs, Snowpark
procedures, S3 -> SQS wiring, and MySQL container boot. Run the dev-account steps above and the
[go-live checklist](docs/go-live-checklist.md) before trusting any of it with production data.

## Documentation
[Architecture](docs/architecture.md) · [Runbook](docs/runbook.md) · [Go-live checklist](docs/go-live-checklist.md) ·
[Deviations from source guide](docs/guide-deviations.md) · [ADRs](docs/adr/) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md)

## License
[MIT](LICENSE)

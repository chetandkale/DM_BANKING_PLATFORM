# Deviations from the source implementation guide

This repository starts from the *End-to-End Snowflake Banking Data Pipeline Implementation Guide*
(SKTM Academy, v2.4). While turning the listings into runnable, reviewable code, the following
issues were corrected. Each is also called out in a code comment where it applies.

| # | Module | Guide | Here | Why |
|---|---|---|---|---|
| 1 | M1 | `accounts` had no change timestamp; type comment listed `WIRE` | Added `accounts.updated_at`; CHECK constraints; `WIRE_IN`/`WIRE_OUT` | Watermark extraction of mutable balances; matches dbt sign logic |
| 2 | M2 | Local temp file, `utcnow()`, key by wall-clock | In-memory buffer, deterministic window key, explicit Parquet schema, read-only session | Idempotent retries; no ambiguous timestamp mapping; no read locks |
| 3 | M3/M4 | `CREATE OR REPLACE` on warehouses/tables/pipes/integration | `IF NOT EXISTS` | A re-run must not destroy raw data |
| 4 | M4 | `METADATA$FILENAME` as a column `DEFAULT` | Selected inside the `COPY` transformation | Not valid as a column default |
| 5 | M4/M6 | Only transactions ingested, yet `stg_accounts` / `stg_customers` are used | Bronze tables, pipes and staging models for accounts and customers | Gold fact joins would otherwise have no source |
| 6 | M5 | One `incremental`/`unique_key=transaction_id` default for all marts | Per-model materialization; custom `generate_schema_name` | Dims/360 are not keyed by `transaction_id`; schema names land in Medallion schemas |
| 7 | M6 | Dedup ordered by `executed_at DESC` | Ordered by ingestion time first | `executed_at` is identical across versions of a transaction |
| 8 | M8 | Incremental filter `>= MAX(executed_at)` | Lookback window (`fct_lookback_hours`) + MERGE | Late-arriving rows were skipped |
| 9 | M10 | Test selected `b.customer_id` from a model without it | Joins `stg_accounts` for `customer_id` | Query would not compile |
| 10 | M13 | "30-day" window had no frame (all-time cumulative) | Real trailing 30-day RANGE frame over epoch seconds | Feature meaning matched its name |
| 11 | M14 | Model fit and scored on the same 1-hour slice; alerts re-inserted on every overlapping run; `FRAUD_ALERTS_QUEUE` undefined | Train on 30 days, score lookback, de-duplicate alerts, DDL added | Otherwise ~3 % of rows are flagged by construction |
| 12 | M15 | Scalar `pd.Series` signature, no `@vectorized` | `@vectorized(input=pd.DataFrame)` | Per-argument Series is not the vectorized API |
| 13 | M17 | Placeholder lambda; `SnowflakeSensor` import; `schedule_interval`; `SnowflakeOperator` | Real extractor, `PythonSensor` on `COPY_HISTORY`, `schedule`, `SQLExecuteQueryOperator`, isolated dbt venv | Task did nothing; sensor class does not exist in the provider; deprecations |
| 14 | M18 | `sla_miss_callback` placed in `default_args` | Set on the DAG | Airflow ignores it inside `default_args` |
| 15 | M20/M21 | Policies applied once by hand | Applied by an idempotent dbt macro after every run | `CREATE OR REPLACE TABLE` drops policy associations |
| 16 | M20/M21 | Policy roles never created; `CURRENT_ROLE()` only | Roles created; `IS_ROLE_IN_SESSION`; pipeline roles exempt from row filtering | Policies referenced roles that did not exist; hierarchy-aware checks |
| 17 | M22 | `BANKING_ANALYTICS_ROLE` inherited `BANKING_DBT_ROLE` (write + `DELETE`) | BI roles inherit read-only reader role; no `DELETE`; dedicated ML/orchestrator roles | Least privilege |

## Known limitations (documented, not hidden)
- Running balance in `int_account_ledger` assumes the ledger holds full account history (opening balance 0);
  `assert_ledger_reconciles_to_account_balance` surfaces violations as warnings.
- `int_account_ledger` is a full-rebuild table each run. Fine at demo scale; convert to incremental
  with partition-level recompute when per-account history grows large.
- SSN is shipped to Snowflake and protected by masking. A stricter design would tokenize at extraction.
- SQL/Snowpark objects that need a live Snowflake account were reviewed but not executed in CI; see README "Validation status".

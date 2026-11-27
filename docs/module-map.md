# Module map (guide modules <-> repository <-> project plan)

| # | Module | Location in this repo |
|---|---|---|
| M1 | MySQL ledger schema | `infra/mysql/01_core_ledger.sql`, `my.cnf`, `02_seed_data.sql` |
| M2 | Ingestion transport | `src/banking_platform/ingestion/extract_ledger_to_s3.py`, `infra/aws/` |
| M3 | Snowflake infrastructure | `infra/snowflake/02_warehouses_database.sql`, `03_storage_integration.sql` |
| M4 | Bronze + Snowpipe | `infra/snowflake/04_bronze_landing.sql` |
| M5 | dbt project & profile | `dbt/banking_analytics/dbt_project.yml`, `profiles.yml.example`, `packages.yml` |
| M6 | Silver staging | `dbt/banking_analytics/models/staging/` |
| M7 | Silver intermediate | `dbt/banking_analytics/models/intermediate/int_account_ledger.sql` |
| M8 | Gold marts | `dbt/banking_analytics/models/marts/` |
| M9 | Generic tests | `models/**/_*.yml` |
| M10 | Singular tests | `dbt/banking_analytics/tests/` |
| M11 | Docs & lineage | `make dbt-docs`; published by `deploy-dbt.yml` |
| M12 | Snowpark session pool | `src/banking_platform/snowpark/session_pool.py` |
| M13 | AML feature store | `src/banking_platform/snowpark/aml_feature_store.py`, `snowpark/sql/01_*.sql` |
| M14 | Fraud stored procedure | `snowpark/procedures/fraud_detection.py`, `snowpark/sql/02_*.sql`, `infra/snowflake/06_ml_objects.sql` |
| M15 | Vectorized credit-risk UDF | `snowpark/udfs/credit_risk.py`, `snowpark/sql/03_*.sql` |
| M16 | Airflow environment | `airflow/Dockerfile`, `airflow/requirements.txt` |
| M17 | Master DAG | `airflow/dags/dag_banking_pipeline.py` |
| M18 | SLA & retries | `src/banking_platform/alerting/sla_watchdog.py`, DAG `default_args` |
| M19 | Slack / PagerDuty callbacks | `src/banking_platform/alerting/slack_notifier.py`, `pagerduty.py` |
| M20 | Dynamic data masking | `infra/snowflake/07_masking_policies.sql`, `macros/apply_governance_policies.sql` |
| M21 | Row access policies | `infra/snowflake/08_row_access_policy.sql`, same macro |
| M22 | RBAC & service principals | `infra/snowflake/01_rbac_roles.sql`, `05_grants.sql`, `09_service_users.sql` |
| M23 | SRE circuit breakers & runbook | `docs/runbook.md` |
| M24 | Go-live sign-off | `docs/go-live-checklist.md` |

# Snowflake infrastructure (ordered, idempotent scripts)

Run in numeric order with the [Snowflake CLI](https://docs.snowflake.com/en/developer-guide/snowflake-cli).
Template variables use the `<% name %>` syntax and are passed with `-D`:

```bash
snow sql -c banking_prod -f infra/snowflake/03_storage_integration.sql \
  -D "aws_role_arn=arn:aws:iam::<AWS_ACCOUNT_ID>:role/SnowflakeBankingS3Role" \
  -D "data_lake_bucket=<DATA_LAKE_BUCKET>"
```

`make snowflake-bootstrap` runs the whole sequence from environment variables.

| Script | Run as | Module | Purpose |
|---|---|---|---|
| `01_rbac_roles.sql` | SECURITYADMIN | M22 | Role hierarchy (no privileges yet) |
| `02_warehouses_database.sql` | SYSADMIN / ACCOUNTADMIN | M3 | 3 warehouses, resource monitor, `BANKING_DW`, Bronze/Silver/Gold schemas |
| `03_storage_integration.sql` | ACCOUNTADMIN | M3 | S3 storage integration |
| `04_bronze_landing.sql` | SYSADMIN | M4 | Stage, raw tables, auto-ingest Snowpipes |
| `05_grants.sql` | SECURITYADMIN | M22 | Least-privilege grants + future grants |
| `06_ml_objects.sql` | SYSADMIN | M13/M14 | ML code stage, `FRAUD_ALERTS_QUEUE` |
| `07_masking_policies.sql` | SYSADMIN | M20 | Dynamic data masking policies (definitions) |
| `08_row_access_policy.sql` | SYSADMIN | M21 | Jurisdiction row access policy (definition) |
| `09_service_users.sql` | SECURITYADMIN | M22 | Key-pair service users |

**Policy attachment** happens in dbt (`macros/apply_governance_policies.sql`) because dbt
rebuilds tables with `CREATE OR REPLACE`, which would otherwise silently drop policy
associations. See `docs/adr/0004-governance-policies-attached-by-dbt.md`.

Scripts deliberately use `IF NOT EXISTS` rather than `CREATE OR REPLACE` for stateful
objects (tables, pipes, warehouses, integrations) so a re-run can never destroy data.

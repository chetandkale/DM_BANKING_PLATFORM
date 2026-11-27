# Architecture

```mermaid
flowchart LR
  subgraph OLTP
    MY[(MySQL 8.0 ledger<br/>ROW binlog + GTID)]
  end
  subgraph AWS
    S3[(S3 data lake<br/>SSE-KMS Parquet)]
    SQS[[SQS notification]]
  end
  subgraph Snowflake["Snowflake (BANKING_DW)"]
    B[BRONZE_LANDING<br/>RAW_* VARIANT]
    S[SILVER_CLEANSED<br/>stg_* / int_*]
    G[GOLD_ANALYTICS<br/>fct / dim / 360<br/>AML_FEATURE_STORE]
    ML[Snowpark procedures / UDF]
  end
  AF{{Airflow 2.x<br/>every 15 min}}
  MY -- "high-watermark extract (read-only)" --> S3
  S3 -- ObjectCreated --> SQS --> B
  B -- dbt --> S -- dbt --> G
  G --> ML --> G
  AF -. orchestrates .-> MY
  AF -. sensor / dbt / CALL .-> Snowflake
  G -- "masking + row access policies" --> BI[BI / analysts]
```

## Data flow (per 15-minute run)
1. **Extract** - `[interval_start, interval_end)` slice of transactions, accounts and customers -> Parquet on S3 (idempotent key).
2. **Short-circuit** if no table had new rows.
3. **Wait** for Snowpipe `COPY_HISTORY` to show each file as `Loaded` (reschedule-mode sensor, 10 min timeout).
4. **dbt run** -> **dbt test**. A failed assertion halts the DAG, so Gold is not promoted and ML never scores bad data.
5. **Apply governance policies** (masking + row access) - idempotent post-run macro.
6. **Snowpark**: rebuild AML features, then run Isolation Forest inference into `FRAUD_ALERTS_QUEUE`.

## Compute isolation
| Warehouse | Size | Used by |
|---|---|---|
| `BANKING_LOAD_WH` | X-Small | maintenance / manual loads |
| `BANKING_DBT_TRANSFORM_WH` | Small | dbt, orchestrator queries |
| `BANKING_ANALYTICS_WH` | Medium, 1-3 clusters | BI + Snowpark ML |

## Security model
- Key-pair auth for every service principal; no passwords or secrets in git.
- Role hierarchy: readers -> analytics -> persona roles; `BANKING_DBT_ROLE` and `BANKING_ML_ROLE` are writers and are **not** inherited by BI roles.
- Masking on `DIM_CUSTOMERS.TAX_IDENTIFIER_SSN`, `DIM_ACCOUNTS.ACCOUNT_NUMBER`; row access on `FCT_DAILY_TRANSACTIONS` by residence country.
- Pipeline roles are exempt from row filtering so incremental jobs never silently skip rows.

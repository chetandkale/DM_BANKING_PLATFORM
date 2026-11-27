# SRE runbook (Module 23)

The pipeline **fails open**: if ingestion or tests fail, consumers keep reading the last conformed
Gold snapshot (reads are never blocked) while the on-call engineer is paged. Nothing in this
pipeline may lock accounts or stall OLTP transactions.

## Incident matrix
| Failure domain | Trigger | Detection | Mitigation |
|---|---|---|---|
| Snowpipe ingestion lag | latency > 30 min | sensor timeout, `SYSTEM$PIPE_STATUS` | Verify SQS notification on bucket; `ALTER PIPE <pipe> REFRESH;` for missed files |
| dbt test breach | any assertion fails | `test_dbt_integrity_assertions` fails -> Slack + PagerDuty | Gold is **not** promoted; data steward triages `dbt test --store-failures`, fixes source/model, re-runs DAG |
| Warehouse concurrency spike | queue time > 60 s | Snowflake `WAREHOUSE_LOAD_HISTORY` | Analytics WH multi-cluster (`MAX_CLUSTER_COUNT = 3`); raise size if sustained |
| Source extraction lag | high-watermark delta > 1 h | extract task SLA miss (25 min) | Clear + re-run failed intervals (backfill below); check MySQL replica lag |
| PII exposure suspected | any | access review / alert | Re-run `apply_governance_policies`; check `POLICY_REFERENCES`; page security owner |

## Recovering a missed interval (backfill)
Extraction keys are deterministic per window, so re-running is safe (same S3 key; Snowpipe de-duplicates
by file name for 14 days, so for >14 days use `COPY ... FORCE` into a staging table and merge).
```bash
airflow dags backfill banking_ledger_pipeline_master \
  --start-date 2026-11-27T10:00:00 --end-date 2026-11-27T12:00:00 --reset-dagruns
```
dbt staging deduplicates on `transaction_id` (latest ingestion wins), so replays are idempotent.

## Manual pipe refresh
```sql
SELECT SYSTEM$PIPE_STATUS('BANKING_DW.BRONZE_LANDING.PIPE_INGEST_BANKING_TXN');
ALTER PIPE BANKING_DW.BRONZE_LANDING.PIPE_INGEST_BANKING_TXN REFRESH;
```

## Escalation
1. Slack `#banking-pipeline-incidents` (automatic).
2. PagerDuty -> on-call data steward (automatic, deduplicated per task+run).
3. Security owner for any governance/PII incident.

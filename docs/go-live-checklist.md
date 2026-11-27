# Production go-live sign-off matrix (Module 24)

| Subsystem | Gate | How to verify | Owner | Status |
|---|---|---|---|---|
| MySQL ingestion | Extraction < 45 s, zero read locks | Airflow task duration; `SHOW ENGINE INNODB STATUS` shows no lock waits from `svc_extractor` | Data Engineer | [ ] |
| Snowpipe loading | Bronze within 60 s of S3 drop | `COPY_HISTORY` `LAST_LOAD_TIME` - S3 `LastModified` | Data Engineer | [ ] |
| dbt models | 100 % generic + singular tests pass | `dbt build --target prod` exit 0 | QA | [ ] |
| Snowpark ML | Feature store + Isolation Forest run in-database | `CALL SP_REFRESH_AML_FEATURES()`, `CALL SP_DETECT_FRAUD_TRANSACTIONS(1, 30)` succeed | Data Engineer | [ ] |
| Airflow | DAG completes 15-min runs with retry policy | 24 h of green runs, SLA misses = 0 | DevOps | [ ] |
| Governance | SSN / account number masked for non-compliance roles | Run verification queries below as each persona role | Architect | [ ] |
| Security | RBAC access review; no `DELETE` on Gold; key-pair only | `SHOW GRANTS`, `SHOW USERS` | Architect | [ ] |
| Alerting | Slack + PagerDuty fire on forced failure | Trigger a test failure in QA | DevOps | [ ] |

## Governance verification
```sql
USE ROLE US_BANKING_ANALYST;
SELECT DISTINCT RESIDENCE_COUNTRY FROM BANKING_DW.GOLD_ANALYTICS.FCT_DAILY_TRANSACTIONS;  -- only 'US'
USE ROLE BANKING_ANALYST;
SELECT CUSTOMER_ID, TAX_IDENTIFIER_SSN FROM BANKING_DW.GOLD_ANALYTICS.DIM_CUSTOMERS LIMIT 5;  -- XXX-XX-####
USE ROLE BANKING_READER_ROLE;
SELECT ACCOUNT_NUMBER FROM BANKING_DW.GOLD_ANALYTICS.DIM_ACCOUNTS LIMIT 5;  -- ****-****-####
```

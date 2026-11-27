# AWS prerequisites

Provision these before running `infra/snowflake/03_storage_integration.sql`.
Replace every `<PLACEHOLDER>`; do not commit real account IDs or ARNs.

| Resource | Purpose |
|---|---|
| S3 bucket `<DATA_LAKE_BUCKET>` | Parquet landing zone (`banking_raw/`), SSE-KMS encrypted, public access blocked, versioning on |
| IAM role `SnowflakeBankingS3Role` | Assumed by Snowflake storage integration (trust policy below) |
| S3 event notification | `s3:ObjectCreated:*` on prefix `banking_raw/` -> the Snowpipe SQS ARN from `SHOW PIPES` |
| IAM user/role for extractor | `s3:PutObject` on `banking_raw/*` only (see `extractor-policy.json`) |

## Trust relationship (two-step)
1. Create the role with a placeholder trust policy.
2. Run the storage integration script, then `DESC INTEGRATION S3_BANKING_STAGE_INT`.
3. Copy `STORAGE_AWS_IAM_USER_ARN` and `STORAGE_AWS_EXTERNAL_ID` into `snowflake-trust-policy.json`
   and update the role's trust relationship.

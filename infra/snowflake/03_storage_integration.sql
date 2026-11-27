-- =============================================================================
-- M3 - S3 storage integration (trust relationship: see infra/aws/README.md)
-- =============================================================================
USE ROLE ACCOUNTADMIN;

CREATE STORAGE INTEGRATION IF NOT EXISTS S3_BANKING_STAGE_INT
    TYPE = EXTERNAL_STAGE
    STORAGE_PROVIDER = 'S3'
    ENABLED = TRUE
    STORAGE_AWS_ROLE_ARN = '<% aws_role_arn %>'
    STORAGE_ALLOWED_LOCATIONS = ('s3://<% data_lake_bucket %>/banking_raw/');

GRANT USAGE ON INTEGRATION S3_BANKING_STAGE_INT TO ROLE SYSADMIN;

-- Copy STORAGE_AWS_IAM_USER_ARN and STORAGE_AWS_EXTERNAL_ID into the IAM trust policy.
DESC INTEGRATION S3_BANKING_STAGE_INT;

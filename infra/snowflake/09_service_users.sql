-- =============================================================================
-- M22 - Key-pair service principals (no passwords)
-- Generate keys:  openssl genrsa 2048 | openssl pkcs8 -topk8 -inform PEM -out rsa_key.p8 -nocrypt
--                 openssl rsa -in rsa_key.p8 -pubout -out rsa_key.pub
-- Pass the public key body (without header/footer) as -D rsa_public_key_*=...
-- =============================================================================
USE ROLE SECURITYADMIN;

CREATE USER IF NOT EXISTS SVC_DBT_TRANSFORMER
    TYPE = SERVICE
    RSA_PUBLIC_KEY = '<% rsa_public_key_dbt %>'
    DEFAULT_ROLE = BANKING_DBT_ROLE
    DEFAULT_WAREHOUSE = BANKING_DBT_TRANSFORM_WH
    COMMENT = 'dbt Core service principal';

CREATE USER IF NOT EXISTS SVC_AIRFLOW_ORCHESTRATOR
    TYPE = SERVICE
    RSA_PUBLIC_KEY = '<% rsa_public_key_airflow %>'
    DEFAULT_ROLE = BANKING_ORCHESTRATOR_ROLE
    DEFAULT_WAREHOUSE = BANKING_DBT_TRANSFORM_WH
    COMMENT = 'Airflow orchestrator (sensor, Snowpark procedure calls)';

GRANT ROLE BANKING_DBT_ROLE          TO USER SVC_DBT_TRANSFORMER;
GRANT ROLE BANKING_ORCHESTRATOR_ROLE TO USER SVC_AIRFLOW_ORCHESTRATOR;
GRANT USAGE ON WAREHOUSE BANKING_DBT_TRANSFORM_WH TO ROLE BANKING_ORCHESTRATOR_ROLE;

-- Enforce key-pair auth org-wide with an authentication policy where available.

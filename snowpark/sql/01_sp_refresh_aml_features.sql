-- =============================================================================
-- M13 - Procedure wrapper so Airflow can rebuild the AML feature store in-database.
-- Handler: src/banking_platform/snowpark/aml_feature_store.py (uploaded to the stage).
-- =============================================================================
USE ROLE BANKING_ML_ROLE;
USE DATABASE BANKING_DW;
USE SCHEMA GOLD_ANALYTICS;

CREATE OR REPLACE PROCEDURE SP_REFRESH_AML_FEATURES()
    RETURNS NUMBER
    LANGUAGE PYTHON
    RUNTIME_VERSION = '3.10'
    PACKAGES = ('snowflake-snowpark-python')
    IMPORTS = ('@ML_CODE_STG/aml_feature_store.py')
    HANDLER = 'aml_feature_store.generate_aml_features'
    EXECUTE AS OWNER;

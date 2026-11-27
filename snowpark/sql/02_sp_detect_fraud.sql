-- =============================================================================
-- M14 - Fraud detection stored procedure (handler lives in snowpark/procedures)
-- Deploy:  make deploy-snowpark   (uploads the .py, then runs this file)
-- =============================================================================
USE ROLE BANKING_ML_ROLE;
USE DATABASE BANKING_DW;
USE SCHEMA GOLD_ANALYTICS;

CREATE OR REPLACE PROCEDURE SP_DETECT_FRAUD_TRANSACTIONS(LOOKBACK_HOURS INT, TRAIN_DAYS INT)
    RETURNS VARCHAR
    LANGUAGE PYTHON
    RUNTIME_VERSION = '3.10'
    PACKAGES = ('snowflake-snowpark-python', 'scikit-learn', 'pandas', 'numpy')
    IMPORTS = ('@ML_CODE_STG/fraud_detection.py')
    HANDLER = 'fraud_detection.detect_fraud_anomalies'
    EXECUTE AS OWNER;

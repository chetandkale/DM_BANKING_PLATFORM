-- =============================================================================
-- M15 - Vectorized credit-risk UDF (handler lives in snowpark/udfs)
-- =============================================================================
USE ROLE BANKING_ML_ROLE;
USE DATABASE BANKING_DW;
USE SCHEMA GOLD_ANALYTICS;

CREATE OR REPLACE FUNCTION UDF_CALCULATE_CREDIT_RISK_SCORE(
    gross_amount FLOAT,
    avg_spend    FLOAT,
    large_flag   FLOAT,
    wire_count   INT
)
    RETURNS FLOAT
    LANGUAGE PYTHON
    RUNTIME_VERSION = '3.10'
    PACKAGES = ('pandas', 'numpy')
    IMPORTS = ('@ML_CODE_STG/credit_risk.py')
    HANDLER = 'credit_risk.calculate_risk_batch';

GRANT USAGE ON FUNCTION UDF_CALCULATE_CREDIT_RISK_SCORE(FLOAT, FLOAT, FLOAT, INT)
    TO ROLE BANKING_READER_ROLE;

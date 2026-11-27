-- =============================================================================
-- M13/M14 - ML objects: code stage and the fraud alert queue
-- (the guide's stored procedure writes to FRAUD_ALERTS_QUEUE but never defines it)
-- =============================================================================
USE ROLE BANKING_ML_ROLE;
USE DATABASE BANKING_DW;
USE SCHEMA GOLD_ANALYTICS;

CREATE STAGE IF NOT EXISTS ML_CODE_STG
    DIRECTORY = (ENABLE = TRUE)
    ENCRYPTION = (TYPE = 'SNOWFLAKE_SSE')
    COMMENT = 'Python sources for the fraud stored procedure and credit-risk UDF';

CREATE TABLE IF NOT EXISTS FRAUD_ALERTS_QUEUE (
    ALERT_ID       NUMBER AUTOINCREMENT PRIMARY KEY,
    TXN_ID         VARCHAR(36)   NOT NULL,
    CUSTOMER_ID    VARCHAR(36)   NOT NULL,
    AMOUNT         NUMBER(18, 4) NOT NULL,
    RISK_SCORE     FLOAT         NOT NULL,
    ALERT_CATEGORY VARCHAR(64)   NOT NULL,
    STATUS         VARCHAR(16)   NOT NULL DEFAULT 'OPEN',
    DETECTED_AT    TIMESTAMP_NTZ NOT NULL DEFAULT CURRENT_TIMESTAMP()
) COMMENT = 'Open fraud alerts for the investigations team';

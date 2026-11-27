-- =============================================================================
-- M3 - Compute isolation, database and Medallion schemas
-- =============================================================================
USE ROLE ACCOUNTADMIN;

-- Cost guardrail. Quota is per month; notify at 90%, suspend at 100%.
CREATE RESOURCE MONITOR IF NOT EXISTS BANKING_RM
    WITH CREDIT_QUOTA = <% credit_quota %>
    FREQUENCY = MONTHLY
    START_TIMESTAMP = IMMEDIATELY
    TRIGGERS ON 90 PERCENT DO NOTIFY
             ON 100 PERCENT DO SUSPEND;

USE ROLE SYSADMIN;

CREATE WAREHOUSE IF NOT EXISTS BANKING_LOAD_WH
    WAREHOUSE_SIZE = 'X-SMALL' AUTO_SUSPEND = 60 AUTO_RESUME = TRUE INITIALLY_SUSPENDED = TRUE
    COMMENT = 'Micro-batch loading / ad-hoc bronze maintenance';

CREATE WAREHOUSE IF NOT EXISTS BANKING_DBT_TRANSFORM_WH
    WAREHOUSE_SIZE = 'SMALL' AUTO_SUSPEND = 120 AUTO_RESUME = TRUE INITIALLY_SUSPENDED = TRUE
    COMMENT = 'dbt Silver and Gold transformations';

-- Multi-cluster (Enterprise Edition) to absorb BI concurrency spikes (runbook: queue > 60 s)
CREATE WAREHOUSE IF NOT EXISTS BANKING_ANALYTICS_WH
    WAREHOUSE_SIZE = 'MEDIUM' AUTO_SUSPEND = 300 AUTO_RESUME = TRUE INITIALLY_SUSPENDED = TRUE
    MIN_CLUSTER_COUNT = 1 MAX_CLUSTER_COUNT = 3 SCALING_POLICY = 'STANDARD'
    COMMENT = 'BI dashboards, reporting, Snowpark ML';

USE ROLE ACCOUNTADMIN;
ALTER WAREHOUSE BANKING_LOAD_WH          SET RESOURCE_MONITOR = BANKING_RM;
ALTER WAREHOUSE BANKING_DBT_TRANSFORM_WH SET RESOURCE_MONITOR = BANKING_RM;
ALTER WAREHOUSE BANKING_ANALYTICS_WH     SET RESOURCE_MONITOR = BANKING_RM;

USE ROLE SYSADMIN;
CREATE DATABASE IF NOT EXISTS BANKING_DW
    DATA_RETENTION_TIME_IN_DAYS = 30
    COMMENT = 'Enterprise Banking Data Platform central repository';

CREATE SCHEMA IF NOT EXISTS BANKING_DW.BRONZE_LANDING
    COMMENT = 'Raw, immutable, append-only data from operational sources';
CREATE SCHEMA IF NOT EXISTS BANKING_DW.SILVER_CLEANSED
    COMMENT = 'Conformed, cleansed, deduplicated, normalized models';
CREATE SCHEMA IF NOT EXISTS BANKING_DW.GOLD_ANALYTICS
    COMMENT = 'Dimensional marts and ML feature store tables';

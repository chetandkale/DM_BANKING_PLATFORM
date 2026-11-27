-- =============================================================================
-- M21 - Jurisdictional row access policy DEFINITION (attached by dbt, see ADR-0004)
--
-- Pipeline roles must retain full visibility so dbt MERGE / Snowpark jobs see every
-- row; without them an incremental run would silently skip rows it cannot read.
-- =============================================================================
USE ROLE SYSADMIN;
USE DATABASE BANKING_DW;
USE SCHEMA GOLD_ANALYTICS;

CREATE ROW ACCESS POLICY IF NOT EXISTS RAP_BANKING_JURISDICTION
AS (residence_country VARCHAR) RETURNS BOOLEAN ->
       CURRENT_ROLE() IN ('ACCOUNTADMIN', 'BANKING_DBT_ROLE', 'BANKING_ML_ROLE', 'BANKING_ORCHESTRATOR_ROLE')
    OR IS_ROLE_IN_SESSION('GLOBAL_CHIEF_RISK_OFFICER')
    OR IS_ROLE_IN_SESSION('BANKING_COMPLIANCE_OFFICER')
    OR (IS_ROLE_IN_SESSION('US_BANKING_ANALYST') AND residence_country = 'US')
    OR (IS_ROLE_IN_SESSION('EU_BANKING_ANALYST')  AND residence_country IN ('GB', 'DE', 'FR', 'NL'));

GRANT APPLY ON ROW ACCESS POLICY RAP_BANKING_JURISDICTION TO ROLE BANKING_DBT_ROLE;

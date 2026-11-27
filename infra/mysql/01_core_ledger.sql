-- =============================================================================
-- Module 1 - Core banking ledger (MySQL 8.0.16+)
-- Source of truth for OLTP data. Idempotent: safe to re-run.
-- =============================================================================
CREATE DATABASE IF NOT EXISTS core_banking_ledger
    CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
USE core_banking_ledger;

-- 1. Customers ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS customers (
    customer_id        VARCHAR(36)  PRIMARY KEY,
    first_name         VARCHAR(50)  NOT NULL,
    last_name          VARCHAR(50)  NOT NULL,
    tax_identifier_ssn VARCHAR(11)  NOT NULL UNIQUE,
    kyc_status         VARCHAR(20)  NOT NULL DEFAULT 'VERIFIED',
    risk_rating        VARCHAR(10)  NOT NULL DEFAULT 'LOW',
    residence_country  VARCHAR(2)   NOT NULL DEFAULT 'US',
    created_at         TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at         TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT chk_customers_risk CHECK (risk_rating IN ('LOW', 'MEDIUM', 'HIGH', 'RESTRICTED')),
    INDEX idx_customers_updated (updated_at)
) ENGINE = InnoDB;

-- 2. Accounts ----------------------------------------------------------------
-- updated_at was added to the guide's schema: current_balance mutates, so the
-- high-watermark extractor needs a change timestamp (see docs/guide-deviations.md).
CREATE TABLE IF NOT EXISTS accounts (
    account_id        VARCHAR(36)   PRIMARY KEY,
    customer_id       VARCHAR(36)   NOT NULL,
    account_number    VARCHAR(20)   NOT NULL UNIQUE,
    account_type      VARCHAR(20)   NOT NULL,
    currency          VARCHAR(3)    NOT NULL DEFAULT 'USD',
    current_balance   DECIMAL(18,4) NOT NULL DEFAULT 0.0000,
    available_balance DECIMAL(18,4) NOT NULL DEFAULT 0.0000,
    account_status    VARCHAR(20)   NOT NULL DEFAULT 'ACTIVE',
    opened_at         TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at        TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_accounts_customer FOREIGN KEY (customer_id) REFERENCES customers (customer_id),
    CONSTRAINT chk_accounts_type CHECK (account_type IN ('CHECKING', 'SAVINGS', 'MONEY_MARKET')),
    CONSTRAINT chk_accounts_status CHECK (account_status IN ('ACTIVE', 'DORMANT', 'FROZEN', 'CLOSED')),
    INDEX idx_accounts_updated (updated_at)
) ENGINE = InnoDB;

-- 3. Transaction journal (append-only by convention) ------------------------
-- transaction_type values align with the dbt signed-cashflow logic
-- (the guide's comment listed WIRE; the pipeline distinguishes WIRE_IN / WIRE_OUT).
CREATE TABLE IF NOT EXISTS transactions (
    transaction_id      VARCHAR(36)   PRIMARY KEY,
    account_id          VARCHAR(36)   NOT NULL,
    transaction_type    VARCHAR(20)   NOT NULL,
    amount              DECIMAL(18,4) NOT NULL,
    currency            VARCHAR(3)    NOT NULL DEFAULT 'USD',
    merchant_category   VARCHAR(50),
    channel             VARCHAR(20)   NOT NULL,
    destination_routing VARCHAR(20),
    transaction_status  VARCHAR(20)   NOT NULL DEFAULT 'SETTLED',
    executed_at         TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_txn_account FOREIGN KEY (account_id) REFERENCES accounts (account_id),
    CONSTRAINT chk_txn_type CHECK (transaction_type IN
        ('DEPOSIT', 'WITHDRAWAL', 'WIRE_IN', 'WIRE_OUT', 'POS_DEBIT', 'FEE', 'REFUND')),
    CONSTRAINT chk_txn_channel CHECK (channel IN ('MOBILE', 'ATM', 'BRANCH', 'WEB', 'ACH')),
    CONSTRAINT chk_txn_amount CHECK (amount > 0),
    INDEX idx_txn_exec (executed_at),
    INDEX idx_account_exec (account_id, executed_at)
) ENGINE = InnoDB;

-- 4. Least-privilege extractor user ------------------------------------------
-- Replace the password out-of-band (secrets manager); never commit real values.
-- CREATE USER IF NOT EXISTS 'svc_extractor'@'%' IDENTIFIED BY '<from-secrets-manager>';
-- GRANT SELECT ON core_banking_ledger.* TO 'svc_extractor'@'%';

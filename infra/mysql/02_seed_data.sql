-- =============================================================================
-- Local/dev seed data ONLY. Never run against production.
-- Balances are consistent with the ledger rows (opening balance = 0).
-- =============================================================================
USE core_banking_ledger;

INSERT IGNORE INTO customers (customer_id, first_name, last_name, tax_identifier_ssn, risk_rating, residence_country) VALUES
 ('c0000000-0000-0000-0000-000000000001', 'Asha',  'Verma',   '900-11-0001', 'LOW',    'US'),
 ('c0000000-0000-0000-0000-000000000002', 'Liam',  'Becker',  '900-11-0002', 'MEDIUM', 'DE'),
 ('c0000000-0000-0000-0000-000000000003', 'Chloe', 'Martin',  '900-11-0003', 'HIGH',   'FR');

INSERT IGNORE INTO accounts (account_id, customer_id, account_number, account_type, current_balance, available_balance) VALUES
 ('a0000000-0000-0000-0000-000000000001', 'c0000000-0000-0000-0000-000000000001', '100000000001', 'CHECKING', 1250.0000, 1250.0000),
 ('a0000000-0000-0000-0000-000000000002', 'c0000000-0000-0000-0000-000000000002', '100000000002', 'SAVINGS',  5000.0000, 5000.0000),
 ('a0000000-0000-0000-0000-000000000003', 'c0000000-0000-0000-0000-000000000003', '100000000003', 'CHECKING',  200.0000,  200.0000);

INSERT IGNORE INTO transactions
 (transaction_id, account_id, transaction_type, amount, merchant_category, channel, executed_at) VALUES
 ('t0000000-0000-0000-0000-000000000001', 'a0000000-0000-0000-0000-000000000001', 'DEPOSIT',    2000.0000, NULL,        'BRANCH', NOW() - INTERVAL 3 HOUR),
 ('t0000000-0000-0000-0000-000000000002', 'a0000000-0000-0000-0000-000000000001', 'POS_DEBIT',   750.0000, 'GROCERY',   'MOBILE', NOW() - INTERVAL 2 HOUR),
 ('t0000000-0000-0000-0000-000000000003', 'a0000000-0000-0000-0000-000000000002', 'DEPOSIT',    5000.0000, NULL,        'ACH',    NOW() - INTERVAL 2 HOUR),
 ('t0000000-0000-0000-0000-000000000004', 'a0000000-0000-0000-0000-000000000003', 'WIRE_IN',    1200.0000, NULL,        'WEB',    NOW() - INTERVAL 90 MINUTE),
 ('t0000000-0000-0000-0000-000000000005', 'a0000000-0000-0000-0000-000000000003', 'WIRE_OUT',   1000.0000, NULL,        'WEB',    NOW() - INTERVAL 30 MINUTE);

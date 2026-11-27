-- M7: signed cashflows and cumulative running balance per account.
-- ASSUMPTION: running balance starts from 0 at the first ledger row, i.e. the ledger
-- contains the account's full history (no opening balance). Reconcile against
-- stg_accounts.current_balance with the `assert_ledger_reconciles_to_account_balance`
-- test before enabling it as a blocking gate on historical-partial data.
with staged_txns as (
    select * from {{ ref('stg_transactions') }}
),

signed_movements as (
    select
        transaction_id,
        account_id,
        transaction_type,
        channel,
        merchant_category,
        transaction_status,
        executed_at,
        case
            when transaction_type in ('DEPOSIT', 'REFUND', 'WIRE_IN') then amount
            when transaction_type in ('WITHDRAWAL', 'POS_DEBIT', 'WIRE_OUT', 'FEE') then -amount
            else 0.0000
        end as net_cashflow_amount,
        amount as gross_transaction_amount
    from staged_txns
    where transaction_status = 'SETTLED'
),

running_balances as (
    select
        *,
        sum(net_cashflow_amount) over (
            partition by account_id
            order by executed_at asc, transaction_id asc
            rows between unbounded preceding and current row
        ) as running_ledger_balance
    from signed_movements
)

select
    transaction_id,
    account_id,
    transaction_type,
    channel,
    merchant_category,
    executed_at,
    gross_transaction_amount,
    net_cashflow_amount,
    running_ledger_balance,
    current_timestamp() as curated_at
from running_balances

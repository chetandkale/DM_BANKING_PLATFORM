-- Reconciliation: latest running balance must equal the account's current_balance.
-- Severity is `warn` because it only holds when the ledger holds the full history.
{{ config(severity='warn') }}

with latest as (
    select account_id, running_ledger_balance
    from {{ ref('int_account_ledger') }}
    qualify row_number() over (partition by account_id order by executed_at desc, transaction_id desc) = 1
)

select
    l.account_id,
    l.running_ledger_balance,
    a.current_balance
from latest l
join {{ ref('stg_accounts') }} a on l.account_id = a.account_id
where l.running_ledger_balance <> a.current_balance

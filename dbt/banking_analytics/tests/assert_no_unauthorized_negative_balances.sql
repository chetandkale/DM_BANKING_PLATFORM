-- M10: fail if any ACTIVE checking/savings account dips below the overdraft limit.
-- (The guide selected `b.customer_id` from the ledger, which has no such column; the
--  customer is resolved through the accounts staging model instead.)
select
    b.account_id,
    a.customer_id,
    a.account_type,
    b.running_ledger_balance,
    b.executed_at
from {{ ref('int_account_ledger') }} b
join {{ ref('stg_accounts') }} a on b.account_id = a.account_id
where a.account_type in ('CHECKING', 'SAVINGS')
  and a.account_status = 'ACTIVE'
  and b.running_ledger_balance < {{ var('overdraft_limit') }}

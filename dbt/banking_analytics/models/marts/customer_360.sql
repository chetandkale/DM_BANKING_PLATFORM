-- M8: one row per customer with account and 30-day activity roll-ups.
with customers as (select * from {{ ref('dim_customers') }}),
accounts as (select * from {{ ref('dim_accounts') }}),
txns as (select * from {{ ref('fct_daily_transactions') }}),

account_rollup as (
    select
        customer_id,
        count(*)                                                        as account_count,
        sum(current_balance)                                            as total_current_balance,
        count_if(account_status = 'ACTIVE')                             as active_account_count
    from accounts
    group by customer_id
),

txn_rollup as (
    select
        customer_id,
        count(*)                                                        as txn_count_30d,
        sum(case when net_cashflow_amount > 0 then net_cashflow_amount else 0 end) as inflow_30d,
        sum(case when net_cashflow_amount < 0 then -net_cashflow_amount else 0 end) as outflow_30d,
        count_if(transaction_type = 'WIRE_OUT')                         as wire_out_count_30d,
        max(executed_at)                                                as last_transaction_at
    from txns
    where executed_at >= dateadd('day', -30, current_timestamp())
    group by customer_id
)

select
    c.customer_id,
    c.first_name,
    c.last_name,
    c.kyc_status,
    c.risk_rating,
    c.residence_country,
    coalesce(a.account_count, 0)          as account_count,
    coalesce(a.active_account_count, 0)   as active_account_count,
    coalesce(a.total_current_balance, 0)  as total_current_balance,
    coalesce(t.txn_count_30d, 0)          as txn_count_30d,
    coalesce(t.inflow_30d, 0)             as inflow_30d,
    coalesce(t.outflow_30d, 0)            as outflow_30d,
    coalesce(t.wire_out_count_30d, 0)     as wire_out_count_30d,
    t.last_transaction_at,
    current_timestamp()                   as curated_at
from customers c
left join account_rollup a on c.customer_id = a.customer_id
left join txn_rollup t     on c.customer_id = t.customer_id

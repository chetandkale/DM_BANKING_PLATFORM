-- M8: incremental MERGE fact. Re-reads a lookback window behind the high watermark so
-- late-arriving rows are merged instead of dropped (the guide's `>= max(executed_at)`
-- filter missed them).
{{
    config(
        materialized='incremental',
        unique_key='transaction_id',
        incremental_strategy='merge',
        cluster_by=['DATE(executed_at)', 'account_id'],
        on_schema_change='append_new_columns'
    )
}}

with ledger as (
    select * from {{ ref('int_account_ledger') }}
    {% if is_incremental() %}
    where executed_at >= (
        select dateadd('hour', -{{ var('fct_lookback_hours') }}, max(executed_at)) from {{ this }}
    )
    {% endif %}
),

accounts as (select * from {{ ref('stg_accounts') }}),
customers as (select * from {{ ref('stg_customers') }})

select
    l.transaction_id,
    l.account_id,
    a.customer_id,
    c.residence_country,
    c.risk_rating            as customer_risk_rating,
    a.account_type,
    l.transaction_type,
    l.channel,
    l.merchant_category,
    l.gross_transaction_amount,
    l.net_cashflow_amount,
    l.running_ledger_balance,
    l.executed_at,
    date(l.executed_at)      as transaction_date
from ledger l
join accounts  a on l.account_id  = a.account_id
join customers c on a.customer_id = c.customer_id

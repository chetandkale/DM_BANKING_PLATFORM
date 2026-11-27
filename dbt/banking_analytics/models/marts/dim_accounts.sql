{{
    config(
        post_hook="alter table {{ this }} modify column account_number "
                  "set masking policy {{ target.database }}.gold_analytics.mask_account_number force"
    )
}}
-- Account dimension. ACCOUNT_NUMBER is masked by policy (attached post-run).
select
    account_id,
    customer_id,
    account_number,
    account_type,
    currency,
    current_balance,
    available_balance,
    account_status,
    opened_at,
    updated_at
from {{ ref('stg_accounts') }}

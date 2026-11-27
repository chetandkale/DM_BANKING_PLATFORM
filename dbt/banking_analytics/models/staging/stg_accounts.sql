-- Latest version of each account (SCD1 view of the operational table).
with raw_source as (
    select
        raw_payload:account_id::string          as account_id,
        raw_payload:customer_id::string         as customer_id,
        raw_payload:account_number::string      as account_number,
        raw_payload:account_type::string        as account_type,
        raw_payload:currency::string            as currency,
        raw_payload:current_balance::decimal(18, 4)   as current_balance,
        raw_payload:available_balance::decimal(18, 4) as available_balance,
        raw_payload:account_status::string      as account_status,
        raw_payload:opened_at::timestamp_ntz    as opened_at,
        raw_payload:updated_at::timestamp_ntz   as updated_at,
        ingested_at                             as snowflake_ingested_at
    from {{ source('bronze_banking', 'raw_accounts') }}
)

select
    account_id,
    customer_id,
    account_number,
    upper(trim(account_type))    as account_type,
    upper(trim(currency))        as currency,
    current_balance,
    available_balance,
    upper(trim(account_status))  as account_status,
    opened_at,
    updated_at,
    snowflake_ingested_at
from raw_source
qualify row_number() over (
    partition by account_id order by updated_at desc, snowflake_ingested_at desc
) = 1

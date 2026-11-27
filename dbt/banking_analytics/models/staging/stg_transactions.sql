-- M6: flatten VARIANT, cast types, normalize strings, keep latest version per transaction.
-- Ordering uses ingestion time (not executed_at, which is identical across versions of
-- the same transaction), so a later status update correctly supersedes an earlier row.
with raw_source as (
    select
        raw_payload:transaction_id::string        as transaction_id,
        raw_payload:account_id::string            as account_id,
        raw_payload:transaction_type::string      as transaction_type,
        raw_payload:amount::decimal(18, 4)        as amount,
        raw_payload:currency::string              as currency,
        raw_payload:merchant_category::string     as merchant_category,
        raw_payload:channel::string               as channel,
        raw_payload:transaction_status::string    as transaction_status,
        raw_payload:executed_at::timestamp_ntz    as executed_at,
        ingested_at                               as snowflake_ingested_at,
        staged_file_name,
        staged_file_row_num
    from {{ source('bronze_banking', 'raw_transactions') }}
),

deduplicated as (
    select
        transaction_id,
        account_id,
        upper(trim(transaction_type))                as transaction_type,
        amount,
        upper(trim(currency))                        as currency,
        coalesce(merchant_category, 'UNCLASSIFIED')  as merchant_category,
        upper(trim(channel))                         as channel,
        upper(trim(transaction_status))              as transaction_status,
        executed_at,
        snowflake_ingested_at,
        row_number() over (
            partition by transaction_id
            order by snowflake_ingested_at desc, staged_file_name desc, staged_file_row_num desc
        ) as record_version_rank
    from raw_source
)

select
    transaction_id,
    account_id,
    transaction_type,
    amount,
    currency,
    merchant_category,
    channel,
    transaction_status,
    executed_at,
    snowflake_ingested_at
from deduplicated
where record_version_rank = 1

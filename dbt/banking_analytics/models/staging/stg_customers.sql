-- Latest version of each customer. SSN is carried through so the Gold dimension can be
-- protected by a dynamic masking policy (see macros/apply_governance_policies.sql).
with raw_source as (
    select
        raw_payload:customer_id::string          as customer_id,
        raw_payload:first_name::string           as first_name,
        raw_payload:last_name::string            as last_name,
        raw_payload:tax_identifier_ssn::string   as tax_identifier_ssn,
        raw_payload:kyc_status::string           as kyc_status,
        raw_payload:risk_rating::string          as risk_rating,
        raw_payload:residence_country::string    as residence_country,
        raw_payload:created_at::timestamp_ntz    as created_at,
        raw_payload:updated_at::timestamp_ntz    as updated_at,
        ingested_at                              as snowflake_ingested_at
    from {{ source('bronze_banking', 'raw_customers') }}
)

select
    customer_id,
    first_name,
    last_name,
    tax_identifier_ssn,
    upper(trim(kyc_status))          as kyc_status,
    upper(trim(risk_rating))         as risk_rating,
    upper(trim(residence_country))   as residence_country,
    created_at,
    updated_at,
    snowflake_ingested_at
from raw_source
qualify row_number() over (
    partition by customer_id order by updated_at desc, snowflake_ingested_at desc
) = 1

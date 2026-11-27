{{
    config(
        post_hook="alter table {{ this }} modify column tax_identifier_ssn "
                  "set masking policy {{ target.database }}.gold_analytics.mask_tax_identifier_ssn force"
    )
}}
-- Customer dimension. TAX_IDENTIFIER_SSN is masked by policy (attached post-run).
select
    customer_id,
    first_name,
    last_name,
    tax_identifier_ssn,
    kyc_status,
    risk_rating,
    residence_country,
    created_at,
    updated_at
from {{ ref('stg_customers') }}

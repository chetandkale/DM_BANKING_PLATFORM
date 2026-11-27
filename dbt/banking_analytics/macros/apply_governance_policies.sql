{#- M20/M21 - Attach masking and row access policies. Idempotent; run after every `dbt run`
    because table materializations are CREATE OR REPLACE and drop policy associations.
    Usage: dbt run-operation apply_governance_policies -#}
{% macro apply_governance_policies() %}
    {% set db = target.database | upper %}
    {% set schema = 'GOLD_ANALYTICS' %}

    {% set masking = [
        {'table': 'DIM_CUSTOMERS', 'column': 'TAX_IDENTIFIER_SSN', 'policy': 'MASK_TAX_IDENTIFIER_SSN'},
        {'table': 'DIM_ACCOUNTS',  'column': 'ACCOUNT_NUMBER',      'policy': 'MASK_ACCOUNT_NUMBER'},
    ] %}

    {% for m in masking %}
        {% set stmt %}
            ALTER TABLE {{ db }}.{{ schema }}.{{ m.table }}
            MODIFY COLUMN {{ m.column }} SET MASKING POLICY {{ db }}.{{ schema }}.{{ m.policy }} FORCE
        {% endset %}
        {{ log('Applying ' ~ m.policy ~ ' to ' ~ m.table ~ '.' ~ m.column, info=true) }}
        {% do run_query(stmt) %}
    {% endfor %}

    {#- Row access policy has no FORCE option: only attach when not already attached. -#}
    {% set fq_fact = db ~ '.' ~ schema ~ '.FCT_DAILY_TRANSACTIONS' %}
    {% set check %}
        SELECT COUNT(*) FROM TABLE({{ db }}.INFORMATION_SCHEMA.POLICY_REFERENCES(
            REF_ENTITY_NAME => '{{ fq_fact }}', REF_ENTITY_DOMAIN => 'TABLE'))
        WHERE POLICY_NAME = 'RAP_BANKING_JURISDICTION'
    {% endset %}
    {% set attached = run_query(check).columns[0].values()[0] %}
    {% if attached | int == 0 %}
        {{ log('Attaching RAP_BANKING_JURISDICTION to FCT_DAILY_TRANSACTIONS', info=true) }}
        {% do run_query(
            'ALTER TABLE ' ~ fq_fact ~ ' ADD ROW ACCESS POLICY ' ~ db ~ '.' ~ schema
            ~ '.RAP_BANKING_JURISDICTION ON (RESIDENCE_COUNTRY)') %}
    {% else %}
        {{ log('RAP_BANKING_JURISDICTION already attached', info=true) }}
    {% endif %}
{% endmacro %}

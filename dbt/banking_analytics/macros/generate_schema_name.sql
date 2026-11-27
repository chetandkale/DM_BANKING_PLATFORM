{#- Use the configured schema verbatim (SILVER_CLEANSED / GOLD_ANALYTICS) instead of
    dbt's default "<target schema>_<custom schema>" so objects land in the Medallion schemas. -#}
{% macro generate_schema_name(custom_schema_name, node) -%}
    {%- if custom_schema_name is none -%}
        {{ target.schema | trim }}
    {%- else -%}
        {{ custom_schema_name | trim | upper }}
    {%- endif -%}
{%- endmacro %}

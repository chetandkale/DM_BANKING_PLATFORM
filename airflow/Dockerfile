# Build from the REPOSITORY ROOT:  docker build -f airflow/Dockerfile -t banking-airflow .
FROM apache/airflow:2.10.5-python3.11

USER airflow
# dbt in an isolated virtualenv (Astronomer-recommended pattern).
RUN python -m venv /home/airflow/dbt_venv \
 && /home/airflow/dbt_venv/bin/pip install --no-cache-dir "dbt-snowflake>=1.10,<2.0"

COPY --chown=airflow:root airflow/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt \
    --constraint "https://raw.githubusercontent.com/apache/airflow/constraints-2.10.5/constraints-3.11.txt"

COPY --chown=airflow:root pyproject.toml README.md /opt/airflow/banking-platform/
COPY --chown=airflow:root src /opt/airflow/banking-platform/src
RUN pip install --no-cache-dir --no-deps /opt/airflow/banking-platform

COPY --chown=airflow:root airflow/dags /opt/airflow/dags
COPY --chown=airflow:root dbt /opt/airflow/dbt
RUN cd /opt/airflow/dbt/banking_analytics && /home/airflow/dbt_venv/bin/dbt deps

ENV DBT_PROJECT_DIR=/opt/airflow/dbt/banking_analytics \
    DBT_BIN=/home/airflow/dbt_venv/bin/dbt \
    DBT_PROFILES_DIR=/opt/airflow/dbt/banking_analytics

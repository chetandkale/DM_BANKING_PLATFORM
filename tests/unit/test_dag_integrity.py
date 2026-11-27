import pytest

pytest.importorskip("airflow")
pytestmark = pytest.mark.airflow


@pytest.fixture(scope="module")
def dagbag():
    from airflow.models import DagBag

    return DagBag(dag_folder="airflow/dags", include_examples=False)


def test_no_import_errors(dagbag):
    assert dagbag.import_errors == {}


def test_master_dag_shape(dagbag):
    dag = dagbag.dags.get("banking_ledger_pipeline_master")
    assert dag is not None
    assert dag.max_active_runs == 1
    assert dag.catchup is False
    assert dag.default_args["retries"] == 3
    assert dag.default_args["retry_exponential_backoff"] is True
    assert dag.sla_miss_callback is not None


def test_dbt_test_gates_fraud_ml(dagbag):
    dag = dagbag.dags.get("banking_ledger_pipeline_master")
    fraud = dag.get_task("execute_snowpark_fraud_ml")
    upstream = {t.task_id for t in fraud.get_flat_relatives(upstream=True)}
    assert "test_dbt_integrity_assertions" in upstream
    assert "wait_for_snowpipe_load" in upstream

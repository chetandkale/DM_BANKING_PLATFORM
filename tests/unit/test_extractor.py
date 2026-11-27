import io
from datetime import datetime, timezone
from decimal import Decimal

import boto3
import pyarrow.parquet as pq
import pytest
from moto import mock_aws

from banking_platform.ingestion import extract_ledger_to_s3 as ex

START = datetime(2026, 11, 27, 10, 0, 0)
END = datetime(2026, 11, 27, 10, 15, 0)
BUCKET = "test-lake"


class FakeCursor:
    def __init__(self, rows):
        self.rows, self.executed = rows, []

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def execute(self, sql, params=None):
        self.executed.append((sql, params))

    def fetchall(self):
        return self.rows


class FakeConn:
    def __init__(self, rows):
        self.cur, self.closed = FakeCursor(rows), False

    def cursor(self):
        return self.cur

    def close(self):
        self.closed = True


def _txn(i=1):
    return {
        "transaction_id": f"t{i}",
        "account_id": "a1",
        "transaction_type": "DEPOSIT",
        "amount": Decimal("12.5000"),
        "currency": "USD",
        "merchant_category": None,
        "channel": "ATM",
        "destination_routing": None,
        "transaction_status": "SETTLED",
        "executed_at": datetime(2026, 11, 27, 10, 5, 0),
    }


@mock_aws
def test_extract_writes_parquet_with_explicit_types():
    s3 = boto3.client("s3", region_name="us-east-1")
    s3.create_bucket(Bucket=BUCKET)
    conn = FakeConn([_txn(1), _txn(2)])

    uri = ex.extract_table_slice(
        "transactions", START, END, BUCKET, connection_factory=lambda: conn, s3_client=s3
    )

    assert uri.startswith(f"s3://{BUCKET}/banking_raw/transactions/year=2026/month=11/day=27/")
    assert conn.closed
    key = uri.split(f"s3://{BUCKET}/")[1]
    body = s3.get_object(Bucket=BUCKET, Key=key)["Body"].read()
    table = pq.read_table(io.BytesIO(body))
    assert table.num_rows == 2
    assert str(table.schema.field("amount").type) == "decimal128(18, 4)"
    assert table.column("executed_at")[0].as_py() == "2026-11-27 10:05:00.000000"


def test_query_is_read_only_and_parameterised():
    conn = FakeConn([])
    result = ex.extract_table_slice(
        "transactions", START, END, BUCKET, connection_factory=lambda: conn, s3_client=object()
    )
    assert result == ex.NO_DATA
    executed = conn.cur.executed
    assert executed[0][0] == "SET SESSION TRANSACTION READ ONLY"
    sql, params = executed[1]
    assert "executed_at >= %s AND executed_at < %s" in sql
    assert params == (START, END)


@mock_aws
def test_same_window_overwrites_same_key_idempotently():
    s3 = boto3.client("s3", region_name="us-east-1")
    s3.create_bucket(Bucket=BUCKET)
    kw = {"s3_client": s3}
    a = ex.extract_table_slice(
        "transactions", START, END, BUCKET, connection_factory=lambda: FakeConn([_txn()]), **kw
    )
    b = ex.extract_table_slice(
        "transactions", START, END, BUCKET, connection_factory=lambda: FakeConn([_txn()]), **kw
    )
    assert a == b
    assert len(s3.list_objects_v2(Bucket=BUCKET)["Contents"]) == 1


def test_timezone_aware_window_is_normalised_to_utc():
    conn = FakeConn([])
    aware = datetime(2026, 11, 27, 15, 30, tzinfo=timezone.utc)
    ex.extract_table_slice(
        "accounts",
        aware,
        aware.replace(hour=16),
        BUCKET,
        connection_factory=lambda: conn,
        s3_client=object(),
    )
    assert conn.cur.executed[1][1][0].tzinfo is None


@pytest.mark.parametrize(
    ("table", "start", "end"),
    [("nope", START, END), ("transactions", END, START), ("transactions", START, START)],
)
def test_invalid_inputs_rejected(table, start, end):
    with pytest.raises(ValueError, match="Unknown table|Invalid window"):
        ex.extract_table_slice(table, start, end, BUCKET, connection_factory=lambda: FakeConn([]))


def test_every_spec_watermark_is_a_selected_column():
    for spec in ex.TABLES.values():
        assert spec.watermark_column in spec.columns

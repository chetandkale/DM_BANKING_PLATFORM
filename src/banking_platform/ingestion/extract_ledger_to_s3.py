"""M2 - High-watermark extractor: MySQL ledger -> partitioned Parquet on S3.

Design notes
------------
* **No read locks on OLTP.** The session is READ ONLY and uses InnoDB consistent
  (MVCC) reads, so extraction never blocks ledger writes.
* **Idempotent.** The S3 key is derived from the extraction window, so an Airflow
  retry overwrites the same object instead of creating a duplicate file.
* **Parquet types are explicit.** Timestamps are written as ISO-8601 strings and
  money as ``decimal128(18, 4)``; Snowflake's Parquet -> VARIANT mapping for
  nanosecond timestamps is otherwise ambiguous.
* Window is half-open: ``[start, end)``. Pass Airflow's ``data_interval_start``
  and ``data_interval_end`` so consecutive runs tile with no gaps or overlap.
"""

from __future__ import annotations

import io
import logging
import os
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

import boto3
import pyarrow as pa
import pyarrow.parquet as pq
import pymysql
from botocore.config import Config

logger = logging.getLogger(__name__)

NO_DATA = "NO_DATA"
S3_PREFIX = "banking_raw"
_DEC = pa.decimal128(18, 4)


@dataclass(frozen=True)
class TableSpec:
    """Static definition of an extractable table (never built from user input)."""

    name: str
    watermark_column: str
    schema: pa.Schema

    @property
    def columns(self) -> list[str]:
        return list(self.schema.names)


TABLES: dict[str, TableSpec] = {
    "transactions": TableSpec(
        name="transactions",
        watermark_column="executed_at",
        schema=pa.schema(
            [
                ("transaction_id", pa.string()),
                ("account_id", pa.string()),
                ("transaction_type", pa.string()),
                ("amount", _DEC),
                ("currency", pa.string()),
                ("merchant_category", pa.string()),
                ("channel", pa.string()),
                ("destination_routing", pa.string()),
                ("transaction_status", pa.string()),
                ("executed_at", pa.string()),
            ]
        ),
    ),
    "accounts": TableSpec(
        name="accounts",
        watermark_column="updated_at",
        schema=pa.schema(
            [
                ("account_id", pa.string()),
                ("customer_id", pa.string()),
                ("account_number", pa.string()),
                ("account_type", pa.string()),
                ("currency", pa.string()),
                ("current_balance", _DEC),
                ("available_balance", _DEC),
                ("account_status", pa.string()),
                ("opened_at", pa.string()),
                ("updated_at", pa.string()),
            ]
        ),
    ),
    "customers": TableSpec(
        name="customers",
        watermark_column="updated_at",
        schema=pa.schema(
            [
                ("customer_id", pa.string()),
                ("first_name", pa.string()),
                ("last_name", pa.string()),
                ("tax_identifier_ssn", pa.string()),
                ("kyc_status", pa.string()),
                ("risk_rating", pa.string()),
                ("residence_country", pa.string()),
                ("created_at", pa.string()),
                ("updated_at", pa.string()),
            ]
        ),
    ),
}

ConnectionFactory = Callable[[], Any]


def _default_connection() -> Any:
    """Open a read-only, UTC MySQL connection from environment variables."""
    return pymysql.connect(
        host=os.environ["MYSQL_HOST"],
        port=int(os.environ.get("MYSQL_PORT", "3306")),
        user=os.environ["MYSQL_USER"],
        password=os.environ["MYSQL_PASSWORD"],
        database=os.environ.get("MYSQL_DATABASE", "core_banking_ledger"),
        cursorclass=pymysql.cursors.DictCursor,
        connect_timeout=10,
        read_timeout=int(os.environ.get("MYSQL_READ_TIMEOUT_SECONDS", "40")),
        init_command="SET time_zone = '+00:00'",
        ssl={"ca": os.environ["MYSQL_SSL_CA"]} if os.environ.get("MYSQL_SSL_CA") else None,
    )


def _fmt(value: Any) -> Any:
    """Normalise a MySQL value for the explicit Parquet schema."""
    if isinstance(value, datetime):
        return value.isoformat(sep=" ", timespec="microseconds")
    if isinstance(value, Decimal | str) or value is None:
        return value
    return value


def build_s3_key(table: str, start: datetime, end: datetime) -> str:
    """Deterministic, Hive-partitioned object key for an extraction window."""
    return (
        f"{S3_PREFIX}/{table}/year={start:%Y}/month={start:%m}/day={start:%d}/"
        f"{table}_{start:%Y%m%dT%H%M%S}_{end:%Y%m%dT%H%M%S}.parquet"
    )


def _to_naive_utc(value: datetime) -> datetime:
    if value.tzinfo is not None:
        value = value.astimezone(timezone.utc).replace(tzinfo=None)
    return value


def extract_table_slice(
    table: str,
    start: datetime,
    end: datetime,
    s3_bucket: str,
    *,
    connection_factory: ConnectionFactory | None = None,
    s3_client: Any | None = None,
) -> str:
    """Extract rows with ``start <= watermark < end`` and upload them as Parquet.

    Returns the ``s3://`` URI written, or ``NO_DATA`` when the window is empty.
    """
    if table not in TABLES:
        raise ValueError(f"Unknown table {table!r}; expected one of {sorted(TABLES)}")
    start, end = _to_naive_utc(start), _to_naive_utc(end)
    if start >= end:
        raise ValueError(f"Invalid window: start {start} must be before end {end}")

    spec = TABLES[table]
    query = (
        f"SELECT {', '.join(spec.columns)} FROM {spec.name} "  # identifiers come from TABLES only
        f"WHERE {spec.watermark_column} >= %s AND {spec.watermark_column} < %s "
        f"ORDER BY {spec.watermark_column}"
    )

    conn = (connection_factory or _default_connection)()
    try:
        with conn.cursor() as cur:
            cur.execute("SET SESSION TRANSACTION READ ONLY")
            cur.execute(query, (start, end))
            rows = cur.fetchall()
    finally:
        conn.close()

    if not rows:
        logger.info("No %s rows in window [%s, %s)", table, start, end)
        return NO_DATA

    arrays = {col: [_fmt(r[col]) for r in rows] for col in spec.columns}
    arrow_table = pa.Table.from_pydict(arrays, schema=spec.schema)

    buffer = io.BytesIO()
    pq.write_table(arrow_table, buffer, compression="snappy")
    buffer.seek(0)

    key = build_s3_key(table, start, end)
    client = s3_client or boto3.client(
        "s3", config=Config(retries={"max_attempts": 5, "mode": "adaptive"})
    )
    extra: dict[str, Any] = {}
    if kms_key := os.environ.get("S3_KMS_KEY_ID"):
        extra = {"ServerSideEncryption": "aws:kms", "SSEKMSKeyId": kms_key}
    client.put_object(Bucket=s3_bucket, Key=key, Body=buffer.getvalue(), **extra)

    uri = f"s3://{s3_bucket}/{key}"
    logger.info("Wrote %d %s rows to %s", len(rows), table, uri)
    return uri


def extract_ledger_slice(
    start: datetime,
    end: datetime,
    s3_bucket: str | None = None,
    tables: list[str] | None = None,
    **kwargs: Any,
) -> dict[str, str]:
    """Extract every configured table for one window; returns ``{table: uri|NO_DATA}``."""
    bucket = s3_bucket or os.environ["S3_DATA_LAKE_BUCKET"]
    return {
        t: extract_table_slice(t, start, end, bucket, **kwargs) for t in (tables or list(TABLES))
    }

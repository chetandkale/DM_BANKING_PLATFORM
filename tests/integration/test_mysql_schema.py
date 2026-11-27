"""Applies the real DDL + seed to the docker-compose MySQL and runs the extractor on it."""

import os
from datetime import datetime, timedelta

import pytest

pytestmark = pytest.mark.skipif(not os.environ.get("MYSQL_HOST"), reason="needs live MySQL")


def test_extract_seeded_transactions():
    from banking_platform.ingestion.extract_ledger_to_s3 import extract_table_slice

    class Sink:
        def put_object(self, **kw):
            self.kw = kw

    sink = Sink()
    now = datetime.utcnow()
    uri = extract_table_slice("transactions", now - timedelta(hours=6), now, "b", s3_client=sink)
    assert uri.startswith("s3://b/banking_raw/transactions/")
    assert sink.kw["Body"]

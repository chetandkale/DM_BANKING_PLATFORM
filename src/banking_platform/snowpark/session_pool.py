"""M12 - Thread-safe, pre-warmed Snowpark session pool (key-pair auth).

A fresh Snowpark session costs 1.5-3 s of TLS/auth handshake; long-lived services
borrow from this pool instead. Configuration comes from environment variables so no
credential ever lives in code.
"""

from __future__ import annotations

import logging
import os
import queue
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import serialization

logger = logging.getLogger(__name__)


def load_private_key_der(path: str | None = None, passphrase: str | None = None) -> bytes:
    """Load a PEM PKCS8 RSA key and return DER bytes as expected by the connector."""
    key_path = path or os.environ.get("SNOWFLAKE_PRIVATE_KEY_PATH", "/secrets/rsa_key.p8")
    passphrase = (
        passphrase if passphrase is not None else os.environ.get("SNOWFLAKE_PRIVATE_KEY_PASSPHRASE")
    )
    with open(key_path, "rb") as fh:
        key = serialization.load_pem_private_key(
            fh.read(),
            password=passphrase.encode() if passphrase else None,
            backend=default_backend(),
        )
    return key.private_bytes(
        encoding=serialization.Encoding.DER,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )


def snowflake_config_from_env() -> dict[str, Any]:
    return {
        "account": os.environ["SNOWFLAKE_ACCOUNT"],
        "user": os.environ["SNOWFLAKE_USER"],
        "private_key": load_private_key_der(),
        "role": os.environ.get("SNOWFLAKE_ROLE", "BANKING_ML_ROLE"),
        "warehouse": os.environ.get("SNOWFLAKE_WAREHOUSE", "BANKING_ANALYTICS_WH"),
        "database": os.environ.get("SNOWFLAKE_DATABASE", "BANKING_DW"),
        "schema": os.environ.get("SNOWFLAKE_SCHEMA", "GOLD_ANALYTICS"),
        "query_tag": os.environ.get("SNOWFLAKE_QUERY_TAG", "banking_platform_snowpark"),
    }


class SnowparkBankingSessionPool:
    """Fixed-size pool. ``session_factory`` is injectable so tests need no Snowflake."""

    def __init__(
        self,
        pool_size: int = 4,
        *,
        acquire_timeout: float = 15.0,
        session_factory: Any | None = None,
        config: dict[str, Any] | None = None,
    ) -> None:
        if pool_size < 1:
            raise ValueError("pool_size must be >= 1")
        self.pool_size = pool_size
        self.acquire_timeout = acquire_timeout
        self._pool: queue.Queue[Any] = queue.Queue(maxsize=pool_size)
        self._sessions: list[Any] = []
        self._factory = session_factory or self._default_factory(config)
        self._initialize_pool()

    @staticmethod
    def _default_factory(config: dict[str, Any] | None) -> Any:
        from snowflake.snowpark import Session  # imported lazily: heavy dependency

        cfg = config or snowflake_config_from_env()
        return lambda: Session.builder.configs(cfg).create()

    def _initialize_pool(self) -> None:
        for _ in range(self.pool_size):
            session = self._factory()
            self._sessions.append(session)
            self._pool.put(session)
        logger.info("Initialized %d pre-warmed Snowpark sessions", self.pool_size)

    def acquire(self) -> Any:
        try:
            return self._pool.get(block=True, timeout=self.acquire_timeout)
        except queue.Empty as exc:
            raise TimeoutError(
                f"No Snowpark session available within {self.acquire_timeout}s"
            ) from exc

    def release(self, session: Any) -> None:
        self._pool.put(session)

    @contextmanager
    def borrow(self) -> Iterator[Any]:
        """Always returns the session to the pool, even if the body raises."""
        session = self.acquire()
        try:
            yield session
        finally:
            self.release(session)

    def close(self) -> None:
        for session in self._sessions:
            try:
                session.close()
            except Exception:  # noqa: BLE001 - best-effort shutdown
                logger.exception("Error closing Snowpark session")
        self._sessions.clear()

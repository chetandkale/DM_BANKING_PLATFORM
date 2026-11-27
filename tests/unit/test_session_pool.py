import threading

import pytest

from banking_platform.snowpark.session_pool import SnowparkBankingSessionPool


class FakeSession:
    def __init__(self):
        self.closed = False

    def close(self):
        self.closed = True


def make_pool(size=2, timeout=0.1):
    return SnowparkBankingSessionPool(size, acquire_timeout=timeout, session_factory=FakeSession)


def test_pool_prewarms_requested_sessions():
    pool = make_pool(3)
    assert len(pool._sessions) == 3


def test_borrow_returns_session_even_on_error():
    pool = make_pool(1)
    with pytest.raises(RuntimeError), pool.borrow():
        raise RuntimeError("boom")
    with pool.borrow() as s:  # would time out if the session leaked
        assert s is not None


def test_exhausted_pool_times_out_with_clear_error():
    pool = make_pool(1)
    pool.acquire()
    with pytest.raises(TimeoutError, match="No Snowpark session"):
        pool.acquire()


def test_concurrent_borrowers_never_share_a_session():
    pool = make_pool(2, timeout=2)
    in_use, seen_dupes, lock = set(), [], threading.Lock()

    def worker():
        with pool.borrow() as s:
            with lock:
                if id(s) in in_use:
                    seen_dupes.append(id(s))
                in_use.add(id(s))
            with lock:
                in_use.discard(id(s))

    threads = [threading.Thread(target=worker) for _ in range(20)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert not seen_dupes


def test_close_closes_all_sessions():
    pool = make_pool(2)
    sessions = list(pool._sessions)
    pool.close()
    assert all(s.closed for s in sessions)


def test_rejects_invalid_size():
    with pytest.raises(ValueError, match="pool_size"):
        SnowparkBankingSessionPool(0, session_factory=FakeSession)

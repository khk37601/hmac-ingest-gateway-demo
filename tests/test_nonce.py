"""nonce 재사용 차단 단위 테스트."""
from __future__ import annotations

from app.nonce import InMemoryNonceStore


def test_first_reserve_succeeds_second_rejected():
    store = InMemoryNonceStore()
    assert store.reserve("k", 600, now=1000.0) is True
    assert store.reserve("k", 600, now=1001.0) is False


def test_expired_nonce_is_reusable():
    store = InMemoryNonceStore()
    assert store.reserve("k", 10, now=1000.0) is True
    assert store.reserve("k", 10, now=1011.0) is True  # TTL 경과 후 재사용 가능


def test_distinct_keys_are_independent():
    store = InMemoryNonceStore()
    assert store.reserve("a", 600, now=1.0) is True
    assert store.reserve("b", 600, now=1.0) is True

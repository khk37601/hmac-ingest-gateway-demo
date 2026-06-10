"""nonce 재사용 차단 저장소.

데모는 단일 프로세스 InMemory 구현을 쓴다.
실서비스에서는 Redis `SET key value NX EX ttl`(원자적) 또는 DB 유니크 제약으로 교체한다.
"""
from __future__ import annotations

import time
from typing import Protocol


class NonceStore(Protocol):
    def reserve(self, key: str, ttl: int) -> bool:
        """처음 보는 nonce면 예약 후 True, 이미 본 nonce면 False."""
        ...


class InMemoryNonceStore:
    """프로세스 메모리 기반 TTL nonce 저장소 (데모/테스트용)."""

    def __init__(self) -> None:
        self._seen: dict[str, float] = {}

    def reserve(self, key: str, ttl: int, now: float | None = None) -> bool:
        now = now if now is not None else time.time()
        # 만료 항목 청소
        self._seen = {k: exp for k, exp in self._seen.items() if exp > now}
        if key in self._seen:
            return False
        self._seen[key] = now + ttl
        return True

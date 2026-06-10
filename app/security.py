"""HMAC-SHA256 요청 서명 검증 (순수 함수 — DB·네트워크 의존 없음).

서명 알고리즘:
    message = f"{timestamp}:{nonce}:".encode() + body
    signature = HMAC_SHA256(secret, message).hexdigest()

방어하는 위협:
    1. 본문 위변조  → 서명이 body 전체를 포함
    2. 캡처 후 재전송 → timestamp 윈도우 + nonce 1회성(상위 계층)
    3. 타이밍 누수  → hmac.compare_digest 상수시간 비교
"""
from __future__ import annotations

import hashlib
import hmac
import time

DEFAULT_TIMESTAMP_WINDOW_SECONDS = 300


class SignatureError(Exception):
    """서명 검증 실패."""


def build_message(timestamp: str, nonce: str, body: bytes) -> bytes:
    return f"{timestamp}:{nonce}:".encode() + body


def sign(secret: str, timestamp: str, nonce: str, body: bytes) -> str:
    """클라이언트와 서버가 공유하는 동일 서명 함수."""
    return hmac.new(
        secret.encode("utf-8"),
        build_message(timestamp, nonce, body),
        hashlib.sha256,
    ).hexdigest()


def verify_signature(
    *,
    secret: str,
    timestamp: str,
    nonce: str,
    body: bytes,
    provided_signature: str,
    now: float | None = None,
    window: int = DEFAULT_TIMESTAMP_WINDOW_SECONDS,
) -> None:
    """검증 실패 시 SignatureError 발생, 성공 시 None 반환."""
    if not timestamp.isdigit():
        raise SignatureError("invalid timestamp format")

    now_ts = int(now if now is not None else time.time())
    if abs(now_ts - int(timestamp)) > window:
        raise SignatureError("timestamp outside window")

    expected = sign(secret, timestamp, nonce, body)
    # 상수시간 비교로 타이밍 공격 차단
    if not hmac.compare_digest(expected, provided_signature.lower()):
        raise SignatureError("invalid signature")

"""HMAC 서명 순수 로직 단위 테스트 (DB·네트워크 불필요)."""
from __future__ import annotations

import time

import pytest

from app.security import SignatureError, sign, verify_signature

SECRET = "s3cret"


def _make(body: bytes = b'{"a":1}', ts: str | None = None, nonce: str = "n1"):
    ts = ts or str(int(time.time()))
    return ts, nonce, body, sign(SECRET, ts, nonce, body)


def test_sign_is_deterministic_and_sha256_length():
    ts, nonce, body, sig = _make()
    assert sig == sign(SECRET, ts, nonce, body)
    assert len(sig) == 64


def test_valid_signature_passes():
    ts, nonce, body, sig = _make()
    verify_signature(
        secret=SECRET, timestamp=ts, nonce=nonce, body=body, provided_signature=sig
    )


def test_tampered_body_fails():
    ts, nonce, body, sig = _make()
    with pytest.raises(SignatureError):
        verify_signature(
            secret=SECRET, timestamp=ts, nonce=nonce,
            body=b'{"a":2}', provided_signature=sig,
        )


def test_wrong_secret_fails():
    ts, nonce, body, sig = _make()
    with pytest.raises(SignatureError):
        verify_signature(
            secret="other", timestamp=ts, nonce=nonce,
            body=body, provided_signature=sig,
        )


def test_expired_timestamp_fails():
    old = str(int(time.time()) - 10_000)
    _, nonce, body, sig = _make(ts=old)
    with pytest.raises(SignatureError):
        verify_signature(
            secret=SECRET, timestamp=old, nonce=nonce,
            body=body, provided_signature=sig, window=300,
        )


def test_non_digit_timestamp_fails():
    with pytest.raises(SignatureError):
        verify_signature(
            secret=SECRET, timestamp="abc", nonce="n",
            body=b"", provided_signature="x",
        )


def test_uppercase_hex_signature_accepted():
    ts, nonce, body, sig = _make()
    verify_signature(
        secret=SECRET, timestamp=ts, nonce=nonce,
        body=body, provided_signature=sig.upper(),
    )

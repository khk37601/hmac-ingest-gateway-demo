"""엔드투엔드 API 테스트 (SQLite + TestClient).

SKIP LOCKED는 SQLite에서 무시되지만 upload→claim→ack 플로우는 동일하게 동작한다.
진짜 SKIP LOCKED 동시성 시연은 scripts/demo_skip_locked.py (Postgres) 참고.
"""
from __future__ import annotations

import json
import time
import uuid

from app.config import settings
from app.security import sign


def _signed_headers(body: bytes, nonce: str | None = None) -> dict[str, str]:
    ts = str(int(time.time()))
    nonce = nonce or uuid.uuid4().hex
    return {
        "X-Api-Key": settings.api_key,
        "X-Timestamp": ts,
        "X-Nonce": nonce,
        "X-Signature": sign(settings.hmac_secret.get_secret_value(), ts, nonce, body),
        "Content-Type": "application/json",
    }


def test_health(client):
    assert client.get("/health").json()["status"] == "ok"


def test_upload_claim_ack_flow(client):
    body = json.dumps({"tab": "items", "payload": "row-1"}).encode()
    r = client.post("/api/upload", content=body, headers=_signed_headers(body))
    assert r.status_code == 200, r.text
    upload_id = r.json()["id"]

    r2 = client.post(
        "/internal/claim", json={"limit": 100},
        headers={"X-Internal-Secret": "test-internal"},
    )
    assert r2.status_code == 200
    assert upload_id in [c["id"] for c in r2.json()["claimed"]]

    r3 = client.post(
        f"/internal/ack/{upload_id}", json={"ok": True},
        headers={"X-Internal-Secret": "test-internal"},
    )
    assert r3.status_code == 200
    assert r3.json()["status"] == "processed"


def test_bad_signature_rejected(client):
    body = json.dumps({"tab": "x", "payload": "y"}).encode()
    headers = _signed_headers(body)
    headers["X-Signature"] = "deadbeef"
    assert client.post("/api/upload", content=body, headers=headers).status_code == 401


def test_replayed_nonce_rejected(client):
    body = json.dumps({"tab": "x", "payload": "y"}).encode()
    headers = _signed_headers(body, nonce="fixed-nonce-123")
    assert client.post("/api/upload", content=body, headers=headers).status_code == 200
    # 동일 nonce 재사용 → 거부
    assert client.post("/api/upload", content=body, headers=headers).status_code == 401


def test_missing_internal_secret_rejected(client):
    assert client.post("/internal/claim", json={"limit": 1}).status_code == 401

"""서명된 업로드 요청 예시.

서버 실행:  uvicorn app.main:app --reload
이 스크립트: python client_example.py
"""
from __future__ import annotations

import json
import time
import uuid

import httpx

from app.security import sign

API_KEY = "demo-key"
SECRET = "demo-secret-change-me"
BASE = "http://localhost:8000"


def main() -> None:
    body = json.dumps({"tab": "items", "payload": "샘플 행"}).encode()
    ts = str(int(time.time()))
    nonce = uuid.uuid4().hex
    headers = {
        "X-Api-Key": API_KEY,
        "X-Timestamp": ts,
        "X-Nonce": nonce,
        "X-Signature": sign(SECRET, ts, nonce, body),
        "Content-Type": "application/json",
    }
    resp = httpx.post(f"{BASE}/api/upload", content=body, headers=headers)
    print("upload:", resp.status_code, resp.json())

    # 같은 서명을 재전송하면 nonce 재사용으로 거부된다.
    replay = httpx.post(f"{BASE}/api/upload", content=body, headers=headers)
    print("replay:", replay.status_code, replay.json())


if __name__ == "__main__":
    main()

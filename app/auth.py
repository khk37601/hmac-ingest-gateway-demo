"""FastAPI 인증 의존성.

외부(Reader → Gateway): API Key + HMAC 서명 + nonce
내부(운영/ERP → Gateway): X-Internal-Secret 헤더
"""
from __future__ import annotations

from typing import Annotated

from fastapi import Header, HTTPException, Request

from .config import settings
from .nonce import InMemoryNonceStore
from .security import SignatureError, verify_signature

# 데모는 프로세스 메모리. 실서비스는 Redis NonceStore로 주입 교체.
nonce_store = InMemoryNonceStore()


async def require_signed_request(
    request: Request,
    x_api_key: Annotated[str | None, Header(alias="X-Api-Key")] = None,
    x_timestamp: Annotated[str | None, Header(alias="X-Timestamp")] = None,
    x_nonce: Annotated[str | None, Header(alias="X-Nonce")] = None,
    x_signature: Annotated[str | None, Header(alias="X-Signature")] = None,
) -> str:
    if not x_api_key or x_api_key != settings.api_key:
        raise HTTPException(status_code=401, detail="invalid api key")
    if not (x_timestamp and x_nonce and x_signature):
        raise HTTPException(status_code=401, detail="missing signature headers")

    body = await request.body()
    try:
        verify_signature(
            secret=settings.hmac_secret.get_secret_value(),
            timestamp=x_timestamp,
            nonce=x_nonce,
            body=body,
            provided_signature=x_signature,
            window=settings.timestamp_window_seconds,
        )
    except SignatureError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc

    if not nonce_store.reserve(f"{x_api_key}:{x_nonce}", settings.nonce_ttl_seconds):
        raise HTTPException(status_code=401, detail="nonce already used")

    return x_api_key


async def require_internal_secret(
    x_internal_secret: Annotated[str | None, Header(alias="X-Internal-Secret")] = None,
) -> None:
    if x_internal_secret != settings.internal_secret.get_secret_value():
        raise HTTPException(status_code=401, detail="invalid internal secret")

"""FastAPI 게이트웨이.

외부(서명): POST /api/upload
내부(시크릿): POST /internal/claim, POST /internal/ack/{id}
"""
from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from . import repository
from .auth import require_internal_secret, require_signed_request
from .db import engine, get_session
from .models import Base


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 데모 편의를 위한 테이블 자동 생성. 실서비스는 Alembic 마이그레이션 사용.
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield


app = FastAPI(title="hmac-ingest-gateway-demo", version="0.1.0", lifespan=lifespan)


class UploadIn(BaseModel):
    tab: str
    payload: str


class ClaimIn(BaseModel):
    limit: int = 10


class AckIn(BaseModel):
    ok: bool
    error: str | None = None


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/upload")
async def upload(
    data: UploadIn,
    _api_key: Annotated[str, Depends(require_signed_request)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> dict[str, object]:
    row = await repository.enqueue(session, data.tab, data.payload)
    return {"id": row.id, "status": row.status.value}


@app.post("/internal/claim", dependencies=[Depends(require_internal_secret)])
async def claim(
    data: ClaimIn,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> dict[str, object]:
    rows = await repository.claim_pending(session, data.limit)
    return {"claimed": [{"id": r.id, "tab": r.tab, "payload": r.payload} for r in rows]}


@app.post("/internal/ack/{upload_id}", dependencies=[Depends(require_internal_secret)])
async def ack(
    upload_id: int,
    data: AckIn,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> dict[str, object]:
    row = await repository.ack(session, upload_id, data.ok, data.error)
    if row is None:
        raise HTTPException(status_code=404, detail="upload not found")
    return {"id": row.id, "status": row.status.value}

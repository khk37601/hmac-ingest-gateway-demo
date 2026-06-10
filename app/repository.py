"""업로드 큐 — SKIP LOCKED 기반 클레임.

핵심: `.with_for_update(skip_locked=True)`
  - Postgres/MySQL: 이미 잠긴 행은 건너뛰고 다음 행을 집는다 → 다중 워커가
    서로를 기다리지 않고(경합 없이) 작업을 분배한다.
  - SQLite: FOR UPDATE를 지원하지 않아 무시된다(데모/테스트는 단일 워커라 무해).
"""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .models import Upload, UploadStatus, utcnow


async def enqueue(session: AsyncSession, tab: str, payload: str) -> Upload:
    row = Upload(tab=tab, payload=payload, status=UploadStatus.RECEIVED)
    session.add(row)
    await session.commit()
    await session.refresh(row)
    return row


async def claim_pending(session: AsyncSession, limit: int) -> list[Upload]:
    stmt = (
        select(Upload)
        .where(Upload.status == UploadStatus.RECEIVED)
        .order_by(Upload.received_at)
        .limit(limit)
        .with_for_update(skip_locked=True)
    )
    rows = list((await session.execute(stmt)).scalars().all())
    for row in rows:
        row.status = UploadStatus.PROCESSING
    await session.commit()
    return rows


async def ack(
    session: AsyncSession, upload_id: int, ok: bool, error: str | None = None
) -> Upload | None:
    row = await session.get(Upload, upload_id)
    if row is None:
        return None
    row.status = UploadStatus.PROCESSED if ok else UploadStatus.FAILED
    row.error = None if ok else error
    row.processed_at = utcnow()
    await session.commit()
    return row

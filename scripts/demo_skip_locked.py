"""SKIP LOCKED 동시 클레임 시연 (Postgres 필요).

  docker compose up -d db
  GATEWAY_DATABASE_URL=postgresql+asyncpg://gw:gw@localhost:5432/gw \
    python scripts/demo_skip_locked.py

두 워커가 같은 큐에서 '서로 겹치지 않는' 행을 경합 없이 가져가는 것을 보여준다.
"""
from __future__ import annotations

import asyncio
import os

from app import repository
from app.db import SessionLocal, engine
from app.models import Base


async def reset_and_seed(n: int) -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    async with SessionLocal() as session:
        for i in range(n):
            await repository.enqueue(session, "items", f"row-{i}")


async def worker(name: str, limit: int) -> tuple[str, list[int]]:
    async with SessionLocal() as session:
        rows = await repository.claim_pending(session, limit)
        return name, sorted(r.id for r in rows)


async def main() -> None:
    if "postgresql" not in os.environ.get("GATEWAY_DATABASE_URL", ""):
        print("이 시연은 Postgres가 필요합니다 (README 참고).")
        return
    await reset_and_seed(10)
    a, b = await asyncio.gather(worker("worker-A", 5), worker("worker-B", 5))
    print(a)
    print(b)
    overlap = set(a[1]) & set(b[1])
    print("겹치는 행:", overlap or "없음",
          "→", "✅ SKIP LOCKED 정상 (경합 없는 분배)" if not overlap else "❌")


if __name__ == "__main__":
    asyncio.run(main())

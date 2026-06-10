# hmac-ingest-gateway-demo

> 외부 클라이언트가 본사 게이트웨이로 데이터를 안전하게 올리는 **수집 게이트웨이**의
> 핵심 패턴을 처음부터 재구현한 미니멀 데모입니다.
> **HMAC 요청 서명 인증 · nonce 재사용 차단 · `SKIP LOCKED` 큐 클레임**을 다룹니다.

[![tests](https://img.shields.io/badge/tests-pytest-0A9EDC)]()
![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.0%20async-D71F00)

> 💬 실서비스(회사 ERP)에서 설계·운영한 동일 패턴을, **회사 코드 없이** 공개 가능한 형태로
> 재구현했습니다. "설계도 알고 구현도 한다"를 보여주기 위한 레포입니다.

---

## 무엇을 보여주나

| 주제 | 구현 | 파일 |
|---|---|---|
| **요청 서명 인증** | `HMAC_SHA256(secret, f"{ts}:{nonce}:" + body)`, `compare_digest` 상수시간 비교 | `app/security.py` |
| **재전송 방어** | 타임스탬프 300초 윈도우 + nonce 1회성(TTL 600초) | `app/security.py`, `app/nonce.py` |
| **동시성 큐** | `with_for_update(skip_locked=True)` 다중 워커 무경합 분배 | `app/repository.py` |
| **외부/내부 인증 분리** | 외부=서명, 내부=`X-Internal-Secret` | `app/auth.py` |
| **상태머신** | RECEIVED → PROCESSING → PROCESSED/FAILED + ack 멱등성 | `app/models.py`, `app/repository.py` |

## 흐름

```mermaid
flowchart LR
    C["클라이언트<br/>(점포 PC 역할)"] -->|"POST /api/upload<br/>HMAC 서명 + nonce"| G["Gateway (FastAPI)"]
    G -->|"INSERT (status=RECEIVED)"| DB[(uploads)]
    W["워커<br/>(ERP 역할)"] -->|"POST /internal/claim<br/>SKIP LOCKED"| G
    G -.->|"POST /internal/ack/{id}"| W
```

## 빠른 시작

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"

pytest                       # 단위 + E2E 테스트 (SQLite, 도커 불필요)
uvicorn app.main:app --reload
python client_example.py     # 서명 요청 + 재전송 거부 시연
```

## 진짜 SKIP LOCKED 확인 (Postgres)

SQLite는 `FOR UPDATE`를 무시하므로, 동시성 분배는 Postgres에서 확인합니다.

```bash
pip install -e ".[postgres]"
docker compose up -d db
GATEWAY_DATABASE_URL=postgresql+asyncpg://gw:gw@localhost:5432/gw \
  python scripts/demo_skip_locked.py
```

출력 예시 — 두 워커가 서로 겹치지 않는 행을 가져갑니다:

```
('worker-A', [1, 2, 3, 4, 5])
('worker-B', [6, 7, 8, 9, 10])
겹치는 행: 없음 → ✅ SKIP LOCKED 정상 (경합 없는 분배)
```

## 설계 노트 (면접 포인트)

- **왜 nonce TTL(600s) > 타임스탬프 윈도우(300s)?**
  윈도우 안에서 재전송될 수 있는 모든 요청을 nonce로 잡으려면, nonce 기억 기간이
  윈도우보다 길어야 사각지대가 없습니다.
- **왜 `compare_digest`?** 일반 `==` 문자열 비교는 일치 길이에 따라 시간이 달라져
  서명을 한 글자씩 추측하는 타이밍 공격에 노출됩니다. 상수시간 비교로 차단합니다.
- **왜 `SELECT FOR UPDATE`가 아니라 `SKIP LOCKED`?** FOR UPDATE는 잠긴 행을
  기다려 워커가 직렬화되지만, SKIP LOCKED는 잠긴 행을 건너뛰어 워커들이 서로 다른
  행을 동시에 처리합니다 — 별도 메시지 브로커 없이 DB만으로 작업 큐를 만듭니다.
- **멱등성**: 처리 결과 ack(processed/failed)와 상태머신으로 at-least-once를 보장합니다.

## 데모와 실서비스의 차이

| | 이 데모 | 실서비스 권장 |
|---|---|---|
| nonce 저장소 | InMemory (단일 프로세스) | Redis `SET NX EX` (원자적·분산) |
| API 키 | 단일 정적 키 | 키 저장소 + SHA-256 해시 비교, 키별 시크릿 |
| 스키마 | 기동 시 자동 생성 | Alembic 마이그레이션 |
| DB | SQLite (기본) | Postgres/MySQL (SKIP LOCKED) |

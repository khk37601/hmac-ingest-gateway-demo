"""테스트 공통 설정.

env를 app import 이전에 세팅해야 하므로 모듈 최상단에서 처리한다.
DB는 임시 파일 SQLite를 쓰고, 세션 스코프 TestClient로 단일 이벤트 루프를 유지한다.
"""
from __future__ import annotations

import os
import pathlib
import tempfile

_DB = pathlib.Path(tempfile.gettempdir()) / "gw_demo_test.db"
if _DB.exists():
    _DB.unlink()
os.environ["GATEWAY_DATABASE_URL"] = f"sqlite+aiosqlite:///{_DB.as_posix()}"
os.environ["GATEWAY_INTERNAL_SECRET"] = "test-internal"

import pytest  # noqa: E402


@pytest.fixture(scope="session")
def client():
    from fastapi.testclient import TestClient

    from app.main import app

    with TestClient(app) as test_client:
        yield test_client

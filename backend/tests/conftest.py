import os
import uuid
from collections.abc import Callable
from datetime import UTC, datetime

import aiomysql
import pytest
import pytest_asyncio


@pytest.fixture
def utc_now() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


@pytest.fixture
def make_id() -> Callable[[str], str]:
    def _make_id(prefix: str) -> str:
        return f"{prefix}_{uuid.uuid4().hex[:12]}"

    return _make_id


@pytest_asyncio.fixture
async def db_pool():
    pool = await aiomysql.create_pool(
        host=os.getenv("TEST_DB_HOST", "127.0.0.1"),
        port=int(os.getenv("TEST_DB_PORT", "3306")),
        user=os.getenv("TEST_DB_USER", "user"),
        password=os.getenv("TEST_DB_PASSWORD", ""),
        db=os.getenv("TEST_DB_NAME", "db_cep_test"),
        autocommit=False,
        minsize=1,
        maxsize=5,
        init_command="SET time_zone = '+00:00'",
    )
    try:
        yield pool
    finally:
        pool.close()
        await pool.wait_closed()


@pytest_asyncio.fixture
async def cursor(db_pool):
    async with db_pool.acquire() as conn, conn.cursor(
        aiomysql.DictCursor
    ) as cur:
        try:
            yield cur
            await conn.rollback()
        except Exception:
            await conn.rollback()
            raise

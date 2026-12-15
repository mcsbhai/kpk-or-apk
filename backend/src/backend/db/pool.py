from collections.abc import AsyncGenerator

import aiomysql

from backend.core.config import settings

pool: aiomysql.Pool | None = None


async def init_db_pool() -> None:
    global pool

    kwargs = {
        **settings.aiomysql_pool_kwargs,
        "password": settings.DB_PASSWORD.get_secret_value(),
        "cursorclass": aiomysql.DictCursor,
    }

    pool = await aiomysql.create_pool(
        **kwargs,
        init_command="SET time_zone = '+00:00'",
    )


async def close_db_pool() -> None:
    if pool:
        pool.close()
        await pool.wait_closed()


async def get_cursor() -> AsyncGenerator[aiomysql.DictCursor]:
    if pool is None:
        raise RuntimeError("Db pool not initialized")

    async with pool.acquire() as conn, conn.cursor() as cursor:
        try:
            yield cursor
            await conn.commit()
        except Exception:
            await conn.rollback()
            raise

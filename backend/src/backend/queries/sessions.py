from datetime import datetime
from typing import Any

import aiomysql

CREATE_SESSION_SQL = """
INSERT INTO sessions (id, session_token, user_id, expires_at)
VALUES (%s, %s, %s, %s)
"""

GET_ACTIVE_SESSION_BY_TOKEN_SQL = """
SELECT
    sessions.id AS session_id,
    sessions.user_id,
    sessions.created_at,
    sessions.expires_at,
    users.email,
    users.first_name,
    users.last_name
FROM sessions
JOIN users ON users.id = sessions.user_id
WHERE sessions.session_token = %s
  AND sessions.expires_at > %s
LIMIT 1
"""

DELETE_SESSION_BY_TOKEN_SQL = """
DELETE FROM sessions
WHERE session_token = %s
"""


async def create_session(
    cursor: aiomysql.DictCursor,
    id: str,
    session_token: str,
    user_id: str,
    expires_at: datetime,
) -> None:
    await cursor.execute(
        CREATE_SESSION_SQL,
        (id, session_token, user_id, expires_at),
    )


async def get_session_by_token(
    cursor: aiomysql.DictCursor,
    session_token: str,
    now: datetime,
) -> dict[str, Any] | None:
    await cursor.execute(
        GET_ACTIVE_SESSION_BY_TOKEN_SQL,
        (session_token, now),
    )
    return await cursor.fetchone()


async def delete_session_by_token(
    cursor: aiomysql.DictCursor,
    session_token: str,
) -> None:
    await cursor.execute(
        DELETE_SESSION_BY_TOKEN_SQL,
        (session_token,),
    )

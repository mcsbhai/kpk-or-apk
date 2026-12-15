from typing import Any

import aiomysql

GET_USER_BY_EMAIL_SQL = """
SELECT id, pass_hash, email, first_name, last_name, created_at
FROM users
WHERE email = %s
"""

INSERT_USER_SQL = """
INSERT INTO users (id, pass_hash, email, first_name, last_name)
VALUES (%s, %s, %s, %s, %s)
"""

DELETE_USER_BY_ID_SQL = """
DELETE FROM users
WHERE id = %s
"""


async def get_user_by_email(
    cursor: aiomysql.DictCursor, email: str
) -> dict[str, Any] | None:
    await cursor.execute(GET_USER_BY_EMAIL_SQL, (email,))
    return await cursor.fetchone()


async def insert_user(
    cursor: aiomysql.DictCursor,
    id: str,
    pass_hash: str,
    email: str,
    first_name: str,
    last_name: str | None,
) -> None:
    await cursor.execute(
        INSERT_USER_SQL,
        (id, pass_hash, email, first_name, last_name),
    )


async def delete_user_by_id(
    cursor: aiomysql.DictCursor,
    id: str,
) -> int:
    await cursor.execute(DELETE_USER_BY_ID_SQL, (id,))
    return cursor.rowcount


async def update_user_by_id(
    cursor: aiomysql.DictCursor,
    user_id: str,
    email: str | None = None,
    first_name: str | None = None,
    last_name: str | None = None,
    pass_hash: str | None = None,
) -> int:
    updates: list[tuple[str, Any]] = []

    if email is not None:
        updates.append(("email = %s", email))
    if first_name is not None:
        updates.append(("first_name = %s", first_name))
    if last_name is not None:
        updates.append(("last_name = %s", last_name))
    if pass_hash is not None:
        updates.append(("pass_hash = %s", pass_hash))

    if not updates:
        return 0

    set_clause = ", ".join(clause for clause, _ in updates)
    params = [val for _, val in updates]
    params.append(user_id)

    sql = f"UPDATE users SET {set_clause} WHERE id = %s"
    await cursor.execute(sql, tuple(params))
    return cursor.rowcount

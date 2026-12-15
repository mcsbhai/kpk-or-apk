from decimal import Decimal
from typing import Any

import aiomysql

GET_ALL_CATEGORIES_SQL = """
SELECT id, name
FROM categories
ORDER BY id ASC
"""

CATEGORY_EXISTS_SQL = """
SELECT 1
FROM categories
WHERE id = %s
LIMIT 1
"""

INSERT_CAMPAIGN_SQL = """
INSERT INTO campaigns (
    id,
    user_id,
    category_id,
    title,
    description,
    goal_amount,
    raised_amount,
    status
)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
"""

GET_CAMPAIGN_BY_ID_SQL = """
SELECT
    c.id,
    c.user_id,
    c.category_id,
    cat.name AS category_name,
    c.title,
    c.description,
    c.goal_amount,
    c.raised_amount,
    c.status,
    c.created_at,
    c.updated_at
FROM campaigns c
JOIN categories cat ON cat.id = c.category_id
WHERE c.id = %s
"""

LIST_CAMPAIGNS_SQL = """
SELECT
    c.id,
    c.user_id,
    c.category_id,
    cat.name AS category_name,
    c.title,
    c.description,
    c.goal_amount,
    c.raised_amount,
    c.status,
    c.created_at,
    c.updated_at
FROM campaigns c
JOIN categories cat ON cat.id = c.category_id
ORDER BY c.created_at DESC
"""

LIST_USER_CAMPAIGNS_SQL = """
SELECT
    c.id,
    c.user_id,
    c.category_id,
    cat.name AS category_name,
    c.title,
    c.description,
    c.goal_amount,
    c.raised_amount,
    c.status,
    c.created_at,
    c.updated_at
FROM campaigns c
JOIN categories cat ON cat.id = c.category_id
WHERE c.user_id = %s
ORDER BY c.created_at DESC
"""

DELETE_CAMPAIGN_BY_ID_SQL = """
DELETE FROM campaigns
WHERE id = %s AND user_id = %s
"""


async def get_all_categories(
    cursor: aiomysql.DictCursor,
) -> list[dict[str, Any]]:
    await cursor.execute(GET_ALL_CATEGORIES_SQL)
    return list(await cursor.fetchall())


async def category_exists(
    cursor: aiomysql.DictCursor, category_id: str
) -> bool:
    await cursor.execute(CATEGORY_EXISTS_SQL, (category_id,))
    return (await cursor.fetchone()) is not None


async def insert_campaign(
    cursor: aiomysql.DictCursor,
    id: str,
    user_id: str,
    category_id: str,
    title: str,
    description: str,
    goal_amount: Decimal,
    raised_amount: Decimal,
    status: str,
) -> None:
    await cursor.execute(
        INSERT_CAMPAIGN_SQL,
        (
            id,
            user_id,
            category_id,
            title,
            description,
            goal_amount,
            raised_amount,
            status,
        ),
    )


async def get_campaign_by_id(
    cursor: aiomysql.DictCursor, id: str
) -> dict[str, Any] | None:
    await cursor.execute(GET_CAMPAIGN_BY_ID_SQL, (id,))
    return await cursor.fetchone()


async def list_campaigns(
    cursor: aiomysql.DictCursor,
) -> list[dict[str, Any]]:
    await cursor.execute(LIST_CAMPAIGNS_SQL)
    return list(await cursor.fetchall())


async def list_campaigns_by_user(
    cursor: aiomysql.DictCursor, user_id: str
) -> list[dict[str, Any]]:
    await cursor.execute(LIST_USER_CAMPAIGNS_SQL, (user_id,))
    return list(await cursor.fetchall())


async def update_campaign_by_id(
    cursor: aiomysql.DictCursor,
    campaign_id: str,
    user_id: str,
    updates: dict[str, Any],
) -> int:
    if not updates:
        return 0

    set_clause = ", ".join(f"{col} = %s" for col in updates)
    params = [*updates.values(), campaign_id, user_id]

    sql = f"UPDATE campaigns SET {set_clause} WHERE id = %s AND user_id = %s"
    await cursor.execute(sql, tuple(params))
    return cursor.rowcount


async def delete_campaign_by_id(
    cursor: aiomysql.DictCursor, campaign_id: str, user_id: str
) -> int:
    await cursor.execute(
        DELETE_CAMPAIGN_BY_ID_SQL, (campaign_id, user_id)
    )
    return cursor.rowcount

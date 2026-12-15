from datetime import timedelta

import pytest

from backend.queries.auth import insert_user
from backend.queries.sessions import (
    create_session,
    delete_session_by_token,
    get_session_by_token,
)


async def _seed_user(cursor, make_id) -> str:
    user_id = make_id("usr")
    await insert_user(
        cursor,
        id=user_id,
        pass_hash="$argon2id$v=19$m=65536,t=3,p=4$test_salt_hash",
        email=f"{user_id}@example.com",
        first_name="Haris",
        last_name=None,
    )
    return user_id


@pytest.mark.asyncio
async def test_create_and_get_active_session(
    cursor, utc_now, make_id
):
    user_id = await _seed_user(cursor, make_id)
    session_id = make_id("sess")
    token = f"tok_{make_id('s')}"
    expires_at = utc_now + timedelta(days=7)

    await create_session(
        cursor,
        id=session_id,
        session_token=token,
        user_id=user_id,
        expires_at=expires_at,
    )

    row = await get_session_by_token(cursor, token, utc_now)

    assert row is not None
    assert row["session_id"] == session_id
    assert row["user_id"] == user_id
    assert row["email"] == f"{user_id}@example.com"
    assert row["first_name"] == "Haris"
    assert row["last_name"] is None
    assert "id" not in row


@pytest.mark.asyncio
async def test_get_session_returns_none_when_expired(
    cursor, utc_now, make_id
):
    user_id = await _seed_user(cursor, make_id)
    token = f"tok_{make_id('exp')}"
    expired_at = utc_now - timedelta(seconds=1)

    await create_session(
        cursor,
        id=make_id("sess"),
        session_token=token,
        user_id=user_id,
        expires_at=expired_at,
    )

    row = await get_session_by_token(cursor, token, utc_now)
    assert row is None


@pytest.mark.asyncio
async def test_get_session_returns_none_for_unknown_token(
    cursor, utc_now
):
    row = await get_session_by_token(
        cursor, "nonexistent_token", utc_now
    )
    assert row is None


@pytest.mark.asyncio
async def test_delete_session_by_token(cursor, utc_now, make_id):
    user_id = await _seed_user(cursor, make_id)
    token = f"tok_{make_id('del')}"

    await create_session(
        cursor,
        id=make_id("sess"),
        session_token=token,
        user_id=user_id,
        expires_at=utc_now + timedelta(hours=1),
    )

    await delete_session_by_token(cursor, token)
    row = await get_session_by_token(cursor, token, utc_now)
    assert row is None

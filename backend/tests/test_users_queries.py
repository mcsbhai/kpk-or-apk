import pytest

from backend.queries.auth import (
    delete_user_by_id,
    get_user_by_email,
    insert_user,
    update_user_by_id,
)


@pytest.mark.asyncio
async def test_insert_and_fetch_user_by_email(cursor, make_id):
    user_id = make_id("usr")
    email = f"{user_id}@example.com"

    await insert_user(
        cursor,
        id=user_id,
        pass_hash="hashed_pw_1",
        email=email,
        first_name="Haris",
        last_name="Saleem",
    )

    user = await get_user_by_email(cursor, email)

    assert user is not None
    assert user["id"] == user_id
    assert user["email"] == email
    assert user["first_name"] == "Haris"
    assert user["last_name"] == "Saleem"
    assert user["pass_hash"] == "hashed_pw_1"
    assert user["created_at"] is not None


@pytest.mark.asyncio
async def test_get_user_by_email_returns_none_when_missing(cursor):
    assert (
        await get_user_by_email(cursor, "missing@example.com") is None
    )


@pytest.mark.asyncio
async def test_update_user_partial_fields(cursor, make_id):
    user_id = make_id("usr")
    email = f"{user_id}@example.com"

    await insert_user(
        cursor,
        id=user_id,
        pass_hash="hashed_pw_1",
        email=email,
        first_name="Haris",
        last_name=None,
    )

    rowcount = await update_user_by_id(
        cursor,
        user_id=user_id,
        email=None,
        first_name="UpdatedName",
        last_name="OptionalLast",
        pass_hash=None,
    )
    assert rowcount == 1

    updated = await get_user_by_email(cursor, email)
    assert updated is not None
    assert updated["first_name"] == "UpdatedName"
    assert updated["last_name"] == "OptionalLast"
    assert updated["pass_hash"] == "hashed_pw_1"


@pytest.mark.asyncio
async def test_update_user_no_fields_returns_zero(cursor, make_id):
    user_id = make_id("usr")
    await insert_user(
        cursor,
        id=user_id,
        pass_hash="hashed_pw_1",
        email=f"{user_id}@example.com",
        first_name="Haris",
        last_name=None,
    )

    rowcount = await update_user_by_id(cursor, user_id=user_id)
    assert rowcount == 0


@pytest.mark.asyncio
async def test_delete_user_by_id(cursor, make_id):
    user_id = make_id("usr")
    email = f"{user_id}@example.com"

    await insert_user(
        cursor,
        id=user_id,
        pass_hash="hashed_pw_1",
        email=email,
        first_name="Haris",
        last_name=None,
    )

    deleted = await delete_user_by_id(cursor, user_id)
    assert deleted == 1
    assert await get_user_by_email(cursor, email) is None

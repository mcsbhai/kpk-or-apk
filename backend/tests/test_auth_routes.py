import os
from datetime import datetime
from typing import cast
from unittest.mock import AsyncMock, MagicMock, patch

import aiomysql
import pytest
from fastapi import FastAPI, Response
from fastapi.testclient import TestClient

# Importing the route initializes settings; these values are only test defaults.
os.environ.setdefault("SECRET_KEY", "test-only-secret")
os.environ.setdefault("DB_USER", "test")
os.environ.setdefault("DB_PASSWORD", "test")
os.environ.setdefault("DB_NAME", "test")

from backend.core.security import SESSION_COOKIE_NAME
from backend.routes import auth
from backend.schemas.auth import SignInRequest


@pytest.fixture
def cursor() -> aiomysql.DictCursor:
    return cast(
        aiomysql.DictCursor,
        MagicMock(spec=aiomysql.DictCursor),
    )


@pytest.mark.asyncio
async def test_signin_sets_local_cookie_without_returning_token(cursor):
    user = {
        "id": "usr_123",
        "email": "user@example.com",
        "first_name": "Test",
        "last_name": None,
        "created_at": datetime(2026, 1, 1),
        "pass_hash": "hashed-password",
    }
    response = Response()

    with (
        patch.object(
            auth, "get_user_by_email", new_callable=AsyncMock, return_value=user
        ),
        patch.object(auth, "verify_password", return_value=True),
        patch.object(auth, "generate_id", return_value="ses_123"),
        patch.object(
            auth, "generate_session_token", return_value="opaque-token"
        ),
        patch.object(
            auth,
            "get_session_expiry",
            return_value=datetime(2026, 1, 8),
        ),
        patch.object(auth, "create_session", new_callable=AsyncMock) as create,
    ):
        result = await auth.signin(
            SignInRequest(email="user@example.com", password="password"),
            response,
            cursor,
        )

    assert "opaque-token" not in result.model_dump_json()
    assert result.user.id == user["id"]
    assert create.await_args is not None
    assert create.await_args.args == (
        cursor,
        "ses_123",
        "opaque-token",
        "usr_123",
        datetime(2026, 1, 8),
    )
    cookie = response.headers["set-cookie"].lower()
    assert f"{SESSION_COOKIE_NAME}=opaque-token" in cookie
    assert "httponly" in cookie
    assert "secure" not in cookie
    assert "samesite=lax" in cookie
    assert "max-age=604800" in cookie
    assert response.headers["cache-control"] == "no-store"


def test_me_accepts_cookie_and_not_query_token(cursor):
    app = FastAPI()
    app.include_router(auth.router)
    app.dependency_overrides[auth.get_cursor] = lambda: cursor
    session = {
        "user_id": "usr_123",
        "email": "user@example.com",
        "first_name": "Test",
        "last_name": None,
        "created_at": datetime(2026, 1, 1),
    }

    with (
        patch.object(
            auth,
            "get_session_by_token",
            new_callable=AsyncMock,
            return_value=session,
        ) as get_session,
        TestClient(app, base_url="https://testserver") as client,
    ):
        query_response = client.get(
            "/auth/me", params={SESSION_COOKIE_NAME: "opaque-token"}
        )
        client.cookies.set(SESSION_COOKIE_NAME, "opaque-token")
        cookie_response = client.get("/auth/me")

    assert query_response.status_code == 401
    assert cookie_response.status_code == 200
    assert cookie_response.json()["id"] == "usr_123"
    assert cookie_response.headers["cache-control"] == "no-store"
    assert get_session.await_count == 1


@pytest.mark.asyncio
async def test_signout_revokes_session_and_clears_cookie(cursor):
    response = Response()

    with patch.object(
        auth, "delete_session_by_token", new_callable=AsyncMock
    ) as delete:
        await auth.signout(
            response=response,
            session_token="opaque-token",
            cursor=cursor,
        )

    delete.assert_awaited_once_with(cursor, "opaque-token")
    cookie = response.headers["set-cookie"].lower()
    assert f"{SESSION_COOKIE_NAME}=" in cookie
    assert "max-age=0" in cookie
    assert "httponly" in cookie
    assert "secure" not in cookie

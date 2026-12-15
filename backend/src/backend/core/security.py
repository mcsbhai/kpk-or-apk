import secrets
import uuid
from datetime import UTC, datetime, timedelta

from pwdlib import PasswordHash

password_hash = PasswordHash.recommended()

SESSION_COOKIE_NAME = "session_token"
SESSION_TTL_DAYS = 7


def hash_password(plain_password: str) -> str:
    return password_hash.hash(plain_password)


def verify_password(
    plain_password: str, hashed_password: str
) -> bool:
    return password_hash.verify(plain_password, hashed_password)


def generate_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex}"


def generate_session_token() -> str:
    return secrets.token_urlsafe(32)


def get_utc_now() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


def get_session_expiry() -> datetime:
    return get_utc_now() + timedelta(days=SESSION_TTL_DAYS)

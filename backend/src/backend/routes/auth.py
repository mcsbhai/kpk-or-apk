import aiomysql
import pymysql
from fastapi import (
    APIRouter,
    Cookie,
    Depends,
    HTTPException,
    Response,
    status,
)

from backend.core.security import (
    SESSION_COOKIE_NAME,
    SESSION_TTL_DAYS,
    generate_id,
    generate_session_token,
    get_session_expiry,
    get_utc_now,
    hash_password,
    verify_password,
)
from backend.db.pool import get_cursor
from backend.queries.auth import get_user_by_email, insert_user
from backend.queries.sessions import (
    create_session,
    delete_session_by_token,
    get_session_by_token,
)
from backend.schemas.auth import (
    AuthResponse,
    SignInRequest,
    SignUpRequest,
    UserResponse,
)

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/signup",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
async def signup(
    req: SignUpRequest,
    cursor: aiomysql.DictCursor = Depends(get_cursor),
) -> UserResponse:
    email = req.email.strip().lower()
    user_id = generate_id("usr")
    pass_hash = hash_password(req.password)

    try:
        await insert_user(
            cursor,
            id=user_id,
            pass_hash=pass_hash,
            email=email,
            first_name=req.first_name,
            last_name=(req.last_name if req.last_name else None),
        )
    except pymysql.IntegrityError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Account already exists",
        )

    created_user = await get_user_by_email(cursor, email)
    if created_user is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Account cannot be loaded",
        )

    return UserResponse(**created_user)


@router.post(
    "/signin",
    response_model=AuthResponse,
    status_code=status.HTTP_200_OK,
)
async def signin(
    req: SignInRequest,
    response: Response,
    cursor: aiomysql.DictCursor = Depends(get_cursor),
) -> AuthResponse:
    email = req.email.strip().lower()

    user = await get_user_by_email(cursor, email)
    hash_to_check = (
        user["pass_hash"] if user else hash_password("dummy")
    )
    password_ok = verify_password(req.password, hash_to_check)

    if not user or not password_ok:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    session_id = generate_id("ses")
    session_token = generate_session_token()
    expire = get_session_expiry()
    await create_session(
        cursor, session_id, session_token, user["id"], expire
    )

    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=session_token,
        max_age=SESSION_TTL_DAYS * 24 * 60 * 60,
        httponly=True,
        secure=False,
        samesite="lax",
        path="/",
    )
    response.headers["Cache-Control"] = "no-store"

    return AuthResponse(
        user=UserResponse(
            id=user["id"],
            email=user["email"],
            first_name=user["first_name"],
            last_name=user["last_name"],
            created_at=user["created_at"],
        ),
        expires_at=expire,
    )


@router.post(
    "/signout",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def signout(
    response: Response,
    session_token: str | None = Cookie(
        default=None, alias=SESSION_COOKIE_NAME
    ),
    cursor: aiomysql.DictCursor = Depends(get_cursor),
) -> None:
    if session_token:
        await delete_session_by_token(cursor, session_token)

    response.delete_cookie(
        key=SESSION_COOKIE_NAME,
        path="/",
        secure=False,
        httponly=True,
        samesite="lax",
    )


@router.get(
    "/me",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
)
async def me(
    response: Response,
    session_token: str | None = Cookie(
        default=None, alias=SESSION_COOKIE_NAME
    ),
    cursor: aiomysql.DictCursor = Depends(get_cursor),
) -> UserResponse:
    if not session_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired session",
        )

    session = await get_session_by_token(
        cursor, session_token, get_utc_now()
    )
    if not session:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired session",
        )

    response.headers["Cache-Control"] = "no-store"
    return UserResponse(
        id=session["user_id"],
        email=session["email"],
        first_name=session["first_name"],
        last_name=session["last_name"],
        created_at=session["created_at"],
    )

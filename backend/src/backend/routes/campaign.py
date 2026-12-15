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
    generate_id,
    get_utc_now,
)
from backend.db.pool import get_cursor
from backend.queries.campaign import (
    category_exists,
    delete_campaign_by_id,
    get_all_categories,
    get_campaign_by_id,
    insert_campaign,
    list_campaigns,
    list_campaigns_by_user,
    update_campaign_by_id,
)
from backend.queries.sessions import get_session_by_token
from backend.schemas.campaign import (
    CampaignCreate,
    CampaignResponse,
    CampaignUpdate,
    CategoryResponse,
)

router = APIRouter(tags=["campaigns"])


async def _require_session(
    session_token: str | None,
    cursor: aiomysql.DictCursor,
) -> dict:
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

    return session


@router.get(
    "/categories",
    response_model=list[CategoryResponse],
    status_code=status.HTTP_200_OK,
)
async def list_categories(
    cursor: aiomysql.DictCursor = Depends(get_cursor),
) -> list[CategoryResponse]:
    rows = await get_all_categories(cursor)
    return [CategoryResponse(**row) for row in rows]


@router.post(
    "/campaigns",
    response_model=CampaignResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_campaign(
    req: CampaignCreate,
    session_token: str | None = Cookie(
        default=None, alias=SESSION_COOKIE_NAME
    ),
    cursor: aiomysql.DictCursor = Depends(get_cursor),
) -> CampaignResponse:
    session = await _require_session(session_token, cursor)

    if not await category_exists(cursor, req.category_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid category",
        )

    campaign_id = generate_id("cmp")

    try:
        await insert_campaign(
            cursor,
            id=campaign_id,
            user_id=session["user_id"],
            category_id=req.category_id,
            title=req.title.strip(),
            description=req.description.strip(),
            goal_amount=req.goal_amount,
            raised_amount=0,
            status=req.status,
        )
    except pymysql.IntegrityError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid campaign data",
        )

    created_campaign = await get_campaign_by_id(cursor, campaign_id)
    if created_campaign is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Campaign cannot be loaded",
        )

    return CampaignResponse(**created_campaign)


@router.get(
    "/campaigns",
    response_model=list[CampaignResponse],
    status_code=status.HTTP_200_OK,
)
async def get_campaigns(
    cursor: aiomysql.DictCursor = Depends(get_cursor),
) -> list[CampaignResponse]:
    rows = await list_campaigns(cursor)
    return [CampaignResponse(**row) for row in rows]


@router.get(
    "/campaigns/me",
    response_model=list[CampaignResponse],
    status_code=status.HTTP_200_OK,
)
async def get_my_campaigns(
    session_token: str | None = Cookie(
        default=None, alias=SESSION_COOKIE_NAME
    ),
    cursor: aiomysql.DictCursor = Depends(get_cursor),
) -> list[CampaignResponse]:
    session = await _require_session(session_token, cursor)
    rows = await list_campaigns_by_user(cursor, session["user_id"])
    return [CampaignResponse(**row) for row in rows]


@router.get(
    "/campaigns/{campaign_id}",
    response_model=CampaignResponse,
    status_code=status.HTTP_200_OK,
)
async def get_campaign(
    campaign_id: str,
    cursor: aiomysql.DictCursor = Depends(get_cursor),
) -> CampaignResponse:
    campaign = await get_campaign_by_id(cursor, campaign_id)
    if campaign is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Campaign not found",
        )
    return CampaignResponse(**campaign)


@router.patch(
    "/campaigns/{campaign_id}",
    response_model=CampaignResponse,
    status_code=status.HTTP_200_OK,
)
async def edit_campaign(
    campaign_id: str,
    req: CampaignUpdate,
    session_token: str | None = Cookie(
        default=None, alias=SESSION_COOKIE_NAME
    ),
    cursor: aiomysql.DictCursor = Depends(get_cursor),
) -> CampaignResponse:
    session = await _require_session(session_token, cursor)

    existing = await get_campaign_by_id(cursor, campaign_id)
    if existing is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Campaign not found",
        )
    if existing["user_id"] != session["user_id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not allowed to edit this campaign",
        )

    updates = req.model_dump(exclude_none=True)
    if "category_id" in updates and not await category_exists(
        cursor, updates["category_id"]
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid category",
        )
    if "title" in updates:
        updates["title"] = updates["title"].strip()
    if "description" in updates:
        updates["description"] = updates["description"].strip()

    try:
        await update_campaign_by_id(
            cursor, campaign_id, session["user_id"], updates
        )
    except pymysql.IntegrityError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid campaign data",
        )

    updated = await get_campaign_by_id(cursor, campaign_id)
    if updated is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Campaign cannot be loaded",
        )
    return CampaignResponse(**updated)


@router.delete(
    "/campaigns/{campaign_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def remove_campaign(
    campaign_id: str,
    session_token: str | None = Cookie(
        default=None, alias=SESSION_COOKIE_NAME
    ),
    cursor: aiomysql.DictCursor = Depends(get_cursor),
) -> Response:
    session = await _require_session(session_token, cursor)

    existing = await get_campaign_by_id(cursor, campaign_id)
    if existing is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Campaign not found",
        )
    if existing["user_id"] != session["user_id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not allowed to delete this campaign",
        )

    await delete_campaign_by_id(
        cursor, campaign_id, session["user_id"]
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)

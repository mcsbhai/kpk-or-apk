from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field


class CategoryResponse(BaseModel):
    id: str
    name: str


class CampaignCreate(BaseModel):
    category_id: str = Field(min_length=3, max_length=3)
    title: str = Field(min_length=3, max_length=150)
    description: str = Field(min_length=10)
    goal_amount: Decimal = Field(
        gt=Decimal("0.00"), max_digits=12, decimal_places=2
    )
    status: Literal["draft", "active"] = "active"


class CampaignResponse(BaseModel):
    id: str
    user_id: str
    category_id: str
    category_name: str | None = None
    title: str
    description: str
    goal_amount: Decimal
    raised_amount: Decimal
    status: Literal["draft", "active", "funded", "closed"]
    created_at: datetime
    updated_at: datetime


class CampaignUpdate(BaseModel):
    category_id: str | None = Field(
        default=None, min_length=3, max_length=3
    )
    title: str | None = Field(
        default=None, min_length=3, max_length=150
    )
    description: str | None = Field(default=None, min_length=10)
    goal_amount: Decimal | None = Field(
        default=None,
        gt=Decimal("0.00"),
        max_digits=12,
        decimal_places=2,
    )
    status: Literal["draft", "active", "funded", "closed"] | None = (
        None
    )

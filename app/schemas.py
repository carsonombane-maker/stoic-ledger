from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

Emotion = Literal["calm", "fear", "greed", "revenge", "fomo", "bored"]


class Credentials(BaseModel):
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(min_length=8, max_length=128)


class TradeIn(BaseModel):
    symbol: str = Field(min_length=1, max_length=20)
    side: Literal["buy", "sell"]
    pnl: float
    risk: float = Field(gt=0, description="Amount risked at entry, same currency as pnl")
    followed_plan: bool = True
    emotion: Emotion = "calm"
    note: str = Field(default="", max_length=500)


class TradeOut(TradeIn):
    id: int
    closed_at: datetime

    model_config = {"from_attributes": True}

from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

LegType = Literal["coupon", "autocall", "maturity"]
Frequency = Literal["annual", "semiannual", "quarterly"]


class Leg(BaseModel):
    model_config = ConfigDict(extra="allow")

    name: str
    leg_type: LegType
    condition: str = Field(..., description="Expression returning boolean array")
    payoff: str = Field(..., description="Expression returning float array")
    frequency: Optional[Frequency] = Field(None, description="coupon/autocall schedule")
    memory: Optional[bool] = Field(False, description="coupon memory accumulation")


class ProductConfig(BaseModel):
    model_config = ConfigDict(extra="allow")

    name: str = "Generic Structured Note"
    nominal: float = Field(..., gt=0)
    maturity: int = Field(..., gt=0, description="Years")
    legs: list[Leg]

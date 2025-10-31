from __future__ import annotations
from pydantic import BaseModel, Field
from typing import Literal, Optional, List

LegType = Literal["coupon", "autocall", "maturity"]
Frequency = Literal["annual", "semiannual", "quarterly"]


class Leg(BaseModel):
    name: str
    leg_type: LegType
    condition: str = Field(..., description="Expression returning boolean array")
    payoff: str = Field(..., description="Expression returning float array")
    frequency: Optional[Frequency] = Field(None, description="coupon/autocall schedule")
    memory: Optional[bool] = Field(False, description="coupon memory accumulation")

    class Config:
        extra = "allow"


class ProductConfig(BaseModel):
    name: str = "Generic Structured Note"
    nominal: float = Field(..., gt=0)
    maturity: int = Field(..., gt=0, description="Years")
    legs: List[Leg]

    class Config:
        extra = "allow"

from __future__ import annotations
from pydantic import BaseModel, Field, field_validator
from typing import Literal


class SimulationConfig(BaseModel):
    model: str = Field(..., description="Market model type", example="GBM")
    S0: float = Field(..., description="Initial asset price")
    r: float = Field(..., description="risk-free interest rate")
    sigma: float = Field(..., description="volatility of the asset")
    dt: float = Field(..., gt=0, description="time step in years")
    T: int = Field(..., gt=0)
    n_sims: int = Field(..., gt=10_000)
    seed: int = Field(42, description="Random seed for reproducibility")

    @field_validator("dt", mode="before")
    @classmethod
    def validate_dt(cls, v: float | int) -> float:
        if v <= 0:
            raise ValueError("dt must be positive")
        return float(v)

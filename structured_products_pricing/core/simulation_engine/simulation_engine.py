import numpy as np

from typing import List
from pathlib import Path

from structured_products_pricing.core.simulation_engine.base import EngineBase
from structured_products_pricing.core.market_models.base import MarketModelBase


class SimulationEngine(EngineBase):
    def __init__(self, models: MarketModelBase | List[MarketModelBase]):
        super().__init__(models=models)

    def simulate(self, cache_directory: str | Path) -> np.ndarray:
        simulations = []
        for mdl in self.models:
            sim = mdl.simulate(cache_directory)
            simulations.append(sim)
        return tuple(simulations)  # Return unpackable tuple of simulations

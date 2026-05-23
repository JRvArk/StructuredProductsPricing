from pathlib import Path
from typing import Any

import numpy as np

from structured_products_pricing.core.market_models.base import MarketModelBase
from structured_products_pricing.exceptions.exceptions import (
    MissingSimulationConfigParameter,
)


class GBMModel(MarketModelBase):
    def __init__(
        self,
        simulation_config: dict[str, Any],
    ):
        try:
            self.S0 = simulation_config["S0"]
            self.r = simulation_config["r"]
            self.sigma = simulation_config["sigma"]
            self.T = simulation_config["T"]
            self.dt = simulation_config["dt"]
            self.n_sims = simulation_config["n_sims"]
            self.seed = simulation_config["seed"]
            self.steps_per_year = int(1 / self.dt)
        except KeyError as e:
            required_params = [
                "S0",
                "r",
                "sigma",
                "T",
                "dt",
                "n_sims",
                "seed",
            ]
            raise MissingSimulationConfigParameter(
                f"Missing parameters: {set(required_params) - set(simulation_config.keys())}"
            ) from e

    def simulate(self, cache_directory: str | Path) -> np.ndarray:
        file_name = f"GBM_S0_{self.S0}_r_{self.r}_sigma_{self.sigma}_T_{self.T}_dt_{self.dt}_nSims_{self.n_sims}.npy"
        if self._check_cache(file_name, cache_directory):
            # Load cached results
            return self._load_cache(file_name, cache_directory)

        N_steps = int(self.T / self.dt)
        t = np.linspace(0, self.T, N_steps + 1)

        rng = np.random.default_rng(self.seed)
        # Generate random increments for all simulations: shape (n_sims, N_steps)
        dW = rng.standard_normal((self.n_sims, N_steps)) * np.sqrt(self.dt)
        # cumulative sum to get Brownian paths; prepend zero at t=0
        W = np.concatenate((np.zeros((self.n_sims, 1)), np.cumsum(dW, axis=1)), axis=1)

        # Calculate GBM paths: shape (n_sims, N_steps+1)
        drift = (self.r - 0.5 * self.sigma**2) * t  # shape (N_steps+1,)
        S = self.S0 * np.exp(drift[None, :] + self.sigma * W)

        # Save to cache
        self._save_to_cache(S, file_name, cache_directory)

        # self.simulated_paths = S

        return S

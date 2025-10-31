# structured_products/core/models/heston.py
from __future__ import annotations

from pathlib import Path

import numpy as np

from structured_products_pricing.core.market_models.base import MarketModelBase
from structured_products_pricing.exceptions.exceptions import MissingSimulationConfigParameter


class HestonModel(MarketModelBase):
    """
    Euler-discretized Heston stochastic volatility model (single asset).
    Supports correlation between price and variance processes.

    dS = r S dt + sqrt(v) S dW1
    dv = kappa*(theta - v)dt + xi*sqrt(v)dW2,  Corr(dW1, dW2)=rho
    """

    def __init__(
        self,
        simulation_config: dict[str, float],
    ):
        try:
            self.S0 = simulation_config["S0"]
            self.v0 = simulation_config["v0"]
            self.r = simulation_config["r"]
            self.kappa = simulation_config["kappa"]
            self.theta = simulation_config["theta"]
            self.xi = simulation_config["xi"]
            self.rho = simulation_config["rho"]
            self.T = simulation_config["T"]
            self.n_sims = simulation_config["n_sims"]
            self.seed = simulation_config["seed"]
            self.dt = simulation_config["dt"]
            self.steps_per_year = int(1 / self.dt)
        except KeyError as e:
            required_params = [
                "S0",
                "v0",
                "r",
                "kappa",
                "theta",
                "xi",
                "rho",
                "T",
                "n_sims",
                "seed",
                "dt",
            ]
            raise MissingSimulationConfigParameter(
                f"Missing parameters: {set(required_params) - set(simulation_config.keys())}"
            ) from e

    def simulate(self, cache_directory: str | Path) -> np.ndarray:
        file_name = f"Heston_S0_{self.S0}_v0_{self.v0}_r_{self.r}_kappa_{self.kappa}_theta_{self.theta}_xi_{self.xi}_rho_{self.rho}_T_{self.T}_nSims_{self.n_sims}_dt_{1 / self.steps_per_year}.npy"
        if self._check_cache(file_name, cache_directory):
            return self._load_cache(file_name, cache_directory)

        rng = np.random.default_rng(self.seed)
        n_steps = int(self.T * self.steps_per_year)

        # Preallocate arrays
        S = np.zeros((self.n_sims, n_steps + 1))
        v = np.zeros_like(S)
        S[:, 0] = self.S0
        v[:, 0] = self.v0

        # Independent normals
        Z1 = rng.standard_normal((self.n_sims, n_steps))
        Z2 = rng.standard_normal((self.n_sims, n_steps))

        # Correlate W1 and W2
        Z2_corr = self.rho * Z1 + np.sqrt(1 - self.rho**2) * Z2

        for t in range(n_steps):
            v_t = np.maximum(v[:, t], 0.0)
            dW1 = np.sqrt(self.dt) * Z1[:, t]
            dW2 = np.sqrt(self.dt) * Z2_corr[:, t]

            # Variance process (full truncation Euler)
            v[:, t + 1] = (
                v_t + self.kappa * (self.theta - v_t) * self.dt + self.xi * np.sqrt(v_t) * dW2
            )
            v[:, t + 1] = np.maximum(v[:, t + 1], 0.0)

            # Price process
            S[:, t + 1] = S[:, t] * np.exp((self.r - 0.5 * v_t) * self.dt + np.sqrt(v_t) * dW1)

        self._save_to_cache(S, file_name, cache_directory)

        # self.simulated_paths = S

        return S

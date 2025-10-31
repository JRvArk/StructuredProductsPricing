from __future__ import annotations

import numpy as np

from structured_products_pricing.core.payoff_engine.safe_evaluation import safe_eval
from structured_products_pricing.schemas.product_config import ProductConfig


class PayoffEngine:
    """
    Evaluates a ProductConfig on single-asset price paths.
    Paths shape: (n_sims, n_steps+1)
    """

    def __init__(self, product: ProductConfig, r: float, steps_per_year: int):
        self.product = product
        self.r = float(r)
        self.steps_per_year = int(steps_per_year)

    def _discount_grid(self, T_years: int) -> np.ndarray:
        n_steps = T_years * self.steps_per_year
        t = np.arange(n_steps + 1) / self.steps_per_year
        return np.exp(-self.r * t)

    def _obs_indices(self, frequency: str, T: int) -> np.ndarray:
        sp = self.steps_per_year
        if frequency == "annual":
            step = sp
        elif frequency == "semiannual":
            step = sp // 2
        elif frequency == "quarterly":
            step = sp // 4
        else:
            raise ValueError(f"Unknown frequency: {frequency}")
        return np.arange(step, T * sp + 1, step)

    def price(self, S: np.ndarray, S0: float) -> float:
        n_sims, n_steps_p1 = S.shape
        T = self.product.maturity
        disc = self._discount_grid(T)

        pv = np.zeros(n_sims)
        redeemed = np.zeros(n_sims, dtype=bool)
        accrued = np.zeros(n_sims)
        nominal = self.product.nominal
        S_T = S[:, -1]

        def eval_expr(expr: str, S_t_vec):
            env = {"S_t": S_t_vec, "S_T": S_T, "S0": S0, "nominal": nominal}
            return safe_eval(expr, env)

        for leg in self.product.legs:
            if leg.leg_type in ("coupon", "autocall"):
                if not leg.frequency:
                    raise ValueError(f"Leg '{leg.name}' requires frequency")
                obs_idx = self._obs_indices(leg.frequency, T)
                for k in obs_idx:
                    d = disc[k]
                    S_t = S[:, k]
                    cond = eval_expr(leg.condition, S_t) & ~redeemed
                    if leg.leg_type == "coupon":
                        coupon_amt = eval_expr(leg.payoff, S_t)
                        if leg.memory:
                            to_pay = np.where(cond, accrued + coupon_amt, 0.0)
                            accrued = np.where(cond, 0.0, accrued + coupon_amt)
                            pv += d * to_pay
                        else:
                            pv += d * np.where(cond, coupon_amt, 0.0)
                    else:  # autocall
                        ac_amt = eval_expr(leg.payoff, S_t)
                        pv += d * np.where(cond, ac_amt, 0.0)
                        redeemed |= cond
            elif leg.leg_type == "maturity":
                cond = eval_expr(leg.condition, S_T) & ~redeemed
                mat_amt = eval_expr(leg.payoff, S_T)
                pv += disc[-1] * np.where(~redeemed, np.where(cond, mat_amt, 0.0), 0.0)
            else:
                raise ValueError(f"Unknown leg_type: {leg.leg_type}")

        return pv.mean()

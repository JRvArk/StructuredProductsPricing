from pathlib import Path

from structured_products_pricing.core.market_models.base import MarketModelBase
from structured_products_pricing.core.payoff_engine.payoff_engine import PayoffEngine
from structured_products_pricing.core.simulation_engine.simulation_engine import SimulationEngine
from structured_products_pricing.schemas.product_config import ProductConfig


class ProductPricer:
    def __init__(
        self,
        product_config: ProductConfig,
        market_models: MarketModelBase | list[MarketModelBase],
        cache_directory: str | Path,
    ):
        self.product_config = product_config
        self.market_models = market_models if isinstance(market_models, list) else [market_models]
        self.cache_directory = Path(cache_directory)
        self.simulation_engine = SimulationEngine(self.market_models)

    def price(self) -> dict[str, float]:
        # Use the simulation engine to price the product
        S = self.simulation_engine.simulate(self.cache_directory)
        paths = {model.__class__.__name__: S[i] for i, model in enumerate(self.market_models)}

        prices = {}
        for idx, (market_model_name, path) in enumerate(paths.items()):
            payoff_engine = PayoffEngine(
                product=self.product_config,
                r=self.market_models[idx].r,
                steps_per_year=self.market_models[idx].steps_per_year,
            )
            prices[market_model_name] = payoff_engine.price(S=path, S0=self.market_models[idx].S0)
        return prices

from abc import ABC, abstractmethod

from structured_products_pricing.core.market_models.base import MarketModelBase


class EngineBase(ABC):
    @abstractmethod
    def __init__(self, models: MarketModelBase | list[MarketModelBase]):
        self.models = models if isinstance(models, list) else [models]

    @abstractmethod
    def simulate(self, *args, **kwargs):
        pass

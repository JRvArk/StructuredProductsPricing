from abc import ABC, abstractmethod
from pathlib import Path

import numpy as np


class MarketModelBase(ABC):
    @abstractmethod
    def __init__(self, *args, **kwargs):
        pass

    @abstractmethod
    def simulate(self, cache_directory: str | Path) -> np.ndarray:
        pass

    def _check_cache(self, file_name: str, cache_directory: str) -> bool:
        path = Path(cache_directory) / file_name
        return path.exists()

    def _load_cache(self, file_name: str, cache_directory: str) -> np.ndarray:
        path = Path(cache_directory) / file_name
        return np.load(path)

    def _save_to_cache(self, S: np.ndarray, file_name: str, cache_directory: str) -> None:
        path = Path(cache_directory) / file_name
        np.save(path, S)

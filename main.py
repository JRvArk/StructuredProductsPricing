import datetime
import json
from pathlib import Path

import yaml

from structured_products_pricing.core.market_models.gbm import GBMModel
from structured_products_pricing.core.market_models.heston import HestonModel
from structured_products_pricing.product_pricer import ProductPricer
from structured_products_pricing.schemas.product_config import ProductConfig


def main():
    # Load simulation configuration from YAML file
    with open("./market_simulations_config.yml", "r") as f:
        simulation_config = yaml.safe_load(f)

    # Initialize market models
    heston_model = HestonModel(simulation_config=simulation_config["Heston"])
    gbm_model = GBMModel(simulation_config=simulation_config["GBM"])

    # Simulate paths
    cache_directory = Path("./cached_market_paths")

    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    for file_path in Path("./products/products_config").glob("*.yml"):
        with open(file_path, "r") as f:
            data = yaml.safe_load(f)
        product_config = ProductConfig(**data["product"])
        prices_per_product = ProductPricer(
            product_config=product_config,
            market_models=[heston_model, gbm_model],
            cache_directory=cache_directory,
        ).price()
        with open(
            f"./products/products_results/prices_{file_path.stem}_{timestamp}.json",
            "w",
        ) as f:
            json.dump(prices_per_product, f)


if __name__ == "__main__":
    main()

# StructuredProductsPricing

A Monte Carlo simulation engine for pricing structured financial products. Products are defined in YAML using a simple leg-based DSL, and can be priced under multiple market models in a single run.

## Features

- **Two market models**: Geometric Brownian Motion (GBM) and Heston stochastic volatility
- **Leg-based product DSL**: define coupons, autocalls, and maturity payoffs via YAML with arbitrary numpy expressions
- **Memory coupons**: accrued unpaid coupons carry forward until the barrier condition is met
- **Path caching**: simulated paths are saved to disk and reused across products, avoiding redundant computation
- **Safe expression evaluation**: payoff and condition expressions are evaluated through a sandboxed AST evaluator — no `eval()`

## Installation

Requires Python 3.11+. Dependencies are managed with [uv](https://github.com/astral-sh/uv).

```bash
uv sync
```

## Usage

```bash
uv run python main.py
```

This will:
1. Load market model parameters from `market_simulations_config.yml`
2. Simulate 100 000 paths per model (or load from cache)
3. Price every product found in `products/products_config/`
4. Write results to `products/products_results/prices_<product>_<timestamp>.json`

## Market Models

Both models are configured in `market_simulations_config.yml`.

| Parameter | GBM | Heston |
|-----------|-----|--------|
| S₀ | 100 | 100 |
| r | 2% | 2% |
| σ / v₀ | 20% | v₀ = 0.04 |
| T | 5 years | 5 years |
| Steps/year | 12 | 12 |
| Simulations | 100 000 | 100 000 |

**GBM** uses the exact log-normal formula: `S(t) = S₀ · exp((r − σ²/2)t + σW(t))`.

**Heston** uses a full-truncation Euler scheme with correlated Brownian motions (ρ = −0.7, κ = 2, θ = 0.04, ξ = 0.1).

## Product Configuration

Products live in `products/products_config/` as YAML files. Each product has a `nominal`, a `maturity` (years), and a list of legs.

```yaml
product:
  name: "My Note"
  nominal: 1000
  maturity: 5
  legs:
    - name: "coupon"
      leg_type: coupon
      frequency: quarterly   # annual | semiannual | quarterly
      memory: true           # carry forward unpaid coupons
      condition: "S_t >= 0.8 * S0"
      payoff: "nominal * 0.02"
    - name: "autocall"
      leg_type: autocall
      frequency: annual
      condition: "S_t >= 1.0 * S0"
      payoff: "nominal"
    - name: "protection"
      leg_type: maturity
      condition: "True"
      payoff: "np.where(S_T >= 0.6*S0, nominal, nominal*(S_T/S0))"
```

### Leg types

| `leg_type` | Evaluated at | Terminates path? |
|------------|-------------|-----------------|
| `coupon` | Each observation date | No |
| `autocall` | Each observation date | Yes — redeemed paths receive no further payments |
| `maturity` | Final step only | — |

### Expression variables

| Name | Type | Meaning |
|------|------|---------|
| `S_t` | `ndarray (n_sims,)` | Asset price at current observation date |
| `S_T` | `ndarray (n_sims,)` | Asset price at maturity (maturity legs only) |
| `S0` | `float` | Initial asset price |
| `nominal` | `float` | Product nominal |

Allowed numpy functions: `exp`, `log`, `sqrt`, `maximum`, `minimum`, `where`, `abs`, `clip`.

## Products

| Product | Maturity | Nominal | Key mechanics |
|---------|----------|---------|---------------|
| Callable Range Note | 4 yr | 1 000 | Quarterly coupon paid only when spot is within ±10% of S₀; annual autocall above 115%; partial capital protection |
| Index Garantie Note | 6 yr | 1 000 | 90% capital guarantee; 120% participation capped at 130% of S₀ |
| Participatie Note | 5 yr | 1 000 | 160% upside participation; full downside below 70% barrier |
| Phoenix Note | 5 yr | 1 000 | Quarterly memory coupon (8% p.a.) above 80% barrier; annual autocall at par; 60% soft protection |
| Reverse Convertible Note | 1 yr | 1 000 | 10% fixed coupon; nominal returned unless spot falls below 80% barrier |
| Trigger Note | 5 yr | 1 000 | Annual memory coupon (8% p.a.) above 80% barrier; autocall at par; 60% soft protection |

### Latest results (nominal = 1 000)

| Product | Heston | GBM |
|---------|--------|-----|
| Callable Range Note | 980.63 | 976.62 |
| Index Garantie Note | 973.81 | 967.09 |
| Participatie Note | 1 169.57 | 1 167.08 |
| Phoenix Note | 1 239.36 | 1 237.97 |
| Reverse Convertible Note | 963.44 | 962.46 |
| Trigger Note | 1 221.93 | 1 219.45 |

## Project Structure

```
StructuredProductsPricing/
├── main.py                          # Entry point
├── market_simulations_config.yml    # Market model parameters
├── cached_market_paths/             # Cached .npy simulation arrays
├── products/
│   ├── products_config/             # Product definitions (YAML)
│   └── products_results/            # Pricing output (JSON)
└── structured_products_pricing/
    ├── product_pricer.py            # Orchestrates simulation → pricing
    ├── core/
    │   ├── market_models/           # GBM and Heston implementations
    │   ├── simulation_engine/       # Runs models and collects paths
    │   └── payoff_engine/           # Leg evaluation and discounting
    └── schemas/
        └── product_config.py        # Pydantic models for product YAML
```

## Adding a New Product

Create a YAML file in `products/products_config/`. It will be picked up automatically on the next run.

## Adding a New Market Model

Subclass `MarketModelBase` and implement `simulate(cache_directory)` returning an `ndarray` of shape `(n_sims, n_steps + 1)`. Pass an instance to `ProductPricer` alongside the existing models.

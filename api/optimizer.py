"""
Mean-CVaR portfolio optimization (Rockafellar & Uryasev, 2000)

Maximize the expected return of the portfolio, subject to:
  - its CVaR 95% does not exceed `risk_level`
  - no asset weighs more than `max_weight`
  - weights add up to 1 and are never negative (no short selling)
"""

from dataclasses import dataclass
from math import ceil

import cvxpy as cp
import numpy as np
import pandas as pd

from errors import InvalidRequestError

TAIL = 0.05  # CVaR 95% looks at the worst 5% of days
TRADING_DAYS = 252
TOLERANCE = 1e-6  # differences below this are solver noise


@dataclass(frozen=True)
class OptimalPortfolio:
    weights: dict[str, float]
    annual_return: float
    asset_returns: dict[str, float]  # past annual return of each asset
    risk: float
    min_risk: float
    max_risk: float


def optimize_portfolio(
    returns: pd.DataFrame, risk_level: float, max_weight: float
) -> OptimalPortfolio:
    """Find the portfolio with the highest expected return within both limits."""
    daily_returns = returns.to_numpy(dtype=float)
    mean_returns = daily_returns.mean(axis=0)
    _check_max_weight(max_weight, n_assets=len(mean_returns))

    # The data sets the useful risk range: nothing is safer than the first
    # portfolio, and nothing has a higher expected return than the second.
    safest = _solve(daily_returns, mean_returns, max_weight, minimize_risk=True)
    most_profitable = _solve(daily_returns, mean_returns, max_weight)
    min_risk = historical_cvar(daily_returns @ safest)
    max_risk = historical_cvar(daily_returns @ most_profitable)

    if risk_level < min_risk - TOLERANCE:
        raise InvalidRequestError(
            f"risk_level is too low. With these returns and max_weight={max_weight}, "
            f"the lowest possible risk is {_round_up(min_risk)}. "
            "Increase risk_level or max_weight."
        )

    if risk_level <= min_risk + TOLERANCE:
        weights = safest
    elif risk_level >= max_risk:
        weights = most_profitable
    else:
        weights = _solve(daily_returns, mean_returns, max_weight, risk_level)

    annual_returns = mean_returns * TRADING_DAYS
    return OptimalPortfolio(
        weights=dict(zip(returns.columns, weights.tolist(), strict=True)),
        annual_return=float(annual_returns @ weights),
        asset_returns=dict(zip(returns.columns, annual_returns.tolist(), strict=True)),
        risk=historical_cvar(daily_returns @ weights),
        min_risk=min_risk,
        max_risk=max_risk,
    )


def historical_cvar(portfolio_returns: np.ndarray) -> float:
    """Average loss over the worst 5% of days."""
    losses = np.sort(-portfolio_returns)[::-1]
    tail_days = TAIL * len(losses)
    # 5% of the days is rarely a whole number (25.05 days out of 501), so the
    # last day in the tail counts only for the remaining fraction.
    day_weights = np.clip(tail_days - np.arange(len(losses)), 0, 1)
    return float(losses @ day_weights / tail_days)


def _solve(
    daily_returns: np.ndarray,
    mean_returns: np.ndarray,
    max_weight: float,
    risk_level: float | None = None,
    minimize_risk: bool = False,
) -> np.ndarray:
    n_days, n_assets = daily_returns.shape

    weights = cp.Variable(n_assets)
    threshold = cp.Variable()  # loss where the worst 5% of days begins (VaR)
    excess = cp.Variable(n_days)  # how far each day's loss goes beyond it
    cvar = threshold + cp.sum(excess) / (TAIL * n_days)

    constraints = [
        cp.sum(weights) == 1,
        weights >= 0,
        weights <= max_weight,
        excess >= 0,
        excess >= -daily_returns @ weights - threshold,
    ]
    if risk_level is not None:
        constraints.append(cvar <= risk_level)

    objective = (
        cp.Minimize(cvar) if minimize_risk else cp.Maximize(mean_returns @ weights)
    )
    problem = cp.Problem(objective, constraints)
    problem.solve(solver=cp.CLARABEL)

    if problem.status != cp.OPTIMAL:
        raise RuntimeError(f"The solver did not find an optimum: {problem.status}")
    return _clean(weights.value, max_weight)


def _clean(weights: np.ndarray, max_weight: float) -> np.ndarray:
    """Remove solver noise while keeping the total at 1 and every weight in range."""
    weights = np.where(weights < TOLERANCE, 0, weights)
    weights = np.clip(weights.round(8), 0, max_weight)
    # Give what rounding removed to the held asset with the most room left.
    room = np.where(weights > 0, max_weight - weights, -1)
    weights[room.argmax()] += 1 - weights.sum()
    return weights


def _check_max_weight(max_weight: float, n_assets: int) -> None:
    if max_weight * n_assets < 1 - TOLERANCE:
        raise InvalidRequestError(
            f"max_weight is too low. With {n_assets} assets it must be at least "
            f"{_round_up(1 / n_assets)}, or the weights cannot add up to 1."
        )


def _round_up(value: float) -> float:
    """Round up to 4 decimals, so the suggested limit is always valid."""
    return ceil(value * 10_000) / 10_000

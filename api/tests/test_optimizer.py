import numpy as np
import pytest

from errors import InvalidRequestError
from optimizer import historical_cvar, optimize_portfolio


def test_cvar_is_the_average_of_the_worst_days():
    # 5% of 40 days is 2 days: the losses of 10% and 6%.
    portfolio_returns = np.array([-0.10, -0.06] + [0.01] * 38)
    assert historical_cvar(portfolio_returns) == pytest.approx(0.08)


@pytest.mark.parametrize("max_weight", [1 / 12, 0.15, 0.3, 1.0])
@pytest.mark.parametrize("risk_level", [0.025, 0.03, 1.0])
def test_portfolio_respects_every_limit(returns, risk_level, max_weight):
    portfolio = optimize_portfolio(returns, risk_level, max_weight)
    weights = np.array(list(portfolio.weights.values()))

    assert weights.sum() == pytest.approx(1)
    assert weights.min() >= 0
    assert weights.max() <= max_weight + 1e-6
    assert portfolio.risk <= risk_level + 1e-6


def test_accepting_more_risk_gives_more_expected_return(returns):
    annual_returns = [
        optimize_portfolio(returns, risk_level, max_weight=0.15).annual_return
        for risk_level in (0.015, 0.02, 0.025)
    ]
    assert annual_returns == sorted(annual_returns)
    assert annual_returns[0] < annual_returns[-1]


def test_portfolio_return_is_the_weighted_average_of_its_assets(returns):
    portfolio = optimize_portfolio(returns, risk_level=0.02, max_weight=0.15)
    weighted_average = sum(
        weight * portfolio.asset_returns[ticker]
        for ticker, weight in portfolio.weights.items()
    )
    assert portfolio.annual_return == pytest.approx(weighted_average)


def test_without_a_risk_limit_it_fills_the_most_profitable_assets(returns):
    portfolio = optimize_portfolio(returns, risk_level=1.0, max_weight=0.15)
    best_first = returns.mean().sort_values(ascending=False).index

    assert [portfolio.weights[ticker] for ticker in best_first[:7]] == pytest.approx(
        [0.15] * 6 + [0.10], abs=1e-6
    )
    assert portfolio.risk == pytest.approx(portfolio.max_risk)


def test_risk_below_the_minimum_is_rejected_with_a_valid_suggestion(returns):
    with pytest.raises(InvalidRequestError, match="lowest possible risk is 0.0126"):
        optimize_portfolio(returns, risk_level=0.01, max_weight=0.15)

    portfolio = optimize_portfolio(returns, risk_level=0.0126, max_weight=0.15)
    assert portfolio.risk <= 0.0126 + 1e-6


def test_max_weight_too_low_to_reach_100_percent_is_rejected(returns):
    with pytest.raises(InvalidRequestError, match="at least 0.0834"):
        optimize_portfolio(returns, risk_level=1.0, max_weight=0.05)

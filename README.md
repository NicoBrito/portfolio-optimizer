# Portfolio Optimizer

A REST API that receives the daily returns of a set of assets and answers how much to
invest in each one. It looks for the highest expected return without exceeding a maximum
risk or a maximum weight per asset.

- **Service:** https://portfolio-optimizer-api-1s2o.onrender.com
- **Interactive docs:** https://portfolio-optimizer-api-1s2o.onrender.com/docs

## Try it

From the root of this repository:

```bash
curl -X POST https://portfolio-optimizer-api-1s2o.onrender.com/optimize-portfolio \
  -H "Content-Type: multipart/form-data" \
  -F "file=@data/returns.csv" \
  -F "risk_level=1.0" \
  -F "max_weight=0.15"
```

Expected response with the sample file:

```json
{
  "optimal_portfolio": {
    "SPY US Equity": 0.1,
    "FTEC US Equity": 0.15,
    "QQQM US Equity": 0.15,
    "SOXX US Equity": 0.15,
    "VUG US Equity": 0.15,
    "IAUM US Equity": 0.15,
    "XLY US Equity": 0.15
  },
  "metrics": {
    "annual_return": 0.2469,
    "risk": 0.0284,
    "min_risk": 0.0126,
    "max_risk": 0.0284
  }
}
```

Assets that are not listed have a weight of 0. Metrics are rounded here for readability.

> The service runs on a free plan that sleeps when idle, so the first request can take
> about a minute.

### Parameters

| Parameter | Meaning |
| --- | --- |
| `file` | CSV with dates in the first column and one column of daily returns per ticker |
| `risk_level` | Maximum risk: average loss on the worst 5% of days |
| `max_weight` | Maximum share of the portfolio in a single asset |

All values are decimals, like the returns in the file: `0.02` means 2%.

The file needs at least 60 complete days. Days with a missing value are ignored.

## Optimization method

I used **Mean-CVaR optimization**, with the model of Rockafellar and Uryasev (2000).

The goal is to get the highest expected return, without the average loss of the worst
days going over what the client accepts. I made three decisions to get there.

### 1. Risk metric: CVaR 95%

CVaR 95% is the average loss on the worst 5% of days.

I chose it because I wanted to look for the highest return while knowing how much can be
lost in the worst cases, without penalizing the good days. That is the problem with
volatility: it counts a day of +5% as being as risky as a day of -5%.

| Alternative | Why I did not use it |
| --- | --- |
| Volatility | Penalizes good days as much as bad days |
| VaR | Says where the worst days start, but not how much is lost on them |
| Beta | Only measures sensitivity to the market, and needs a benchmark |

### 2. Optimality criterion: maximum expected return

The user sets the maximum risk with `risk_level`, but many portfolios can respect that
limit. I chose the one with the highest expected return, which is the average of the past
returns.

| Alternative | Why I did not use it |
| --- | --- |
| Minimum risk | Ignores returns, and the risk that the user is willing to take |
| Maximum Sharpe ratio | Looks for the best return per unit of risk, not for the risk level requested |

### 3. Model: Rockafellar-Uryasev

This model is designed to work with CVaR. It turns the risk limit into a linear problem,
which is solved in milliseconds and always finds the best possible portfolio.

| Alternative | Why I did not use it |
| --- | --- |
| Markowitz | A valid classic, but it measures risk with volatility |
| Black-Litterman | Needs market data and investor views that are not part of the input |

The code is in [`api/optimizer.py`](api/optimizer.py). It uses cvxpy to describe the
problem and CLARABEL to solve it.

## Which risk levels make sense?

The limits are not fixed: the service calculates them for each file and `max_weight`, and
returns them in `metrics`.

- **`min_risk`** is the risk of the safest portfolio that can be built. Below it there is
  no solution, so the service answers with an error that states the minimum.
- **`max_risk`** is the risk of the portfolio with the highest expected return. Above it
  the answer stays the same, because no other portfolio earns more.

With the sample file and `max_weight=0.15`, the range goes from 1.26% to 2.84%.
This is why `risk_level=1.0`, which means 100%, does not limit the risk in the example above.

## Run it locally

Requires [uv](https://docs.astral.sh/uv/), which also installs Python 3.12 if needed.

```bash
cd api
uv sync
uv run uvicorn main:app --reload
```

The docs are then at http://localhost:8000/docs. To run the tests, from `api`:

```bash
uv run pytest
```

Or with Docker, from the root of the repository:

```bash
docker build -t portfolio-optimizer api
docker run --rm -p 8000:8000 portfolio-optimizer
```

## Project structure

| File | Responsibility |
| --- | --- |
| [`api/main.py`](api/main.py) | HTTP: receives the request and returns JSON |
| [`api/data.py`](api/data.py) | Reads and validates the CSV |
| [`api/optimizer.py`](api/optimizer.py) | Finds the optimal portfolio |
| [`api/tests`](api/tests) | Tests, run against the sample file |

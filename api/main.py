from typing import Annotated

from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from data import load_returns
from errors import InvalidRequestError
from optimizer import optimize_portfolio

MAX_FILE_BYTES = 5 * 1024 * 1024


class Metrics(BaseModel):
    annual_return: float = Field(description="Average past return, per year")
    asset_returns: dict[str, float] = Field(
        description="Average past return of each asset in the portfolio, per year"
    )
    risk: float = Field(description="Daily CVaR 95% of the portfolio")
    min_risk: float = Field(description="Lowest risk possible with this max_weight")
    max_risk: float = Field(description="Above this risk the portfolio stays the same")


class OptimizationResponse(BaseModel):
    optimal_portfolio: dict[str, float]


class DetailedResponse(OptimizationResponse):
    metrics: Metrics


app = FastAPI(
    title="Portfolio Optimizer",
    description="Highest expected return within a maximum risk (CVaR 95%).",
)

# The API is public and has no cookies or sessions, so any website may call it.
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["POST"])


@app.exception_handler(InvalidRequestError)
def handle_invalid_request(_: Request, error: InvalidRequestError) -> JSONResponse:
    return JSONResponse(status_code=422, content={"detail": str(error)})


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


# Both endpoints receive the same request and share this calculation.
# A plain `def` runs in a worker thread, so it does not block the server.
def calculate(
    file: Annotated[
        UploadFile, File(description="CSV: dates in rows, tickers in columns")
    ],
    risk_level: Annotated[
        float, Form(gt=0, description="Maximum daily CVaR 95%. 0.02 means 2%")
    ],
    max_weight: Annotated[
        float, Form(gt=0, le=1, description="Maximum weight per asset. 0.15 means 15%")
    ],
) -> DetailedResponse:
    content = file.file.read(MAX_FILE_BYTES + 1)
    if len(content) > MAX_FILE_BYTES:
        raise HTTPException(status_code=413, detail="The file is larger than 5 MB.")

    portfolio = optimize_portfolio(load_returns(content), risk_level, max_weight)

    weights = {
        ticker: round(weight, 8)
        for ticker, weight in portfolio.weights.items()
        if weight > 0
    }
    return DetailedResponse(
        optimal_portfolio=weights,
        metrics=Metrics(
            annual_return=portfolio.annual_return,
            asset_returns={
                ticker: portfolio.asset_returns[ticker] for ticker in weights
            },
            risk=portfolio.risk,
            min_risk=portfolio.min_risk,
            max_risk=portfolio.max_risk,
        ),
    )


Calculation = Annotated[DetailedResponse, Depends(calculate)]


@app.post("/optimize-portfolio")
def optimize(result: Calculation) -> OptimizationResponse:
    return OptimizationResponse(optimal_portfolio=result.optimal_portfolio)


@app.post("/optimize-portfolio/details")
def optimize_with_details(result: Calculation) -> DetailedResponse:
    return result

"""Read and validate the daily returns CSV."""

from io import BytesIO

import numpy as np
import pandas as pd

from errors import InvalidRequestError

# CVaR 95% averages the worst 5% of days, so 60 days leave only 3 in the tail.
MIN_DAYS = 60


def load_returns(content: bytes) -> pd.DataFrame:
    """Return a table with one row per day and one column per ticker."""
    try:
        returns = pd.read_csv(BytesIO(content), index_col=0)
    except (ValueError, UnicodeDecodeError) as error:
        raise InvalidRequestError("The file is not a valid CSV.") from error

    if returns.columns.empty:
        raise InvalidRequestError(
            "The CSV must have a date column followed by one column per ticker."
        )

    if pd.api.types.is_numeric_dtype(returns.index):
        raise InvalidRequestError("The first column of the CSV must contain dates.")

    # A day is only usable when every asset has a return.
    returns = returns.dropna()

    if len(returns) < MIN_DAYS:
        raise InvalidRequestError(
            f"At least {MIN_DAYS} days with returns for every asset are required, "
            f"but the file has {len(returns)}."
        )

    text_columns = returns.select_dtypes(exclude="number").columns
    if len(text_columns) > 0:
        raise InvalidRequestError(
            "These columns have values that are not numbers: "
            f"{', '.join(text_columns)}."
        )

    if not np.isfinite(returns.to_numpy()).all():
        raise InvalidRequestError("Returns must be finite numbers.")

    return returns

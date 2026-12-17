from pathlib import Path

import pytest

from data import load_returns

SAMPLE_CSV = Path(__file__).parents[2] / "data" / "returns.csv"


@pytest.fixture(scope="session")
def sample_csv() -> bytes:
    return SAMPLE_CSV.read_bytes()


@pytest.fixture(scope="session")
def returns(sample_csv):
    return load_returns(sample_csv)

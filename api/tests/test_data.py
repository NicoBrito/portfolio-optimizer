import pytest

from data import load_returns
from errors import InvalidRequestError


def make_csv(value: str = "0.01", days: int = 60) -> bytes:
    rows = [f"day-{day},{value},0.02" for day in range(days)]
    return "\n".join([",AAA,BBB", *rows]).encode()


def test_sample_file_drops_the_empty_first_day(returns):
    assert returns.shape == (501, 12)
    assert returns.index[0] == "2023-05-16"


def test_accepts_the_minimum_number_of_days():
    assert load_returns(make_csv(days=60)).shape == (60, 2)


@pytest.mark.parametrize(
    ("content", "message"),
    [
        (b"", "not a valid CSV"),
        (b"\xff\xfe\x00", "not a valid CSV"),
        (b"date\n2024-01-01", "one column per ticker"),
        (b"AAA,BBB\n0.01,0.02", "must contain dates"),
        (make_csv(days=59), "At least 60 days"),
        (make_csv(value="hello"), "not numbers: AAA"),
        (make_csv(value="inf"), "finite"),
    ],
)
def test_rejects_invalid_files(content, message):
    with pytest.raises(InvalidRequestError, match=message):
        load_returns(content)

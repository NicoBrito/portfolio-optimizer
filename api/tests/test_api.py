import pytest
from fastapi.testclient import TestClient

from main import MAX_FILE_BYTES, app

client = TestClient(app)


def post(
    content: bytes, risk_level="0.02", max_weight="0.15", path="/optimize-portfolio"
):
    return client.post(
        path,
        files={"file": ("returns.csv", content)},
        data={"risk_level": risk_level, "max_weight": max_weight},
    )


@pytest.mark.parametrize("risk_level", ["0.02", "1.0"])
def test_returns_the_optimal_portfolio(sample_csv, risk_level):
    response = post(sample_csv, risk_level=risk_level)
    body = response.json()
    weights = body["optimal_portfolio"].values()

    assert response.status_code == 200
    assert body.keys() == {"optimal_portfolio"}
    assert sum(weights) == pytest.approx(1)
    assert all(0 < weight <= 0.15 + 1e-6 for weight in weights)


def test_details_add_metrics_to_the_same_portfolio(sample_csv):
    details = post(sample_csv, path="/optimize-portfolio/details").json()
    portfolio = details["optimal_portfolio"]
    metrics = details["metrics"]

    assert portfolio == post(sample_csv).json()["optimal_portfolio"]
    assert metrics["asset_returns"].keys() == portfolio.keys()
    assert metrics["min_risk"] <= metrics["risk"] <= 0.02 + 1e-6


def test_explains_why_the_risk_is_too_low(sample_csv):
    response = post(sample_csv, risk_level="0.01")

    assert response.status_code == 422
    assert "lowest possible risk is 0.0126" in response.json()["detail"]


def test_rejects_a_file_that_is_not_a_csv_of_returns():
    assert post(b"hello").status_code == 422


def test_rejects_a_file_that_is_too_large():
    assert post(b"0" * (MAX_FILE_BYTES + 1)).status_code == 413


@pytest.mark.parametrize(
    ("risk_level", "max_weight"),
    [("0", "0.15"), ("nan", "0.15"), ("high", "0.15"), ("0.02", "0"), ("0.02", "1.1")],
)
def test_rejects_parameters_out_of_range(sample_csv, risk_level, max_weight):
    assert post(sample_csv, risk_level, max_weight).status_code == 422


def test_the_web_page_can_call_the_api_from_another_domain():
    response = client.options(
        "/optimize-portfolio",
        headers={
            "Origin": "https://example.github.io",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert response.headers["access-control-allow-origin"] == "*"

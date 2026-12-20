"""Offline controls for the public market replay."""

from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest


@pytest.fixture
def market(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    import market_replay

    return market_replay


def test_reference_isolation_and_censoring(market):
    held = SimpleNamespace(year=2023, reference=False, ids=["b", "c"])
    ref = SimpleNamespace(year=2023, reference=True, ids=["a", "b"])
    later = SimpleNamespace(year=2024, reference=True, ids=["b"])
    m = market.prices([held, ref, later], 2023, ["c"])
    assert m[0].to_dict() == {"a": 1, "b": 2, "c": 181}
    held.ids.reverse()
    pd.testing.assert_frame_equal(m, market.prices([held, ref], 2023, ["c"]))


def test_risk_window(market):
    d = pd.DataFrame({"position": ["RB", "RB"], "adp": [40, 46]}, index=list("ab"))
    m = pd.DataFrame([[37, 38, 59, 60], [42, 60, 61, 181]], index=d.index)
    assert market.survival(m, d, 47, 48)["a"] == (1, 1)
    base, p = market.survival(m, d, 36, 59)["a"]
    assert base == pytest.approx(4 / 7)
    assert p == pytest.approx((1 + 5 * base) / 8)


def test_forecast_interval_ignores_current_points(market):
    prev = pd.DataFrame(dict(adp=[22, 89], target=[20, 50], blend=[30, 40]))
    d = pd.DataFrame(dict(adp=[40], blend=[5], target=[1e6]))
    got = market.intervals(prev, d)
    assert got.lower.item() == 0 and got.upper.item() == pytest.approx(13)


def test_rank_cutoff(market, tmp_path):
    path = tmp_path / "board.csv"
    d = pd.DataFrame(dict(year=[2024], as_of="2024-08-01T03:00:00Z", sleeper_id="1", rank=10))
    d.to_csv(path, index=False)
    assert market.ranks(path) == {(2024, "1"): 10}
    d.assign(as_of="2024-08-01T04:00:00Z").to_csv(path, index=False)
    with pytest.raises(ValueError):
        market.ranks(path)


def test_opportunity_and_logged_support(market):
    assert market.cost([10, 7, 4, 1], [1, 0, 0, 0]) == 0
    assert market.cost([10, 7, 4, 1], [0, 0.5, 0, 0]) == 6
    plans = {"blend": ([["a", "b"], ["c", "d"]], 0)}
    assert market.logged(plans, "d", set(), {})[0] == "own"
    assert market.logged(plans, "x", {"c", "d"}, {})[0] == "empty"
    assert market.logged(plans, "x", {"c"}, {"a": 10, "d": 1})[1]["blend"] == 11


def test_removal_reweights_rooms(market):
    d = pd.DataFrame(
        dict(
            room=[1, 1, 2],
            a=[5, 7, 9],
            b=1,
            a_ids=[("p", "q"), ("u", "v"), ("w", "z")],
            b_ids=[("q", "r"), ("u", "x"), ("w", "t")],
        )
    )
    result = market.dependence(d, "a", "b")
    assert result["loo_min"] == pytest.approx(5)
    assert result["loo_max"] == pytest.approx(7)

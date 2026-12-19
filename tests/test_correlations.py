"""Distribution comparisons preserve margins and common game draws."""
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from streamer.league.model import PlayerRow

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def scripts(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))


def test_crps_including_negative_scores():
    from build_correlations import crps
    x = np.array([[0., 2.], [-1., -1.]])
    np.testing.assert_allclose(crps(x, np.array([1., -3.])), [.5, 2.])


def test_marginals_preserved():
    from build_correlations import variants
    x = np.arange(300).reshape(100, 3)
    models = dict(variants(x, np.random.default_rng(17)))
    for sample in models.values():
        np.testing.assert_array_equal(np.sort(sample, axis=0), x)
    np.testing.assert_array_equal(models["half"][50:], x[50:])
    assert not np.array_equal(models["independent"][:, 0]+1, models["independent"][:, 1])


def test_shared_factor_and_missing_scores():
    from build_correlations import grade, simulate
    players = [PlayerRow(player_id=role, name="", position=role[:2] if role != "DST" else role,
                         team=team, nfl_opponent="SEA" if team == "KC" else "KC",
                         role=role, projection=14., projection_sd=6.)
               for role, team in [("QB", "SEA"), ("WR1", "SEA"), ("WR2", "SEA"), ("DST", "KC")]]
    rng = np.random.default_rng(123)
    x = simulate(players, rng)
    g = grade(players, np.array([14., 2., np.nan, -2.]), x, rng).set_index("pair")
    assert len(g) == 3
    assert g.at["same_QB_WR", "predicted"] > .1
    assert g.at["opp_QB_DST", "predicted"] < -.1


def test_clustered_error_counts_games():
    from score_correlations import paired
    assert paired(pd.Series([1., 1., 3., 3.]), pd.Series([1, 1, 2, 2])) == (2., 1.)
    assert np.isnan(paired(pd.Series([0., 1.]), pd.Series([1, 1]))[1])


def test_offline_correlation_scores():
    from score_correlations import score
    d = pd.read_csv(ROOT / "reports/correlations.csv.gz")
    history = d[d.year < 2026]
    assert history.groupby("profile").game.nunique().tolist() == [1023, 1023]
    assert len(history) == 183094 and len(d) - len(history) == 96
    expected = pd.read_csv(ROOT / "reports/correlation_scores.csv")
    actual = score(d)
    actual["period"] = actual.period.astype(str)
    pd.testing.assert_frame_equal(actual, expected, atol=1e-8)

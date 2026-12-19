"""Checks for independent paired lineup validation and uncertainty diagnostics."""
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def scripts(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))


def test_paired_standard_error_and_half_credit():
    from verify_lineup_choices import estimate
    draws = np.array([[0., .5, 1., 0., 1.], [0., 1., 1., 0., 1.]])
    diff = draws[1] - draws[0]
    assert estimate(draws, 1.) == pytest.approx((diff.mean(), diff.std(ddof=1)/np.sqrt(5)))
    assert estimate(draws[::-1], .91)[0] == pytest.approx(-estimate(draws, .91)[0])
    assert estimate(draws[[0, 0]], .91) == pytest.approx((0., 0.))


def test_verification_requires_both_checks_but_leaves_ties():
    from score_lineup_verification import keep
    assert keep(0., -.01, .005)
    assert not keep(.1, .0049, 0.)
    assert not keep(.1, .005, .003)
    assert keep(.1, .005, .0025)


def test_separate_streams_and_shared_opponent(monkeypatch):
    from verify_lineup_choices import verify, lineup
    from streamer.league.model import PlayerRow
    players = [PlayerRow(player_id=str(i), name="Fixture", position="WR", team="KC",
                         projection=12., projection_sd=6.) for i in range(3)]
    arms = [SimpleNamespace(starters={"WR": [p]}) for p in players[:2]]
    samples = []
    original = lineup.sample_points

    def trace(*args, **kwargs):
        x = original(*args, **kwargs)
        samples.append(x)
        return x

    monkeypatch.setattr(lineup, "sample_points", trace)
    checks = [verify(players[:2], players[2:], *arms, 72, 500, stream) for stream in (1, 2, 1)]
    assert checks[0] == checks[2]
    assert not np.array_equal(samples[0], samples[1])
    x = samples[0]
    expected = [lineup.calibrated(((col > x[:, 2]) + .5*(col == x[:, 2])).mean()) for col in x[:, :2].T]
    assert checks[0][0] == pytest.approx(expected[1] - expected[0])


def test_inputs_cannot_see_audit_or_outcome():
    from score_lineup_verification import evaluate, diagnostic
    d = pd.DataFrame(dict(profile="espn", draft=1, year=2025, seat=0, week=[1, 2], short=False,
                          changed=True, complete=True, repeat=False, swaps=False, ev_prob=.504,
                          win_prob=.506, cost=.2, risk=0., ev_score=10., win_score=11., opponent=10.,
                          edge_check=.1, edge=[.008, .002], se=.002, audit=.01, audit_se=.001))
    first = evaluate(d)
    assert first.retained.tolist() == [True, False]
    assert first.verified.tolist() == [1., .5]
    assert diagnostic(first)["visible_uncertain"] == 1
    second = evaluate(d.assign(audit=-.2, win_score=1., edge_check=-.5, repeat=True))
    pd.testing.assert_series_equal(first.retained, second.retained)
    with pytest.raises(ValueError):
        evaluate(d.assign(edge=np.nan))


def test_offline_verification_tables_and_display():
    from score_lineup_verification import score, examples
    directory = ROOT / "reports"
    panel = pd.read_csv(directory / "lineup_verification.csv.gz")
    with pytest.raises(ValueError):
        score(panel.iloc[:-1])
    tables = score(panel)
    for name, result in zip(("scores", "uncertainty"), tables):
        result["season"] = result.season.astype(str)
        saved = pd.read_csv(directory / f"verification_{name}.csv")
        pd.testing.assert_frame_equal(result, saved, atol=1e-8)
    assert examples(panel) == (directory / "verification_examples.md").read_text()

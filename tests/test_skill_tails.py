"""Regression checks for weekly scoring forecasts and the separate archive."""
import base64
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from streamer.league.model import PlayerRow
from streamer.roster import lineup, outcome, skill_tails, vegas

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def scripts(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))


@pytest.mark.parametrize("pos,q", [("QB", 1.), ("WR", .72), ("RB", .91), ("TE", 0.)])
def test_exact_marginal_tracks_optimizer(pos, q):
    p = PlayerRow(player_id="p", name="Example", team="SEA", position=pos,
                  projection=14*q, projection_sd=9., play_probability=q, outcome_sd=7.)
    expected = skill_tails.distribution(p)
    x = lineup.sample_points([p], 200000, np.random.default_rng(100))[:, 0]
    assert expected["play"] == q
    assert expected["boom"] == pytest.approx((x >= lineup.BIG_WEEK).mean(), abs=.005)
    assert expected["bust"] == pytest.approx((x <= 5).mean(), abs=.005)
    assert expected["floor15"] == pytest.approx(np.quantile(x, .15), abs=.12)
    assert expected["ceiling85"] == pytest.approx(np.quantile(x, .85), abs=.12)
    p.actual_points = 0.
    assert skill_tails.distribution(p) == {}


def test_flat_segments_and_clipped_endpoints_count_inclusively(monkeypatch):
    monkeypatch.setattr(outcome, "shape", lambda *_: (
        np.array([.1, .3, .7, .9]), np.array([-1., -1., 2., 2.])))
    p = PlayerRow(player_id="p", name="Example", team="SEA", position="RB",
                  projection=10., projection_sd=5.)
    got = skill_tails.distribution(p)
    assert got == pytest.approx(dict(boom=.3, bust=.3, floor15=5, ceiling85=20, play=1))


def test_archive_timing_rounding_and_locks():
    from build_skill_tails import extract, snapshots
    assert snapshots([(2, "a"), (5, "b")], {"KC": 2, "SEA": 5, "ATL": 6}) == {
        (2, "a"): ["SEA"], (5, "b"): ["ATL"]}
    player = dict(n="Example", pos="WR", tm="SEA", p=10., l=False, f=False)
    draws = np.tile(np.array([[50, 0, 0], [200, 0, 0]], dtype="<i2"), (2500, 1))
    data = dict(players=[player, dict(player, l=True), dict(player, f=True)], n=5000, m=3,
                s=base64.b64encode(draws.tobytes()).decode())
    html = "".join(f'<details class="card" id="ed-{p}"><script type="application/json" '
                   f'class="ed-data">{json.dumps(data)}</script></details>'
                   for p in ["espn", "espn-ideal", "yahoo"])
    records = list(extract(html, ["SEA"]))
    assert [r["profile"] for r in records] == ["espn", "yahoo"]
    assert all(r["boom"] == r["bust"] == .5 and r["floor15"] == 5 and r["ceiling85"] == 20
               for r in records)


def test_forward_training_excludes_later_scores_and_unknowns():
    import score_skill_tails as audit
    d = pd.DataFrame(dict(profile=["espn"] * 5 + ["yahoo"], position="RB",
                          year=[2022, 2022, 2023, 2023, 2026, 2022],
                          forecast=[6, 6, 6, 15, 6, 6], source=["stats", "unknown"] + ["stats"] * 4,
                          score=[0, None, 30, 20, 1, 0], play=1., floor15=0.,
                          ceiling85=12., boom=.1, bust=.3))
    frame = audit.prepare(d)
    got = audit.correct(frame, 2023)
    assert got.loc[2, "bust"] == pytest.approx(.3 + .7/101)
    assert got.loc[3, "bust"] == .3
    assert audit.summary(got)["covered"] == 0.
    assert audit.summary(frame.iloc[[0]])["at_floor"] == 1.
    frame.loc[2:, "score"] = -1
    pd.testing.assert_frame_equal(audit.correct(frame, 2023)[audit.TARGETS], got[audit.TARGETS])
    with pytest.raises(ValueError):
        audit.correct(frame, 2026)


@pytest.mark.parametrize("profile", ["espn", "yahoo"])
def test_future_log_recovered_after_deadline_change(tmp_cfg, profile):
    from grade_skill_tails import timely
    from test_forecast_deadlines import EARLY, KICK, schedule
    from test_unit_props import _snap

    cfg = tmp_cfg.for_profile(profile)
    snap = _snap()
    snap.season = 2027
    p = snap.teams[0].roster[1]
    p.nfl_id = "id"
    p.projection_sd = 8.
    expected = skill_tails.distribution(p)
    schedule(cfg, season=2027)
    vegas.log_projections(snap, cfg, EARLY)
    p.projection = 30.
    vegas.log_projections(snap, cfg, KICK - pd.Timedelta(minutes=10))
    assert timely(cfg).boom.item() > expected["boom"]
    schedule(cfg, "12:30", season=2027)
    vegas.log_projections(snap, cfg, KICK)
    assert timely(cfg).boom.item() == expected["boom"]


def test_offline_reports_reproduce():
    import score_skill_tails as audit
    d = pd.read_csv(ROOT / "reports/skill_tails.csv.gz")
    assert not {"name", "team", "player", "nfl_id", "player_id"}.intersection(d.columns)
    assert d[d.score.notna()].groupby(d.year == 2026).size().tolist() == [24057, 281]
    for key, result in audit.score(d).items():
        saved = pd.read_csv(ROOT / "reports" / (key + ".csv"))
        year = "year" if "year" in result else "period"
        result[year] = result[year].astype(str)
        pd.testing.assert_frame_equal(saved, result, check_dtype=False, atol=1e-8)

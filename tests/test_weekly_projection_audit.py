"""Offline projection audit tests using synthetic weekly observations."""
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def scripts(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))


def fixture():
    games = pd.DataFrame(dict(team="KC", week=[8, 9, 10, 12, 13], game=range(1, 6)))
    rows = []
    for g in games.itertuples():
        for pid in ["a", "b"]:
            rows.append(dict(team=g.team, week=g.week, game=g.game, position="RB", player=pid,
                             score=20 if g.game == 4 else 5, offense_snaps=15, source="stats",
                             work=9 if pid == "b" or g.game == 4 else 4))
    forecasts = pd.DataFrame(dict(week=13, team="KC", player=["a", "b", "c"], position="RB",
                                  status=["", "OUT", ""], forecast=[10., 0., 9.]))
    return forecasts, pd.DataFrame(rows), games


def test_bye_last_game_and_no_outcome_leakage():
    from audit_weekly_projections import features
    f, obs, games = fixture()
    d = features(f, obs, games).set_index("player")
    assert d.at["a", "injury"] and d.at["a", "late_rise"] and d.at["a", "breakout"]
    assert not d.at["c", "injury"] and d.at["c", "source"] == "unknown"
    obs.loc[obs.week == 13, ["score", "work", "offense_snaps"]] = [77, 50, 0]
    changed = features(f, obs, games).set_index("player")
    labels = ["source", "score", "offense_snaps"]
    pd.testing.assert_frame_equal(d.drop(columns=labels), changed.drop(columns=labels))


def test_injury_requires_prior_work_and_status_and_rise_requires_continuity():
    from audit_weekly_projections import features
    f, obs, games = fixture()
    f.loc[f.player == "b", "status"] = "Q"
    assert not features(f, obs, games).injury.any()
    f.loc[f.player == "b", "status"] = "IR"
    obs.loc[obs.player == "b", "work"] = 7
    obs.loc[obs.week == 8, "team"] = "LA"
    d = features(f, obs, games)
    assert not d.injury.any() and not d.rise.any() and not d.breakout.any()
    f, obs, games = fixture()
    obs.loc[obs.week == 12, "offense_snaps"] = 0
    assert not features(f, obs, games).rise.any()


def test_offset_never_reads_target_or_later_seasons():
    from score_weekly_projections import forward
    d = pd.DataFrame(dict(year=[2022, 2023, 2024, 2025, 2026], error=[3., 2., 100., 50., 300.]))
    assert forward(d, 2024) == pytest.approx(5/52)
    assert forward(d, 2022) is None and forward(d, 2026) is None
    d.loc[d.year >= 2024, "error"] = -300
    assert forward(d, 2024) == pytest.approx(5/52)


def test_bands_exclude_own_cohort_other_seasons_and_sparse_controls():
    from score_weekly_projections import evaluate
    d = pd.DataFrame(dict(year=[2022]*11 + [2023], position="QB", band=7,
                          error=[5.] + [1.]*10 + [500.], rise=[True] + [False]*11))
    assert evaluate(d, "rise").gap.iloc[0] == 4
    assert evaluate(d.drop(index=1), "rise").gap.isna().all()


def test_statless_snaps_and_inactive_are_zero_missing_feeds_fail(tmp_path):
    from types import SimpleNamespace
    from audit_weekly_projections import observations
    cfg = SimpleNamespace(raw_dir=tmp_path, _profile={})
    games = pd.DataFrame(dict(team=["KC"], week=[4], game_id=["g"], game=[4]))
    data = games.assign(player_id="p", fantasy_points_ppr=5., position="RB", attempts=0, carries=6, targets=1)
    data.to_parquet(tmp_path / "player_stats_2025.parquet")
    snaps = games.assign(pfr_player_id="q", offense_snaps=15)
    snaps.to_parquet(tmp_path / "snap_counts_2025.parquet")
    rosters = pd.DataFrame(dict(week=4, team="KC", pfr_id=list("pqrs"), gsis_id=list("pqrs"),
                                position="RB", status=["ACT", "ACT", "INA", "ACT"]))
    rosters.to_parquet(tmp_path / "rosters_weekly_2025.parquet")
    d = observations(cfg, 2025, games).set_index("player")
    assert d.at["q", "score"] == d.at["r", "score"] == 0
    assert d.at["q", "source"] == "snap_zero" and pd.isna(d.at["s", "score"])
    snaps.iloc[:0].to_parquet(tmp_path / "snap_counts_2025.parquet")
    with pytest.raises(ValueError, match="Incomplete"):
        observations(cfg, 2025, games)


def test_offline_panel_matches_tables_without_cache(tmp_path, monkeypatch, capsys):
    from score_weekly_projections import panel, score, tables, transfer
    monkeypatch.chdir(tmp_path)
    d = pd.read_csv(ROOT / "reports/weekly_audit.csv.gz")
    assert set(panel(d)) == set(d)
    scores, offsets = score(d)
    tables(d, scores, offsets)
    assert capsys.readouterr().out in (ROOT / "DECISIONS.md").read_text()
    for name, frame in (("errors", scores), ("offsets", offsets)):
        expected = pd.read_csv(ROOT / f"reports/weekly_{name}.csv")
        frame["period"] = frame.period.astype(str)
        pd.testing.assert_frame_equal(frame, expected, atol=1e-6, rtol=0)
    adjusted = transfer(d)
    d.loc[d.year == 2026, "score"] = 300.
    assert transfer(d).offset.equals(adjusted.offset)
    with pytest.raises(ValueError, match="coverage"):
        score(d[d.year != 2025])

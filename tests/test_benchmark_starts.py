"""Paired start percentage grading with frozen clocks and synthetic outcomes."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest


@pytest.fixture
def audit():
    from streamer.roster import start_benchmark

    return start_benchmark


@pytest.fixture
def cli(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    import benchmark_starts

    return benchmark_starts


KICK = pd.Timestamp("2026-12-20T18:00:00Z")
EARLY = KICK - pd.Timedelta(hours=1)
LATE = KICK + pd.Timedelta(hours=3)


def player(pid, rate, points, projection, **kwargs):
    base = dict(
        platform="espn",
        season=2026,
        week=15,
        position="WR",
        player_id=pid,
        team="KC",
        game_id="g",
        current=KICK,
        kickoff=KICK,
        synced_at=EARLY,
        percent_started=rate,
        percent_owned=80,
        actual=points,
        blended_projection=projection,
        finished=True,
    )
    return base | kwargs


def test_two_deadlines_before_deduplication(audit):
    first = player("a", 0, 2, 10)
    first.pop("current")
    rates = pd.DataFrame(
        [
            first,
            first | dict(synced_at=KICK, percent_started=71, kickoff=LATE),
            first | dict(synced_at=EARLY + pd.Timedelta(minutes=1), kickoff=EARLY),
            first | dict(synced_at="2026-12-20T17:03:00"),
            first | dict(game_id="switched"),
            first | dict(player_id="b", percent_started=95),
            first
            | dict(player_id="b", synced_at=EARLY + pd.Timedelta(minutes=3), percent_started=None),
        ]
    )
    calendar = rates.iloc[:1][audit.GAME + ["kickoff", "finished"]]
    d = audit.latest_rates(rates, calendar, LATE).set_index("player_id")
    assert len(d) == 2 and d.loc["a", "percent_started"] == 0
    assert pd.isna(d.loc["b", "percent_started"])
    assert audit.latest_rates(rates, calendar, EARLY).percent_started.sum() == 95
    with pytest.raises(ValueError, match="Ambiguous"):
        audit.latest_rates(pd.DataFrame([first, first]), calendar, LATE)


def test_same_kickoff_close_pairs_and_ties(audit):
    d = pd.DataFrame(
        [
            player("a", 90, 6, 9, ecr_week_pos_rank=2),
            player("b", 10, 14, 11, ecr_week_pos_rank=1),
            player("c", 40, 30, 11, current=LATE, ecr_week_pos_rank=3),
        ]
    )
    assert audit.compare(d, audit.FINAL, 1)["pairs"] == 0
    out = audit.compare(d, audit.FINAL, 2)
    assert out["players"] == 2 and out["pairs"] == out["disagreements"] == 1
    assert out["crowd_accuracy"] == 0 and out["source_accuracy"] == 1
    assert out["points_gain"] == -8
    assert audit.compare(d, "ecr_week_pos_rank", None)["source_accuracy"] == 1
    tie = audit.compare(d.assign(percent_started=5), audit.FINAL, None)
    assert tie["crowd_accuracy"] == 0.5 and tie["points_gain"] == -4
    assert tie["disagreements"] == 0 and tie["crowd_ties"] == 1
    push = audit.compare(d.assign(actual=0), audit.FINAL, 2)
    assert push["decisive"] == 0 and np.isnan(push["source_accuracy"])
    assert push["points_gain"] == 0


def test_paired_coverage_by_source_week_and_position(audit):
    d = pd.DataFrame(
        [
            player("a", 90, 8, 11),
            player("b", 20, 0, 12),
            player("c", 30, 10, 10, platform_projection=8),
            player("d", None, 5, 5),
            player("e", 50, None, 9, finished=False),
            player("f", 55, None, 10),
            player("g", 3, 7, 7, position="TE"),
            player("h", 40, 12, 10, week=16),
        ]
    )
    for col in audit.SOURCES:
        if col not in d:
            d[col] = np.nan
    coverage, scores = audit.reports(d)
    row = coverage[coverage.eligible == 6].iloc[0]
    assert row.graded == 3 and row.pending == row.unresolved == 1
    assert scores.loc[scores.source == "platform_projection", "pairs"].sum() == 0
    summary = audit.summarize(scores)
    pooled = summary[(summary.source == audit.FINAL) & (summary.within_points == "all")].iloc[0]
    assert pooled.pairs == 3 and pooled.player_weeks == 3 and pooled.weeks == 1
    assert pooled.points_gain == pytest.approx((8 + 0 + 10) / 3)


def test_completed_skill_feed_and_ambiguous_identity(audit, tmp_cfg, monkeypatch):
    d = pd.DataFrame([player("a", 0, 1, 8), player("b", 3, 0, 3), player("c", 4, 2, 11)])
    rates = d.drop(columns=["actual", audit.FINAL])
    forecast = d[audit.PLAYER + [audit.FINAL]].assign(nfl_id=["1", "2", "2"])
    for col in audit.SOURCES[1:5]:
        forecast[col] = 0
    tmp_cfg.results_dir.mkdir(exist_ok=True, parents=True)
    forecast.to_parquet(tmp_cfg.results_dir / "skill_log.parquet")
    monkeypatch.setattr(audit.deadlines, "eligible", lambda frame, *args: frame)
    cal = d.iloc[:1][audit.GAME + ["finished", "kickoff"]]
    monkeypatch.setattr(audit, "observations", lambda *args: pytest.fail("pending week"))
    assert "actual" not in audit.skill_rows(tmp_cfg, rates, cal.assign(finished=False), LATE, False)
    monkeypatch.setattr(
        audit,
        "observations",
        lambda *args: d.iloc[:2][audit.GAME].assign(player=["1", "2"], score=[0, 12]),
    )
    graded = audit.skill_rows(tmp_cfg, rates, cal, LATE, False)
    assert graded.actual.iloc[0] == 0 and graded.actual.isna().sum() == 2
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    with pytest.raises(RuntimeError, match="runner-only"):
        audit.skill_rows(tmp_cfg, rates, cal, LATE, True)


def test_kicker_requires_identity_and_matched_outcome(audit, tmp_cfg):
    tmp_cfg.results_dir.mkdir(exist_ok=True, parents=True)
    d = pd.DataFrame(
        [player("1", 75, None, 10, position="K"), player("2", 12, None, 3, position="K")]
    )
    rates = d.drop(columns=["actual", audit.FINAL])
    cal = d.iloc[:1][audit.GAME + ["kickoff", "finished"]].assign(opponent="LV")
    units = cal[audit.units.GAME].assign(
        position="K",
        player_id="starter",
        expected_points=7,
        baseline_points=6,
        starter_status="matched",
        actual_kicker="starter",
        actual_points=9,
    )
    units.to_parquet(tmp_cfg.results_dir / "history.parquet")
    units.to_parquet(audit.units.forecast_path(tmp_cfg))
    pd.DataFrame(
        dict(
            week=[15, 15],
            team="KC",
            position="K",
            gsis_id=["backup", "starter"],
            **{tmp_cfg.profile + "_id": ["1", "2"]},
        )
    ).to_parquet(tmp_cfg.raw_dir / "rosters_weekly_2026.parquet")
    from unittest.mock import patch

    with patch.object(audit.units, "select", return_value=units):
        out = audit.unit_rows(tmp_cfg, rates, cal, LATE)
        assert pd.isna(out.actual.iloc[0]) and out.actual.iloc[1] == 9
        assert out[audit.FINAL].count() == 1
        units.assign(starter_status="changed").to_parquet(tmp_cfg.results_dir / "history.parquet")
        assert audit.unit_rows(tmp_cfg, rates, cal, LATE).actual.isna().all()


def test_refresh_public_feeds_once_across_platforms(tmp_cfg, monkeypatch, cli):
    import nflreadpy

    from streamer.data import nflverse

    for profile in ("espn", "yahoo"):
        path = tmp_cfg.for_profile(profile).results_dir
        path.mkdir(parents=True, exist_ok=True)
        pd.DataFrame({"season": [2026, 2026]}).to_parquet(path / "start_rates.parquet")
    monkeypatch.setattr(cli, "get_config", tmp_cfg.for_profile)
    monkeypatch.setattr(nflverse, "load_schedules", lambda cfg, refresh: None)
    from types import SimpleNamespace

    calls = []

    def loader(seasons):
        calls.append(seasons)
        return SimpleNamespace(to_pandas=lambda: pd.DataFrame({"season": seasons}))

    for name in ("player_stats", "rosters_weekly", "snap_counts"):
        monkeypatch.setattr(nflreadpy, "load_" + name, loader)
    cli.refresh_public()
    assert calls == [[2026]] * 3
    assert len(list(tmp_cfg.raw_dir.glob("*_2026.parquet"))) == 3


def test_auto_scorecard_pending_graded_and_repeated(tmp_cfg, audit, monkeypatch):
    import json

    from streamer.data import cache
    from streamer.roster.page import _start_scorecard

    tmp_cfg.results_dir.mkdir(parents=True, exist_ok=True)
    assert audit.publish(tmp_cfg, 2026, live=True) is None
    (tmp_cfg.results_dir / "start_rates.parquet").touch()
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    monkeypatch.setattr(cache, "cached_frame", lambda *a, **kw: None)
    data = pd.DataFrame(
        [player("one", 50, None, 10, finished=False), player("two", 90, None, 9, finished=False)]
    )
    for col in audit.SOURCES:
        if col not in data:
            data[col] = np.nan

    def load(cfg, now, consensus, season):
        assert season == 2026 and not consensus
        return data

    monkeypatch.setattr(audit, "load", load)
    path = tmp_cfg.results_dir / "start_scorecard.json"
    offline = audit.publish(tmp_cfg, 2026, live=False)
    assert not path.exists()
    assert "2 pending" in _start_scorecard(offline)
    assert "Waiting" in _start_scorecard(offline)
    assert "Pts / pair" not in _start_scorecard(offline)
    data["actual"] = [6.0, 14.0]
    data["finished"] = True
    for _ in range(2):
        card = audit.publish(tmp_cfg, 2026, live=True)
        assert json.loads(path.read_text()) == card
        assert "player_id" not in path.read_text()
        view = _start_scorecard(card)
        assert "+8.00 points" in view and "100.0%" in view and "WR" in view
        assert card["positions"][0]["pairs"] == 1
    data["actual"] = [0.0, 0.0]
    view = _start_scorecard(audit.publish(tmp_cfg, 2026, live=True))
    assert "—" in view and "nan" not in view.lower()
    assert _start_scorecard(None) == ""

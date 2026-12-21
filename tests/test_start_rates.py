"""Pregame start rates from public platform fields, without network access."""

from types import SimpleNamespace

import pandas as pd
import pytest

from fixtures_yahoo_web import free_agent_page, team_page
from streamer.league import espn, start_rates, yahoo, yahoo_web
from streamer.league.model import LeagueSnapshot, PlayerRow, TeamRow


def test_sources():
    raw = SimpleNamespace(
        playerId=1, position="TE", proTeam="KC", percent_owned=75, percent_started=0
    )
    assert espn.normalize_player(raw, 2, box=True).percent_started == 0
    raw.percent_started = -1
    assert espn.normalize_player(raw, 2).percent_started is None
    entry = dict(player_id="7", editorial_team_abbr="KC", percent_owned=75)
    assert yahoo.normalize_player(entry).percent_started is None
    assert yahoo.normalize_player(dict(entry, percent_started=33)).percent_started == 33
    p = yahoo_web.parse_roster(team_page())[0][0]
    assert (p.percent_started, p.percent_owned) == (88, 97)
    assert (
        yahoo_web.parse_roster(team_page().replace("% Start", "Rank"))[0][0].percent_started is None
    )
    html = free_agent_page()
    assert yahoo_web.parse_free_agents(html, 3)[0].percent_started is None
    html = html.replace("<th>Current</th>", "<th>% Started</th>")
    p = yahoo_web.parse_free_agents(html, 3)[0]
    assert (p.percent_started, p.percent_owned) == (88, 41)


@pytest.mark.parametrize("value", [False, "NaN", "inf", "<1%", "100.1%", "-1", None])
def test_invalid_rate(value):
    assert start_rates.percentage(value) is None


def example(profile):
    players = [
        PlayerRow(t, "Private", "WR", team=t, percent_started=25, percent_owned=80)
        for t in ("KC", "NE", "CHI", "SEA", "BUF", "GB", "DET", "MIN")
    ]
    players[1].percent_started = 0
    players[2].percent_started = None
    players[-1].on_bye = True
    snap = LeagueSnapshot(
        profile,
        profile,
        "private",
        "private",
        2026,
        2,
        {},
        0,
        [TeamRow("team", "private", roster=players[:2])],
        players[2:],
        None,
        "2026-09-20T13:00:00-04:00",
        extra={"source": "yahoo-web"} if profile == "yahoo" else {"current_week": 2},
    )
    games = pd.DataFrame(
        [
            dict(
                team=team,
                week=week,
                season=2026,
                game_type="REG",
                gameday="2026-09-20",
                gametime=time,
                team_score=score,
                game_id=f"{week}_{team}",
            )
            for team, week, time, score in [
                ("KC", 1, "13:00", 7),
                ("KC", 2, "13:00", None),
                ("NE", 2, "16:25", None),
                ("CHI", 2, "16:25", None),
                ("SEA", 2, None, None),
                ("BUF", 2, "20:20", 14),
                ("GB", 2, "09:30", None),
                ("MIN", 2, "20:20", None),
            ]
        ]
    )
    return snap, games


@pytest.mark.parametrize("profile", ["espn", "yahoo"])
def test_pregame_only_and_history(tmp_cfg, profile):
    cfg = tmp_cfg.for_profile(profile)
    s, games = example(profile)
    assert "percent_started" not in s.to_json()
    assert start_rates.observe(cfg, s, games) == 2
    s.teams[0].roster[1].percent_started = 50
    assert start_rates.observe(cfg, s, games) == 0
    s.synced_at = "2026-09-20T20:24:59Z"
    assert start_rates.observe(cfg, s, games) == 2
    s.synced_at = "2026-09-20T20:25:00Z"
    assert start_rates.observe(cfg, s, games) == 0
    out = pd.read_parquet(cfg.results_dir / start_rates.FILE)
    assert set(out.player_id) == {"NE", "CHI"}
    assert out[out.player_id == "NE"].percent_started.tolist() == [0, 50]
    assert out[out.player_id == "CHI"].percent_started.isna().all()
    assert out.percent_owned.eq(80).all()
    assert (out.synced_at < out.kickoff).all()
    assert not {"name", "league_id", "team_id", "slot", "owner"}.intersection(out.columns)
    assert out.platform.eq(profile).all()


def test_ineligible_weeks(tmp_cfg):
    snap, games = example("espn")
    snap.extra["current_week"] = 1
    assert start_rates.observe(tmp_cfg, snap, games) == 0
    snap.extra = {"current_week": 2}
    assert start_rates.observe(tmp_cfg, snap, games.assign(team_score=None)) == 0
    snap.synced_at = "2026-09-09T16:00:00Z"
    assert start_rates.observe(tmp_cfg, snap, games) == 0
    assert not (tmp_cfg.results_dir / start_rates.FILE).exists()


def test_espn_box_supplement_is_id_matched_and_archive_only(tmp_cfg):
    import json

    snap, games = example("espn")
    p = snap.teams[0].roster[1]
    p.player_id = "-1"
    p.percent_owned = p.percent_started = None

    def get(params, headers):
        assert params["scoringPeriodId"] == 2
        assert json.loads(headers["x-fantasy-filter"])["players"]["filterIds"]["value"] == [-1]
        return {
            "players": [
                {"player": {"id": 9, "ownership": {"percentStarted": 88}}},
                {"player": {"id": -1, "ownership": {"percentStarted": 0, "percentOwned": 23}}},
            ]
        }

    league = SimpleNamespace(espn_request=SimpleNamespace(league_get=get))
    original = snap.to_json()
    snap._roster_rates = espn.roster_rates(league, 2, snap)
    assert snap._roster_rates == {"-1": (0, 23)}
    start_rates.observe(tmp_cfg, snap, games)
    out = pd.read_parquet(tmp_cfg.results_dir / start_rates.FILE).set_index("player_id")
    assert out.loc["-1", "percent_started"] == 0
    assert out.loc["-1", "percent_owned"] == 23
    assert snap.to_json() == original

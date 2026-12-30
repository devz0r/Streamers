"""Live roster safety with fixed clocks, no account access or cached data."""

import json
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pandas as pd
import pytest

from fixtures_league import snapshot
from streamer import publish
from streamer.league import espn, freshness as f, store
from streamer.league.model import TeamRow
from streamer.rankings import Rankings
from streamer.roster import cli, waiver_log

NOW = datetime(2026, 10, 1, 12, 30, tzinfo=UTC)


def league(cfg):
    s = snapshot()
    s.profile = s.platform = cfg.profile
    s.teams = s.teams[:2]
    for i in range(3, cfg.league["teams"] + 1):
        s.teams.append(TeamRow(team_id=str(i), name="Rival", roster=[
            type(p)(name="Player", player_id=f"{i}-{p.player_id}", position=p.position, team=p.team)
            for p in s.my_team.roster]))
    return s


def success(s):
    return dict(profile=s.profile, platform=s.platform, week=s.week, at=s.synced_at, ok=True)


def ranks():
    games = pd.DataFrame([dict(season=2026, week=5, team=t, gameday="2026-10-04",
                               gametime="13:00", team_score=None) for t in ("KC", "SF")])
    frame = pd.DataFrame([dict(team=t, rank=i, display_name=t, expected_points=10.,
                               two_week_hold=False, next_rank=1, week=5) for i, t in enumerate(("KC", "SF"), 1)])
    return Rankings(2026, 5, frame, frame.copy(), context=SimpleNamespace(games=games, lines=None))


@pytest.mark.parametrize("profile", ["espn", "yahoo"])
def test_sync_cutoff_and_attempt_binding(tmp_cfg, profile):
    cfg = tmp_cfg.for_profile(profile)
    s = league(cfg)
    status = success(s)

    def check(at=NOW):
        return f.advice_issue(s, status, cfg, 2026, 5, at)

    assert not check()
    synced = f.instant(s.synced_at)
    # The longest wait between scheduled refreshes on record, 22.7 hours, must not pause advice.
    assert not check(synced + timedelta(hours=23))
    assert not check(synced + f.MAX_AGE - timedelta(minutes=1))
    assert check(synced + f.MAX_AGE) == f.STALE
    status.update(ok=False, at=NOW.isoformat(), error="Yahoo session has expired. private detail")
    assert check() == f.EXPIRED
    status.update(ok=True, synced_at="different")
    assert check() == f.NO_STATUS
    status.pop("synced_at")
    status["at"] = "invalid"
    assert check() == f.NO_STATUS
    status.update(success(s))
    for s.synced_at in ("", "2026-10-01T12:00", (NOW + timedelta(minutes=2)).isoformat()):
        assert check() == f.BAD_TIME


def test_incomplete_league_and_playoff_bye(tmp_cfg):
    s = league(tmp_cfg)
    s.matchup = None
    assert f.snapshot_issue(s, tmp_cfg, 2026, 5, NOW) == f.ROSTERS
    s.week = 15
    assert not f.snapshot_issue(s, tmp_cfg, 2026, 15, NOW)
    assert f.snapshot_issue(s, tmp_cfg, 2025, 15, NOW) == f.WRONG_WEEK
    assert f.snapshot_issue(s, tmp_cfg, 2026, 16, NOW) == f.WRONG_WEEK
    s.free_agents.append(s.my_team.roster[0])
    assert f.snapshot_issue(s, tmp_cfg, 2026, 15, NOW) == f.ROSTERS
    s.free_agents.pop()
    s.teams[-1].roster.clear()
    assert f.snapshot_issue(s, tmp_cfg, 2026, 15, NOW) == f.ROSTERS
    s.teams.pop()
    assert f.snapshot_issue(s, tmp_cfg, 2026, 15, NOW) == f.ROSTERS


def test_partial_sync_preserves_last_good_and_never_observes(tmp_cfg, monkeypatch):
    s = league(tmp_cfg)
    path = store.snapshot_path(tmp_cfg, 5)
    s.save(path)
    old = path.read_bytes()
    s.synced_at = datetime.now(UTC).isoformat()
    s.free_agents = [p for p in s.free_agents if p.position != "K"]
    monkeypatch.setattr(espn, "fetch_snapshot", lambda *a: s)
    monkeypatch.setattr(waiver_log, "observe", lambda *a: pytest.fail("unsafe observation"))
    args = SimpleNamespace(week=5, season=2026, profile="espn", skip_missing=True)
    assert cli.cmd_sync(args, tmp_cfg) == 1
    assert path.read_bytes() == old
    assert store.read_status(tmp_cfg)["error"] == f.WIRE


def test_cli_filters_private_error(tmp_cfg, monkeypatch, capsys):
    def failed(*a, **k):
        raise RuntimeError("Yahoo session has expired or was signed out: private detail")

    monkeypatch.setattr(store, "sync", failed)
    args = SimpleNamespace(week=5, season=2026, profile="yahoo", skip_missing=True)
    assert cli.cmd_sync(args, tmp_cfg) == 1
    log = capsys.readouterr().err
    assert "Yahoo session has expired" in log and "private" not in log
    assert store.read_status(tmp_cfg.for_profile("yahoo"))["error"] == f.EXPIRED


@pytest.mark.parametrize("bad", ["absent", "unreadable", "failed", "old week", "missing", "corrupt"])
def test_no_unsafe_panel_or_availability(tmp_cfg, bad, monkeypatch):
    cfg = tmp_cfg.for_profile("yahoo")
    s = league(cfg)
    if bad == "old week":
        s.week = 4
    path = store.snapshot_path(cfg, s.week)
    if bad != "missing":
        s.save(path)
    if bad == "corrupt":
        path.write_text("{")
    if bad == "unreadable":
        store.status_path(cfg).write_text("[]")
    elif bad != "absent":
        store.record_sync(cfg, s.week, False, "private detail")
    if bad == "old week":
        store.record_sync(cfg, 4, True)
    monkeypatch.setattr(publish, "_team_panel", lambda *a, **k: pytest.fail("unsafe advice"))
    monkeypatch.setattr(publish, "unit_availability", lambda *a: pytest.fail("stale label"))
    ranked = {"yahoo": ranks()}
    result = publish.team_panels_for(ranked, cfg, allow_network=False, now=NOW)
    assert result["yahoo"]["_blocked"] and all(k.startswith("_") for k in result["yahoo"])
    html = publish.render_page(ranked, cfg, result)
    assert "Public rankings remain available" in html and "private detail" not in html
    assert 'id="yahoo-streams"' in html and 'id="yahoo-lineup"' not in html
    assert 'id="yahoo-hub"' not in html
    assert publish.write_views(cfg.docs_dir, result) == 0


def test_slate_byes_missing_feeds_and_final_zero(tmp_cfg):
    s, r = league(tmp_cfg), ranks()
    s.extra["playing"] = ["KC", "SF"]
    assert not f.slate_issue(s, r)
    r.kicker = r.kicker.iloc[:1]
    assert "kicker" in f.slate_issue(s, r)
    r.context.games.loc[1, "team_score"] = 0
    assert not f.slate_issue(s, r)
    r.context.games.loc[0, "gametime"] = None
    assert f.slate_issue(s, r) == f.SCHEDULE
    r.context.games.loc[0, "gametime"] = "13:00"
    report = SimpleNamespace(projected=1)
    assert f.projection_issue(s, report, r) == f.PROJECTIONS
    for p in s.all_players():
        p.kickoff = NOW.isoformat()
    assert "Final scores" in f.projection_issue(s, report, r)
    for p in s.all_players():
        if p.team == "SF":
            p.actual_points = 0
    assert not f.projection_issue(s, report, r)
    r.context.games = r.context.games.iloc[:1]
    assert f.slate_issue(s, r) == f.SCHEDULE


def test_lost_fixture_is_not_a_bye():
    from streamer.teams import CURRENT_TEAMS

    games = pd.DataFrame([dict(season=2026, week=w, game_type="REG", team=t,
                               gameday="2026-10-04", gametime="13:00")
                          for w in range(1, 19) for i, t in enumerate(CURRENT_TEAMS) if w != 5 + i // 4])
    assert len(f.schedule_teams(games, 2026, 5)) == 28
    with pytest.raises(RuntimeError, match="NFL schedule"):
        f.schedule_teams(games.iloc[2:], 2026, 1)


def test_publication_rechecks_each_league_and_clears_old_views(tmp_cfg, monkeypatch):
    from streamer import dstk_consensus
    from streamer.roster.page import sync_banner
    from streamer.roster.injury_alerts import Notice

    monkeypatch.setattr(dstk_consensus, "update", lambda *a: None)
    panels, ranked = {}, {}
    for name in ("espn", "yahoo"):
        cfg = tmp_cfg.for_profile(name)
        s = league(cfg)
        s.synced_at = (datetime.now(UTC) - timedelta(minutes=1)).isoformat()
        s.save(store.snapshot_path(cfg, s.week))
        store.record_sync(cfg, s.week, True)
        panels[name] = {"hub": f"{name} moves", "lineup": "starters", "_sync": s.synced_at,
                        "_freshness": sync_banner(cfg, s),
                        "_views": {"2": {"tabs": {"hub": "moves"}, "name": "Rival"}}}
        panels[name]["_injury_notices"] = [Notice("1", "decision", "Test decision", "Check",
                                                   datetime.now(UTC) + timedelta(hours=1))]
        ranked[name] = ranks()
    assert publish.write_views(tmp_cfg.docs_dir, panels) == 2
    store.record_sync(tmp_cfg.for_profile("yahoo"), 5, False, "Yahoo session has expired. private")
    publish.publish_profiles(ranked, tmp_cfg, panels)
    for suffix in ("xml", "ics"):
        assert "Test decision" in (tmp_cfg.docs_dir / f"injuries-espn.{suffix}").read_text()
        assert "Test decision" not in (tmp_cfg.docs_dir / f"injuries-yahoo.{suffix}").read_text()
    profiles = json.loads((tmp_cfg.docs_dir / "latest.json").read_text())["profiles"]
    assert profiles["espn"]["advice"]["enabled"] and profiles["espn"]["advice"]["team_views"] == 1
    assert not profiles["yahoo"]["advice"]["enabled"] and profiles["yahoo"]["advice"]["team_views"] == 0
    path = tmp_cfg.docs_dir / "views"
    assert json.loads((path / "espn/2.json").read_text())["sync"] == panels["espn"]["_sync"]
    assert not (path / "yahoo").exists()
    page = (tmp_cfg.docs_dir / "index.html").read_text()
    assert "espn moves" in page and "yahoo moves" not in page
    assert "Yahoo sync failed" in page and "private detail" not in page
    assert 'data-expires="' in page and "ET" in page

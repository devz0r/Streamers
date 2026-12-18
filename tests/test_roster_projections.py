"""Projection engine on synthetic history, so it runs fast and offline."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from streamer.league.model import LeagueSnapshot, PlayerRow, TeamRow
from streamer.roster.projections import (
    _status_adjust,
    load_history,
    lookup_sd,
    player_table,
    sd_table,
)


def _history(n_players: int = 40, weeks: int = 12, seed: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows = []
    for i in range(n_players):
        pos = ["QB", "RB", "WR", "TE"][i % 4]
        talent = rng.uniform(5, 20)
        for season in (2024, 2025):
            for week in range(1, weeks + 1):
                exp = talent + rng.normal(0, 2)
                rows.append({
                    "player_id": f"p{i}", "player_display_name": f"Player {i}",
                    "position": pos, "season": season, "week": week, "team": "KC",
                    "fantasy_points_ppr": max(0.0, exp + rng.normal(0, 6)),
                    "total_fantasy_points_exp": max(0.0, exp),
                })
    return pd.DataFrame(rows).sort_values(["player_id", "season", "week"]).reset_index(drop=True)


def test_player_table_is_leak_free(cfg):
    """A monster game in the target week must not move that week's projection."""
    hist = _history()
    quiet = player_table(hist, 2025, 8, cfg).set_index("player_id")["blend"]
    spiked = hist.copy()
    mask = (spiked.player_id == "p0") & (spiked.season == 2025) & (spiked.week == 8)
    spiked.loc[mask, "fantasy_points_ppr"] = 80.0
    spiked.loc[mask, "total_fantasy_points_exp"] = 80.0
    assert player_table(spiked, 2025, 8, cfg).set_index("player_id")["blend"]["p0"] == pytest.approx(quiet["p0"])


def test_player_table_uses_only_prior_weeks(cfg):
    hist = _history()
    early = player_table(hist, 2025, 2, cfg)
    late = player_table(hist, 2025, 12, cfg)
    assert not early.empty and not late.empty
    # More history -> less shrinkage -> projections spread further from the mean.
    assert late["blend"].std() >= early["blend"].std() * 0.8


def test_player_table_before_any_history_is_empty(cfg):
    hist = _history()
    assert player_table(hist[hist.season >= 2026], 2026, 1, cfg).empty


def test_sd_table_grows_with_projection_level(cfg):
    table = sd_table(_history(n_players=120, weeks=17), cfg)
    assert table
    for pos in ("QB", "RB", "WR", "TE"):
        assert (pos, -1) in table                     # the per-position fallback
        assert lookup_sd(table, pos, 3.0) > 0
    # An unknown position falls back to a sane default rather than raising.
    assert lookup_sd(table, "LB", 10.0) == pytest.approx(7.5)


def test_status_adjustment_is_a_mixture(cfg):
    healthy = PlayerRow(player_id="1", name="a", position="WR")
    q = PlayerRow(player_id="2", name="b", position="WR", status="Q")
    d = PlayerRow(player_id="3", name="c", position="WR", status="D")
    out = PlayerRow(player_id="4", name="d", position="WR", status="OUT")
    m, s = _status_adjust(12.0, 6.0, healthy, cfg)
    assert (m, s) == (12.0, 6.0)
    mq, sq = _status_adjust(12.0, 6.0, q, cfg)
    assert mq == pytest.approx(12.0 * 0.72)               # measured: Q skill players play 72%
    assert sq > 6.0                                       # the coin flip widens it
    qb = PlayerRow(player_id="5", name="e", position="QB", status="Q")
    assert _status_adjust(12.0, 6.0, qb, cfg)[0] == pytest.approx(12.0 * 0.42)
    md, _ = _status_adjust(12.0, 6.0, d, cfg)
    assert md == pytest.approx(12.0 * 0.02)               # doubtful almost never plays
    assert _status_adjust(12.0, 6.0, out, cfg) == (0.0, 0.0)


def test_project_snapshot_fills_every_matched_player(cfg, monkeypatch):
    """End-to-end on synthetic history, with lines and rankings stubbed out."""
    from streamer.roster import projections

    hist = _history()
    monkeypatch.setattr(projections, "_implied_scale", lambda *a, **k: ({"KC": 1.1}, "stub"))
    roster = [
        PlayerRow(player_id="x1", name="Player 0", position="QB", team="KC", slot="QB"),
        PlayerRow(player_id="x2", name="Player 1", position="RB", team="KC", slot="RB",
                  platform_projection=9.0),
        PlayerRow(player_id="x3", name="Nobody Known", position="WR", team="KC"),
        PlayerRow(player_id="x4", name="Chiefs D/ST", position="DST", team="KC", platform_projection=8.0),
    ]
    snap = LeagueSnapshot(
        platform="espn", profile="espn", league_id="1", league_name="t", season=2025, week=9,
        slots={"QB": 1}, bench_size=0,
        teams=[TeamRow(team_id="1", name="me", roster=roster, is_mine=True)],
        free_agents=[], matchup=None, synced_at="",
    )
    report = projections.project_snapshot(snap, cfg, rankings=None, allow_network=False, history=hist)
    by = {p.player_id: p for p in roster}
    assert by["x1"].projection_source == "model" and by["x1"].projection > 0
    assert by["x2"].projection_source == "model+platform"
    assert by["x3"].projection_source == "prior" and "Nobody Known (WR)" in report.unmatched
    assert by["x4"].projection_source == "platform" and by["x4"].projection == 8.0
    assert all(p.projection_sd is not None for p in roster)
    assert report.projected == 4


def test_load_history_returns_the_expected_columns(cfg):
    hist = load_history(cfg)
    for col in ("player_id", "player_display_name", "position", "season", "week",
                "team", "fantasy_points_ppr", "total_fantasy_points_exp"):
        assert col in hist.columns


def _streak_history(recent_points: float, recent_exp: float, usual_points: float = 8.0,
                    usual_exp: float = 8.5) -> pd.DataFrame:
    rows = []
    for season in (2024, 2025):
        for week in range(1, 18):
            recent = season == 2025 and week >= 13
            rows.append({"player_id": "p", "player_display_name": "P", "position": "WR",
                         "season": season, "week": week, "team": "CAR",
                         "fantasy_points_ppr": recent_points if recent else usual_points,
                         "total_fantasy_points_exp": recent_exp if recent else usual_exp})
    return pd.DataFrame(rows)


def test_a_scoring_streak_without_more_opportunity_is_mostly_discounted(cfg):
    """Four 24-point games on the same 8.5 expected points: touchdowns and big
    plays, which regress. The projection moves, but stays near his usual."""
    proj = player_table(_streak_history(24.0, 8.5), 2025, 18, cfg).set_index("player_id")["blend"]["p"]
    assert 8.5 < proj < 13.0


def test_more_opportunity_moves_the_projection_most_of_the_way(cfg):
    """Four games at 22 expected points is a new role (a starter hurt, a
    promotion): opportunity is sticky, so it is believed."""
    proj = player_table(_streak_history(20.0, 22.0), 2025, 18, cfg).set_index("player_id")["blend"]["p"]
    assert proj > 15.0


def test_a_proven_player_in_a_cold_spell_stays_above_his_slump(cfg):
    proj = player_table(_streak_history(6.0, 16.0, usual_points=18.0, usual_exp=17.0),
                        2025, 18, cfg).set_index("player_id")["blend"]["p"]
    assert proj > 12.0


def _mover_history() -> pd.DataFrame:
    """A starter for Washington for a season and a half, then one quiet game
    as Philadelphia's stopgap; and a teammate who never moved."""
    rows = []
    for season in (2025, 2026):
        for week in range(1, 18 if season == 2025 else 4):
            moved = season == 2026 and week == 3
            rows.append({"player_id": "ertz", "player_display_name": "Z", "position": "TE", "season": season,
                         "week": week, "team": "PHI" if moved else "WAS",
                         "fantasy_points_ppr": 2.0 if moved else 10.0,
                         "total_fantasy_points_exp": 3.0 if moved else 10.0})
            rows.append({"player_id": "stay", "player_display_name": "S", "position": "TE", "season": season,
                         "week": week, "team": "WAS", "fantasy_points_ppr": 10.0, "total_fantasy_points_exp": 10.0})
            for i in range(3):                                   # the rest of the position, blocking TEs
                rows.append({"player_id": f"d{i}", "player_display_name": "D", "position": "TE", "season": season,
                             "week": week, "team": "NYG", "fantasy_points_ppr": 3.0, "total_fantasy_points_exp": 3.0})
    return pd.DataFrame(rows)


def test_a_new_team_discounts_the_old_role(cfg):
    from dataclasses import replace

    hist = _mover_history()
    full = replace(cfg, raw={**cfg.raw, "roster": {**cfg.raw["roster"], "old_team_weight": 1.0}})
    now = player_table(hist, 2026, 4, cfg).set_index("player_id")
    before = player_table(hist, 2026, 4, full).set_index("player_id")
    assert now.loc["ertz", "blend"] < before.loc["ertz", "blend"] - 1.0
    assert now.loc["ertz", "old_team"] == "WAS" and now.loc["ertz", "team_games"] == 1
    assert now.loc["stay", "blend"] == pytest.approx(before.loc["stay", "blend"])    # never moved: untouched
    # Signed somewhere new and not yet played for them: the platform's team
    # says so, and with no new role to see his old one is shrunk toward the
    # position's.
    moved = player_table(hist, 2026, 4, cfg, teams={"stay": "KC"}).set_index("player_id")
    assert moved.loc["stay", "blend"] < before.loc["stay", "blend"] - 0.5 and moved.loc["stay", "team_games"] == 0


def _stale_snapshot(status: str = "", platform=None, team: str | None = "LV"):
    from streamer.league.model import LeagueSnapshot, PlayerRow, TeamRow

    ghost = PlayerRow(player_id="g1", name="Gone Guy", position="WR", team=team,
                      slot="FA", status=status, platform_projection=platform)
    me = TeamRow(team_id="1", name="Me", roster=[], is_mine=True)
    return LeagueSnapshot(platform="espn", profile="espn", league_id="1", league_name="L",
                          season=2026, week=3, slots={"WR": 2}, bench_size=5, teams=[me],
                          free_agents=[ghost], matchup=None, synced_at="2026-09-23T00:00:00+00:00")


def _stale_history():
    rows = [{"player_id": "nfl-g1", "player_display_name": "Gone Guy", "position": "WR",
             "season": 2024, "week": w, "team": "BUF", "fantasy_points_ppr": 15.0,
             "total_fantasy_points_exp": 14.0} for w in range(1, 18)]
    # Plenty of other receivers so the league has a history at all.
    for i in range(30):
        for season in (2025, 2026):
            for w in range(1, 3 if season == 2026 else 18):
                rows.append({"player_id": f"nfl-o{i}", "player_display_name": f"Other {i}",
                             "position": "WR", "season": season, "week": w, "team": "KC",
                             "fantasy_points_ppr": 8.0, "total_fantasy_points_exp": 8.0})
    return pd.DataFrame(rows)


@pytest.mark.parametrize("status,platform,team,expect", [
    ("", None, "LV", "inactive"),     # out of the league since 2024: not projected
    ("", 11.0, "LV", "platform"),     # returning, and the platform confirms it
    ("OUT", None, "LV", "inactive"),  # tagged OUT but gone since 2024 (Aiyuk): not an injury
    ("OUT", None, None, "inactive"),  # unsigned, whatever tag he still carries
])
def test_stale_history_needs_something_current(cfg, monkeypatch, status, platform, team, expect):
    import streamer.roster.projections as pj

    snap = _stale_snapshot(status, platform, team)
    monkeypatch.setattr(pj, "_implied_scale", lambda *a, **k: ({}, "test"))
    monkeypatch.setattr(pj, "match_players",
                        lambda rows, index: type("M", (), {"mapping": {"g1": "nfl-g1"}, "unmatched": []})())
    pj.project_snapshot(snap, cfg.for_profile("espn"), rankings=None, allow_network=False,
                        history=_stale_history())
    ghost = snap.free_agents[0]
    assert ghost.projection_source.startswith(expect), ghost.projection_source
    if expect == "inactive":
        assert ghost.projection == 0.0 and ghost.ros_value == 0.0
    if expect == "model":
        assert ghost.ros_value and ghost.ros_value > 5.0 and ghost.projection == 0.0


def test_hurt_partway_through_last_season_keeps_his_value(cfg, monkeypatch):
    """Out since week 8 of last season, tagged OUT: an injury, not a departure."""
    import streamer.roster.projections as pj

    snap = _stale_snapshot("OUT", None, "LV")
    history = _stale_history()
    gone = history.player_id == "nfl-g1"
    history.loc[gone, "season"] = 2025
    history = history[~gone | (history.week <= 8)]
    monkeypatch.setattr(pj, "_implied_scale", lambda *a, **k: ({}, "test"))
    monkeypatch.setattr(pj, "match_players",
                        lambda rows, index: type("M", (), {"mapping": {"g1": "nfl-g1"}, "unmatched": []})())
    pj.project_snapshot(snap, cfg.for_profile("espn"), rankings=None, allow_network=False, history=history)
    hurt = snap.free_agents[0]
    assert hurt.projection_source.startswith("model") and hurt.ros_value > 5.0 and hurt.projection == 0.0


def test_not_active_on_yahoo_is_unsigned_whatever_team_it_shows(cfg, monkeypatch):
    """Tyreek Hill: hurt early last season, then unsigned. ESPN listed no team;
    Yahoo showed NA beside his old team, and kept a 12-a-game season value."""
    import streamer.roster.projections as pj

    snap = _stale_snapshot("NA", None, "MIA")
    history = _stale_history()
    gone = history.player_id == "nfl-g1"
    history.loc[gone, "season"] = 2025
    history = history[~gone | (history.week <= 4)]
    monkeypatch.setattr(pj, "_implied_scale", lambda *a, **k: ({}, "test"))
    monkeypatch.setattr(pj, "match_players",
                        lambda rows, index: type("M", (), {"mapping": {"g1": "nfl-g1"}, "unmatched": []})())
    pj.project_snapshot(snap, cfg.for_profile("espn"), rankings=None, allow_network=False, history=history)
    hill = snap.free_agents[0]
    assert hill.unsigned and hill.projection_source.startswith("inactive") and hill.ros_value == 0.0
    assert any("not on an NFL roster" in s for s in hill.signals)


def _coverage_snapshot(jacobs_proj, others_proj=15.0, n_others=24):
    from streamer.league.model import LeagueSnapshot, PlayerRow, TeamRow

    roster = [PlayerRow(player_id="jj", name="Josh Jacobs", position="RB", team="GB",
                        slot="RB", status="DAY_TO_DAY", platform_projection=jacobs_proj)]
    roster += [PlayerRow(player_id=f"o{i}", name=f"Other {i}", position="WR", team="KC",
                         slot="BN", platform_projection=others_proj) for i in range(n_others)]
    me = TeamRow(team_id="1", name="Me", roster=roster, is_mine=True)
    return LeagueSnapshot(platform="espn", profile="espn", league_id="1", league_name="L",
                          season=2026, week=3, slots={"RB": 2, "WR": 2}, bench_size=6, teams=[me],
                          free_agents=[], matchup=None, synced_at="2026-09-24T00:00:00+00:00")


def _history_with_jacobs():
    rows = []
    for pid, name, pos, pts in (("nfl-jj", "Josh Jacobs", "RB", 18.0),) + tuple(
            (f"nfl-o{i}", f"Other {i}", "WR", 10.0) for i in range(24)):
        for season in (2025, 2026):
            for w in range(1, 18 if season == 2025 else 3):
                rows.append({"player_id": pid, "player_display_name": name, "position": pos,
                             "season": season, "week": w, "team": "GB" if pid == "nfl-jj" else "KC",
                             "fantasy_points_ppr": pts, "total_fantasy_points_exp": pts})
    return pd.DataFrame(rows)


def _project(snap, cfg, monkeypatch):
    import streamer.roster.projections as pj

    monkeypatch.setattr(pj, "_implied_scale", lambda *a, **k: ({}, "test"))
    mapping = {p.player_id: f"nfl-{p.player_id}" for p in snap.my_team.roster}
    monkeypatch.setattr(pj, "match_players",
                        lambda rows, index: type("M", (), {"mapping": mapping, "unmatched": []})())
    return pj.project_snapshot(snap, cfg.for_profile("espn"), rankings=None,
                               allow_network=False, history=_history_with_jacobs())


def test_platform_zero_means_not_playing_this_week(cfg, monkeypatch):
    """Josh Jacobs, commissioner-exempt: ESPN says DAY_TO_DAY and projects 0.0."""
    snap = _coverage_snapshot(jacobs_proj=0.0)
    rep = _project(snap, cfg, monkeypatch)
    jj = snap.my_team.roster[0]
    assert jj.projection == 0.0 and jj.model_projection == 0.0
    assert jj.ros_value and jj.ros_value > 10.0          # still a real player going forward
    assert "sits" in jj.projection_source
    assert any("Josh Jacobs" in n and "not playing" in n for n in rep.notes)

    # And the optimiser starts a healthy backup over him.
    from streamer.league.model import PlayerRow
    from streamer.roster.lineup import optimise
    backup = PlayerRow(player_id="bk", name="Backup Back", position="RB", team="GB",
                       slot="BN", eligible_slots=["RB", "FLEX"], projection=5.0, projection_sd=3.0)
    opt = optimise(snap.my_team.roster + [backup], {"RB": 1, "WR": 2}, None, n_sims=300)
    assert "jj" not in opt.best_win.player_ids and "bk" in opt.best_win.player_ids


def test_platform_zero_ignored_when_the_feed_is_not_populated(cfg, monkeypatch):
    """If the platform has projected almost nobody yet, a zero means nothing."""
    snap = _coverage_snapshot(jacobs_proj=0.0, others_proj=0.0)
    _project(snap, cfg, monkeypatch)
    jj = snap.my_team.roster[0]
    assert jj.projection and jj.projection > 5.0


# ---------------------------------------------------------------------------
# The next man up
# ---------------------------------------------------------------------------
def _depth_history() -> pd.DataFrame:
    """KC: a 16-point lead back and a 4-point backup; two receivers likewise."""
    rows = []
    for season in (2025, 2026):
        for week in range(1, 18 if season == 2025 else 3):
            for pid, name, pos, exp in (("nfl-lead", "Lead Back", "RB", 16.0),
                                        ("nfl-cuff", "Cuff Back", "RB", 4.0),
                                        ("nfl-wr1", "Top Receiver", "WR", 15.0),
                                        ("nfl-wr3", "Deep Receiver", "WR", 4.0)):
                rows.append({"player_id": pid, "player_display_name": name, "position": pos,
                             "season": season, "week": week, "team": "KC",
                             "fantasy_points_ppr": exp, "total_fantasy_points_exp": exp})
    return pd.DataFrame(rows).sort_values(["player_id", "season", "week"]).reset_index(drop=True)


def _depth_snapshot(lead_status: str = "", wr_status: str = ""):
    roster = [
        PlayerRow(player_id="lead", name="Lead Back", position="RB", team="KC", status=lead_status),
        PlayerRow(player_id="wr1", name="Top Receiver", position="WR", team="KC", status=wr_status),
    ]
    fas = [
        PlayerRow(player_id="cuff", name="Cuff Back", position="RB", team="KC", slot="FA"),
        PlayerRow(player_id="wr3", name="Deep Receiver", position="WR", team="KC", slot="FA"),
    ]
    return LeagueSnapshot(
        platform="espn", profile="espn", league_id="1", league_name="t", season=2026, week=3,
        slots={"RB": 1, "WR": 1}, bench_size=2,
        teams=[TeamRow(team_id="1", name="me", roster=roster, is_mine=True)],
        free_agents=fas, matchup=None, synced_at="",
    )


def _project_depth(snap, cfg):
    from streamer.roster import projections

    projections.project_snapshot(snap, cfg, rankings=None, allow_network=False, history=_depth_history())
    return {p.player_id: p for p in snap.all_players()}


@pytest.fixture
def _levels_as_built(monkeypatch):
    """These tests measure a share of work in the model's own points, before the level calibration reads them."""
    from streamer.roster import level_calibration

    monkeypatch.setattr(level_calibration, "OFF", True)


def test_backup_inherits_part_of_an_injured_starters_work(cfg, _levels_as_built):
    healthy = _project_depth(_depth_snapshot(), cfg)
    hurt = _project_depth(_depth_snapshot(lead_status="INJURY_RESERVE"), cfg)
    gap = healthy["lead"].model_projection - healthy["cuff"].model_projection
    gain = hurt["cuff"].model_projection - healthy["cuff"].model_projection
    assert 0.45 * gap < gain < 0.65 * gap                 # ~0.55 of the gap
    assert hurt["cuff"].ros_value > healthy["cuff"].ros_value   # IR: rest of season too
    assert any("next man up: Lead Back is on IR" in s for s in hurt["cuff"].signals)
    assert not healthy["cuff"].signals or all("next man up" not in s for s in healthy["cuff"].signals)


def test_a_one_week_absence_lifts_this_week_more_than_the_season(cfg):
    healthy = _project_depth(_depth_snapshot(), cfg)
    out = _project_depth(_depth_snapshot(lead_status="OUT"), cfg)
    week_gain = out["cuff"].model_projection - healthy["cuff"].model_projection
    ros_gain = out["cuff"].ros_value - healthy["cuff"].ros_value
    assert week_gain > 0 and 0 < ros_gain < week_gain


def test_receivers_share_a_missing_receivers_targets_in_proportion(cfg, _levels_as_built):
    """Measured: no one receiver inherits a missing receiver's targets the way
    a backup back inherits the job (no "next man up"), but the group left
    takes them in proportion -- at the 0.3 power of a ratio capped at +30%."""
    healthy = _project_depth(_depth_snapshot(), cfg)
    hurt = _project_depth(_depth_snapshot(wr_status="OUT"), cfg)
    gain = hurt["wr3"].model_projection / healthy["wr3"].model_projection
    assert 1.03 < gain <= 1.3 ** 0.3 + 0.01          # projections are rounded to 0.01
    assert not any("next man up" in s for s in hurt["wr3"].signals)
    assert any("more of his team's targets" in s for s in hurt["wr3"].signals)


def test_roles_and_opponents_are_attached(cfg):
    got = _project_depth(_depth_snapshot(), cfg)
    assert got["lead"].role == "RB1" and got["cuff"].role == "RB2"
    assert got["wr1"].role == "WR1"
    assert got["lead"].ros_sd is not None and got["lead"].ros_sd > 0


def test_a_lone_backup_takes_more_of_the_job_than_one_of_three():
    import pandas as pd

    from streamer.roster import depth

    def snaps(rows):
        return depth.prepare(pd.DataFrame(
            [{"season": 2026, "week": w, "team": "NYJ", "position": "RB", "player": n, "offense_snaps": s}
             for w in (1, 2, 3) for n, s in rows]))

    lone = snaps([("Breece Hall", 40), ("Braelon Allen", 25), ("Isaiah Davis", 0)])
    split = snaps([("Breece Hall", 40), ("Braelon Allen", 10), ("Isaiah Davis", 10), ("Kene Nwangwu", 10)])
    c_lone = depth.concentration(lone, 2026, 4, "NYJ", "RB", "Braelon Allen", "Breece Hall")
    c_split = depth.concentration(split, 2026, 4, "NYJ", "RB", "Braelon Allen", "Breece Hall")
    assert c_lone == 1.0 and abs(c_split - 1 / 3) < 1e-9
    fit = {"RB": {"base": 0.62, "slope": 1.38, "mean": 0.665}}
    assert depth.share("RB", c_lone, 0.55, fit) == 0.9                    # capped
    assert depth.share("RB", c_split, 0.55, fit) < 0.25
    assert depth.share("RB", None, 0.55, fit) == 0.55                     # no snaps: the position's share
    assert depth.share("TE", 0.9, 0.35, fit) == 0.35                      # no fit for the position
    # A name the snap data does not have is unknown, not a backup who never plays.
    assert depth.concentration(lone, 2026, 4, "NYJ", "RB", "Somebody Else", "Breece Hall") is None


# ---------------------------------------------------------------------------
# A teammate back from an absence
# ---------------------------------------------------------------------------


def _return_history(lead_seen_2026: bool = True) -> pd.DataFrame:
    """KC, 2025 and weeks 1-4 of 2026. The lead back (16) misses weeks 3-4 and
    his backup (4) gets 12 in them; the lead receiver (15) misses weeks 3-4 and
    the second receiver (6) gets 10; the starting quarterback misses week 4.
    In PIT a lead back (13) gets 16 while his 9-point partner misses weeks 3-4.
    A back last seen in 2025 never plays in 2026."""
    rows = []

    def add(pid, pos, team, season, week, exp):
        rows.append({"player_id": pid, "player_display_name": pid.replace("-", " ").title(), "position": pos,
                     "season": season, "week": week, "team": team,
                     "fantasy_points_ppr": exp, "total_fantasy_points_exp": exp})

    for season in (2025, 2026):
        for week in range(1, 18 if season == 2025 else 5):
            out = season == 2026 and week in (3, 4)
            if not out and (lead_seen_2026 or season == 2025):
                add("lead-back", "RB", "KC", season, week, 16.0)
            add("cuff-back", "RB", "KC", season, week, 12.0 if out else 4.0)
            if not out:
                add("lead-receiver", "WR", "KC", season, week, 15.0)
            add("second-receiver", "WR", "KC", season, week, 10.0 if out else 6.0)
            if not (season == 2026 and week == 4):
                add("starter-qb", "QB", "KC", season, week, 18.0)
            if season == 2026 and week == 4:
                add("backup-qb", "QB", "KC", season, week, 15.0)
            if not out:
                add("partner-back", "RB", "PIT", season, week, 9.0)
            add("main-back", "RB", "PIT", season, week, 16.0 if out else 13.0)
            if season == 2025:
                add("gone-back", "RB", "PIT", season, week, 8.0)
    return pd.DataFrame(rows).sort_values(["player_id", "season", "week"]).reset_index(drop=True)


ALL_BACK = {pid: (1.0, 1.0) for pid in ("lead-back", "lead-receiver", "starter-qb", "partner-back", "gone-back")}


def test_a_backup_hands_most_of_the_job_back_when_the_lead_returns(cfg):
    hist = _return_history()
    away = player_table(hist, 2026, 5, cfg).set_index("player_id")
    back = player_table(hist, 2026, 5, cfg, back=ALL_BACK).set_index("player_id")
    cuff = back.loc["cuff-back"]
    assert cuff["back_from"] == "Lead Back"
    assert cuff["vol_before_back"] == pytest.approx(away.loc["cuff-back", "vol"])
    # Two of his last games were 8 over his usual 4, with the lead out; with
    # him back they are read at about 12 - 0.65 x (16 - 4).
    assert cuff["vol_ros"] < away.loc["cuff-back", "vol"] - 2.0
    assert cuff["vol"] == pytest.approx(cuff["vol_ros"])
    # Still out: nothing moves (the next man up prices his absence instead).
    still_out = player_table(hist, 2026, 5, cfg, back={**ALL_BACK, "lead-back": (0.0, 0.0)}).set_index("player_id")
    assert still_out.loc["cuff-back", "vol"] == pytest.approx(away.loc["cuff-back", "vol"])
    # Questionable: this week at his chance of playing, the season nearly all.
    q = player_table(hist, 2026, 5, cfg, back={**ALL_BACK, "lead-back": (0.6, 0.94)}).set_index("player_id")
    assert cuff["vol_ros"] < q.loc["cuff-back", "vol_ros"] < q.loc["cuff-back", "vol"] < away.loc["cuff-back", "vol"]
    # The lead himself is untouched: he was the one missing.
    assert back.loc["lead-back", "vol"] == pytest.approx(away.loc["lead-back", "vol"])


def test_a_lead_gives_back_only_a_little_when_his_partner_returns(cfg):
    """Measured: a lead whose second back was out kept nearly all of his
    work; only a tenth of the partner's volume comes back off his games."""
    hist = _return_history()
    away = player_table(hist, 2026, 5, cfg).set_index("player_id")
    back = player_table(hist, 2026, 5, cfg, back=ALL_BACK).set_index("player_id")
    cut = away.loc["main-back", "vol"] - back.loc["main-back", "vol_ros"]
    assert back.loc["main-back", "back_from"] == "Partner Back"
    assert 0.0 < cut < 1.0


def test_receivers_hand_back_less_and_quarterbacks_are_left_alone(cfg):
    hist = _return_history()
    away = player_table(hist, 2026, 5, cfg).set_index("player_id")
    back = player_table(hist, 2026, 5, cfg, back=ALL_BACK).set_index("player_id")
    wr_cut = away.loc["second-receiver", "vol"] - back.loc["second-receiver", "vol_ros"]
    rb_cut = away.loc["cuff-back", "vol"] - back.loc["cuff-back", "vol_ros"]
    assert 0.0 < wr_cut < rb_cut
    assert back.loc["backup-qb", "vol_ros"] == pytest.approx(away.loc["backup-qb", "vol"])


def test_a_teammate_who_has_not_played_this_season_is_not_coming_back(cfg):
    """Salvon Ahmed, last seen in 2023 and carried by Miami without a tag,
    was read as a back returning to take Ollie Gordon II's work."""
    hist = _return_history(lead_seen_2026=False)
    away = player_table(hist, 2026, 5, cfg).set_index("player_id")
    back = player_table(hist, 2026, 5, cfg, back=ALL_BACK).set_index("player_id")
    assert back.loc["cuff-back", "vol_ros"] == pytest.approx(away.loc["cuff-back", "vol"])
    assert not isinstance(back.loc["cuff-back", "back_from"], str)


def test_a_lead_back_from_a_season_start_reserve_list_takes_his_job_back(cfg, monkeypatch):
    """Zach Charbonnet, on IR weeks 1-6 and back in week 7: Emanuel Wilson's
    work while he was out was priced as Wilson's to keep."""
    from streamer.roster import projections

    hist = _return_history(lead_seen_2026=False)
    away = player_table(hist, 2026, 5, cfg).set_index("player_id")
    monkeypatch.setattr(projections, "prior_absences",
                        lambda _c, season: {(w, "KC", "lead-back") for w in (1, 2, 3, 4)} if season == 2026 else set())
    back = player_table(hist, 2026, 5, cfg, back=ALL_BACK).set_index("player_id")
    assert back.loc["cuff-back", "back_from"] == "Lead Back"
    assert back.loc["cuff-back", "vol_ros"] < away.loc["cuff-back", "vol"] - 2.0
    # Only reserve weeks before this one count: a later listing is the future.
    monkeypatch.setattr(projections, "prior_absences",
                        lambda _c, season: {(5, "KC", "lead-back")} if season == 2026 else set())
    later = player_table(hist, 2026, 5, cfg, back=ALL_BACK).set_index("player_id")
    assert later.loc["cuff-back", "vol_ros"] == pytest.approx(away.loc["cuff-back", "vol"])


def test_the_season_value_and_the_card_say_the_lead_is_back(cfg):
    from streamer.roster import projections

    def project(status):
        snap = LeagueSnapshot(
            platform="espn", profile="espn", league_id="1", league_name="t", season=2026, week=5,
            slots={"RB": 1}, bench_size=2,
            teams=[TeamRow(team_id="1", name="me", is_mine=True, roster=[
                PlayerRow(player_id="lead", name="Lead Back", position="RB", team="KC", status=status)])],
            free_agents=[PlayerRow(player_id="cuff", name="Cuff Back", position="RB", team="KC", slot="FA")],
            matchup=None, synced_at="")
        projections.project_snapshot(snap, cfg, rankings=None, allow_network=False, history=_return_history())
        return {p.player_id: p for p in snap.all_players()}

    back, hurt = project(""), project("INJURY_RESERVE")
    assert back["cuff"].ros_value < hurt["cuff"].ros_value
    assert any(s.startswith("Lead Back is back: the games Back missed count for less") for s in back["cuff"].signals)
    assert not any("is back" in s for s in hurt["cuff"].signals)


def test_the_card_names_the_teammate_without_his_suffix():
    from streamer.roster.projections import _back_signal

    row = {"back_from": "Marvin Harrison Jr.", "vol_before_back": 10.0, "vol_ros": 9.0, "eff": 1.0}
    assert _back_signal(row, 9.0) == "Marvin Harrison Jr. is back: the games Harrison missed count for less (10.0 -> 9.0 a game)"
    assert _back_signal({**row, "vol_ros": 9.9}, 9.9) == ""          # under 0.3: not worth a line


def test_a_questionable_players_last_practice_sets_his_odds(cfg):
    from streamer.roster.projections import _play_probability

    def p(pos, practice):
        return PlayerRow(player_id="x", name="X", position=pos, team="KC", status="QUESTIONABLE", practice=practice)

    c = cfg.for_profile("espn")
    assert _play_probability(p("WR", ""), c) == pytest.approx(0.72)                 # no final report yet
    assert (_play_probability(p("WR", "DNP"), c) < _play_probability(p("WR", "Limited"), c)
            < _play_probability(p("WR", "Full"), c))
    assert _play_probability(p("WR", "Full"), c) == pytest.approx(0.88)
    assert _play_probability(p("QB", "Limited"), c) == pytest.approx(0.39)


def test_practice_reports_read_only_the_final_report(cfg, tmp_path, monkeypatch):
    from dataclasses import replace

    from streamer.roster.projections import practice_reports

    c = replace(cfg, raw={**cfg.raw})
    monkeypatch.setattr(type(c), "raw_dir", property(lambda self: tmp_path))
    pd.DataFrame([
        {"week": 6, "gsis_id": "a", "report_status": "Questionable", "practice_status": "Limited Participation in Practice",
         "date_modified": "2026-10-09"},
        {"week": 6, "gsis_id": "b", "report_status": None, "practice_status": "Did Not Participate In Practice",
         "date_modified": "2026-10-08"},
        {"week": 5, "gsis_id": "c", "report_status": "Questionable", "practice_status": "Full Participation in Practice",
         "date_modified": "2026-10-02"},
    ]).to_parquet(tmp_path / "injuries_2026.parquet")
    assert practice_reports(2026, 6, c, allow_network=False) == {"a": "Limited"}


def test_the_platform_weight_learns_from_the_log_and_leans_on_the_prior(forecast_cfg, tmp_path, monkeypatch):
    cfg = forecast_cfg
    from dataclasses import replace

    from streamer.roster.projections import fit_platform_weight

    c = replace(cfg.for_profile("espn"), raw={**cfg.raw})
    monkeypatch.setattr(type(c), "results_dir", property(lambda self: tmp_path))
    rng = np.random.default_rng(0)
    n = 600
    truth = rng.uniform(4, 20, n)
    model = truth + rng.normal(0, 3, n)              # ours: noisier
    plat = truth + rng.normal(0, 1.5, n)             # the platform's: better here
    pd.DataFrame({"season": 2026, "week": 3, "nfl_id": [f"p{i}" for i in range(n)], "status": "",
                  "team": "KC", "logged_at": "2026-09-01T00:00:00Z", "player_id": range(n),
                  "model_projection": model, "platform_projection": plat}).to_parquet(tmp_path / "skill_log.parquet")
    hist = pd.DataFrame({"player_id": [f"p{i}" for i in range(n)], "season": 2026, "week": 3,
                         "fantasy_points_ppr": truth + rng.normal(0, 1, n)})
    w, games = fit_platform_weight(c, hist)
    assert games == n and 0.5 < w < 0.8               # pulled toward the platform, shrunk toward 0.5
    w_few, few = fit_platform_weight(c, hist.iloc[:100])
    assert few == 100 and w_few == pytest.approx(0.5)  # under the minimum: the prior


def _last_season_stand_in() -> pd.DataFrame:
    """KC: the lead back (16) misses 2025 weeks 13-17 and his backup (4) gets
    12 in them; both play every 2026 game so far at their usual work."""
    rows = []
    for season, weeks in ((2025, range(1, 18)), (2026, range(1, 5))):
        for week in weeks:
            out = season == 2025 and week >= 13
            for pid, exp in (("lead-back", 16.0), ("cuff-back", 12.0 if out else 4.0)):
                if pid == "lead-back" and out:
                    continue
                rows.append({"player_id": pid, "player_display_name": pid.replace("-", " ").title(),
                             "position": "RB", "season": season, "week": week, "team": "KC",
                             "fantasy_points_ppr": exp, "total_fantasy_points_exp": exp})
    return pd.DataFrame(rows)


def test_last_seasons_stand_in_games_are_discounted_only_for_a_documented_absence(cfg, monkeypatch):
    import copy
    import dataclasses

    from streamer.roster import projections

    hist, back = _last_season_stand_in(), {"lead-back": (1.0, 1.0)}
    on_ir = {(w, "KC", "lead-back") for w in range(13, 18)}

    def cuff(prior_out, enabled=True):
        raw = copy.deepcopy(cfg.raw)
        raw["roster"]["teammate_back"]["prior_season"] = enabled
        monkeypatch.setattr(projections, "prior_absences", lambda _c, _s: prior_out)
        return player_table(hist, 2026, 5, dataclasses.replace(cfg, raw=raw), back=back).set_index(
            "player_id").loc["cuff-back"]

    plain = cuff(set(), enabled=False)
    hurt = cuff(on_ir)
    assert hurt["vol"] < plain["vol"] - 0.3 and hurt["back_from"] == "Lead Back"
    # Not on the team's IR or inactive list those weeks (he had not joined,
    # or had left): his absence is not one the backup was standing in for.
    assert cuff(set())["vol"] == pytest.approx(plain["vol"])
    # On another team's list: not this team's absence.
    assert cuff({(w, "BUF", "lead-back") for w in range(13, 18)})["vol"] == pytest.approx(plain["vol"])
    # Switched off: last season is left alone.
    assert cuff(on_ir, enabled=False)["vol"] == pytest.approx(plain["vol"])


def test_this_weeks_defence_moves_backs_and_the_spread_moves_receivers(cfg, monkeypatch):
    from types import SimpleNamespace

    from streamer.roster import projections, schedule

    monkeypatch.setattr(projections, "games_frame", lambda _c: pd.DataFrame(
        {"game_type": ["REG"], "team": ["KC"], "opponent": ["BUF"]}))
    monkeypatch.setattr(schedule, "_allowed", lambda *a, **k: {"BUF": 1.2, "KC": 0.8})
    projections.SPREADS.clear()
    projections.SPREADS.update({"KC": 7.0, "BUF": -7.0})
    snap = SimpleNamespace(season=2026, week=5)
    ctx = projections.game_context(snap, cfg, pd.DataFrame({"x": [1]}), {"KC": "BUF", "BUF": "KC"})
    assert ctx[("KC", "RB")][0] == pytest.approx(1.2 ** 0.3)        # a soft run defence ahead
    assert ctx[("BUF", "RB")][0] == pytest.approx(0.8 ** 0.3)
    assert ctx[("KC", "WR")][0] < 1.0 < ctx[("BUF", "WR")][0]        # the underdog throws more
    assert ("KC", "TE") not in ctx and ("KC", "QB") not in ctx      # measured: nothing for them
    projections.SPREADS.clear()


def test_a_swingy_back_gets_a_wider_week_and_a_steady_one_a_narrower(cfg):
    from streamer.roster import outcome
    from streamer.roster.projections import style_features

    rows = []
    for w in range(1, 11):
        rows.append({"player_id": "swing", "position": "RB", "season": 2026, "week": w, "targets": 1, "carries": 15,
                     "total_fantasy_points_exp": 12.0, "fantasy_points_ppr": 30.0 if w % 2 else 0.0, "xtd": 0.5})
        rows.append({"player_id": "steady", "position": "RB", "season": 2026, "week": w, "targets": 6, "carries": 6,
                     "total_fantasy_points_exp": 12.0, "fantasy_points_ppr": 12.0, "xtd": 0.2})
        for i in range(30):          # the league's backs: misses of about +-4 a week
            rows.append({"player_id": f"rb{i}", "position": "RB", "season": 2026, "week": w, "targets": 2,
                         "carries": 12, "total_fantasy_points_exp": 10.0, "xtd": 0.4,
                         "fantasy_points_ppr": 10.0 + (4.0 if (w + i) % 2 else -4.0)})
    f = style_features(pd.DataFrame(rows))
    assert f.loc["swing", "vol"] > f.loc["steady", "vol"]
    assert f.loc["steady", "rec"] == pytest.approx(0.5)
    wide = outcome.spread_factor("RB", *f.loc["swing", ["td", "rec", "vol"]], 1.0)
    narrow = outcome.spread_factor("RB", *f.loc["steady", ["td", "rec", "vol"]], 1.0)
    assert narrow < 1.0 < wide
    assert outcome.spread_factor("QB", 0.5, 0.0, 9.0, 1.2) == 1.0          # not fitted: unchanged


def _returner_snapshot(hist, name):
    roster = [PlayerRow(player_id="x1", name=name, position="RB", team="KC", slot="RB")]
    return LeagueSnapshot(
        platform="espn", profile="espn", league_id="1", league_name="t", season=2025, week=9,
        slots={"RB": 1}, bench_size=0,
        teams=[TeamRow(team_id="1", name="me", roster=roster, is_mine=True)],
        free_agents=[], matchup=None, synced_at=""), roster[0]


def test_first_game_back_discounts_players_coming_off_an_absence(cfg, monkeypatch):
    from streamer.roster import projections

    monkeypatch.setattr(projections, "_implied_scale", lambda *a, **k: ({"KC": 1.0}, "stub"))
    full = _history()
    results = {}
    for label, missed in (("steady", 0), ("one", 1), ("long", 3)):
        # p1 sat the last `missed` games his team played before week 9.
        hist = full[~((full.player_id == "p1") & (full.season == 2025) & (full.week >= 9 - missed)
                      & (full.week <= 8))]
        snap, p = _returner_snapshot(hist, "Player 1")
        projections.project_snapshot(snap, cfg, rankings=None, allow_network=False, history=hist)
        results[label] = p
    assert results["steady"].games_missed == 0
    assert not any("first game back" in s for s in results["steady"].signals)
    assert results["one"].games_missed == 1 and any("first game back" in s for s in results["one"].signals)
    assert results["long"].games_missed == 3 and any("first game back" in s for s in results["long"].signals)


def test_a_player_with_no_games_this_season_is_not_a_first_game_back(cfg, monkeypatch):
    from streamer.roster import projections

    monkeypatch.setattr(projections, "_implied_scale", lambda *a, **k: ({"KC": 1.0}, "stub"))
    full = _history()
    hist = full[~((full.player_id == "p1") & (full.season == 2025))]
    snap, p = _returner_snapshot(hist, "Player 1")
    projections.project_snapshot(snap, cfg, rankings=None, allow_network=False, history=hist)
    assert not any("first game back" in s for s in p.signals)


def test_a_teammate_out_this_week_is_not_called_back():
    """DeVonta Smith, out this week, read "is back" on Darius Cooper's card."""
    from streamer.roster.projections import _back_signal

    row = {"back_from": "DeVonta Smith", "vol_before_back": 6.0, "vol_ros": 5.0, "eff": 0.8, "back_week": 0.0}
    text = _back_signal(row, 4.4)
    assert text.startswith("DeVonta Smith is out this week but expected back later") and "this week unchanged" in text
    assert _back_signal({**row, "back_week": 1.0}, 4.4).startswith("DeVonta Smith is back:")


def test_a_reported_timeline_sets_how_much_of_the_season_an_absence_takes(cfg):
    from streamer.roster.projections import _absence

    p = PlayerRow(player_id="1", name="A", position="WR", team="PHI", status="OUT")
    assert _absence(p, False, cfg)[1] == pytest.approx(0.3)                 # an out tag alone: a short absence
    p.reported_share = 0.25                                                  # reported out most of the season
    assert _absence(p, False, cfg)[1] == pytest.approx(0.75)
    ir = PlayerRow(player_id="2", name="B", position="WR", team="PHI", status="INJURY_RESERVE", reported_share=0.5)
    assert _absence(ir, False, cfg)[1] == pytest.approx(0.5)


@pytest.mark.parametrize("platform,expect", [
    (11.0, "model"),       # Breece Hall: out weeks 4-8, the platform projects his return near his level
    (3.0, "platform"),     # projected far below his old level: a lost job, not a return
])
def test_back_from_a_long_absence_keeps_his_history(cfg, monkeypatch, platform, expect):
    import streamer.roster.projections as pj

    snap = _stale_snapshot("", platform, "LV")
    snap.week = 9
    history = _stale_history()
    gone = history.player_id == "nfl-g1"
    history.loc[gone, "season"] = 2026
    history = history[~gone | (history.week <= 3)]
    others = history.player_id != "nfl-g1"
    extra = history[others & (history.season == 2026)].copy()
    history = pd.concat([history] + [extra.assign(week=w) for w in range(3, 9)], ignore_index=True)
    monkeypatch.setattr(pj, "_implied_scale", lambda *a, **k: ({}, "test"))
    monkeypatch.setattr(pj, "match_players",
                        lambda rows, index: type("M", (), {"mapping": {"g1": "nfl-g1"}, "unmatched": []})())
    pj.project_snapshot(snap, cfg.for_profile("espn"), rankings=None, allow_network=False, history=history)
    back = snap.free_agents[0]
    assert back.projection_source.startswith(expect), back.projection_source
    if expect == "model":
        assert back.ros_value > 8.0          # his games (15 a game, shrunk), not a cautious first week back


def test_a_veteran_signed_after_a_season_away_is_priced_as_a_signing_until_he_plays(cfg, monkeypatch):
    """Joe Mixon: last game 2024, signed by Seattle in December 2026, listed on
    its roster with no projection. Priced as an in-season signing a week on."""
    from datetime import UTC, datetime, timedelta

    import streamer.data.news as news
    import streamer.roster.projections as pj
    from streamer.roster.futures import after_signing

    snap = _stale_snapshot("", None, "LV")
    monkeypatch.setattr(news, "signing_schedule", lambda *a: None)
    monkeypatch.setattr(pj, "_implied_scale", lambda *a, **k: ({}, "test"))
    monkeypatch.setattr(pj, "match_players",
                        lambda rows, index: type("M", (), {"mapping": {"g1": "nfl-g1"}, "unmatched": []})())
    monkeypatch.setattr(news, "signed_dates", lambda *a, **k: {("gone guy", "WR", "signed", "LV", 2026): datetime.now(UTC) - timedelta(days=8)})
    pj.project_snapshot(snap, cfg.for_profile("espn"), rankings=None, allow_network=False,
                        history=_stale_history())
    g = snap.free_agents[0]
    assert g.projection_source.startswith("model") and g.ros_value > 5.0 and g.projection == 0.0
    assert g.signing_weeks == 1 and g.signing_odds == pytest.approx(after_signing(1)[0], abs=1e-3)
    assert 0 < g.signing_share < g.signing_odds
    assert any("signed by LV" in s for s in g.signals)


def test_a_week_without_a_debut_lowers_the_chance_he_plays():
    from streamer.data.news import expected_share
    from streamer.roster.futures import PLAYS_AFTER_SIGNING, after_signing

    assert after_signing(0)[0] == pytest.approx(PLAYS_AFTER_SIGNING)
    assert after_signing(1)[0] == pytest.approx(8 / 12)
    assert after_signing(1)[1][0] == 3                      # the ones who debuted a week on lead the wait
    assert after_signing(20)[0] == 0.0
    assert expected_share(0.6, 0, 3, since=1) < expected_share(0.6, 0, 3, since=0)


def test_on_team_signing_clock_survives_refresh_until_platform_projects(tmp_cfg, monkeypatch):
    from datetime import UTC, datetime

    from streamer.data import news
    from streamer.roster import projections as pj

    cfg = tmp_cfg.for_profile("espn")
    at = datetime(2026, 12, 9, 15, 14, tzinfo=UTC)
    now = datetime(2026, 12, 16, 7, 46, tzinfo=UTC)
    snap = _stale_snapshot("", None, "SEA")
    snap.week = 15
    p = snap.free_agents[0]
    news.record_signings(news.signing_log_path(cfg), [(p.name, p.position, "signed", "SEA")], {}, at)
    monkeypatch.setattr(news, "signing_schedule", lambda *a: pd.DataFrame([
        dict(week=14, gameday="2026-12-13", gametime="16:25", home_score=38, away_score=10)]))
    monkeypatch.setattr(pj, "_implied_scale", lambda *a, **k: ({}, "test"))
    monkeypatch.setattr(pj, "match_players",
                        lambda rows, index: type("M", (), {"mapping": {"g1": "nfl-g1"}, "unmatched": []})())
    for projection in (None, None, 10.):
        p.platform_projection = projection
        pj.project_snapshot(snap, cfg, allow_network=False, history=_stale_history(), now=now)
        if projection:
            assert p.signing_share is None and p.signing_odds is None
        else:
            assert p.signing_weeks == 1 and p.signing_odds == pytest.approx(8/12)


@pytest.mark.parametrize("platform_team", [None, "SEA"])
def test_signing_card_uses_first_roster_week_and_does_not_change_prices(tmp_cfg, platform_team, monkeypatch):
    from datetime import UTC, datetime

    from streamer.data import news
    from streamer.roster import signing_cards
    from streamer.roster.waivers import _ros

    cfg = tmp_cfg.for_profile("espn")
    snap = _stale_snapshot("", None, platform_team)
    snap.week = 15
    p = snap.free_agents[0]
    p.nfl_id, p.signing_seen = "nfl-g1", "2026-12-09T15:14:00+00:00"
    p.signing_team, p.signing_share, p.signing_odds, p.ros_value = "SEA", 1/6, 8/12, 12.
    now = datetime(2026, 12, 16, tzinfo=UTC)
    monkeypatch.setattr(news, "signing_schedule", lambda *a: None)
    monkeypatch.setattr(signing_cards, "signing_schedule", lambda *a: pd.DataFrame([
        dict(week=14, gameday="2026-12-13"), dict(week=15, gameday="2026-12-20")]))
    history = _stale_history()
    history.loc[len(history)] = dict(player_id="other", player_display_name="Other Guy", season=2026, week=14,
                                     position="WR", team="SEA")
    history["targets"] = 6
    read = dict(name=p.name, season=2026, player_id=p.player_id, signing=True, team_role="depth",
                role_evidence="The Seahawks signed him as depth", why_available="injury", logged_at=now.isoformat())
    pd.DataFrame([read]).to_parquet(cfg.results_dir / "news_llm_log.parquet")
    row = dict(gsis_id=p.nfl_id, season=2026, team="SEA", landed_as="DEV", week=14, complete=False, ppg=None)
    prior = dict(row, gsis_id="prior", season=2025, complete=True, ppg=3.)
    for week in (15, 14):
        pd.DataFrame([dict(row, week=week, landed_as="ACT" if week == 15 else "DEV"),
                      prior]).to_csv(cfg.data_dir / "signing_history.csv", index=False)
        before = (_ros(p), p.ros_value, p.projection, p.signing_odds, p.signing_share)
        signing_cards.annotate(snap, cfg, history, now)
        text = p.signals[0]
        assert "last played in 2024" in text and "first seen Dec 09" in text
        assert "Other Guy 6" in text and "injury" not in text
        assert "12.00 a game" in text and "2.00 expected" in text
        assert ("historical DEV veterans: 1/1" in text) == (week == 14)
        assert "active roster" not in text
        assert ("reported role: depth" in text) == (week == 15)
        assert (_ros(p), p.ros_value, p.projection, p.signing_odds, p.signing_share) == before


@pytest.mark.parametrize("profile", ["espn", "yahoo"])
def test_kicker_bust_signal_does_not_change_player_values(profile, tmp_cfg, monkeypatch):
    from streamer.rankings import Rankings
    from streamer.roster import projections

    monkeypatch.setattr(projections, "_implied_scale", lambda *a, **k: ({}, "stub"))
    cfg = tmp_cfg.for_profile(profile)

    def project(risk):
        starter = PlayerRow(player_id="starter", name="Sam Kicker", team="KC", position="K")
        other = PlayerRow(player_id="backup", name="Ben Backup", team="KC", position="K")
        team = TeamRow(team_id="1", name="team", roster=[starter, other], is_mine=True)
        snap = LeagueSnapshot(platform=profile, profile=profile, league_id="1", league_name="test",
                              season=2026, week=15, slots={"K": 1}, bench_size=1, teams=[team],
                              free_agents=[], matchup=None, synced_at="")
        rows = pd.DataFrame([dict(team="KC", player_name="S.Kicker", expected_points=8.,
                                  floor=2., ceiling=14., p_bust=risk)])
        rankings = Rankings(2026, 15, pd.DataFrame(), rows)
        projections.project_snapshot(snap, cfg, rankings, allow_network=False, history=_history())
        assert not any("5 points" in s for s in other.signals)
        return starter

    before, after = project(np.nan), project(.31)
    assert "31% chance KC kickers score 5 points or fewer" in after.signals
    assert not any("5 points" in s for s in before.signals)
    for name in ("projection", "projection_sd", "ros_value", "model_projection", "play_probability"):
        assert getattr(before, name) == getattr(after, name)

"""Weekly title gains use the verified championship matchup, including on game day."""
from types import SimpleNamespace as NS

import numpy as np
import pytest

from streamer import publish
from streamer.league.model import PlayerRow
from streamer.roster import hub, matchup, page, season
from streamer.roster.lineup import StreamOption
from test_playoff_advancement import _snap


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.setattr(season, "nfl_byes", lambda *args: {})
    monkeypatch.setattr(season, "nfl_opponents", lambda *args: {})


def _player(name, pos="WR", proj=8):
    return PlayerRow(player_id=name, name=name, team="KC", position=pos, projection=proj)


def _report(s, m, tid):
    view = publish.view_as(s, tid)
    opts = {p: [StreamOption(_player(f"New {p}", p), 0.46 + gain, False),
                StreamOption(_player(f"Old {p}", p), 0.46, True)]
            for p, gain in (("DST", 0.04), ("K", 0.02))}
    odds = m.odds()
    odds.mine = m.team_index[tid]
    opt = NS(changes=[("WR", _player("Out"), _player("In"))], opponent=view.opponent)
    return NS(snapshot=view, optimisation=opt, streams=opts, pickups=[], season=odds,
              win_probability=0.45, current_win_probability=0.40, title_moves=[],
              stakes=m.stakes(tid))


def _make(cfg, week, team="0", reseed=True):
    s = _snap(week, reseed)
    season.attach_playoffs(s, cfg)
    return _report(s, season.SeasonModel(s, cfg, n_sims=100), team)


@pytest.mark.parametrize("reseed", [False, True])
@pytest.mark.parametrize("week", [15, 16, 17])
def test_each_team_matches_a_direct_forced_win_and_loss(cfg, week, reseed):
    s = _snap(week, reseed)
    if week == 17 and not reseed:
        # Fixed bracket: seed 1 faced 5, seed 2 faced 6.
        s.rules["playoff_results"] = [g for g in s.rules["playoff_results"] if g["week"] == 15]
        s.rules["playoff_results"] += [dict(week=16, teams=pair, winner=pair[0])
                                       for pair in (["0", "4"], ["5", "1"])]
    season.attach_playoffs(s, cfg)
    m = season.SeasonModel(s, cfg, n_sims=300)
    baseline = m.champion().copy()
    for i, team in enumerate(s.teams):
        tid = team.team_id
        report = _report(s, m, tid)
        assert report.stakes.games == []  # no fictitious regular-season games
        if tid not in m.postseason.opponents:
            assert hub.week_title_value(report) is None and not hub.actions(report)
            continue
        outcomes = []
        for points in (10000, -10000):
            changed = m.base_scores[i].copy()
            changed[:, 0] = points
            outcomes.append(np.mean(m.champion({tid: changed}) == i))
        assert outcomes[1] == 0
        assert hub.week_title_value(report) == outcomes[0]
        if week == 17:
            assert outcomes[0] == 1
        assert np.array_equal(baseline, m.champion())


def test_semifinal_uses_all_draws_even_if_team_would_always_lose(cfg):
    s = _snap(16)
    season.attach_playoffs(s, cfg)
    m = season.SeasonModel(s, cfg, n_sims=4)
    # Lose every semifinal to seed 6. Beat the other semifinal winner
    # in exactly three finals if advanced. No wins to condition on.
    sc = {str(i): np.zeros((4, 2)) for i in range(8)}
    sc["5"][:, 0] = 150
    sc["1"][:, 0] = 100
    sc["0"][:, 1] = [100, 100, 100, 100]
    sc["1"][:, 1] = [50, 80, 95, 180]
    report = _report(s, m, "0")
    report.stakes = m.stakes("0", override=sc)
    report.season = m.odds(sc, retention=1)
    assert report.season.p_title[0] == 0
    assert hub.week_title_value(report) == 0.75
    assert [a.gain for a in hub.actions(report)] == pytest.approx([0.0375, 0.03, 0.015])
    card = page._hub(report, "espn")
    assert "Semifinal" in card and "75.0%" in card
    assert "to make the playoffs" not in card and "get you in" not in card


def test_final_is_one_for_one_and_never_double_counts_a_lineup_change(cfg):
    r = _make(cfg, 17)
    r.streams["K"][1].player.player_id = "__empty_K"
    r.streams["K"][0].player.on_waivers = True
    actions = hub.actions(r)
    assert [a.kind for a in actions] == ["Lineup", "Stream", "Stream"]
    assert [a.gain for a in actions] == pytest.approx([0.05, 0.04, 0.02])
    assert "empty" in actions[2].detail and "claim clears" in actions[2].note
    html = page._hub(r, "espn")
    assert "Championship final" in html and "Stream New DST" in html and "Stream New K" in html
    assert "+5.0" in html and "+4.0" in html and "+2.0" in html


def test_no_game_no_weekly_gain_but_bye_can_still_improve_next_week(cfg):
    bye = _make(cfg, 15)
    assert hub.week_title_value(bye) is None
    bye.title_moves = [NS(add=_player("Future"), drop=_player("Bench"), gain_now=0.03,
                          priority_cost=0.01, block_value=0, verdict="claim")]
    assert [a.kind for a in hub.actions(bye)] == ["Waiver"]
    assert "Playoff bye" in page._hub(bye, "espn")
    for week, tid in ((15, "6"), (16, "2"), (17, "1"), (18, "4")):
        report = _make(cfg, week, tid)
        assert hub.week_title_value(report) is None
        assert not hub.actions(report)
        assert "Nothing on offer" not in page._hub(report, "espn")


def test_partially_completed_round_cannot_reprice_a_decided_game(cfg):
    s = _snap(16)
    s.rules["playoff_results"].append(dict(week=16, teams=["0", "5"], winner="5"))
    season.attach_playoffs(s, cfg)
    m = season.SeasonModel(s, cfg, 120)
    for tid, state in (("0", "eliminated"), ("5", "advanced")):
        report = _report(s, m, tid)
        assert report.stakes.playoff.status == state
        assert hub.actions(report) == []
    assert hub.week_title_value(_report(s, m, "1")) is not None


def test_multiweek_round_never_treats_winning_a_leg_as_a_title(cfg):
    s = _snap(15)
    s.rules.update(playoff_teams=2, playoff_round_weeks=2)
    season.attach_playoffs(s, cfg)
    report = _report(s, season.SeasonModel(s, cfg, 100), "0")
    assert hub.actions(report) == []
    assert "Multiweek" in page._hub(report, "espn")


def test_stale_matchups_locks_and_same_tier_streams_are_not_recommended(cfg):
    r = _make(cfg, 17)
    r.snapshot.matchup.week = 16
    assert not hub.actions(r)
    r.snapshot.matchup.week = 17
    r.snapshot.matchup.opponent_team_id = "2"
    assert not hub.actions(r)
    r.snapshot.matchup.opponent_team_id = "4"
    r.optimisation.changes[0][1].locked = True
    r.streams["DST"][0].player.actual_points = 0
    r.streams["K"][0].noise = 0.015
    assert not hub.actions(r)
    r.streams["DST"][0].player.actual_points = None
    r.streams["DST"][1].player.locked = True
    r.streams["K"][0].noise = 0.0
    r.streams["K"][0].win_probability = 0.463
    assert not hub.actions(r)


def test_game_day_views_use_primary_stakes_even_when_primary_is_on_bye(cfg, monkeypatch):
    import copy
    from streamer.config import Config

    s = _snap(15)
    season.attach_playoffs(s, cfg)
    m = season.SeasonModel(s, cfg, 200)
    shared = {"odds": m.odds(), "playoff_stakes": {t.team_id: m.stakes(t.team_id) for t in s.teams}}
    raw = copy.deepcopy(cfg.raw)
    raw["roster"]["views"] = {"enabled": True, "only_full": False, "full": []}
    bound = Config(raw=raw, root=cfg.root, profile="espn")

    def build(view, cfg):
        r = _report(s, m, view.my_team.team_id)
        r.stakes = r.season = None
        return r

    monkeypatch.setattr(matchup, "build_report", build)
    monkeypatch.setattr(page, "team_sections", lambda view, r, moves, cfg: {"hub": page._hub(r, "espn")})
    out = publish._team_views(s, bound, None, None, shared=shared, game_day=True)
    for tid, view in out.items():
        html = view["tabs"]["hub"]
        assert ("Stream New DST" in html) == (tid in m.postseason.opponents)


def test_final_from_real_lineup_and_stream_draws(cfg):
    from fixtures_league import snapshot

    s = snapshot(week=17)
    s.rules.update(regular_season_weeks=16, playoff_teams=2)
    for i, t in enumerate(s.teams):
        t.wins, t.losses = 14 - i, 2 + i
    # A stronger bench WR, defence and kicker, all before kickoff.
    next(p for p in s.my_team.roster if p.player_id == "7").projection = 23.0
    for p in s.free_agents:
        if p.position in ("K", "DST"):
            p.projection = 15.0
    season.attach_playoffs(s, cfg)
    m = season.SeasonModel(s, cfg, n_sims=100)
    r = matchup.build_report(s, cfg)
    r.season = m.odds()
    r.stakes = m.stakes(s.my_team.team_id)
    moves = {a.headline: a for a in hub.actions(r)}
    lineup = moves["Set the recommended lineup"]
    assert lineup.gain == pytest.approx(r.win_probability - r.current_win_probability)
    for pos in ("K", "DST"):
        best = r.streams[pos][0]
        current = next(o for o in r.streams[pos] if o.current)
        assert moves["Stream " + best.player.name].gain == pytest.approx(
            best.win_probability - current.win_probability)


def test_no_opponent_lineup_cannot_price_a_swap(cfg):
    r = _make(cfg, 16)
    r.optimisation.opponent = None
    assert hub.week_title_value(r) is None and not hub.actions(r)
    assert "Waiting for a verified playoff matchup" in page._hub(r, "espn")

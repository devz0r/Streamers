"""Replayed leagues: the draft, waivers, lineups and the real bracket."""

from __future__ import annotations

import numpy as np
import pytest

import streamer.roster.season as season_mod
from streamer.league.model import PlayerRow
from streamer.roster import league_replay as lr


def _p(pid, pos, ros, team="KC", status="", proj=None):
    return PlayerRow(player_id=pid, name=pid, position=pos, team=team, status=status,
                     projection=ros if proj is None else proj, projection_sd=6.0, outcome_sd=6.0, ros_value=ros)


def _pool(n=200, seed=0):
    rng = np.random.default_rng(seed)
    teams = ["KC", "BUF", "MIA", "NYJ", "DAL", "PHI", "SF", "LA"]
    pos = ["QB"] * 30 + ["RB"] * 60 + ["WR"] * 80 + ["TE"] * 30
    return [_p(f"p{i}", pos[i % len(pos)], float(rng.uniform(2, 22)), teams[i % len(teams)]) for i in range(n)]


def test_a_round_robin_meets_everyone_before_a_rematch():
    games = lr.round_robin(10, 9)
    assert len(games) == 45
    pairs = {frozenset((a, b)) for _w, a, b in games}
    assert len(pairs) == 45
    for w in range(1, 10):
        teams = [t for ww, a, b in games if ww == w for t in (a, b)]
        assert sorted(teams) == list(range(10))


def test_the_draft_fills_every_starting_spot_within_the_caps():
    pool = {p.player_id: p for p in _pool()}
    rosters = lr.draft(list(pool.values()), 10, np.random.default_rng(1))
    assert all(len(r) == sum(lr.SLOTS.values()) + lr.BENCH for r in rosters)
    assert len({pid for r in rosters for pid in r}) == sum(len(r) for r in rosters)
    for r in rosters:
        counts = {pos: sum(pool[pid].position == pos for pid in r) for pos in lr.NEEDS}
        assert all(lr.NEEDS[pos] <= counts[pos] <= lr.CAPS[pos] for pos in lr.NEEDS)


def test_a_lineup_starts_the_best_who_play_and_leaves_the_out_on_the_bench():
    rows = [_p("qb", "QB", 20), _p("qb2", "QB", 15), _p("rb1", "RB", 15, status="OUT", proj=0.0),
            _p("rb2", "RB", 12), _p("rb3", "RB", 8), _p("wr1", "WR", 14), _p("wr2", "WR", 11),
            _p("wr3", "WR", 10), _p("te", "TE", 9)]
    rows[2].on_bye = False
    got = [p.player_id for p in lr.best_lineup(rows)]
    assert got == ["qb", "te", "rb2", "rb3", "wr1", "wr2", "wr3"]
    assert lr._holes(rows) == []
    rows[3].on_bye = True                                     # one back left: a hole at RB
    assert lr._holes(rows) == ["RB"]


def test_a_drop_keeps_the_starting_spots_and_the_caps():
    roster = [_p("qb", "QB", 20), _p("rb1", "RB", 15), _p("rb2", "RB", 12), _p("wr1", "WR", 14),
              _p("wr2", "WR", 11), _p("te", "TE", 1), _p("wr3", "WR", 2)]
    drop = lr._droppable(roster, _p("new", "RB", 9))
    assert drop.player_id == "wr3"                            # the TE is weaker, but the only one
    two_qbs = roster + [_p("qb2", "QB", 0.5)]
    assert lr._droppable(two_qbs, _p("qb3", "QB", 9)).player_id == "qb2"


def test_the_real_bracket_seeds_by_record_and_gives_the_top_two_a_bye():
    wins = np.array([10, 9, 8, 7, 6, 5, 4, 3, 2, 1], float)
    points = np.zeros(10)
    scores = np.zeros((10, 3))
    # Round 1: 3 beats 6, 5 upsets 4. Round 2: 5 upsets 1, 2 beats 3. Final: 2.
    scores[2, 0], scores[5, 0], scores[3, 0], scores[4, 0] = 100, 90, 80, 95
    scores[0, 1], scores[4, 1], scores[1, 1], scores[2, 1] = 90, 99, 110, 100
    scores[4, 2], scores[1, 2] = 100, 120
    made, champ = lr.realized_bracket(wins, points, scores)
    assert made == {0, 1, 2, 3, 4, 5}
    assert champ == 1
    # A tie goes to the higher seed.
    tie = np.zeros((10, 3))
    assert lr.realized_bracket(wins, points, tie)[1] == 0


@pytest.fixture
def _quiet_schedule(monkeypatch):
    monkeypatch.setattr(season_mod, "nfl_byes", lambda *a, **k: {})


def test_a_replayed_league_plays_through_and_grades_every_game(cfg, _quiet_schedule):
    pool = _pool(220)
    weekly = {w: pool for w in range(1, 18)}
    rng = np.random.default_rng(3)
    points = {(w, p.player_id): float(max(rng.normal(p.ros_value, 6.0), 0.0)) for w in weekly for p in pool}
    r = lr.play(2024, 7, weekly, points, {}, cfg, n_sims=200, win_sims=500, checkpoints=(1, 7))
    assert len(r.games) == lr.REG_WEEKS * lr.N_TEAMS // 2
    assert {g["week"] for g in r.games} == set(range(1, lr.REG_WEEKS + 1))
    assert all(0.0 <= g["p_win"] <= 1.0 for g in r.games)
    assert len(r.odds) == 2 * lr.N_TEAMS
    first = [o for o in r.odds if o["week"] == 1]
    assert sum(o["p_playoffs"] for o in first) == pytest.approx(lr.PLAYOFF_TEAMS)
    assert sum(o["p_title"] for o in first) == pytest.approx(1.0)
    assert sum(o["base_title"] for o in first) == pytest.approx(1.0)
    assert sum(o["made"] for o in first) == lr.PLAYOFF_TEAMS and sum(o["won_title"] for o in first) == 1
    assert sum(r.finals["wins"]) == pytest.approx(len(r.games))
    # The model's expected points for the rest of the regular season sit
    # beside what each team really scored.
    assert all(o["exp_points"] > 0 and o["rest_points"] > 0 for o in r.odds)
    frozen = lr.play(2024, 7, weekly, points, {}, cfg, n_sims=200, win_sims=500, checkpoints=(), upgrade=None)
    assert len(frozen.games) == len(r.games)


def test_the_odds_check_fails_only_on_a_clearly_worse_score():
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
    import grade_league_odds as g

    base = {"p_win": 0.2312, "p_playoffs": 0.1665, "p_title": 0.0854}
    assert g.check(dict(base), base) == []
    assert g.check({**base, "p_title": 0.0854 + 0.003}, base) == []
    assert len(g.check({**base, "p_playoffs": 0.1665 + 0.01}, base)) == 1


def test_defences_and_kickers_are_streamed_best_first_and_scored(cfg, _quiet_schedule):
    import pandas as pd

    teams = ["KC", "BUF", "MIA", "NYJ", "DAL", "PHI", "SF", "LA", "DEN", "LV", "SEA", "ARI"]
    frame = pd.DataFrame([{"season": 2024, "week": w, "team": t, "opponent": teams[(i + 1) % len(teams)],
                           "position": pos, "expected_points": 5.0 + i, "floor": 1.0, "ceiling": 12.0,
                           "baseline_points": 7.0, "fantasy_points": 10.0}
                          for w in range(1, 18) for i, t in enumerate(teams) for pos in ("DST", "K")])
    units, unit_points = lr.unit_rows(frame, 2024)
    assert len(units[1]) == 24 and unit_points[(1, "DST:KC")] == 10.0
    pool = _pool(220)
    weekly = {w: pool for w in range(1, 18)}
    points = {(w, p.player_id): 8.0 for w in weekly for p in pool} | unit_points
    plain = lr.play(2024, 7, weekly, points, {}, cfg, n_sims=200, win_sims=300, checkpoints=(4,))
    r = lr.play(2024, 7, weekly, points, {}, cfg, n_sims=200, win_sims=300, checkpoints=(4,), units=units)
    # Every lineup gains a defence and a kicker at 10 each.
    first = [g for g in r.games if g["week"] == 1][0]
    base = [g for g in plain.games if g["week"] == 1][0]
    assert first["score_a"] == pytest.approx(base["score_a"] + 20.0)
    assert sum(o["p_title"] for o in r.odds) == pytest.approx(1.0)


def test_the_yahoo_format_drafts_its_roster_and_starts_two_flex():
    y = lr.YAHOO
    assert (y.n_teams, y.bench, y.slot_counts["FLEX"], y.playoff_teams, y.reseed) == (14, 5, 2, 6, True)
    pool = {p.player_id: p for p in _pool(260)}
    rosters = lr.draft(list(pool.values()), y.n_teams, np.random.default_rng(1), bench=y.bench, slots=y.slot_counts)
    assert all(len(r) == 8 + 5 for r in rosters)
    rows = [_p("qb", "QB", 20), _p("rb1", "RB", 15), _p("rb2", "RB", 12), _p("rb3", "RB", 8),
            _p("wr1", "WR", 14), _p("wr2", "WR", 11), _p("wr3", "WR", 10), _p("wr4", "WR", 7), _p("te", "TE", 9)]
    got = [p.player_id for p in lr.best_lineup(rows, y.slot_counts)]
    assert got == ["qb", "te", "rb1", "rb2", "wr1", "wr2", "wr3", "rb3"]          # both flex spots filled
    no_wr4 = [r for r in rows if r.player_id not in ("wr4", "rb3")]
    assert lr._holes(no_wr4, y.slot_counts) == ["FLEX"]                       # seven who play for eight spots


def test_a_reseeded_bracket_sends_the_top_seed_left_against_the_lowest():
    # Six teams, the top two on a bye. Round 1: 6 upsets 3, 4 beats 5. Reseeded, 1 meets 6 (the lowest
    # left) and 2 meets 4; fixed, 1 would meet the 4-5 winner and 2 the 3-6 winner.
    wins = np.array([10, 9, 8, 7, 6, 5, 4, 3, 2, 1], float)
    scores = np.zeros((10, 3))
    scores[5, 0], scores[2, 0], scores[3, 0], scores[4, 0] = 100, 90, 100, 90
    scores[5, 1], scores[0, 1], scores[3, 1], scores[1, 1] = 120, 100, 80, 110      # 6 beats 1; 2 beats 4
    scores[5, 2], scores[1, 2] = 130, 100
    made, champ = lr.realized_bracket(wins, np.zeros(10), scores, 6, reseed=True)
    assert made == {0, 1, 2, 3, 4, 5} and champ == 5
    # The same scores in the fixed bracket: 1 meets 4 (it wins, 100 to 80), 2 meets 6 (6 wins, 120 to 110).
    assert lr.realized_bracket(wins, np.zeros(10), scores, 6)[1] == 5


def test_a_yahoo_league_plays_through(cfg, _quiet_schedule):
    pool = _pool(320)
    weekly = {w: pool for w in range(1, 18)}
    rng = np.random.default_rng(3)
    points = {(w, p.player_id): float(max(rng.normal(p.ros_value, 6.0), 0.0)) for w in weekly for p in pool}
    r = lr.play(2024, 7, weekly, points, {}, cfg, n_sims=200, win_sims=300, checkpoints=(4,), fmt=lr.YAHOO)
    assert len(r.games) == 14 * 14 // 2
    first = [o for o in r.odds if o["week"] == 4]
    assert len(first) == 14 and sum(o["p_playoffs"] for o in first) == pytest.approx(6)
    assert sum(o["p_title"] for o in first) == pytest.approx(1.0) and len(r.finals["made"]) == 6


@pytest.mark.parametrize("fmt", [lr.ESPN, lr.YAHOO])
def test_the_simulators_bracket_fed_the_real_results_gives_the_real_field_and_champion(cfg, _quiet_schedule, fmt):
    """The season simulator's seeding and bracket are bookkeeping on its draws: given one draw equal to what
    really happened, they must name the same playoff teams and champion as the real bracket does."""
    pool = _pool(320)
    weekly = {w: pool for w in range(1, 18)}
    rng = np.random.default_rng(5)
    points = {(w, p.player_id): float(max(rng.normal(p.ros_value, 6.0), 0.0)) for w in weekly for p in pool}
    r = lr.play(2024, 11, weekly, points, {}, cfg, n_sims=50, win_sims=100, checkpoints=(13,), fmt=fmt, keep_sims=True)
    weeks, _arr = r.sims[13]
    # The standings before week 13, then one simulated season equal to the real weeks 13-17.
    n = fmt.n_teams
    wins, pts = np.zeros(n), np.zeros(n)
    for w, a, b in r.schedule:
        if w < 13:
            sa, sb = r.scores[w][a], r.scores[w][b]
            wins[a] += (sa > sb) + 0.5 * (sa == sb)
            wins[b] += (sb > sa) + 0.5 * (sa == sb)
    for w in range(1, 13):
        pts += r.scores[w]
    real = np.stack([np.asarray(r.scores[w], float) for w in weeks], axis=1)[:, None, :]
    snap = lr.snapshot(2024, 13, [[] for _ in range(n)], [], wins, np.zeros(n), pts, list(range(n)), r.schedule, fmt=fmt)
    model = season_mod.SeasonModel.__new__(season_mod.SeasonModel)
    model.snapshot, model.teams, model.n, model.weeks = snap, snap.teams, 1, list(weeks)
    model.team_index = {t.team_id: i for i, t in enumerate(snap.teams)}
    model.reg_weeks, model.playoff_teams, model.round_weeks, model.median = fmt.reg_weeks, fmt.playoff_teams, 1, False
    model.reseed, model.playoff_points_tiebreak, model.divisions = fmt.reseed, False, None
    model.rounds = 2 ** 0 * int(np.ceil(np.log2(fmt.playoff_teams)))
    model.schedule = [(w, str(a), str(b)) for w, a, b in r.schedule if w >= 13]
    sim_wins, sim_pts, _ = model._regular_season(real)
    made, _byes, champ = model._playoffs(real, sim_wins, sim_pts)
    assert set(np.flatnonzero(made[:, 0])) == set(r.finals["made"])
    assert int(np.asarray(champ).ravel()[0]) == r.finals["champion"]


def test_a_mover_replaces_one_teams_upgrade_claims_and_a_trader_swaps_players(cfg, _quiet_schedule):
    pool = _pool(220)
    weekly = {w: pool for w in range(1, 18)}
    points = {(w, p.player_id): p.ros_value for w in weekly for p in pool}
    seen = []

    def mover(week, snap):
        s = snap()
        seen.append((week, s.my_team.team_id))
        if week != 3:
            return []
        best = max(s.free_agents, key=lambda p: p.ros_value)
        drop = min((p for p in s.my_team.roster if p.position == best.position), key=lambda p: p.ros_value)
        return [(best, drop)]

    def trader(week, snap):
        s = snap()
        give, get = s.my_team.roster[0], s.teams[5].roster[0]
        return 5, [give.player_id], [get.player_id]

    r = lr.play(2024, 7, weekly, points, {}, cfg, n_sims=200, win_sims=200, checkpoints=(),
                mover={2: mover}, trader={2: trader}, trade_weeks=(4,))
    assert {t for _w, t in seen} == {"2"} and len(seen) == lr.LAST_WEEK
    mine = [m for m in r.moves if m["team"] == 2]
    assert [(m["kind"], m["week"]) for m in mine if m["kind"] != "fill"] == [("mover", 3)]
    assert any(m["kind"] == "upgrade" for m in r.moves if m["team"] != 2)
    assert len(r.trades) == 1 and r.trades[0]["partner"] == 5 and r.trades[0]["week"] == 4

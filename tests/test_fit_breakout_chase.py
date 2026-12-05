"""The breakout-chase fit on a toy archive."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd

spec = importlib.util.spec_from_file_location("fbc", Path(__file__).resolve().parents[1] / "scripts" / "fit_breakout_chase.py")
fbc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fbc)


def _toy():
    leagues = pd.DataFrame([{"season": 2024, "league": "L", "teams": 2, "rec": 1.0, "pass_td": 4.0,
                             "playoff_week_start": 15, "waiver_type": 2}])
    teams = pd.DataFrame([{"season": 2024, "league": "L", "roster_id": 1}, {"season": 2024, "league": "L", "roster_id": 2}])
    weeks = pd.DataFrame([
        {"season": 2024, "league": "L", "week": w, "roster_id": 1, "players": "a" + (",x" if w >= 4 else "")} for w in range(1, 7)
    ] + [{"season": 2024, "league": "L", "week": w, "roster_id": 2, "players": "b"} for w in range(1, 7)])
    moves = pd.DataFrame([{"season": 2024, "league": "L", "week": w, "roster_id": 1, "kind": "add", "type": "waiver"}
                          for w in range(1, 6)])
    stats = pd.DataFrame([
        # x: obscure, 22 in week 3 while unrostered, rostered from week 4 -> taken
        {"player_id": "gx", "position": "WR", "season": 2024, "week": 1, "fantasy_points": 2.0, "receptions": 1, "passing_tds": 0, "carries": 0, "targets": 2},
        {"player_id": "gx", "position": "WR", "season": 2024, "week": 3, "fantasy_points": 16.0, "receptions": 6, "passing_tds": 0, "carries": 0, "targets": 9},
        # y: obscure, 18 in week 2, never rostered -> not taken
        {"player_id": "gy", "position": "RB", "season": 2024, "week": 2, "fantasy_points": 15.0, "receptions": 3, "passing_tds": 0, "carries": 14, "targets": 4},
        # z: a starter (20 a game before): not from obscurity, left out
        {"player_id": "gz", "position": "RB", "season": 2024, "week": 1, "fantasy_points": 20.0, "receptions": 0, "passing_tds": 0, "carries": 20, "targets": 0},
        {"player_id": "gz", "position": "RB", "season": 2024, "week": 2, "fantasy_points": 20.0, "receptions": 0, "passing_tds": 0, "carries": 20, "targets": 0},
    ])
    return leagues, teams, weeks, moves, stats, {"x": "gx", "y": "gy", "z": "gz"}


def test_breakouts_from_obscurity_and_whether_someone_took_him():
    ev = fbc.events(*_toy())
    got = {(r.position, r.week): (r.pts, r.taken) for r in ev.itertuples()}
    # z's week 1 counts (no earlier games: undrafted and unrostered); his week 2 does not (20 a game before)
    assert got == {("WR", 3): (22.0, True), ("RB", 2): (18.0, False), ("RB", 1): (20.0, False)}


def test_activity_is_the_engines_share_of_teams_with_a_pickup_a_week():
    _l, teams, _w, moves, _s, _m = _toy()
    act = fbc.activity(moves, teams)
    assert act[(2024, "L", 3)] == 0.5                                   # one of two teams has 3 adds by week 3


def test_the_fit_recovers_the_claim_rate_it_was_drawn_with():
    rng = np.random.default_rng(0)
    n = 4000
    d = pd.DataFrame({"activity": rng.uniform(0.3, 0.9, n), "teams": rng.choice([10, 12], n)})
    d["taken"] = rng.random(n) < fbc.p_taken(0.2, d["activity"].to_numpy(), d["teams"].to_numpy())
    assert abs(fbc.fit(d) - 0.2) <= 0.03


def test_stricter_breakouts_need_a_record_and_a_second_week():
    ev = fbc.events(*_toy()).set_index(["position", "week"])
    assert not ev.loc[("RB", 1), "seen"] and not ev.loc[("WR", 3), "seen"]     # x had one earlier game
    assert not ev["twice"].any() and not ev["role"].any()

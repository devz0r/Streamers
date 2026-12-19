"""Matched rival clearance and panel integrity, without historical caches."""
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest
from test_championship_replay import roster
from test_league_replay import _p

from streamer.league.model import TeamRow
from streamer.roster import championship_replay as cr
from streamer.roster import league_replay as lr

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def replay(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    import grade_rival_queues
    return grade_rival_queues


def teams():
    return [TeamRow(str(i), "Team", roster=roster(str(i)), acquisitions=0) for i in range(3)]


def test_rival_prefix_protects_starters_and_uses_distinct_cuts(replay):
    team = teams()[0]
    team.roster.extend([_p("spare", "RB", 1), _p("extra", "RB", 1)])
    free = [_p(str(i), "RB", i) for i in (2, 3, 4, 5)]
    snap = SimpleNamespace(starting_slots=lr.SLOTS, free_agents=free)
    noise = {"2": 10, "3": 2, "4": 1, "5": 1}
    queue = replay.rival_queue(snap, team, noise, 3)
    assert [p.player_id for p, _ in queue] == ["3", "5", "4"]
    assert replay.rival_queue(snap, team, noise, 1) == queue[:1]
    assert len({p.player_id for _, p in queue}) == 3
    assert all(p not in lr.best_lineup(team.roster, lr.SLOTS) for _, p in queue)


def test_loss_preserves_priority_and_cut_before_second_rival_win(replay):
    a, b, idle = teams()
    state = cr.State([a, b, idle], [0, 1, 2], [])
    x, y, z = [_p(k, "WR", 17) for k in "xyz"]
    pool = {p.player_id: p for p in (x, y, z)}
    keep, cut = b.roster[-2:]
    replay.clear(state, pool, {0: [(x, a.roster[-1]), (y, a.roster[-2]), (z, a.roster[-2])],
                               1: [(x, keep), (y, cut)]}, 1)
    assert state.order == [2, 1, 0] and not pool
    assert keep in b.roster and y in b.roster and cut not in b.roster
    assert x in a.roster and z in a.roster and idle.acquisitions == 0
    assert state.stats["contested"] == 2
    assert state.stats["lost"] == state.stats["won"] == state.stats["rival_repeat"] == 1
    assert state.stats["rival_windows"] == 1
    cr.check(state)


def test_illegal_claim_keeps_priority_and_target_available(replay):
    state = cr.State(teams(), [0, 1, 2], [])
    x = _p("x", "WR", 17)
    replay.clear(state, {"x": x}, {0: [(x, state.teams[0].roster[0])],
                                   1: [(x, state.teams[1].roster[-1])]}, 0)
    assert state.stats["illegal"] == 1 and state.stats["lost"] == 0
    assert state.order == [0, 2, 1] and x in state.teams[1].roster


def test_panel_pairing_and_counts(replay):
    from score_rival_queues import validate
    rows = [dict(profile=p, season=y, seed=y * 1000 + i, seat=i % fmt.n_teams,
                 limit=k, arm=a, wins=7, **dict.fromkeys(replay.FIELDS, 0))
            for p, fmt in lr.FORMATS.items() for y in replay.YEARS for i in replay.DRAFTS
            for k in [1, 3] for a in ["engine", "volume"]]
    df = pd.DataFrame(rows)
    validate(df)
    with pytest.raises(ValueError, match="unmatched"):
        validate(df.iloc[1:])
    with pytest.raises(ValueError, match="unmatched"):
        validate(pd.DataFrame([rows[1], *rows[1:]]))
    with pytest.raises(ValueError, match="Inconsistent"):
        validate(df.assign(lost=1))

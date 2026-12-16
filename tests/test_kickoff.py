"""Information and roster constraints when reconsidering a lineup."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta

import numpy as np
import pytest

from streamer.league.model import PlayerRow
from streamer.roster import kickoff, lineup

EARLY = datetime(2026, 10, 18, 17, tzinfo=UTC)
LATE = EARLY + timedelta(hours=3, minutes=25)


def player(pid, position="WR", kick=LATE, **kwargs):
    return PlayerRow(pid, pid, position, kickoff=kick.isoformat(), projection=10.0,
                     projection_sd=6.0, outcome_sd=5.0, **kwargs)


def gains(starters, roster, sits, samples):
    index = {p.player_id: j for j, p in enumerate(roster)}
    branches = kickoff._announcements(roster, np.array(sits, bool), index)
    return kickoff.cover_scores(starters, roster, np.array(samples), branches, index)


def test_shared_backup_covers_either_but_only_once():
    a, b, c = [player(x) for x in "abc"]
    sits = [[0, 0, 0], [1, 0, 0], [0, 1, 0], [1, 1, 0]]
    totals = gains({"WR": [a, b]}, [a, b, c], sits, [[0, 0, 10]] * 4)
    np.testing.assert_array_equal(totals, [0, 10, 10, 10])
    assert totals @ [0.64, 0.16, 0.16, 0.04] == pytest.approx(3.6)


def test_later_scratch_cannot_recover_an_early_bench_score():
    starter = player("q", kick=EARLY)
    backup = player("backup")
    early = replace(player("early", kick=EARLY), projection=8)
    late = replace(player("late"), projection=4)
    roster = [starter, backup, early, late]
    # Same initial information, so the manager commits to waiting for backup
    # in both draws. The second absence only becomes known after early locks.
    extra = gains({"WR": [starter]}, roster, [[1, 0, 0, 0], [1, 1, 0, 0]],
                  [[0, 3, 40, 15], [0, 0, 40, 15]])
    np.testing.assert_array_equal(extra, [3, 15])


def test_locked_flex_cannot_bridge_a_late_inactive():
    a = player("q")
    b = player("fixed", kick=EARLY)
    c = player("back", "RB")
    assert gains({"WR": [a], "FLEX": [b]}, [a, b, c], [[1, 0, 0]], [[0, 1, 9]])[0] == 0
    b.kickoff = LATE.isoformat()
    assert gains({"WR": [a], "FLEX": [b]}, [a, b, c], [[1, 0, 0]], [[0, 1, 9]])[0] == 9


def test_available_information_at_announcement_and_kickoff():
    p = player("q", play_probability=0.8, status="Q")
    release = LATE - lineup.INACTIVES_LEAD
    before = kickoff.update(p, release - timedelta(seconds=1), "BN", False, 22.0)
    assert before.status == "Q" and before.actual_points is None
    assert kickoff.update(p, release, "BN", False).is_out
    active = kickoff.update(p, release, "WR", True, 22.0)
    assert active.week_value == 12.5 and active.play_probability == 1.0
    assert not active.locked
    assert kickoff.update(p, LATE, "WR", True).locked
    assert p.play_probability == 0.8


def test_final_margin_changes_the_pick_without_unlocking_the_bench(monkeypatch):
    def draws(players, n, rng, sits):
        values = {"safe": 10, "risky": np.tile([0, 18], n // 2), "locked": 50, "parked": 100}
        return np.column_stack([np.broadcast_to(values.get(p.player_id, p.actual_points), n) for p in players])

    monkeypatch.setattr(lineup, "sample_points", draws)
    safe, risky = player("safe"), replace(player("risky"), projection=9)
    locked = player("locked", slot="WR", locked=True, actual_points=50.0)
    parked = player("parked", slot="BN", locked=True, actual_points=100.0)
    opponent = player("opp", slot="WR", locked=True, actual_points=63.0)
    roster = [safe, risky, parked, locked]
    chase = kickoff.decide(roster, {"WR": 2}, [opponent])
    assert chase.starters["WR"] == [locked, risky]
    assert chase.expected_starters["WR"] == [locked, safe]
    assert chase.margin_range == (-5, 2)
    protect = kickoff.decide(roster, {"WR": 2}, [replace(opponent, actual_points=58.0)])
    assert protect.starters["WR"] == [locked, safe]
    assert protect.margin_range is None

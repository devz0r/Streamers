"""Offline checks for observed rival activity, conditional requests and title inference."""
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest
from test_league_replay import _p
from test_rival_queues import teams

from streamer.roster import championship_replay as cr
from streamer.roster import league_replay as lr

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def scripts(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))


def test_execution_union_deduplicates_and_filters():
    from pickup_history import cohort
    batch = pd.DataFrame(dict(league="a", season=2026, synced_at=10, observed_at=20,
                              player_id=list("xyz"), state=["rival", "missing", "free"]))
    snap = pd.DataFrame(dict(slot=[1, 2], state="rival", player_id=["x", "q"], feed_read=True))
    events = pd.DataFrame(dict(league="a", season=2026, slot=1, player_id=list("xxyzzzzu"),
                               processed_at=[15, 19, 20, 10, 21, 18, 13, 14],
                               ours=[False] * 5 + [True, False, False],
                               kind=["WAIVER"] * 6 + ["FREEAGENT", "WAIVER"]))
    row = cohort(batch, snap, events, 2)
    assert row["counts"] == "0 2" and row["confirmed"] == 2 and row["overlap"] == 1
    assert row["missing"] == 1
    assert cohort(batch, snap, pd.DataFrame(), 2)["counts"] == "0 1"
    with pytest.raises(ValueError, match="coverage"):
        cohort(batch, snap.iloc[:1], events, 2)
    with pytest.raises(ValueError, match="window"):
        cohort(batch.assign(observed_at=None), snap, events, 2)


def test_empirical_draw_retains_joint_week_and_zeroes():
    from grade_pickup_replay import budgets
    from grade_rival_queues import sample_week
    df = pd.read_csv(ROOT / "reports/pickup_history.csv")
    for profile in lr.FORMATS:
        weeks = budgets(df, profile)
        draw = sample_week(weeks, 91, 1)
        assert draw == sample_week(weeks, 91, 1)
        assert 1 not in draw and sorted(draw.values()) in weeks
        assert len(draw) == lr.FORMATS[profile].n_teams - 1
    assert sum(budgets(df, "yahoo")[0]) == 0
    with pytest.raises(ValueError, match="week"):
        budgets(df.iloc[1:], "espn")
    with pytest.raises(ValueError, match="counts"):
        budgets(df.assign(held=100), "espn")


@pytest.mark.parametrize("taken", [True, False])
def test_backup_only_after_loss_and_same_cut(taken):
    from grade_rival_queues import alternatives, clear
    a, b, idle = teams()
    state = cr.State([a, b, idle], [0, 1, 2], [])
    free = [_p(k, "WR", 20 - i) for i, k in enumerate("xyzu")]
    pool = {p.player_id: p for p in free}
    snap = SimpleNamespace(free_agents=free, starting_slots=lr.SLOTS)
    noise = dict.fromkeys(pool, 1)
    assert not alternatives(snap, b, noise, 0)
    queue = alternatives(snap, b, noise, 1)
    assert len(queue) == 3 and all(cut == queue[0][1] for _, cut in queue)
    clear(state, pool, {0: [(free[0], a.roster[-1])] if taken else [], 1: queue}, 0, conditional=True)
    assert b.acquisitions == 1 and free[int(taken)] in b.roster
    assert state.stats["rival_active"] == 1 and state.stats["rival_repeat"] == 0
    cr.check(state)


def test_paired_decision_requires_repeatable_gains():
    from score_pickup_replay import decision
    years = pd.Index([y for y in range(2022, 2026) for _ in range(24)], name="season")
    d = pd.Series(0, index=years)
    assert decision(d)[1:] == (1., False)
    d.loc[2022] = 1
    assert decision(d)[1] < .025 and not decision(d)[2]
    d.loc[2023] = 1
    assert decision(d)[2]
    d.iloc[[50, 74]] = -1
    assert not decision(d)[2]


def test_committed_panel_is_complete_and_reproduces_tables(capsys):
    from score_pickup_replay import report, validate
    panel = pd.read_csv(ROOT / "reports/pickup_replay.csv")
    report(panel, pd.read_csv(ROOT / "reports/pickup_history.csv"))
    assert capsys.readouterr().out in (ROOT / "DECISIONS.md").read_text()
    with pytest.raises(ValueError, match="paired"):
        validate(panel.iloc[1:])
    with pytest.raises(ValueError, match="Inconsistent"):
        validate(panel.assign(rival_wins=panel.desired + 1))

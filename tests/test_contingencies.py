"""Kickoff-order replay checks with fixed, timezone-aware game times."""
from pathlib import Path

import pandas as pd
import pytest

from streamer.league.model import PlayerRow
from streamer.roster import lineup

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def scripts(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))


def player(pid, pos, kick, points, play=1.):
    return PlayerRow(player_id=pid, name=pid, position=pos, team="SEA", projection=points,
                     kickoff=f"2025-10-05T{kick}:00+00:00", play_probability=play,
                     projection_sd=5, outcome_sd=5)


def test_preserving_flex_opens_cross_position_contingency():
    from replay_contingencies import execute
    late = player("late", "WR", "20:00", 13, .7)
    first = player("first", "WR", "17:00", 11)
    rb = player("back", "RB", "20:00", 7)
    roster = [late, first, rb]
    initial = {"WR": [late], "FLEX": [first]}
    assert not lineup.swap_pairs(initial, roster)
    arranged, _ = lineup.flex_last(initial)
    plan = lineup.swap_pairs(arranged, roster)
    assert plan == [(late, rb)]
    assert execute(arranged, plan, set()) == ([first, late], [])
    assert execute(arranged, plan, {"late"}) == ([first, rb], ["late"])
    assert execute(arranged, plan, {"late", "back"}) == ([first, late], [])


def test_exact_lock_and_different_news_windows():
    from replay_contingencies import decision
    q = player("q", "WR", "20:00", 14, .75)
    exact = player("exact", "WR", "18:30", 8)
    between = player("between", "WR", "18:45", 6)
    later = player("later", "WR", "21:00", 5)
    opp = player("opp", "WR", "20:00", 9)
    def run(lead, inactive):
        return decision([q, exact, between, later], {"WR": 1}, [opp], 9, inactive,
                        {"q": 0, "exact": 8, "between": 12, "later": 4}, {}, lead)
    original = lineup.INACTIVES_LEAD
    a, b = run(90, {"q"}), run(60, {"q"})
    assert a["flex"] == 12 and b["flex"] == 4
    assert a["early"] == b["early"] == 8
    assert run(90, set())["flex"] == 0  # zero points alone never trigger a substitution
    assert lineup.INACTIVES_LEAD == original


def test_unknown_scores_and_repeated_inactives():
    from score_contingencies import summarize
    g = pd.DataFrame(dict(year=2023, week=[1, 1, 2], opponent=8, fixed=4, flex=[10, 8, None],
                          fixed_ids=1, flex_ids=2, fixed_swaps=None, flex_swaps="45"))
    result = summarize(g, "flex", "fixed")
    assert result["events"] == 1 and result["missing"] == 1
    assert result["net"] == 1.5 and result["points"] == 10


def test_archive_distinguishes_missing_and_empty_coverage():
    from archive_contingencies import plan
    assert plan({}) == ("unavailable", [])
    doc = dict(players=[dict(l=False, f=False)]*3, presets=dict(win=[0, 1]),
               slots=["WR", "WR"], cover={})
    assert plan(doc) == ("available", [])
    doc["cover"] = {"0": {"WR": [1, 2]}, "1": {"WR": [2]}}
    assert plan(doc) == ("available", [(0, 2)])


def test_anonymous_tables_reproduce():
    from score_contingencies import score, strict_types
    d = pd.read_csv(ROOT / "reports/contingencies.csv.gz", dtype=strict_types())
    assert not {"player", "name", "player_id", "team"}.intersection(d.columns)
    with pytest.raises(ValueError):
        score(d.iloc[:-1])
    for name, result in zip(("scores", "coverage"), score(d)):
        result["season"] = result.season.astype(str)
        expected = pd.read_csv(ROOT / f"reports/contingency_{name}.csv")
        pd.testing.assert_frame_equal(result, expected, atol=1e-8)

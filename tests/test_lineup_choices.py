"""Offline checks of paired lineups and archived preset eligibility."""
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def scripts(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))


def test_snapshot_uses_starter_sets_and_rejects_locked_or_short():
    from archived_lineup_choices import difference, presets
    players = [dict(n=name, pos="WR", tm="SEA", l=False, f=False) for name in ("A", "B", "C")]
    d = dict(players=players, presets=dict(win=[1, 0], pts=[0, 1]), slots=["WR", "FLEX"])
    assert presets(d) == "same"
    d["presets"]["win"] = [2, 0]
    assert presets(d) == "changed"
    labels = {(3, "SEA", "WR", "c"): 0, (3, "SEA", "WR", "b"): 3}
    assert difference(d, 3, labels) == -3
    assert pd.isna(difference(d, 4, labels))
    players[2]["f"] = True
    assert presets(d) == "locked"
    d["presets"]["win"] = [0, 0]
    assert presets(d) == "incomplete"


def test_zero_missing_and_ties():
    from replay_lineup_choices import totals
    from score_lineup_choices import credit
    p = SimpleNamespace(player_id="p")
    assert totals([p], {}) == (0, False)
    assert totals([p], {"p": 0.}) == (0, True)
    assert credit(pd.Series([1, 2, 3]), pd.Series([2]*3)).tolist() == [0., .5, 1.]


def test_decisions_exclude_unresolved_and_preserve_band_boundaries():
    from score_lineup_choices import score
    d = pd.DataFrame(dict(year=2024, profile="test", draft=1, week=[1, 2, 3], seat=1, short=False,
                          changed=True, complete=[True, True, False], repeat=True, swaps=False,
                          ev_prob=[.4, .5, .6], win_prob=[.41, .51, .61], ev_score=[8, 11, 2],
                          win_score=[10, 9, 13], opponent=10, risk=1., edge_check=.01, cost=1.))
    s = score(d).query("year == 'all'").set_index(["scope", "band"])
    assert s.at[("main", "40to50"), "net"] == .5
    assert s.at[("main", "50to60"), "net"] == -1.
    assert s.at[("zero", "all"), "net"] == .5
    with pytest.raises(ValueError):
        score(pd.concat([d, d]))


@pytest.mark.parametrize("name,table,drafts", [("choices", "choice_scores", 8), ("full", "full_scores", 2)])
def test_reproduce(name, table, drafts):
    from score_lineup_choices import score
    d = pd.read_csv(ROOT / f"reports/lineup_{name}.csv.gz")
    assert len(d) == drafts * 4 * 14 * (10 + 14)
    result = score(d)
    result["year"] = result.year.astype(str)
    pd.testing.assert_frame_equal(result, pd.read_csv(ROOT / f"reports/lineup_{table}.csv"), atol=1e-8)

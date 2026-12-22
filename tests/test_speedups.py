"""Each fast path gives exactly what the plain version it replaced gives."""
from __future__ import annotations

import itertools
from datetime import UTC, datetime
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
from scipy import stats

from streamer import teams
from streamer.config import get_config
from streamer.data import nflverse
from streamer.data.props import mean_from_poisson_line
from streamer.league.model import SLOT_ELIGIBILITY, PlayerRow
from streamer.roster import comps, deadlines, lineup
from streamer.roster.season import all_play

SLOTS = {"QB": 1, "RB": 2, "WR": 2, "TE": 1, "FLEX": 1, "DST": 1}


def test_poisson_rate_is_the_bisection_on_scipy():
    def plain(line, p):
        lo, hi = 1e-6, 25.0
        for _ in range(80):
            mid = (lo + hi) / 2.0
            lo, hi = (mid, hi) if stats.poisson.sf(int(np.floor(line)), mid) < p else (lo, mid)
        return (lo + hi) / 2.0

    for line, p in itertools.product((0.5, 1.5, 2.0, 5.5, 9.5), (1e-6, 0.03, 0.4871, 0.5, 0.93, 1 - 1e-6)):
        assert mean_from_poisson_line(line, p) == plain(line, p)


def test_team_names_match_one_at_a_time():
    s = pd.Series(["KC", "kc ", "Los Angeles Rams", "OAK", None, np.nan, "", "nobody", "KC"], index=range(5, 14),
                  name="posteam")
    pd.testing.assert_series_equal(teams.normalize_team_series(s), s.map(teams.normalize_team))
    empty = pd.Series([], dtype=object)
    assert teams.normalize_team_series(empty).empty


def test_instants_match_one_at_a_time():
    s = pd.Series(["2026-10-01T12:00:00+00:00", "2026-10-01 08:00:00-04:00", "2026-10-01 12:00", None, np.nan, "x",
                   datetime(2026, 10, 1, 12, tzinfo=UTC), pd.NaT, "2026-10-01T12:00:00+00:00"], index=range(3, 12),
                  name="logged_at")
    pd.testing.assert_series_equal(deadlines.instants(s), pd.to_datetime(s.map(deadlines.utc), utc=True))


def test_calendar_is_read_again_when_the_file_changes(tmp_path):
    cfg = SimpleNamespace(raw_dir=tmp_path)
    row = {"season": 2026, "week": 1, "gameday": "2026-09-13", "gametime": "13:00", "home_team": "KC",
           "away_team": "DEN", "game_id": "g", "home_score": np.nan, "away_score": np.nan, "game_type": "REG"}
    pd.DataFrame([row]).to_parquet(tmp_path / "schedules.parquet")
    games, _weeks = deadlines.calendar(cfg, 2026)
    assert not games[1, "KC"][3]
    games.clear()                                        # a caller's own copy
    assert (1, "KC") in deadlines.calendar(cfg, 2026)[0]
    pd.DataFrame([{**row, "home_score": 20.0, "away_score": 3.0}]).to_parquet(tmp_path / "schedules.parquet")
    assert deadlines.calendar(cfg, 2026)[0][1, "KC"][3]


def test_play_by_play_is_kept_but_never_stale_or_shared(tmp_path, monkeypatch):
    cfg = get_config()
    monkeypatch.setattr(type(cfg), "raw_dir", property(lambda self: tmp_path))
    monkeypatch.setattr(nflverse, "latest_available_season", lambda cfg=None: 2025)
    monkeypatch.setattr(nflverse, "_PBP", {})
    reads = []
    real = nflverse.cached_frame
    monkeypatch.setattr(nflverse, "cached_frame", lambda path, *a, **k: reads.append(path.name) or real(path, *a, **k))
    path = tmp_path / "pbp_2024.parquet"
    pd.DataFrame({"game_id": ["a"], "week": [1], "posteam": ["OAK"]}).to_parquet(path)
    first = nflverse.load_pbp([2024], cfg)
    first.loc[0, "posteam"] = "changed by a caller"
    assert nflverse.load_pbp([2024], cfg).posteam.tolist() == ["LV"] and len(reads) == 1
    pd.DataFrame({"game_id": ["a", "b"], "week": [1, 2], "posteam": ["OAK", "KC"]}).to_parquet(path)
    assert len(nflverse.load_pbp([2024], cfg)) == 2 and len(reads) == 2


def _player(i: int, pos: str, value: float, **more) -> PlayerRow:
    return PlayerRow(player_id=f"p{i}", name=f"P{i}", position=pos, team="KC", slot="BN", projection=value, **more)


def _roster(rng) -> list[PlayerRow]:
    spots = ["QB", "QB", "RB", "RB", "RB", "RB", "WR", "WR", "WR", "WR", "TE", "TE", "DST"]
    return [_player(i, pos, round(float(rng.uniform(2, 20)), 1)) for i, pos in enumerate(spots)]


def _plain_lineups(roster, slots, extra=lineup.PRUNE_EXTRA):
    """The enumeration written out with sets and dictionaries."""
    order = sorted(slots.items(), key=lambda kv: (len(SLOT_ELIGIBILITY.get(kv[0], (kv[0],))), kv[0]))
    ranked = sorted(roster, key=lambda p: -p.week_value)
    out, seen = [], set()

    def go(i, used, chosen):
        if i == len(order):
            if frozenset(used) not in seen:
                seen.add(frozenset(used))
                out.append(dict(chosen))
            return
        slot, count = order[i]
        pool = [p for p in ranked if p.player_id not in used and lineup._eligible(p, slot)][: count + extra]
        for combo in itertools.combinations(pool, min(count, len(pool))):
            go(i + 1, used | {p.player_id for p in combo}, {**chosen, slot: list(combo)})

    go(0, set(), {})
    return out


@pytest.mark.parametrize("short", [False, True])
def test_lineups_are_the_plain_enumeration(short):
    roster = _roster(np.random.default_rng(3))
    if short:
        roster = [p for p in roster if p.position != "TE"]              # a slot nobody can fill
    plain = _plain_lineups(roster, SLOTS)
    assert lineup.enumerate_lineups(roster, SLOTS) == plain and len(plain) > 50
    fast = lineup._with_locks(roster, SLOTS)
    assert [{s: ps for s, ps in lu.items()} for lu in fast] == [{s: lu[s] for s in SLOTS} for lu in plain]
    index = {p.player_id: i for i, p in enumerate(roster)}
    draws = np.random.default_rng(1).normal(10, 5, (300, len(roster)))
    np.testing.assert_array_equal(lineup._totals(fast, draws, index), lineup._totals(list(fast), draws, index))


def test_locked_starters_stay_in_every_lineup():
    roster = _roster(np.random.default_rng(4))
    roster[2].slot, roster[2].locked = "RB", True
    fast = lineup._with_locks(roster, SLOTS)
    index = {p.player_id: i for i, p in enumerate(roster)}
    assert all(roster[2] in lu["RB"] for lu in fast)
    assert fast.indicator(len(roster), index)[:, 2].all()


def test_best_known_picks_what_scoring_every_lineup_picks():
    rng = np.random.default_rng(5)
    roster = _roster(rng)
    adds = [_player(50 + i, pos, 12.0) for i, pos in enumerate(("RB", "WR", "DST"))]
    index = {p.player_id: i for i, p in enumerate(roster + adds)}
    draws = rng.normal(10, 6, (500, len(index)))
    opp = rng.normal(80, 15, 500)
    bits, known = {}, {}
    for add in adds:
        for drop in roster:
            team = [p for p in roster if p is not drop] + [add]
            plain = int(np.argmax(lineup._win_rates(list(lineup._with_locks(team, SLOTS)), draws, index, opp)))
            fast = lineup._with_locks(team, SLOTS, of=bits)
            assert lineup.best_known(fast, draws, index, opp, known) == plain


def test_trailing_form_is_each_player_on_his_own():
    rng = np.random.default_rng(6)
    n = 400
    h = pd.DataFrame({"player_id": rng.choice(list("abcdefg"), n), "season": rng.choice([2024, 2025], n),
                      "week": rng.integers(1, 18, n), "team": "KC", "position": "WR",
                      **{c: rng.gamma(2.0, 4.0, n) for c in ("total_fantasy_points_exp", "fantasy_points_ppr",
                                                               "targets", "carries", "target_share")}})
    h.loc[rng.choice(n, 25, replace=False), "targets"] = np.nan
    games = pd.DataFrame({"season": [2024], "week": [1], "team": ["KC"], "game_type": ["REG"], "spread_line": [1.0],
                          "total_line": [44.0], "is_home": [1]})
    games = pd.concat([games.assign(season=s, week=w) for s in (2024, 2025) for w in range(1, 18)])
    h["row"] = np.arange(n)
    got = comps.features(h, games)
    want = h.sort_values(["player_id", "season", "week"]).groupby("player_id", sort=False)["targets"].transform(
        lambda s: s.shift(1).rolling(4, min_periods=comps.MIN_GAMES).mean())
    assert len(got) > 200
    np.testing.assert_array_equal(got["tgt4"].to_numpy(), want.loc[got["row"]].to_numpy())


def test_all_play_counts_wins_and_half_ties():
    s = np.round(np.random.default_rng(7).normal(100, 6, (6, 200, 3)))
    want = np.zeros(6)
    for i in range(6):
        for j in range(6):
            if i != j:
                want[i] += (s[i] > s[j]).mean() + 0.5 * (s[i] == s[j]).mean()
    np.testing.assert_allclose(all_play(s), want / 5)

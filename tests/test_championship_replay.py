"""Offline paired-decision replay tests. All managers and scores are synthetic."""

from types import SimpleNamespace

import pytest
from test_league_replay import _p, _pool

from streamer.league.model import TeamRow
from streamer.roster import championship_replay as cr
from streamer.roster import league_replay as lr


def roster(prefix):
    return [_p(prefix + str(i), pos, 15 if i < 6 else 1)
            for i, pos in enumerate(["QB", "RB", "RB", "WR", "WR", "TE", "WR", "WR"])]


def test_partial_clearance_preserves_cut_and_rolls_only_winners():
    teams = [TeamRow(str(i), "Team", roster=roster(str(i)), acquisitions=0) for i in range(3)]
    state = cr.State(teams, [0, 1, 2], [])
    high, low = _p("first", "WR", 30), _p("next", "WR", 10)
    pool = {p.player_id: p for p in [high, low]}
    keep, cut = teams[1].roster[-2:]
    cr.clear(state, {0, 1}, pool, lr.SLOTS, 1, [(high, keep), (low, cut)])
    assert high in teams[0].roster and low in teams[1].roster
    assert keep in teams[1].roster and cut not in teams[1].roster
    assert not pool and state.order == [2, 0, 1]
    assert state.stats["partial"] == state.stats["wins_on_wire"] == 1
    assert teams[2].acquisitions == 0
    cr.check(state)


def test_failed_or_illegal_request_does_not_cost_position():
    teams = [TeamRow(str(i), "Team", roster=roster(str(i)), acquisitions=0) for i in range(2)]
    state = cr.State(teams, [0, 1], [])
    add = _p("new", "WR", 30)
    pool = {"new": add}
    cr.clear(state, {0}, pool, lr.SLOTS, 0, [(add, teams[0].roster[0])])
    assert "new" in pool and teams[0].acquisitions == 0
    assert state.order == [0, 1] and state.stats["wins_on_wire"] == 0


def test_title_requests_apply_safety_and_priority(monkeypatch):
    me = TeamRow("0", "Team", roster=roster("p"), is_mine=True)
    add, other = _p("x", "WR", 2), _p("y", "WR", 3)
    snap = SimpleNamespace(teams=[me], my_team=me, starting_slots=lr.SLOTS)
    def claim(player, gain, cost):
        return SimpleNamespace(verdict="claim", add=player, drop=me.roster[-1], gain_now=gain,
                               priority_cost=cost, watch=False, how="", drop_options=[])
    moves = [claim(add, .1, .11), claim(other, .02, 0)]
    unsafe = SimpleNamespace(verdict="plan", gain=.5, moves=[(add, me.roster[3])])
    monkeypatch.setattr(cr, "TitleEngine", lambda *a, **kw: SimpleNamespace(moves=lambda n: moves))
    monkeypatch.setattr(cr, "PlanFinder", lambda *a: SimpleNamespace(find=lambda n: [unsafe]))
    assert cr.title_requests(snap, None, 1) == [(other, me.roster[-1])]


def test_postseason_byes_advance_without_a_phantom_score(cfg):
    rows = _pool(300)
    state = cr.initial(rows, lr.YAHOO, 13, 0)
    for i, team in enumerate(state.teams):
        team.wins, team.losses = 14 - i, i
    view, pairs, active = cr.board(state, rows, 15, 2024, cfg.for_profile("yahoo"), {})
    assert active == set(range(6)) and {t for pair in pairs for t in pair} == {2, 3, 4, 5}
    assert view.rules["playoff_results"] == []
    players = {i: [_p(str(i), "QB", 10)] for i in active}
    cr.settle(state, 15, pairs, players, {(15, str(i)): i for i in active}, 0)
    _, pairs, active = cr.board(state, rows, 16, 2024, cfg.for_profile("yahoo"), {})
    assert active == {0, 1, 4, 5}
    assert (0, 5) in pairs and (1, 4) in pairs
    assert state.teams[0].wins == 14 and len(state.results) == 2


def test_division_byes_and_final_tie(cfg):
    rows = _pool()
    state = cr.initial(rows, lr.ESPN, 19, 1)
    for i, team in enumerate(state.teams):
        team.wins, team.losses, team.points_for = 7, 7, 100 - i
    state.teams[2].points_for = 101
    snap, pairs, _ = cr.board(state, rows, 15, 2025, cfg.for_profile("espn"), {})
    state.seeds = cr.playoff_state(snap, cfg.for_profile("espn")).seeds
    assert state.seeds[:3] == [2, 1, 0] and all(1 not in pair and 2 not in pair for pair in pairs)
    cr.settle(state, 17, [(0, 1)], {0: [], 1: []}, {}, 1)
    assert state.stats["title"] == 1


@pytest.mark.parametrize("profile", ["espn", "yahoo"])
def test_paired_drafts_replay_without_future_scores_or_false_trade_effects(cfg, monkeypatch, profile):
    cfg = cfg.for_profile(profile)
    players = _pool(300)
    units = [_p(f"{pos}-{i}", pos, 9) for pos in lr.UNIT_SLOTS for i in range(16)]
    data = SimpleNamespace(cfg=cfg, year=2024, history=None, bye={}, points={},
                           rows={w: players for w in range(1, 18)}, units={w: units for w in range(1, 18)})
    calls = []
    def requests(snap, *args):
        assert not any(p.actual_points is not None for p in snap.all_players())
        calls.append((snap.week, snap.my_team.wins, snap.my_team.points_for))
        return []
    monkeypatch.setattr(cr, "title_requests", requests)
    monkeypatch.setattr(cr, "offer", lambda *a: (True, None))
    original = cr.starters
    monkeypatch.setattr(cr, "starters", lambda snap, pairs, active, pool, mine, opt, seed, stats:
                        original(snap, pairs, active, pool, mine, False, seed, stats))
    first = cr.replay(data, 100, 0)
    assert [r["arm"] for r in first] == list(cr.ARMS)
    assert first[-1] == dict(first[-2], arm="trade", offered=1)
    assert first[-1]["wins"] == 7 and first[-1]["title"] == 1
    prefix = calls.copy()
    calls.clear()
    data.points = {(17, p.player_id): 1 for p in players}
    assert cr.replay(data, 100, 0) == first
    assert calls == prefix and [w for w, _, _ in calls] == list(range(2, 18))
    assert all(p.on_waivers is not True for p in players)


def test_accepted_trade_exchanges_only_the_designated_players():
    teams = [TeamRow(str(i), "Team", roster=roster(str(i))) for i in range(3)]
    original = [{p.player_id for p in t.roster} for t in teams]
    snap = lr.LeagueSnapshot("espn", "espn", "test", "Replay", 2025, 9, lr.SLOTS, 6, teams,
                             [_p("wire", "WR", 8)], None, "")
    mine = sorted(original[0] - {"06", "07"}) + ["16", "wire"]
    other = sorted(original[1] - {"16", "17"}) + ["06", "07"]
    cr.execute(snap, 0, (1, mine, other))
    cr.check(cr.State(teams, [1, 2, 0], []))
    assert not snap.free_agents
    assert {p.player_id for p in teams[2].roster} == original[2]
    assert "17" not in {p.player_id for p in snap.all_players()}


def test_missing_held_player_returns_as_stub_then_recovers(cfg):
    rows = _pool()
    first = cr.initial(rows, lr.ESPN, 9, 0)
    missing = first.teams[0].roster[0]
    filtered = [p for p in rows if p.player_id != missing.player_id]
    snap, _, _ = cr.board(first, filtered, 2, 2025, cfg, {})
    assert snap.my_team.roster[0].player_id == missing.player_id
    assert snap.my_team.roster[0].projection == 0
    snap, _, _ = cr.board(first, rows, 3, 2025, cfg, {missing.team: {3}})
    assert snap.my_team.roster[0].projection == missing.projection and snap.my_team.roster[0].on_bye
    assert not missing.on_bye


def test_offer_only_uses_previous_weeks(cfg, monkeypatch):
    import pandas as pd

    data = pd.DataFrame({"season": [2021, 2022, 2022, 2023], "week": [17, 8, 9, 2]})
    seen = []
    def finder(snap, model, history, check):
        seen.extend(history.index)
        return SimpleNamespace(find=lambda _: SimpleNamespace(top=[], best=[], likely=[]))
    engine = SimpleNamespace(model=None, confirmation=lambda: SimpleNamespace(model=None))
    monkeypatch.setattr(cr, "TitleEngine", lambda *a, **kw: engine)
    monkeypatch.setattr(cr, "TradeFinder", finder)
    snap = SimpleNamespace(season=2022, week=9, all_players=lambda: [])
    assert cr.offer(snap, cfg, data, 3) == (False, None)
    assert seen == [0, 1]


def test_tables_enforce_complete_pairs_and_declines(monkeypatch):
    from pathlib import Path

    import pandas as pd

    monkeypatch.syspath_prepend(str(Path(__file__).parents[1] / "scripts"))
    import score_championship as score

    rows = []
    for p, fmt in lr.FORMATS.items():
        for y in score.YEARS:
            for i in score.DRAFTS:
                for arm in cr.ARMS:
                    r = dict.fromkeys(cr.COUNTS, 0)
                    if arm in ("combined", "trade"):
                        r.update(title_windows=15, made=1, final=1, title=int(i == 601))
                    rows.append(dict(profile=p, season=y, seed=y * 1000 + i, seat=i % fmt.n_teams,
                                     arm=arm, points=800, wins=7, **r))
    frame = pd.DataFrame(rows)
    text = score.markdown(frame)
    assert "| Both | All | combined vs rule | 64 | 8 | 0 | +12.50" in text
    assert "| yahoo | combined vs rule | 4 / 0 / 0 |" in text
    with pytest.raises(ValueError, match="unpaired"):
        score.validate(frame.iloc[:-1])
    with pytest.raises(ValueError, match="duplicate"):
        score.validate(pd.concat([frame.iloc[:-1], frame.iloc[:1]]))
    frame.loc[frame.arm == "trade", "wins"] = 9
    with pytest.raises(ValueError, match="without a trade"):
        score.validate(frame)


def test_multiple_claim_rule_searches_past_capped_players_and_protects_starters(monkeypatch):
    from pathlib import Path

    monkeypatch.syspath_prepend(str(Path(__file__).parents[1] / "scripts"))
    import grade_claim_volume as volume

    mine = roster("t")
    mine.extend([_p("extra", "QB", 40), _p("depth", "RB", 1), _p("depth2", "WR", 1)])
    free = [_p("capped", "QB", 12)] + [_p(f"free{i}", "RB", 8 - i) for i in range(4)]
    snap = SimpleNamespace(my_team=TeamRow("0", "Self", roster=mine),
                           starting_slots=lr.SLOTS, free_agents=free)
    keep = {p.player_id for p in lr.best_lineup(mine)}
    pairs = volume.requests(snap, None, 0)
    assert [a.player_id for a, _ in pairs] == ["free0", "free1", "free2"]
    cuts = {p.player_id for _, p in pairs}
    assert len(cuts) == 3 and not cuts.intersection(keep)


def test_published_results_match_both_replay_tables(monkeypatch):
    from pathlib import Path

    import pandas as pd

    root = Path(__file__).parents[1]
    monkeypatch.syspath_prepend(str(root / "scripts"))
    import grade_claim_volume as volume
    import score_championship as score

    decisions = (root / "DECISIONS.md").read_text(encoding="utf-8")
    panel = pd.read_csv(root / "reports/championship_replay.csv")
    extra = pd.read_csv(root / "reports/championship_volume.csv")
    assert score.markdown(panel) in decisions
    assert volume.report(extra, panel) in decisions
    with pytest.raises(ValueError, match="paired"):
        volume.report(extra.iloc[1:], panel)

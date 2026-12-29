"""Waiver moves valued by title odds."""

from __future__ import annotations

import math

import numpy as np

import pytest

from streamer.league.model import PlayerRow
from streamer.roster import season as season_mod
from streamer.roster.title_moves import (
    TitleEngine,
    TitleMove,
    drop_choice,
    ir_capacity,
    move_text,
    p_win_claim,
    toss_ups,
)
from test_season import _league


@pytest.fixture(autouse=True)
def _no_byes(monkeypatch):
    monkeypatch.setattr(season_mod, "nfl_byes", lambda *a, **k: {})


def test_claim_odds_fall_as_priority_falls_and_with_more_rivals():
    top = p_win_claim(1, 10, 0.3)
    mid = p_win_claim(5, 10, 0.3)
    last = p_win_claim(10, 10, 0.3)
    assert top == pytest.approx(1.0) and top > mid > last
    assert last == pytest.approx(0.7 ** 9)                  # only if nobody else claims
    assert p_win_claim(5, 10, 0.6) < mid


def _fa(pid: str, pos: str, ros: float) -> PlayerRow:
    return PlayerRow(player_id=pid, name=pid, position=pos, team="SEA", slot="FA", projection=ros,
                     projection_sd=6.0, outcome_sd=6.0, ros_value=ros, ros_sd=2.0,
                     eligible_slots=[pos, "FLEX"])


def test_a_star_on_the_wire_is_a_claim_and_a_scrub_is_not(cfg):
    snap = _league([1.0, 1.1, 1.0, 1.05, 0.95, 1.0])
    snap.free_agents = [_fa("star", "RB", 24.0), _fa("scrub", "WR", 3.0),
                        _fa("rep1", "RB", 6.0), _fa("rep2", "WR", 6.0), _fa("rep3", "RB", 5.5), _fa("rep4", "WR", 5.5)]
    snap.teams[0].waiver_rank = 4
    for t in snap.teams:
        t.acquisitions = 3
    engine = TitleEngine(snap, cfg, n_sims=3000, candidates=8)
    moves = {m.add.player_id: m for m in engine.moves(8)}
    assert "star" in moves and moves["star"].verdict == "claim"
    assert moves["star"].p_now > engine.base + 0.02
    assert "scrub" not in moves


def test_upside_plays_are_priced_even_when_their_average_is_low(cfg):
    snap = _league([1.0, 1.1, 1.0, 1.05, 0.95, 1.0])
    lead = snap.teams[1].roster[1]
    lead.team, lead.role, lead.ros_value = "SEA", "RB1", 18.0
    cuff = _fa("cuff", "RB", 4.0)
    cuff.role = "RB2"
    rookie = _fa("rook", "WR", 4.5)
    rookie.experience = 0
    snap.free_agents = [_fa(f"rb{i}", "RB", 9.0 - i * 0.2) for i in range(10)] + \
        [_fa(f"wr{i}", "WR", 9.0 - i * 0.2) for i in range(10)] + [cuff, rookie]
    engine = TitleEngine(snap, cfg, n_sims=500, candidates=8)
    ids = {p.player_id for p in engine.candidates}
    assert {"cuff", "rook"} <= ids
    assert "behind" in engine.upside["cuff"] and "rookie" in engine.upside["rook"]


def test_passing_on_a_breakout_lets_a_rival_have_him(cfg):
    snap = _league([1.0, 1.1, 1.0, 1.05, 0.95, 1.0])
    riser = _fa("riser", "RB", 11.0)
    riser.ros_sd = 3.0
    snap.free_agents = [riser, _fa("rep1", "RB", 5.0), _fa("rep2", "WR", 5.0),
                        _fa("rep3", "RB", 4.5), _fa("rep4", "WR", 4.5)]
    for i, t in enumerate(snap.teams):
        t.acquisitions, t.waiver_rank = 6, i + 1
    engine = TitleEngine(snap, cfg, n_sims=3000, candidates=8)
    drop = sorted(engine.me.roster, key=lambda p: p.ros_value)[0]
    pat = engine.stand_pat(riser, drop)
    claimant = engine._claimant(riser)
    assert (claimant >= 0).any() and not (claimant == engine.mine).any()
    # A rival landing him can only hurt you (same seasons otherwise).
    assert pat.mean() <= engine.base + 0.004
    moves = {m.add.player_id: m for m in engine.moves(5)}
    if "riser" in moves:
        m = moves["riser"]
        # Shown on the confirming simulation: its own seasons, its own baseline.
        assert m.p_free == engine.confirmation().base and m.rival_share > 0 and m.rival_name


def test_drops_the_simulation_cannot_separate_are_all_offered_with_their_odds(cfg):
    snap = _league([1.0, 1.1, 1.0, 1.05, 0.95, 1.0])
    me = snap.teams[0]
    # Two bench bodies below replacement: neither ever starts, so dropping
    # either is exactly as good for the title -- but one still has a name.
    for pid in ("no-name", "big-name"):
        me.roster.append(_fa(pid, "WR", 2.0))
    snap.free_agents = [_fa("star", "RB", 24.0), _fa("rep1", "RB", 6.0), _fa("rep2", "WR", 6.0),
                        _fa("rep3", "RB", 5.5), _fa("rep4", "WR", 5.5)]
    for t in snap.teams:
        t.acquisitions = 3
    engine = TitleEngine(snap, cfg, n_sims=1500, candidates=8)
    engine.market = {"no-name": 2.0, "big-name": 11.0}
    star = next(m for m in engine.moves(8) if m.add.player_id == "star")
    offered = [q.player_id for q, _p in star.drop_options]
    assert {"no-name", "big-name"} <= set(offered)
    assert star.drop.player_id == offered[0] and star.p_now == star.drop_options[0][1]   # best listed first
    assert any("toss-up" in r and "big-name (title" in r and "no-name (title" in r for r in star.reasons)
    assert drop_choice(star.drop, star.drop_options).startswith(f"{star.drop.name} ({star.p_now:.1%}) or ")


def test_a_clear_best_drop_is_not_offered_as_a_toss_up():
    import numpy as np

    rng = np.random.default_rng(0)
    base = (rng.random(4000) < 0.1).astype(float)
    better = np.maximum(base, (rng.random(4000) < 0.05).astype(float))   # wins everything base wins, and more
    a, b = _fa("a", "WR", 5.0), _fa("b", "WR", 5.0)
    assert [q.player_id for q, _p in toss_ups([(a, base), (b, better)])] == ["b"]
    assert drop_choice(b, toss_ups([(a, base), (b, better)])) == "b"


def test_drops_the_simulation_cannot_separate_go_cheapest_first():
    """Noise does not order a toss-up: a 2-point bench back is cut before a
    10-point receiver whose drop happened to price a hair higher."""
    import numpy as np

    rng = np.random.default_rng(3)
    won = (rng.random(4000) < 0.1).astype(float)
    noisy = won.copy()
    # Wins 30 seasons the other does not and loses 22 it does: a hair better, inside the noise.
    noisy[rng.choice(np.flatnonzero(won == 0), 30, replace=False)] = 1.0
    noisy[rng.choice(np.flatnonzero(won == 1), 22, replace=False)] = 0.0
    receiver, back = _fa("receiver", "WR", 9.9), _fa("back", "RB", 2.2)
    got = toss_ups([(receiver, noisy), (back, won)], market=lambda p: {"receiver": 11.5, "back": 2.0}[p.player_id])
    assert [q.player_id for q, _p in got] == ["back", "receiver"]


def test_upside_plays_that_fall_short_are_listed_with_their_value(cfg):
    snap = _league([1.0, 1.1, 1.0, 1.05, 0.95, 1.0])
    lead = snap.teams[1].roster[1]
    lead.team, lead.role, lead.ros_value = "SEA", "RB1", 18.0
    cuff = _fa("cuff", "RB", 3.0)
    cuff.role = "RB2"
    snap.free_agents = [_fa("star", "RB", 24.0), _fa("rep1", "RB", 6.0), _fa("rep2", "WR", 6.0),
                        _fa("rep3", "RB", 5.5), _fa("rep4", "WR", 5.5), cuff]
    engine = TitleEngine(snap, cfg, n_sims=1500, candidates=8)
    shown = {m.add.player_id for m in engine.moves(1)}
    passed = {p.player_id: (gain, why) for p, gain, why in engine.passed}
    assert "cuff" in engine.upside and "cuff" not in shown and "cuff" in passed
    assert "behind" in passed["cuff"][1]


def test_a_drop_below_standing_pat_is_never_offered_beside_the_best():
    import numpy as np

    rng = np.random.default_rng(1)
    pat = (rng.random(4000) < 0.12).astype(float)
    best = pat.copy()
    best[rng.choice(np.flatnonzero(pat == 0), 1, replace=False)] = 1.0      # a little better than standing pat
    worse = pat.copy()
    worse[rng.choice(np.flatnonzero(pat == 1), 1, replace=False)] = 0.0       # a little worse: inside the noise of the best
    a, b = _fa("best", "WR", 5.0), _fa("worse", "WR", 5.0)
    options = [(a, best), (b, worse)]
    assert {q.player_id for q, _p in toss_ups(options)} == {"best", "worse"}                   # without a floor: a toss-up
    got = toss_ups(options, floor=float(pat.mean()))
    assert [q.player_id for q, _p in got] == ["best"]                                           # with it: not an alternative


def _stash(pid: str, pos: str, ros: float) -> PlayerRow:
    p = _fa(pid, pos, ros)
    p.status, p.projection, p.games_missed = "INJURY_RESERVE", 0.0, 1
    return p


def _wire(snap, extra):
    snap.free_agents = [_fa("rep1", "RB", 6.0), _fa("rep2", "WR", 6.0), _fa("rep3", "RB", 5.5),
                        _fa("rep4", "WR", 5.5)] + extra
    for t in snap.teams:
        t.acquisitions = 3


def test_ir_slots_come_from_the_rules_else_the_fullest_roster():
    snap = _league([1.0, 1.0, 1.0, 1.0])
    assert ir_capacity(snap) == 0
    snap.teams[2].roster[-1].slot = "IR"
    assert ir_capacity(snap) == 1
    snap.rules["ir_slots"] = 2
    assert ir_capacity(snap) == 2


def test_an_injured_star_goes_into_an_open_ir_slot_without_a_drop_now(cfg):
    snap = _league([1.0, 1.1, 1.0, 1.05, 0.95, 1.0])
    snap.rules["ir_slots"] = 1
    _wire(snap, [_stash("hurt", "RB", 22.0)])
    engine = TitleEngine(snap, cfg, n_sims=3000, candidates=8)
    assert "hurt" in engine.stash and engine.ir_open == 1
    moves = {m.add.player_id: m for m in engine.moves(8)}
    m = moves["hurt"]
    assert m.how == "ir-open" and m.p_now > engine.base
    # Nobody goes now: the player named goes the week he is back.
    assert move_text(m).startswith("stash in your open IR slot; when he is back, drop ")
    assert any(r.startswith("IR stash") for r in m.reasons)


def test_no_ir_slots_no_stash(cfg):
    snap = _league([1.0, 1.1, 1.0, 1.05, 0.95, 1.0])
    _wire(snap, [_stash("hurt", "RB", 22.0)])
    engine = TitleEngine(snap, cfg, n_sims=300, candidates=8)
    assert engine.ir_slots == 0 and not engine.stash
    assert "hurt" not in {p.player_id for p in engine.candidates}


def test_a_full_ir_slot_is_offered_as_a_swap_for_its_occupant(cfg):
    snap = _league([1.0, 1.1, 1.0, 1.05, 0.95, 1.0])
    snap.rules["ir_slots"] = 1
    occ = _stash("dud", "WR", 2.0)
    occ.slot, occ.team = "IR", "SEA"
    snap.teams[0].roster.append(occ)
    _wire(snap, [_stash("hurt", "RB", 22.0)])
    engine = TitleEngine(snap, cfg, n_sims=3000, candidates=8)
    assert engine.ir_open == 0
    ways = {(y.player_id, how) for y, _w, how in engine._options(engine.snapshot.free_agents[-1],
                                                                engine.worth_mean())}
    assert ("dud", "ir-swap") in ways and not any(how == "ir-open" for _y, how in ways)


def test_move_text_says_how_he_joins_the_roster():
    a, b, c = (PlayerRow(player_id=x, name=x, position="RB", team="SEA", slot="BN") for x in "ABC")
    plain = TitleMove(add=a, drop=b, p_now=0.1, p_wait=0.0, p_base=0.1, priority_cost=0.0, verdict="claim")
    assert move_text(plain) == "drop B"
    swap = TitleMove(add=a, drop=b, p_now=0.1, p_wait=0.0, p_base=0.1, priority_cost=0.0, verdict="claim",
                     how="ir-swap", later=c)
    assert move_text(swap) == "stash in B's IR slot (drop B); when he is back, drop C"


def test_free_agent_defences_are_priced_for_their_playoff_weeks(cfg):
    snap = _league([1.0, 1.1, 1.0, 1.05, 0.95, 1.0])
    soft, hard = _fa("softD", "DST", 8.0), _fa("hardD", "DST", 8.0)
    soft.schedule = {w: 1.3 for w in range(11, 15)}             # playoff weeks 11-12 here
    hard.schedule = {w: 0.7 for w in range(11, 15)}
    others = [_fa(f"d{i}", "DST", 7.0) for i in range(4)]
    for d in others:
        d.schedule = {11: 1.0}
    _wire(snap, [soft, hard] + others)
    snap.week = 10                                              # late in this short season
    engine = TitleEngine(snap, cfg, n_sims=300, candidates=8)
    ids = [p.player_id for p in engine.playoff_units]
    assert "softD" in ids and "hardD" not in ids and len(ids) == 3


def test_playoff_units_wait_until_late_unless_the_playoffs_are_near_certain(cfg):
    snap = _league([1.0, 1.1, 1.0, 1.05, 0.95, 1.0])
    reg = int(snap.rules.get("regular_season_weeks") or 14)
    snap.week = reg - 5
    assert not TitleEngine._hold_units_now(snap, cfg, 0.6)
    assert TitleEngine._hold_units_now(snap, cfg, 0.97)
    snap.week = reg - 2
    assert TitleEngine._hold_units_now(snap, cfg, 0.6)


def test_the_moves_shown_are_judged_on_a_second_independent_simulation(cfg):
    """Picking the best of many noisy estimates picks the luckiest; the
    shortlist is priced again on fresh seasons, and that is what is shown."""
    snap = _league([1.0, 1.1, 1.0, 1.05, 0.95, 1.0])
    snap.free_agents = [_fa("star", "RB", 24.0), _fa("rep1", "RB", 6.0), _fa("rep2", "WR", 6.0),
                        _fa("rep3", "RB", 5.5), _fa("rep4", "WR", 5.5)]
    for t in snap.teams:
        t.acquisitions = 3
    engine = TitleEngine(snap, cfg, n_sims=1500, candidates=8)
    star = next(m for m in engine.moves(5) if m.add.player_id == "star")
    check = engine.confirmation()
    assert check._seed != engine._seed and not check.confirm
    assert star.p_now == pytest.approx(check.value_now(star.add, star.drop))
    assert any("second, independent simulation" in r for r in star.reasons)
    # A reused simulation (another team's view) is not confirmed again.
    assert not TitleEngine(snap, cfg, model=engine.model).confirm


def test_a_free_agent_is_an_instant_add_not_a_contested_claim(cfg):
    snap = _league([1.0, 1.1, 1.0, 1.05, 0.95, 1.0])
    star = _fa("star", "RB", 24.0)
    snap.free_agents = [star, _fa("rep1", "RB", 6.0), _fa("rep2", "WR", 6.0)]
    for t in snap.teams:
        t.acquisitions = 6
    engine = TitleEngine(snap, cfg, n_sims=300, candidates=8)
    star.on_waivers, star.percent_owned = True, 90.0
    assert engine.claim_odds(star)[0] > 0.5            # widely rostered, on waivers: he draws claims
    star.on_waivers = False
    assert engine.claim_odds(star) == (0.0, 0.0)       # free agent: yours the moment you add him


def test_the_chance_a_rival_adds_him_is_this_leagues_measured_rate(cfg, monkeypatch):
    """Kendre Miller (45% rostered on Yahoo) read 98% from the old guess --
    he would start for most rivals -- while he sat on the wire for days."""
    from streamer.roster import title_moves

    snap = _league([1.0, 1.1, 1.0, 1.05, 0.95, 1.0])
    miller = _fa("miller", "RB", 14.0)
    miller.percent_owned = 45.0
    snap.free_agents = [miller, _fa("rep1", "RB", 6.0), _fa("rep2", "WR", 6.0)]
    for t in snap.teams:
        t.acquisitions = 6
    engine = TitleEngine(snap, cfg, n_sims=300, candidates=8)
    monkeypatch.setattr(title_moves, "pickup_fit", lambda _p: {"intercept": -2.363, "slope": 2.491})
    anyone, ahead = engine.claim_odds(miller)
    assert anyone == pytest.approx(1 / (1 + math.exp(2.363 - 2.491 * 0.45)))       # about 22%
    assert 0.0 <= ahead <= anyone
    monkeypatch.setattr(title_moves, "pickup_fit", lambda _p: None)
    assert engine.claim_odds(miller)[0] > anyone                                     # the old guess, as a fallback



def test_the_shown_order_follows_the_second_simulation_not_the_first(cfg, monkeypatch):
    """The choice is made on the first simulation; the list is then ordered by
    the fresh seasons' verdict and edge, so a move the second run rates higher
    is not shown below one it rates lower."""
    from types import SimpleNamespace as NS

    snap = _league([1.0, 1.1, 1.0, 1.05, 0.95, 1.0])
    snap.free_agents = [_fa("star", "RB", 24.0), _fa("rep1", "RB", 6.0), _fa("rep2", "WR", 6.0),
                        _fa("rep3", "RB", 5.5), _fa("rep4", "WR", 5.5)]
    for t in snap.teams:
        t.acquisitions = 3
    engine = TitleEngine(snap, cfg, n_sims=1500, candidates=8)
    drop = snap.teams[0].roster[0]
    weak = NS(add=_fa("weak", "WR", 6.0), drop=drop, verdict="lean", net=0.002, gain_now=0.002, how="", later=None,
              p_now=0.1, p_wait=0.1, p_base=0.1, drop_options=[], reasons=[], block_value=0.0, rival_name="",
              rival_share=0.0, priority_cost=0.0, noise=0.001, po_base=0.0, po_now=0.0)
    strong = NS(add=_fa("strong", "RB", 6.0), drop=drop, verdict="claim", net=0.02, gain_now=0.02, how="", later=None,
                p_now=0.1, p_wait=0.1, p_base=0.1, drop_options=[], reasons=[], block_value=0.0, rival_name="",
                rival_share=0.0, priority_cost=0.0, noise=0.001, po_base=0.0, po_now=0.0)
    # The second run hands back the lean move first; the list must still show the claim first.
    monkeypatch.setattr(engine, "_confirmed", lambda ms: [weak, strong])
    shown = engine.moves(5)
    assert [m.add.player_id for m in shown] == ["strong", "weak"]


def test_upside_classes_take_their_best_at_each_position_so_a_backup_quarterback_cannot_take_them_all(cfg):
    snap = _league([1.0, 1.1, 1.0, 1.05, 0.95, 1.0])
    pool = []
    for i in range(5):                                           # five rookie quarterbacks, all rated above every other rookie
        q = _fa(f"qb{i}", "QB", 20.0 - i)
        q.experience = 0
        pool.append(q)
    for i, pos in enumerate(("RB", "RB", "RB", "WR", "WR", "WR", "TE", "TE", "TE")):
        r = _fa(f"{pos.lower()}{i}", pos, 8.0 - i * 0.1)
        r.experience = 0
        pool.append(r)
    snap.free_agents = pool
    got = TitleEngine._upside_candidates(snap, pool)
    by_pos = {}
    for pid, why in got.items():
        if why.startswith("rookie"):
            by_pos.setdefault(pid[:2].upper(), []).append(pid)
    assert {k: len(v) for k, v in by_pos.items()} == {"QB": 1, "RB": 2, "WR": 2, "TE": 2}
    assert "rb0" in got and "wr3" in got and "te6" in got          # each position's best rookie


def _eliminated():
    """Week 9 of a 10-week season, four playoff spots: you are 0-8, everyone else 6-2."""
    snap = _league([1.0, 1.1, 1.0, 1.05, 0.95, 1.0])
    snap.week = 9
    for i, t in enumerate(snap.teams):
        t.wins, t.losses = (0, 8) if i == 0 else (6, 2)
    snap.free_agents = [_fa("star", "RB", 24.0), _fa("rep1", "RB", 6.0), _fa("rep2", "WR", 6.0),
                        _fa("rep3", "RB", 5.5), _fa("rep4", "WR", 5.5)]
    for t in snap.teams:
        t.acquisitions = 3
    return snap


def test_an_eliminated_team_prices_moves_on_its_remaining_games(cfg):
    engine = TitleEngine(_eliminated(), cfg, n_sims=1500, candidates=8)
    assert engine.base_playoffs == 0.0 and engine.objective == "wins"
    assert engine._games_left == 2 and 0.0 < engine.base < 1.0          # share of the two games left won
    assert set(np.unique(engine.base_won)) <= {0.0, 0.25, 0.5, 0.75, 1.0}
    moves = {m.add.player_id: m for m in engine.moves(8)}
    assert "star" in moves and moves["star"].p_now > engine.base + 0.02  # a star still wins games


def test_a_team_still_alive_keeps_title_odds(cfg):
    snap = _league([1.0, 1.1, 1.0, 1.05, 0.95, 1.0])
    snap.free_agents = [_fa("rep1", "RB", 6.0), _fa("rep2", "WR", 6.0)]
    assert TitleEngine(snap, cfg, n_sims=300, candidates=8).objective == "title"


def test_the_page_says_spoiler_mode_and_rewords_title_odds():
    from streamer.roster.page import spoiler

    out = {"waivers": "<p>No free agent raises your title odds enough.</p>", "roster": "<th>Title</th>"}
    spoiler(out)
    assert "Spoiler mode" in out["waivers"] and "your win chance over your games left" in out["waivers"]
    assert "title odds" not in out["waivers"] and out["roster"] == "<th>Wins</th>"


def test_spoiler_mode_does_not_make_a_starter_on_bye_free_to_drop(cfg, monkeypatch):
    # Week 9 of 10: your best running back's team is on bye this week, but he plays week 10.
    monkeypatch.setattr(season_mod, "nfl_byes", lambda *a, **k: {"BYE": {9}})
    snap = _eliminated()
    star = next(p for p in snap.teams[0].roster if p.player_id == "0-RB0")
    star.team = "BYE"
    engine = TitleEngine(snap, cfg, n_sims=1500, candidates=8)
    roster = [p.player_id for p in snap.teams[0].roster]
    without = engine._won([i for i in roster if i != star.player_id] + ["rep1"]).mean()
    assert without < engine.base - 0.02                                 # he still counts for week 10


def test_spoiler_mode_counts_a_defence_for_this_week_only(cfg):
    snap = _eliminated()
    snap.slots = {**snap.slots, "DST": 1}
    d = _fa("dst", "DST", 9.0)
    d.eligible_slots = ["DST"]
    snap.free_agents.append(d)
    engine = TitleEngine(snap, cfg, n_sims=500, candidates=8)
    roster = [p.player_id for p in snap.teams[0].roster]
    later = [k for k, w in enumerate(engine.model.weeks) if w > snap.week]
    assert later
    a, b = engine._my_scores(roster), engine._my_scores(roster + ["dst"])
    assert np.allclose(a[:, later], b[:, later])                       # streamed after this week


def test_rivals_chase_a_breakout_back_far_more_than_a_quarterback():
    from streamer.roster.title_moves import CLAIM_INTEREST_BY_POS, league_activity

    snap = _league([1.0, 1.1, 1.0, 1.05, 0.95, 1.0])
    for t in snap.teams:
        t.acquisitions = 10
    rb, qb = league_activity(snap, "RB"), league_activity(snap, "QB")
    assert rb == pytest.approx(0.9 * CLAIM_INTEREST_BY_POS["RB"]) and qb < rb / 5
    teams = len(snap.teams)
    assert 1 - (1 - qb) ** (teams - 1) < 0.1                            # a quarterback's breakout is rarely claimed


def test_playoff_units_are_ranked_by_what_each_week_is_worth():
    """A defence good only in the week that counts beats a flat average."""
    early, late, flat = _fa("early", "DST", 8.0), _fa("late", "DST", 8.0), _fa("flat", "DST", 8.0)
    early.schedule = {11: 1.5, 12: 0.8}
    late.schedule = {11: 0.8, 12: 1.4}
    flat.schedule = {11: 1.12, 12: 1.12}
    weeks = [11, 12]
    assert TitleEngine._late(early, weeks) > TitleEngine._late(late, weeks)
    bye = {11: 0.0, 12: 0.02}                           # a bye: week 11 counts for nothing
    assert TitleEngine._late(late, weeks, bye) > TitleEngine._late(flat, weeks, bye) > TitleEngine._late(early, weeks, bye)
    assert TitleEngine._late(early, weeks, {11: -0.01, 12: -0.01}) == TitleEngine._late(early, weeks)
    others = [_fa(f"d{i}", "DST", 6.0) for i in range(4)]
    for d in others:
        d.schedule = {11: 1.0, 12: 1.0}
    kept = [p.player_id for p in TitleEngine._rank_units([early, late, flat] + others, weeks, bye)]
    assert kept[:2] == ["late", "flat"] and "early" in kept      # early is the best in week 11, still shown


def test_this_weeks_units_are_priced_on_this_weeks_projection():
    """In the title week the streaming table's first kicker is among the moves'."""
    snap = _league([1.0, 1.1, 1.0, 1.05, 0.95, 1.0])
    ks = [_fa(f"k{i}", "K", 9.0 - 0.1 * i) for i in range(5)]
    for i, k in enumerate(ks):
        k.projection, k.schedule = 8.0 + 0.3 * i, {16: 1.0, 17: 1.0}
    _wire(snap, ks)
    snap.rules = {**(snap.rules or {}), "regular_season_weeks": 14, "playoff_teams": 8}
    snap.week = 17
    got = [p.player_id for p in TitleEngine._playoff_units(snap) if p.position == "K"]
    assert got == ["k4", "k3"]
    assert [p.player_id for p in TitleEngine._rank_units(ks, [17], {17: 1.0}, 17)] == ["k4", "k3"]
    # A later week still goes by season value and schedule.
    snap.week = 16
    assert "k0" in [p.player_id for p in TitleEngine._playoff_units(snap)]


def test_unit_table_lists_yours_first_and_marks_each_weeks_best(cfg):
    snap = _league([1.0, 1.1, 1.0, 1.05, 0.95, 1.0])
    a, b = _fa("aD", "DST", 8.0), _fa("bD", "DST", 8.0)
    a.schedule, b.schedule = {11: 1.3, 12: 0.7}, {11: 0.7, 12: 1.3}
    _wire(snap, [a, b])
    snap.week = 10
    engine = TitleEngine(snap, cfg, n_sims=300, candidates=8)
    t = engine.unit_table(snap)
    rows = {r["name"]: r for r in t["rows"] if r["pos"] == "DST"}
    assert rows["aD"]["best"] == [11] and rows["bD"]["best"] == [12]
    assert t["weeks"] == [11, 12]
    from streamer.roster.page import _unit_table

    class R:
        unit_table = t

    html = _unit_table(R())
    assert "Playoff weeks" in html and "<b>10.4</b>" in html


def test_unit_table_drops_a_week_you_do_not_play_and_bolds_yours_when_best(cfg):
    snap = _league([1.0, 1.1, 1.0, 1.05, 0.95, 1.0])
    a, b = _fa("aD", "DST", 8.0), _fa("bD", "DST", 8.0)
    a.schedule, b.schedule = {11: 1.3, 12: 0.7}, {11: 0.7, 12: 1.3}
    _wire(snap, [a, b])
    snap.week = 10
    engine = TitleEngine(snap, cfg, n_sims=300, candidates=8)
    mine = _fa("myD", "DST", 9.0)
    mine.schedule = {11: 1.0, 12: 1.3}                 # 11.7 in week 12, above bD's 10.4
    snap.my_team.roster.append(mine)
    engine.week_weights = {11: 0.0, 12: 0.02}           # a bye in week 11
    t = engine.unit_table(snap)
    assert t["weeks"] == [12]
    rows = {r["name"]: r for r in t["rows"] if r["pos"] == "DST"}
    assert rows["myD"]["mine"] and rows["myD"]["best"] == [12] and rows["bD"]["best"] == []
    snap.week = 13                                      # every playoff week behind you
    assert engine.unit_table(snap) is None


def test_unit_table_prices_this_week_at_the_weeks_own_projection(cfg):
    snap = _league([1.0, 1.1, 1.0, 1.05, 0.95, 1.0])
    a, b = _fa("aD", "DST", 8.0), _fa("bD", "DST", 8.0)
    a.schedule, b.schedule = {11: 1.3, 12: 1.0}, {11: 1.0, 12: 1.0}
    a.projection, b.projection = 6.0, 12.0              # this week's lines say otherwise
    _wire(snap, [a, b])
    snap.week = 11
    engine = TitleEngine(snap, cfg, n_sims=300, candidates=8)
    engine.week_weights = {11: 0.02, 12: 0.02}
    rows = {r["name"]: r for r in engine.unit_table(snap)["rows"]}
    assert rows["aD"]["levels"] == [6.0, 8.0] and rows["bD"]["levels"] == [12.0, 8.0]
    assert rows["bD"]["best"] == [11]


def test_rivals_out_of_the_playoffs_all_but_stop_claiming_in_the_playoff_weeks(cfg):
    """Teams that miss the playoffs make 0.21 pickups a week in the playoff
    weeks against 0.85 for teams still playing (1,865 Sleeper leagues)."""
    snap = _league([1.0, 1.4, 1.3, 1.2, 0.5, 0.4])      # teams 4 and 5 all but out
    snap.week = 9
    engine = TitleEngine(snap, cfg, n_sims=400, candidates=4)
    w = engine.model.weeks
    in_playoffs = engine._rate_scale(w.index(10)).mean(axis=0)   # claims for week 11
    early = engine._live["early"].mean(axis=1)              # what they would claim in September
    assert in_playoffs[5] < 0.25 * in_playoffs[1]
    assert in_playoffs[1] < early[1]
    assert early[5] == pytest.approx(early[1], rel=0.2)
    rb = _fa("rb", "RB", 9.0)
    _wire(snap, [rb])
    engine = TitleEngine(snap, cfg, n_sims=400, candidates=4)
    late = engine._claimant(rb, np.full(engine.model.n, w.index(10)))
    first = engine._claimant(rb, np.zeros(engine.model.n, int))
    assert (late >= 0).mean() < (first >= 0).mean()
    assert np.isin(late[late >= 0], [4, 5]).mean() < np.isin(first[first >= 0], [4, 5]).mean()


def _blocking_league(stud_values, week=None):
    from streamer.league.model import Matchup

    snap = _league([1.0, 1.0, 1.0, 1.0, 1.0, 1.0])
    if week is not None:
        snap.week = week
    week = int(snap.week)
    opp = next(b if a == "0" else a for w, a, b in snap.rules["schedule"] if w == week and "0" in (a, b))
    snap.matchup = Matchup(week=week, my_team_id="0", opponent_team_id=opp)
    if week > 3:
        # You, your opponent and one more level for the last two playoff
        # spots: this game decides which of you is out.
        played = week - 1                                # as the platform counts games
        others = iter([played - 1, played - 3, played // 2 + 1, 1])
        for t in snap.teams:
            t.wins = played // 2 + 1 if t.team_id in ("0", opp) else next(others)
            t.losses = played - t.wins
            t.points_for = 100.0 * t.wins
    studs = [_fa(f"stud{i}", "TE", v) for i, v in enumerate(stud_values)]
    # Ordinary tight ends too: the wire level is a free agent's second best,
    # so a lone stud would be every team's weekly stream.
    _wire(snap, studs + [_fa(f"te{i}", "TE", 5.0) for i in range(3)])
    for t in snap.teams:
        t.waiver_rank = 1 if t.team_id == "0" else 2
    return snap, opp


def test_a_free_agent_who_would_swing_your_opponents_week_is_worth_blocking(cfg):
    snap, opp = _blocking_league([60.0], week=10)          # the last regular-season week
    engine = TitleEngine(snap, cfg, n_sims=6000, candidates=4, confirm=False)
    blocks = engine.blocks()
    stud = next(b for b in blocks if b.add.player_id == "stud0")
    r = stud.rivals[0]
    assert r.why == "your opponent" and r.win_with > r.win_without + 0.1
    assert stud.value > 0.0 and 0.0 < r.p_adds <= 1.0
    assert any(s["player"] is not None and s["player"].player_id == "stud0" for s in engine.block_screen)


def test_no_block_when_his_next_best_pickup_is_as_good(cfg):
    snap, opp = _blocking_league([60.0, 60.0], week=10)
    engine = TitleEngine(snap, cfg, n_sims=6000, candidates=4, confirm=False)
    blocks = engine.blocks()
    rows = [s for s in engine.block_screen if s.get("player") is not None and s["team"] == f"Team {opp}"]
    assert len(rows) == 2
    assert max(abs(s["marginal"]) for s in rows) < 0.01
    assert not any(r.team == f"Team {opp}" for b in blocks for r in b.rivals)


def test_a_waiver_claim_ahead_of_yours_blocks_nothing(cfg):
    snap, opp = _blocking_league([60.0], week=10)
    for t in snap.teams:
        t.waiver_rank = 1 if t.team_id == opp else 5
    next(p for p in snap.free_agents if p.player_id == "stud0").on_waivers = True
    engine = TitleEngine(snap, cfg, n_sims=2000, candidates=4, confirm=False)
    blocks = engine.blocks()
    assert not any(r.team == f"Team {opp}" for b in blocks for r in b.rivals)
    assert any(s.get("ahead") and s["player"].player_id == "stud0" for s in engine.block_screen
               if s["team"] == f"Team {opp}")


def test_blocks_card_says_what_was_checked_when_nothing_passes():
    from streamer.roster.page import _blocks

    class R:
        objective = "title"
        blocks = []
        block_screen = [{"team": "Dak", "why": "your title odds are 27.6% if he loses", "player": _fa("sea", "DST", 7.0),
                         "cost": 0.003, "marginal": 0.0003, "p_adds": 0.4, "ahead": False},
                        {"team": "Near", "why": "x", "player": None}]

    html = _blocks(R())
    assert "none worth a roster spot" in html and "Dak" in html and "no free agent lifts" in html


def test_a_quarterback_add_that_would_be_a_third_replaces_a_quarterback():
    """The drop is chosen under the sanity check's own rule, so a move it
    would hold back is never the one priced (Richardson for Ty Johnson)."""
    from streamer.roster.sanity import move_problems
    from streamer.roster.title_moves import drop_candidates, drop_limits

    snap = _league([1.0, 1.0, 1.0, 1.0])
    me = snap.my_team
    me.roster.append(_fa("qb2", "QB", 15.0))                  # two active quarterbacks, one QB slot
    add = _fa("newqb", "QB", 17.0)
    worth = {p.player_id: (0.0 if p.position == "RB" else 1.0) for p in me.roster}   # a back is cheapest
    free = drop_candidates(me.roster, add, 3, worth)
    assert free[0].position == "RB"
    assert move_problems(snap, add, free[0]) == ["third quarterback"]
    capped = drop_candidates(me.roster, add, 3, worth, drop_limits(snap))
    assert capped and all(p.position == "QB" for p in capped)
    assert all(move_problems(snap, add, p) == [] for p in capped)
    assert drop_candidates(me.roster, _fa("rb9", "RB", 9.0), 3, worth, drop_limits(snap))[0].position == "RB"


def test_quarterbacks_by_playoff_week_exclude_the_injured_and_mark_each_weeks_best(cfg):
    from streamer.roster.page import _unit_table

    snap = _league([1.0, 1.1, 1.0, 1.05, 0.95, 1.0])
    a, b, out = _fa("aQ", "QB", 15.0), _fa("bQ", "QB", 15.0), _fa("outQ", "QB", 30.0)
    a.schedule, b.schedule, out.schedule = {11: 1.2, 12: 0.8}, {11: 0.8, 12: 1.2}, {11: 1.5, 12: 1.5}
    out.status = "IR"
    _wire(snap, [a, b, out])
    snap.week = 10
    engine = TitleEngine(snap, cfg, n_sims=300, candidates=8)
    assert engine.playoff_weeks_ahead(snap)
    t = engine.unit_table(snap, per=4, positions=("QB",))
    rows = {r["name"]: r for r in t["rows"]}
    assert "outQ" not in rows and rows["aQ"]["best"] == [11] and rows["bQ"]["best"] == [12]
    assert {r["pos"] for r in t["rows"]} == {"QB"}

    class R:
        qb_table = t

    html = _unit_table(R(), "qb_table", (("QB", "Quarterbacks"),), "Playoff weeks: quarterbacks", "a stream")
    assert "Playoff weeks: quarterbacks" in html and "<th class='unit'>Player</th>" in html and "<b>18.0</b>" in html


def test_a_dropped_player_goes_to_a_rival_at_the_fitted_rate(cfg):
    import copy

    from streamer.roster.title_moves import drop_claim_fit

    snap = _league([1.0, 1.1, 1.0, 1.05, 0.95, 1.0])
    _wire(snap, [])
    snap.week = 4
    c = copy.deepcopy(cfg)
    c.raw.setdefault("roster", {})["drop_claims"] = {"RB": [0.0, 4.0], "DEF": [2.0, 0.0]}
    assert drop_claim_fit(c, "DST") == (2.0, 0.0) and drop_claim_fit(c, "TE") is None
    engine = TitleEngine(snap, c, n_sims=4000, candidates=4, confirm=False)
    rb = copy.copy(next(p for p in snap.my_team.roster if p.position == "RB"))
    rb.percent_owned = 50.0                                     # 1 / (1 + e^-2): 88%
    rb.status = "OUT"                                           # the curve alone: no rival's need on top
    who = engine._drop_claimant(rb)
    assert (who >= 0).mean() == pytest.approx(0.88, abs=0.04)
    assert engine.mine not in set(who[who >= 0])
    rb2 = copy.copy(rb)
    rb2.player_id, rb2.percent_owned = "rb-unowned", 0.0         # 50%
    assert (engine._drop_claimant(rb2) >= 0).mean() == pytest.approx(0.5, abs=0.04)


def test_a_defence_better_than_the_streamed_wire_can_go_to_a_rival(cfg):
    snap = _league([1.0, 1.1, 1.0, 1.05, 0.95, 1.0])
    mine = _fa("eliteD", "DST", 14.0)
    mine.slot = "DST"
    snap.my_team.roster.append(mine)
    _wire(snap, [_fa(f"wireD{i}", "DST", 6.0) for i in range(3)])
    snap.slots["DST"] = 1
    snap.week = 4
    engine = TitleEngine(snap, cfg, n_sims=2000, candidates=4, confirm=False)
    assert engine._dropped_to_rival(mine, [])                  # 14 against a streamed 6 x 1.14
    weak = _fa("weakD", "DST", 5.0)
    assert not engine._dropped_to_rival(weak, [])


def test_dropping_a_healthy_star_is_not_dropping_a_backup(cfg):
    """A healthy player who would clearly start for rivals is claimed by one
    of them; a backup is taken only at the measured rate."""
    import copy

    snap = _league([1.0, 1.1, 1.0, 1.05, 0.95, 1.0])
    _wire(snap, [])
    snap.week = 4
    for t in snap.teams:
        t.acquisitions = 3
    star, backup = _fa("allen", "QB", 30.0), _fa("rattler", "QB", 10.0)
    star.percent_owned, backup.percent_owned = 99.0, 5.0
    engine = TitleEngine(snap, cfg, n_sims=4000, candidates=4, confirm=False)
    took_star = (engine._drop_claimant(star) >= 0).mean()
    took_backup = (engine._drop_claimant(backup) >= 0).mean()
    assert took_star > 0.9 and took_backup < 0.25
    hurt = copy.copy(star)
    hurt.player_id, hurt.status = "allen-ir", "IR"
    assert (engine._drop_claimant(hurt) >= 0).mean() < 0.5


def _sunday_afternoon(cfg):
    """My starting defence plays late; my bench defence's game is over."""
    snap = _league([1.0, 1.0, 1.0, 1.0, 1.0, 1.0])
    snap.slots["DST"] = 1
    me = snap.my_team
    start_d = _fa("myD", "DST", 10.0)
    start_d.slot, start_d.eligible_slots = "DST", ["DST"]
    bench_d = _fa("benchD", "DST", 7.0)
    bench_d.slot, bench_d.eligible_slots = "BN", ["DST"]
    bench_d.locked, bench_d.actual_points = True, 9.0
    me.roster += [start_d, bench_d]
    wire_d = [_fa(f"wireD{i}", "DST", 6.0) for i in range(3)]
    for d in wire_d:
        d.eligible_slots = ["DST"]
    for t in snap.teams[1:]:
        d = _fa(f"D{t.team_id}", "DST", 7.0)
        d.slot, d.eligible_slots = "DST", ["DST"]
        t.roster.append(d)
    _wire(snap, [_fa("addRB", "RB", 7.0)] + wire_d)
    return snap


def test_a_slot_emptied_mid_week_stays_empty_this_week(cfg):
    snap = _sunday_afternoon(cfg)
    engine = TitleEngine(snap, cfg, n_sims=3000, candidates=4, confirm=False)
    m, me = engine.model, snap.my_team
    ids = [p.player_id for p in me.roster if p.player_id != "myD"]
    k = m.lag
    no_wire = m.team_scores(ids, owner=me.team_id, no_wire_now=True)
    wire = m.team_scores(ids, owner=me.team_id)
    full = m.team_scores([p.player_id for p in me.roster], owner=me.team_id, no_wire_now=True)
    # This week: the bench defence's game is over and no free agent is free, so the slot scores nothing.
    assert wire[:, k].mean() > no_wire[:, k].mean() + 3
    assert full[:, k].mean() > no_wire[:, k].mean() + 5
    # Later weeks are streamed as before.
    assert np.allclose(no_wire[:, k + 1:], wire[:, k + 1:])


def test_dropping_a_starter_who_has_not_played_costs_his_week(cfg):
    snap = _sunday_afternoon(cfg)
    engine = TitleEngine(snap, cfg, n_sims=3000, candidates=4, confirm=False)
    add = next(p for p in snap.free_agents if p.player_id == "addRB")
    my_d = next(p for p in snap.my_team.roster if p.player_id == "myD")
    bench_back = min((p for p in snap.my_team.roster if p.position == "RB"), key=lambda p: p.ros_value)
    assert engine.value_now(add, my_d) < engine.value_now(add, bench_back)
    assert engine.value_now(add, my_d) < engine.base


def test_passing_costs_nothing_in_seasons_no_rival_lands_him(cfg):
    snap = _sunday_afternoon(cfg)
    for t in snap.teams[1:]:                       # each rival's bench back has already had a big day
        back = min((p for p in t.roster if p.position == "RB"), key=lambda p: p.ros_value)
        back.slot, back.locked, back.actual_points = "BN", True, 45.0
    engine = TitleEngine(snap, cfg, n_sims=2000, candidates=4, confirm=False)
    add = next(p for p in snap.free_agents if p.player_id == "addRB")
    drop = min((p for p in snap.my_team.roster if p.position == "RB"), key=lambda p: p.ros_value)
    k = engine._breakout_week(add, drop)
    lands = (k <= len(engine.model.weeks)) & (engine._claimant(add, k) >= 0)
    assert lands.any() and not lands.all()
    assert np.array_equal(engine.stand_pat(add, drop)[~lands], engine.base_won[~lands])


def test_a_signing_needs_a_point_of_title_odds_to_be_a_claim():
    """Joe Mixon on Seattle's practice squad was a "claim now" at +0.3."""
    from streamer.roster.title_moves import MIN_GAIN, SIGNING_MIN_GAIN, claim_bar

    vet = _fa("vet", "RB", 12.0)
    assert claim_bar(vet, 0.0005) == MIN_GAIN
    vet.signing_odds = 0.16
    assert claim_bar(vet, 0.0005) == SIGNING_MIN_GAIN
    assert claim_bar(vet, 0.02) == 0.04                     # the noise bar still rules when larger


def test_a_tie_between_two_defences_goes_by_the_odds_not_the_season_value():
    from streamer.roster.title_moves import toss_ups

    rng = np.random.default_rng(1)
    base = (rng.random(4000) < 0.22).astype(float)
    better = base.copy()
    better[np.flatnonzero(base == 0)[:6]] = 1.0            # a hair ahead, inside the noise
    better[np.flatnonzero(base == 1)[:3]] = 0.0
    bucs, chiefs = _fa("bucs", "DST", 7.1), _fa("chiefs", "DST", 7.0)
    got = toss_ups([(chiefs, base), (bucs, better)], lambda q: q.ros_value)
    assert [q.player_id for q, _v in got] == ["bucs", "chiefs"]
    a, b = _fa("a", "WR", 7.1), _fa("b", "WR", 7.0)
    assert [q.player_id for q, _v in toss_ups([(b, base), (a, better)], lambda q: q.ros_value)] == ["b", "a"]

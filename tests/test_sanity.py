"""Sanity checks hold back the recommendations that cannot be right."""

from __future__ import annotations

from types import SimpleNamespace

import pandas as pd

from streamer.league.model import PlayerRow, TeamRow
from streamer.roster import sanity
from streamer.roster.title_moves import TitleMove


def _p(pid, pos="RB", ros=8.0, status="", slot="BE", bye=False):
    return PlayerRow(player_id=pid, name=f"P{pid}", position=pos, team="KC", status=status, slot=slot,
                     ros_value=ros, on_bye=bye)


def _snap(roster, others=()):
    mine = TeamRow(team_id="0", name="Me", roster=roster, is_mine=True)
    rival = TeamRow(team_id="1", name="Them", roster=list(others), is_mine=False)
    return SimpleNamespace(season=2026, week=13, slots={"QB": 1, "RB": 2, "WR": 2, "TE": 1, "FLEX": 1},
                           my_team=mine, teams=[mine, rival])


def _move(add, drop, options=()):
    return TitleMove(add=add, drop=drop, p_now=0.2, p_wait=0.1, p_base=0.1, priority_cost=0.0, verdict="claim",
                     drop_options=list(options))


def test_a_better_player_is_not_dropped_for_a_worse_one():
    star, scrub, new = _p("1", ros=15.8, bye=True), _p("2", ros=5.0), _p("3", ros=6.9)
    snap = _snap([star, scrub])
    assert any("dropped a better player" in w for w in sanity.move_problems(snap, new, star))
    assert sanity.move_problems(snap, new, scrub) == []


def test_a_drop_option_that_breaks_a_rule_comes_off_the_card_and_the_move_stays():
    star, scrub, other, new = _p("1", ros=15.8), _p("2", ros=5.0), _p("4", ros=5.5), _p("3", ros=6.9)
    snap = _snap([star, scrub, other])
    m = _move(new, scrub, [(scrub, 0.2), (star, 0.2), (other, 0.19)])
    rep = SimpleNamespace(title_moves=[m], pickups=[], plans=[], optimisation=None)
    held = sanity.apply(snap, rep)
    assert [q.player_id for q, _v in m.drop_options] == ["2", "4"]
    assert rep.title_moves == [m] and [h["kind"] for h in held] == ["move (drop option)"]


def test_a_third_quarterback_is_held_back():
    qbs = [_p("1", "QB", 18), _p("2", "QB", 12), _p("3", "RB", 4)]
    snap = _snap(qbs)
    new = _p("9", "QB", 11)
    rep = SimpleNamespace(title_moves=[_move(new, qbs[2])], pickups=[], plans=[], optimisation=None)
    held = sanity.apply(snap, rep)
    assert rep.title_moves == [] and held[0]["rule"] == "third quarterback"
    assert sanity.move_problems(snap, new, qbs[1]) == []                 # a swap of backups is fine


def test_a_season_ending_add_is_held_back_unless_it_is_an_ir_stash():
    out, bench = _p("9", ros=12, status="OUT_FOR_SEASON"), _p("2", ros=5)
    snap = _snap([bench])
    from streamer.league.model import LONG_TERM_OUT_STATUSES
    out.status = next(iter(LONG_TERM_OUT_STATUSES))
    assert sanity.move_problems(snap, out, bench) == ["add is out for the season"]
    assert sanity.move_problems(snap, out, bench, how="ir-open") == []


def test_an_add_who_is_already_owned_or_a_drop_you_do_not_have_cannot_be_made():
    mine, theirs = _p("1"), _p("2")
    snap = _snap([mine], [theirs])
    assert sanity.move_problems(snap, theirs, mine) == ["add is not a free agent"]
    assert sanity.move_problems(snap, _p("3"), _p("7")) == ["drop is not yours"]


def test_a_pickup_starting_a_player_on_bye_is_held_back_and_logged(tmp_cfg):
    snap = _snap([_p("2")])
    o = SimpleNamespace(player=_p("5", bye=True), drop=None, cover=None)
    rep = SimpleNamespace(title_moves=[], pickups=[o], plans=[], optimisation=None)
    held = sanity.apply(snap, rep)
    assert rep.pickups == [] and held[0]["rule"] == "add is out"
    assert sanity.record(tmp_cfg, snap, held) == 1
    assert len(pd.read_parquet(sanity.path(tmp_cfg))) == 1
    assert "held back" in sanity.note(held)

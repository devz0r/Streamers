"""The "Would he start?" answers: the lineup's own simulation, for every free agent."""

from __future__ import annotations

import json
from types import SimpleNamespace as NS

from fixtures_league import _player, snapshot
from streamer.roster import page, would_start
from streamer.roster.matchup import build_report


def _report(cfg, *free, every=True):
    snap = snapshot(week=3)
    snap.free_agents = list(free)
    report = build_report(snap, cfg, every=every)
    report.would_start = would_start.build(report)
    return report


def test_the_answer_names_the_starter_the_drop_and_the_change(cfg):
    report = _report(cfg, _player(401, "WR", 19.0, 7.0, "SEA", slot="FA"), _player(402, "WR", 2.0, 2.0, "ATL", slot="FA"))
    (o,) = report.pickups
    yes, no = report.would_start["401"], report.would_start["402"]
    assert yes["v"] == "yes" and " over " in yes["t"] and f"{o.gain * 100:+.1f}" in yes["t"]
    assert o.drop is None or f"drop {o.drop.name}" in yes["t"]
    assert no["v"] == "no" and "your lineup stays as it is" in no["t"] and "anyway changes P(win) by -" in no["t"]


def test_every_yes_is_on_the_streamers_tab_and_the_other_way_round(cfg):
    free = [_player(410 + i, pos, proj, sd, "SEA", slot="FA")
            for i, (pos, proj, sd) in enumerate([("WR", 12.0, 7.0), ("WR", 11.0, 12.0), ("RB", 11.5, 3.0), ("TE", 9.5, 8.0),
                                                 ("QB", 19.5, 9.0), ("RB", 6.0, 6.0), ("WR", 7.0, 9.0)])]
    report = _report(cfg, *free)
    said = {i for i, a in report.would_start.items() if a["v"] == "yes"}
    assert said == {o.player.player_id for o in report.pickups if o.clear and o.changes} and said


def test_a_player_who_cannot_play_says_why(cfg):
    done = _player(420, "RB", 4.2, 5.0, "PHI", slot="FA")
    done.locked, done.actual_points = True, 7.8
    out, bye = _player(421, "WR", 9.0, 5.0, "SEA", slot="FA", status="OUT"), _player(422, "WR", 9.0, 5.0, "GB", slot="FA", bye=True)
    ws = _report(cfg, done, out, bye).would_start
    assert ws["420"] == {"v": "na", "t": "Not this week: his game is over (7.8 points)."}
    assert "he is out" in ws["421"]["t"] and "bye" in ws["422"]["t"]


def test_a_defence_is_set_against_yours(cfg):
    ws = _report(cfg, _player(430, "DST", 14.0, 5.0, "MIN", slot="FA"), _player(431, "DST", 2.0, 5.0, "CLE", slot="FA")).would_start
    assert ws["430"]["v"] == "yes" and "over DST Player 13" in ws["430"]["t"]
    assert ws["431"]["v"] == "no" and "worse than DST Player 13" in ws["431"]["t"]


def test_the_page_carries_answers_only_for_the_players_in_the_table(cfg):
    report = _report(cfg, _player(440, "WR", 19.0, 7.0, "SEA", slot="FA"), _player(441, "WR", 2.0, 2.0, "ATL", slot="FA"))
    data = {"rows": [{"id": "440"}]}
    assert set(page._with_answers(report, data)["ws"]) == {"440"} and "ws" not in data
    assert page._with_answers(NS(would_start=None), data) is data
    assert json.dumps(report.would_start)

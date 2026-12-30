"""The league's last week: only this week's points count (roster/final_week.py)."""

from __future__ import annotations

import pytest

from fixtures_league import _player, snapshot
from streamer.roster import final_week
from streamer.roster.final_week import is_final
from streamer.roster.matchup import build_report

RULES = {"regular_season_weeks": 14, "playoff_teams": 6, "playoff_round_weeks": 1}
SAT, EARLY, LATE = "2027-01-02T21:30:00+00:00", "2027-01-03T18:00:00+00:00", "2027-01-03T21:25:00+00:00"


def _snap(week=17, kick_lead=LATE, lead_plays=0.5):
    snap = snapshot(week=week)
    snap.rules = dict(RULES)
    lead = _player(401, "RB", 9.0, 8.0, "CHI", status="Q")
    lead.play_probability, lead.outcome_sd = lead_plays, 7.0
    snap.teams[2].roster = [lead]
    backup = _player(402, "RB", 6.0, 5.0, "CHI", slot="FA")
    backup.behind, backup.if_lead_out, backup.if_lead_out_sd, backup.on_waivers = "401", 19.0, 7.0, False
    snap.my_team.roster += [_player(410 + i, "WR", 1.0, 1.0, "PIT") for i in range(2)]     # a full roster
    # The rest of the wire is nobody.
    snap.free_agents = [backup, _player(403, "WR", 2.0, 2.0, "ATL", slot="FA"), _player(404, "QB", 16.0, 7.0, "JAX", slot="FA")]
    for p in snap.all_players():
        p.kickoff = LATE
    lead.kickoff = backup.kickoff = kick_lead
    return snap


@pytest.mark.parametrize("week, rules, want", [(17, RULES, True), (16, RULES, False), (17, {}, False),
                                               (16, {**RULES, "playoff_teams": 4}, True)])
def test_the_last_week_is_read_off_the_leagues_calendar(week, rules, want):
    snap = snapshot(week=week)
    snap.rules = dict(rules)
    assert is_final(snap) is want


def test_a_backup_is_worth_his_start_times_the_chance_of_it(cfg):
    report = build_report(_snap(), cfg)
    got = final_week.build(report)
    b = next(b for b in got.backups if b.player.player_id == "402")
    assert b.if_out > 0.03 and b.decide_by is None and not b.mine
    assert b.over and b.drop is not None and b.drop.player_id not in report.optimisation.best_win.player_ids
    assert 0 < b.value <= 0.5 * b.if_out + 1e-9
    rarely = final_week.build(build_report(_snap(lead_plays=0.9), cfg))
    assert next(x for x in rarely.backups if x.player.player_id == "402").value < b.value


def test_a_late_starter_is_flagged_when_your_own_lock_before_his_inactives(cfg):
    snap = _snap()
    for p in snap.my_team.roster:
        p.kickoff = EARLY
    b = next(b for b in final_week.build(build_report(snap, cfg)).backups if b.player.player_id == "402")
    assert b.decide_by is not None and b.decide_by.isoformat() == EARLY


def test_a_backup_you_already_have_is_kept_not_added(cfg):
    snap = _snap()
    mine = snap.free_agents.pop(0)
    mine.slot = "BN"
    snap.my_team.roster = [p for p in snap.my_team.roster if p.player_id != "410"] + [mine]
    got = final_week.build(build_report(snap, cfg))
    b = next(b for b in got.backups if b.player.player_id == "402")
    assert b.mine and b.drop is None and b.if_out > 0.03
    # ... and the list of who can go does not offer him first, for nothing.
    assert got.spares[0].player.player_id != "402"
    assert next(s for s in got.spares if s.player.player_id == "402").cost >= b.value > 0


def test_nothing_to_claim_does_not_contradict_a_pickup_for_this_week():
    from types import SimpleNamespace as NS

    from streamer.roster.page import _final_nothing

    helps = NS(clear=True, player=NS(name="Player 9"), gain=0.024)
    assert "Player 9" in _final_nothing([helps]) and "no free agent would start" not in _final_nothing([helps])
    assert "no free agent would start" in _final_nothing([])


def test_a_spare_the_wire_can_match_goes_first(cfg):
    snap = _snap()
    spare_qb = _player(405, "QB", 15.0, 7.0, "IND")
    spare_qb.kickoff, spare_qb.ros_value = LATE, 25.0          # a season value that no longer matters
    snap.my_team.roster[-1] = spare_qb
    got = final_week.build(build_report(snap, cfg))
    costless = [s.player.player_id for s in got.spares if s.cost <= 2 * s.noise]
    assert "405" in costless
    assert not {s.player.player_id for s in got.spares} & set(build_report(snap, cfg).optimisation.best_win.player_ids)


def test_nothing_changes_before_the_last_week(cfg):
    snap = _snap(week=16)
    assert final_week.if_out_copies(snap) == []
    assert final_week.build(build_report(snap, cfg)) is None


def test_the_waivers_tab_drops_season_long_advice(cfg):
    from streamer.roster.page import team_sections

    snap = _snap()
    report = build_report(snap, cfg)
    report.final_week = final_week.build(report)
    page = team_sections(snap, report, [], cfg)["waivers"]
    assert "Backups who may start" in page and "RB Player 402" in page and "Who can go" in page
    assert "Upside stashes" not in page and "Game-time lottery" not in page
    snap = _snap(week=16)
    assert "Last week: only this week counts" not in team_sections(snap, build_report(snap, cfg), [], cfg)["waivers"]

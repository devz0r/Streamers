"""Only pre-clear forecasts and positively observed outcomes count."""
import json
from types import SimpleNamespace as NS

import pandas as pd
import pytest

from streamer.league.espn import executed_adds
from streamer.roster import waiver_log as wl
from streamer.roster.waiver_plans import Plan
from test_season import _league
from test_title_moves import _fa


def _snap(profile):
    snap = _league([1.] * 4)
    snap.profile = snap.platform = profile
    snap.rules["waiver"] = "priority"
    snap.synced_at = "2026-12-15 23:00-05:00"
    snap.league_id = "private league"
    for t, rank in zip(snap.teams, [2, 1, 3, 4]):
        t.waiver_rank = rank
        t.name = t.owner = "private name"
    snap.free_agents = [_fa(str(i), "RB", 10.) for i in range(6)]
    for i, p in enumerate(snap.free_agents):
        p.on_waivers = True if i < 4 else False if i == 4 else None
    return snap


def _advice(snap):
    a, b, c = snap.free_agents[:3]
    d, e = snap.my_team.roster[:2]
    plan = Plan([(b, e), (a, d)], 1, verdict="plan", claim_odds={a.player_id: (.65, .5)})
    return NS(title_moves=[NS(add=c, drop=e, verdict="wait", drop_options=[])], plans=[plan])


def _windows(cfg):
    return wl.windows(*(wl.read(cfg, file) for file in (wl.WIRE, wl.ODDS, wl.EVENTS)))


@pytest.mark.parametrize("profile", ["espn", "yahoo"])
def test_decision_then_partial_evidence_then_next_week(tmp_cfg, profile):
    cfg = tmp_cfg.for_profile(profile)
    s = _snap(profile)
    a, b, c, d = s.free_agents[:4]
    engine = NS(claim_odds=lambda p: (.4, .2))
    assert wl.observe(cfg, s) == (38, 0)
    assert wl.observe(cfg, s) == (0, 0)
    assert wl.forecast(cfg, s, _advice(s), engine, "2026-12-15 23:02-05:00") == 4
    engine.claim_odds = lambda p: (1., 1.)
    assert wl.forecast(cfg, s, _advice(s), engine, "2026-12-15 23:10-05:00") == 0
    forecasts = wl.read(cfg, wl.ODDS).set_index("player_id")
    assert forecasts.at["0", "p_rival"] == .65 and forecasts.at["1", "p_ahead"] == .2
    assert json.loads(forecasts.at["0", "offers"])[0]["step"] == 2
    assert forecasts.advised.sum() == 2
    assert set(_windows(cfg).state) == {"pending"}
    assert "private" not in forecasts.to_json() + wl.read(cfg, wl.WIRE).to_json()
    # Missing from the wire without a roster match remains unresolved.
    s.free_agents = [d]
    d.on_waivers = False
    s.teams[1].roster.append(a)
    s.my_team.roster.append(b)
    s.my_team.waiver_rank, s.teams[1].waiver_rank = 1, 2
    s.teams.reverse()
    s.synced_at = "2026-12-16 04:15-05:00"
    if profile == "espn":
        def ms(at):
            return int(pd.Timestamp(at).timestamp() * 1000)

        s._executed_adds = [("0", "1", ms("2026-12-16 03:45-05:00"), "WAIVER"),
                            ("2", "2", ms("2026-12-16 04:10-05:00"), "FREEAGENT"),
                            ("3", "3", ms("2026-12-15 23:01-05:00"), "WAIVER")]
    assert wl.observe(cfg, s)[1] == (3 if profile == "espn" else 0)
    assert wl.observe(cfg, s) == (0, 0)
    outcomes = _windows(cfg)
    m = outcomes[outcomes.horizon == "morning"].set_index("player_id")
    assert m.state.to_dict() == {"0": "rival", "1": "ours", "2": "missing", "3": "free"}
    assert m.at["0", "ahead"]  # use the earlier order, not the winner's new rank
    assert m.rival_waiver.sum() == m.rival_free.sum() == (1 if profile == "espn" else 0)
    if profile == "espn":
        assert m.at["0", "winner_ahead"]
    else:
        assert m.rival_waiver.isna().all()
    assert set(outcomes[outcomes.horizon == "next"].state) == {"pending"}
    s.week += 1
    s.synced_at = "2026-12-22 21:00-05:00"
    s.free_agents = [d, c]
    wl.observe(cfg, s)
    out = _windows(cfg)
    assert out[(out.week == 3) & (out.horizon == "next") & (out.player_id == "2")].state.item() == "waiver"


def test_late_publication_and_missing_priority(tmp_cfg):
    s = _snap("espn")
    s.teams[1].waiver_rank = None
    s.synced_at = "2026-12-16 01:55-05:00"
    wl.observe(tmp_cfg, s)
    engine = NS(claim_odds=lambda p: (.4, .2))
    assert not wl.forecast(tmp_cfg, s, _advice(s), engine, "2026-12-16 04:15-05:00")
    assert wl.forecast(tmp_cfg, s, _advice(s), engine, "2026-12-16 02:05-05:00")
    assert wl.read(tmp_cfg, wl.ODDS).p_ahead.isna().all()
    assert _windows(tmp_cfg).p_rival.isna().all()


def test_only_executed_adds_with_process_time():
    tx = dict(status="EXECUTED", teamId=3, type="WAIVER", processDate=1234567890000,
              items=[dict(type="ADD", playerId=42), dict(type="DROP", playerId=43)])
    data = [tx, dict(tx, type="FREEAGENT"), dict(tx, status="PENDING"), dict(tx, type="TRADE"),
            dict(tx, processDate=None, proposedDate=42), dict(tx, status="FAILED")]
    league = NS(espn_request=NS(league_get=lambda **kw: {"transactions": data}))
    assert executed_adds(league, 15) == [("42", "3", 1234567890000, k) for k in ("WAIVER", "FREEAGENT")]


def test_espn_waiver_list_beyond_first_page_and_repeating_page():
    from streamer.league.espn import waiver_ids

    pages = [[1, 2], [3, 4], [5]]

    def get(params, headers):
        offset = json.loads(headers["x-fantasy-filter"])["players"]["offset"]
        return {"players": [dict(id=i, status="WAIVERS") for i in pages[offset // 2]]}

    league = NS(espn_request=NS(league_get=get))
    assert waiver_ids(league, 6, 2) == (set("12345"), True)
    pages[1] = pages[0]
    assert waiver_ids(league, 6, 2) == (set("12"), False)


def test_yahoo_waiver_list_reaches_fifth_page_and_separate_positions(monkeypatch):
    from urllib.parse import parse_qs, urlsplit

    from streamer.league import yahoo_web

    def page(url, week, strict):
        query = parse_qs(urlsplit(url).query)
        pos, offset = query["pos"][0], int(query["count"][0])
        if pos == "K":
            raise ValueError("unreadable")
        if pos == "DEF":
            return [NS(player_id="unit")]
        return [NS(player_id=str(i)) for i in range(offset, min(101, offset + 25))]

    monkeypatch.setattr(yahoo_web, "parse_free_agents", page)
    rows = [_fa("100", "RB", 9), _fa("101", "TE", 6), _fa("unit", "DST", 5), _fa("kick", "K", 5)]
    yahoo_web.mark_waivers(str, "test", 15, rows)
    assert [p.on_waivers for p in rows] == [True, False, True, None]


def test_a_week_with_no_transactions_yet_has_no_pickups():
    """ESPN omits the list until the week's first transaction (week 16's first refreshes)."""
    from types import SimpleNamespace

    league = SimpleNamespace(espn_request=SimpleNamespace(league_get=lambda **k: {"id": 1, "seasonId": 2026}))
    assert executed_adds(league, 16) == []

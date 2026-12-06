"""The page's trade evaluator: its data, its estimate, and the script that
must compute exactly what the Python reference does."""

from __future__ import annotations

import json
import shutil
import subprocess

import pytest

from streamer.roster import season as season_mod
from streamer.roster import trade_eval
from streamer.roster.season import SeasonModel
from streamer.roster.trades import TradeFinder
from test_trades import _league


@pytest.fixture(autouse=True)
def _no_byes(monkeypatch):
    monkeypatch.setattr(season_mod, "nfl_byes", lambda *a, **k: {})


@pytest.fixture(scope="module")
def league():
    from streamer.config import get_config

    mp = pytest.MonkeyPatch()
    mp.setattr(season_mod, "nfl_byes", lambda *a, **k: {})
    snap = _league()
    finder = TradeFinder(snap, SeasonModel(snap, get_config(), n_sims=1500))
    finder.find(5)
    data = trade_eval.export(snap, finder.model, finder, finder.priced)
    mp.undo()
    return snap, finder, data


def test_random_numbers_are_the_same_everywhere():
    assert trade_eval.fnv1a("a") == 0xE40C292C
    u = trade_eval.uniforms(12345, 3, 4)
    assert u.shape == (3, 4) and ((u >= 0) & (u < 1)).all()
    assert (trade_eval.uniforms(12345, 3, 4) == u).all()
    z = trade_eval.normals(7, 20000)
    assert abs(z.mean()) < 0.05 and abs(z.std() - 1) < 0.05


def test_a_team_is_likelier_to_win_the_title_with_more_points(league):
    _snap, _finder, data = league
    for j, curve in enumerate(data["title"]):
        own = [row[j] for row in curve]
        assert own == sorted(own), "a team's title odds rise with its own weekly points"


def test_a_lopsided_gift_helps_the_receiver_and_hurts_the_giver(league):
    snap, _finder, data = league
    me = next(t for t in data["teams"] if t["me"])
    mirror = next(t for t in data["teams"] if t["id"] == "1")
    star = max((pid for pid in mirror["r"] if data["players"][pid]["pos"] == "WR"),
               key=lambda pid: data["players"][pid]["o"])
    scrub = min((pid for pid in me["r"] if data["players"][pid]["pos"] == "WR"),
                key=lambda pid: data["players"][pid]["o"])
    r = trade_eval.evaluate(data, "1", [scrub], [star])
    assert r["shift_me"] > 0 > r["shift_them"]
    assert r["title_me"][1] > r["title_me"][0] and r["title_them"][1] < r["title_them"][0]
    assert r["p_accept"] < 0.2 and r["legal"]
    assert r["why_you"] and r["why_them"]


def test_receiving_more_than_you_give_forces_a_drop_you_can_choose(league):
    _snap, _finder, data = league
    me = next(t for t in data["teams"] if t["me"])
    other = next(t for t in data["teams"] if t["id"] == "2")
    get = [pid for pid in other["r"] if data["players"][pid]["pos"] in ("RB", "WR")][:2]
    give = [next(pid for pid in me["r"] if data["players"][pid]["pos"] == "RB")]
    auto = trade_eval.evaluate(data, "2", give, get)
    assert len(auto["my_drops"]) == 1 and auto["my_drops"][0] not in get
    mine = next(pid for pid in me["r"] if pid not in give and pid not in auto["my_drops"]
                and data["players"][pid]["pos"] == "WR")
    chosen = trade_eval.evaluate(data, "2", give, get, my_drops=[mine])
    assert chosen["my_drops"] == [mine] and chosen["exact"] is None


def test_the_estimate_is_checked_against_the_full_simulation(league):
    _snap, finder, data = league
    assert data["check"]["n"] == len(finder.priced)
    e = data["exact"][0]
    r = trade_eval.evaluate(data, e[0], e[1], e[2])
    assert r["exact"] == e[3:]


_PARITY = r"""
const fs = require('fs');
const ST = require(process.argv[2]);
const D = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
const cases = JSON.parse(fs.readFileSync(process.argv[4], 'utf8'));
const sim = new ST.Sim(D);
process.stdout.write(JSON.stringify(cases.map(c => ST.evaluate(D, c.partner, c.give, c.get, c.drops, sim, c.side))));
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_the_page_script_computes_exactly_what_python_does(league, tmp_path):
    _snap, _finder, data = league
    me = next(t for t in data["teams"] if t["me"])
    skill = lambda ids: [i for i in ids if data["players"][i]["pos"] in ("QB", "RB", "WR", "TE")]  # noqa: E731
    cases = [{"partner": e[0], "give": e[1], "get": e[2], "drops": None} for e in data["exact"][:4]]
    for t in data["teams"]:
        if t["me"]:
            continue
        cases.append({"partner": t["id"], "give": skill(me["r"])[:2], "get": skill(t["r"])[1:3], "drops": None})
        cases.append({"partner": t["id"], "give": skill(me["r"])[3:4], "get": skill(t["r"])[:3],
                      "drops": [skill(me["r"])[-1]]})
    # Two other managers trading, both ways round, with and without a forced drop.
    others = [t for t in data["teams"] if not t["me"]]
    for a, b in zip(others, others[1:]):
        cases.append({"side": a["id"], "partner": b["id"], "give": skill(a["r"])[:1], "get": skill(b["r"])[:2],
                      "drops": None})
        cases.append({"side": b["id"], "partner": a["id"], "give": skill(b["r"])[1:3], "get": skill(a["r"])[2:3],
                      "drops": None})
    (tmp_path / "data.json").write_text(json.dumps(data))
    (tmp_path / "cases.json").write_text(json.dumps(cases))
    (tmp_path / "parity.js").write_text(_PARITY)
    run = subprocess.run(["node", str(tmp_path / "parity.js"), str(trade_eval.SCRIPT),
                          str(tmp_path / "data.json"), str(tmp_path / "cases.json")],
                         capture_output=True, text=True, timeout=120, check=True)
    sim = trade_eval.Sim(data)
    for c, js in zip(cases, json.loads(run.stdout)):
        py = trade_eval.evaluate(data, c["partner"], c["give"], c["get"], c["drops"], sim=sim, side=c.get("side"))
        for k in ("shift_me", "shift_them", "lineup_me", "seen", "consolidation", "p_accept"):
            assert js[k] == pytest.approx(py[k], abs=1e-9), k
        for k in ("title_me", "title_them", "playoffs_me", "playoffs_them"):
            assert js[k] == pytest.approx(list(py[k]), abs=1e-9), k
        assert js["my_drops"] == py["my_drops"] and js["their_drops"] == py["their_drops"]
        assert js["why_you"] == py["why_you"] and js["why_them"] == py["why_them"]
        assert js["legal"] == py["legal"] and js["exact"] == py["exact"]


def test_the_page_carries_the_evaluator(league):
    from types import SimpleNamespace

    from streamer.roster.page import _trade_evaluator

    snap, _finder, data = league
    html = _trade_evaluator(SimpleNamespace(trade_eval=data, snapshot=snap))
    assert 'id="te-espn"' in html and "StreamerTrade.mount('te-espn')" in html
    payload = html.split('class="te-data">', 1)[1].split("</script>", 1)[0]
    assert json.loads(payload.replace("<\\/", "</"))["ns"] == trade_eval.NS
    assert _trade_evaluator(SimpleNamespace(trade_eval=None, snapshot=snap)) == ""


def _with_ir(data):
    """A copy of the league where one of team 2's players sits in an IR slot
    and every team has one IR slot (mine empty)."""
    import copy

    d = copy.deepcopy(data)
    other = next(t for t in d["teams"] if t["id"] == "2")
    hurt = next(pid for pid in other["r"] if d["players"][pid]["pos"] == "RB")
    d["players"][hurt].update(ir=True, ire=True, st="INJURY_RESERVE")
    d["ir_cap"] = 1
    return d, hurt


def test_an_ir_player_can_be_traded_into_an_open_ir_slot(league):
    _snap, _finder, data = league
    d, hurt = _with_ir(data)
    me = next(t for t in d["teams"] if t["me"])
    other = next(t for t in d["teams"] if t["id"] == "2")
    mine = next(pid for pid in me["r"] if d["players"][pid]["pos"] == "WR")
    healthy = next(pid for pid in other["r"] if pid != hurt and d["players"][pid]["pos"] == "WR")
    # Two for one, the extra man going to my empty IR slot: nobody is dropped.
    r = trade_eval.evaluate(d, "2", [mine], [hurt, healthy])
    assert r["my_more"] == 0 and r["my_drops"] == []
    # With my IR slot full, the same deal costs me a bench spot.
    d["players"][me["r"][0]]["ir"] = True
    r = trade_eval.evaluate(d, "2", [mine], [hurt, healthy])
    assert r["my_more"] == 1 and len(r["my_drops"]) == 1


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_the_page_script_agrees_on_ir_trades(league, tmp_path):
    _snap, _finder, data = league
    d, hurt = _with_ir(data)
    me = next(t for t in d["teams"] if t["me"])
    other = next(t for t in d["teams"] if t["id"] == "2")
    skill = [pid for pid in me["r"] if d["players"][pid]["pos"] in ("RB", "WR")]
    healthy = [pid for pid in other["r"] if pid != hurt and d["players"][pid]["pos"] in ("RB", "WR")]
    cases = [{"partner": "2", "give": skill[:1], "get": [hurt], "drops": None},
             {"partner": "2", "give": skill[:1], "get": [hurt, healthy[0]], "drops": None},
             {"partner": "2", "give": skill[:2], "get": [hurt], "drops": None}]
    (tmp_path / "data.json").write_text(json.dumps(d))
    (tmp_path / "cases.json").write_text(json.dumps(cases))
    (tmp_path / "parity.js").write_text(_PARITY)
    run = subprocess.run(["node", str(tmp_path / "parity.js"), str(trade_eval.SCRIPT),
                          str(tmp_path / "data.json"), str(tmp_path / "cases.json")],
                         capture_output=True, text=True, timeout=120, check=True)
    sim = trade_eval.Sim(d)
    for c, js in zip(cases, json.loads(run.stdout)):
        py = trade_eval.evaluate(d, c["partner"], c["give"], c["get"], c["drops"], sim=sim)
        assert js["my_more"] == py["my_more"]
        assert js["my_drops"] == py["my_drops"] and js["their_drops"] == py["their_drops"]
        assert js["title_me"] == pytest.approx(list(py["title_me"]), abs=1e-9)


def test_a_trade_between_two_other_teams_reads_the_same_from_either_side(league):
    _snap, _finder, data = league
    skill = lambda ids: [i for i in ids if data["players"][i]["pos"] in ("QB", "RB", "WR", "TE")]  # noqa: E731
    a, b = [t for t in data["teams"] if not t["me"]][:2]
    give, get = skill(a["r"])[:1], skill(b["r"])[:1]                     # one for one: nobody drops anyone
    one = trade_eval.evaluate(data, b["id"], give, get, side=a["id"])
    other = trade_eval.evaluate(data, a["id"], get, give, side=b["id"])
    assert one["title_me"] == pytest.approx(other["title_them"]) and one["title_them"] == pytest.approx(other["title_me"])
    assert one["shift_me"] == pytest.approx(other["shift_them"])
    assert one["why_you"][0].startswith(f"{a['n']}'s lineup") and one["exact"] is None
    # Your own trades read as before.
    me = next(t for t in data["teams"] if t["me"])
    mine = trade_eval.evaluate(data, b["id"], skill(me["r"])[:1], get)
    assert mine == trade_eval.evaluate(data, b["id"], skill(me["r"])[:1], get, side=me["id"])
    assert mine["why_you"][0].startswith("your lineup")


@pytest.fixture(scope="module")
def pickup_league():
    from streamer.config import get_config

    mp = pytest.MonkeyPatch()
    mp.setattr(season_mod, "nfl_byes", lambda *a, **k: {})
    snap = _league()
    model = SeasonModel(snap, get_config(), n_sims=1500, extra_players=list(snap.free_agents))
    finder = TradeFinder(snap, model)
    data = trade_eval.export(snap, model, finder)
    mp.undo()
    return snap, data


def test_free_agents_in_the_simulation_are_exported_for_pickups(pickup_league):
    snap, data = pickup_league
    skill = {p.player_id for p in snap.free_agents if p.position in trade_eval.SKILL}
    assert data["fa"] and set(data["fa"]) <= skill
    assert [data["players"][pid]["o"] for pid in data["fa"]] == sorted(
        (data["players"][pid]["o"] for pid in data["fa"]), reverse=True)
    assert all("a" in data["players"][pid] for pid in data["fa"])


def test_a_pickup_for_your_weakest_player_helps_and_for_a_starter_hurts(pickup_league):
    _snap, data = pickup_league
    me = next(t for t in data["teams"] if t["me"])
    P = data["players"]
    best = data["fa"][0]
    pos = P[best]["pos"]
    mine = [pid for pid in me["r"] if P[pid]["pos"] == pos]
    weakest, starter = min(mine, key=lambda pid: P[pid]["o"]), max(mine, key=lambda pid: P[pid]["o"])
    up = trade_eval.evaluate_pickup(data, best, weakest)
    if P[best]["o"] > P[weakest]["o"]:
        assert up["shift_me"] >= 0 and up["title_me"][1] >= up["title_me"][0]
    worst_fa = data["fa"][-1]
    down = trade_eval.evaluate_pickup(data, worst_fa, starter)
    if P[starter]["o"] > P[worst_fa]["o"] + 3:
        assert down["shift_me"] < 0 and down["title_me"][1] <= down["title_me"][0]


_PICKUP_PARITY = r"""
const fs = require('fs');
const ST = require(process.argv[2]);
const D = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
const cases = JSON.parse(fs.readFileSync(process.argv[4], 'utf8'));
const sim = new ST.Sim(D);
process.stdout.write(JSON.stringify(cases.map(c => ST.evaluatePickup(D, c.add, c.drop, sim))));
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_the_page_script_prices_a_pickup_exactly_as_python_does(pickup_league, tmp_path):
    _snap, data = pickup_league
    me = next(t for t in data["teams"] if t["me"])
    mine = [pid for pid in me["r"] if data["players"][pid]["pos"] in trade_eval.SKILL]
    cases = [{"add": a, "drop": d} for a in data["fa"][:4] for d in mine[:4]]
    (tmp_path / "data.json").write_text(json.dumps(data))
    (tmp_path / "cases.json").write_text(json.dumps(cases))
    (tmp_path / "parity.js").write_text(_PICKUP_PARITY)
    run = subprocess.run(["node", str(tmp_path / "parity.js"), str(trade_eval.SCRIPT),
                          str(tmp_path / "data.json"), str(tmp_path / "cases.json")],
                         capture_output=True, text=True, timeout=120, check=True)
    sim = trade_eval.Sim(data)
    for c, js in zip(cases, json.loads(run.stdout)):
        py = trade_eval.evaluate_pickup(data, c["add"], c["drop"], sim=sim)
        for k in ("shift_me", "lineup_me"):
            assert js[k] == pytest.approx(py[k], abs=1e-9), k
        for k in ("title_me", "playoffs_me"):
            assert js[k] == pytest.approx(list(py[k]), abs=1e-9), k
        assert js["legal"] == py["legal"]


def test_pickups_live_in_the_free_agent_list_and_the_data_stays_after_the_deadline(pickup_league):
    from types import SimpleNamespace

    from streamer.roster.page import _trade_evaluator

    snap, data = pickup_league
    open_ = _trade_evaluator(SimpleNamespace(trade_eval=dict(data, closed=False), snapshot=snap))
    shut = _trade_evaluator(SimpleNamespace(trade_eval=dict(data, closed=True), snapshot=snap))
    assert 'class="te-add"' not in open_ and 'class="te-trade">' in open_ and "Evaluate a trade</strong>" in open_
    # After the deadline: no box, only the data (and the script) the free-agent list prices pickups with.
    assert shut.startswith('<div id="te-espn" hidden>') and 'class="te-data"' in shut
    assert "StreamerTrade.mount" not in shut and "<details" not in shut


def test_this_weeks_win_chance_moves_with_the_pickup_and_matches_the_script(pickup_league, tmp_path):
    from scipy.stats import norm

    _snap, data = pickup_league
    d = dict(data, week={"p": 0.3, "sd": 25.0, "k": 0})
    me = next(t for t in d["teams"] if t["me"])
    P = d["players"]
    assert trade_eval.shifted_win(0.3, 0.0, 25.0) == pytest.approx(0.3, abs=1e-6)
    assert trade_eval.shifted_win(0.3, 5.0, 25.0) == pytest.approx(norm.cdf(norm.ppf(0.3) + 0.2), abs=1e-6)
    best = d["fa"][0]
    mine = sorted((pid for pid in me["r"] if P[pid]["pos"] in trade_eval.SKILL), key=lambda pid: P[pid]["o"])
    r = trade_eval.evaluate_pickup(d, best, mine[-1])
    assert r["win_me"][0] == 0.3 and (r["win_me"][1] < 0.3) == (r["week_points"] < 0)
    cases = [{"add": a, "drop": x} for a in d["fa"][:3] for x in mine[:3]]
    (tmp_path / "data.json").write_text(json.dumps(d))
    (tmp_path / "cases.json").write_text(json.dumps(cases))
    (tmp_path / "parity.js").write_text(_PICKUP_PARITY)
    if shutil.which("node") is None:
        pytest.skip("node is not installed")
    run = subprocess.run(["node", str(tmp_path / "parity.js"), str(trade_eval.SCRIPT),
                          str(tmp_path / "data.json"), str(tmp_path / "cases.json")],
                         capture_output=True, text=True, timeout=120, check=True)
    sim = trade_eval.Sim(d)
    for c, js in zip(cases, json.loads(run.stdout)):
        py = trade_eval.evaluate_pickup(d, c["add"], c["drop"], sim=sim)
        assert js["week_points"] == pytest.approx(py["week_points"], abs=1e-9)
        assert js["win_me"] == pytest.approx(list(py["win_me"]), abs=1e-9)

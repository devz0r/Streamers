"""The "Try a lineup" box scores a lineup as the optimiser does, late swaps included."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from types import SimpleNamespace

import numpy as np
import pytest

from streamer.league.model import PlayerRow
from streamer.roster import lineup
from streamer.roster.page import _editor

SHIM = r"""
function el(){return {children:[],value:'',disabled:false,textContent:'',appendChild:function(c){this.children.push(c);},
  addEventListener:function(){},getAttribute:function(){return null;}};}
var rows=el(),out=el(),data={textContent:PAYLOAD};
var root={open:true,querySelector:function(q){return q==='.ed-data'?data:q==='.ed-rows'?rows:out;},querySelectorAll:function(){return [];}};
global.document={getElementById:function(){return root;},createElement:function(){return el();}};
global.atob=function(b){return Buffer.from(b,'base64').toString('binary');};
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="needs node")
def test_the_box_counts_the_bench_cover_for_a_questionable_starter(tmp_path):
    q = PlayerRow(player_id="q", name="Q Starter", position="WR", status="QUESTIONABLE", slot="WR",
                  projection=12.0, projection_sd=6.0, outcome_sd=6.0, play_probability=0.5,
                  kickoff="2026-10-18T17:00:00+00:00")
    b = PlayerRow(player_id="b", name="Bench Guy", position="WR", slot="BN", projection=9.0, projection_sd=5.0,
                  outcome_sd=5.0, kickoff="2026-10-18T20:25:00+00:00")
    o = PlayerRow(player_id="o", name="Their WR", position="WR", slot="WR", projection=11.0, projection_sd=5.0,
                  outcome_sd=5.0, kickoff="2026-10-18T17:00:00+00:00")
    opt = lineup.optimise([q, b], {"WR": 1}, [o], n_sims=4000)
    snap = SimpleNamespace(my_team=SimpleNamespace(roster=[q, b]), starting_slots={"WR": 1}, profile="espn")
    html = _editor(snap, opt)
    payload = re.search(r'<script type="application/json" class="ed-data">(.*?)</script>', html, re.S).group(1)
    js = re.search(r"<script>\s*(\(function\(\)\{.*\}\)\(\);)\s*</script>", html, re.S).group(1)
    f = tmp_path / "box.js"
    f.write_text(SHIM.replace("PAYLOAD", json.dumps(payload)) + js + "\nconsole.log(out.textContent);")
    text = subprocess.run(["node", str(f)], capture_output=True, text=True, check=True).stdout
    shown = float(re.search(r"P\(win\) ([\d.]+)%", text).group(1)) / 100
    # The same draws in Python: the starter's points, plus the bench man's where the starter sat.
    i, j = opt.sample_ids.index("q"), opt.sample_ids.index("b")
    t = np.round(opt.samples[:, i] * 10) + np.round(opt.sample_sits[:, i] * opt.samples[:, j] * 10)
    o_ = np.round(opt.opp_samples * 10)
    expect = lineup.calibrated(float((t > o_).mean() + 0.5 * (t == o_).mean()))
    without = lineup.calibrated(float((np.round(opt.samples[:, i] * 10) > o_).mean()))
    assert opt.sample_sits[:, i].any() and expect > without + 0.05
    assert shown == pytest.approx(expect, abs=0.001)


def test_the_second_box_reads_what_it_shares_from_the_first():
    def row(i, slot, points=10.0):
        return PlayerRow(player_id=i, name=i, position="WR", slot=slot, projection=points, projection_sd=5.0,
                         outcome_sd=5.0)

    mine = [row("a", "WR"), row("b", "BN")]
    opts = [lineup.optimise(mine, {"WR": 1}, [row(*o)], n_sims=3000) for o in (("x", "WR"), ("y", "WR", 14.0))]
    snap = SimpleNamespace(my_team=SimpleNamespace(roster=mine), starting_slots={"WR": 1}, profile="espn")

    def data(html):
        return json.loads(re.search(r'class="ed-data">(.*?)</script>', html, re.S).group(1))

    first = data(_editor(snap, opts[0]))
    alone, shared = data(_editor(snap, opts[1], "-ideal")), data(_editor(snap, opts[1], "-ideal", first=opts[0]))
    assert shared.pop("like") == "ed-espn" and "s" not in shared and "o" in shared
    assert {**first, **shared} == alone

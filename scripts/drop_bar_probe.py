"""Should a drop need a bigger edge when the market rates him above the add? A probe.

    python scripts/drop_bar_probe.py

Every real add/drop pair between consecutive week-end rosters in both leagues
from week 7 (when the values decisions use were first logged), all teams,
skill positions: our value gap (add less drop, ``skill_log.ros_value`` that
week), the market's (platform-wide % rostered, add less drop), and points a
week afterwards (add less drop; next 3 weeks and the rest of the season
played, missed games 0), plus whether a rival held the dropped player within
two weeks. Fits outcome on both gaps. Local data only (no FantasyPros).
DECISIONS.md, "A higher bar for drops the market rates: tested, not adopted".
"""
import json, re, glob, logging, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
import numpy as np, pandas as pd
sys.path.insert(0, str(ROOT / "src"))
logging.disable(logging.WARNING)
from streamer.config import get_config
from streamer.roster.projections import load_history

SKILL = {"QB", "RB", "WR", "TE"}
rows = []
for lg in ("espn", "yahoo"):
    cfg = get_config().for_profile(lg)
    hist = load_history(cfg); hist = hist[hist.season == 2026]
    pts = hist.groupby(["player_id", "week"]).fantasy_points_ppr.sum()
    played_wk = 12                                   # last week fully played
    sl = pd.read_parquet(f"{ROOT}/results/{lg}/skill_log.parquet")
    sl = sl[sl.season == 2026].sort_values("logged_at").drop_duplicates(["week", "player_id"], keep="last")
    val = {(int(r.week), str(r.player_id)): r.ros_value for r in sl.itertuples() if pd.notna(r.ros_value)}
    ids = dict(zip(sl.player_id.astype(str), sl.nfl_id))
    snaps = {}
    for f in glob.glob(f"{ROOT}/data/leagues/{lg}/week_*.json"):
        snaps[int(re.findall(r"\d+", f)[-1])] = json.load(open(f))
    def pct(w, pid):
        for ww in (w, w + 1):
            d = snaps.get(ww)
            if not d: continue
            for p in [q for t in d["teams"] for q in t["roster"]] + d.get("free_agents", []):
                if str(p["player_id"]) == pid and p.get("percent_owned") is not None:
                    return float(p["percent_owned"])
        return np.nan
    for w in sorted(snaps):
        if w < 7 or w + 1 not in snaps: continue
        a, b = snaps[w], snaps[w + 1]
        nxt = {t["team_id"]: t for t in b["teams"]}
        later = {}  # who holds a dropped player afterwards
        for t in a["teams"]:
            t2 = nxt.get(t["team_id"])
            if not t2: continue
            before = {str(p["player_id"]): p for p in t["roster"] if p["position"] in SKILL}
            after = {str(p["player_id"]): p for p in t2["roster"] if p["position"] in SKILL}
            adds = [after[i] for i in after if i not in before]
            drops = [before[i] for i in before if i not in after]
            # traded players are on another roster the next week and were not free agents: skip them
            fa_prev = {str(p["player_id"]) for p in a.get("free_agents", [])}
            owned_prev = {str(p["player_id"]) for tt in a["teams"] for p in tt["roster"]}
            adds = [p for p in adds if str(p["player_id"]) not in owned_prev]
            owned_next_other = {str(p["player_id"]) for tt in b["teams"] if tt["team_id"] != t["team_id"] for p in tt["roster"]}
            drops = [p for p in drops if str(p["player_id"]) not in owned_next_other or True]
            # pair same position first
            adds = sorted(adds, key=lambda p: p["position"]); drops = sorted(drops, key=lambda p: p["position"])
            used = set()
            for ad in adds:
                cand = [d for d in drops if id(d) not in used]
                if not cand: break
                same = [d for d in cand if d["position"] == ad["position"]]
                dr = (same or cand)[0]; used.add(id(dr))
                rows.append({"league": lg, "week": w, "team": t["name"], "add": ad["name"], "drop": dr["name"],
                             "add_id": str(ad["player_id"]), "drop_id": str(dr["player_id"]),
                             "add_pos": ad["position"], "drop_pos": dr["position"],
                             "v_add": val.get((w, str(ad["player_id"]))), "v_drop": val.get((w, str(dr["player_id"]))),
                             "pct_add": pct(w, str(ad["player_id"])), "pct_drop": pct(w, str(dr["player_id"])),
                             "nfl_add": ids.get(str(ad["player_id"])), "nfl_drop": ids.get(str(dr["player_id"]))})
    for r in rows:
        if r["league"] != lg: continue
        for h, lab in ((3, "y3"), (None, "yrest")):
            w0 = r["week"] + 1; w1 = played_wk if h is None else w0 + h - 1
            if w1 > played_wk or w1 < w0 or not r["nfl_add"] or not r["nfl_drop"]:
                r[lab] = np.nan; continue
            tot = lambda n: sum(pts.get((n, w), 0.0) for w in range(w0, w1 + 1))
            r[lab] = (tot(r["nfl_add"]) - tot(r["nfl_drop"])) / (w1 - w0 + 1)
        # did a rival hold the dropped player within two weeks?
        held = False
        for ww in (r["week"] + 1, r["week"] + 2):
            d = snaps.get(ww)
            if d and any(str(p["player_id"]) == r["drop_id"] for t in d["teams"] if t["name"] != r["team"] for p in t["roster"]):
                held = True
        r["rival_took"] = held
df = pd.DataFrame(rows)
print(df.groupby("league").size().to_dict(), "pairs;", "with both values", int(df[["v_add","v_drop"]].notna().all(axis=1).sum()))

d = df
d["g"] = d.v_add - d.v_drop
d["m"] = (d.pct_add - d.pct_drop) / 100
for y in ("y3", "yrest"):
    x = d.dropna(subset=["g", "m", y])
    X = np.column_stack([np.ones(len(x)), x.g, x.m])
    b, *_ = np.linalg.lstsq(X, x[y], rcond=None)
    r = x[y] - X @ b
    se = np.sqrt(np.diag(r.var(ddof=3) * np.linalg.inv(X.T @ X)))
    print(f"{y} (n={len(x)}): points a week = {b[0]:+.2f} + {b[1]:+.2f} (+-{se[1]:.2f}) x our gap "
          f"+ {b[2]:+.2f} (+-{se[2]:.2f}) x market gap")
    fav = x[x.g > 0]
    for lab, sub in (("market favours the drop by 20+", fav[fav.m <= -0.2]), ("otherwise", fav[fav.m > -0.2])):
        if len(sub):
            print(f"  ours favours the add, {lab}: n={len(sub)}, add beat drop {(sub[y] > 0).mean():.0%}, "
                  f"{sub[y].mean():+.2f} a week")
for lab, sub in (("market rated the drop 20+ higher", d[d.m <= -0.2]), ("others", d[d.m > -0.2])):
    print(f"rival held the drop within two weeks, {lab}: {sub.rival_took.mean():.0%} of {len(sub)}")

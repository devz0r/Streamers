"""What each seed, the bye and this week's game are worth to your title odds.

    python scripts/seed_report.py [espn|yahoo] [SIMS]

Prepares the league as the page build does (offline: the cached lines, no
fresh props or consensus, so a point or two from the page), runs the season
simulation and prints, for your team: title, bye and seed odds; this week's
game (your chance, the bye and title odds if you win or lose, and the game
flipped in every season with all else as it fell); given a win, which other
games decide the bye; the title odds with you placed at each seed and the
other teams in the order they finished (what a seed is worth, apart from how
you got it); how much of a point's value this week is the win and how much
the points tiebreak; what five more points are worth in each remaining week;
and who you would meet first without a bye. It writes the build's logs as any
offline build does: restore them with ``git checkout -- results docs data``.
DECISIONS.md, "Clinched with a week to play".
"""

import logging, sys, pickle
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
logging.basicConfig(level=logging.WARNING)
from streamer.config import get_config
from streamer import publish
from streamer.rankings import rank_week
from streamer.league.store import load_snapshot
from streamer.roster.season import SeasonModel

PROFILE = sys.argv[1] if len(sys.argv) > 1 else "yahoo"
N = int(sys.argv[2]) if len(sys.argv) > 2 else 20000
OUT = Path(sys.argv[3]) if len(sys.argv) > 3 else None
cfg = get_config()
bound = cfg.for_profile(PROFILE)
raw = load_snapshot(bound)
ranked = {PROFILE: rank_week(raw.week, raw.season, bound, allow_network=False)}
got = {}
def capture(snap, b, *a, **k):
    got["snap"], got["cfg"] = snap, b
    return {}
publish._team_panel = capture
publish._team_views = lambda *a, **k: {}
panels = publish.team_panels_for(ranked, cfg, allow_network=False)
if "snap" not in got:
    raise SystemExit(panels[PROFILE].get("_issue") or "No verified league projections")
snap, bound = got["snap"], got["cfg"]
me = snap.my_team
print(f"{PROFILE}: week {snap.week}, synced {snap.synced_at[:16]}; you are {me.name} {me.wins}-{me.losses}, {me.points_for:.2f} points")

m = SeasonModel(snap, bound, n_sims=N)
if m.notes: print("NOTE:", m.notes[0])
scores = m._scores(None)
wins, points, results = m._regular_season(scores)
i = m.team_index[me.team_id]
names = [t.name for t in m.teams]
n_t = len(m.teams)
key = wins * 1e6 + points
order = np.argsort(-key, axis=0)                       # (teams, sims): order[s-1] = team at seed s
seed_of_me = np.argmax(order == i, axis=0) + 1
made, byes, champ = m._playoffs(scores, wins, points)
title = champ == i
print(f"\nNow: P(title) {title.mean():.1%}, P(bye) {byes[i].mean():.1%}, P(playoffs) {made[i].mean():.1%}")
print("Your seed:", ", ".join(f"{s}: {np.mean(seed_of_me == s):.1%}" for s in range(1, 8) if np.mean(seed_of_me == s) > 0.001))
print("Title odds, every playoff contender:", ", ".join(f"{names[j]} {np.mean(champ == j):.1%} (bye {byes[j].mean():.0%})"
      for j in np.argsort(-np.array([np.mean(champ == j) for j in range(n_t)]))[:7]))

# --- this week's game
wk = int(snap.week)
game = next(((w, a, b) for (w, a, b) in results if w == wk and i in (a, b)), None)
if game:
    w_, a, b = game
    opp = b if a == i else a
    res = results[game] if a == i else 1 - results[game]
    won = res > 0.5
    print(f"\nWeek {wk} vs {names[opp]}: P(win) {won.mean():.1%}")
    for lab, sel in (("win", won), ("lose", ~won)):
        print(f"  if you {lab}: bye {byes[i][sel].mean():.1%}, title {title[sel].mean():.1%}; seeds "
              + ", ".join(f"{s}: {np.mean(seed_of_me[sel] == s):.0%}" for s in range(1, 7) if np.mean(seed_of_me[sel] == s) > 0.005))
    st = m.stakes(me.team_id)
    for g in st.games:
        print(f"  the same game flipped in every season (all else as it fell): title {g.title_loss:.1%} if lost, {g.title_win:.1%} if won "
              f"(worth {100 * (g.title_win - g.title_loss):+.1f} points)")
    # who else decides the bye, given you win
    print("  given you win, your bye chance by the other games:")
    for (w2, a2, b2), r2 in sorted(results.items()):
        if w2 != wk or i in (a2, b2): continue
        aw = r2 > 0.5
        pa, pb = byes[i][won & aw].mean(), byes[i][won & ~aw].mean()
        if abs(pa - pb) >= 0.03:
            print(f"    {names[a2]} beats {names[b2]}: {pa:.0%};  {names[b2]} beats {names[a2]}: {pb:.0%}")

# --- what each seed is worth: you placed at seed s, everyone else in the order they fell
def title_at_seed(s):
    mask = order != i
    others = order.T[mask.T].reshape(m.n, n_t - 1).T          # (teams-1, sims), order kept
    new = np.vstack([others[: s - 1], np.full((1, m.n), i, dtype=order.dtype), others[s - 1:]])
    fake = np.zeros((n_t, m.n))
    for pos in range(n_t):
        fake[new[pos], np.arange(m.n)] = n_t - pos
    _made, _byes, ch = m._playoffs(scores, fake, np.zeros_like(points))
    # first-round opponent
    return float(np.mean(ch == i)), new
print("\nTitle odds with you placed at each seed (the other teams in the order they finished):")
for s in range(1, 7):
    p, new = title_at_seed(s)
    extra = ""
    if s >= 3:
        opp_seed = 9 - s                                      # 3v6, 4v5
        oppn = new[opp_seed - 1]
        top = np.bincount(oppn, minlength=n_t) / m.n
        extra = "  first round vs " + ", ".join(f"{names[j]} {top[j]:.0%}" for j in np.argsort(-top)[:3] if top[j] > 0.08)
    print(f"  seed {s}: {p:.1%}{extra}")

# --- how much of a point's value is the win, how much the tiebreak
k = m.weeks.index(wk)
def title_with(delta_score, delta_pts_only=0.0):
    sc = scores.copy()
    sc[i, :, k] += delta_score
    w2, p2, _r = m._regular_season(sc)
    p2[i] += delta_pts_only
    _m, _b, ch = m._playoffs(sc, w2, p2)
    return float(np.mean(ch == i))
base = title_with(0.0)
print(f"\nFive more points this week: title {base:.2%} -> {title_with(5.0):.2%}; five more season points only (no change to the game): {title_with(0.0, 5.0):.2%}")
print(f"Ten more: {title_with(10.0):.2%}; ten season points only: {title_with(0.0, 10.0):.2%}")
# --- what five more points are worth in each remaining week
print("\nFive more points from your lineup in one week only (title odds):")
for kk, wkk in enumerate(m.weeks):
    if wkk < wk: continue
    sc = scores.copy(); sc[i, :, kk] += 5.0
    w2, p2, _r = m._regular_season(sc)
    _m, _b, ch = m._playoffs(sc, w2, p2)
    print(f"  week {wkk}: {base:.2%} -> {np.mean(ch == i):.2%} ({100 * (np.mean(ch == i) - base):+.2f})")

# --- who you would meet first without a bye, as the seasons fell
p_teams = m.playoff_teams
no_bye = (seed_of_me >= 3) & (seed_of_me <= p_teams)
opp_seed = np.where(no_bye, p_teams + 3 - seed_of_me, 1)            # 3v6, 4v5
opp_team = order[np.clip(opp_seed - 1, 0, n_t - 1), np.arange(m.n)]
kq = m.weeks.index(m.reg_weeks + 1)
print("\nWithout a bye, your first-round opponent and your chance in that game:")
for j in np.argsort(-np.bincount(opp_team[no_bye], minlength=n_t))[:5]:
    sel = no_bye & (opp_team == j)
    if sel.mean() < 0.02: continue
    wq = (scores[i, sel, kq] > scores[j, sel, kq]).mean()
    print(f"  {names[j]}: {sel.sum() / no_bye.sum():.0%} of the time, you win {wq:.0%}")
ks = m.weeks.index(m.reg_weeks + 2)
print("Every contender's average score in the playoff weeks (simulated):",
      ", ".join(f"{names[j]} {scores[j][:, kq:].mean():.0f}" for j in np.argsort(-scores[:, :, kq:].mean(axis=(1, 2)))[:8]))
if OUT:
    pickle.dump({"snap": snap}, open(OUT, "wb"))

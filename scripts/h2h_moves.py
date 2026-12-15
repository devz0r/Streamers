"""Head-to-head on replayed leagues: waiver moves and trades as the page recommends them, against a rule.

    python scripts/h2h_moves.py WEEKLY_CACHE OUT.parquet ARMS LEAGUES_PER_SEASON [FIRST] [SEASONS]
    python scripts/h2h_moves.py score OUT.parquet [OUT2.parquet ...]

WEEKLY_CACHE: grade_league_odds.weekly_projections (2022-2025 walk-forward). ARMS, comma separated:

* ``rule``: the replay's own manager: fill a starting spot it cannot field, then one upgrade claim a week when
  a free agent's season value beats its weakest player's by ``league_replay.UPGRADE`` (every other team, every arm).
* ``none``: spots filled, no upgrade claims (what moves are worth at all).
* ``engine``: spots filled, then the title engine's best move with a "claim" verdict, held back as the page holds
  back moves (``sanity.move_problems``), at most one a week.
* ``engine_bar``: as ``engine``, but never dropping a player whose season value is above the add's (a drop bar);
  played only in leagues where ``engine`` made such a move (elsewhere it is ``engine`` move for move).
* ``engine_quick``: as ``engine`` without the independent second simulation (``confirm=False``).
* ``trade``: the rule's waivers, plus the trade finder's top offer each week 3-11 (by chance of a yes times
  the gain), accepted with the finder's own chance of a yes, with the drop or pickup it makes room with;
  ``rule`` is its control.

One team per league (seed mod 10) plays each arm; everything else is the same league from the same draft. Each
arm records the team's wins, regular-season points, playoffs and title, and every move it made with the real
points of the add and the drop over the rest of the season. DECISIONS.md, "Head-to-head: waivers and trades".
"""
import os, sys, pickle, logging, warnings, time
sys.path[:0] = ["src", "scripts"]; warnings.filterwarnings("ignore"); logging.disable(logging.WARNING)
os.environ.setdefault("STREAMER_CREDIT_FREE", "1")
import numpy as np, pandas as pd

if sys.argv[1] == "score":
    df = pd.concat([pd.read_parquet(p) for p in sys.argv[2:]]).drop_duplicates(["season", "seed", "arm"], keep="last")
    teams = df.pivot_table(index=["season", "seed"], columns="arm", values=["wins", "points", "made", "title"])
    arms = sorted(df["arm"].unique())
    for ref in ("rule", "engine"):
        if ref not in arms:
            continue
        for arm in arms:
            if arm == ref:
                continue
            both = teams.dropna(subset=[("wins", ref), ("wins", arm)])
            print(f"\n{arm} vs {ref}: {len(both)} leagues")
            for m in ("wins", "points", "made", "title"):
                d = both[(m, arm)] - both[(m, ref)]
                by = d.groupby(level="season").mean()
                print(f"  {m:6s} {both[(m, ref)].mean():8.3f} -> {both[(m, arm)].mean():8.3f}  "
                      f"diff {d.mean():+.3f} (se {d.std() / np.sqrt(len(d)):.3f})  "
                      f"by season {' '.join(f'{v:+.3f}' for v in by)}  better in {(by > 0).sum()} of {len(by)}")
    mv = pd.concat([pd.DataFrame(list(r)) .assign(arm=a, season=s, seed=sd)
                    for a, s, sd, r in df[["arm", "season", "seed", "moves"]].itertuples(index=False) if len(r)])
    if len(mv):
        mv["edge"] = mv["add_pts"] - mv["drop_pts"]
        mv["edge3"] = mv["add_pts3"] - mv["drop_pts3"]
        n_leagues = df.groupby("arm").size()
        print("\nmoves (team's own, fills excluded): per league, rest-of-season real points add less drop")
        for arm, g in mv[mv["kind"] != "fill"].groupby("arm"):
            print(f"  {arm:13s} {len(g) / n_leagues[arm]:5.2f} a league  edge {g['edge'].mean():+6.1f} "
                  f"(3 wk {g['edge3'].mean():+5.1f})  big hits (+30) {(g['edge'] >= 30).mean():5.1%}  "
                  f"drop regrets (-30) {(g['edge'] <= -30).mean():5.1%}  "
                  f"drop rated above add {(g['drop_value'] > g['add_value']).mean():5.1%}")
    tr = df[df["arm"] == "trade"]
    if len(tr):
        t = pd.concat([pd.DataFrame(list(r)) for r in tr["trades"] if len(r)]) if any(len(r) for r in tr["trades"]) else None
        if t is not None:
            print(f"\ntrades: {len(t)} in {len(tr)} leagues; rest-of-season real points got less given "
                  f"{(t['got_pts'] - t['gave_pts']).mean():+.1f}, priced gain {t['gain'].mean() * 100:+.2f} pts of title odds")
    sys.exit()

from streamer.config import get_config
from streamer.roster import league_replay as lr, ros_backtest as rb
from streamer.roster.projections import load_history
from streamer.roster.lineup import use_profile
from streamer.roster.title_moves import TitleEngine
from streamer.roster.trades import TradeFinder
from streamer.roster import sanity, perception

cfg = get_config().for_profile("espn"); use_profile(cfg)
weekly = pickle.load(open(sys.argv[1], "rb"))
out_path, arms, n_per = sys.argv[2], sys.argv[3].split(","), int(sys.argv[4])
first = int(sys.argv[5]) if len(sys.argv) > 5 else 0
seasons = [int(s) for s in sys.argv[6].split(",")] if len(sys.argv) > 6 else [2022, 2023, 2024, 2025]
history = load_history(cfg); sch = pd.read_parquet(cfg.raw_dir / "schedules.parquet")
SIMS = int(os.environ.get("H2H_SIMS", "2000"))
TRADE_WEEKS = tuple(range(3, 12))


def alive(snap, k) -> bool:
    """Still playing for something: the regular season, or a playoff team in weeks 15-17."""
    if snap.week <= lr.REG_WEEKS:
        return True
    order = sorted(snap.teams, key=lambda t: -(t.wins * 1e6 + t.points_for))
    return str(k) in {t.team_id for t in order[:lr.PLAYOFF_TEAMS]}


def engine_mover(k, bar=False, confirm=True, log=None):
    def f(week, snap):
        s = snap()
        if not alive(s, k):
            return []
        e = TitleEngine(s, cfg, n_sims=SIMS, confirm=confirm, confirm_sims=SIMS)
        for m in e.moves(5):
            if m.verdict != "claim" or m.how or sanity.move_problems(s, m.add, m.drop):
                continue
            above = lr._value(m.drop) > lr._value(m.add)
            if log is not None and above:
                log.append(week)
            if bar and above:
                continue
            return [(m.add, m.drop)]
        return []
    return f


def trader(k, season, rng, log):
    def f(week, snap):
        s = snap()
        h = history[(history["season"] < season) | ((history["season"] == season) & (history["week"] < week))]
        e = TitleEngine(s, cfg, n_sims=SIMS, confirm=True, confirm_sims=SIMS)
        finder = TradeFinder(s, e.model, history=h, check=e.confirmation().model)
        board = finder.find(5)
        u = rng.random()
        if not board.top:
            return None
        t = board.top[0]
        if u >= t.p_accept:
            log.append({"week": week, "declined": True})
            return None
        partner = int(t.partner.team_id)
        drops = {k: [t.my_drop.player_id]} if t.my_drop is not None else {}
        if t.their_drop is not None:
            drops[partner] = [t.their_drop.player_id]
        adds = {k: [t.my_add.player_id]} if t.my_add is not None else {}
        log.append({"week": week, "give": [p.player_id for p in t.give], "get": [p.player_id for p in t.get],
                    "gain": t.gain, "p_accept": t.p_accept})
        return partner, [p.player_id for p in t.give], [p.player_id for p in t.get], drops, adds
    return f


def team_result(r, k, points, values):
    games = [g for g in r.games if k in (g["a"], g["b"])]
    pf = sum(g["score_a"] if g["a"] == k else g["score_b"] for g in games)

    def rest(pid, w, until=lr.LAST_WEEK):
        return sum(points.get((x, pid), 0.0) for x in range(w, until + 1))

    moves = [{**m, "add_pts": rest(m["add"], m["week"]), "drop_pts": rest(m["drop"], m["week"]),
              "add_pts3": rest(m["add"], m["week"], m["week"] + 2), "drop_pts3": rest(m["drop"], m["week"], m["week"] + 2),
              "add_value": values.get((m["week"], m["add"]), 0.0), "drop_value": values.get((m["week"], m["drop"]), 0.0)}
             for m in r.moves if m["team"] == k]
    trades = [{**t, "got_pts": sum(rest(p, t["week"]) for p in t["get"]),
               "gave_pts": sum(rest(p, t["week"]) for p in t["give"])} for t in r.trades if t["team"] == k]
    return {"wins": r.finals["wins"][k], "points": pf, "made": float(k in r.finals["made"]),
            "title": float(r.finals["champion"] == k), "moves": moves, "trades": trades}


rows, t0 = [], time.time()
for season in seasons:
    points = lr.points_by_week(history, season)
    byes = rb.byes(sch, season, list(range(1, 18)))
    per_week = {w: weekly[(season, w)] for w in range(1, 18)}
    values = {(w, p.player_id): lr._value(p) for w, ps in per_week.items() for p in ps}
    for i in range(first, first + n_per):
        seed = 1000 * season + i
        k = i % lr.N_TEAMS
        above: list[int] = []
        for arm in arms:
            kw = {}
            tlog: list[dict] = []
            if arm == "none":
                kw["mover"] = {k: lambda w, s: []}
            elif arm == "engine":
                kw["mover"] = {k: engine_mover(k, log=above)}
            elif arm == "engine_bar":
                if "engine" in arms and not above:
                    continue            # the same league move for move
                kw["mover"] = {k: engine_mover(k, bar=True)}
            elif arm == "engine_quick":
                kw["mover"] = {k: engine_mover(k, confirm=False)}
            elif arm == "trade":
                kw["trader"] = {k: trader(k, season, np.random.default_rng(seed), tlog)}
                kw["trade_weeks"] = TRADE_WEEKS
            ta = time.time()
            r = lr.play(season, seed, per_week, points, byes, cfg, checkpoints=(), win_sims=200, **kw)
            res = team_result(r, k, points, values)
            for t, lg in zip(res["trades"], [x for x in tlog if "give" in x]):
                t.update(gain=lg["gain"], p_accept=lg["p_accept"])
            rows.append({"season": season, "seed": seed, "team": k, "arm": arm, "secs": time.time() - ta,
                         "offers_declined": sum(1 for x in tlog if "declined" in x), **res})
        pd.DataFrame(rows).to_parquet(out_path)
        print(f"{season} league {i}: {len(rows)} rows, {time.time() - t0:.0f}s", flush=True)
pd.DataFrame(rows).to_parquet(out_path)
print("finished", len(rows), f"{time.time() - t0:.0f}s", flush=True)

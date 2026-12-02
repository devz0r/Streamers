"""Head-to-head on replayed leagues: lineups set by win chance against the best projected.

    python scripts/h2h_lineups.py WEEKLY_CACHE OUT.parquet LEAGUES_PER_SEASON   # then scripts/h2h_lineups_score.py OUT.parquet

WEEKLY_CACHE: grade_league_odds.weekly_projections (2022-2025 walk-forward). Each league is played twice from
one seed (the same draft): one team (seed mod 10) sets its regular-season lineups with lineup.optimise against
that week's opponent, or starts the best projected; every other team starts the best projected both times.
DECISIONS.md, "Head-to-head: lineups".
"""
import os, sys, pickle, logging, warnings, time
sys.path[:0] = ["src", "scripts"]; warnings.filterwarnings("ignore"); logging.disable(logging.WARNING)
os.environ.setdefault("STREAMER_CREDIT_FREE", "1")
import numpy as np, pandas as pd
from streamer.config import get_config
from streamer.roster import league_replay as lr, ros_backtest as rb, lineup
from streamer.roster.projections import load_history
from streamer.roster.lineup import use_profile

cfg = get_config().for_profile("espn"); use_profile(cfg)
weekly = pickle.load(open(sys.argv[1], "rb")); n_per = int(sys.argv[3]); first = int(sys.argv[4]) if len(sys.argv) > 4 else 0
history = load_history(cfg); sch = pd.read_parquet(cfg.raw_dir / "schedules.parquet")
SIMS = int(os.environ.get("OPT_SIMS", "4000"))


def choose(week, roster, opp_lineup):
    plays = [p for p in roster if lr._plays(p)]
    try:
        opt = lineup.optimise(plays, lr.SLOTS, list(opp_lineup), n_sims=SIMS, opponent_mode="ideal")
        out = [p for _s, p in opt.best_win.flat()]
        base = lr.best_lineup(roster, lr.SLOTS)
        DIFF.append(int({p.player_id for p in out} != {p.player_id for p in base}))
        return out if out else base
    except Exception as exc:  # noqa: BLE001
        print("optimise failed:", type(exc).__name__, exc, flush=True)
        return lr.best_lineup(roster, lr.SLOTS)


rows, t0 = [], time.time()
DIFF = []
out_path = sys.argv[2]
for season in (2022, 2023, 2024, 2025):
    points = lr.points_by_week(history, season)
    byes = rb.byes(sch, season, list(range(1, 18)))
    per_week = {w: weekly[(season, w)] for w in range(1, 18)}
    for i in range(first, first + n_per):
        seed = 1000 * season + i
        k = i % lr.N_TEAMS
        res = {}
        for arm, ch in (("projection", None), ("win chance", {k: choose})):
            r = lr.play(season, seed, per_week, points, byes, cfg, checkpoints=(), chooser=ch, win_sims=500)
            games = [g for g in r.games if k in (g["a"], g["b"])]
            pf = sum(g["score_a"] if g["a"] == k else g["score_b"] for g in games)
            res[arm] = {"wins": r.finals["wins"][k], "points": pf, "made": float(k in r.finals["made"]),
                        "title": float(r.finals["champion"] == k)}
        n_diff, DIFF[:] = sum(DIFF), []
        rows.append({"season": season, "seed": seed, "team": k, "weeks_changed": n_diff,
                     **{f"{a}_{m}": v for a, d in res.items() for m, v in d.items()}})
        if len(rows) % 5 == 0:
            pd.DataFrame(rows).to_parquet(out_path)
            print(f"{season} league {i}: {len(rows)} done, {time.time() - t0:.0f}s", flush=True)
pd.DataFrame(rows).to_parquet(out_path)
print("finished", len(rows), f"{time.time() - t0:.0f}s", flush=True)

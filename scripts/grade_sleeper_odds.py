"""Grade the season model's P(playoffs) and P(title) on real leagues: the Sleeper archive.

    python scripts/grade_sleeper_odds.py ARCHIVE_DIR [--map players.json] [--weekly weekly.pkl] [--per-season N]

For a sample of archived leagues (no superflex, a 14-week regular season), at weeks 4, 7, 10 and 13: each team's
roster that week, its record and points so far, and the rest of the real schedule, priced by ``SeasonModel`` on
the walk-forward projections of that week (``grade_league_odds.weekly_projections``: games before the week only),
every unrostered player a free agent. Graded against who really made the playoffs and won (the archive's final
finish), beside a baseline that knows only the standings (every game left a coin flip,
``league_replay.coin_flip_odds``). Brier score and log loss, by week and by season; calibration. Projections are
full PPR; leagues scored otherwise are graded too and reported apart. Defences and kickers are left out (the
replay has no projections for them), so every team is short the same starters. Aggregates only.
DECISIONS.md, "Grading the season odds on real leagues (Sleeper)".
"""
from __future__ import annotations

import argparse
import copy
import json
import logging
import os
import sys
import time
import warnings
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "src"), str(Path(__file__).resolve().parent)]
warnings.filterwarnings("ignore")
logging.disable(logging.WARNING)
os.environ.setdefault("STREAMER_CREDIT_FREE", "1")

import numpy as np
import pandas as pd

CHECKPOINTS = (4, 7, 10, 13)
REG = 14
SLOT_MAP = {"QB": "QB", "RB": "RB", "WR": "WR", "TE": "TE", "FLEX": "FLEX", "WRRB_FLEX": "FLEX", "REC_FLEX": "FLEX"}


def slots_of(text: str) -> tuple[dict[str, int], int]:
    slots: dict[str, int] = {}
    bench = 0
    for s in str(text).split(","):
        if s == "BN":
            bench += 1
        elif s in SLOT_MAP:
            slots[SLOT_MAP[s]] = slots.get(SLOT_MAP[s], 0) + 1
    return slots, bench


def schedule_of(w: pd.DataFrame, ix: dict[int, int]) -> list[tuple[int, int, int]]:
    out = []
    for (week, mid), g in w[w.matchup_id.notna() & (w.week <= REG)].groupby(["week", "matchup_id"]):
        r = [ix[x] for x in g.roster_id if x in ix]
        if len(r) == 2:
            out.append((int(week), r[0], r[1]))
    return out


def grade_league(lg, teams: pd.DataFrame, w: pd.DataFrame, weekly: dict, smap: dict, cfg, n_sims: int, rng) -> list[dict]:
    from streamer.roster import league_replay as lr
    from streamer.roster.season import SeasonModel

    slots, bench = slots_of(lg.slots)
    if not slots.get("QB") or "SUPER_FLEX" in str(lg.slots):
        return []
    ids = sorted(int(x) for x in teams.roster_id)
    ix = {r: i for i, r in enumerate(ids)}
    n = len(ids)
    sched = schedule_of(w, ix)
    if len({wk for wk, _a, _b in sched}) < REG:
        return []
    fin = dict(zip(teams.roster_id.astype(int), teams.finish))
    made = np.array([not pd.isna(fin.get(r)) for r in ids], float)
    champ = np.array([fin.get(r) == 1 for r in ids], float)
    if made.sum() != int(lg.playoff_teams) or champ.sum() != 1:
        return []
    fmt = lr.LeagueFormat(n_teams=n, slots=tuple(slots.items()), bench=bench, reg_weeks=REG,
                          playoff_teams=int(lg.playoff_teams), reseed=False)
    out = []
    for cp in CHECKPOINTS:
        rows = {p.player_id: p for p in weekly.get((int(lg.season), cp), [])}
        if not rows:
            continue
        now = w[w.week == cp]
        before = w[w.week < cp]
        wins, losses, pts = np.zeros(n), np.zeros(n), np.zeros(n)
        for (week, a, b) in sched:
            if week >= cp:
                continue
            sa = before[(before.week == week) & (before.roster_id == ids[a])].points.sum()
            sb = before[(before.week == week) & (before.roster_id == ids[b])].points.sum()
            wins[a] += (sa > sb) + 0.5 * (sa == sb)
            wins[b] += (sb > sa) + 0.5 * (sa == sb)
            losses[a] += sa < sb
            losses[b] += sb < sa
        for r in before.itertuples():
            if r.roster_id in ix and r.week <= REG:
                pts[ix[r.roster_id]] += float(r.points or 0.0)
        rosters, owned, listed = [], set(), []
        for rid in ids:
            got = now[now.roster_id == rid]
            players = str(got.players.iloc[0]).split(",") if len(got) else []
            listed.append(sum(1 for sid in players if sid.isdigit()))
            mine = []
            for sid in players:
                g = smap.get(sid)
                if g in rows and g not in owned:
                    mine.append(copy.copy(rows[g]))
                    owned.add(g)
            rosters.append(mine)
        free = [p for g, p in rows.items() if g not in owned and p.position in lr.NEEDS]
        waiver = sorted(range(n), key=lambda t: (wins[t], pts[t]))
        snap = lr.snapshot(int(lg.season), cp, rosters, free, wins, losses, pts, waiver, sched, slots=slots, fmt=fmt)
        model = SeasonModel(snap, cfg, n_sims=n_sims, seed=int(rng.integers(1 << 30)))
        odds = model.odds()
        base_po, base_title = lr.coin_flip_odds(model, rng)
        for i in range(n):
            out.append({"season": int(lg.season), "league": lg.league, "week": cp, "teams": n,
                        "ppr": float(lg.rec) == 1.0, "p_playoffs": float(odds.p_playoffs[i]),
                        "p_title": float(odds.p_title[i]), "base_playoffs": float(base_po[i]),
                        "base_title": float(base_title[i]), "made": made[i], "won": champ[i],
                        "rostered": len(rosters[i]), "listed": listed[i]})
    return out


def brier(p, y):
    return float(np.mean((np.asarray(p) - np.asarray(y)) ** 2))


def logloss(p, y, eps=1e-3):
    p = np.clip(np.asarray(p, float), eps, 1 - eps)
    y = np.asarray(y, float)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


def report(d: pd.DataFrame) -> None:
    for what, p, b, y in (("P(playoffs)", "p_playoffs", "base_playoffs", "made"), ("P(title)", "p_title", "base_title", "won")):
        print(f"\n{what}: {d.league.nunique()} leagues, {len(d)} team-checkpoints")
        print(f"  all: Brier model {brier(d[p], d[y]):.4f}, standings-only {brier(d[b], d[y]):.4f}; "
              f"log loss model {logloss(d[p], d[y]):.4f}, standings-only {logloss(d[b], d[y]):.4f}")
        for key in ("week", "season", "ppr"):
            for k, g in d.groupby(key):
                bm, bb = brier(g[p], g[y]), brier(g[b], g[y])
                print(f"    {key} {k}: Brier {bm:.4f} vs {bb:.4f} ({(bb - bm) / bb:+.1%}), "
                      f"log loss {logloss(g[p], g[y]):.4f} vs {logloss(g[b], g[y]):.4f}")
        by = d.groupby("season").apply(lambda g: brier(g[p], g[y]) < brier(g[b], g[y]))
        print(f"    model better in {int(by.sum())} of {len(by)} seasons")
        edges = [0, .05, .15, .3, .5, .7, .85, .95, 1.0001] if y == "made" else [0, .02, .05, .1, .2, .35, 1.0001]
        for lo, hi in zip(edges, edges[1:]):
            g = d[(d[p] >= lo) & (d[p] < hi)]
            if len(g):
                print(f"    said {lo:.0%}-{min(hi, 1):.0%}: n {len(g):>5}, said {g[p].mean():6.1%}, happened {g[y].mean():6.1%}")


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("archive")
    ap.add_argument("--map")
    ap.add_argument("--weekly")
    ap.add_argument("--per-season", type=int, default=int(os.environ.get("ODDS_PER_SEASON", "250")))
    ap.add_argument("--sims", type=int, default=2000)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    from fit_breakout_chase import _sleeper_map
    from grade_league_odds import weekly_projections

    from streamer.config import get_config
    from streamer.roster.lineup import use_profile

    cfg = get_config().for_profile("espn")
    use_profile(cfg)
    d = Path(a.archive)
    leagues = pd.read_parquet(d / "leagues.parquet")
    teams = pd.read_parquet(d / "teams.parquet")
    weeks = pd.read_parquet(d / "weeks.parquet", columns=["season", "league", "week", "roster_id", "matchup_id", "points", "players"])
    ok = leagues[(~leagues.superflex) & (leagues.playoff_week_start == REG + 1)]
    rng = np.random.default_rng(11)
    pick = pd.concat([g.sample(min(len(g), a.per_season), random_state=5) for _s, g in ok.groupby("season")])
    smap = _sleeper_map(a.map)
    try:
        import nflreadpy as nfl

        ids = nfl.load_ff_playerids().to_pandas()[["sleeper_id", "gsis_id"]].dropna()
        extra = {str(int(float(s))): str(g) for s, g in zip(ids.sleeper_id, ids.gsis_id) if str(g).startswith("00-")}
        print(f"player ids: {len(smap)} from Sleeper, {len(extra)} from nflverse, "
              f"{len(set(extra) - set(smap))} only in nflverse", flush=True)
        smap = {**extra, **smap}
    except Exception as exc:  # noqa: BLE001
        print(f"nflverse ids not loaded: {type(exc).__name__}", flush=True)
    weekly = weekly_projections(cfg, a.weekly)
    tw = {k: g for k, g in teams.groupby(["season", "league"])}
    ww = {k: g for k, g in weeks[weeks.league.isin(set(pick.league))].groupby(["season", "league"])}
    rows, t0 = [], time.time()
    for i, lg in enumerate(pick.itertuples()):
        key = (lg.season, lg.league)
        if key in tw and key in ww:
            try:
                rows += grade_league(lg, tw[key], ww[key], weekly, smap, cfg, a.sims, rng)
            except Exception as exc:  # noqa: BLE001 - one odd league must not stop the grade
                print(f"league skipped: {type(exc).__name__}", flush=True)
        if (i + 1) % 50 == 0:
            print(f"{i + 1} of {len(pick)} leagues, {time.time() - t0:.0f}s", flush=True)
    df = pd.DataFrame(rows)
    if a.out:
        df.to_parquet(a.out)
    if df.empty:
        print("nothing graded")
        return 1
    print(f"a team's players: median {df.listed.median():.0f} listed (defences aside), {df.rostered.median():.0f} found "
          f"in the projections ({df.rostered.sum() / max(df.listed.sum(), 1):.0%} of all)")
    if df.rostered.sum() < 0.75 * df.listed.sum():
        print("WARNING: under 75% of rostered players found; the grade below prices short rosters")
    report(df)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

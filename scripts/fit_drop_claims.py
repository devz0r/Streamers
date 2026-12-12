"""How often a dropped player is picked up by another team (Sleeper archive).

    python scripts/fit_drop_claims.py ARCHIVE_DIR [--map players.json]

Every drop by waiver or free-agent move in a redraft league of the archive:
was the player on another team's roster for that week's games or the next
week's? By position (QB, RB, WR, TE, K, DEF) and by how widely he was rostered
across the archive's leagues that week -- the same kind of number as the
platform's "% rostered" the engine reads live. Fits, per position, the chance
another team takes him as a logistic curve in that share, held out by season,
against what the engine assumed (``CLAIM_INTEREST_BY_POS`` per rival for
skill players; nobody for a defence or kicker). Also by phase: the regular
season, its last three weeks, the playoff weeks. Aggregates only; runs as the
``sleeper-analysis`` workflow. DECISIONS.md, "A dropped player's next team".
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

POS = ("QB", "RB", "WR", "TE", "K", "DEF")
ENGINE = {"QB": 0.01, "RB": 0.12, "WR": 0.09, "TE": 0.06}          # per active rival, before this fit
BINS = (0.0, 0.05, 0.15, 0.30, 0.50, 0.75, 1.01)


def positions(path: str | None) -> dict[str, str]:
    if path and Path(path).exists():
        raw = json.loads(Path(path).read_text())
    else:
        import requests

        raw = requests.get("https://api.sleeper.app/v1/players/nfl", timeout=60).json()
    return {str(k): str(v.get("position") or "") for k, v in raw.items() if v}


def rosters(weeks: pd.DataFrame) -> dict[tuple, dict[str, int]]:
    """(season, league, week) -> player -> roster id, for that week's games."""
    out: dict[tuple, dict[str, int]] = {}
    for r in weeks.itertuples(index=False):
        d = out.setdefault((r.season, r.league, r.week), {})
        if isinstance(r.players, str) and r.players:
            for p in r.players.split(","):
                d[p] = int(r.roster_id)
    return out


def events(t: dict[str, pd.DataFrame], pos: dict[str, str]) -> pd.DataFrame:
    lg, wk, mv = t["leagues"], t["weeks"], t["moves"]
    on = rosters(wk)
    # Share of the archive's leagues (with lineups that week) rostering each player.
    n_leagues = wk.groupby(["season", "week"]).league.nunique()
    owned: dict[tuple, dict[str, float]] = {}
    for (season, week), g in wk.groupby(["season", "week"]):
        cnt: dict[str, set] = {}
        for r in g.itertuples(index=False):
            if isinstance(r.players, str) and r.players:
                for p in r.players.split(","):
                    cnt.setdefault(p, set()).add(r.league)
        n = n_leagues[(season, week)]
        owned[(season, week)] = {p: len(s) / n for p, s in cnt.items()}
    info = lg.set_index(["season", "league"])
    drops = mv[(mv.kind == "drop") & mv.type.isin(["waiver", "free_agent"])]
    rows = []
    for r in drops.itertuples(index=False):
        key = (r.season, r.league)
        if key not in info.index:
            continue
        L = info.loc[key]
        w = int(r.week)
        now, nxt = on.get((r.season, r.league, w)), on.get((r.season, r.league, w + 1))
        if not now or not nxt:
            continue
        p = str(r.player)
        position = pos.get(p, "")
        if position not in POS:
            continue
        taken = any(t_ is not None and t_ != r.roster_id for t_ in (now.get(p), nxt.get(p)))
        start = int(L.playoff_week_start or 15)
        phase = "playoffs" if w >= start else "late" if w >= start - 3 else "early"
        rows.append({"season": int(r.season), "league": r.league, "week": w, "position": position,
                     "owned": owned.get((r.season, w - 1), owned.get((r.season, w), {})).get(p, 0.0),
                     "teams": int(L.teams), "phase": phase, "faab": int(L.waiver_type) == 2, "taken": taken})
    return pd.DataFrame(rows)


def logistic(x: np.ndarray, a: float, b: float) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-(a + b * x)))


def fit(d: pd.DataFrame) -> tuple[float, float]:
    """Logistic in ownership share, by Newton steps on the log likelihood."""
    x, y = d["owned"].to_numpy(float), d["taken"].to_numpy(float)
    a, b = 0.0, 0.0
    for _ in range(50):
        p = logistic(x, a, b)
        g = np.array([np.sum(y - p), np.sum((y - p) * x)])
        w = p * (1 - p)
        h = np.array([[np.sum(w), np.sum(w * x)], [np.sum(w * x), np.sum(w * x * x)]]) + 1e-6 * np.eye(2)
        step = np.linalg.solve(h, g)
        a, b = a + step[0], b + step[1]
        if np.abs(step).max() < 1e-8:
            break
    return float(a), float(b)


def log_loss(p: np.ndarray, y: np.ndarray) -> float:
    p = np.clip(p, 1e-4, 1 - 1e-4)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


def engine_said(d: pd.DataFrame, pos: str) -> np.ndarray:
    """The engine before this fit: each of the other teams claims with its
    breakout rate times 0.6 activity; a defence or kicker, nobody."""
    rate = ENGINE.get(pos, 0.0) * 0.6
    return 1.0 - (1.0 - rate) ** (d["teams"].to_numpy() - 1)


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("archive")
    ap.add_argument("--map")
    a = ap.parse_args(argv)
    d = Path(a.archive)
    t = {k: pd.read_parquet(d / f"{k}.parquet") for k in ("leagues", "weeks", "moves")}
    ev = events(t, positions(a.map))
    print(f"{len(t['leagues'])} leagues; {len(ev)} drops with the next week's rosters known")
    print("taken by another team within a week, by position and how widely he was rostered that week:")
    ev["bin"] = pd.cut(ev["owned"], BINS, right=False)
    tab = ev.pivot_table(index="position", columns="bin", values="taken", aggfunc=["mean", "size"], observed=False)
    print(tab["mean"].round(2).to_string())
    print(tab["size"].to_string())
    print("\nby phase (all positions):")
    print(ev.groupby(["phase", "position"]).taken.agg(["mean", "size"]).round(3).unstack(0).to_string())
    print("\nlogistic in ownership share, per position (a, b), held out by season:")
    fits = {}
    for pos, g in ev.groupby("position"):
        folds = []
        for s in sorted(g.season.unique()):
            tr, te = g[g.season != s], g[g.season == s]
            if len(te) < 30 or len(tr) < 100:
                continue
            ab = fit(tr)
            y = te["taken"].to_numpy(float)
            folds.append((s, log_loss(engine_said(te, pos), y), log_loss(logistic(te["owned"].to_numpy(), *ab), y),
                          log_loss(np.full(len(te), tr["taken"].mean()), y)))
        ab = fit(g)
        fits[pos] = ab
        f = pd.DataFrame(folds, columns=["season", "engine", "fit", "flat"])
        print(f"  {pos}: n={len(g)}, taken {g.taken.mean():.0%}; a={ab[0]:+.3f} b={ab[1]:+.3f} "
              f"(at 10% owned {logistic(np.array([0.1]), *ab)[0]:.0%}, 50% {logistic(np.array([0.5]), *ab)[0]:.0%}, "
              f"90% {logistic(np.array([0.9]), *ab)[0]:.0%}); held-out log loss engine {f.engine.mean():.4f}, "
              f"flat {f.flat.mean():.4f}, fit {f.fit.mean():.4f}; fit better than the engine in "
              f"{int((f.fit < f.engine).sum())} of {len(f)}, than flat in {int((f.fit < f.flat).sum())} of {len(f)}")
    print("\nFITS " + json.dumps({k: [round(v[0], 4), round(v[1], 4)] for k, v in fits.items()}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

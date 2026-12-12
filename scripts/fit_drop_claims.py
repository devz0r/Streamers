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


def players(path: str | None) -> dict:
    if path and Path(path).exists():
        return json.loads(Path(path).read_text())
    import requests

    return requests.get("https://api.sleeper.app/v1/players/nfl", timeout=60).json()


def positions(raw: dict) -> dict[str, str]:
    return {str(k): str(v.get("position") or "") for k, v in raw.items() if v}


def form(stats: pd.DataFrame | None, raw: dict) -> dict[tuple, dict]:
    """(season, rec) -> {(sleeper id, week): (rank at his position by points
    a game before that week, games before, played the week before)}: how good
    he has been and whether he is playing, on the league's scoring for catches."""
    if stats is None or stats.empty:
        return {}
    gs2sl = {}
    for k, v in raw.items():
        if v and v.get("gsis_id"):
            gs2sl.setdefault(str(v["gsis_id"]).strip(), str(k))
    st = stats[stats["position"].isin(["QB", "RB", "WR", "TE"])].copy()
    st["sl"] = st["player_id"].map(gs2sl)
    st = st.dropna(subset=["sl"])
    out = {}
    for season, s in st.groupby("season"):
        for rec in (0.0, 0.5, 1.0):
            pts = s["fantasy_points"] + rec * s["receptions"].fillna(0)
            g = s.assign(pts=pts)[["sl", "position", "week", "pts"]]
            table = {}
            for week in range(2, 19):
                before = g[g["week"] < week]
                agg = before.groupby(["sl", "position"]).pts.agg(["mean", "size"]).reset_index()
                agg = agg[agg["size"] >= 2]
                agg["rank"] = agg.groupby("position")["mean"].rank(ascending=False, method="first")
                prev = set(g.loc[g["week"] == week - 1, "sl"])
                for r in agg.itertuples(index=False):
                    table[(r.sl, week)] = (int(r.rank), int(r.size), r.sl in prev)
            out[(int(season), rec)] = table
    return out


def starting_spots(slots: str, position: str) -> float:
    """Starting spots a team has at the position (a flex counted half)."""
    s = (slots or "").split(",")
    n = s.count(position)
    if position == "QB":
        n += s.count("SUPER_FLEX")
    if position in ("RB", "WR"):
        n += 0.5 * s.count("FLEX") + 0.5 * s.count("REC_FLEX") * (position == "WR")
    if position == "TE":
        n += 0.25 * s.count("FLEX")
    return max(n, 1.0)


def rosters(weeks: pd.DataFrame) -> dict[tuple, dict[str, int]]:
    """(season, league, week) -> player -> roster id, for that week's games."""
    out: dict[tuple, dict[str, int]] = {}
    for r in weeks.itertuples(index=False):
        d = out.setdefault((r.season, r.league, r.week), {})
        if isinstance(r.players, str) and r.players:
            for p in r.players.split(","):
                d[p] = int(r.roster_id)
    return out


def events(t: dict[str, pd.DataFrame], pos: dict[str, str], fm: dict | None = None) -> pd.DataFrame:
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
        f = (fm or {}).get((int(r.season), float(L.rec)), {}).get((p, w))
        spots = starting_spots(L.slots, position) * int(L.teams)
        starter = bool(f) and f[0] <= spots
        healthy = bool(f) and f[2]
        rows.append({"season": int(r.season), "league": r.league, "week": w, "position": position,
                     "known": bool(f), "starter": starter, "healthy": healthy,
                     "rank_frac": (f[0] / spots) if f else np.nan,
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


FEATURES = ["owned", "starter", "healthy", "star"]


def design(d: pd.DataFrame) -> np.ndarray:
    star = (d["starter"] & d["healthy"]).astype(float)
    return np.column_stack([np.ones(len(d)), d["owned"].to_numpy(float), d["starter"].astype(float),
                            d["healthy"].astype(float), star])


def fit_multi(d: pd.DataFrame, ridge: float = 1.0) -> np.ndarray:
    """Logistic on owned, starter, healthy and starter-and-healthy (Newton,
    a small ridge so a rare cell cannot run away)."""
    X, y = design(d), d["taken"].to_numpy(float)
    b = np.zeros(X.shape[1])
    for _ in range(60):
        p = 1.0 / (1.0 + np.exp(-(X @ b)))
        g = X.T @ (y - p) - ridge * np.r_[0.0, b[1:]]
        H = (X * (p * (1 - p))[:, None]).T @ X + ridge * np.diag(np.r_[1e-6, np.ones(len(b) - 1)])
        step = np.linalg.solve(H, g)
        b = b + step
        if np.abs(step).max() < 1e-8:
            break
    return b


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
    ap.add_argument("--no-stats", action="store_true")
    a = ap.parse_args(argv)
    d = Path(a.archive)
    t = {k: pd.read_parquet(d / f"{k}.parquet") for k in ("leagues", "weeks", "moves")}
    raw = players(a.map)
    stats = None
    if not a.no_stats:
        import nflreadpy as nfl

        seasons = sorted(int(x) for x in t["leagues"]["season"].unique())
        stats = nfl.load_player_stats(seasons).to_pandas()
        stats = stats[stats["season_type"] == "REG"]
    ev = events(t, positions(raw), form(stats, raw))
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
    skill = ev[ev.position.isin(["QB", "RB", "WR", "TE"]) & ev.known]
    if skill.empty:
        print("\nno weekly stats read: the starter split is skipped")
        print("\nFITS " + json.dumps({k: [round(v[0], 4), round(v[1], 4)] for k, v in fits.items()}))
        return 0
    print(f"\nskill drops with a record this season: {len(skill)} of {int(ev.position.isin(['QB','RB','WR','TE']).sum())}")
    print("taken within a week, by producing like a starter (points a game ranked inside the league's starting spots) "
          "and playing the week before:")
    print(skill.groupby(["position", "starter", "healthy"]).taken.agg(["mean", "size"]).round(3).unstack([1, 2]).to_string())
    print("by how far inside the starting spots (rank / spots), healthy only:")
    h = skill[skill.healthy].assign(band=lambda x: pd.cut(x.rank_frac, [0, 0.25, 0.5, 0.75, 1.0, 1.5, 3, 99]))
    print(h.groupby(["position", "band"], observed=True).taken.agg(["mean", "size"]).round(3).unstack(0).to_string())
    print("\nowned + starter + healthy + both, against owned alone, held out by season:")
    multi = {}
    for pos, g in skill.groupby("position"):
        folds = []
        for s_ in sorted(g.season.unique()):
            tr, te = g[g.season != s_], g[g.season == s_]
            if len(te) < 30 or len(tr) < 100:
                continue
            y = te["taken"].to_numpy(float)
            one = logistic(te["owned"].to_numpy(), *fit(tr))
            b = fit_multi(tr)
            many = 1.0 / (1.0 + np.exp(-(design(te) @ b)))
            star = (te.starter & te.healthy).to_numpy()
            folds.append((s_, log_loss(one, y), log_loss(many, y),
                          log_loss(one[star], y[star]) if star.any() else np.nan,
                          log_loss(many[star], y[star]) if star.any() else np.nan))
        f = pd.DataFrame(folds, columns=["season", "owned", "multi", "owned_star", "multi_star"])
        b = fit_multi(g)
        multi[pos] = [round(float(x), 4) for x in b]
        print(f"  {pos}: coefficients (intercept, owned, starter, healthy, both) {multi[pos]}; held-out log loss "
              f"{f.owned.mean():.4f} -> {f.multi.mean():.4f}, better in {int((f.multi < f.owned).sum())} of {len(f)}; "
              f"healthy starters only {f.owned_star.mean():.4f} -> {f.multi_star.mean():.4f}")
    print("MULTI " + json.dumps(multi))
    print("\nFITS " + json.dumps({k: [round(v[0], 4), round(v[1], 4)] for k, v in fits.items()}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

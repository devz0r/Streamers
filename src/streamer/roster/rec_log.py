"""Every recommendation the page makes, logged and graded on what happened.

Each build writes, for every team whose tabs it builds (yours and the
"Viewing as" views), one row per recommendation to
``results/<profile>/rec_log.parquet``:

- ``move``: a waiver move from the title engine (add, drop, verdict, the
  stated gain in title odds -- or in win chance over the games left in
  spoiler mode -- and its noise);
- ``pickup``: a free agent for this week's game (gain in this week's P(win));
- ``stream``: a defence or kicker ranked above the one you start;
- ``lineup``: a starter the lineup tab puts in over the one you have set.

Each row also carries ``p_hit``: the season simulation's own chance that the
player added (or started) outscores the one he replaces over the next
``p_weeks`` weeks, so the stated chances can be graded too.

:func:`grade` scores the rows on real points: for each team, week and kind,
the last run before the players' kickoff (the advice the page was giving when
it could still be followed), the points edge of the add over the drop over 1
and 3 weeks and the rest of the season (missed games and byes score 0, as
they do on a roster), hits and misses by kind and verdict, whether ``p_hit``
is honest, and the biggest hits and misses. ``scripts/grade_recommendations.py``
prints it. Names and numbers only. DECISIONS.md, "Every recommendation, graded".
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd

from ..config import Config
from ..teams import normalize_team
from . import deadlines

log = logging.getLogger(__name__)

FILE = "rec_log.parquet"
#: Weeks ahead the stated chance of a hit is read over (fewer when the season has fewer left).
P_WEEKS = 3
UNITS = ("K", "DST", "D/ST")
#: Horizons graded, in weeks from the week the advice was for (None: through the latest played week).
HORIZONS = {"1 week": 1, "3 weeks": 3, "rest": None}


def path(cfg: Config) -> Path:
    return cfg.results_dir / FILE


def _pid(p) -> str | None:
    return None if p is None else str(p.player_id)


def _side(prefix: str, p) -> dict:
    if p is None:
        return {f"{prefix}_id": None, f"{prefix}_nfl": None, f"{prefix}_name": None,
                f"{prefix}_pos": None, f"{prefix}_team": None}
    return {f"{prefix}_id": str(p.player_id), f"{prefix}_nfl": getattr(p, "nfl_id", None),
            f"{prefix}_name": p.name, f"{prefix}_pos": p.position, f"{prefix}_team": p.team}


def _kickoff(*players) -> str | None:
    ts = [str(p.kickoff) for p in players if p is not None and getattr(p, "kickoff", None)]
    limits = list(map(deadlines.utc, ts))
    if any(pd.isna(t) for t in limits):
        return "invalid"
    return min(limits).isoformat() if limits else None


def p_hit(model, add, drop, week: int, weeks: int = P_WEEKS) -> tuple[float | None, int]:
    """The simulation's chance ``add`` outscores ``drop`` over the next
    ``weeks`` weeks from ``week`` (a tie half; no drop: he scores at all),
    and how many weeks that was read over."""
    if model is None or add is None:
        return None, 0
    pid = getattr(model, "pid", {})
    cols = [k for k, w in enumerate(getattr(model, "weeks", [])) if week <= w < week + weeks]
    if not cols or str(add.player_id) not in pid or (drop is not None and str(drop.player_id) not in pid):
        return None, 0
    sc = model.futures.scores                                            # (sims, players, weeks)
    a = sc[:, pid[str(add.player_id)], :][:, cols].sum(axis=1)
    b = sc[:, pid[str(drop.player_id)], :][:, cols].sum(axis=1) if drop is not None else np.zeros_like(a)
    return float(np.mean(a > b) + 0.5 * np.mean(a == b)), len(cols)


def rows(snapshot, report, model=None, light: bool = False, mine: bool = True,
         now: datetime | None = None) -> list[dict]:
    """The recommendations on one team's tabs, as log rows."""
    stamp = (now or datetime.now(UTC)).isoformat()
    week = int(snapshot.week)
    team = snapshot.my_team
    base = {"season": int(snapshot.season), "week": week, "team_id": str(team.team_id), "team": team.name,
            "mine": bool(mine), "light": bool(light), "objective": getattr(report, "objective", "title"),
            "logged_at": stamp}
    out: list[dict] = []

    def add_row(kind: str, add, drop, **kw) -> None:
        if any(p is not None and (p.locked or p.actual_points is not None) for p in (add, drop)):
            return
        p, n = p_hit(model, add, drop, week, 1 if kind in ("stream", "lineup", "pickup") else P_WEEKS)
        out.append({**base, "kind": kind, **_side("add", add), **_side("drop", drop),
                    "kickoff": _kickoff(add, drop), "p_hit": p, "p_weeks": n, "verdict": "", "gain": None,
                    "noise": None, "p_base": None, "p_now": None, "toss_up": False, "how": "", **kw})

    for m in getattr(report, "title_moves", None) or []:
        add_row("move", m.add, m.drop, verdict=str(m.verdict), gain=float(m.gain_now), noise=float(m.noise),
                p_base=float(m.p_base), p_now=float(m.p_now), toss_up=len(m.drop_options or []) > 1,
                how=str(m.how or ""))
    for o in getattr(report, "pickups", None) or []:
        add_row("pickup", o.player, o.drop, verdict="cover" if o.cover is not None else "start",
                gain=float(o.win_probability - o.base), noise=float(o.noise), p_base=float(o.base),
                p_now=float(o.win_probability))
    for pos, opts in (getattr(report, "streams", None) or {}).items():
        if not opts:
            continue
        cur = next((o for o in opts if o.current), None)
        top = opts[0]
        if cur is None or top.current:
            continue
        add_row("stream", top.player, cur.player, verdict=str(pos), gain=float(top.win_probability - cur.win_probability),
                noise=float(top.noise), p_base=float(cur.win_probability), p_now=float(top.win_probability))
    opt = getattr(report, "optimisation", None)
    if opt is not None and opt.current is not None:
        gain = float(opt.best_win.win_probability - opt.current.win_probability)
        for slot, benched, started in opt.changes or []:
            add_row("lineup", started, benched, verdict=str(slot), gain=gain,
                    p_base=float(opt.current.win_probability), p_now=float(opt.best_win.win_probability))
    return out


def record(cfg: Config, snapshot, report, model=None, light: bool = False, mine: bool = True,
           now: datetime | None = None) -> int:
    """Keep earlier runs through same-day refreshes across staggered kickoffs."""
    new = pd.DataFrame(rows(snapshot, report, model, light, mine, now))
    if new.empty:
        return 0
    games, weeks = deadlines.calendar(cfg, snapshot.season)
    new = _cutoffs(new, {w: k for w, (k, _) in weeks.items()}, games, writing=True)
    if new.empty:
        return 0
    new["kickoff"] = new["_d"].map(lambda t: t.isoformat())
    new = new.drop(columns=["_d", "_t"])
    p = path(cfg)
    old = pd.read_parquet(p) if p.exists() else pd.DataFrame()
    out = pd.concat([old, new], ignore_index=True).drop_duplicates(
        ["season", "week", "team_id", "kind", "add_id", "drop_id", "logged_at"])
    p.parent.mkdir(parents=True, exist_ok=True)
    out.to_parquet(p, index=False)
    return len(new)


# -- grading ---------------------------------------------------------------

def _cutoffs(df, kickoffs, games, writing=False):
    df = df.copy()
    df["_t"] = pd.to_datetime(df.logged_at.map(deadlines.utc), utc=True)
    limits = []
    for row in df.itertuples():
        cuts = [deadlines.utc(row.kickoff)] if pd.notna(row.kickoff) else []
        if games is not None:
            for side in ("add", "drop"):
                if pd.isna(getattr(row, side + "_id")):
                    continue
                team = normalize_team(getattr(row, side + "_team"))
                game = games.get((row.week, team))
                if game:
                    cuts.append(pd.NaT if writing and game[3] else game[0])
                else:
                    cuts.append(kickoffs.get(row.week))
        if not cuts:
            cuts.append(kickoffs.get(row.week))
        limits.append(min(cuts) if all(pd.notna(t) for t in cuts) else pd.NaT)
    df["_d"] = pd.to_datetime(limits, utc=True)
    return df[df._t < df._d].copy()


def final_rows(df: pd.DataFrame, kickoffs: dict[int, datetime], games=None) -> pd.DataFrame:
    """Grade the last actionable run before both players' deadlines."""
    if df.empty:
        return df
    df = _cutoffs(df, kickoffs, games)
    keep = []
    for _k, g in df.groupby(["season", "week", "team_id", "kind"]):
        runs = np.sort(g["_t"].unique())
        for i, r in g.iterrows():
            d = r["_d"]
            ok = runs[runs < d]
            if len(ok) and r["_t"] == ok[-1]:
                keep.append(i)
    return df.loc[keep].drop(columns=["_t", "_d"]).reset_index(drop=True)


def _id_map(cfg: Config) -> dict[str, str]:
    p = cfg.results_dir / "skill_log.parquet"
    if not p.exists():
        return {}
    d = pd.read_parquet(p, columns=["player_id", "nfl_id"]).dropna()
    return dict(zip(d["player_id"].astype(str), d["nfl_id"].astype(str)))


def outcomes(df: pd.DataFrame, history: pd.DataFrame, units: pd.DataFrame | None, ids: dict[str, str],
             last_week: int) -> pd.DataFrame:
    """Each row's points edge (add less drop) over each horizon that has been
    played in full; NaN where it has not, or a player cannot be found."""
    pts = history.groupby(["player_id", "season", "week"])["fantasy_points_ppr"].sum()
    upts = None
    if units is not None and not units.empty:
        u = units.dropna(subset=["actual_points"])
        upts = u.groupby(["season", "week", "position", "team"])["actual_points"].sum()
    out = df.copy()
    for label, h in HORIZONS.items():
        edges = []
        for r in out.itertuples():
            w0 = int(r.week)
            w1 = last_week if h is None else w0 + h - 1
            if w1 > last_week or (h is None and w1 < w0):
                edges.append(np.nan)
                continue
            weeks = range(w0, w1 + 1)

            def total(prefix: str):
                pid = getattr(r, f"{prefix}_id")
                if pid is None or (isinstance(pid, float) and np.isnan(pid)):
                    return 0.0
                pos = getattr(r, f"{prefix}_pos")
                if pos in UNITS:
                    if upts is None:
                        return np.nan
                    key_pos = "DST" if pos == "D/ST" else pos
                    team = getattr(r, f"{prefix}_team")
                    vals = [upts.get((int(r.season), w, key_pos, team)) for w in weeks]
                    return np.nan if any(v is None for v in vals) else float(sum(vals))
                nfl = getattr(r, f"{prefix}_nfl") or ids.get(str(pid))
                if not nfl:
                    return np.nan
                return float(sum(pts.get((nfl, int(r.season), w), 0.0) for w in weeks))

            a, b = total("add"), total("drop")
            edges.append(a - b)
        out[f"edge_{label}"] = edges
    return out


def summarise(g: pd.DataFrame) -> dict:
    """Hits and misses of a set of graded rows, per horizon."""
    res = {"n": int(len(g))}
    for label in HORIZONS:
        e = g[f"edge_{label}"].dropna()
        if len(e):
            res[label] = {"graded": int(len(e)), "hit": float((e > 0).mean() + 0.5 * (e == 0).mean()),
                          "mean_edge": float(e.mean()), "big_hits": int((e >= 10).sum()),
                          "big_misses": int((e <= -10).sum())}
    return res


def calibration(g: pd.DataFrame) -> list[dict]:
    """The stated chance of a hit against how often it hit, in bands."""
    rows_ = []
    col = np.where(g["p_weeks"] == 1, g["edge_1 week"], np.where(g["p_weeks"] == 3, g["edge_3 weeks"], np.nan))
    d = pd.DataFrame({"p": g["p_hit"], "e": col}).dropna()
    if d.empty:
        return rows_
    d["hit"] = (d["e"] > 0) + 0.5 * (d["e"] == 0)
    for lo, hi in ((0, 0.4), (0.4, 0.5), (0.5, 0.6), (0.6, 0.7), (0.7, 0.8), (0.8, 1.01)):
        b = d[(d["p"] >= lo) & (d["p"] < hi)]
        if len(b):
            rows_.append({"band": f"{lo:.0%}-{min(hi, 1):.0%}", "n": int(len(b)), "said": float(b["p"].mean()),
                          "happened": float(b["hit"].mean())})
    return rows_


def grade(cfg: Config, history: pd.DataFrame | None = None) -> dict:
    """The log graded: per kind and verdict, yours and every team's, the
    stated chance against what happened, and the biggest hits and misses."""
    p = path(cfg)
    if not p.exists():
        return {}
    df = pd.read_parquet(p)
    if df.empty:
        return {}
    from .projections import load_history

    season = int(df["season"].max())
    df = df[df["season"] == season]
    hist = load_history(cfg) if history is None else history
    hist = hist[hist["season"] == season]
    last_week = int(hist["week"].max()) if len(hist) else 0
    upath = cfg.results_dir / "history.parquet"
    units = pd.read_parquet(upath) if upath.exists() else None
    if units is not None:
        units = units[units["season"] == season]
    games, weeks = deadlines.calendar(cfg, season)
    final = final_rows(df, {w: t for w, (t, _) in weeks.items()}, games)
    graded = outcomes(final, hist, units, _id_map(cfg), last_week)
    out = {"season": season, "through_week": last_week, "rows": int(len(graded)), "by": {}, "calibration": {}}
    for (kind, mine), g in graded.groupby(["kind", "mine"]):
        who = "yours" if mine else "other teams"
        out["by"][f"{kind}, {who}"] = summarise(g)
        if kind == "move":
            for v, gv in g.groupby("verdict"):
                out["by"][f"{kind} ({v}), {who}"] = summarise(gv)
    for kind, g in graded.groupby("kind"):
        out["calibration"][kind] = calibration(g)
    big = graded.dropna(subset=["edge_3 weeks"])
    big = big[big["kind"] == "move"]
    if len(big):
        cols = ["week", "team", "verdict", "add_name", "drop_name", "gain", "p_hit", "edge_3 weeks"]
        out["biggest_hits"] = big.nlargest(5, "edge_3 weeks")[cols].to_dict("records")
        out["biggest_misses"] = big.nsmallest(5, "edge_3 weeks")[cols].to_dict("records")
    return out

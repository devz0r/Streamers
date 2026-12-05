"""How hard real managers chase a breakout: fitted on the Sleeper league archive.

    python scripts/fit_breakout_chase.py ARCHIVE_DIR [--map sleeper_players.json]

The title engine prices "wait and claim him when he breaks out" with an
assumed chance that a given rival claims a breakout: ``CLAIM_INTEREST``
(0.35) times the league's activity (the share of teams averaging a pickup a
week, clipped to 0.3-0.9), so that nobody else claims him with chance
``(1 - that) ** (teams - 1)``. Failed claims are never published, but
whether a breakout was on *someone's* roster the next week is exactly "at
least one manager claimed him", which the archive records for 2,000 real
leagues (``data/sleeper_archive.py``).

A breakout here is what every manager saw: a QB/RB/WR/TE on no roster in
his league that week who scored at least ``T`` points in it on the league's
own scoring (several ``T``), and had averaged under 8 a game in that season's
earlier weeks (from obscurity, not a starter back from injury). Outcome: on
a roster for the next week's games. The model ``1 - (1 - c * activity) **
teams`` is fitted for ``c`` on three seasons and scored (log loss) on the
fourth, against today's 0.35, and fitted on all four. Also by position, by
FAAB against rolling waivers, and the share still there two weeks on.

Needs the archive (a ``sleeper-archive`` release), the Sleeper-to-nflverse
id map (Sleeper's ``/players/nfl``; fetched when not given) and nflverse
weekly stats: runs as the ``sleeper-analysis`` workflow (the sandbox reaches
neither Sleeper nor nflverse's downloads). Prints aggregates only.
DECISIONS.md, "How hard managers chase a breakout".
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

SKILL = ("QB", "RB", "WR", "TE")
THRESHOLDS = (15.0, 20.0, 25.0)
OBSCURE = 8.0
GRID = np.round(np.arange(0.005, 1.001, 0.005), 3)


def points(stats: pd.DataFrame, rec: float, pass_td: float) -> pd.Series:
    """Fantasy points on a league's scoring: nflverse's standard points, plus
    ``rec`` a catch, plus the passing touchdown's value over 4."""
    return (stats["fantasy_points"] + rec * stats["receptions"].fillna(0)
            + (pass_td - 4.0) * stats["passing_tds"].fillna(0))


def rostered(weeks: pd.DataFrame) -> dict[tuple, set[str]]:
    """(season, league, week) -> every player on a roster for that week's games."""
    out: dict[tuple, set[str]] = {}
    for r in weeks.itertuples(index=False):
        s = out.setdefault((r.season, r.league, r.week), set())
        if isinstance(r.players, str) and r.players:
            s.update(r.players.split(","))
    return out


def activity(moves: pd.DataFrame, teams: pd.DataFrame) -> dict[tuple, float]:
    """(season, league, week) -> the engine's activity read after that week:
    the share of teams with at least one pickup a week so far, clipped."""
    adds = moves[(moves["kind"] == "add") & moves["type"].isin(["waiver", "free_agent"])]
    cnt = adds.groupby(["season", "league", "roster_id", "week"]).size()
    n_teams = teams.groupby(["season", "league"]).size()
    out = {}
    by_team = cnt.groupby(level=[0, 1, 2]).apply(lambda s: s.droplevel([0, 1, 2]).sort_index().cumsum())
    weeks_of = {}
    for (season, league, rid, week), c in by_team.items():
        weeks_of.setdefault((season, league), {}).setdefault(rid, {})[week] = c
    for (season, league), n in n_teams.items():
        teams_c = weeks_of.get((season, league), {})
        for w in range(1, 18):
            active = 0
            for rid, series in teams_c.items():
                upto = max((c for wk, c in series.items() if wk <= w), default=0)
                active += upto >= w
            out[(season, league, w)] = float(np.clip(active / max(n, 1), 0.3, 0.9))
    return out


def events(leagues: pd.DataFrame, teams: pd.DataFrame, weeks: pd.DataFrame, moves: pd.DataFrame,
           stats: pd.DataFrame, id_map: dict[str, str]) -> pd.DataFrame:
    """One row per breakout: a player on no roster scoring a big week from obscurity."""
    on = rostered(weeks)
    act = activity(moves, teams)
    gs2sl = {}
    for sl, gs in id_map.items():
        gs2sl.setdefault(gs, sl)
    st = stats[stats["position"].isin(SKILL)].copy()
    st["sleeper"] = st["player_id"].map(gs2sl)
    st = st.dropna(subset=["sleeper"])
    rows = []
    for lg in leagues.itertuples(index=False):
        s = st[st["season"] == lg.season].copy()
        if s.empty:
            continue
        s["pts"] = points(s, lg.rec, lg.pass_td)
        s = s.sort_values("week")
        g = s.groupby("sleeper")
        s["before"] = g["pts"].transform(lambda x: x.shift().expanding().mean())
        s["games_before"] = g.cumcount()
        s["prev_pts"] = g["pts"].shift()
        s["prev_week"] = g["week"].shift()
        s["opp"] = s["carries"].fillna(0) + s["targets"].fillna(0)
        s["opp_before"] = g["opp"].transform(lambda x: x.shift().expanding().mean())
        s["prev_opp"] = g["opp"].shift()
        last = (lg.playoff_week_start or 15) - 2
        for r in s[(s["week"] <= last) & (s["pts"] >= min(THRESHOLDS))].itertuples(index=False):
            w = int(r.week)
            now, nxt, nxt2 = on.get((lg.season, lg.league, w)), on.get((lg.season, lg.league, w + 1)), \
                on.get((lg.season, lg.league, w + 2))
            if not now or not nxt or r.sleeper in now:
                continue
            if not (pd.isna(r.before) or r.before < OBSCURE):
                continue
            seen = r.games_before >= 2                              # he has a record: not week 1 or a debut
            twice = seen and r.prev_week == w - 1 and r.prev_pts >= min(THRESHOLDS) and r.sleeper not in \
                on.get((lg.season, lg.league, w - 1), {r.sleeper})
            role = seen and r.position in ("RB", "WR", "TE") and r.opp >= 12 and r.prev_week == w - 1 \
                and r.prev_opp >= 12 and (r.opp_before or 0) < 7
            rows.append({"season": lg.season, "league": lg.league, "week": w, "position": r.position,
                         "seen": bool(seen), "twice": bool(twice), "role": bool(role),
                         "pts": float(r.pts), "teams": int(lg.teams), "faab": int(lg.waiver_type) == 2,
                         "activity": act.get((lg.season, lg.league, w), 0.6),
                         "taken": r.sleeper in nxt, "taken2": bool(nxt2) and (r.sleeper in nxt or r.sleeper in nxt2)})
    return pd.DataFrame(rows)


def p_taken(c: float, act: np.ndarray, teams: np.ndarray) -> np.ndarray:
    return 1.0 - (1.0 - np.clip(c * act, 0, 0.999)) ** teams


def log_loss(p: np.ndarray, y: np.ndarray) -> float:
    p = np.clip(p, 1e-4, 1 - 1e-4)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


def fit(d: pd.DataFrame) -> float:
    y, a, n = d["taken"].to_numpy(float), d["activity"].to_numpy(), d["teams"].to_numpy()
    return float(GRID[int(np.argmin([log_loss(p_taken(c, a, n), y) for c in GRID]))])


#: Which breakouts: every big week from obscurity; one with at least two earlier
#: games; two big weeks in a row, on no roster both times; a role that jumped
#: (12+ carries and targets two weeks running, from under 7 a game).
KINDS = {"any big week": None, "with a record": "seen", "two in a row": "twice", "role jump": "role"}


def report(ev: pd.DataFrame, current: float = 0.35) -> list[str]:
    out = []
    for kind, col in KINDS.items():
        out.append(f"== {kind}")
        sub = ev if col is None else ev[ev[col]]
        out += _report(sub, current)
    return out


def _report(ev: pd.DataFrame, current: float) -> list[str]:
    out = []
    for t in THRESHOLDS:
        d = ev[ev["pts"] >= t]
        if len(d) < 30:
            out.append(f"{t:g}+ points: {len(d)} breakouts, too few")
            continue
        seasons = sorted(d["season"].unique())
        rows = []
        for s in seasons:
            tr, te = d[d["season"] != s], d[d["season"] == s]
            c = fit(tr)
            y, a, n = te["taken"].to_numpy(float), te["activity"].to_numpy(), te["teams"].to_numpy()
            rows.append((s, c, log_loss(p_taken(current, a, n), y), log_loss(p_taken(c, a, n), y)))
        r = pd.DataFrame(rows, columns=["season", "c", "now", "fit"])
        c_all = fit(d)
        said_now = p_taken(current, d["activity"].to_numpy(), d["teams"].to_numpy()).mean()
        out.append(f"{t:g}+ points from obscurity: {len(d)} breakouts in {d['league'].nunique()} leagues; "
                   f"taken by the next week {d['taken'].mean():.0%} (engine today says {said_now:.0%}), "
                   f"within two {d['taken2'].mean():.0%}; c fitted {c_all:.2f} (folds {list(r.c)}); "
                   f"held-out log loss {r.now.mean():.4f} -> {r.fit.mean():.4f}, better in "
                   f"{int((r.fit < r.now).sum())} of {len(r)}")
        for pos, g in d.groupby("position"):
            line = f"    {pos}: {len(g)}, taken {g['taken'].mean():.0%}"
            if len(g) >= 100:
                folds = []
                for se in sorted(g["season"].unique()):
                    tr, te = g[g["season"] != se], g[g["season"] == se]
                    if len(te) < 10:
                        continue
                    c = fit(tr)
                    y, a_, n = te["taken"].to_numpy(float), te["activity"].to_numpy(), te["teams"].to_numpy()
                    folds.append((c, log_loss(p_taken(current, a_, n), y), log_loss(p_taken(c, a_, n), y)))
                better = sum(f[2] < f[1] for f in folds)
                line += f"; c fitted {fit(g):.2f}, held out better in {better} of {len(folds)}"
            out.append(line)
        for faab, g in d.groupby("faab"):
            out.append(f"    {'FAAB' if faab else 'rolling waivers'}: {len(g)}, taken {g['taken'].mean():.0%}")
    return out


def _sleeper_map(path: str | None) -> dict[str, str]:
    if path and Path(path).exists():
        raw = json.loads(Path(path).read_text())
    else:
        import requests

        raw = requests.get("https://api.sleeper.app/v1/players/nfl", timeout=60).json()
    return {str(k): str(v["gsis_id"]).strip() for k, v in raw.items() if v and v.get("gsis_id")}


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("archive")
    ap.add_argument("--map")
    a = ap.parse_args(argv)
    d = Path(a.archive)
    t = {k: pd.read_parquet(d / f"{k}.parquet") for k in ("leagues", "teams", "weeks", "moves")}
    import nflreadpy as nfl

    seasons = sorted(int(s) for s in t["leagues"]["season"].unique())
    stats = nfl.load_player_stats(seasons).to_pandas()
    stats = stats[stats["season_type"] == "REG"]
    ev = events(t["leagues"], t["teams"], t["weeks"], t["moves"], stats, _sleeper_map(a.map))
    print(f"{len(t['leagues'])} leagues; {len(ev)} breakouts found (at least {min(THRESHOLDS):g} points)")
    for line in report(ev):
        print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

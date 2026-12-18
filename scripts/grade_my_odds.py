"""Grade the playoff odds the page showed in our two leagues against who made it.

    python scripts/grade_my_odds.py [espn yahoo]

For every logged week (``results/<profile>/odds_log.parquet``, the last pregame run of each week), P(playoffs) for every
team against the final field (the last snapshot after the regular season), beside a baseline that knows only the
standings that week: every remaining game a coin flip, ties on points broken by points so far plus a draw for the
games left (``data/leagues/<profile>/week_N.json`` for the standings and schedule). Brier score and log loss, by
week and overall. P(title) is graded the same way once a champion is known. DECISIONS.md, "Grading the season odds
on our leagues".
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SIMS = 20000


def snapshot(profile: str, week: int) -> dict | None:
    p = ROOT / "data" / "leagues" / profile / f"week_{week}.json"
    return json.loads(p.read_text()) if p.exists() else None


def final_field(profile: str) -> tuple[set[str], int] | None:
    weeks = sorted(int(p.stem.split("_")[1]) for p in (ROOT / "data" / "leagues" / profile).glob("week_*.json"))
    for w in reversed(weeks):
        s = snapshot(profile, w)
        rules = s.get("rules") or {}
        reg, n = int(rules.get("regular_season_weeks") or 0), int(rules.get("playoff_teams") or 0)
        if reg and n and all(t["wins"] + t["losses"] + t.get("ties", 0) >= reg for t in s["teams"]):
            ranked = sorted(s["teams"], key=lambda t: (t["wins"] + 0.5 * t.get("ties", 0), t["points_for"]), reverse=True)
            return {str(t["team_id"]) for t in ranked[:n]}, w
    return None


def coin_flip(s: dict, week: int, rng: np.random.Generator) -> dict[str, float]:
    """P(playoffs) from the standings alone: games from ``week`` on are coin flips."""
    rules = s["rules"]
    reg, n = int(rules["regular_season_weeks"]), int(rules["playoff_teams"])
    ids = [str(t["team_id"]) for t in s["teams"]]
    ix = {t: i for i, t in enumerate(ids)}
    wins = np.array([t["wins"] + 0.5 * t.get("ties", 0) for t in s["teams"]], float)
    played = np.array([max(t["wins"] + t["losses"] + t.get("ties", 0), 1) for t in s["teams"]], float)
    pts = np.array([t["points_for"] for t in s["teams"]], float)
    games = [(ix[str(a)], ix[str(b)]) for w, a, b in rules.get("schedule", []) if week <= int(w) <= reg]
    W = np.repeat(wins[None, :], SIMS, 0)
    for a, b in games:
        flip = rng.random(SIMS) < 0.5
        W[:, a] += flip
        W[:, b] += ~flip
    left = reg - played
    P = pts[None, :] + rng.normal(pts / played, 25.0, (SIMS, len(ids))) * left[None, :]
    key = W * 1e6 + P
    made = np.zeros(len(ids))
    top = np.argsort(-key, axis=1)[:, :n]
    np.add.at(made, top.ravel(), 1)
    return {t: made[i] / SIMS for t, i in ix.items()}


def main(argv: list[str]) -> int:
    rng = np.random.default_rng(7)
    for prof in argv or ["espn", "yahoo"]:
        path = ROOT / "results" / prof / "odds_log.parquet"
        ff = final_field(prof)
        if not path.exists() or ff is None:
            print(f"{prof}: no log or regular season not finished")
            continue
        made, last = ff
        from streamer.config import get_config
        from streamer.roster import deadlines
        log = deadlines.read(path, get_config().for_profile(prof), deadlines.SEASON)
        log = log[log.season == log.season.max()]
        if log.empty:
            print(f"{prof}: no verified pregame checkpoints")
            continue
        rows = []
        for wk, g in log.groupby("week"):
            s = snapshot(prof, int(wk))
            if s is None or int(wk) > int(s["rules"]["regular_season_weeks"]):
                continue
            base = coin_flip(s, int(wk), rng)
            for r in g.itertuples():
                rows.append({"week": int(wk), "team": r.team_id, "model": r.p_playoffs, "base": base.get(str(r.team_id), np.nan),
                             "made": float(str(r.team_id) in made), "mine": bool(r.mine)})
        d = pd.DataFrame(rows).dropna()
        eps = 1e-3

        def ll(p, y):
            p = np.clip(p, eps, 1 - eps)
            return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))

        print(f"\n{prof}: {d.team.nunique()} teams, weeks {d.week.min()}-{d.week.max()}, field from week {last}'s standings")
        print(f"  {'week':>4} {'model Brier':>11} {'standings-only':>14}")
        better = 0
        for wk, g in d.groupby("week"):
            bm, bb = np.mean((g.model - g.made) ** 2), np.mean((g.base - g.made) ** 2)
            better += bm < bb
            print(f"  {wk:>4} {bm:>11.3f} {bb:>14.3f}")
        print(f"  all: Brier model {np.mean((d.model - d.made) ** 2):.3f}, standings-only {np.mean((d.base - d.made) ** 2):.3f}, "
              f"league rate {d.made.mean() * (1 - d.made.mean()):.3f}; log loss model {ll(d.model, d.made):.3f}, "
              f"standings-only {ll(d.base, d.made):.3f}; model better in {better} of {d.week.nunique()} weeks")
        for lo, hi in ((0, .1), (.1, .4), (.4, .6), (.6, .9), (.9, 1.01)):
            g = d[(d.model >= lo) & (d.model < hi)]
            if len(g):
                print(f"    said {lo:.0%}-{min(hi, 1):.0%}: n {len(g):>3}, average said {g.model.mean():.0%}, made {g.made.mean():.0%}")
        mine = d[d.mine]
        if len(mine):
            print("  your team: " + ", ".join(f"wk {r.week} {r.model:.0%}" for r in mine.itertuples())
                  + f" -> {'made it' if mine.made.iloc[0] else 'missed'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

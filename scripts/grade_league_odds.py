"""Grade weekly P(win) and the season odds on replayed leagues.

    python scripts/grade_league_odds.py [--leagues 8] [--weekly cache.pkl] [--out dir]

Drafts and plays ``--leagues`` leagues on each of 2022-2025 in the format of
``--profile`` (ESPN: ten teams; Yahoo: fourteen, two flex, a five-man bench,
a reseeded bracket; each on its own scoring sheets)
(:mod:`streamer.roster.league_replay`): projections from the games before
each week only, scaled by that week's closing implied totals as production
scales by the market's, real scores, the production lineup draws and season
model. Each team streams a defence and a kicker every week, worst record
first, from the shipped streaming models' walk-forward projections
(``--no-units`` leaves them out). ``--retentions`` also grades other ``strength_fade`` values, held out
by season.
With ``--write-baseline`` / ``--check`` it saves or tests the pooled Brier scores
(``odds_baseline.json``; run with ``--leagues 6``), failing when a score is
worse by more than ``TOLERANCE``. Prints, per season and pooled:

* this week's P(win) against the results: Brier score and log loss beside a
  coin flip, a calibration table with 95% Wilson intervals, and the spread
  of the margin (the share of results below each predicted percentile);
* the season model's P(playoffs) and P(title) at weeks 1, 4, 7, 10 and 13
  against who made it and who won, beside a baseline that knows only the
  standings (every game left a coin flip); expected wins against final wins.

With ``--out``, the games and odds are written there for further cuts. DECISIONS.md,
"Grading the odds on replayed leagues".
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import pickle
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
warnings.filterwarnings("ignore")


def weekly_projections(cfg, path: str | None) -> dict:
    """(season, week) -> projected players, from the games before that week."""
    if path and Path(path).exists():
        return pickle.loads(Path(path).read_bytes())
    from streamer.roster import ros_backtest as rb
    from streamer.roster.projections import load_history

    history = load_history(cfg)
    out = {}
    for season in rb.SEASONS:
        rost, inj = rb.rosters(cfg, season), rb.injuries(cfg, season)
        for week in range(1, 18):
            out[(season, week)] = rb.project(history, cfg, season, week, rb.statuses(rost, inj, week), lines=True)
        print(f"projected {season}", flush=True)
    if path:
        Path(path).write_bytes(pickle.dumps(out))
    return out


def unit_projections(cfg, path: str | None) -> pd.DataFrame:
    """Every 2022-2025 defence and kicker week, projected by the shipped
    streaming models from earlier games only (``backtest.walk_forward``)."""
    if path and Path(path).exists():
        return pd.read_parquet(path)
    from streamer.backtest import walk_forward
    from streamer.data.nflverse import games_frame, load_pbp
    from streamer.features.build import build_dst_features, build_kicker_features
    from streamer.pipeline import training_seasons
    from streamer.roster import ros_backtest as rb

    pbp, games = load_pbp(training_seasons(cfg), cfg), games_frame(cfg)
    sel = json.loads((cfg.results_dir / "model_selection.json").read_text())
    frames = []
    for pos, build in (("K", build_kicker_features), ("DST", build_dst_features)):
        frames.append(walk_forward(build(pbp, games, cfg), pos, list(rb.SEASONS), cfg,
                                   kind=sel[pos]["estimator"], alpha=sel[pos].get("ridge_alpha")))
        print(f"projected {pos}", flush=True)
    out = pd.concat(frames, ignore_index=True)
    if path:
        out.to_parquet(path)
    return out


def wilson(k: float, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (np.nan, np.nan)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


def brier(p, y) -> float:
    return float(np.mean((np.asarray(p) - np.asarray(y)) ** 2))


def logloss(p, y) -> float:
    p = np.clip(np.asarray(p, float), 1e-4, 1 - 1e-4)
    y = np.asarray(y, float)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


def calibration(p, y, edges) -> list[str]:
    p, y = np.asarray(p), np.asarray(y)
    out = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (p >= lo) & (p < hi)
        n = int(m.sum())
        if not n:
            continue
        lo_ci, hi_ci = wilson(float(y[m].sum()), n)
        out.append(f"    {lo:4.0%}-{hi:4.0%}: n={n:5d}  predicted {p[m].mean():6.1%}  happened {y[m].mean():6.1%}"
                   f"  (95% {lo_ci:5.1%}-{hi_ci:5.1%})")
    return out


def report(games: pd.DataFrame, odds: pd.DataFrame) -> None:
    # Each game once, from the side the schedule lists first; folded so the
    # favourite is the subject (P >= 0.5).
    g = games.copy()
    fav = g["p_win"] >= 0.5
    g["pf"] = np.where(fav, g["p_win"], 1 - g["p_win"])
    g["yf"] = np.where(fav, g["won"], 1 - g["won"])
    print(f"\n=== This week's P(win): {len(g)} games ===")
    for s, gs in list(g.groupby("season")) + [("all", g)]:
        print(f"  {s}: Brier {brier(gs.p_win, gs.won):.4f} (coin flip 0.2500)  log loss {logloss(gs.p_win, gs.won):.4f}"
              f" (0.6931)  favourites won {gs.yf.mean():.1%} vs predicted {gs.pf.mean():.1%}")
    print("  calibration (favourite's side):")
    for line in calibration(g.pf, g.yf, [0.5, 0.6, 0.7, 0.8, 0.9, 1.01]):
        print(line)
    pit = g["pit"].to_numpy()
    print("  margin spread: share of results below the predicted 10th/25th/50th/75th/90th percentile: "
          + " / ".join(f"{(pit < q).mean():.1%}" for q in (0.1, 0.25, 0.5, 0.75, 0.9)))
    print(f"  mean projected margin {(g.proj_a - g.proj_b).abs().mean():.1f}; mean real |margin| "
          f"{(g.score_a - g.score_b).abs().mean():.1f}; mean predicted margin sd {g.margin_sd.mean():.1f}, "
          f"real sd of (margin - projected) {((g.score_a - g.score_b) - (g.proj_a - g.proj_b)).std():.1f}")
    sm = g.dropna(subset=["p_win_season"])
    if len(sm):
        print(f"  the season model's own P(win) for the week (checkpoints, n={len(sm)}): Brier "
              f"{brier(sm.p_win_season, sm.won):.4f} vs the lineup draws' {brier(sm.p_win, sm.won):.4f}")

    for col, base, y, edges, name in (
            ("p_playoffs", "base_playoffs", "made", [0, .1, .25, .5, .75, .9, 1.01], "P(playoffs)"),
            ("p_title", "base_title", "won_title", [0, .03, .07, .12, .2, .35, 1.01], "P(title)")):
        print(f"\n=== {name}: {len(odds)} team-checkpoints ===")
        for w, gw in odds.groupby("week"):
            print(f"  week {w:2d}: Brier {brier(gw[col], gw[y]):.4f} vs standings-only {brier(gw[base], gw[y]):.4f}"
                  f"   log loss {logloss(gw[col], gw[y]):.4f} vs {logloss(gw[base], gw[y]):.4f}")
        for s, gs in list(odds.groupby("season")) + [("all", odds)]:
            print(f"  {s}: Brier {brier(gs[col], gs[y]):.4f} vs standings-only {brier(gs[base], gs[y]):.4f}"
                  f"   log loss {logloss(gs[col], gs[y]):.4f} vs {logloss(gs[base], gs[y]):.4f}")
        print("  calibration:")
        for line in calibration(odds[col], odds[y], edges):
            print(line)
    print("\n=== Expected wins against final wins; team strength ===")
    print("  (slope: real points for the rest of the regular season on the model's expected points, both")
    print("   against the league average that week -- 1 when the model separates teams as much as results do)")
    for w, gw in odds.groupby("week"):
        e = gw.final_wins - gw.exp_wins
        key = ["season", "seed"]
        x = gw.exp_points - gw.groupby(key).exp_points.transform("mean")
        y = gw.rest_points - gw.groupby(key).rest_points.transform("mean")
        slope = float((x * y).sum() / (x * x).sum()) if (x * x).sum() > 0 else np.nan
        print(f"  week {w:2d}: wins bias {e.mean():+.2f}  RMSE {np.sqrt((e ** 2).mean()):.2f}   strength slope "
              f"{slope:.2f}  (sd of expected {x.std():.1f}, of real {y.std():.1f})")


def fade_report(odds: pd.DataFrame) -> None:
    """Held out by season: the ``strength_fade`` (share of a team's edge kept
    per week ahead) picked on three seasons by P(playoffs) + P(title) Brier,
    scored on the fourth against the model as run."""
    rs = sorted({float(c.split("_r")[1]) for c in odds.columns if c.startswith("p_playoffs_r")})
    if not rs:
        return
    def score(d, r):
        return brier(d[f"p_playoffs_r{r:g}"], d.made) + brier(d[f"p_title_r{r:g}"], d.won_title)
    print(f"\n=== Fading team strength (strength_fade), held out by season; grid {rs} ===")
    t0 = t1 = 0.0
    wins = 0
    for s in sorted(odds.season.unique()):
        tr, te = odds[odds.season != s], odds[odds.season == s]
        r = min(rs, key=lambda r: score(tr, r))
        po0, po1 = brier(te.p_playoffs, te.made), brier(te[f"p_playoffs_r{r:g}"], te.made)
        ti0, ti1 = brier(te.p_title, te.won_title), brier(te[f"p_title_r{r:g}"], te.won_title)
        wins += (po1 + ti1) < (po0 + ti0)
        t0 += (po0 + ti0) * len(te)
        t1 += (po1 + ti1) * len(te)
        print(f"  {s}: picked {r:g}; P(playoffs) Brier {po0:.4f} -> {po1:.4f}, P(title) {ti0:.4f} -> {ti1:.4f}")
    print(f"  overall (sum of the two) {t0 / len(odds):.4f} -> {t1 / len(odds):.4f}, better in {wins} of 4")
    for r in rs:
        print(f"    all seasons at {r:g}: P(playoffs) {brier(odds[f'p_playoffs_r{r:g}'], odds.made):.4f}"
              f"  P(title) {brier(odds[f'p_title_r{r:g}'], odds.won_title):.4f}"
              f"  log loss {logloss(odds[f'p_title_r{r:g}'], odds.won_title):.4f}")


#: How much worse than the baseline each Brier score may get before the check
#: fails: a few leagues are noisy, so this is set above run-to-run spread.
TOLERANCE = {"p_win": 0.003, "p_playoffs": 0.006, "p_title": 0.004}


def metrics(games: pd.DataFrame, odds: pd.DataFrame) -> dict[str, float]:
    return {"p_win": brier(games.p_win, games.won),
            "p_playoffs": brier(odds.p_playoffs, odds.made),
            "p_title": brier(odds.p_title, odds.won_title)}


def check(got: dict[str, float], baseline: dict[str, float]) -> list[str]:
    """The scores that got worse than the baseline by more than the tolerance."""
    return [f"{k}: Brier {got[k]:.4f} against a baseline of {baseline[k]:.4f} (allowed +{TOLERANCE[k]})"
            for k in TOLERANCE if got[k] > baseline[k] + TOLERANCE[k]]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--leagues", type=int, default=8, help="leagues per season")
    ap.add_argument("--weekly", help="cache of the weekly projections (built if missing)")
    ap.add_argument("--units", help="cache of the defence and kicker projections (built if missing)")
    ap.add_argument("--no-units", action="store_true", help="skill positions only (no D/ST or K)")
    ap.add_argument("--profile", default="espn", choices=("espn", "yahoo"),
                    help="the league replayed: its format (league_replay.FORMATS) and scoring sheets; the "
                         "--weekly and --units caches must have been built for it")
    ap.add_argument("--out", help="a directory for the graded games and odds (parquet)")
    ap.add_argument("--sims", type=int, default=2000)
    ap.add_argument("--wire-availability", action="store_true", help="test the availability-aware wire")
    ap.add_argument("--no-upgrades", action="store_true", help="managers only fill holes (no upgrade claims)")
    ap.add_argument("--write-baseline", help="save this run's Brier scores as the baseline (json)")
    ap.add_argument("--check", help="fail (exit 1) if the Brier scores are worse than this baseline (json)")
    ap.add_argument("--retentions", default="", help="comma-separated strength_fade values to grade beside the model's")
    args = ap.parse_args()
    os.environ.setdefault("STREAMER_CREDIT_FREE", "1")
    logging.disable(logging.WARNING)
    from streamer.config import get_config
    from streamer.roster import league_replay as lr
    from streamer.roster import ros_backtest as rb
    from streamer.roster.projections import load_history

    cfg = get_config().for_profile(args.profile)
    from streamer.roster import level_calibration, lineup

    cfg.raw.setdefault("roster", {})["wire_availability"] = args.wire_availability
    level_calibration.use_profile(cfg)
    lineup.use_profile(cfg)                     # the league's own P(win) calibration, as production prices it
    fmt = lr.FORMATS[args.profile]
    weekly = weekly_projections(cfg, args.weekly)
    unit_frame = None if args.no_units else unit_projections(cfg, args.units)
    history = load_history(cfg)
    schedules = pd.read_parquet(cfg.raw_dir / "schedules.parquet")
    games, odds = [], []
    for season in rb.SEASONS:
        points = lr.points_by_week(history, season)
        units = None
        if unit_frame is not None:
            units, unit_points = lr.unit_rows(unit_frame, season)
            points.update(unit_points)
        byes = rb.byes(schedules, season, list(range(1, 18)))
        per_week = {w: weekly[(season, w)] for w in range(1, 18)}
        for i in range(args.leagues):
            r = lr.play(season, 1000 * season + i, per_week, points, byes, cfg, n_sims=args.sims, units=units, fmt=fmt,
                        upgrade=None if args.no_upgrades else lr.UPGRADE,
                        retentions=tuple(float(x) for x in args.retentions.split(",") if x))
            games += r.games
            odds += r.odds
            print(f"{season} league {i}: champion T{r.finals['champion']}", flush=True)
    games, odds = pd.DataFrame(games), pd.DataFrame(odds)
    if args.out:
        out = Path(args.out)
        out.mkdir(parents=True, exist_ok=True)
        games.to_parquet(out / "games.parquet")
        odds.to_parquet(out / "odds.parquet")
    report(games, odds)
    fade_report(odds)
    got = metrics(games, odds)
    if args.write_baseline:
        Path(args.write_baseline).write_text(json.dumps({**got, "leagues": args.leagues}, indent=1) + "\n")
        print(f"\nbaseline written to {args.write_baseline}: {got}")
    if args.check:
        base = json.loads(Path(args.check).read_text())
        worse = check(got, base)
        print("\nOdds check against " + args.check + ": " + ("FAILED" if worse else "passed"), got)
        for w in worse:
            print("  " + w)
        return 1 if worse else 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

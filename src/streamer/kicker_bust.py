"""Display-only chance of at most five points from a team's kicking.

The frozen 2019–25 logistic fits use weekly out-of-sample projections.
Only ESPN passed the additional matchup test. See scripts/fit_kicker_bust.py.
"""
from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.special import expit

from .roster.locked import kickoff_utc

FITS = json.loads(Path(__file__).with_suffix(".json").read_text())
VERSION = "2019-25-v1"
KEY = ["season", "week", "game_id", "team"]


def probability(row, profile):
    """Return display probability, mean-only comparator and selected fit."""
    fits = FITS.get(profile)
    mean = getattr(row, "expected_points", None)
    if not fits or pd.isna(mean) or not np.isfinite(mean):
        return np.nan, np.nan, None

    def estimate(weights):
        logit = weights["intercept"] + sum(
            weight * getattr(row, col) for col, weight in weights.items() if col != "intercept"
        )
        return float(expit(logit))

    simple = estimate(fits["mean"])
    extras = [getattr(row, k, None) for k in ("team_implied_total", "team_spread", "is_dome")]
    if ("matchup" in fits and all(pd.notna(x) and np.isfinite(x) for x in extras)
            and extras[-1] in (0, 1) and pd.notna(getattr(row, "roof", None))):
        return estimate(fits["matchup"]), simple, "matchup"
    return simple, simple, "mean"


def attach(frame, games, profile, now=None):
    """Attach odds only to future, unscored games with a known kickoff."""
    if frame.empty or profile not in FITS or games is None or games.empty:
        return frame
    if not {"game_id", "team", "gametime", "gameday", "team_score"}.issubset(games):
        return frame
    now = now or datetime.now(UTC)
    scheduled = {(g.game_id, g.team): kickoff_utc(g.gameday, g.gametime)
                 for g in games.itertuples() if pd.isna(g.team_score)}
    out = frame.copy()
    out["p_bust"] = out["p_bust_mean"] = np.nan
    out["bust_fit"] = None
    out["bust_kickoff"] = pd.Series(pd.NaT, index=out.index, dtype="datetime64[ns, UTC]")
    for row in out.itertuples():
        kickoff = scheduled.get((getattr(row, "game_id", None), row.team))
        if (not kickoff or kickoff <= now or row.season < 2026
                or pd.notna(getattr(row, "fantasy_points", None))):
            continue
        prob, simple, fit = probability(row, profile)
        out.loc[row.Index, ["p_bust", "p_bust_mean", "bust_fit"]] = prob, simple, fit
        out.at[row.Index, "bust_kickoff"] = kickoff
    return out


def record(frame, cfg, now=None):
    """Store public team forecasts separately from the mutable weekly rankings."""
    now = now or datetime.now(UTC)
    path = cfg.results_dir / "kicker_bust.parquet"
    if "p_bust" not in frame:
        return 0
    candidates = frame[frame.p_bust.notna() & (frame.bust_kickoff > now)]
    cols = KEY + ["opponent", "player_id", "player_name", "expected_points",
                  "team_implied_total", "team_spread", "total_line", "line_source",
                  "is_dome", "roof", "p_bust", "p_bust_mean", "p_bust_bands",
                  "bust_fit", "bust_kickoff"]
    new = candidates.reindex(columns=cols).copy()
    new = new[~new.duplicated(KEY, keep=False)].dropna(
        subset=KEY + ["player_id", "p_bust_bands", "p_bust_mean"])
    if new.empty:
        return 0
    new["recorded"] = now
    new["version"] = VERSION
    new["line_source"] = new.line_source.fillna("schedule")
    new.loc[new.team_spread.isna() | new.total_line.isna(), "line_source"] = "missing"
    rows = new
    if path.exists():
        rows = pd.concat([pd.read_parquet(path), new], ignore_index=True)
    rows = rows.drop_duplicates(KEY + ["recorded"], keep="first")
    path.parent.mkdir(parents=True, exist_ok=True)
    rows.to_parquet(path, index=False)
    return len(new)


def grade(rows, schedule, pbp, cfg, now):
    """Score the last forecast before both recorded and revised kickoffs.

    Do not infer an outcome from an absent kicker line. Check the entire
    game's feed first, then count all of the team's kicks, including splits.
    """
    from .actuals import kicker_game_lines, validated_kicks
    from .teams import normalize_team_series

    complete = schedule[schedule.game_type.eq("REG") & schedule.home_score.notna()
                        & schedule.away_score.notna() & schedule.game_id.isin(rows.game_id)].copy()
    for side in ("home_team", "away_team"):
        complete[side] = normalize_team_series(complete[side])
    scored = []
    for g in complete.itertuples():
        kickoff = kickoff_utc(g.gameday, g.gametime)
        if not kickoff or kickoff > now:
            continue
        eligible = rows[(rows.game_id == g.game_id) & (rows.recorded < kickoff)
                        & (rows.recorded < rows.bust_kickoff) & (rows.recorded <= now)]
        if eligible.empty:
            continue
        game = pbp[pbp.game_id == g.game_id].copy()
        game["posteam"] = normalize_team_series(game.posteam)
        if not {g.home_team, g.away_team}.issubset(set(game.posteam)):
            continue
        if any(game[c].dropna().empty for c in ("field_goal_attempt", "extra_point_attempt")):
            continue
        try:
            attempts = validated_kicks(game, complete.loc[[g.Index]])
        except ValueError:
            continue
        lines = kicker_game_lines(attempts, cfg)
        for r in eligible.sort_values("recorded").drop_duplicates(KEY, keep="last").itertuples():
            if r.team not in (g.home_team, g.away_team):
                continue
            team = lines[lines.team == r.team]
            points = team.fantasy_points.sum()
            status = ("no attempts" if team.empty else "split" if len(team) > 1
                      else "matched" if team.player_id.iloc[0] == r.player_id else "changed")
            scored.append({**r._asdict(), "points": points, "bust": int(points <= 5),
                           "starter": status})
    return pd.DataFrame(scored)


def review(cfg, now=None):
    """Recompute prospective scores from public local caches on each refresh."""
    now = now or datetime.now(UTC)
    path = cfg.results_dir / "kicker_bust.parquet"
    if not path.exists():
        return
    rows = pd.read_parquet(path)
    schedule = pd.read_parquet(cfg.raw_dir / "schedules.parquet")
    results = []
    cols = """season week game_id posteam field_goal_attempt extra_point_attempt
              field_goal_result extra_point_result kicker_player_id kicker_player_name
              kick_distance aborted_play desc total_home_score total_away_score""".split()
    for year, group in rows.groupby("season"):
        pbp_path = cfg.raw_dir / f"pbp_{int(year)}.parquet"
        if pbp_path.exists() and (group.bust_kickoff <= now).any():
            pbp = pd.read_parquet(pbp_path, columns=cols)
            results.append(grade(group, schedule, pbp, cfg, now))
    scored = pd.concat(results, ignore_index=True) if results else pd.DataFrame()
    n = len(rows.drop_duplicates(KEY))
    report = [f"# {cfg.profile.upper()} kicking bust forecasts", "",
              "A bust means five or fewer fantasy points from all kickers on the team.",
              "Each team-game uses its last forecast before kickoff. Lower scores are better.",
              "", f"{n} team-games tracked, {len(scored)} verified, {n-len(scored)} pending or unverified."]
    if not scored.empty:
        counts = scored.starter.value_counts()
        scored[KEY + ["recorded", "version", "bust_fit", "p_bust", "p_bust_mean", "p_bust_bands",
                      "starter", "points", "bust"]].to_parquet(
            path.with_name("kicker_bust_scored.parquet"), index=False)
        report += ["", ", ".join(f"{name} {counts.get(name, 0)}" for name in
                                 ("matched", "changed", "split", "no attempts")),
                   "", "| Period | Forecast | N | Busts | Predicted | Observed | Brier | Log loss |",
                   "|---|---|---:|---:|---:|---:|---:|---:|"]
        groups = [(f"{y} W{w}", d) for (y, w), d in scored.groupby(["season", "week"])]
        for period, group in [*groups, ("Overall", scored)]:
            y = group.bust
            for label, col in [("Card", "p_bust"), ("Mean only", "p_bust_mean"),
                               ("Residual bands", "p_bust_bands")]:
                p = group[col]
                q = p.clip(1e-6, 1-1e-6)
                loss = -(y*np.log(q) + (1-y)*np.log1p(-q)).mean()
                report.append(f"| {period} | {label} | {len(y)} | {y.sum()} | {p.mean():.2%} | "
                              f"{y.mean():.2%} | {((p-y)**2).mean():.6f} | {loss:.6f} |")
    path.with_suffix(".md").write_text("\n".join(report) + "\n")

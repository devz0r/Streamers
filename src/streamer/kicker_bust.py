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

from .actuals import KICK_EVIDENCE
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


SCHEDULE_COLUMNS = """season week game_id game_type home_team away_team gameday gametime
                      home_score away_score""".split()


def _calendar(schedule, rows):
    from .teams import normalize_team_series

    if not set(SCHEDULE_COLUMNS).issubset(schedule):
        return pd.DataFrame(columns=SCHEDULE_COLUMNS)
    games = schedule[schedule.game_type.eq("REG")].merge(
        rows[["season", "week"]].drop_duplicates(), on=["season", "week"])
    for side in ("home_team", "away_team"):
        games[side] = normalize_team_series(games[side])
    games = games.dropna(subset=["game_id", "home_team", "away_team"])
    return games[~games.game_id.duplicated(keep=False) & games.home_team.ne(games.away_team)]


def _eligible(rows, games, now):
    """Match both teams and both deadlines before selecting a single snapshot."""
    sides = []
    for home, away in (("home_team", "away_team"), ("away_team", "home_team")):
        sides.append(games.rename(columns={home: "team", away: "opponent"}))
    calendar = pd.concat(sides, ignore_index=True)
    calendar["current_kickoff"] = pd.to_datetime([
        kickoff_utc(g.gameday, g.gametime) for g in calendar.itertuples()], utc=True)
    eligible = rows.drop(columns="current_kickoff", errors="ignore").merge(
        calendar[KEY + ["opponent", "current_kickoff"]], on=KEY + ["opponent"])
    valid = ((eligible.recorded < eligible.current_kickoff)
             & (eligible.recorded < eligible.bust_kickoff) & (eligible.recorded <= now))
    return eligible[valid].sort_values("recorded").drop_duplicates(KEY, keep="last")


def _score(eligible, games, pbp, cfg, now):
    from .actuals import kicker_game_lines, verified_attempts
    from .teams import normalize_team_series

    if eligible.empty or not set(KICK_EVIDENCE).issubset(pbp):
        return pd.DataFrame()
    complete = games.dropna(subset=["home_score", "away_score"])
    due = eligible[eligible.current_kickoff <= now]
    scored = []
    for game_id, picks in due.groupby("game_id"):
        final = complete[complete.game_id == game_id]
        if final.empty:
            continue
        game = pbp[pbp.game_id == game_id].copy()
        for col in ("home_team", "away_team", "posteam"):
            game[col] = normalize_team_series(game[col])
        try:
            attempts = verified_attempts(game, final)
        except ValueError:
            continue
        lines = kicker_game_lines(attempts, cfg)
        for r in picks.itertuples(index=False):
            team = lines[lines.team == r.team]
            ids = sorted(team.player_id.astype(str).unique())
            points = team.fantasy_points.sum()
            status = ("no attempts" if not ids else "split" if len(ids) > 1
                      else "matched" if ids[0] == r.player_id else "changed")
            scored.append({**r._asdict(), "points": points, "bust": int(points <= 5),
                           "starter": status, "actual_kickers": ",".join(ids)})
    return pd.DataFrame(scored)


def grade(rows, schedule, pbp, cfg, now):
    """Grade team outcomes independently so an incomplete game blocks only its own sides."""
    games = _calendar(schedule, rows)
    return _score(_eligible(rows, games, now), games, pbp, cfg, now)


def _read_cache(path, columns):
    try:
        return pd.read_parquet(path, columns=columns)
    except (OSError, ValueError, KeyError):
        return pd.DataFrame(columns=columns)


def review(cfg, now=None):
    """Recompute both outputs, including when previously graded evidence disappears."""
    now = now or datetime.now(UTC)
    path = cfg.results_dir / "kicker_bust.parquet"
    output = path.with_name("kicker_bust_scored.parquet")
    if not path.exists():
        output.unlink(missing_ok=True)
        path.with_suffix(".md").unlink(missing_ok=True)
        return
    rows = pd.read_parquet(path)
    schedule = _read_cache(cfg.raw_dir / "schedules.parquet", SCHEDULE_COLUMNS)
    games = _calendar(schedule, rows)
    eligible = _eligible(rows, games, now)
    due = eligible[eligible.current_kickoff <= now]
    results = []
    for year, group in due.groupby("season"):
        pbp = _read_cache(cfg.raw_dir / f"pbp_{int(year)}.parquet", KICK_EVIDENCE)
        result = _score(group, games, pbp, cfg, now)
        if not result.empty:
            results.append(result)
    scored = pd.concat(results, ignore_index=True) if results else pd.DataFrame()
    n = len(rows.drop_duplicates(KEY))
    report = [f"# {cfg.profile.upper()} kicking bust forecasts", "",
              "A bust means five or fewer fantasy points from all kickers on the team.",
              "Each team-game uses its last forecast before kickoff. Lower scores are better.",
              "", f"{n} team-games tracked, {len(scored)} verified, {n-len(scored)} pending or unverified.",
              "", "Coverage for weeks with logged forecasts. Missing includes games before tracking began.",
              "", "| Week | Scheduled sides | Eligible | Missing | Upcoming | Started, unverified | Verified |",
              "|---|---:|---:|---:|---:|---:|---:|"]
    for year, week in rows.groupby(["season", "week"]).groups:
        def count(frame):
            return 0 if frame.empty else int(((frame.season == year) & (frame.week == week)).sum())

        total = 2 * count(games)
        valid, started, verified = count(eligible), count(due), count(scored)
        report.append(f"| {year} W{week} | {total or 'N/A'} | {valid} | "
                      f"{total-valid if total else 'N/A'} | {valid-started} | "
                      f"{started-verified} | {verified} |")
    covered = set(zip(eligible.game_id, eligible.team))
    missing = sorted(f"{g.game_id} ({team})" for g in games.itertuples()
                     for team in (g.home_team, g.away_team)
                     if (g.game_id, team) not in covered)
    if missing:
        report += ["", "Missing team forecasts — " + ", ".join(missing)]
    report += ["", f"{n-len(eligible)} tracked team-games lack a valid schedule match or pregame forecast."]
    if scored.empty:
        output.unlink(missing_ok=True)
    else:
        counts = scored.starter.value_counts()
        scored[KEY + ["recorded", "version", "bust_fit", "p_bust", "p_bust_mean", "p_bust_bands",
                      "player_id", "actual_kickers", "starter", "points", "bust"]].to_parquet(
            output, index=False)
        report += ["", ", ".join(f"{name} {counts.get(name, 0)}" for name in
                                 ("matched", "changed", "split", "no attempts")),
                   "", "| Period | Forecast | N | Busts | Predicted | Observed | Brier | Log loss |",
                   "|---|---|---:|---:|---:|---:|---:|---:|"]
        groups = [(f"{y} W{w}", d) for (y, w), d in scored.groupby(["season", "week"])]
        groups.append(("Overall", scored))
        groups.extend((f"Starter {status}", data) for status, data in scored.groupby("starter"))
        for period, group in groups:
            y = group.bust
            for label, col in [("Card", "p_bust"), ("Mean only", "p_bust_mean"),
                               ("Residual bands", "p_bust_bands")]:
                p = group[col]
                q = p.clip(1e-6, 1-1e-6)
                loss = -(y*np.log(q) + (1-y)*np.log1p(-q)).mean()
                report.append(f"| {period} | {label} | {len(y)} | {y.sum()} | {p.mean():.2%} | "
                              f"{y.mean():.2%} | {((p-y)**2).mean():.6f} | {loss:.6f} |")
    path.with_suffix(".md").write_text("\n".join(report) + "\n")

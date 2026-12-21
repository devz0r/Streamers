"""Paired start/sit audit. Only aggregated reports leave the grader."""

from __future__ import annotations

import argparse
import os
from pathlib import Path

import numpy as np
import pandas as pd
from audit_weekly_projections import POSITIONS, observations

from streamer import unit_forecasts as units
from streamer.config import get_config
from streamer.data.nflverse import team_games
from streamer.roster import deadlines

WEEK = ["season", "week"]
GAME = WEEK + ["game_id", "team"]
PLAYER = GAME + ["position", "player_id"]
GROUP = ["platform", *WEEK, "position"]
FINAL = "blended_projection"
SOURCES = [
    FINAL,
    "model_projection",
    "platform_projection",
    "sleeper_projection",
    "vegas_points",
    "baseline_points",
    "fp_projection",
    "ecr_week_pos_rank",
]


def latest_rates(rates, calendar, now):
    """Select the last observation, including nulls. Reject ambiguous clocks and reschedules."""
    clocks = calendar[GAME + ["kickoff", "finished"]].rename(columns={"kickoff": "current"})
    d = rates.dropna(subset=PLAYER).merge(clocks, on=GAME, validate="m:1")
    for col in ["synced_at", "kickoff", "current"]:
        d[col] = pd.to_datetime(d[col].map(deadlines.utc), utc=True)
    d = d[(d.synced_at <= now) & (d.synced_at < d.kickoff) & (d.synced_at < d.current)].copy()
    key = ["platform", *WEEK, "player_id"]
    if d.duplicated(key + ["synced_at"]).any():
        raise ValueError("Ambiguous start observations")
    for col in ["percent_started", "percent_owned"]:
        d[col] = d[col].where(d[col].between(0, 100))
    return d.sort_values("synced_at").drop_duplicates(key, keep="last")


def skill_rows(cfg, rates, calendar, now, consensus):
    files = [cfg.results_dir / f"skill_log{suffix}.parquet" for suffix in ("_prior", "")]
    frames = [
        pd.read_parquet(p, filters=[("season", "in", rates.season.unique().tolist())])
        for p in files
        if p.exists()
    ]
    if not frames:
        return rates
    forecasts = deadlines.eligible(pd.concat(frames, ignore_index=True), cfg, deadlines.SKILL, now)
    d = rates.merge(
        forecasts[PLAYER + ["nfl_id", *SOURCES[:5]]], on=PLAYER, how="left", validate="1:1"
    )
    if consensus:
        # Restricted data stays on the runner. Never export individual predictions.
        if os.environ.get("GITHUB_ACTIONS") != "true":
            raise RuntimeError("Consensus grading is runner-only")
        from streamer.data.fantasypros import log_path

        aux = deadlines.auxiliary(pd.read_parquet(log_path(cfg)), cfg)
        aux = aux[aux.nfl_id.notna() & (aux.logged_at.map(deadlines.utc) <= now)]
        d = d.merge(
            aux[WEEK + ["nfl_id", *SOURCES[-2:]]], on=WEEK + ["nfl_id"], how="left", validate="m:1"
        )
    # A conflicting identity is unresolved even when two platform IDs share a stat line.
    d.loc[d.duplicated(WEEK + ["nfl_id"], keep=False), "nfl_id"] = None
    labels = []
    for (season, week), _ in d.groupby(WEEK):
        games = calendar[(calendar.season == season) & (calendar.week == week)]
        if not games.finished.all() or not games.kickoff.lt(now).all():
            continue
        try:
            y = observations(cfg, season, games[GAME])
        except (FileNotFoundError, ValueError) as exc:
            print(cfg.profile, season, week, "unavailable skill feeds", type(exc).__name__)
            continue
        labels.append(
            y.rename(columns={"player": "nfl_id", "score": "actual"})[GAME + ["nfl_id", "actual"]]
        )
    if labels:
        d = d.merge(pd.concat(labels), on=GAME + ["nfl_id"], how="left", validate="m:1")
    return d


def unit_rows(cfg, rates, calendar, now):
    path = units.forecast_path(cfg)
    if rates.empty or not path.exists():
        return rates
    archive = pd.read_parquet(path)
    hist = cfg.results_dir / "history.parquet"
    history = pd.read_parquet(hist) if hist.exists() else pd.DataFrame()
    batches = []
    for (season, week), part in rates.groupby(WEEK):
        cal = calendar[(calendar.season == season) & (calendar.week == week)]
        selected = units.select(
            archive[(archive.season == season) & (archive.week == week)], cal, now
        )
        if selected.empty:
            batches.append(part)
            continue
        pred = selected[units.KEY + ["expected_points", "baseline_points", "player_id"]].rename(
            columns={"expected_points": FINAL, "player_id": "starter"}
        )
        joined = part.merge(pred, on=GAME + ["position"], how="left", validate="m:1")
        # Map the named forecast kicker, never a backup or a different team's kicker.
        roster = cfg.raw_dir / f"rosters_weekly_{season}.parquet"
        id_col = f"{cfg.profile}_id"
        joined["matched"] = joined.position.eq("DST")
        if roster.exists():
            ids = pd.read_parquet(roster, columns=["week", "team", "position", id_col, "gsis_id"])
            ids = (
                ids[(ids.week == week) & (ids.position == "K")]
                .dropna()
                .rename(columns={id_col: "player_id"})
            )
            ids["player_id"] = ids.player_id.astype(str)
            ids = ids[
                ~ids.duplicated("player_id", keep=False) & ~ids.duplicated("gsis_id", keep=False)
            ]
            joined = joined.merge(
                ids, on=["week", "team", "position", "player_id"], how="left", validate="m:1"
            )
            joined["matched"] |= joined.starter.notna() & joined.starter.eq(joined.gsis_id)
        joined.loc[~joined.matched, [FINAL, "baseline_points"]] = np.nan
        if not history.empty:
            outcomes = history[units.KEY + ["actual_points", "starter_status", "actual_kicker"]]
            joined = joined.merge(outcomes, on=units.KEY, how="left", validate="m:1")
            valid = joined.position.eq("DST") | (
                joined.starter_status.eq("matched")
                & joined.actual_kicker.eq(joined.starter)
                & joined.matched
            )
            joined["actual"] = joined.actual_points.where(
                valid & joined.finished & (joined.current < now)
            )
        batches.append(joined)
    return pd.concat(batches, ignore_index=True)


def load(cfg, now, consensus=False):
    rates = pd.read_parquet(cfg.results_dir / "start_rates.parquet")
    if not rates.platform.eq(cfg.profile).all():
        raise ValueError("Mixed platforms")
    sched = pd.read_parquet(cfg.raw_dir / "schedules.parquet")
    games = team_games(sched[sched.season.isin(rates.season)])
    scores = ["team_score", "opp_score"]
    games.loc[games[scores].isna().any(axis=1), scores] = np.nan
    calendar = units.schedule(games)
    eligible = latest_rates(rates, calendar, now)
    skill = eligible[eligible.position.isin(POSITIONS)]
    unit = eligible[eligible.position.isin(["K", "DST"])]
    parts = [unit_rows(cfg, unit, calendar, now)]
    if not skill.empty:
        parts.append(skill_rows(cfg, skill, calendar, now, consensus))
    d = pd.concat(parts, ignore_index=True)
    for col in ["actual", *SOURCES]:
        if col not in d:
            d[col] = np.nan
        d[col] = d[col].where(np.isfinite(d[col]))
    return d


def compare(d, source, limit):
    """Each unordered pair once. Tied choices split credit and expected points."""
    ids = set()
    stats = []
    for _, g in d.groupby("current"):
        if len(g) < 2:
            continue
        i, j = np.triu_indices(len(g), 1)

        def diff(col, g=g, i=i, j=j):
            v = g[col].to_numpy(dtype=float)
            return v[i] - v[j]

        keep = np.ones(len(i), dtype=bool) if limit is None else abs(diff(FINAL)) <= limit
        if not keep.any():
            continue
        ids.update(g.player_id.to_numpy()[np.union1d(i[keep], j[keep])])
        crowd = np.sign(diff("percent_started")[keep])
        other = np.sign(diff(source)[keep])
        if source == "ecr_week_pos_rank":
            other = -other
        actual = diff("actual")[keep]
        stats.append(pd.DataFrame(dict(crowd=crowd, other=other, actual=actual)))
    if not stats:
        return dict(players=0, pairs=0, decisive=0, disagreements=0)
    m = pd.concat(stats)
    y = np.sign(m.actual)
    use = y.ne(0)
    gain = (m.crowd - m.other) * m.actual / 2
    disagree = m.crowd * m.other < 0
    return dict(
        players=len(ids),
        pairs=len(m),
        decisive=use.sum(),
        crowd_ties=m.crowd.eq(0).sum(),
        source_ties=m.other.eq(0).sum(),
        disagreements=disagree.sum(),
        crowd_accuracy=((1 + m.crowd * y) / 2)[use].mean(),
        source_accuracy=((1 + m.other * y) / 2)[use].mean(),
        points_gain=gain.mean(),
        gain_on_disagreements=gain[disagree].mean(),
    )


def reports(d):
    coverage = []
    scores = []
    for key, g in d.groupby(GROUP):
        tags = dict(zip(GROUP, key))
        starts = g.dropna(subset=["percent_started"])
        matched = starts.dropna(subset=[FINAL])
        graded = matched.dropna(subset=["actual"])
        coverage.append(
            dict(
                **tags,
                eligible=len(g),
                started=len(starts),
                with_final=len(matched),
                pending=(~matched.finished).sum(),
                unresolved=(matched.finished & matched.actual.isna()).sum(),
                graded=len(graded),
            )
        )
        for source in [*SOURCES, "percent_owned"]:
            pair = graded.dropna(subset=[source])
            if pair.empty:
                continue
            for limit in [None, 1, 2, 3, 5]:
                scores.append(
                    dict(
                        **tags,
                        source=source,
                        within_points=limit or "all",
                        **compare(pair, source, limit),
                    )
                )
    return pd.DataFrame(
        coverage,
        columns=[*GROUP, "eligible", "started", "with_final", "pending", "unresolved", "graded"],
    ), pd.DataFrame(scores).reindex(
        columns=[
            *GROUP,
            "source",
            "within_points",
            "players",
            "pairs",
            "decisive",
            "crowd_ties",
            "source_ties",
            "disagreements",
            "crowd_accuracy",
            "source_accuracy",
            "points_gain",
            "gain_on_disagreements",
        ]
    )


def summarize(scores):
    """Pool pair counts across distinct groups, keeping each threshold and comparator separate."""
    rows = []
    keys = ["platform", "source", "within_points"]
    for group, d in scores[scores.pairs > 0].groupby(keys, sort=False):

        def average(metric, weight, d=d):
            n = d[weight].sum()
            return (d[metric] * d[weight]).sum() / n if n else np.nan

        rows.append(
            dict(zip(keys, group))
            | dict(
                weeks=len(d[WEEK].drop_duplicates()),
                player_weeks=d.players.sum(),
                pairs=d.pairs.sum(),
                decisive=d.decisive.sum(),
                disagreements=d.disagreements.sum(),
                crowd_accuracy=average("crowd_accuracy", "decisive"),
                source_accuracy=average("source_accuracy", "decisive"),
                points_gain=average("points_gain", "pairs"),
                gain_on_disagreements=average("gain_on_disagreements", "disagreements"),
            )
        )
    return pd.DataFrame(
        rows,
        columns=[
            *keys,
            "weeks",
            "player_weeks",
            "pairs",
            "decisive",
            "disagreements",
            "crowd_accuracy",
            "source_accuracy",
            "points_gain",
            "gain_on_disagreements",
        ],
    )


def refresh_public():
    """Refresh only public grading feeds for seasons represented in the archive."""
    import nflreadpy

    from streamer.data.cache import cached_frame
    from streamer.data.nflverse import load_schedules

    cfg = get_config("espn")
    load_schedules(cfg, refresh=True)
    years = set()
    for profile in ("espn", "yahoo"):
        path = get_config(profile).results_dir / "start_rates.parquet"
        years.update(pd.read_parquet(path, columns=["season"]).season.tolist())
    for year in sorted(years):
        for name in ("player_stats", "rosters_weekly", "snap_counts"):
            loader = getattr(nflreadpy, "load_" + name)
            cached_frame(
                cfg.raw_dir / f"{name}_{year}.parquet",
                lambda fn=loader, y=year: fn(seasons=[y]).to_pandas(),
                refresh=True,
                allow_stale_on_error=False,
            )


def main():
    p = argparse.ArgumentParser()
    p.add_argument("output", type=Path)
    p.add_argument(
        "--consensus", action="store_true", help="include runner-only expert comparisons"
    )
    p.add_argument(
        "--refresh-public", action="store_true", help="refresh nflverse grading inputs first"
    )
    args = p.parse_args()
    if args.refresh_public:
        refresh_public()
    now = pd.Timestamp.now(tz="UTC")
    d = pd.concat([load(get_config(profile), now, args.consensus) for profile in ("espn", "yahoo")])
    coverage, scores = reports(d)
    args.output.mkdir(parents=True, exist_ok=True)
    for name, df in [("coverage", coverage), ("pairs", scores), ("summary", summarize(scores))]:
        df.to_csv(args.output / f"{name}.csv", index=False, float_format="%.6f")
    if coverage.empty:
        print("No eligible pregame observations")
        return
    print(coverage.groupby("platform").sum(numeric_only=True).drop(columns=WEEK).to_string())


if __name__ == "__main__":
    main()

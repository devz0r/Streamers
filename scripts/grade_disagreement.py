"""Walk-forward source disagreement, player ranges and simulated matchup odds."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.special import ndtr

from streamer.config import get_config
from streamer.league.model import PlayerRow
from streamer.roster import disagreement as spread, league_replay as lr, lineup, outcome, projections
from streamer.scoring import EXPECTED_COLUMNS, STAT_COLUMNS, rescore
from streamer.teams import normalize_team

if __package__:
    from . import grade_decision_time as timing
else:
    import grade_decision_time as timing

YEAR = timing.YEAR
ARMS = spread.ARMS


def history(cfg):
    """Public cached inputs only. No downloads or access to live projection feeds."""
    frames = []
    sheet = cfg._profile["offense_scoring"]
    for year in range(2021, YEAR + 1):
        stats = pd.read_parquet(cfg.raw_dir / f"player_stats_{year}.parquet")
        stats = stats.loc[stats.season_type.eq("REG") & stats.position.isin(timing.MAX)].copy()
        stats["fantasy_points_ppr"] = rescore(stats, sheet, "fantasy_points_ppr", STAT_COLUMNS)
        opp = pd.read_parquet(cfg.raw_dir / f"ff_opportunity_{year}.parquet")
        opp = opp.dropna(subset=["player_id"]).astype({"season": int, "week": int}).copy()
        opp["total_fantasy_points_exp"] = rescore(opp, sheet, "total_fantasy_points_exp", EXPECTED_COLUMNS)
        opp["xtd"] = opp[["rec_touchdown_exp", "rush_touchdown_exp"]].sum(axis=1)
        key = ["player_id", "season", "week"]
        frames.append(stats[key + ["position", "targets", "carries", "fantasy_points_ppr"]].merge(
            opp[key + ["total_fantasy_points_exp", "xtd"]], on=key, how="left", validate="many_to_one"))
    return pd.concat(frames, ignore_index=True).sort_values(["player_id", "season", "week"])


def prior_style(h, week):
    mask = h.season.between(YEAR - 2, YEAR - 1) | (h.season.eq(YEAR) & h.week.lt(week))
    return projections.style_features(h.loc[mask])


def archive(cfg):
    def read(source):
        return pd.read_parquet(cfg.raw_dir / f"{source}_{YEAR}.parquet")

    schedules = pd.read_parquet(cfg.raw_dir / "schedules.parquet")
    games = timing.schedule(schedules)
    # Reuse the strict two-clock snapshot filter with a common Sunday cutoff.
    games["waiver"] = games.waiver.dt.normalize().map(
        lambda t: t + pd.DateOffset(days=4) + pd.Timedelta(hours=12, minutes=45))
    raw = timing.reconstruct(games, *timing.commits(cfg.profile, timing.REV))
    selected = raw.checkpoint.eq("kickoff") | (raw.checkpoint.eq("waiver") & raw.week.ge(9))
    rows = timing.eligible(raw.loc[selected], cfg.profile)
    actual = timing.outcomes(read("player_stats"), read("rosters_weekly"), read("snap_counts"),
                             games, cfg._profile["offense_scoring"])
    rows = rows.merge(actual, on=timing.KEY + ["team"], how="left", validate="many_to_one")
    if rows.actual.isna().any():
        raise ValueError("Incomplete labels in the fixed archive")
    rows["mean_points"] = rows.blended_projection
    rows["checkpoint"] = rows.checkpoint.replace({"waiver": "sunday"})
    opponent = {}
    for g in schedules.loc[schedules.season.eq(YEAR) & schedules.game_type.eq("REG")].itertuples():
        a, b = normalize_team(g.home_team), normalize_team(g.away_team)
        opponent[g.week, a], opponent[g.week, b] = b, a
    rows["opponent"] = [opponent[w, t] for w, t in zip(rows.week, rows.team)]
    h = history(cfg)
    table = projections.sd_table(h.loc[h.season.lt(YEAR)], cfg)
    for week, batch in rows.groupby("week"):
        style = prior_style(h, week).to_dict("index")
        widths = []
        for p in batch.itertuples():
            sd = projections.lookup_sd(table, p.position, p.projection)
            if p.nfl_id in style:
                f = style[p.nfl_id]
                sd *= outcome.spread_factor(p.position, f["td"], f["rec"], f["vol"], 1.)
            widths.append(round(sd, 2))
        rows.loc[batch.index, "sd"] = widths
    return rows.sort_values(["week", "checkpoint", "nfl_id"]).reset_index(drop=True)


def walk(frame):
    """Keep every test week held out of its own fit, including Sunday games."""
    x = spread.design(frame, timing.sources(frame))
    grid = spread.reference(frame)
    y = spread.training_response(frame, grid)
    for week in range(6, 15):
        train = (frame.week < week) & frame.checkpoint.eq("kickoff")
        test = frame.week.eq(week)
        cut = x.loc[train, "gap"].quantile([.25, .75])
        factors, beta = spread.fit(x.loc[train], y[train], x.loc[test])
        group = np.select([x.loc[test, "gap"].le(cut.iloc[0]), x.loc[test, "gap"].ge(cut.iloc[1]),
                           x.loc[test, "gap"].isna()], ["low", "high", "missing"], "middle")
        rows = frame.loc[test].assign(group=group, beta=beta, gap=x.loc[test, "gap"])
        curves = {arm: spread.widen(grid[test], factors[arm]) for arm in ARMS}
        for arm, q in curves.items():
            np.testing.assert_allclose(q.mean(axis=1), curves["base"].mean(axis=1), atol=1e-10)
        yield rows.reset_index(drop=True), curves


def player_results(rows, curves):
    use = rows.checkpoint.eq("kickoff")
    scores = rows.loc[use, ["week", "group", "beta", "gap", "position", "mean_points", "actual", "sd"]].copy()
    for arm, q in curves.items():
        for key, value in spread.metrics(q[use], scores.actual.to_numpy()).items():
            scores[arm + "_" + key] = value
    return scores


def contests(pool, fmt, rng, n=128):
    """Construct paired, disjoint sides using pregame forecasts only."""
    ranked = pool.sort_values("mean_points", ascending=False, kind="stable")
    counts = fmt.slot_counts
    flex = counts["FLEX"]
    by_pos = {p: ranked.loc[ranked.position.eq(p)].index.to_numpy()[:counts[p] * fmt.n_teams]
              for p in ("QB", "RB", "WR", "TE")}
    for _ in range(n):
        for attempt in range(200):
            a, b = [], []
            for pos, ids in by_pos.items():
                k = counts[pos]
                picks = rng.choice(ids, size=2*k, replace=False)
                a.extend(picks[:k])
                b.extend(picks[k:])
            left = ranked.loc[~ranked.position.eq("QB") & ~ranked.index.isin(a + b)]
            # Reserve the usual starting RB/WR/TE for the rest of the league.
            flex_pool = left.loc[~left.index.isin(np.concatenate(list(by_pos.values())))]
            picks = rng.choice(flex_pool.index[:fmt.n_teams * flex], size=2*flex, replace=False)
            a.extend(picks[:flex])
            b.extend(picks[flex:])
            last = pool.loc[a[-1]]
            choices = left.loc[~left.index.isin(picks) & left.position.eq(last.position)
                               & left.mean_points.sub(last.mean_points).abs().le(2.)]
            if not choices.empty:
                alt = rng.choice(choices.index)
                if pool.at[alt, "mean_points"] > last.mean_points:
                    a[-1], alt = alt, a[-1]
                yield a, b, alt
                break
        else:
            raise ValueError("Insufficient pregame alternatives")


def common_draws(pool, rng, n=16384):
    players = [PlayerRow(player_id=r.nfl_id, name=r.nfl_id, team=r.team, position=r.position,
                         nfl_opponent=r.opponent, projection=r.mean_points) for r in pool.itertuples()]
    projections.assign_roles(players)
    root = np.linalg.cholesky(lineup.correlation_matrix(players))
    normal = rng.standard_normal((n, len(pool))) @ root.T
    indices = (ndtr(normal) * len(spread.PROBS)).astype(int)
    return np.minimum(indices, len(spread.PROBS) - 1).T


def win(margin):
    return float(lineup.calibrated(np.mean(margin > 0) + .5 * np.mean(margin == 0)))


def matchup_results(rows, curves, fmt, sims=16384, seed=2000):
    use = rows.checkpoint.eq("sunday")
    pool = rows.loc[use].reset_index(drop=True)
    week = int(pool.week.iloc[0])
    indices = common_draws(pool, np.random.default_rng(seed + week), n=sims)
    draws = {arm: np.take_along_axis(q[use], indices, axis=1) for arm, q in curves.items()}
    actual = pool.actual.to_numpy()
    records = []
    for a, b, alt in contests(pool.drop(columns="actual"), fmt, np.random.default_rng(1000 + week)):
        margin = round(actual[a].sum() - actual[b].sum(), 6)
        alternate = round(margin + actual[alt] - actual[a[-1]], 6)
        won = float(margin > 0) + .5 * (margin == 0)
        win_alt = float(alternate > 0) + .5 * (alternate == 0)
        row = dict(week=week, won=won)
        for arm, scores in draws.items():
            diff = scores[a].sum(axis=0) - scores[b].sum(axis=0)
            p = win(diff)
            swap = win(diff + scores[alt] - scores[a[-1]]) > p
            row[arm + "_p"] = p
            row[arm + "_swap"] = swap
            row[arm + "_wins"] = win_alt if swap else won
            row[arm + "_brier"] = (won - p)**2
            row[arm + "_log"] = -won * np.log(p) - (1 - won) * np.log1p(-p)
        records.append(row)
    return pd.DataFrame(records)


def run(profile, sims, seed):
    cfg = get_config(profile)
    lineup.use_profile(cfg)
    players, matches = [], []
    for rows, curves in walk(archive(cfg)):
        players.append(player_results(rows, curves))
        if rows.week.iloc[0] >= 9:
            matches.append(matchup_results(rows, curves, lr.FORMATS[profile], sims, seed))
        print(profile, "week", rows.week.iloc[0], "complete", flush=True)
    return pd.concat(players, ignore_index=True), pd.concat(matches, ignore_index=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", choices=lr.FORMATS)
    parser.add_argument("output", type=Path)
    parser.add_argument("--draws", type=int, default=16384)
    parser.add_argument("--seed", type=int, default=2000, help="Score draws only, lineups stay fixed")
    args = parser.parse_args()
    players, matches = run(args.profile, args.draws, args.seed)
    args.output.mkdir(parents=True, exist_ok=True)
    players.to_parquet(args.output / "players.parquet", index=False)
    matches.to_parquet(args.output / "matches.parquet", index=False)

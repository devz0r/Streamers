"""Grade same-game draws against public outcomes, retaining anonymous paired scores."""
import argparse
from pathlib import Path
import pickle

import numpy as np
import pandas as pd

from build_skill_tails import archived
from streamer.config import get_config
from streamer.league.model import PlayerRow
from streamer.roster import futures, lineup
from streamer.teams import normalize_team

ORDER = ["QB", "RB", "WR", "TE", "DST"]


def crps(x, y):
    """Empirical CRPS along rows, in fantasy points."""
    n = x.shape[1]
    weights = (2 * np.arange(n) + 1 - n) / n
    return np.mean(abs(x - y[:, None]) - np.sort(x, axis=1) * weights, axis=1)


def variants(x, rng):
    """Independently permute player columns over all or half the game draws."""
    yield "current", x
    for name, count in [("independent", len(x)), ("half", len(x)//2)]:
        altered = x.copy()
        altered[:count] = rng.permuted(x[:count], axis=0)
        yield name, altered


def grade(players, scores, draws, rng):
    i, j = np.triu_indices(len(players), 1)
    valid = np.isfinite(scores[i]) & np.isfinite(scores[j])
    i, j = i[valid], j[valid]
    if not len(i):
        return pd.DataFrame()
    groups = []
    for a, b in zip(i, j):
        left, right = players[a], players[b]
        pair = sorted((left.position, right.position), key=ORDER.index)
        groups.append(("same" if left.team == right.team else "opp") + "_" + "_".join(pair))
    sd = draws.std(axis=0)
    z = (draws - draws.mean(axis=0)) / np.where(sd > 1e-4, sd, np.nan)
    errors = (scores - draws.mean(axis=0)) / np.where(sd > 1e-4, sd, np.nan)
    swap = np.array([ORDER.index(players[a].position) > ORDER.index(players[b].position)
                     for a, b in zip(i, j)])
    results = dict(pair=groups, predicted=(z[:, i]*z[:, j]).mean(axis=0),
                   left=np.where(swap, errors[j], errors[i]), right=np.where(swap, errors[i], errors[j]))
    for model, matrix in variants(draws, rng):
        for metric, sign in [("sum", 1), ("diff", -1)]:
            x = matrix[:, i] + sign * matrix[:, j]
            results[model + "_" + metric] = crps(x.T, scores[i] + sign*scores[j])
    return pd.DataFrame(results)


def simulate(players, rng):
    members = tuple((p.team == players[0].team, p.role) for p in players)
    root = futures._game_factor(members)
    if not np.allclose(root @ root.T, lineup.correlation_matrix(players), atol=1e-8):
        raise ValueError("Inconsistent game correlations")
    return lineup.sample_points(players, 2048, rng)


def historical(folder, data, profile, rng):
    weekly = pickle.loads((folder / f"{profile}-weekly.pkl").read_bytes())
    units = pd.read_parquet(folder / f"{profile}-units.parquet")
    defenses = {gid: batch for gid, batch in units[units.position == "DST"].groupby("game_id")}
    for (year, week), batch in data[data.profile == profile].groupby(["year", "week"]):
        lookup = {p.player_id: p for p in weekly[year, week]}
        for gid, frame in batch.groupby("game_id"):
            players, labels = [], []
            for row in frame.sort_values("player").itertuples():
                p = lookup[row.player]
                if p.projection != row.forecast or p.locked or p.actual_points is not None:
                    raise ValueError("Stale projection")
                players.append(p)
                labels.append(row.score)
            for unit in defenses[gid].sort_values("team").itertuples():
                team = normalize_team(unit.team)
                players.append(PlayerRow(player_id="dst-"+team, name="Defense", team=team,
                                         position="DST", role="DST", nfl_opponent=normalize_team(unit.opponent),
                                         projection=round(unit.expected_points, 2),
                                         projection_sd=round(max(1., (unit.ceiling-unit.floor)/2.07), 2)))
                labels.append(unit.fantasy_points)
            if len(defenses[gid]) != 2 or any(not p.role or {p.team, p.nfl_opponent} !=
                                              {players[-1].team, players[-2].team} for p in players):
                raise ValueError("Missing role or opponent")
            yield gid, players, np.asarray(labels), simulate(players, rng)


def build(folder, panel, output):
    output.mkdir(exist_ok=True, parents=True)
    archive = archived(output, paired=True)
    s = pd.read_parquet(get_config("espn").raw_dir / "schedules.parquet")
    totals = s.set_index("game_id").total_line
    games = {(r.week, normalize_team(t)): r.game_id for r in s[s.season.eq(2026) & s.game_type.eq("REG")].itertuples()
             for t in (r.away_team, r.home_team)}
    archive["game_id"] = [games[w, t] for w, t in zip(archive.week, archive.team_key)]
    data = pd.read_parquet(panel).query("year < 2026")
    frames = []
    for profile in ("espn", "yahoo"):
        rng = np.random.default_rng(1977)
        def record(gid, players, labels, samples):
            total = totals.at[gid]
            band = "unknown" if pd.isna(total) else "low" if total < 42 else "mid" if total < 48 else "high"
            frame = grade(players, labels, samples, rng)
            if not frame.empty:
                frames.append(frame.assign(profile=profile, year=int(gid[:4]), game=gid, band=band))

        for args in historical(folder, data, profile, rng):
            record(*args)
        for gid, rows in archive[archive.profile == profile].groupby("game_id"):
            players = [PlayerRow(player_id=str(i), name="", team=r.team_key, position=r.position)
                       for i, r in enumerate(rows.itertuples())]
            record(gid, players, rows.score.to_numpy(), np.column_stack(rows.draws))
    result = pd.concat(frames, ignore_index=True)
    result["game"] = pd.factorize(result.game, sort=True)[0]
    result.to_csv(output / "correlations.csv.gz", index=False, float_format="%.7f",
                  compression={"method": "gzip", "mtime": 0})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("folder", "panel", "output"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    build(args.folder, args.panel, args.output)

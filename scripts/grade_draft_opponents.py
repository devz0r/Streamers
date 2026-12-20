"""Offline two-room transfer check. Print and save aggregates only."""

import argparse
import csv
from pathlib import Path

import numpy as np
import pandas as pd

from streamer.roster import draft_opponents as op
from streamer.roster.players import normalize_name

FORMATS = {"espn": (10, 16), "yahoo": (14, 15)}


def read(path, league):
    teams, rounds = FORMATS[league]
    with path.open() as f:
        rows = list(csv.DictReader(f))
    if len(rows) != teams * rounds or len(
        {r["platform_player_id"] for r in rows if r["platform_player_id"]}
    ) != len(rows):
        raise ValueError("Incomplete or duplicate picks")
    for i, r in enumerate(rows):
        if (
            r["platform"] != league
            or r["season"] != "2026"
            or int(r["overall"]) != i + 1
            or int(r["round"]) != i // teams + 1
            or int(r["seat"]) != op.seat(i, teams) + 1
        ):
            raise ValueError("Unexpected order or season")
    picks = np.array([op.POSITIONS.index(r["position"]) for r in rows])
    names = [normalize_name(r["player"]) for r in rows]
    if len(set(zip(picks, names))) != len(rows):
        raise ValueError("Ambiguous player identity")
    return picks, names


def prior_board(year=2025):
    path = Path(__file__).resolve().parents[1] / f"data/raw/player_stats_{year}.parquet"
    d = pd.read_parquet(path)
    d = d[(d.season == year) & (d.season_type == "REG") & d.position.isin(op.POSITIONS[:4])].copy()
    d["key"] = d.player_display_name.map(normalize_name)
    d = d[d.groupby(["position", "key"]).player_id.transform("nunique") == 1]
    table = d.groupby(["position", "key"]).fantasy_points_ppr.sum().reset_index()
    table = table[table.fantasy_points_ppr > 0].sort_values(
        ["fantasy_points_ppr", "key"], ascending=[False, True]
    )
    if not set(op.POSITIONS[:4]).issubset(table.position):
        raise ValueError("Missing prior-year skill rankings")
    return [table[table.position == pos].key.tolist() for pos in op.POSITIONS[:4]]


def scores(pred, actual):
    p = np.clip(pred, 1e-6, 1 - 1e-6)
    y = np.asarray(actual, dtype=float)
    return dict(
        n=len(y),
        events=int(y.sum()),
        predicted=p.sum(),
        brier=np.mean((p - y) ** 2),
        logloss=-np.mean(y * np.log(p) + (1 - y) * np.log1p(-p)),
    )


def grade(league, room, other, training, board, stage):
    return evaluate(league, room, board, op.fit(training[0], *FORMATS[other], stage),
                    op.rank_rates(board, *training))


def evaluate(league, room, board, model, hazards):
    picks, names = room
    teams, rounds = FORMATS[league]
    stage = model.stage
    pool = [list(v) for v in board]
    matched = [0, 0]
    diagnostics = {k: ([], []) for k in ("backup_QB", "backup_TE", "run_after_two")}
    forecasts = []
    labels = []
    demand = []
    taken = []
    risks = []
    outcomes = []
    for i, (band, held, recent) in enumerate(op.observations(picks, teams, rounds)):
        p = picks[i]
        probs = model.probabilities(band, held, recent)
        forecasts.append(probs)
        labels.append(p)
        for j in (0, 3):
            if held[j]:
                pred, truth = diagnostics["backup_" + op.POSITIONS[j]]
                pred.append(probs[j])
                truth.append(p == j)
        if i >= 2 and picks[i - 1] == picks[i - 2]:
            pred, truth = diagnostics["run_after_two"]
            pred.append(probs[picks[i - 1]])
            truth.append(p == picks[i - 1])
        if p < 4:
            matched[1] += 1
            if names[i] in pool[p]:
                matched[0] += 1
                pool[p].remove(names[i])
        draws = op.next_turn(model, teams, rounds, picks[: i + 1], seed=73 + i)
        if draws is None or draws[0].sum() == 0:
            continue
        gap = draws[0].sum()
        future = slice(i + 1, i + 1 + gap)
        future_counts = np.bincount(picks[future], minlength=6)
        # Score demand at each depth even when the candidate identity is unknown.
        for pos in range(6):
            for rank in range(1, 4):
                demand.append((np.sum(draws[:, pos] >= rank) + 0.5) / (len(draws) + 1))
                taken.append(future_counts[pos] >= rank)
        selected = set(zip(picks[future], names[future]))
        for key, prob in op.availability(draws, pool, hazards).items():
            risks.append(1 - prob)
            outcomes.append(key in selected)
    probs = np.array(forecasts)
    pos_loss = -np.log(probs[np.arange(len(picks)), labels]).mean()
    pos_brier = np.square(probs - np.eye(6)[labels]).sum(axis=1).mean()
    info = dict(league=league, model=stage)
    results = [
        dict(**info, target="position", n=len(picks), logloss=pos_loss, brier=pos_brier),
        dict(**info, target="demand", **scores(demand, taken)),
        dict(
            **info,
            target="player_taken",
            **scores(risks, outcomes),
            matched=matched[0],
            skill=matched[1],
        ),
    ]
    for target, (pred, truth) in diagnostics.items():
        if pred:
            results.append(dict(**info, target=target, **scores(pred, truth)))
    for low, high in [(0, 0.1), (0.1, 0.25), (0.25, 0.5), (0.5, 1.01)]:
        ix = (np.array(risks) >= low) & (np.array(risks) < high)
        if ix.any():
            results.append(
                dict(
                    **info,
                    target=f"risk_{low}",
                    **scores(np.array(risks)[ix], np.array(outcomes)[ix]),
                )
            )
    simulated, rosters = op.simulate(model, teams, rounds, [], teams * rounds, 2048, 501)
    _, actual = op.simulate(model, teams, rounds, picks, len(picks), 1, 0)
    stats = []
    for j, pos in enumerate(op.POSITIONS):
        for metric, func in [
            ("total", lambda a, r: (a == j).sum(axis=1)),
            ("second_or_more", lambda a, r: (r[:, :, j] >= 2).sum(axis=1)),
            (
                "first",
                lambda a, r: np.where(
                    (a == j).any(axis=1), (a == j).argmax(axis=1) + 1, a.shape[1] + 1
                ),
            ),
            (
                "three_in_row",
                lambda a, r: ((a[:, :-2] == j) & (a[:, 1:-1] == j) & (a[:, 2:] == j)).sum(axis=1),
            ),
        ]:
            vals = func(simulated, rosters)
            stats.append(
                dict(
                    **info,
                    position=pos,
                    metric=metric,
                    observed=func(picks[None, :], actual)[0],
                    mean=vals.mean(),
                    p10=np.quantile(vals, 0.1),
                    p90=np.quantile(vals, 0.9),
                )
            )
    return results, stats


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("private", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    rooms = {lg: read(args.private / f"{lg}.csv", lg) for lg in FORMATS}
    board = prior_board()
    results, stats = [], []
    for lg, other in [("espn", "yahoo"), ("yahoo", "espn")]:
        for stage in op.STAGES:
            r, s = grade(lg, rooms[lg], other, rooms[other], board, stage)
            results.extend(r)
            stats.extend(s)
    args.output.mkdir(parents=True, exist_ok=False)
    pd.DataFrame(results).to_csv(
        args.output / "draft_opponent_scores.csv", float_format="%.6f", index=False
    )
    pd.DataFrame(stats).to_csv(
        args.output / "draft_opponent_rooms.csv", float_format="%.3f", index=False
    )

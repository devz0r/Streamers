"""Rebuild selection paths from public inputs. Keep intermediate tables local."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd
from rank_draft import RULES, Board, fd, pt

WIDTHS = (1, 2, 4, 8, "all")
TURN = ["profile", "year", "rep", "weight", "seat", "round"]


def shortlist(available, points):
    """Inputs are ordered by market price. Resolve equal forecasts by that order."""
    if not available:
        raise ValueError("No available players")
    for width in WIDTHS:
        pool = available if width == "all" else available[:width]
        yield str(width), max(pool, key=points.get), pool


def trace(job):
    _, profile, year, pool, _, (estimates, _), _ = job
    board = Board(pool, profile, estimates)
    points = dict(zip(board.keys, board.points))
    picks = []
    choices = []
    for weight in (0.35, 0.65):
        for rep in range(3):
            for mine in range(board.n):
                seed = year * 10000 + rep * 100 + mine
                for policy in ("adp", *RULES):

                    def record(
                        prefix,
                        base,
                        options,
                        order,
                        *,
                        policy=policy,
                        seed=seed,
                        mine=mine,
                        rep=rep,
                        weight=weight,
                    ):
                        rd = len(prefix) // board.n + 1
                        if rd > board.rounds:
                            return base
                        meta = (profile, year, rep, weight, mine + 1, rd)
                        if policy == "adp":
                            gone = set(prefix)
                            available = [k for k in order[pool[base][0]] if k not in gone]
                            if available[0] != base:
                                raise ValueError("Different ADP leader")
                            for width, k, group in shortlist(available, points):
                                choices.append((*meta, width, base, k, group))
                            pick = base
                        else:
                            pick = board.choose(policy, seed, mine, prefix, base, options, order)
                        picks.append((*meta, policy, base, pick))
                        return pick

                    fd.draft(pool, profile, seed, mine, weight, "adp", choose=record)
    return picks, choices


def build(public, root, status, output):
    # The weekly season engine is never invoked. Historical grades stay separate.
    jobs, errors = pt.tasks(public, root, status, None)
    with ProcessPoolExecutor(max_workers=4) as executor:
        batches = list(executor.map(trace, jobs))
    picks = pd.DataFrame(
        [x for rows, _ in batches for x in rows], columns=TURN + ["policy", "base", "pid"]
    )
    choices = pd.DataFrame(
        [x for _, rows in batches for x in rows], columns=TURN + ["width", "base", "pid", "pool"]
    )
    output.mkdir()
    for key, d in dict(grades=errors, picks=picks, choices=choices).items():
        d.to_parquet(output / f"{key}.parquet", index=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for name in ("public", "root", "status", "output"):
        parser.add_argument(name, type=Path)
    a = parser.parse_args()
    build(a.public, a.root, a.status, a.output)

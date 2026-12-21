"""Paired offline championship search experiment with common random numbers."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd
import player_title as pt

td = pt.td
KEYS = ["profile", "season", "weight", "rep", "seat"]
FACTORS = ("player", "position", "confirm")
ARMS = tuple(product((False, True), repeat=3))
ROOT = Path(__file__).resolve().parents[1] / "reports"


def name(arm):
    return "+".join(k for k, on in zip(FACTORS, arm) if on) or "original"


class Paired(td.Search):
    def __init__(self, pool, model, profile, mine, seed, *, arm):
        player, shocks, price = model
        estimates = {k: player[k] for k in price} if arm[0] else price
        super().__init__(pool, estimates, profile, mine, seed)
        self.arm = arm
        self.seed = seed
        self.model = model
        self.profile = profile
        if arm[1]:
            # Replay the original availability uniforms in price order.
            self.strength = pt.lineup(
                pool,
                estimates,
                shocks,
                self.flex,
                np.random.default_rng([seed, 91271]),
                shock_rng=np.random.default_rng([seed, 91272]),
            )

    def noise(self):
        if not self.arm[1]:
            return super().noise()
        weekly = self.rng.normal(0, 24, (td.DRAWS, 17, self.n))
        self.rng.normal(0, 8, (td.DRAWS, 1, self.n))  # preserve the next completion
        return weekly

    def compare(self, prefix, choices):
        self.board = tuple(choices)
        odds = super().compare(prefix, choices)
        j = int(odds.argmax())
        self.proposed = int(odds[j] - odds[0] >= 0.01)
        if self.arm[2] and self.proposed:
            round_number = len(prefix) // self.n + 1
            check = Paired(
                self.pool,
                self.model,
                self.profile,
                self.mine,
                self.seed + 1000000 * round_number,
                arm=(*self.arm[:2], False),
            )
            a, b = check.compare(prefix, [choices[0], choices[j]])
            if b - a < 0.01:
                return np.full_like(odds, odds[0])
        return odds

    def __call__(self, *args):
        pick = super().__call__(*args)
        self.traces[-1].update(
            proposed=self.proposed, board=self.board if not any(self.arm) else ()
        )
        return pick


def run(item):
    task, arm = item
    rows, traces = td.run(task, partial(Paired, arm=arm), name(arm))
    for row in traces:
        row["policy"] = name(arm)
    return rows, traces


def margins(choices, errors):
    lookup = {
        (profile, year): d.set_index("pid")
        for (profile, year), d in errors[errors.method == "price"].groupby(["profile", "year"])
    }
    player = {
        (profile, year): d.set_index("pid").projected
        for (profile, year), d in errors[errors.method == "player"].groupby(["profile", "year"])
    }
    rows = []
    for turn in choices[choices.policy == "original"].itertuples():
        key = turn.profile, turn.season
        d = lookup[key]
        base = turn.board[0]
        for k in turn.board:
            if k not in d.index:
                continue
            actual = d.at[k, "points"]
            for method, pred in (("price", d.projected), ("player", player[key])):
                gap = right = np.nan
                if k != base and base in d.index:
                    truth = actual - d.at[base, "points"]
                    edge = pred[k] - pred[base]
                    gap = abs(truth - edge)
                    if truth:
                        right = 0.5 if edge == 0 else float(truth * edge > 0)
                rows.append(
                    dict(
                        profile=turn.profile,
                        season=turn.season,
                        round=turn.round,
                        method=method,
                        error=abs(actual - pred[k]),
                        gap=gap,
                        right=right,
                    )
                )
    d = expand(pd.DataFrame(rows), "round", "season")
    return d.groupby(["profile", "season", "round", "method"], as_index=False).agg(
        candidates=("error", "size"),
        mae=("error", "mean"),
        pairs=("gap", "count"),
        gap_mae=("gap", "mean"),
        nonties=("right", "count"),
        accuracy=("right", "mean"),
    )


def expand(d, *keys):
    for key in keys:
        d = pd.concat([d, d.assign(**{key: "all"})], ignore_index=True)
    return d


def main():
    parser = argparse.ArgumentParser()
    for key in ("public", "root", "status", "weekly", "output"):
        parser.add_argument(key, type=Path)
    parser.add_argument("--additional", action="store_true")
    a = parser.parse_args()
    a.output.mkdir()
    jobs, errors = pt.tasks(a.public, a.root, a.status, a.weekly, include_price=True)
    if a.additional:
        jobs = [(*job[:-1], rep) for job in jobs for rep in (1, 2)]
    boards = []
    with ProcessPoolExecutor(max_workers=4) as executor:
        for i, (rows, traces) in enumerate(executor.map(run, product(jobs, ARMS))):
            choices = pd.DataFrame(traces)
            if not i % len(ARMS):
                boards.append(choices)
            pd.DataFrame(rows).to_csv(a.output / f"seats{i}.csv", index=False, float_format="%.6f")
            choices.drop(columns="board").to_csv(
                a.output / f"choices{i}.csv", index=False, float_format="%.6f"
            )
            print(i + 1, flush=True)
    margins(pd.concat(boards), errors).to_csv(
        a.output / "margins.csv", index=False, float_format="%.6f"
    )


if __name__ == "__main__":
    main()

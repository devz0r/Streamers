"""Offline ranking study. Only the common season grader sees current outcomes."""

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path

import numpy as np
import pandas as pd
import player_title as pt

fd = pt.fd
POS = fd.SKILL
NEEDS = fd.dr.lr.NEEDS
FLOORS = {"QB": 13, "RB": 6, "WR": 6, "TE": 5}
RULES = ("points", "vbd", "immediate", "pair")
STATES = 32
ROOMS = 8


def replacement(positions, values, teams, flex):
    """Globally fill dedicated slots then all flex slots from eligible leftovers."""
    extra = []
    for p in POS:
        ordered = sorted((v for key, v in values.items() if positions[key] == p), reverse=True)
        extra.extend((v, p) for v in ordered[teams * NEEDS[p] :])
    available = sorted(((v, p) for v, p in extra if p != "QB"), reverse=True)[teams * flex :]
    available.extend((v, p) for v, p in extra if p == "QB")
    return {p: max(v for v, pos in available if p == pos) for p in POS}


def cutoffs(active, flex):
    """For each state, find the lowest value an addition must beat to start."""
    dedicated = []
    extras = [np.full((flex, STATES), 6.0)]
    for p in POS:
        k = NEEDS[p]
        stack = np.sort(np.vstack([np.full((k, STATES), FLOORS[p]), *active[p]]), axis=0)
        dedicated.append(stack[-k])
        if p != "QB":
            extras.append(stack[:-k])
    threshold = np.sort(np.vstack(extras), axis=0)[-flex]
    return np.stack(
        [row if p == "QB" else np.minimum(row, threshold) for p, row in zip(POS, dedicated)]
    )


def gains(active, flex, pos, mu, prob, *, pairs=True):
    """Integrate over the two additions analytically, sharing roster availability."""
    before = cutoffs(active, flex)
    single = np.maximum(mu[:, None] - before[pos], 0).mean(axis=1) * prob
    if not pairs:
        return single, None
    # The second player's threshold rises only over the score range where
    # both compete for the last slot. Compute that overlap up to min(x,y).
    overlap = np.empty((len(POS), len(mu)))
    for j, p in enumerate(POS):
        after = cutoffs({**active, p: [*active[p], np.full(STATES, np.inf)]}, flex)
        overlap[j] = np.maximum(np.minimum(mu[:, None], after[pos]) - before[pos], 0).mean(axis=1)
    shared = overlap[pos[:, None], np.arange(len(pos))]
    shared = np.where(mu[None, :] <= mu[:, None], shared, shared.T)
    return single, single[:, None] + single[None, :] - shared * prob[:, None] * prob[None, :]


def continuation(joint, pos, legal, ranks, gap):
    """Maximize after the survivor set is known. Average before choosing now."""
    allowed = legal[pos[:, None], pos[None, :]]
    np.fill_diagonal(allowed, False)
    scores = np.where(allowed, joint, -np.inf)
    total = np.zeros(len(pos))
    for rank in ranks:
        # If our pick would go before the cutoff, opponents consume one more.
        available = rank[None, :] >= gap + (rank[:, None] < gap)
        total += np.max(np.where(available, scores, -np.inf), axis=1)
    return total / len(ranks)


class Board:
    def __init__(self, pool, profile, estimates):
        fmt = fd.dr.lr.FORMATS[profile]
        self.n = fmt.n_teams
        self.flex = fmt.slot_counts["FLEX"]
        self.rounds = sum(fmt.slot_counts.values()) + (7 if profile == "espn" else 5)
        self.keys = sorted(estimates, key=lambda k: (pool[k][1].mean(), k))
        self.index = {k: i for i, k in enumerate(self.keys)}
        self.positions = {k: pool[k][0] for k in self.keys}
        self.pos = np.array([POS.index(self.positions[k]) for k in self.keys])
        self.prices = np.stack([pool[k][1] for k in self.keys])
        self.mean = self.prices.mean(axis=1)
        self.mu, self.prob = np.array([estimates[k] for k in self.keys]).T
        self.points = self.mu * self.prob * 17
        levels = replacement(self.positions, dict(zip(self.keys, self.points)), self.n, self.flex)
        self.vbd = self.points - np.array([levels[self.positions[k]] for k in self.keys])

    def selector(self, rule, seed, mine):
        return partial(self.choose, rule, seed, mine)

    def choose(self, rule, seed, mine, prefix, base, options, order):
        if len(prefix) >= self.n * self.rounds:
            return base  # Retain ADP for both unit rounds.
        scores = self.rank(rule, seed, mine, prefix, options)
        return scores[0][0]

    def rank(self, rule, seed, mine, prefix, options):
        """Return all legal players with scores in descending order, ADP breaks ties."""
        free = np.ones(len(self.keys), bool)
        free[[self.index[k] for k in prefix]] = False
        idx = np.flatnonzero(free & np.isin(self.pos, [POS.index(p) for p in options]))
        if rule in ("points", "vbd"):
            score = getattr(self, rule)[idx]
            tie = np.zeros(len(idx))
        else:
            if rule not in ("immediate", "pair"):
                raise ValueError(rule)
            rng = np.random.default_rng([seed, len(prefix), 317])
            active = {p: [] for p in POS}
            for i, k in enumerate(prefix):
                if fd.seat(i, self.n) == mine:
                    j = self.index[k]
                    active[self.positions[k]].append(
                        self.mu[j] * (rng.random(STATES) < self.prob[j])
                    )
            remaining = self.rounds - len(prefix) // self.n
            pos = self.pos[idx]
            single, joint = gains(
                active,
                self.flex,
                pos,
                self.mu[idx],
                self.prob[idx],
                pairs=rule == "pair" and remaining > 1,
            )
            tie = single
            score = single
            if joint is not None:
                counts = Counter({p: len(active[p]) for p in POS})
                legal = np.zeros((len(POS), len(POS)), bool)
                for p in options:
                    allowed = fd.legal(counts + Counter([p]), remaining - 1)
                    legal[POS.index(p)] = [q in allowed for q in POS]
                refs = rng.integers(self.prices.shape[1], size=ROOMS)
                price = self.mean[:, None] + self.prices[:, refs]
                price[~free] = np.inf
                ranks = price.argsort(axis=0, kind="stable").argsort(axis=0)[idx].T
                gap = 2 * (self.n - 1 - len(prefix) % self.n)
                score = continuation(joint, pos, legal, ranks, gap)
                if not np.isfinite(score).all():
                    raise ValueError("Exhausted second choices")
        order = np.lexsort((idx, -tie.round(10), -score.round(10)))
        return [(self.keys[idx[i]], float(score[i])) for i in order]


def run(job):
    weekly, profile, year, pool, missing, (estimates, _), _ = job
    board = Board(pool, profile, estimates)
    selectors = {"adp": None, **{k: partial(board.selector, k) for k in RULES}}
    return fd.run((weekly, profile, year, pool, missing, 3), selectors)


def main():
    parser = argparse.ArgumentParser()
    for k in ("public", "root", "status", "weekly", "output"):
        parser.add_argument(k, type=Path)
    a = parser.parse_args()
    jobs, _ = pt.tasks(a.public, a.root, a.status, a.weekly)
    with ProcessPoolExecutor(max_workers=4) as executor:
        batches = list(executor.map(run, jobs))
    pd.DataFrame([r for batch in batches for r in batch]).to_csv(
        a.output, index=False, float_format="%.6f", mode="x"
    )


if __name__ == "__main__":
    main()

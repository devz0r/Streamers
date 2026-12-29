"""Provably optimal drafts inside a stated model, and what they are worth outside it.

Model: opponents take the next name on a known list, forecasts are correct, and players miss
weeks independently. A roster is reachable exactly when its i-th earliest listed player is
listed no earlier than our i-th pick, so the best roster is a mixed-integer program.
Offline research only.
"""

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path

import draft_scoring_market as study
import numpy as np
import pandas as pd
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import coo_matrix

fd = study.fd
rd = study.rd
td = study.pt.td
FLOORS = {**rd.FLOORS, "FLEX": 6}
CAPS = fd.dr.lr.CAPS
GAP = 1e-3


def turns(n, rounds, mine):
    return [i for i in range(n * rounds) if fd.seat(i, n) == mine]


def solve(pos, mu, active, listing, picks, held, flex, rounds, *, limit=60):
    """Best completion of a roster.

    pos, mu, active cover free players then held ones. listing gives each free player's place
    among free players from 1, picks our remaining turns on that scale. Returns (chosen indexes,
    weekly points over the waiver floors, proven upper bound).
    """
    n, states = active.shape
    free = n - held
    rows, cols, vals, low, high = [], [], [], [], []

    def add(index, coefficient, lo, hi):
        rows.extend([len(low)] * len(index))
        cols.extend(index)
        vals.extend(coefficient)
        low.append(lo)
        high.append(hi)

    add(range(free), np.ones(free), len(picks), len(picks))
    for j, k in enumerate(picks):
        early = np.flatnonzero(listing < k)
        if len(early):
            add(early, np.ones(len(early)), 0, j)
    for p in rd.POS:
        have = sum(pos[free:] == p)
        index = np.flatnonzero(pos[:free] == p)
        add(index, np.ones(len(index)), max(0, rd.NEEDS[p] - have), CAPS[p] - have)
    # One lineup per availability state, valued over the waiver floor in each slot.
    slots = [(i, s) for i in range(n) for s in {pos[i], "FLEX" if pos[i] != "QB" else pos[i]}]
    slots = sorted((i, s) for i, s in slots if mu[i] > FLOORS[s])
    objective = [np.zeros(free)]
    members = {}
    count = free
    for i, s in slots:
        on = np.flatnonzero(active[i])
        objective.append(np.full(len(on), -(mu[i] - FLOORS[s]) / states))
        for w in on:
            members.setdefault(("slot", s, w), []).append(count)
            members.setdefault(("player", i, w), []).append(count)
            count += 1
    for (kind, key, _), index in members.items():
        if kind == "slot":
            size = flex if key == "FLEX" else rd.NEEDS[key]
            add(index, np.ones(len(index)), -np.inf, size)
        elif key < free:
            add([*index, key], [*np.ones(len(index)), -1], -np.inf, 0)
        else:
            add(index, np.ones(len(index)), -np.inf, 1)
    objective = np.concatenate(objective)
    whole = np.zeros(count)
    whole[:free] = 1
    found = milp(
        objective,
        integrality=whole,
        bounds=Bounds(0, 1),
        constraints=LinearConstraint(
            coo_matrix((vals, (rows, cols)), shape=(len(low), count)).tocsr(), low, high
        ),
        options=dict(mip_rel_gap=GAP, time_limit=limit),
    )
    if found.x is None:
        raise ValueError(found.message)
    return np.flatnonzero(found.x[:free] > 0.5), -found.fun, -found.mip_dual_bound


def worth(pos, mu, active, flex):
    """Average weekly points over the floors from the best lineup in every state."""
    total = np.zeros(active.shape[1])
    extra = [np.zeros((flex, active.shape[1]))]
    for p in rd.POS:
        k = rd.NEEDS[p]
        mask = pos == p
        values = np.where(active[mask], mu[mask][:, None], 0)
        stack = np.sort(np.vstack([np.full((k, active.shape[1]), FLOORS[p]), values]), axis=0)
        total += stack[-k:].sum(0) - k * FLOORS[p]
        if p != "QB":
            # A floor starter displaced into flex is worth no more than the flex floor.
            extra.append(np.maximum(stack[:-k], 6) - 6)
    return float((total + np.sort(np.vstack(extra), axis=0)[-flex:].sum(0)).mean())


class Planner:
    """Re-solve the exact model at every turn, given the real board so far."""

    def __init__(self, pool, profile, estimates, states=12):
        fmt = fd.dr.lr.FORMATS[profile]
        self.n = fmt.n_teams
        self.flex = fmt.slot_counts["FLEX"]
        self.rounds = sum(fmt.slot_counts.values()) + (7 if profile == "espn" else 5)
        self.keys = sorted(estimates, key=lambda k: (pool[k][1].mean(), k))
        self.pos = np.array([pool[k][0] for k in self.keys])
        self.mu, self.prob = np.array([estimates[k] for k in self.keys]).T
        self.states = states

    def factory(self, seed, mine):
        draws = np.random.default_rng([seed, 5501]).random((len(self.keys), self.states))
        return partial(self.choose, draws < self.prob[:, None], mine)

    def choose(self, active, mine, prefix, base, options, order):
        i = len(prefix)
        if i >= self.n * self.rounds:
            return base
        index = {k: j for j, k in enumerate(self.keys)}
        gone = np.zeros(len(self.keys), bool)
        gone[[index[k] for k in prefix]] = True
        held = [index[k] for j, k in enumerate(prefix) if fd.seat(j, self.n) == mine]
        picks = np.array([t for t in turns(self.n, self.rounds, mine) if t >= i]) - i + 1
        board = np.flatnonzero(~gone)
        board = board[: picks[-1] + 40]
        who = np.r_[board, held].astype(int)
        chosen, _, _ = solve(
            self.pos[who],
            self.mu[who],
            active[who],
            np.arange(1, len(board) + 1),
            picks,
            len(held),
            self.flex,
            self.rounds,
        )
        # The earliest listed target is the one that will not wait.
        pick = self.keys[board[chosen.min()]]
        return pick if self.pos[board[chosen.min()]] in options else base


def known_list(planner, mine, choose):
    """Draft one seat in the exact model's own world: everyone else takes the next name."""
    taken, mine_ids = [], []
    counts = Counter()
    for i in range(planner.n * planner.rounds):
        used = set(taken)
        if fd.seat(i, planner.n) == mine:
            allowed = fd.legal(counts, planner.rounds - i // planner.n)
            names = [k for k in planner.keys if k not in used]
            where = dict(zip(planner.keys, planner.pos))
            order = {p: [k for k in planner.keys if where[k] == p] for p in rd.POS}
            options = {p: next(k for k in names if where[k] == p) for p in allowed}
            base = min(options.values(), key=planner.keys.index)
            pick = base if choose is None else choose(tuple(taken), base, options, order)
            counts[where[pick]] += 1
            mine_ids.append(planner.keys.index(pick))
        else:
            pick = next(k for k in planner.keys if k not in used)
        taken.append(pick)
    return mine_ids


def certify(job, states=32):
    """Exact optimum and the shortfall of simpler rules, all inside the model."""
    pool, profile, estimates = job["pool"], job["profile"], job["model"][0]
    plan = Planner(pool, profile, estimates, states)
    board = rd.Board(pool, profile, estimates)
    rows = []
    for mine in range(plan.n):
        seed = job["season"] * 10000 + mine
        draws = np.random.default_rng([seed, 5501]).random((len(plan.keys), states))
        active = draws < plan.prob[:, None]
        picks = np.array(turns(plan.n, plan.rounds, mine)) + 1
        m = min(len(plan.keys), picks[-1] + 40)
        chosen, value, bound = solve(
            plan.pos[:m],
            plan.mu[:m],
            active[:m],
            np.arange(1, m + 1),
            picks,
            0,
            plan.flex,
            plan.rounds,
        )
        ranks = np.sort(chosen) + 1
        if (ranks < picks).any():
            raise ValueError("Unreachable roster")
        grade = lambda ids, a=active: worth(plan.pos[ids], plan.mu[ids], a[ids], plan.flex)  # noqa: E731
        if abs(grade(chosen) - value) > 1e-6 * max(1, value):
            raise ValueError("Lineup value disagrees with the program")
        row = dict(profile=profile, season=job["season"], seat=mine + 1, exact=value, bound=bound)
        row["adp"] = grade(known_list(plan, mine, None))
        for rule in rd.RULES:
            row[rule] = grade(known_list(plan, mine, board.selector(rule, seed, mine)))
        rows.append(row)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("public", "root", "status", "weekly", "output"):
        parser.add_argument(key, type=Path)
    parser.add_argument("--market", choices=study.MARKETS, default="ppr")
    a = parser.parse_args()
    jobs = study.build(a, a.market, (), [0])
    with ProcessPoolExecutor(max_workers=4) as executor:
        rows = [r for batch in executor.map(certify, jobs) for r in batch]
    pd.DataFrame(rows).to_csv(a.output, index=False, float_format="%.6f", mode="x")


if __name__ == "__main__":
    main()

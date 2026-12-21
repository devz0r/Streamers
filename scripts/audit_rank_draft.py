"""Post-hoc timing check. Opponent orders are confined to counterfactual replays."""

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd
from rank_draft import RULES, Board, fd, pt
from title_factors import expand


def could_wait(board, prefix, base, pick, mine, pool, prefs, orders):
    next_index = len(prefix) + 2 * (board.n - 1 - len(prefix) % board.n) + 1
    remaining = board.rounds - next_index // board.n
    if not remaining or base == pick:
        return False
    # Re-run opponents after substituting ADP. Drafting past the next turn
    # cannot change earlier choices. Reconstruct the earlier board by seat.
    ids, _ = fd.complete(
        pool, board.n, board.rounds, board.flex, mine, "adp", prefs, orders, forced=prefix + (base,)
    )
    counts = Counter()
    offsets = Counter()
    for i in range(next_index):
        t = fd.seat(i, board.n)
        k = ids[t][offsets[t]]
        offsets[t] += 1
        if k == pick:
            return False
        if t == mine:
            counts[pool[k][0]] += 1
    return pool[pick][0] in fd.legal(counts, remaining)


def audit(job):
    _, profile, season, pool, _, (estimates, _), _ = job
    b = Board(pool, profile, estimates)
    rows = []
    for rep in range(3):
        for weight in (0.35, 0.65):
            for mine in range(b.n):
                seed = season * 10000 + rep * 100 + mine
                prefs, orders = fd.preferences_for(pool, b.n, seed, mine, weight)
                for policy in RULES:
                    turns = []

                    def record(
                        prefix,
                        base,
                        options,
                        order,
                        *,
                        policy=policy,
                        seed=seed,
                        mine=mine,
                        turns=turns,
                    ):
                        pick = b.choose(policy, seed, mine, prefix, base, options, order)
                        if len(prefix) // b.n < b.rounds - 1:
                            turns.append((prefix, base, pick))
                        return pick

                    fd.draft(pool, profile, seed, mine, weight, "adp", choose=record)
                    for prefix, base, pick in turns:
                        gap = prefs[mine][pick] - prefs[mine][base]
                        rows.append(
                            dict(
                                profile=profile,
                                season=season,
                                rep=rep,
                                policy=policy,
                                round=len(prefix) // b.n + 1,
                                switched=int(base != pick),
                                gap=gap,
                                reach=int(gap >= b.n),
                                wait=int(
                                    could_wait(b, prefix, base, pick, mine, pool, prefs, orders)
                                ),
                            )
                        )
    return rows


def summarize(rows):
    d = pd.DataFrame(rows)
    tables = []
    for label, subset in [
        ("primary", d[d.rep == 0]),
        ("additional", d[d.rep > 0]),
        ("combined", d),
    ]:
        tables.append(
            expand(subset, "season", "round")
            .groupby(["profile", "season", "round", "policy"], as_index=False)
            .agg(
                turns=("gap", "size"),
                switches=("switched", "sum"),
                mean_gap=("gap", "mean"),
                round_ahead=("reach", "sum"),
                could_wait=("wait", "sum"),
            )
            .assign(sample=label)
        )
    result = pd.concat(tables, ignore_index=True)
    result["wait_share"] = result.could_wait / result.switches.replace(0, float("nan"))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for k in ("public", "root", "status", "weekly", "output"):
        parser.add_argument(k, type=Path)
    a = parser.parse_args()
    jobs, _ = pt.tasks(a.public, a.root, a.status, a.weekly)
    with ProcessPoolExecutor(max_workers=4) as executor:
        batches = list(executor.map(audit, jobs))
    summarize([x for batch in batches for x in batch]).to_csv(
        a.output, index=False, mode="x", float_format="%.6f"
    )

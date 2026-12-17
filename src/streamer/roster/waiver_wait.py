"""Experiment: keep the drop for a week and reconsider the same pair.

The manager gets to see next week's projections before deciding. Simulated
scores and playoff outcomes are used for grading each path only.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .title_moves import DROP_TO_RIVAL, TitleEngine, TitleMove, claim_bar
from .season import replacement_levels


def projected_lineup(positions, levels, slots):
    """Best projected skill total per row. Fill position minima before FLEX."""
    total = np.zeros(len(levels))
    surplus = []
    for pos in ("QB", "RB", "WR", "TE"):
        values = np.sort(np.maximum(0., levels[:, np.asarray(positions) == pos]), axis=1)[:, ::-1]
        n = slots.get(pos, 0)
        total += values[:, :n].sum(axis=1)
        if pos != "QB":
            surplus.append(values[:, n:])
    flex = np.sort(np.column_stack(surplus), axis=1)[:, ::-1]
    return total + flex[:, :slots.get("FLEX", 0)].sum(axis=1)


def improves(positions, levels, slots):
    """Columns are the common roster, the drop and finally the add."""
    keep = projected_lineup(positions[:-1], levels[:, :-1], slots)
    swap = projected_lineup([*positions[:-2], positions[-1]], np.delete(levels, -2, axis=1), slots)
    return swap > keep + 1e-6


@dataclass(frozen=True)
class Decision:
    defer: bool
    edge: float
    noise: float


def compare(add, now, later):
    diff = now - later
    edge = float(diff.mean())
    noise = float(diff.std() / np.sqrt(len(diff)))
    return Decision(edge < claim_bar(add, noise), edge, noise)


def advantage(anyone, ahead, exercise, now, later, base, behind_now, ahead_next, behind_next):
    """Expected gain from submitting now over revisiting in one week.

    A better claim today defeats both policies. A lower priority rival today
    gets the target only on a pass. After survival we repeat the demand model
    once with the same rank, independent of the first round.
    """
    if not 0 <= ahead <= anyone <= 1:
        raise ValueError("Invalid claim probabilities")
    behind = anyone - ahead
    next_round = (ahead * ahead_next + np.where(
        exercise, (1 - ahead) * later, behind * behind_next + (1 - anyone) * base))
    return (1 - ahead) * now - behind * behind_now - (1 - anyone) * next_round


def _rival(engine, add, week_index, ahead):
    # The existing odds give group probabilities only. Sample a recipient
    # uniformly within each priority group, paired across the two weeks.
    ranks = engine.ranks
    group = np.flatnonzero(ranks < engine.rank if ahead else ranks > engine.rank)
    if not len(group):
        return engine.base_won
    n = engine.model.n
    rng = np.random.default_rng([engine._seed, 501, int(ahead)])
    who = rng.choice(group, n)
    scores = engine._rival_scores(add, np.full(n, week_index), np.ones(n, bool), who)
    return engine._outcome(scores)


def price(engine: TitleEngine, move: TitleMove):
    """A confirmed ordinary waiver claim, evaluated on the confirmation draws."""
    add, drop = move.add, move.drop
    model = engine.model
    k = model.lag + 1
    if k >= len(model.weeks) or move.how or add.on_waivers is not True:
        raise ValueError("Need a contested single and a remaining decision week")
    common = [p for p in engine.me.roster if p.player_id != drop.player_id]
    players = common + [drop, add]
    cols = [model.pid[p.player_id] for p in players]
    exercise = improves([p.position for p in players], model.futures.levels[:, cols, k],
                        engine.snapshot.starting_slots)
    # Keep the drop for the entire first week. A rival can take the cut a
    # week after release, as in value_now, shifted by one decision window.
    scores = engine._my_scores([p.player_id for p in players], available_from={add.player_id: k},
                               gone_from={drop.player_id: k})
    rivals = {}
    floor = replacement_levels(engine.snapshot).get(drop.position)
    if (k + 1 < len(model.weeks) and drop.position in DROP_TO_RIVAL and floor is not None
            and float(drop.ros_value or 0.) > floor):
        who = engine._drop_claimant(drop)
        rivals = engine._rival_scores(drop, np.full(model.n, k + 1), who >= 0, who)
    late = engine._outcome({**rivals, engine.me.team_id: scores}) - move.priority_cost
    now = engine.value_now(add, drop, per_sim=True) - move.priority_cost
    base = engine.base_won
    anyone, ahead = engine.claim_odds(add)
    diff = advantage(anyone, ahead, exercise, now, late, base, _rival(engine, add, k - 1, False),
                     _rival(engine, add, k, True), _rival(engine, add, k, False))
    option = compare(add, diff, np.zeros_like(diff))
    safe = compare(add, now, np.where(exercise, late, base))
    return dict(defer=option.defer, safe_defer=safe.defer, edge=option.edge, noise=option.noise,
                safe_edge=safe.edge, exercise=exercise.mean(), anyone=anyone, ahead=ahead,
                expected_late=(1 - anyone) * (1 - ahead) * exercise.mean())

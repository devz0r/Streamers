"""Price short ordered waiver lists on the existing simulated seasons."""

from __future__ import annotations

from dataclasses import dataclass
from itertools import permutations, product

import numpy as np

from ..league.model import PlayerRow
from . import sanity
from .title_moves import MIN_GAIN, TitleEngine
from .waiver_plans import SKILL, PlanFinder

Move = tuple[PlayerRow, PlayerRow]
Queue = tuple[Move, ...]


@dataclass(frozen=True)
class Outcome:
    probability: float
    acquired: tuple[int, ...]
    priority_spent: bool


def outcomes(queue: Queue, odds: dict[str, tuple[float, float]], rolling: bool,
             shared: bool = False) -> list[Outcome]:
    """Enumerate won rows. A repeated cut makes a later row a fallback.

    Each player has a probability of being claimed by anyone and by a
    manager ahead. After a win on rolling waivers all rivals are ahead.
    For sensitivity, shared=True uses one common uniform for all targets.
    """
    def visit(i, acquired, spent, lo, hi, mass):
        if i == len(queue):
            yield Outcome(mass * (hi - lo), acquired, spent)
            return
        add, drop = queue[i]
        if any(queue[j][1].player_id == drop.player_id for j in acquired):
            yield from visit(i + 1, acquired, spent, lo, hi, mass)
            return
        if add.on_waivers is False:
            yield from visit(i + 1, acquired + (i,), spent, lo, hi, mass)
            return
        anyone, ahead = odds[add.player_id]
        if not 0 <= ahead <= anyone <= 1:
            raise ValueError("Invalid claim probabilities")
        fail = anyone if spent else ahead
        if shared:
            if lo < fail:
                yield from visit(i + 1, acquired, spent, lo, min(fail, hi), mass)
            if hi > fail:
                yield from visit(i + 1, acquired + (i,), rolling, max(lo, fail), hi, mass)
        else:
            if fail > 0:
                yield from visit(i + 1, acquired, spent, lo, hi, mass * fail)
            if fail < 1:
                yield from visit(i + 1, acquired + (i,), rolling, lo, hi, mass * (1 - fail))

    return list(visit(0, (), False, 0.0, 1.0, 1.0))


@dataclass
class Price:
    queue: Queue
    draws: np.ndarray
    branches: list[Outcome]
    cost: float

    @property
    def value(self) -> float:
        return float(self.draws.mean())

    def instructions(self) -> list[str]:
        """Executable order with unconditional pickup chances, including fallbacks."""
        steps = []
        earlier = {}
        for i, (add, drop) in enumerate(self.queue):
            action = "Claim" if add.on_waivers else "Add now"
            chance = sum(b.probability for b in self.branches if i in b.acquired)
            prior = earlier.setdefault(drop.player_id, [])
            condition = ""
            if prior:
                condition = " if " + " and ".join(prior) + (" fails" if len(prior) == 1 else " fail")
            steps.append(f"{action} {add.name}, drop {drop.name}{condition} ({chance:.1%} overall)")
            prior.append(f"#{i + 1}")
        return steps


class Planner:
    """Bench claims only. Price all reachable partial rosters on paired draws."""

    def __init__(self, engine: TitleEngine):
        self.engine = engine
        self.finder = PlanFinder(engine)
        self.roster = engine.me.roster
        self.free = {p.player_id for p in engine.snapshot.free_agents}
        self.odds = {}
        self.allowed = {}

    def eligible(self, move: Move) -> bool:
        add, drop = move
        key = add.player_id, drop.player_id
        if key not in self.allowed:
            self.allowed[key] = (
                add.player_id in self.free and add.position in SKILL and drop.position in SKILL
                and add.on_waivers is not None and not add.unsigned and add.signing_odds is None
                and not add.locked and not drop.locked and not drop.in_ir_slot
                and not sanity.move_problems(self.engine.snapshot, add, drop)
            )
        return self.allowed[key]

    def price(self, queue: Queue, shared: bool = False) -> Price | None:
        if not queue:
            return Price((), self.engine.base_won, [Outcome(1, (), False)], 0.0)
        if (len(queue) > 3 or len({p.player_id for p, _ in queue}) != len(queue)
                or any(not p.ir_slot_is_valid for p in self.roster)
                or (self.engine.snapshot.rules or {}).get("waiver", "priority") != "priority"):
            return None
        claimed = False
        for move in queue:
            add, _ = move
            if not self.eligible(move) or (claimed and not add.on_waivers):
                return None
            claimed |= bool(add.on_waivers)
            if add.player_id not in self.odds:
                self.odds[add.player_id] = self.engine.claim_odds(add)
        branches = outcomes(queue, self.odds, self.engine.priority_waivers, shared)
        draws = np.zeros_like(self.engine.base_won, dtype=float)
        cost = 0.0
        for branch in branches:
            roster = self.roster
            first = None
            for i in branch.acquired:
                add, drop = queue[i]
                after = [p for p in roster if p.player_id != drop.player_id] + [add]
                if len(after) != len(roster) or not self.finder._legal(after, roster):
                    return None
                roster = after
                if add.on_waivers and first is None:
                    first = add
            if branch.priority_spent:
                cost += branch.probability * self.engine.priority_cost(first.player_id)
            won = self.finder._won(roster) if branch.acquired else self.engine.base_won
            draws += branch.probability * won
        return Price(queue, draws - cost, branches, cost)

    def candidates(self, moves, incumbent: Queue):
        """Screen the current shortlist. Allow different pairings and same-cut backups."""
        adds, drops = {}, {}
        for add, drop in incumbent + tuple((m.add, m.drop) for m in moves if not m.how):
            if self.eligible((add, drop)):
                adds[add.player_id] = add
                drops[drop.player_id] = drop
        if not adds:
            return
        for p in sorted(self.roster, key=self.finder._cheap):
            if len(drops) >= 3:
                break
            if any(self.eligible((a, p)) for a in adds.values()):
                drops[p.player_id] = p
        pool = list(adds.values())[:5]
        cuts = list(drops.values())[:3]
        for k in range(1, min(len(pool), 3) + 1):
            for targets in permutations(pool, k):
                for release in product(cuts, repeat=k):
                    queue = tuple(zip(targets, release))
                    # An immediate add cannot have a fallback on its already spent drop.
                    if any(a.on_waivers is False and release.count(d) > 1 for a, d in queue):
                        continue
                    yield queue


@dataclass
class Recommendation:
    incumbent: Price
    single: Price
    candidate: Price
    chosen: Price
    shared_edge: float


def _beats(challenger, reference):
    paired = challenger.draws - reference.draws
    return paired.mean() >= max(MIN_GAIN, 2 * paired.std() / np.sqrt(len(paired)))


def recommend(engine: TitleEngine, moves, incumbent: Queue) -> Recommendation | None:
    """Select once, then require an edge over the incumbent, single and hold on fresh seasons."""
    screen = Planner(engine)
    if screen.price(incumbent) is None:
        return None
    best = single = screen.price(())
    for queue in screen.candidates(moves, incumbent):
        price = screen.price(queue)
        if price is None:
            continue
        if len(queue) == 1 and price.value > single.value:
            single = price
        if price.value > best.value:
            best = price
    # The existing shortlist has already seen engine.confirmation().
    # Judge the chosen list on independent draws, keeping the shortlist fixed.
    check = Planner(TitleEngine(engine.snapshot, engine.cfg, seed=engine._seed + 100003,
                                confirm=False, **engine._args))
    current = check.price(incumbent)
    candidate = check.price(best.queue)
    one = check.price(single.queue)
    hold = check.price(())
    if any(p is None for p in (current, candidate, one)) or engine.objective != check.engine.objective:
        return None
    edge = check.price(best.queue, shared=True).value - check.price(incumbent, shared=True).value
    refs = [current, hold]
    if len(best.queue) > 1:
        refs.append(one)
    take = bool(best.queue) and edge >= 0 and all(_beats(candidate, ref) for ref in refs)
    return Recommendation(current, one, candidate, candidate if take else current, edge)

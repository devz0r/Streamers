"""Bench decisions at a kickoff window, given the information available now."""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime

import numpy as np

from ..league.model import PlayerRow
from . import lineup as lu

Starters = dict[str, list[PlayerRow]]


def update(p: PlayerRow, now: datetime, slot: str, active: bool | None = None,
           final: float | None = None) -> PlayerRow:
    """Lock at kickoff. An announced active has his projection conditional on playing."""
    kick = lu._kick(p)
    row = replace(p, slot=slot, locked=p.locked or (kick is not None and kick <= now))
    if kick is None or now < kick - lu.INACTIVES_LEAD:
        return row
    if active is False:
        row.status, row.projection, row.play_probability = "OUT", 0.0, 0.0
    elif active and not p.is_out:
        row.projection, row.projection_sd, _ = lu._if_plays(p)
        row.play_probability = 1.0
    if row.locked and final is not None:
        row.actual_points = final
    return row


def _fill(lineup: Starters, roster: list[PlayerRow], now: datetime, absent: set[str]) -> Starters:
    """Reassign unlocked bench and FLEX together after an announcement.

    Keep every healthy starter. Cover as many vacancies as possible, then
    take the largest projected total. An earlier kickoff fixes the slot.
    """
    taken = {p.player_id: slot for slot, ps in lineup.items() for p in ps}
    fixed = {}
    free = []
    for p in roster:
        kick = lu._kick(p)
        if p.player_id in absent or p.in_ir_slot:
            continue
        if p.locked or kick is None or kick <= now:
            if p.player_id in taken:
                fixed.setdefault(taken[p.player_id], []).append(replace(p, locked=True))
        elif not p.is_out:
            free.append(p)
    slots = {slot: len(ps) - len(fixed.get(slot, [])) for slot, ps in lineup.items()}
    # A starter who can still move takes precedence over bench alternatives.
    free.sort(key=lambda p: (p.player_id in taken, p.week_value), reverse=True)
    result = {slot: list(fixed.get(slot, [])) for slot in slots}
    for slot in sorted(slots, key=lu._flex_slot):
        for _ in range(slots[slot]):
            pick = next((p for p in free if lu._eligible(p, slot)), None)
            if pick is not None:
                result[slot].append(pick)
                free.remove(pick)
    return lu.flex_last(result)[0]


def _announcements(roster, sits, index):
    """Group draws by their inactive lists once for all the eligible lineups."""
    uncertain = [p for p in roster if not p.locked and lu._kick(p) and sits[:, index[p.player_id]].any()]
    if not uncertain:
        return []
    masks = sits[:, [index[p.player_id] for p in uncertain]]
    patterns, which = np.unique(masks, axis=0, return_inverse=True)
    branches = []
    for i, pattern in enumerate(patterns):
        announcements = {}
        for p, sat in zip(uncertain, pattern):
            if sat:
                deadline = lu._kick(p) - lu.INACTIVES_LEAD
                announcements.setdefault(deadline, set()).add(p.player_id)
        if announcements:
            branches.append((np.flatnonzero(which == i), sorted(announcements.items())))
    return branches


def cover_scores(starters: Starters, roster: list[PlayerRow], samples: np.ndarray,
                 branches, index: dict[str, int]) -> np.ndarray:
    """Additional points in each draw from reacting to announced scratches.

    Branch on player status only. At each deadline a future questionable
    player's draw remains hidden. A backup can become a later scratch too.
    """
    original = {p.player_id for ps in starters.values() for p in ps}
    gain = np.zeros(len(samples))
    for rows, announcements in branches:
        chosen = starters
        out = set()
        for deadline, newly_out in announcements:
            out.update(newly_out)
            if any(p.player_id in newly_out for ps in chosen.values() for p in ps):
                chosen = _fill(chosen, roster, deadline, out)
        added = [index[p.player_id] for ps in chosen.values() for p in ps if p.player_id not in original]
        if added:
            gain[rows] = samples[np.ix_(rows, added)].sum(axis=1)
    return gain


@dataclass
class Decision:
    starters: Starters
    expected_starters: Starters
    win: float
    expected_win: float
    # Changes in the banked margin where this pivot still clears both bars.
    margin_range: tuple[int, int] | None = None


def _wins(margins):
    return (margins > 0) + 0.5 * (margins == 0)


def _clears(diff):
    return diff.mean() > max(lu.MIN_WIN_EDGE, 2 * diff.std() / np.sqrt(len(diff)))


def _margin_range(margins):
    """Contiguous range in whole points around the observed margin, for this pair."""
    ends = []
    for step in (-1, 1):
        offset = 0
        while True:
            rates = _wins(margins + offset + step)
            if not _clears(rates[1] - rates[0]):
                break
            offset += step
        ends.append(offset)
    return tuple(ends)


def decide(roster: list[PlayerRow], slots: dict[str, int], opponent: list[PlayerRow],
           n_sims: int = 2000, seed: int = 7) -> Decision:
    """Reprice open starts against the opponent as set. Compare on fresh draws."""
    mine = [p for p in roster if not p.in_ir_slot]
    choices = [lu.flex_last(c)[0] for c in lu._with_locks(mine, slots)]
    players = mine + opponent
    index = {p.player_id: i for i, p in enumerate(players)}
    rng = np.random.default_rng(seed)

    def score(lineups):
        sits = np.zeros((n_sims, len(players)), dtype=bool)
        samples = lu.sample_points(players, n_sims, rng, sits=sits)
        target = samples[:, len(mine):].sum(axis=1)
        totals = lu._totals(lineups, samples, index)
        points = np.array([lu._projected(c) for c in lineups])
        branches = _announcements(mine, sits, index)
        if branches:
            for i, starters in enumerate(lineups):
                extra = cover_scores(starters, mine, samples, branches, index)
                totals[i] += extra
                points[i] += extra.mean()
        return totals - target, points

    margins, points = score(choices)
    expected = int(np.argmax(points))
    leader = int(np.argmax(_wins(margins).mean(axis=1)))
    pair = [choices[expected], choices[leader]]
    confirm, _ = score(pair)
    rates = _wins(confirm)
    accept = _clears(rates[1] - rates[0])
    return Decision(pair[int(accept)], pair[0], lu.calibrated(rates[int(accept)].mean()),
                    lu.calibrated(rates[0].mean()), _margin_range(confirm) if accept else None)

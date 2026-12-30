"""The last week of the season: every roster spot is worth only what it can do now.

Three answers the season-long tables cannot give, each made in the simulation
your own lineup was scored on (:class:`lineup.WeekSim`):

* **Backups who may start.** The next man up behind a questionable starter is
  projected as a blend of two very different weeks. Here the two are played
  apart: with the starter out, he is put on your roster at his full number
  (``PlayerRow.if_lead_out``) and the lineup is chosen again; with the starter
  in, you are only short the player dropped. The value is the two, weighed by
  the chance the starter plays.
* **Cover.** Who takes each of your questionable starters' places, and what it
  costs if the free agent the win odds count on is gone by then.
* **Who can go.** What each bench player is worth to this week alone, and what
  he could do for your opponent once dropped.

DECISIONS.md, "The last week counts only this week".
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import datetime

import numpy as np

from ..league.model import LeagueSnapshot, PlayerRow
from . import lineup as lu
from .dropped import best_free

#: Marks the copy of a backup drawn at the number he has if the starter is out.
IF_OUT = "|if-out"
#: Free-agent backups tried, best number with the starter out first.
TRIED = 8


def is_final(snapshot: LeagueSnapshot) -> bool:
    """Is this the league's last week (nothing after it to hold a player for)?"""
    from .title_moves import TitleEngine

    rules = getattr(snapshot, "rules", None) or {}
    if not rules.get("regular_season_weeks") or not rules.get("playoff_teams"):
        return False                                  # the league's calendar was not read
    weeks = TitleEngine._playoff_weeks(snapshot)
    return bool(weeks) and int(snapshot.week) >= weeks[-1]


def over_wire(snapshot: LeagueSnapshot, p: PlayerRow) -> float:
    """This week's points over the best free agent at his position: a spare
    quarterback the wire can match is worth nothing, whatever he projects."""
    return p.week_value - best_free(snapshot, p.position, {p.player_id})


def _playable(p: PlayerRow) -> bool:
    return bool(p.if_lead_out and p.behind and p.kickoff and not p.locked and not p.is_out
                and not p.in_ir_slot and not p.unsigned)


def if_out_copies(snapshot: LeagueSnapshot) -> list[PlayerRow]:
    """Backups behind a questionable starter -- yours, and the best few free
    -- at the number they have if he is ruled out, to draw in the week's
    simulation beside everyone else."""
    if not is_final(snapshot):
        return []
    free = sorted((p for p in snapshot.free_agents if _playable(p)), key=lambda p: -p.if_lead_out)[:TRIED]
    mine = [p for p in snapshot.my_team.roster if _playable(p)]
    return [_as_starter(p) for p in mine + free]


def _as_starter(p: PlayerRow) -> PlayerRow:
    return replace(p, player_id=p.player_id + IF_OUT, projection=max(p.if_lead_out, p.week_value),
                   projection_sd=p.if_lead_out_sd or p.projection_sd, outcome_sd=None, play_probability=1.0)


@dataclass
class Backup:
    """A backup who starts for his NFL team if the man ahead of him is out."""

    player: PlayerRow
    lead: PlayerRow
    mine: bool                      # already on your roster
    if_out: float                   # P(win) he adds when the starter is out (percentage as a share)
    value: float                    # that, weighed by the chance of it, less what the drop costs
    noise: float
    over: list[PlayerRow]           # who he starts over when it happens
    drop: PlayerRow | None = None
    #: The starter's inactives come out after a player you would bench has
    #: kicked off: it only works if he is ruled out before this time.
    decide_by: datetime | None = None

    @property
    def clear(self) -> bool:
        return self.value >= max(lu.MIN_WIN_EDGE, 2.0 * self.noise)


@dataclass
class Spare:
    """A bench player, and what losing him costs this week."""

    player: PlayerRow
    cost: float                     # P(win) lost without him
    noise: float
    rival: float = 0.0              # the part of it from your opponent playing him


@dataclass
class Cover:
    """A questionable starter whose replacement is a free agent, not yet yours."""

    starter: PlayerRow
    player: PlayerRow
    drop: PlayerRow
    now: float                      # P(win) with him added now
    gone: float                     # P(win) if someone else takes him and you add nobody


@dataclass
class FinalWeek:
    backups: list[Backup] = field(default_factory=list)
    spares: list[Spare] = field(default_factory=list)
    covers: list[Cover] = field(default_factory=list)


def _part(d: lu.Draws, rows: np.ndarray) -> lu.Draws:
    return lu.Draws(d.points[rows], d.sits[rows], d.opp[rows])


class _Week:
    """Rosters scored on the week's draws, whole or only where a player sat."""

    def __init__(self, sim: lu.WeekSim):
        self.sim = sim
        self._lineups: dict[tuple, lu.Lineups] = {}

    def lineups(self, roster: list[PlayerRow]):
        key = tuple(sorted(p.player_id for p in roster))
        if key not in self._lineups:
            self._lineups[key] = lu._with_locks(roster, self.sim.slots)
        return self._lineups[key]

    def play(self, roster, wire, select, confirm, keep=None):
        """(P(win) per draw, lineup chosen) for ``roster``; ``keep``: only
        lineups that start exactly these players among those settled by then."""
        ways = self.lineups(roster)
        if keep is not None:
            settled, starters = keep
            ways = [lu_ for lu_ in ways
                    if {p.player_id for ps in lu_.values() for p in ps if p.player_id in settled} == starters]
        if not len(ways):
            return None
        c = lu.choose(ways, roster, self.sim.index, select, confirm, wire, self.sim.min_edge)
        return c.win_ind[c.pick], c.starters


def _gain(a: np.ndarray, b: np.ndarray) -> tuple[float, float]:
    """(P(win) of ``a`` over ``b`` on the same draws, its standard error)."""
    if not len(a):
        return 0.0, 0.0
    return float(lu.calibrated(a.mean()) - lu.calibrated(b.mean())), float((a - b).std() / np.sqrt(len(a)))


def _spares(report, wk: _Week) -> list[Spare]:
    """Every player who may be dropped and does not start, cheapest to this
    week first; ties go to the one the wire replaces best."""
    snap, sim = report.snapshot, wk.sim
    starting = {p.player_id for ps in sim.base.values() for p in ps}
    base = sim.base_wins(sim.confirm)
    out = []
    for p in sim.roster:
        if p.player_id in starting or p.locked:
            continue
        got = wk.play([q for q in sim.roster if q.player_id != p.player_id], sim.wire, sim.select, sim.confirm)
        if got is None:
            continue
        won, starters = got
        cost, noise = _gain(base, won)
        lost, rival = sim.to_opponent.chance(None, p) if sim.to_opponent is not None else None, 0.0
        if lost is not None:
            share, theirs, _claimed = lost
            mine = sim.total(starters, sim.confirm)
            faced = lu._win_ind(mine, sim.to_opponent.total(theirs, sim.confirm.points, sim.index, sim.confirm.sits))
            rival = share * float(lu.calibrated(won.mean()) - lu.calibrated(faced.mean()))
        out.append(Spare(p, max(cost, 0.0) + rival, noise, rival))
    return _cheapest_first(snap, out)


def _cheapest_first(snap: LeagueSnapshot, spares: list[Spare]) -> list[Spare]:
    """Costs the simulation cannot tell from nothing are ties."""
    return sorted(spares, key=lambda s: (s.cost if s.cost > 2.0 * s.noise else 0.0, over_wire(snap, s.player)))


def _backups(report, wk: _Week, spares: list[Spare], room: bool, own: bool) -> list[Backup]:
    """Backups on your roster (``own``) or free, best first."""
    snap, sim = report.snapshot, wk.sim
    everyone = {p.player_id: p for p in snap.all_players()}
    mine = {p.player_id for p in sim.roster}
    base_lineup = [p for ps in sim.base.values() for p in ps]
    out = []
    for pid, p in everyone.items():
        copy_id = pid + IF_OUT
        if copy_id not in sim.index or (pid in mine) != own or not _playable(p):
            continue
        lead = everyone.get(p.behind)
        if lead is None or not 0.0 < lead.play_probability < 1.0 or lead.locked:
            continue
        twin = _as_starter(p)
        have = pid in mine
        spare = None if have or room else next((s for s in spares if s.player.player_id != p.behind), None)
        if not have and not room and spare is None:
            continue
        gone = {pid} if have else {spare.player.player_id} if spare else set()
        roster = [q for q in sim.roster if q.player_id not in gone] + [twin]
        # Where the starter is drawn (yours or your opponent's), only the weeks he sits.
        j = sim.index.get(lead.player_id)
        parts = [d if j is None else _part(d, d.sits[:, j]) for d in (sim.select, sim.confirm)]
        if min(len(d.opp) for d in parts) < 200:
            continue
        was = wk.play(sim.roster, sim.wire, *parts)
        wire = sim.wire if have or sim.wire is None else sim.wire.without(p, dropped=spare is not None)
        def starts_him(got) -> bool:
            return got is not None and any(q.player_id == copy_id for ps in got[1].values() for q in ps)

        # First with everyone who has kicked off by the starter's inactives left as he is.
        kick = lu._kick(lead)
        if kick is None:
            continue
        settled = {q.player_id for q in sim.roster
                   if lu._kick(q) is not None and lu._kick(q) <= kick - lu.INACTIVES_LEAD}
        starts = {q.player_id for q in base_lineup} & settled
        got = wk.play(roster, wire, *parts, keep=(settled, starts))
        late = starts_him(got)
        if not late:                         # else only if he is ruled out before then
            got = wk.play(roster, wire, *parts)
            if not starts_him(got):
                continue
        now = {q.player_id for ps in got[1].values() for q in ps}
        over = [q for q in base_lineup if q.player_id not in now and q.player_id != lead.player_id]
        by = None if late else min((lu._kick(q) for q in over if q.player_id in settled), default=None)
        if_out, se = _gain(got[0], was[0])
        sits = 1.0 - float(lead.play_probability)
        cost = 0.0 if spare is None else spare.cost if spare.cost > 2.0 * spare.noise else 0.0
        out.append(Backup(player=p, lead=lead, mine=have, if_out=if_out, value=sits * if_out - (1.0 - sits) * cost,
                          noise=sits * se, over=over, drop=spare.player if spare else None, decide_by=by))
    return sorted((b for b in out if b.if_out > 0), key=lambda b: (b.decide_by is not None, -b.value))


def _covers(report, wk: _Week, spares: list[Spare]) -> list[Cover]:
    """Free agents the win odds count on, who could be gone by then."""
    sim, out = wk.sim, []
    for f in report.optimisation.fallbacks or []:
        how = dict((c.player_id, h) for c, h in f.options)
        if f.priced is None or how.get(f.priced.player_id) in (None, lu.HOW_BENCH) or not spares:
            continue
        drop = spares[0].player
        added = sim.move(f.priced, drop)
        alone = wk.play(sim.roster, None, sim.select, sim.confirm)
        if added is None or alone is None:
            continue
        out.append(Cover(f.starter, f.priced, drop, added.lineup.win_probability,
                         float(lu.calibrated(alone[0].mean()))))
    return out


def keep_starters(report, engine) -> None:
    """In the last week a pickup who would only sit on your bench is no move:
    the season simulation, which re-picks each lineup from form it draws,
    can still read one as a small gain. Waiver moves, and the players a plan
    may use, are held to the lineup's own simulation: he starts, or covers a
    questionable starter. (A backup whose starter may sit has his own list.)"""
    if not is_final(report.snapshot):
        return
    report.title_moves = [m for m in report.title_moves or [] if m.week is not None and m.week.holds]
    helps = {m.add.player_id for m in report.title_moves}
    helps |= {pid for pid, o in (report.screen or {}).items() if o.gain > 0}
    engine.candidates = [p for p in engine.candidates if p.position in ("K", "DST") or p.player_id in helps]


def build(report) -> FinalWeek | None:
    """The last week's own section, or None before it (or with no opponent)."""
    from .matchup import _roster_open
    from .title_moves import _droppable, drop_limits

    snap, sim = report.snapshot, report.optimisation.sim
    if not is_final(snap) or sim is None or report.optimisation.opponent is None:
        return None
    wk = _Week(sim)
    spares = _spares(report, wk)
    # A drop never leaves a position without the players it needs.
    any_back = next((p for p in snap.free_agents if p.position == "RB"), None)
    if any_back is not None:
        may = {p.player_id for p in _droppable(snap.my_team.roster, any_back, limits=drop_limits(snap))}
        spares = [s for s in spares if s.player.player_id in may]
    room = _roster_open(snap)
    held = _backups(report, wk, spares, room, own=True)
    # Dropping a backup you hold also gives up the start he may get.
    for b in held:
        for s in spares:
            if s.player.player_id == b.player.player_id and b.value > 0:
                s.cost, s.noise = max(s.cost, 0.0) + b.value, min(s.noise, b.noise)
    spares = _cheapest_first(snap, spares)
    return FinalWeek(backups=held + _backups(report, wk, spares, room, own=False), spares=spares,
                     covers=_covers(report, wk, spares))

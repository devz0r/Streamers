"""A player you drop, on your opponent's side this week.

The opposite of a block: a drop goes back on the wire, and in a week you
play for something the worst place he can land is the lineup across from you.
Three things decide what that costs *this* week:

* **Is there time?** He sits on waivers for the league's waiver period
  (:func:`free_at`), and his game must kick off after that. Dropped with a
  claim, he only leaves your roster when the claim is processed.
* **Does your opponent get him?** The season engine's own claim draw
  (:meth:`TitleEngine.opponent_claims`), so P(win) and P(title) agree.
* **Would he play?** Only over a starter he beats, and only for what he adds
  over the best free agent there, whom your opponent could have had anyway.

DECISIONS.md, "A drop that helps your opponent this week".
"""

from __future__ import annotations

import copy
from datetime import datetime, time, timedelta

import numpy as np

from ..config import Config
from ..league.model import LeagueSnapshot, PlayerRow
from . import lineup as lu
from .locked import EASTERN

#: When both platforms process claims, Eastern. Syncs saw players still on
#: waivers at 3:32 AM and clear by 3:44 to 4:30; no game kicks off near it.
PROCESSED = time(4, 0)


def waiver_days(snapshot: LeagueSnapshot, cfg: Config) -> int | None:
    """Days a dropped player waits: the league's own setting when it was read,
    else the profile's (``league.waiver_days``); None when neither says."""
    said = (snapshot.rules or {}).get("waiver_days")
    if said is None:
        said = ((cfg.profiles.get(snapshot.profile) or {}).get("league") or {}).get("waiver_days")
    return None if said is None else int(said)


def _next_run(at: datetime) -> datetime:
    """The first claim run at or after ``at``."""
    run = datetime.combine(at.date(), PROCESSED, EASTERN)
    return run if run >= at else datetime.combine(at.date() + timedelta(days=1), PROCESSED, EASTERN)


def leaves_at(now: datetime, on_waivers: bool | None) -> datetime:
    """When a player dropped for this add leaves your roster: at once for a
    free agent, else when the claim is processed -- the next run, which from
    Sunday to Tuesday is Wednesday's."""
    now = now.astimezone(EASTERN)
    if on_waivers is not True:
        return now
    run = _next_run(now)
    while run.weekday() in (6, 0, 1):
        run = datetime.combine(run.date() + timedelta(days=1), PROCESSED, EASTERN)
    return run


def free_at(dropped: datetime, days: int, platform: str) -> datetime:
    """When a rival can first have him. Yahoo's days start the day after the
    drop (its help page, and every timed drop since 22 December); ESPN counts
    hours, then waits for the next run."""
    if days <= 0:
        return dropped
    if platform == "yahoo":
        return datetime.combine(dropped.date() + timedelta(days=days + 1), PROCESSED, EASTERN)
    return _next_run(dropped + timedelta(days=days))


def in_time(snapshot: LeagueSnapshot, cfg: Config, drop: PlayerRow, adds: list[PlayerRow | None]) -> bool:
    """Could a rival have him before his game this week kicks off? False when
    the waiver period or his kickoff is not known."""
    days, kick = waiver_days(snapshot, cfg), lu._kick(drop)
    if days is None or kick is None or drop.locked or drop.actual_points is not None or drop.is_out:
        return False
    try:
        now = datetime.fromisoformat(snapshot.synced_at)
    except (TypeError, ValueError):
        return False
    if now.tzinfo is None or kick.tzinfo is None:
        return False
    left = min((leaves_at(now, a.on_waivers if a is not None else False) for a in adds), default=now)
    return free_at(left.astimezone(EASTERN), days, snapshot.platform) < kick


def best_free(snapshot: LeagueSnapshot, position: str, without: set[str]) -> float:
    """This week's best projection still on the wire at a position."""
    return max((float(p.projection or 0.0) for p in snapshot.free_agents
                if p.position == position and p.player_id not in without and p.team and not p.locked
                and not p.is_out and p.actual_points is None), default=0.0)


def lineup_with(opponent: dict[str, list[PlayerRow]], drop: PlayerRow, slots: dict[str, int]
                ) -> tuple[dict[str, list[PlayerRow]], float] | None:
    """Your opponent's lineup with him in it and the points he adds, or None
    when he would not start."""
    his = copy.copy(drop)
    his.slot = "BN"
    was = [p for ps in opponent.values() for p in ps]
    # The lineup faced can already hold a man off his bench: nobody who has
    # kicked off may move, wherever the platform lists him.
    settled = {slot: [p for p in ps if p.locked] for slot, ps in opponent.items()}
    left = {s: n - len(settled.get(s, [])) for s, n in slots.items()}
    left = {s: n for s, n in left.items() if n > 0}
    ways = lu.enumerate_lineups([p for p in was if not p.locked] + [his], left) if left else []
    if not ways:
        return None
    best = max(ways, key=lu._projected)
    if all(p.player_id != his.player_id for ps in best.values() for p in ps):
        return None
    full = {s: settled.get(s, []) + best.get(s, []) for s in slots}
    gain = lu._projected(full) - sum(p.week_value for p in was)
    return (full, gain) if gain > 0 else None


class ToOpponent:
    """What a drop does for this week's opponent, on any set of draws."""

    def __init__(self, snapshot: LeagueSnapshot, opt: lu.Optimisation, engine):
        self.snapshot, self.opt, self.engine = snapshot, opt, engine
        self.name = snapshot.opponent.name if snapshot.opponent else "your opponent"
        self._cache: dict = {}

    def chance(self, add: PlayerRow | None, drop: PlayerRow | None):
        """(the weight of the seasons he plays against you, the lineup he
        joins, the chance your opponent claims him), or None when the drop
        changes nothing this week. The weight is that chance times the share
        of his gain the wire could not have given your opponent."""
        if drop is None or self.opt.opponent is None:
            return None
        key = (drop.player_id, add.player_id if add is not None else None)
        if key not in self._cache:
            self._cache[key] = self._chance(add, drop)
        return self._cache[key]

    def _chance(self, add, drop):
        if not in_time(self.snapshot, self.engine.cfg, drop, [add]):
            return None
        found = lineup_with(self.opt.opponent.starters, drop, self.snapshot.starting_slots)
        if found is None:
            return None
        lineup, gain = found
        over = float(drop.week_value) - best_free(self.snapshot, drop.position,
                                                  {add.player_id} if add is not None else set())
        share = min(max(over, 0.0) / gain, 1.0)
        p = self.engine.opponent_claims(drop)
        return (p * share, lineup, p) if p * share > 0 else None

    def total(self, lineup, points: np.ndarray, index: dict[str, int], sits: np.ndarray | None = None) -> np.ndarray:
        """Your opponent's score with ``lineup``, his late swaps counted."""
        out = lu._totals([lineup], points, index)[0]
        if sits is not None:
            his = [p for ps in lineup.values() for p in ps]
            have = {p.player_id for p in his}
            bench = [p for p in [q for _s, q in self.opt.opponent.flat()] + list(self.opt.opp_bench)
                     if p.player_id not in have]
            out = out + lu._swap_totals([lineup], points, sits, index, his + bench)[0]
        return out


def attach(report, engine) -> None:
    """Count drops that help your opponent in the lineup's own simulation."""
    opt = report.optimisation
    if opt is None or opt.sim is None or opt.opponent is None or report.snapshot.opponent is None:
        return
    opt.sim.to_opponent = ToOpponent(report.snapshot, opt, engine)
    opt.sim.forget_moves()
    for options in (report.streams or {}).values():
        _streams(opt.sim, options)


def _streams(sim, options: list) -> None:
    """A streamed defence or kicker takes the place of the one you have, who
    goes back on the wire: count him too."""
    cur = next((o for o in options if o.current), None)
    if cur is None or cur.player.player_id not in sim.index:
        return
    points = sim.confirm.points
    rest = sim.total(sim.base, sim.confirm) - points[:, sim.index[cur.player.player_id]]
    for o in options:
        lost = None if o.current else sim.to_opponent.chance(o.player, cur.player)
        if lost is None or o.player.player_id not in sim.index:
            continue
        p, theirs, claimed = lost
        mine = rest + points[:, sim.index[o.player.player_id]]
        before = lu._win_ind(mine, sim.confirm.opp).mean()
        faced = lu._win_ind(mine, sim.to_opponent.total(theirs, points, sim.index, sim.confirm.sits)).mean()
        cost = float(lu.calibrated(before) - lu.calibrated((1.0 - p) * before + p * faced))
        o.win_probability -= cost
        o.rival_note = _words(sim.to_opponent.name, cur.player.name, claimed, cost)
    options.sort(key=lambda o: -o.win_probability)


def note(got) -> str:
    """One sentence for a card: who could play him against you, and the cost
    already in the number. Empty when it is too small to show."""
    return _words(*got.rival, got.rival_cost) if got and got.rival else ""


def _words(who: str, drop: str, p: float, cost: float) -> str:
    if cost < 0.0005:
        return ""
    return (f"{who} has a {p:.0%} chance of claiming {drop} in time to play against you, which costs "
            f"{cost * 100:.1f} points of P(win), counted here")

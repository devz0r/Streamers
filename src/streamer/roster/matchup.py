"""The weekly matchup report: where you stand and what would move it."""

from __future__ import annotations

import copy
from dataclasses import dataclass, field

from ..config import Config, get_config
from ..league.model import LeagueSnapshot, PlayerRow
from .lineup import (
    Optimisation,
    PickupOption,
    StreamOption,
    Wire,
    best_by_key,
    optimise,
    pickup_options,
    stream_options,
    week_sim,
)


@dataclass
class MatchupReport:
    snapshot: LeagueSnapshot
    optimisation: Optimisation
    opponent_name: str = ""
    notes: list[str] = field(default_factory=list)
    #: D/ST and kicker options ranked by this week's P(win) (position -> list).
    streams: dict[str, list[StreamOption]] = field(default_factory=dict)
    #: Free agents who raise this week's P(win), best first.
    pickups: list[PickupOption] = field(default_factory=list)
    #: The closest free agents when none helps, so the page shows who was tried.
    pickup_near: list[PickupOption] = field(default_factory=list)
    #: Rest-of-season odds for every team (None until the league's schedule
    #: and playoff format have been read).
    season: object | None = None
    #: Waiver moves valued by title odds (None when the league structure
    #: has not been read, and the roster-value engine is used instead).
    title_moves: list | None = None
    #: Upside plays priced but not worth a move: (player, title-odds gain, why priced).
    passed: list | None = None
    waiver_rank: int | None = None
    #: Trades that raise your title odds and pass the other manager's bar
    #: What each remaining game is worth (a :class:`Stakes`; None when the
    #: league structure has not been read).
    stakes: object | None = None
    path: object | None = None          # season.PlayoffPath, for a team that needs one
    blocks: list | None = None          # TitleEngine.blocks: free agents worth holding against a rival
    block_screen: list | None = None    # every rival and pickup the block screen looked at
    seeding: object | None = None       # season.Seeding, once you are in with games left
    unit_table: dict | None = None      # TitleEngine.unit_table: D/ST and K by playoff week
    qb_table: dict | None = None        # the same for quarterbacks (the Waivers tab)
    objective: str = "title"            # title_moves objective: "wins" in spoiler mode
    unit_drift: dict | None = None      # unit_drift.load: each D/ST's and kicker's first and latest reading of the week
    #: How the projections have done, graded on results (a Scorecard).
    scorecard: object | None = None
    start_scorecard: dict | None = None
    #: Waiver plans -- several moves priced together (None when the league
    #: structure has not been read).
    plans: list | None = None
    #: Trade views (a :class:`TradeBoard`; None when the league structure
    #: has not been read).
    trades: object | None = None
    trade_eval: dict | None = None
    #: Trades made in the league (``league_trades``): (trade, its price or None).
    league_trades: list | None = None
    #: The "Try a pickup" table (:mod:`streamer.roster.add_drop`).
    add_drop: dict | None = None
    #: Every team's best lineup this week (:mod:`streamer.roster.all_lineups`).
    all_lineups: dict | None = None
    #: Your lineup against the opponent's best projected lineup rather than
    #: the one they have set (the Lineup tab's "optimal" toggle).
    optimisation_ideal: Optimisation | None = None
    #: Your players valued for the rest of the season (:mod:`roster_view`).
    roster_values: list | None = None
    #: The league's most valuable players (:mod:`streamer.roster.top_players`).
    top_players: dict | None = None
    #: Free agent's id -> would he start this week (:mod:`streamer.roster.would_start`).
    would_start: dict | None = None
    #: In the league's last week: who helps now, and who can go (:mod:`streamer.roster.final_week`).
    final_week: object | None = None
    #: Every free agent tried, made to start (id -> option), for the same answers.
    screen: dict[str, PickupOption] = field(default_factory=dict)

    @property
    def win_probability(self) -> float:
        return self.optimisation.best_win.win_probability

    @property
    def current_win_probability(self) -> float | None:
        cur = self.optimisation.current
        return cur.win_probability if cur else None

    def verdict(self) -> str:
        p = self.win_probability
        if p >= 0.65:
            return "favoured"
        if p >= 0.55:
            return "slight favourite"
        if p > 0.45:
            return "coin flip"
        if p > 0.35:
            return "slight underdog"
        return "underdog"

    def swing_players(self, n: int = 3) -> list[PlayerRow]:
        """Starters whose variance most decides the week."""
        starters = [p for _s, p in self.optimisation.best_win.flat()]
        return sorted(starters, key=lambda p: -(p.projection_sd or 0.0))[:n]


#: Free agents per position kept as possible last-minute replacements.
WIRE_PER_POSITION = 6


def late_wire(snapshot: LeagueSnapshot, cfg: Config | None = None) -> Wire | None:
    """Free agents who could replace a starter ruled out at the last minute,
    and the room you will have then: empty bench spots, and empty IR slots
    (a starter tagged out can move into one). Config ``roster.late_wire``
    (default on) switches it off."""
    from .title_moves import ir_capacity

    conf = (cfg or get_config()).raw.get("roster", {})
    if not conf.get("late_wire", True):
        return None
    me = snapshot.my_team
    active = [p for p in me.roster if not p.in_ir_slot]
    size = sum(snapshot.starting_slots.values()) + int(snapshot.bench_size or 0)
    open_spots = max(size - len(active), 0) if snapshot.bench_size else 0
    ir_open = max(ir_capacity(snapshot) - sum(1 for p in me.roster if p.in_ir_slot), 0)
    players = []
    for pos in ("QB", "RB", "WR", "TE"):
        at = sorted((p for p in snapshot.free_agents
                     if p.position == pos and p.team and p.kickoff and not p.on_bye and not p.is_out
                     and not p.locked and not p.unsigned and p.projection is not None),
                    key=lambda p: -p.week_value)
        players.extend(at[:WIRE_PER_POSITION])
    return Wire(players=players, open_spots=open_spots, ir_open=ir_open)


def build_report(snapshot: LeagueSnapshot, cfg: Config | None = None, every: bool = False) -> MatchupReport:
    """Optimise the user's lineup against this week's opponent. ``every``: draw
    every free agent who can still play, for :mod:`would_start`."""
    cfg = cfg or get_config()
    from .lineup import use_profile

    use_profile(cfg)                      # this league's P(win) calibration
    me = snapshot.my_team
    opp = snapshot.opponent
    notes: list[str] = []
    if opp is None and me.team_id not in getattr(snapshot, "_playoff_byes", set()):
        notes.append("no matchup found in the snapshot; optimising for expected points only")
    wire = late_wire(snapshot, cfg)
    units = {}
    for pos in ("DST", "K"):
        pool = [p for p in snapshot.free_agents if p.position == pos and p.projection is not None]
        pool += [p for p in me.roster if p.position == pos and not p.in_ir_slot]
        # Every unit you could start (the full K and D/ST lists show each one's P(win)).
        units[pos] = sorted(pool, key=lambda p: -(p.projection or 0.0))[:40]
    # The free agents worth trying are drawn in the lineup's own simulation, so
    # P(win) with one of them and P(win) as you stand are the same games.
    extras = [*pickup_pool(snapshot), *season_pool(snapshot), *units["DST"], *units["K"]] if opp else None
    if opp:
        from .final_week import if_out_copies

        extras += if_out_copies(snapshot)     # none before the last week
    playable = None
    if opp and every:
        from .would_start import pool as can_play

        playable = can_play(snapshot)
        extras += playable
    result = optimise(
        me.roster, snapshot.starting_slots,
        opp.roster if opp else None,
        n_sims=int(cfg.raw["roster"]["sims"]), wire=wire, extras=extras,
    )
    if result.current is None:
        notes.append("no lineup is currently set on the platform")
    ideal = None
    if opp is not None:
        try:
            ideal = optimise(me.roster, snapshot.starting_slots, opp.roster, opponent_mode="ideal",
                             n_sims=int(cfg.raw["roster"]["sims"]), wire=wire)
        except Exception:  # noqa: BLE001 - the toggle never blocks the report
            ideal = None
    from .waivers import ir_notes

    notes.extend(ir_notes(snapshot))
    streams: dict[str, list[StreamOption]] = {}
    for pos, pool in units.items():
        try:
            streams[pos] = stream_options(result, pos, pool, n_sims=int(cfg.raw["roster"]["sims"]), sim=result.sim)
        except Exception:  # noqa: BLE001 - a bonus table never blocks the report
            streams[pos] = []
    near: list[PickupOption] = []
    screen: dict[str, PickupOption] = {}
    try:
        pickups = this_week_pickups(snapshot, result, n_sims=int(cfg.raw["roster"]["sims"]), near=near,
                                    wire=wire, pool=playable, screen=screen)
    except Exception:  # noqa: BLE001 - a bonus table never blocks the report
        pickups = []
    return MatchupReport(
        snapshot=snapshot, optimisation=result,
        opponent_name=opp.name if opp else "", notes=notes, streams=streams, pickups=pickups,
        pickup_near=near, optimisation_ideal=ideal, screen=screen,
    )


#: Free agents tried per position: the best projections this week that come
#: within ``PICKUP_REACH`` points of a starter they could replace.
PICKUPS_PER_POSITION = 6
PICKUP_REACH = 3.0
PICKUPS_SHOWN = 6
PICKUPS_NEAR = 3


#: Free agents per position, by season value and room to grow, drawn in the
#: week's simulation as well: the ones the title engine may recommend.
SEASON_POOL = {"QB": 4, "RB": 12, "WR": 16, "TE": 10}


def pickup_pool(snapshot: LeagueSnapshot, starters: list[tuple[str, PlayerRow]] | None = None) -> list[PlayerRow]:
    """The free agents who could start for you this week: the best
    projections at each position that come near the weakest starter they
    could replace (``starters``; default: your best projected lineup)."""
    from ..league.model import SLOT_ELIGIBILITY

    if starters is None:
        roster = [p for p in snapshot.my_team.roster if not p.in_ir_slot]
        starters = best_by_key(roster, snapshot.starting_slots, lambda p: p.week_value).flat()
    pool = []
    for pos in ("QB", "RB", "WR", "TE"):
        # The weakest starter he could replace sets the bar he has to come near.
        bar = [p.week_value for slot, p in starters if pos in SLOT_ELIGIBILITY.get(slot, (slot,))]
        floor = min(bar) - PICKUP_REACH if bar else 0.0
        at = sorted((p for p in snapshot.free_agents
                     if p.position == pos and p.team and not p.on_bye and not p.is_out and not p.locked
                     and p.projection is not None and p.week_value >= floor),
                    key=lambda p: -p.week_value)
        pool.extend(at[:PICKUPS_PER_POSITION])
    return pool


def season_pool(snapshot: LeagueSnapshot) -> list[PlayerRow]:
    """The free agents a waiver move for the season is likely to name."""
    out = []
    for pos, n in SEASON_POOL.items():
        at = sorted((p for p in snapshot.free_agents
                     if p.position == pos and p.team and not p.is_long_term_out and p.ros_value is not None
                     and p.projection is not None),
                    key=lambda p: -(float(p.ros_value or 0.0) + float(p.ros_sd or 0.0)))
        out.extend(at[:n])
    return out


def _roster_open(snapshot: LeagueSnapshot) -> bool:
    """An empty spot: a free agent can be added with nobody dropped."""
    size = sum(snapshot.starting_slots.values()) + int(snapshot.bench_size or 0)
    return bool(snapshot.bench_size) and sum(1 for p in snapshot.my_team.roster if not p.in_ir_slot) < size


def _spare(o: PickupOption, drops: list[PlayerRow]) -> list[PlayerRow]:
    """Of ``drops``, the ones who would not start with him on the roster."""
    starting = {p.player_id for _s, p in o.lineup.flat()}
    return [p for p in drops if p.player_id not in starting and not p.locked]


def this_week_pickups(snapshot: LeagueSnapshot, opt: Optimisation, n_sims: int = 20000,
                      near: list | None = None, wire: Wire | None = None, pool: list[PlayerRow] | None = None,
                      screen: dict[str, PickupOption] | None = None) -> list[PickupOption]:
    """Free agents who would raise your P(win) this week, each with the
    player he would start over and the cheapest one to drop.

    Each is screened, then the move is made in the simulation your own
    lineup was scored on: the drop gone, him on the roster, the lineup
    chosen again by the optimiser's own rule (:meth:`lineup.WeekSim.move`).
    Only one who still starts (or covers a questionable starter) and still
    raises P(win) is returned, with that run's numbers -- what the page will
    say once he is yours, unless the projections move.

    The drop is the bench player with the least rest-of-season value (as the
    waiver engine ranks them) who would not start this week, never one whose
    game has kicked off, never one that leaves a position short; the season
    engine re-prices the move with its own pick of drops
    (:func:`price_pickups`). ``near``, if given, receives the closest few
    that would not help. ``pool``: who to try (default :func:`pickup_pool`);
    ``screen``, if given, receives each one's screening result by id."""
    from .title_moves import _droppable, drop_limits

    if opt.opponent is None:
        return []
    me = snapshot.my_team
    pool = pickup_pool(snapshot, opt.best_win.flat()) if pool is None else pool
    roster = [p for p in me.roster if not p.in_ir_slot]
    sim = opt.sim or week_sim(opt, roster, snapshot.starting_slots, pool, n_sims, wire=wire)
    options = pickup_options(opt, roster, snapshot.starting_slots, pool, wire=wire, sim=sim)
    if screen is not None:
        screen.update({o.player.player_id: copy.copy(o) for o in options})
    out, missed = [], []
    for o in options:
        if o.gain <= 0:
            missed.append(o)
            continue
        drops = _spare(o, _droppable(me.roster, o.player, limits=drop_limits(snapshot)))
        if not drops and not _roster_open(snapshot):
            continue                                      # no way to fit him on the roster
        drop = drops[0] if drops else None
        got = sim.move(o.player, drop)
        if got is None or not got.holds:
            o.holds, o.drop = False, drop
            missed.append(o)
            continue
        o.settle(got, opt.best_win.starters, drop)
        out.append(o)
    out.sort(key=lambda o: -o.gain)
    if near is not None:
        near.extend(missed[:PICKUPS_NEAR])
    return out[:PICKUPS_SHOWN]


def price_pickups(report: MatchupReport, engine) -> None:
    """Title odds of each pickup as a whole move -- this week and the rest of
    the season, the drop included -- on the season engine (which must have
    simulated the pickups: ``TitleEngine(..., extra=...)``). Of the few
    drops cheapest to your title who would not start this week, the one that
    keeps the most title odds is taken, among those with which he still
    starts and helps this week."""
    import numpy as np

    from .title_moves import _droppable, drop_limits

    me = report.snapshot.my_team
    # Priced on the larger, independent check where there is one: the
    # numbers shown are its, not the screening run's.
    engine = engine.confirmation() if getattr(engine, "confirm", False) else engine
    worth = engine.worth_mean() if report.pickups else {}
    stakes = getattr(report, "stakes", None)
    game = next((g for g in (stakes.games if stakes else []) if int(g.week) == int(report.snapshot.week)), None)
    sim = report.optimisation.sim
    gone = []
    for o in report.pickups:
        # The drop he was screened with, now that its cost with your opponent
        # is known (dropped.attach); a better one is looked for below.
        again = sim.move(o.player, o.drop) if sim is not None else None
        if again is not None:
            if again.holds:
                o.settle(again, report.optimisation.best_win.starters, o.drop)
            o.holds = again.holds
        if o.player.player_id not in engine.model.pid:
            if not o.holds:
                gone.append(o)
            continue
        drops = _spare(o, _droppable(me.roster, o.player, worth, drop_limits(report.snapshot)))[: engine.n_drops]
        best = None
        for d in drops:
            week = sim.move(o.player, d) if sim is not None else None
            if week is not None and not week.holds:
                continue
            won = engine.value_now(o.player, d, per_sim=True)
            if best is None or won.mean() > best[1].mean():
                best = (d, won, week)
        if best is None:
            if not o.holds:
                gone.append(o)
            continue
        if best[2] is not None:
            o.settle(best[2], report.optimisation.best_win.starters, best[0])
        o.drop = best[0]
        o.title_gain = float(best[1].mean()) - engine.base
        o.title_noise = float(np.std(best[1] - engine.base_won) / np.sqrt(len(best[1])))
        if game is not None:
            o.week_title = o.gain * max(game.title_win - game.title_loss, 0.0)
        o.claim_cost = 0.0 if o.player.on_waivers is False else float(engine.priority_cost(o.player.player_id))
    if gone:                                 # no drop leaves him a gain: a near miss, not a pickup
        report.pickups = [o for o in report.pickups if all(o is not g for g in gone)]
        report.pickup_near = (gone + list(report.pickup_near or []))[:PICKUPS_NEAR]
    report.pickups.sort(key=lambda o: -o.gain)


def check_title_moves(report: MatchupReport) -> None:
    """What each waiver move priced on the season does to *this* week, made in
    the simulation your lineup was scored on: ``TitleMove.week``."""
    sim = report.optimisation.sim
    if sim is None:
        return
    for m in report.title_moves or []:
        # A stash goes to an IR slot: nothing changes this week.
        if not getattr(m, "how", "") and not m.add.locked and not m.add.is_out:
            m.week = sim.move(m.add, m.drop)

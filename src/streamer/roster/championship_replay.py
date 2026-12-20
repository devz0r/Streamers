"""Paired full seasons. Only settle() reads realized player scores."""
from __future__ import annotations

from collections import Counter
from copy import copy, deepcopy
from dataclasses import dataclass, field
from types import SimpleNamespace

import numpy as np

from ..league.model import LeagueSnapshot, TeamRow
from . import league_replay as lr
from . import lineup, sanity
from .season import playoff_state
from .title_moves import TitleEngine
from .trades import TradeFinder
from .unit_drift import stream_edge
from .waiver_plans import PlanFinder

ARMS = ("coverage", "rule", "matchup", "combined", "trade")
TRADE_WEEK = 9
DRAWS = 4000
COUNTS = ("made", "bye", "title", "requests", "wins_on_wire", "plans", "partial", "lineup_changes",
          "streams", "short", "offered", "accepted", "title_windows", "fills", "final")


@dataclass
class State:
    teams: list[TeamRow]
    order: list[int]
    schedule: list[tuple[int, int, int]]
    seeds: list[int] = field(default_factory=list)
    results: list[dict] = field(default_factory=list)
    stats: Counter = field(default_factory=Counter)


def initial(players, fmt, seed, mine):
    rng = np.random.default_rng(seed)
    ids = lr.draft(players, fmt.n_teams, rng, bench=fmt.bench, slots=fmt.slot_counts)
    return from_draft(players, fmt, seed, mine, ids)


def from_draft(players, fmt, seed, mine, ids):
    """Build the same schedule and initial priority for alternative draft boards."""
    index = {p.player_id: p for p in players}
    teams = [TeamRow(str(i), f"T{i}", roster=[index[k] for k in roster], is_mine=i == mine,
                     acquisitions=0, division=str(i % 2 + 1) if fmt == lr.ESPN else None)
             for i, roster in enumerate(ids)]
    seats = np.random.default_rng(seed + 100000).permutation(fmt.n_teams).tolist()
    schedule = [(w, seats[a], seats[b]) for w, a, b in lr.round_robin(fmt.n_teams, fmt.reg_weeks)]
    return State(teams, list(reversed(range(fmt.n_teams))), schedule)


def legal(roster):
    counts = Counter(p.position for p in roster)
    return all(lr.NEEDS[pos] <= counts[pos] <= cap for pos, cap in lr.CAPS.items())


def check(state, max_size=13):
    ids = [p.player_id for t in state.teams for p in t.roster]
    if len(set(ids)) != len(ids) or not all(len(t.roster) <= max_size and legal(t.roster) for t in state.teams):
        raise ValueError("Invalid roster after clearing")
    if sorted(state.order) != list(range(len(state.teams))):
        raise ValueError("Invalid rolling order")


def board(state, rows, week, year, cfg, bye):
    """Replace last week's held projections, retaining absent players as stubs."""
    fmt = lr.FORMATS[cfg.profile]
    pool = {p.player_id: copy(p) for p in rows}
    if len(pool) != len(rows):
        raise ValueError("Duplicate skill player")
    for p in pool.values():
        p.on_bye = week in bye.get(p.team, ())
        p.on_waivers = True
    for i, t in enumerate(state.teams):
        t.waiver_rank = state.order.index(i) + 1
        t.roster = [pool.pop(p.player_id, None) or lr._stub(p.player_id, p) for p in t.roster]
        for p in t.roster:
            p.slot, p.on_waivers = "BE", False
    snap = LeagueSnapshot(cfg.profile, cfg.profile, "replay", "replay", year, week,
                             fmt.slot_counts, fmt.bench, state.teams, list(pool.values()), None, "",
                             rules=dict(regular_season_weeks=fmt.reg_weeks, playoff_teams=fmt.playoff_teams,
                                        playoff_round_weeks=1, reseed=fmt.reseed, waiver="priority",
                                        waiver_order="rolling", position_limits=lr.CAPS,
                                        schedule=[[w, str(a), str(b)] for w, a, b in state.schedule],
                                        playoff_results=list(state.results)))
    if week <= fmt.reg_weeks:
        pairs = [(a, b) for w, a, b in state.schedule if w == week]
        return snap, pairs, set(state.order)
    bracket = playoff_state(snap, cfg)
    pairs = [(int(a), int(b)) for a, b in bracket.opponents.items() if int(a) < int(b)]
    alive = set(map(int, bracket.opponents)) | set(map(int, bracket.bye_ids))
    return snap, pairs, alive


def acquire(team, pool, add, drop):
    """One atomic request. Cuts stay off the board until next week."""
    if add.player_id not in pool or drop is None or drop not in team.roster:
        return False
    updated = [p for p in team.roster if p.player_id != drop.player_id] + [pool[add.player_id]]
    if not legal(updated):
        return False
    p = pool.pop(add.player_id)
    p.on_waivers, p.slot = False, "BE"
    team.roster = updated
    team.acquisitions += 1
    return True


def coverage(snap, order, pool):
    slots = snap.starting_slots
    ranked = sorted((p for p in pool.values() if lr._plays(p)), key=lambda p: -p.projection)
    for i in order:
        team = snap.teams[i]
        for slot in lr._holes(team.roster, slots):
            protected = lr.best_lineup(team.roster, slots)
            for p in ranked:
                if p.player_id in pool and p.position in lr.ELIGIBLE[slot]:
                    drop = lr._droppable(team.roster, p, protected)
                    if acquire(team, pool, p, drop):
                        break
    snap.free_agents = list(pool.values())


def upgrade(team, pool, slots):
    add = max((p for p in pool.values() if not p.is_long_term_out), key=lr._value, default=None)
    if add is None:
        return False
    drop = lr._droppable(team.roster, add, lr.best_lineup(team.roster, slots))
    return bool(drop and lr._value(add) >= lr._value(drop) + lr.UPGRADE and acquire(team, pool, add, drop))


def clear(state, active, pool, slots, mine, requests):
    """None uses the rule. An empty list passes. Only wins spend priority."""
    queue = list(requests or [])
    stats = state.stats
    stats["requests"] += len(queue)
    stats["plans"] += int(len(queue) > 1)
    wins = 0
    for i in list(state.order):
        if i not in active:
            continue
        team = state.teams[i]
        if i == mine and requests is not None:
            won = False
            while queue and not won:
                won = acquire(team, pool, *queue.pop(0))
        else:
            won = upgrade(team, pool, slots)
        if won:
            state.order.remove(i)
            state.order.append(i)
            wins += int(i == mine)
    # Each rival has at most one upgrade. Any later round is uncontested.
    for pair in queue:
        if acquire(state.teams[mine], pool, *pair):
            wins += 1
            state.order.remove(mine)
            state.order.append(mine)
    stats["wins_on_wire"] += wins
    stats["partial"] += int(requests is not None and 0 < wins < len(requests))


def title_requests(snap, cfg, seed, *, review=None):
    engine = TitleEngine(snap, cfg, n_sims=600, confirm_sims=600, candidates=8, drops=2, seed=seed)
    moves = engine.moves(5)
    plans = PlanFinder(engine, moves).find(3)
    report = SimpleNamespace(title_moves=moves, plans=plans)
    sanity.apply(snap, report)
    choices = [(p.gain, p.moves) for p in report.plans if p.verdict == "plan"]
    choices.extend((m.gain_now - m.priority_cost, [(m.add, m.drop)]) for m in report.title_moves
                   if m.verdict == "claim" and not m.how and not m.watch and m.drop)
    gain, requests = max(choices, key=lambda row: row[0], default=(0, []))
    selected = requests if gain > 0 else []
    return selected if review is None else review(snap, report, selected)


def offer(snap, cfg, history, seed):
    """Return an accepted offer only. Never expose future games to perception."""
    past = history[(history.season < snap.season) |
                   ((history.season == snap.season) & (history.week < snap.week))]
    engine = TitleEngine(snap, cfg, n_sims=600, candidates=8, drops=2, seed=seed)
    finder = TradeFinder(snap, engine.model, history=past, check=engine.confirmation().model)
    board = finder.find(5)
    pool = {p.player_id: p for p in snap.all_players()}
    for deal in sorted(board.top + board.best + board.likely, key=lambda t: -t.expected):
        ours, theirs = finder._rosters(deal)
        if deal.weak or deal.gain <= 0 or not all(legal([pool[k] for k in ids]) for ids in (ours, theirs)):
            continue
        accepted = np.random.default_rng(seed + 900000).random() < deal.p_accept
        return True, (int(deal.partner.team_id), ours, theirs) if accepted else None
    return False, None


def execute(snap, mine, deal):
    partner, ours, theirs = deal
    pool = {p.player_id: p for p in snap.all_players()}
    for i, ids in [(mine, ours), (partner, theirs)]:
        snap.teams[i].roster = [pool[k] for k in ids]
        for p in snap.teams[i].roster:
            p.on_waivers, p.slot = False, "BE"
    taken = set(ours + theirs)
    snap.free_agents = [p for p in snap.free_agents if p.player_id not in taken]


def starters(snap, pairs, active, units, mine, optimize, seed, stats):
    slots = snap.starting_slots
    pick = sorted(active, key=lambda t: (snap.teams[t].wins + snap.teams[t].ties / 2, snap.teams[t].points_for, -t))
    sides = {i: lr.best_lineup(snap.teams[i].roster, slots) for i in active}
    pool = sorted(units, key=lambda p: -p.projection)
    for i in pick:
        for pos in lr.UNIT_SLOTS:
            p = next(p for p in pool if p.position == pos)
            sides[i].append(p)
            pool.remove(p)
    opp = dict(pairs + [(b, a) for a, b in pairs]).get(mine)
    if opp is None or not optimize:
        return sides
    full = dict(slots, DST=1, K=1)
    if min(len(sides[i]) for i in (mine, opp)) < sum(full.values()):
        stats["short"] += 1
        return sides
    roster = [p for p in snap.my_team.roster if lr._plays(p)] + sides[mine][-2:]
    opt = lineup.optimise(roster, full, sides[opp], n_sims=DRAWS, seed=seed)
    chosen = [p for _, p in opt.best_win.flat()]
    stats["lineup_changes"] += int({p.player_id for p in sides[mine]} != opt.best_win.player_ids)
    for pos in lr.UNIT_SLOTS:
        options = lineup.stream_options(opt, pos, pool, n_sims=DRAWS, seed=seed + 1)
        current = next(o for o in options if o.current)
        best = options[0]
        if best.win_probability <= current.win_probability:
            continue
        if snap.week > lr.REG_WEEKS and not any(stream_edge(best, current)):
            continue
        chosen = [best.player if p.position == pos else p for p in chosen]
        stats["streams"] += 1
    sides[mine] = chosen
    return sides


def settle(state, week, pairs, sides, points, mine):
    """Bank completed games only after all decisions. Scores use league precision."""
    scores = {i: round(sum(points.get((week, p.player_id), 0.) for p in rows), 6)
              for i, rows in sides.items()}
    for a, b in pairs:
        if week <= lr.REG_WEEKS:
            for i, j in ((a, b), (b, a)):
                t = state.teams[i]
                t.points_for = round(t.points_for + scores[i], 6)
                t.wins += int(scores[i] > scores[j])
                t.losses += int(scores[i] < scores[j])
                t.ties += int(scores[i] == scores[j])
        else:
            state.results.append(dict(week=week, teams=[str(a), str(b)],
                                      scores={str(i): scores[i] for i in [a, b]}))
            if week == lr.LAST_WEEK:
                state.stats["final"] = int(mine in (a, b))
                # Resolve score ties by the original seed, supplied by the bracket.
                winner = max((a, b), key=lambda i: (scores[i], -state.seeds.index(i)))
                state.stats["title"] = int(winner == mine)


def replay(data, seed, mine):
    """Fork from the exact pre-offer state, avoiding a second search on identical inputs."""
    cfg, year = data.cfg, data.year
    lineup.use_profile(cfg)
    first = initial(data.rows[1], lr.FORMATS[cfg.profile], seed, mine)
    states = {name: deepcopy(first) for name in ARMS[:-1]}
    for week in range(1, lr.LAST_WEEK + 1):
        decision_seed = seed * 100 + week
        for name in list(states):
            state = states[name]
            snap, pairs, active = board(state, data.rows[week], week, year, cfg, data.bye)
            if week == lr.REG_WEEKS + 1:
                state.seeds = playoff_state(snap, cfg).seeds
                state.stats.update(made=int(mine in active), bye=int(mine in state.seeds[:2]))
            if name == "combined" and week == TRADE_WEEK:
                proposed, trade = offer(snap, cfg, data.history, decision_seed)
                if trade:
                    states["trade"] = deepcopy(state)
                    alt = states["trade"]
                    view, _, _ = board(alt, data.rows[week], week, year, cfg, data.bye)
                    execute(view, mine, trade)
                    alt.stats.update(offered=1, accepted=1)
                    play_week(data, alt, view, pairs, active, mine, "trade", decision_seed)
            play_week(data, state, snap, pairs, active, mine, name, decision_seed)
    if "trade" not in states:
        states["trade"] = deepcopy(states["combined"])
        states["trade"].stats["offered"] = int(proposed)
    rows = []
    for name, state in states.items():
        t = state.teams[mine]
        if len(state.results) != 5 or t.wins + t.ties + t.losses != 14:
            raise ValueError("Unfinished season")
        rows.append(dict(profile=cfg.profile, season=year, seed=seed, seat=mine, arm=name,
                         wins=t.wins + t.ties / 2, points=t.points_for,
                         **{key: state.stats[key] for key in COUNTS}))
    return rows


def play_week(data, state, snap, pairs, active, mine, name, seed):
    if snap.week > 1:
        pool = {p.player_id: p for p in snap.free_agents}
        before = snap.my_team.acquisitions
        coverage(snap, [i for i in state.order if i in active], pool)
        state.stats["fills"] += snap.my_team.acquisitions - before
        requests = [] if name == "coverage" else None
        if name in ("combined", "trade") and mine in active:
            state.stats["title_windows"] += 1
            requests = title_requests(snap, data.cfg, seed)
        clear(state, active, pool, snap.starting_slots, mine, requests)
    check(state)
    choices = starters(snap, pairs, active, data.units[snap.week], mine,
                       name in ("matchup", "combined", "trade"), seed, state.stats)
    settle(state, snap.week, pairs, choices, data.points, mine)

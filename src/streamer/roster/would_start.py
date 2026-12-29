"""Would he start for you this week? The answer behind the button on every free agent.

Each free agent who can still play this week is put on your roster in the
simulation your own lineup was scored on, a player dropped for him, and the
lineup chosen again by the optimiser's rule (:meth:`lineup.WeekSim.move`),
the check a flagged pickup has to pass. The page only looks the answers up:
a simulation in the browser would need every player's draws and a second copy
of the rules, and could disagree with the lineup. DECISIONS.md, "Would he
start?".
"""

from __future__ import annotations

from ..league.model import LeagueSnapshot, PlayerRow
from . import lineup as lu
from .dropped import note
from .unit_drift import stream_edge

SKILL = ("QB", "RB", "WR", "TE")
#: Free agents tried, best projections first (ESPN lists hundreds who will not play).
TRIED = 150
#: Drops tried for each, cheapest first.
DROPS = 6
#: A dearer drop has to add this much P(win) over a cheaper one.
DROP_EDGE = 0.002


def pool(snapshot: LeagueSnapshot, n: int = TRIED) -> list[PlayerRow]:
    """The free agents who can still score for you this week."""
    can = [p for p in snapshot.free_agents if p.position in SKILL and not _cannot(p)]
    return sorted(can, key=lambda p: -p.week_value)[:n]


def _cannot(p: PlayerRow) -> str:
    """Why he can add nothing to this week, or ""."""
    if p.actual_points is not None:
        return f"his game is over ({p.actual_points:.1f} points)"
    if p.locked:
        return "his game has started"
    if p.unsigned:
        return "he is not on an NFL roster"
    if p.on_bye:
        return "he is on a bye"
    if p.is_out:
        return "he is out"
    if not p.projection or p.projection <= 0:
        return "he is not projected to score"
    return ""


def _pct(p: float) -> str:
    return f"{p:.1%}"


def _win(base: float, now: float) -> str:
    return f"P(win) {_pct(base)} to {_pct(now)} ({(now - base) * 100:+.1f})"


def _best_drop(sim, add: PlayerRow, drops: list[PlayerRow | None]):
    """The cheapest drop that gives up next to nothing this week."""
    tried = [(d, got) for d in drops if (got := sim.move(add, d)) is not None
             and (d is None or d.player_id not in got.lineup.player_ids)]
    if not tried:
        return None
    top = max(got.gain for _d, got in tried)
    return next((d, got) for d, got in tried if got.gain >= top - DROP_EDGE)


def _skill(report, p: PlayerRow, drops: list[PlayerRow | None]) -> dict:
    opt = report.optimisation
    flagged = next((o for o in report.pickups if o.player.player_id == p.player_id), None)
    if flagged is not None:                         # his card has settled the drop
        drops = [flagged.drop]
    best = _best_drop(opt.sim, p, drops)
    if best is None:
        return {"v": "na", "t": "Can't tell: nobody on your roster can be dropped for him."}
    drop, got = best
    how = f"drop {drop.name}".rstrip(".") if drop is not None else "you have an open roster spot"
    win = _win(got.base, got.lineup.win_probability)
    said = f" {n}." if (n := note(got)) else ""
    if got.starts:
        swaps = lu.diff_lineups(opt.best_win.starters, got.lineup.starters)
        slot, over = next(((s, b) for s, b, q in swaps if q.player_id == p.player_id), ("", None))
        spot = f"at {slot}" + (f" over {over.name}" if over is not None else "")
        clear = got.holds and got.gain >= max(lu.MIN_WIN_EDGE, 2.0 * got.noise)
        word = "Yes" if clear else "Toss-up"
        return {"v": "yes" if clear else "close", "t": f"{word}: he would start {spot}; {how}. {win}"
                + ("." if clear else ", too close to call.") + said}
    if got.cover is not None:
        return {"v": "cover", "t": f"Not at first: he would sit on your bench and start if {got.cover.name} "
                                   f"is ruled out; {how}. {win}.{said}"}
    o = report.screen.get(p.player_id)
    anyway = ""
    if o is not None and o.changes:
        over = next((b.name for _s, b, q in o.changes if q.player_id == p.player_id and b is not None), "")
        anyway = (f" Starting him{f' over {over}' if over else ''} anyway changes P(win) by "
                  f"{o.gain * 100:+.1f} points.")
    return {"v": "no", "t": f"No: your lineup stays as it is.{anyway}"}


def _unit(report, p: PlayerRow) -> dict | None:
    """A defence or kicker, on the streaming table's terms: he takes your current one's place."""
    opts = (report.streams or {}).get(p.position) or []
    mine = next((o for o in opts if o.current), None)
    his = next((o for o in opts if o.player.player_id == p.player_id), None)
    if mine is None or his is None:
        return None
    empty = mine.player.player_id.startswith("__empty_")
    over = "in your empty slot" if empty else f"over {mine.player.name}"
    win = _win(mine.win_probability, his.win_probability) + (f". {his.rival_note}" if his.rival_note else "")
    if any(stream_edge(his, mine)):
        return {"v": "yes", "t": f"Yes: worth starting {over} this week. {win}."}
    if his.win_probability >= mine.win_probability - max(0.005, 2 * his.noise):
        return {"v": "close", "t": f"Toss-up {over}: too close to be worth a move. {win}."}
    return {"v": "no", "t": f"No: worse than {'an empty slot' if empty else mine.player.name} this week. {win}."}


def build(report, worth: dict[str, float] | None = None) -> dict[str, dict]:
    """Free agent's id -> ``{"v": yes | close | cover | no | na, "t": the answer}``.
    ``worth``: what each of your players is worth to your title, for the order
    drops are tried in (as the waiver moves have it)."""
    from .matchup import _roster_open
    from .title_moves import _droppable, drop_limits

    snap, opt = report.snapshot, report.optimisation
    if opt is None or opt.opponent is None or opt.sim is None:
        return {}
    roster = snap.my_team.roster
    limits = drop_limits(snap)
    ids = {p.player_id for p in pool(snap) if p.player_id in opt.sim.index}
    out: dict[str, dict] = {}
    for p in snap.free_agents:
        why = _cannot(p)
        if why:
            out[p.player_id] = {"v": "na", "t": f"Not this week: {why}."}
        elif p.position in ("DST", "K"):
            got = _unit(report, p)
            if got is not None:
                out[p.player_id] = got
        elif p.player_id in ids:
            drops: list[PlayerRow | None] = [d for d in _droppable(roster, p, worth, limits) if not d.locked][:DROPS]
            if _roster_open(snap):
                drops = [None]
            out[p.player_id] = _skill(report, p, drops)
    return out

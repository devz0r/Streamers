"""The championship hub: every move you can make, in one unit.

Lineups, D/ST and K streams, waiver claims (blocks included), multi-move
waiver plans and trades are each priced elsewhere; this puts them on one
list ranked by what they do to P(win the title).

Season moves are already priced in title odds. A move that only changes
this week -- a lineup swap, a streamed defence or kicker -- moves P(win the
week), and a win this week is worth a measured amount of title odds (the
must-win calculation: this week's game forced to a win and to a loss in
every simulated season). In a knockout game the swing is the title
chance with advancement forced, since a loss ends the season. Their
product is the estimated title gain from this week's change alone.

A trade adds its gain only if the other manager says yes, so it is ranked
by the expected gain (gain x chance of a yes), with the gain if accepted
shown beside it; offers of the same players are one decision, listed once.

Each move is priced on its own, against the roster as it stands; they are
not additive. Make the top one and refresh.
"""

from __future__ import annotations

from dataclasses import dataclass

from .title_moves import BLOCK_NOTE, move_text
from .unit_drift import stream_edge

KINDS = ("Lineup", "Stream", "Pickup", "Waiver", "Stash", "Block", "Plan", "Trade")


@dataclass
class HubAction:
    kind: str           # one of KINDS
    headline: str
    detail: str
    gain: float         # change in P(title)
    note: str           # verdict, yes-chance, timing
    section: str        # which detail section explains it
    firm: bool = True   # False when the outcome is not yours alone (a trade offer)
    #: Change in P(make the playoffs), where the move was priced on the season
    #: simulation (waivers, trades); None for this week's lineup and streams.
    playoffs: float | None = None
    #: A trade's gain if he says yes (``gain`` is that times the chance he
    #: does, which is what it is ranked by); None for moves that are yours alone.
    if_yes: float | None = None
    accept: float | None = None


def week_title_value(report) -> float | None:
    """Title swing for the same game the weekly lineup was scored against."""
    st = getattr(report, "stakes", None)
    if st is None:
        return None
    week = int(report.snapshot.week)
    playoff = getattr(st, "playoff", None)
    if playoff is not None:
        match = report.snapshot.matchup
        if (playoff.status != "active" or playoff.week != week or match is None or match.week != week
                or match.my_team_id != playoff.team_id or match.opponent_team_id != playoff.opponent_id
                or report.snapshot.my_team.team_id != playoff.team_id
                or report.optimisation.opponent is None):
            return None
        return playoff.title_if_win
    game = next((g for g in st.games if g.week == week), None)
    return None if game is None else max(game.title_win - game.title_loss, 0.0)


def _second_opinion(report, cfg):
    """"; <what the FantasyPros consensus thinks>" where it is well off our view."""
    if cfg is None:
        return lambda p: ""
    from .consensus import note, our_ranks

    ours = our_ranks(report.snapshot)

    def say(p) -> str:
        n = note(p, ours, cfg)
        return f"; {p.name}: {n}" if n else ""
    return say


def actions(report, cfg=None) -> list[HubAction]:
    """Every priced move, best first."""
    out: list[HubAction] = []
    playoff = getattr(getattr(report, "stakes", None), "playoff", None)
    if playoff and playoff.status in ("champion", "eliminated"):
        return []
    second = _second_opinion(report, cfg)
    per_win = week_title_value(report)
    opt = report.optimisation

    # -- this week ------------------------------------------------------
    def fixed(player):
        return player is not None and (player.locked or player.actual_points is not None)

    cur = report.current_win_probability
    if per_win is not None and cur is not None and opt.changes and not any(
            fixed(b) or fixed(s) or s.is_out for _, b, s in opt.changes):
        dp = report.win_probability - cur
        if dp > 0:
            swaps = "; ".join(f"start {s.name}" + (f" over {b.name}" if b is not None else "")
                              for _slot, b, s in opt.changes)
            out.append(HubAction("Lineup", "Set the recommended lineup", swaps, dp * per_win,
                                 f"P(win this week) {cur:.1%} to {report.win_probability:.1%}", "lineup"))
    if per_win is not None:
        for pos, label in (("DST", "defence"), ("K", "kicker")):
            opts = report.streams.get(pos) or []
            mine = next((o for o in opts if o.current), None)
            if mine is None or fixed(mine.player):
                continue
            best = next((o for o in opts if not o.current and not fixed(o.player) and not o.player.is_out), None)
            if best is None or best.win_probability <= mine.win_probability:
                continue
            dp = best.win_probability - mine.win_probability
            if playoff and not any(stream_edge(best, mine)):
                continue
            over = (f"your {label} slot is empty" if mine.player.player_id.startswith("__empty_")
                    else f"{label} for this week, over {mine.player.name}")
            note = f"P(win this week) +{dp * 100:.1f}"
            if playoff:
                note += " with the recommended lineup"
                if best.player.on_waivers:
                    note += " if the claim clears before kickoff"
            out.append(HubAction("Stream", f"Stream {best.player.name}", over, dp * per_win, note, "streams"))

    # A free agent for this week: priced as the whole move where the season
    # engine could (this week and the rest of the season, the drop
    # included), else as this week's win alone. One already on the waiver
    # list is left to that entry.
    on_list = {m.add.player_id for m in report.title_moves or []}
    for o in getattr(report, "pickups", None) or []:
        if o.player.player_id in on_list or not o.clear:
            continue
        gain = getattr(o, "title_net", o.title_gain) if o.title_gain is not None else (o.gain * per_win if per_win is not None else None)
        if gain is None:
            continue
        detail = "; ".join(filter(None, [
            o.moves_text,
            f"drop {o.drop.name}" if o.drop is not None else ""])) + second(o.player)
        out.append(HubAction("Pickup", f"Add {o.player.name} for this week", detail, gain,
                             f"P(win this week) {o.base:.0%} to {o.win_probability:.0%}"
                             + ("" if o.title_gain is not None else "; this week only"), "streams"))

    # The last week: a backup who starts if the man ahead of him sits.
    last = getattr(report, "final_week", None)
    for b in (last.backups if last is not None and per_win is not None else []):
        if b.mine or not b.clear or b.player.player_id in on_list:
            continue
        out.append(HubAction("Pickup", f"Add {b.player.name}",
                             f"he starts for you if {b.lead.name} is out"
                             + (f"; drop {b.drop.name}" if b.drop is not None else ""), b.value * per_win,
                             f"{1.0 - b.lead.play_probability:.0%} to happen, P(win this week) {b.if_out * 100:+.1f} if it does",
                             "waivers"))

    # -- the season ------------------------------------------------------
    for m in report.title_moves or []:
        gain = m.gain_now - m.priority_cost
        blocking = m.block_value >= BLOCK_NOTE and bool(m.rival_name)
        note = {"claim": "claim now", "lean": "toss-up, no clear edge", "wait": "worth adding, but could wait"}[m.verdict]
        if getattr(m, "watch", False):
            note = "watch: not worth a move yet"
        if m.priority_cost > 0:
            note += f"; after your waiver priority ({m.priority_cost * 100:.1f})"
        options = getattr(m, "drop_options", None)
        detail = move_text(m, options)
        if options:
            detail += " -- a toss-up, your call"
        if blocking:
            detail += f"; keeps him from {m.rival_name}"
        detail += second(m.add)
        kind = "Stash" if getattr(m, "how", "") else "Block" if blocking else "Waiver"
        out.append(HubAction(kind, f"Add {m.add.name}", detail, gain,
                             note, "waivers", playoffs=(m.po_now - m.po_base) if getattr(m, "po_base", 0) else None))
    for plan in getattr(report, "plans", None) or []:
        from .waiver_plans import paired_drop

        if plan.verdict == "none":
            continue
        steps = " → ".join(f"{'Add' if a.on_waivers is False else 'Claim'} {a.name}, "
                           f"drop {paired_drop(plan, d)}" for a, d in plan.moves)
        if getattr(plan, "drop_options", None):
            steps += " (choose one drop per step, odds assume the whole plan)"
        out.append(HubAction("Plan", f"{len(plan.moves)} moves together", steps, plan.gain,
                             "make the plan" if plan.verdict == "plan" else "close call vs the best single move",
                             "waivers"))
    board = getattr(report, "trades", None)
    if board:
        # A trade adds its gain only if he says yes, so it is ranked by the
        # expected gain; and alternatives offering the same players are one
        # decision, so only the best of them is listed.
        best_by_give: dict[tuple, object] = {}
        for t in board.top + board.best + board.likely:
            key = tuple(sorted(p.player_id for p in t.give))
            if key not in best_by_give or t.p_accept * t.gain > best_by_give[key].p_accept * best_by_give[key].gain:
                best_by_give[key] = t
        from .trades import days_to_deadline, deadline_text

        snap = getattr(report, "snapshot", None)
        left = days_to_deadline(snap) if snap is not None else None
        soon = f"; {deadline_text(snap).lower()}" if left is not None and 0 <= left <= 14 else ""
        for t in best_by_give.values():
            give = " + ".join(p.name for p in t.give)
            get = " + ".join(p.name for p in t.get)
            out.append(HubAction("Trade", f"Trade {give} for {get}",
                                 f"with {t.partner.name}"
                                 + (f", then add {t.my_add.name}" if getattr(t, "my_add", None) is not None else "")
                                 + "".join(second(p) for p in t.get + t.give),
                                 t.p_accept * t.gain,
                                 f"{t.gain * 100:+.1f} if he accepts, chance of a yes ~{t.p_accept:.0%}"
                                 + ("; win-win" if t.win_win else "") + soon, "trades", firm=False,
                                 playoffs=t.p_accept * (t.po_new - t.po_base) if getattr(t, "po_base", 0) else None,
                                 if_yes=t.gain, accept=t.p_accept))
    out.sort(key=lambda a: -a.gain)
    return [a for a in out if a.gain > 0]

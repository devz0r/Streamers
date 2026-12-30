"""The "My team" panel for the published page.

Each league gets its own sync status. Public rankings remain available
when recommendations are paused.
"""

from __future__ import annotations

import base64
import html
import json
import os
import re

import numpy as np

from ..config import Config
from ..league import freshness
from ..league.model import LeagueSnapshot, short_status
from .matchup import MatchupReport
from . import injury_actions
from .final_week import is_final
from .title_moves import move_text
from .trades import deadline_text
from .waiver_plans import paired_drop
from .waivers import Move, drop_watch, stashes


def _live_card(snapshot, opt, cfg, opponent_name: str, report=None) -> str:
    """Live scores and P(win) while the games are on (static/live.js fills
    it in the browser; hidden until a game has started), and what the game
    does to your playoff and title odds."""
    if cfg is None or _playoff_bye(snapshot):
        return ""
    from .live import block, season_stakes

    try:
        stakes = season_stakes(snapshot, getattr(report, "season", None), getattr(report, "stakes", None))
        return block(snapshot, opt, cfg.for_profile(snapshot.profile), opponent_name, stakes)
    except Exception:  # noqa: BLE001 - a live card never blocks the page
        return ""


def _fallback_card(opt) -> str:
    """"If he is ruled out": for each questionable starter, when you will know
    and who could take his slot then, best first, with what it takes (a bench
    swap, an open roster spot, or moving him to IR to add a free agent)."""
    from datetime import datetime
    from zoneinfo import ZoneInfo

    from .lineup import HOW_BENCH, HOW_IR, HOW_OPEN

    plans = getattr(opt, "fallbacks", None) or []
    if not plans:
        return ""
    et = ZoneInfo("America/New_York")
    out = ['<h3>If a questionable starter is ruled out</h3>']
    for f in plans:
        when = f.deadline.astimezone(et)
        now = datetime.now(et)
        day = "" if when.date() == now.date() else when.strftime("%A ")
        head = (f"<p class='sub'><b>{_e(f.starter.name)}</b> ({_e(f.slot)}, "
                f"{f.starter.play_probability:.0%} to play): inactives about {day}{when.strftime('%-I:%M %p')} ET.")
        if not f.options:
            out.append(head + " No eligible backup found for that window. Check your bench and available free agents.</p>")
            continue
        rows = []
        for c, how in f.options:
            step = ("from your bench" if how == HOW_BENCH else
                    "free agent: add him to your open roster spot" if how == HOW_OPEN else
                    f"free agent: move {f.starter.name} to IR once he is marked out, then add him"
                    if how == HOW_IR else how)
            mark = " <b>&larr; counted in your P(win)</b>" if f.priced is not None and c.player_id == f.priced.player_id else ""
            move = (getattr(f, "moves", None) or {}).get(c.player_id)
            if move is not None:
                step += f"; move {move[0].name} to {f.slot} and start {c.name} at {move[1]}"
            rows.append(f"<li>{_e(c.name)} ({_e(c.position)}, {_e(c.team or '--')}) "
                        f"{c.week_value:.1f} -- {_e(step)}{mark}</li>")
        out.append(head + f"</p><ul class='sub'>{''.join(rows)}</ul>")
    out.append("<p class='sub'>A free agent must be a free agent then, not on waivers; check before relying "
               "on one. The page refreshes about 6:55 PM ET before Thursday, Sunday and Monday night games, "
               "after their inactives.</p>")
    return "".join(out)


def _e(v: object) -> str:
    return html.escape("" if v is None else str(v))


def _pct(v: float | None) -> str:
    return "--" if v is None else f"{v * 100:.0f}%"


def pos_chip(pos: object) -> str:
    """A position as a coloured chip (colours in the stylesheet, ``.pc-QB``...)."""
    text = "" if pos is None else str(pos)
    if not text:
        return ""
    key = "DST" if text.upper() in ("DST", "D/ST", "DEF") else text.upper()
    return f'<span class="pc pc-{_e(key)}">{_e(text)}</span>'


def face(p: object) -> str:
    """A player's photo (or a unit's team logo), when one is known; it removes
    itself if the image will not load."""
    url = getattr(p, "photo", "") or ""
    if not url:
        return ""
    return (f'<img class="face" src="{_e(url)}" alt="" width="28" height="28" loading="lazy" '
            'decoding="async" referrerpolicy="no-referrer" onerror="this.remove()">')


def trend(p: object) -> str:
    """His season value's move since last week: green up, red down, yellow
    flat, deeper for a bigger move (:mod:`streamer.roster.value_trend`)."""
    from .value_trend import change, level

    d = change(p) if getattr(p, "ros_prev", None) is not None else None
    if d is None:
        return ""
    lv = level(d)
    arrow = "&#9650;" if lv > 0 else "&#9660;" if lv < 0 else "&#9679;"
    why = f"{p.ros_prev:.1f} &rarr; {p.ros_value:.1f} a game since last week"
    if p.ros_prev:
        why += f" ({d / p.ros_prev:+.0%})"
    if getattr(p, "ros_prev_model_changed", False):
        why += "; the model changed since, so part of this is the model"
    return (f' <span class="tr tr{lv:+d}" title="{why}">{arrow}{abs(d):.1f}</span>'
            if lv else f' <span class="tr tr0" title="{why}">{arrow}0</span>')


#: Points a range bar spans, end to end.
RANGE_SCALE = 35.0


def _ceiling(opt, p) -> str:
    """The chance of a big week under a player's range: what an underdog is buying on a close call."""
    from .lineup import BIG_WEEK

    c = (getattr(opt, "ceilings", None) or {}).get(p.player_id)
    if c is None or p.actual_points is not None:
        return ""
    return f"<div class='opp'>{c:.0%} for {BIG_WEEK:.0f}+</div>"


def range_bar(lo: float | None, hi: float | None) -> str:
    """A floor-to-ceiling bar beside a range's numbers, on a fixed scale so
    ranges compare down a table."""
    if lo is None or hi is None or not (np.isfinite(lo) and np.isfinite(hi)):
        return ""
    a = min(max(float(lo), 0.0), RANGE_SCALE) / RANGE_SCALE * 100
    b = min(max(float(hi), 0.0), RANGE_SCALE) / RANGE_SCALE * 100
    return (f'<span class="rb" aria-hidden="true"><i style="left:{a:.0f}%;width:{max(b - a, 2):.0f}%"></i>'
            "</span>")


#: The tabs a league's page is split into, in order: (key, label).
TABS = (("hub", "Hub"), ("lineup", "Lineup"), ("streams", "Streamers"), ("roster", "Roster"),
        ("waivers", "Waivers"), ("trades", "Trades"), ("players", "Players"), ("betting", "Betting"),
        ("season", "Season"), ("model", "Model"))
#: Which tab explains each kind of hub move.
_TAB_OF = {"lineup": "lineup", "streams": "streams", "waivers": "waivers", "trades": "trades"}


def tab_link(uid: str, tab: str, text: str = "details") -> str:
    """A link that switches to another tab of the same league (no script: a
    label for that tab's radio)."""
    return f'<label class="tab-link" for="sec-{uid}-{tab}">{_e(text)}</label>'


def render_my_team(
    snapshot: LeagueSnapshot, report: MatchupReport, moves: list[Move], cfg: Config
) -> str:
    """HTML for the panel, every section in order; empty if nothing to show."""
    return "".join(html for _key, html in team_sections(snapshot, report, moves, cfg).items())


def team_sections(
    snapshot: LeagueSnapshot, report: MatchupReport, moves: list[Move], cfg: Config
) -> dict[str, str]:
    """The panel split by tab: key (see :data:`TABS`) -> HTML."""
    me = snapshot.my_team
    opt = report.optimisation
    uid = _e(snapshot.profile)
    out: dict[str, str] = {}

    # -- hub ---------------------------------------------------------------
    head = (f'<p class="sub">{_e(snapshot.league_name or snapshot.platform.upper())} &middot; '
            f"{_e(me.name)} ({me.wins}-{me.losses})</p>")
    cur = report.current_win_probability
    gain = "" if cur is None else f" (from {_pct(cur)} as set)"
    opp_line = ""
    if opt.opponent is not None:
        opp_line = (f"<span>you {opt.best_win.expected:.1f} &plusmn; {opt.best_win.sd:.0f}</span>"
                    f"<span>them {opt.opponent.expected:.1f} &plusmn; {opt.opponent.sd:.0f}</span>")
    matchup = (
        '<div class="card"><div class="row"><div class="rank">&#9878;</div>'
        f'<div><span class="name">vs {_e(report.opponent_name or "?")}</span> '
        f'<span class="opp">{_e(report.verdict())}</span></div>'
        f'<div class="pts">{_pct(report.win_probability)}</div></div>'
        f'<div class="meta"><span>P(win) with the recommended lineup{_e(gain)}</span>{opp_line}'
        f"<span>{tab_link(uid, 'lineup', 'lineup')}</span></div>"
        "</div>"
    )
    if _playoff_bye(snapshot):
        matchup = '<div class="card"><b>Playoff bye</b> &middot; No lineup needed this week.</div>'
    if getattr(snapshot, "_playoff_warning", ""):
        head += f'<p class="card">Title odds unavailable. {_e(snapshot._playoff_warning)}</p>'
    alerts = "" if _playoff_bye(snapshot) else injury_actions.card(snapshot, opt, tab_link(uid, "lineup", "Review lineup"))
    out["hub"] = head + alerts + _hub(report, uid, cfg) + matchup + _news(snapshot)
    out["kpis"] = kpi_tiles(snapshot, report)

    # -- lineup ------------------------------------------------------------
    has_vegas = any(p.vegas_points is not None for p in snapshot.my_team.roster)
    lineup = [_pickup_pointer(report, uid), _live_card(snapshot, opt, cfg, report.opponent_name, report),
              _lineup_modes(snapshot, report, has_vegas)]
    if has_vegas:
        lineup.append(_vegas_section(snapshot, opt, cfg, getattr(snapshot, "_vegas_report", None)))
    lineup.append(_any_team_lineup(report))
    lineup.append(_sources(snapshot, cfg))
    for note in report.notes:
        lineup.append(f'<p class="sub">Note: {_e(note)}.</p>')
    out["lineup"] = "".join(lineup)

    # -- roster ------------------------------------------------------------
    roster = _roster(report, uid)
    if roster:
        out["roster"] = roster

    # -- waivers -----------------------------------------------------------
    final = is_final(snapshot)
    waivers = [_final_week(report)]
    if report.title_moves is not None:
        waivers.append(_tonight(report))
        waivers.append(_title_moves(report) + _blocks(report) + _plans(report)
                       + ("" if final else _unit_table(report, "qb_table", (("QB", "Quarterbacks"),), "Playoff weeks: quarterbacks",
                                     "a quarterback to stream: the matchup and the game total move him more than "
                                     "any other position, so one with a soft week 16 is a week-16 stream")))
        stream_moves = [m for m in moves if m.add.position in ("DST", "K")]
    else:
        stream_moves = moves
        waivers.append(_move_cards(report, moves, "Waiver moves"))
    # In the last week nobody has time to grow into a role.
    tickets = [] if final else stashes(snapshot, moves, n=3)
    if tickets:
        cards = []
        for t in tickets:
            p = t.player
            cards.append(
                '<div class="card"><div class="row">'
                '<div class="rank">&#8599;</div>'
                f'<div>{face(p)}<span class="name">{_e(p.name)}</span> '
                f'<span class="opp">{pos_chip(p.position)} {_e(p.team or "")}</span></div>'
                f'<div class="pts" title="expected points a game he could add over your weakest starter">'
                f'+{t.value:.1f}</div></div>'
                f'<div class="why">{(p.ros_value or 0):.1f} a game now{trend(p)}, could be worth '
                f'{t.ceiling:.1f}; {_e("; ".join(t.reasons))}</div></div>'
            )
        waivers.append(
            "<h3>Upside stashes</h3>"
            '<p class="sub">Not enough projected value to clear the bar yet, but the most room '
            "to grow, best first. The number is what he could add to your lineup: the points a "
            "game by which he could outgrow the weakest starter he would replace, plus, for a "
            "handcuff, the chance the lead back misses time times what the job is worth. "
            "<i>Could be worth</i> is his ceiling a game in a month if things break his way (85th "
            "percentile of how projections move). Worth a bench spot you would otherwise waste.</p>"
            + "".join(cards))
    waivers.append(_try_pickup(report))
    if not final:
        waivers.append(_lottery(snapshot, cfg))
    if final and getattr(report, "final_week", None) is not None:
        pass                                        # its own list says who can go
    elif getattr(report, "roster_values", None):
        from .roster_view import cheapest

        cut = cheapest(report.roster_values, snapshot.my_team.roster, 3)
        if cut:
            waivers.append('<p class="sub">Drop watch, cheapest to your title odds: ' + _cut_names(cut)
                           + f" &middot; {tab_link(uid, 'roster', 'Roster')}</p>")
    else:
        watch = drop_watch(snapshot, n=3)
        if watch:
            waivers.append('<p class="sub">Drop watch: '
                           + ", ".join(f"{_e(p.name)} ({(p.projection or 0):.1f})" for p in watch) + "</p>")
    # Once trading has closed the evaluator only prices pickups: it sits here.
    closed = bool((getattr(report, "trade_eval", None) or {}).get("closed"))
    if closed:
        waivers.append(_trade_evaluator(report))
    out["waivers"] = "".join(waivers)

    # -- trades ------------------------------------------------------------
    trades = _trades(report) + _league_trades(report) + ("" if closed else _trade_evaluator(report))
    if trades:
        out["trades"] = trades

    # -- streamers: anyone available who beats who you have -----------------
    streams = _streams(report)
    if report.title_moves is not None:
        streams = _move_cards(report, stream_moves, "D/ST and K streams") + streams
    streams = _streamers(report) + _pickups(report) + streams + _unit_table(report)
    out["streams"] = streams

    # -- season ------------------------------------------------------------
    season = _season(report) + _seeding(report) + _path(report) + _stakes(report)
    if season:
        out["season"] = season

    players = _top_players(report)
    if players:
        out["players"] = players

    card = _scorecard(report) + _start_scorecard(getattr(report, "start_scorecard", None))
    if card:
        out["model"] = "<h2>Player projections, graded</h2>" + card
    if getattr(report, "objective", "title") == "wins":
        spoiler(out)
    return out


#: Spoiler mode's words for the title engine's: an eliminated team's moves are
#: priced on its win chance over the games it has left (title_moves.objective).
_GAMES = "win chance over your games left"
_SPOILER_WORDS = (("points of title odds", f"points of {_GAMES}"),
                  ("your title odds", f"your {_GAMES}"),
                  ("title odds", _GAMES),
                  ("P(title)", "P(win), games left"), ("in P(win the title)", f"in your {_GAMES}"), ("<th>Title</th>", "<th>Wins</th>"),
                  ("<b>Title</b>", "<b>Wins</b>"), ("<span>title ", "<span>win chance "),
                  ("&middot; title ", "&middot; win chance "), ("(title ", "(win chance "))


def spoiler(out: dict[str, str]) -> None:
    """Re-word the move, plan and roster sections for an eliminated team, and say why."""
    for key in ("hub", "roster", "waivers", "streams"):
        if key not in out:
            continue
        for a, b in _SPOILER_WORDS:
            out[key] = out[key].replace(a, b)
    banner = ('<div class="card"><p class="sub"><b>Spoiler mode.</b> You are out of the playoffs in every '
              "simulated season, so every move here is priced on what is left to play for: your chance of winning "
              "the regular-season games you have left. A player counts for every one of them (one on bye this "
              "week is not free to drop); a defence or kicker counts for this week only, since it is streamed "
              "again next week.</p></div>")
    out["waivers"] = banner + out.get("waivers", "")


def _lineup_core(snapshot: LeagueSnapshot, report: MatchupReport, has_vegas: bool, key: str = "",
                 first=None) -> str:
    """P(win), head to head, the recommended lineup and why, for one
    optimisation (against the opponent as set, or at their best). ``first``:
    see :func:`_editor`."""
    opt = report.optimisation
    cur = report.current_win_probability
    gain = "" if cur is None else f" (from {_pct(cur)} as set)"
    changed = {p.player_id for _s, _b, p in opt.changes}
    rows = []
    for slot, p in opt.best_win.flat():
        flag = ""
        if p.actual_points is not None:
            flag = ' <span class="opp">final</span>'
        elif p.locked:
            flag = ' <span class="opp">locked</span>'
        elif p.player_id in changed:
            flag = ' <span class="hold-tag">start</span>'
        elif p.is_questionable:
            flag = f' <span class="opp">{_e(short_status(p.status))}</span>'
        vegas = ""
        if has_vegas:
            vegas = (f"<td>{p.vegas_points:.1f}</td>" if p.vegas_points is not None
                     else '<td class="opp">--</td>')
        lo, hi = opt.ranges.get(p.player_id, (None, None))
        spread = (f"{lo:.0f}&ndash;{hi:.0f}{range_bar(lo, hi)}" if lo is not None
                  else f"&plusmn;{(p.projection_sd or 0):.0f}")
        spread += _ceiling(opt, p)
        if p.actual_points is not None:
            spread = "scored"
        rows.append(
            f"<tr><td>{_e(slot)}</td><td class='unit'><span class='slot'>{_e(slot)}</span>{face(p)}{_e(p.name)}{flag}</td>"
            f"<td>{pos_chip(p.position)}</td><td>{_e(p.team or '--')}</td>"
            f"<td>{_proj_cell(p)}</td>{vegas}"
            f"<td>{spread}</td></tr>"
        )
    vegas_head = "<th>Vegas</th>" if has_vegas else ""
    lineup = [
        "" if _playoff_bye(snapshot) else injury_actions.card(snapshot, opt),
        '<p class="sub">Playoff bye. No lineup needed this week.</p>' if _playoff_bye(snapshot) else
        f'<p class="sub">vs {_e(report.opponent_name or "?")}: P(win) <b>{_pct(report.win_probability)}</b>'
        f"{_e(gain)}</p>",
        _head_to_head(report),
        "<h3>Recommended lineup</h3>"
        '<div class="scroll"><table class="lineup-table"><thead><tr><th>Slot</th><th class="unit">Player</th>'
        f"<th>Pos</th><th>Tm</th><th>Proj</th>{vegas_head}<th>Range</th></tr></thead>"
        f"<tbody>{''.join(rows)}</tbody></table></div>",
    ]
    lineup.append(_flex_note(opt))
    if opt.changes:
        items = []
        for slot, benched, started in opt.changes:
            if benched is not None:
                items.append(f"<li><strong>{_e(slot)}</strong>: start {_e(started.name)} over {_e(benched.name)}</li>")
            else:
                items.append(f"<li><strong>{_e(slot)}</strong>: start {_e(started.name)}</li>")
        lineup.append(f'<p class="sub">Changes from your set lineup:</p><ul class="sub">{"".join(items)}</ul>')
    else:
        lineup.append('<p class="sub">Your set lineup is already the recommended one.</p>')
    lineup.append(_bench(snapshot, opt, has_vegas))
    if not _playoff_bye(snapshot):
        lineup.append(_fallback_card(opt))
    lineup.append(
        '<p class="sub">Range is the middle 70% of simulated outcomes (15th to 85th '
        "percentile), with teammates and opponents correlated as they are on the field.</p>")
    lineup.append(_compare_lineups(opt))
    if not getattr(report, "light", False):          # another team's lighter view: no lineup lab
        lineup.append(_editor(snapshot, opt, key, first=first))
    if opt.reasons:
        items = "".join(f"<li>{_e(r)}</li>" for r in opt.reasons)
        lineup.append(f'<p class="sub">Not simply the highest projections, because:</p><ul class="sub">{items}</ul>')
    return "".join(lineup)


_MODE_JS = """
(function(id){
  var root=document.getElementById(id); if(!root) return;
  var bs=root.querySelectorAll('.lu-toggle button'), ps=root.querySelectorAll('.lu-mode'), seg=root.querySelector('.seg');
  function show(m){
    seg.setAttribute('data-on',m);
    bs.forEach(function(b){b.setAttribute('aria-pressed',b.getAttribute('data-m')===m?'true':'false');});
    ps.forEach(function(p){p.hidden=p.getAttribute('data-m')!==m;});
    try{localStorage.setItem(id,m);}catch(e){}
  }
  bs.forEach(function(b){b.addEventListener('click',function(){show(b.getAttribute('data-m'));});});
  var m=null; try{m=localStorage.getItem(id);}catch(e){}
  if(m==='ideal'||m==='set') show(m);
})
"""


def _lineup_modes(snapshot: LeagueSnapshot, report: MatchupReport, has_vegas: bool) -> str:
    """The lineup against the opponent as set, and -- behind a toggle --
    against the opponent's optimal lineup, each re-optimised in the refresh
    (P(win) depends on their whole distribution, so a page cannot redo it)."""
    import dataclasses

    plain = _lineup_core(snapshot, report, has_vegas)
    ideal = getattr(report, "optimisation_ideal", None)
    opt = report.optimisation
    if ideal is None or ideal.opponent is None or opt.opponent is None:
        return plain
    theirs = opt.opponent.player_ids
    if ideal.opponent.player_ids == theirs:
        return ('<p class="sub">Opponent: their set lineup is already their optimal one (most expected '
                "points among players whose games have not started, counting late swaps).</p>" + plain)
    alt = dataclasses.replace(report, optimisation=ideal)
    swaps = sorted(ideal.opponent.player_ids - theirs)
    by_id = {p.player_id: p for p in (snapshot.opponent.roster if snapshot.opponent else [])}
    ins = ", ".join(_e(by_id[i].name) for i in swaps if i in by_id)
    note = (f'<p class="sub">Against {_e(report.opponent_name or "their")}\'s optimal lineup: '
            f"{ideal.opponent.expected:.1f} projected, against {opt.opponent.expected:.1f} as set"
            + (f" (starting {ins})" if ins else "") + ". Your lineup is re-optimised for it.</p>")
    uid = f"lm-{_e(snapshot.profile)}"
    return (
        f'<div id="{uid}"><div class="lu-toggle"><span class="opp">Opponent\'s lineup</span>'
        '<div class="seg" data-on="set"><span class="seg-thumb" aria-hidden="true"></span>'
        '<button type="button" data-m="set" aria-pressed="true">As set</button>'
        '<button type="button" data-m="ideal" aria-pressed="false">Optimal</button></div></div>'
        f'<div class="lu-mode" data-m="set">{plain}</div>'
        f'<div class="lu-mode" data-m="ideal" hidden>{note}{_lineup_core(snapshot, alt, has_vegas, "-ideal", first=opt)}</div>'
        f"<script>{_MODE_JS}('{uid}');</script></div>"
    )


def _pickup_pointer(report: MatchupReport, uid: str) -> str:
    """One line on the lineup tab: can a free agent raise this week's P(win)?"""
    if report.optimisation.opponent is None:
        return ""
    link = tab_link(uid, "streams", "Streamers")
    clear = [o for o in report.pickups if o.clear]
    if clear:
        o = clear[0]
        more = f" ({len(clear)} clearly help)" if len(clear) > 1 else ""
        return (f'<p class="sub">Free agent pickup: <b>{_e(o.player.name)}</b> raises P(win) '
                f"{o.gain * 100:+.1f}{more} &middot; {link}</p>")
    near = list(report.pickups) + list(getattr(report, "pickup_near", None) or [])
    best = (f" (closest: {_e(near[0].player.name)}, {near[0].gain * 100:+.1f}"
            + (", within the noise" if near[0].gain > 0 else "") + ")") if near else ""
    return f'<p class="sub">No free agent clearly raises P(win) this week{best} &middot; {link}</p>'


def _move_cards(report: MatchupReport, moves: list[Move], title: str) -> str:
    if not moves:
        return f'<h3>{_e(title)}</h3><p class="sub">Nothing on the wire clears the bar this week.</p>'
    cards = []
    for m in moves[:6]:
        drop = f" &middot; drop {_e(m.drop.name)}" if m.drop else ""
        note = _stream_note(report, m.add)
        if note:
            m.reason = f"{m.reason}; {note}"
        cards.append(
            '<div class="card"><div class="row">'
            f'<div class="rank">{_e(m.tag[:1].upper())}</div>'
            f'<div>{face(m.add)}<span class="name">{_e(m.add.name)}</span>{trend(m.add)} '
            f'<span class="opp">{pos_chip(m.add.position)} {_e(m.add.team or "")}{drop}</span></div>'
            f'<div class="pts">+{m.score:.1f}</div></div>'
            f'<div class="why">{_e(m.reason)}</div></div>'
        )
    return f"<h3>{_e(title)}</h3>" + "".join(cards)


def _roster(report: MatchupReport, uid: str) -> str:
    """Every player you have, valued for the rest of the season."""
    from .roster_view import cheapest

    vals = getattr(report, "roster_values", None)
    if not vals:
        return ""
    rows = []
    for r in vals:
        p = r.player
        tags = [f"{pos_chip(p.position)} {_e(p.team or '')}"]
        if r.starting:
            tags.append('<span class="hold-tag">starts</span>')
        if p.in_ir_slot:
            tags.append("IR slot")
        if p.status:
            tags.append(_e(short_status(p.status)))
        title = f"{r.title * 100:+.1f}"
        if abs(r.title) < 2 * r.noise:
            title = f'<span class="opp">{title}</span>'
        market, why = "--", []
        if r.market is not None and r.ros is not None:
            gap = r.market - r.ros
            cls = "pos" if gap >= 1.0 else "neg" if gap <= -1.0 else ""
            market = f'<span class="{cls}">{r.market:.1f}</span>'
            if gap >= 1.0:
                why.append(f"the market sees {r.market:.1f} a game to our {r.ros:.1f}: worth more traded than held")
            elif gap <= -1.0:
                why.append(f"we see {r.ros:.1f} a game to the market's {r.market:.1f}: worth more to you than in a trade")
        why.extend(p.signals[:2])
        cls = " class='has-note'" if why else ""
        rows.append(
            f"<tr{cls}><td class='unit'>{face(p)}<b>{_e(p.name)}</b>"
            f"<div class='tags'>{' &middot; '.join(tags)}</div></td>"
            f"<td>{(r.ros or 0):.1f}{trend(p)}</td><td>{r.per_week:.1f}<div class='tags'>{r.low:.0f}&ndash;{r.high:.0f}{range_bar(r.low, r.high)}</div></td>"
            f"<td>{title}</td><td>{market}</td></tr>"
            + (f"<tr class='note'><td colspan='5'>{_e('; '.join(why))}</td></tr>" if why else ""))
    roster = report.snapshot.my_team.roster if getattr(report, "snapshot", None) else [r.player for r in vals]
    cut = cheapest(vals, roster, 3)
    cut_line = ""
    if cut:
        cut_line = (f'<p class="sub">Cheapest to let go: {_cut_names(cut, bold=True)}. Waiver drops are tried '
                    f"in this order; see {tab_link(uid, 'waivers', 'Waivers')} and "
                    f"{tab_link(uid, 'trades', 'Trades')}.</p>")
    return (
        "<h3>Your roster, rest of season</h3>"
        '<div class="scroll"><table class="roster-table"><thead><tr><th class="unit">Player</th><th>RoS/g</th>'
        "<th>Pts/wk</th><th>Title</th><th>Mkt</th></tr></thead>"
        f"<tbody>{''.join(rows)}</tbody></table></div>{cut_line}"
        '<p class="sub">Tap a player\'s name for his game log. <b>RoS/g</b>: points a game when he plays, with its move since last week '
        "(green up, red down, yellow flat; deeper is bigger: under 0.3, 0.3&ndash;1, 1&ndash;2, over 2). <b>Pts/wk</b>: simulated points a "
        "remaining week, after injuries, byes, lost jobs and the next man up, with its 10th&ndash;90th "
        "percentile beneath. <b>Title</b>: points of your title odds lost without him, his spot filled "
        "from the wire, on the same seasons the hub prices every move on (grey: inside the noise). "
        "<b>Mkt</b>: what other managers see him worth a game; green above ours (sell), red below "
        "(hold).</p>"
    )


def _cut_names(cut, bold: bool = False) -> str:
    """Drop candidates with their title worth; one the market values above
    us is a trade chip, and says so rather than being dropped for nothing."""
    out = []
    for r in cut:
        name = f"<b>{_e(r.player.name)}</b>" if bold else _e(r.player.name)
        note = f"{r.title * 100:+.1f}"
        if r.market is not None and r.ros is not None and r.market - r.ros >= 1.0:
            note += f"; trade, don't drop: the market sees {r.market:.1f} a game"
        out.append(f"{name} ({note})")
    return ", ".join(out)


def _start_scorecard(card: dict | None) -> str:
    """Show the predeclared close matchup first. Empty evidence has no winning side."""
    if not card:
        return ""
    from .start_benchmark import FINAL

    def total(key):
        return sum(r[key] for r in card["coverage"])

    def pct(value):
        return "—" if value is None else f"{value:.1%}"

    def row(label, r):
        return (f'<tr><td class="unit">{_e(label)}</td><td>{r["pairs"]:,}</td>'
                f'<td>{pct(r["crowd_accuracy"])}</td><td>{pct(r["source_accuracy"])}</td>'
                f'<td>{r["points_gain"]:+.2f}</td><td>{r["disagreements"]:,}</td></tr>')

    def table(title, rows):
        return (f'<div class="scroll"><table><thead><tr><th class="unit">{title}</th>'
                '<th>Pairs</th><th>Crowd</th><th>Ours</th><th>Pts / pair</th>'
                f'<th>Disagreements</th></tr></thead><tbody>{rows}</tbody></table></div>')

    summary = {r["within_points"]: r for r in card["summary"] if r["source"] == FINAL}
    close = summary.get(2)
    if close:
        weeks = close["weeks"]
        lead = (f'<b>Within 2 projected points</b> · {close["pairs"]:,} pairs over {weeks} '
                f'week{"s" if weeks != 1 else ""}. Following the crowd averaged '
                f'<b>{close["points_gain"]:+.2f} points</b> per choice versus our projections.')
    else:
        lead = "Waiting for the first graded pair within 2 projected points."
    body = (
        '<h3>Crowd vs. projections</h3>'
        '<p class="sub">For players at the same position with the same kickoff, '
        'would starting the more popular player have earned more points?</p>'
        f'<p>{lead}</p>'
        f'<p class="sub">{card["season"]} · {total("started"):,} of {total("eligible"):,} player-weeks '
        f'had a start percentage. {total("with_final"):,} also had a projection. '
        f'{total("graded"):,} graded · {total("pending"):,} pending · {total("unresolved"):,} unresolved.</p>'
    )
    if summary:
        rows = "".join(row("All" if k == "all" else f"Within {k}", summary[k])
                       for k in (2, 1, 3, 5, "all") if k in summary)
        body += table("Projected gap", rows)
        if card["positions"]:
            body += ('<details><summary>Within 2 points by position</summary>'
                     + table("Position", "".join(row(r["position"], r) for r in card["positions"]))
                     + '</details>')
        body += ('<p class="sub">Accuracy excludes ties in actual points. Tied predictions get half credit. '
                 'Positive points favor the crowd. Disagreements count opposite picks. '
                 'Players repeat across pairs and the ranges overlap. Treat early results cautiously.</p>')
    return body


def _scorecard(report: MatchupReport) -> str:
    """Every source graded on the same players, on what actually happened."""
    card = getattr(report, "scorecard", None)
    if card is None or not card.grades:
        return ""
    from .scorecard import SCOPES

    def table(scope: str, title: str) -> str:
        rows = []
        for g in [g for g in card.grades if getattr(g, "scope", "played") == scope]:
            pairs = f"{g.pairs:.1%}" if g.pairs is not None else "--"
            ours_p = f"{g.ours_pairs:.1%}" if g.ours_pairs is not None else "--"
            miss = f"{g.miss:.2f}" if g.miss is not None else "--"
            rows.append(f"<tr><td class='unit'>{_e(g.source)}</td><td>{g.players}</td><td>{pairs}</td>"
                        f"<td>{ours_p}</td><td>{miss}</td><td>{g.ours_miss:.2f}</td></tr>")
        if not rows:
            return ""
        return (f"<h4>{_e(title)}</h4>" if scope != "played" else "") + (
            '<div class="scroll"><table><thead><tr><th class="unit">Source</th><th>Players</th>'
            "<th>Start/sit</th><th>Ours</th><th>Miss</th><th>Ours</th></tr></thead>"
            f"<tbody>{''.join(rows)}</tbody></table></div>")

    tables = "".join(table(scope, title) for scope, title in SCOPES)
    inactive = getattr(card, "inactive", 0)
    weeks = max(g.weeks for g in card.grades)
    ros = ""
    if card.ros:
        last = card.ros[-1]
        avg_o = sum(r["ours"] for r in card.ros) / len(card.ros)
        avg_c = sum(r["consensus"] for r in card.ros) / len(card.ros)
        ros = (f'<p class="sub"><b>Rest of season</b>, against the FantasyPros consensus: how well each '
               f"week's season values ordered players by the points a game they scored since (rank "
               f"correlation within position, {len(card.ros)} logged weeks, latest week {last['week']} with "
               f"{last['weeks_since']} weeks since): ours {avg_o:.2f}, consensus {avg_c:.2f}.</p>")
    else:
        ros = ('<p class="sub"><b>Rest of season</b> against the FantasyPros consensus: graded once '
               "three weeks have been played after a logged week.</p>")
    sw = getattr(card, "season_weight", None)
    if sw:
        basis = (f"measured on {sw['games']} graded player-games" if sw.get("measured") else
                 f"a starting guess until enough games are graded ({sw['games']} so far)")
        ros += (f'<p class="sub"><b>Season values</b> move {sw["weight"]:.0%} of the way toward the FantasyPros '
                f"consensus's order of players, {basis}: the more it proves right where it disagrees with "
                "our model, the more say it gets.</p>")
    return (
        f'<p class="sub">{weeks} week{"s" if weeks != 1 else ""} graded so far, on players who played. '
        "<b>Start/sit</b>: of any two players at the same position, did it rank the one who scored more "
        "higher. <b>Miss</b>: average points off. Each source is graded on the players it covered, with our "
        "final number on the same players beside it.</p>"
        f"{tables}"
        + (f'<p class="sub">The second and third tables count the {inactive} projected players who had no '
           "box score in a finished week as zero: a projection for someone who did not play is a miss too, "
           "and the third is only the players likely to be started (the top of each position by our final "
           "number). Every grade here is of the number published before kickoff, this season only.</p>"
           if inactive else "")
        + ros
        + '<p class="sub">Early weeks are noisy: a point or two of start/sit is within chance until '
        "several weeks are in.</p>"
        + ('<p class="sub">Consensus rankings and projections: data from '
           '<a href="https://www.fantasypros.com">FantasyPros</a>, used for analysis only.</p>'
           if any(g.source.startswith("FantasyPros") for g in card.grades) or card.ros or sw else ""))


_HUB_SHOWN = 8


def _playoff_bye(snapshot: LeagueSnapshot) -> bool:
    return snapshot.my_team.team_id in getattr(snapshot, "_playoff_byes", set())


def kpi_tiles(snapshot: LeagueSnapshot, report: MatchupReport) -> str:
    """The four numbers that matter, above the tabs: this week's P(win), the
    title and playoff odds, and the record. Each opens the tab that explains
    it."""
    uid = _e(snapshot.profile)
    me = snapshot.my_team
    o = getattr(report, "season", None)
    m = o.mine if o is not None else None
    st = getattr(report, "stakes", None)

    def tile(value: str, label: str, tab: str, share: float | None = None, sub: str = "", win: bool = False) -> str:
        bar = (f'<span class="kbar"><i style="width:{min(max(share, 0.0), 1.0) * 100:.0f}%"></i></span>'
               if share is not None else "")
        mark = ' data-win="1" title="Tap for the score distributions"' if win else ""
        return (f'<label class="kpi" for="sec-{uid}-{tab}"{mark}><b>{value}</b><span>{_e(label)}</span>'
                f'{f"<small>{_e(sub)}</small>" if sub else ""}{bar}</label>')

    tiles = []
    if _playoff_bye(snapshot):
        tiles.append(tile("Bye", "Playoff bye", "season", sub="No matchup this week"))
    elif report.win_probability is not None:
        tiles.append(tile(_pct(report.win_probability), "Win this week", "lineup", report.win_probability,
                          f"vs {report.opponent_name}" if report.opponent_name else "", win=True))
    if m is not None:
        from .season import wilson

        lo, hi = wilson(float(o.p_title[m]), o.n_sims)
        tiles.append(tile(f"{o.p_title[m]:.1%}", "Win the title", "season", o.p_title[m],
                          f"95%: {lo:.1%}\u2013{hi:.1%}"))
        lo, hi = wilson(float(o.p_playoffs[m]), o.n_sims)
        tiles.append(tile(f"{o.p_playoffs[m]:.0%}", "Make the playoffs", "season", o.p_playoffs[m],
                          f"95%: {lo:.0%}\u2013{hi:.0%}"))
    record = f"{me.wins}&ndash;{me.losses}" + (f"&ndash;{me.ties}" if getattr(me, "ties", 0) else "")
    pace = (f"on pace for {st.exp_wins:.1f} wins" if st is not None
            else f"{o.exp_wins[m]:.1f} expected wins" if m is not None else "")
    tiles.append(tile(record, "Record", "season" if m is not None else "hub", None, pace))
    return f'<div class="kpis">{"".join(tiles)}</div>'


def _hub(report: MatchupReport, uid: str, cfg: Config | None = None) -> str:
    """Every move you can make -- lineup, streams, waivers, blocks, plans,
    trades -- ranked by what it does to your title odds."""
    from .hub import actions, week_title_value

    o = report.season
    if o is None or o.mine is None:
        return ""
    m = o.mine
    st = report.stakes
    post = getattr(st, "playoff", None)
    value = week_title_value(report) if post else None
    if post:
        stage = "Semifinal" if post.rounds_left == 2 else "Playoff game"
        statuses = {"bye": "Playoff bye · Plan for the next round",
                    "eliminated": "Out of title contention",
                    "champion": "League champion",
                    "advanced": "Advanced to the next round",
                    "multiweek": "Multiweek round · Weekly win odds alone cannot price advancement"}
        if value is None:
            context = statuses.get(post.status, "Waiting for a verified playoff matchup")
        elif post.rounds_left == 1:
            context = "Championship final · Winning this game wins the title"
        else:
            context = f"{stage} · Win this game and your estimated title chance is {value:.1%}"
    else:
        need = st.wins_needed(0.5) if st is not None else None
        pace = (f" &middot; about {need} wins get you in; on pace for {st.exp_wins:.1f}"
                if need is not None else "")
        context = f"{o.p_playoffs[m]:.0%} to make the playoffs{pace}"
    meta = "Points of title probability" if post else "every move, ranked by what it adds"
    head = (
        '<div class="card hub"><div class="row"><div class="rank">&#127942;</div>'
        '<div><span class="name">Championship hub</span> '
        f'<span class="opp">{context}</span></div>'
        f'<div class="pts">{o.p_title[m]:.1%}</div></div>'
        f'<div class="meta"><span>P(title)</span><span>{meta}</span></div></div>'
    )
    if post and post.status in ("champion", "eliminated"):
        return head
    acts = actions(report, cfg)
    if not acts and post and value is None:
        return head
    if not acts:
        return head + '<p class="sub">Nothing on offer raises your title odds right now.</p>'

    def row(i, a):
        link = tab_link(uid, _TAB_OF.get(a.section, a.section))
        gain = "&lt;0.1" if 0 < a.gain < 0.0005 else f"{a.gain * 100:+.1f}"
        return (f'<tr><td>{i}</td><td class="unit"><span class="kind kind-{a.kind.lower()}">{a.kind}</span> '
                f"<b>{_e(a.headline)}</b><div class='why'>{_e(a.detail)}; {_e(a.note)} &middot; {link}</div></td>"
                f'<td class="{"pos" if a.firm else ""}"><span class="delta{"" if a.firm else " soft"}">'
                f"{gain}</span>"
                + (f'<div class="po" title="what it adds times the chance he says yes">expected: '
                   f"{a.if_yes * 100:+.1f} &times; {a.accept:.0%}</div>"
                   if getattr(a, "if_yes", None) is not None else "")
                + (f'<div class="po" title="change in your chance to make the playoffs">'
                   f"playoffs {a.playoffs * 100:+.1f}</div>" if not post and a.playoffs is not None else "")
                + "</td></tr>")

    rows = "".join(row(i + 1, a) for i, a in enumerate(acts[:_HUB_SHOWN]))
    more = ""
    if len(acts) > _HUB_SHOWN:
        extra = "".join(row(i + 1, a) for i, a in enumerate(acts) if i >= _HUB_SHOWN)
        more = (f"<details><summary>{len(acts) - _HUB_SHOWN} more</summary><div class='scroll'>"
                f"<table class='hub-table'><tbody>{extra}</tbody></table></div></details>")
    explanation = (
        "Gains are percentage points of title probability. Lineup and stream estimates use this week's "
        "win improvement times your title chance after advancing. Streams assume you can start the player "
        "and exclude any drop or waiver cost. Compare moves separately and refresh after each change."
        if post else
        "Each gain is in percentage points of title probability. Playoff gains appear underneath. "
        "Make one move and refresh. Lineup and stream gains use the value of winning this week. "
        "Trades are weighted by the chance of acceptance.")
    return (head + "<div class='scroll'><table class='hub-table'><thead><tr><th>#</th>"
            "<th class='unit'>Move</th><th>+Title</th></tr></thead>"
            f"<tbody>{rows}</tbody></table></div>{more}"
            f'<p class="sub">{explanation}</p>'
            + ('<p class="sub">Consensus notes are analysis based on data from '
               '<a href="https://www.fantasypros.com">FantasyPros</a>.</p>'
               if any("FantasyPros" in a.detail for a in acts) else ""))


_VERDICT = {"claim": ("Claim now", "hold-tag"), "lean": ("Toss-up: no clear edge", "opp"),
            "wait": ("Worth adding, but wait", "opp")}


def _final_week(report: MatchupReport) -> str:
    """The last week's own part of the Waivers tab: backups who may start,
    cover for your questionable starters, and who can go."""
    got = getattr(report, "final_week", None)
    if got is None:
        return ""
    names = lambda ps: " and ".join(p.name for p in ps)      # noqa: E731
    out = ["<h2>Last week: only this week counts</h2>"
           '<p class="sub">Your best lineup as it stands wins this week '
           f"<b>{report.win_probability:.1%}</b> of the time. Gains below are points of P(win) this week.</p>"]
    if got.covers:
        items = "".join(
            f"<li><b>{_e(c.starter.name)}</b> ({c.starter.play_probability:.0%} to play): your win odds count on adding "
            f"<b>{_e(c.player.name)}</b> ({_e(c.player.position)} {_e(c.player.team or '')}, {c.player.week_value:.1f}) if he "
            f"is ruled out. Add him now for {_e(c.drop.name)} and P(win) is {c.now:.1%}; wait, and it is {c.gone:.1%} if "
            "he is gone by then and you add nobody else.</li>" for c in got.covers)
        out.append(f'<h3>Cover to add now</h3><ul class="sub">{items}</ul>')
    out.append("<h3>Backups who may start</h3>"
               '<p class="sub">The next man up behind a questionable starter, played both ways: with the starter out he is on '
               "your roster at his full number and your lineup is chosen again; with the starter in you are only short the "
               "player dropped. <b>If out</b> is what he adds when it happens; <b>Worth</b> is that times the chance of it, "
               "less the cost of the drop.</p>")
    if got.backups:
        rows = []
        for b in got.backups:
            p, sits = b.player, 1.0 - b.lead.play_probability
            why = [f"start him over {names(b.over)}" if b.over else "start him in the open spot"]
            if b.decide_by is not None:
                why.append(f"only if {b.lead.name} is ruled out before {_when(b.decide_by)}: his inactives come out after "
                           "a player you would bench has kicked off")
            why.append("already yours: keep him" if b.mine else f"drop {b.drop.name}" if b.drop else "you have an open spot")
            if not b.mine and p.on_waivers:
                why.append("on waivers: the claim has to clear first")
            worth = f"{b.value * 100:+.1f}" + ("" if b.clear else "*")
            rows.append(f"<tr><td class='unit'>{face(p)}{pos_chip(p.position)} <b>{_e(p.name)}</b> {_e(p.team or '')}"
                        f"<div class='why'>behind {_e(b.lead.name)}, {sits:.0%} to sit; {_e('; '.join(why))}</div></td>"
                        f"<td>{p.week_value:.1f}</td><td>{p.if_lead_out:.1f}</td>"
                        f"<td>{b.if_out * 100:+.1f}</td><td>{worth}</td></tr>")
        out.append('<div class="scroll"><table><thead><tr><th class="unit">Player</th><th>Proj</th><th>If starter out</th>'
                   f"<th>If out</th><th>Worth</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div>"
                   '<p class="sub">* within the simulation\'s noise.</p>')
    else:
        out.append('<p class="sub">None would start for you, even with the man ahead of him out.</p>')
    if got.spares:
        rows = "".join(
            f"<tr><td class='unit'>{face(s.player)}{pos_chip(s.player.position)} {_e(s.player.name)} {_e(s.player.team or '')}</td>"
            f"<td>{s.player.week_value:.1f}</td><td>{_kick_et(s.player) or '--'}</td>"
            f"<td>{'nothing' if s.cost <= 2 * s.noise else f'{-s.cost * 100:.1f}'}</td>"
            f"<td>{f'{-s.rival * 100:.1f}' if s.rival >= 0.0005 else 'no'}</td></tr>" for s in got.spares)
        out.append("<h3>Who can go</h3>"
                   '<p class="sub">Each bench player taken off your roster on his own, cheapest first; equal ones in the order the wire '
                   f"could replace them. The last column is the part {_e(report.opponent_name or 'your opponent')} gains "
                   "by picking him up in time to play him, already in the cost.</p>"
                   '<div class="scroll"><table><thead><tr><th class="unit">Player</th><th>Proj</th><th>Plays</th>'
                   f"<th>Costs you</th><th>Helps opponent</th></tr></thead><tbody>{rows}</tbody></table></div>")
    return "".join(out)


def _when(t) -> str:
    from zoneinfo import ZoneInfo

    return t.astimezone(ZoneInfo("America/New_York")).strftime("%a %-I:%M %p ET")


def _title_moves(report: MatchupReport) -> str:
    """Pickups valued by what they do to your title odds."""
    moves = sorted(report.title_moves or [], key=lambda m: m.watch)      # real moves first, watch-only after
    final = is_final(report.snapshot) if getattr(report, "snapshot", None) is not None else False
    head = ("<h3>Waiver moves, by title odds</h3>"
            '<p class="sub">Each pickup is priced in P(win the title) on the same simulated games, for this week '
            "alone: it is the last one, so season value counts for nothing. What a dropped player could do for "
            "your opponent is counted. Each move is priced on its own; make one, then refresh.</p>" if final else
            "<h3>Waiver moves, by title odds</h3>"
            '<p class="sub">Each pickup is priced in P(win the title) on the same simulated seasons: '
            "claiming now, against waiting and claiming only if he breaks out (you win that claim when "
            "your priority beats the other managers who also want him), less what your waiver priority "
            "is worth on future claims. Passing is not free: if he breaks out, a rival claims him, and "
            "what that does to your title odds is counted. Each move is priced on its own; make one, then refresh. "
            "How many rivals chase a breakout is measured on 2,000 real leagues: about one claim for a back or "
            "receiver, fewer for a tight end, almost none for a quarterback. Injured free agents are "
            "priced as IR stashes: no roster spot until he is back, with the chance he never is.</p>")
    if not moves:
        return head + '<p class="sub">No free agent raises your title odds enough to be worth a move.</p>'
    cards = []
    for m in moves:
        label, css = _VERDICT[m.verdict]
        if m.verdict == "claim" and m.add.on_waivers is False:
            label = "Add now"                   # a free agent: no claim to put in
        if m.watch:
            label, css = "Watch: not worth a move yet", "opp"
        if m.watch and not any(not x.watch for x in moves) and not cards:
            cards.append('<p class="sub"><b>No pickup raises your title odds this week.</b> '
                         "Worth keeping an eye on:</p>")
        cards.append(
            '<div class="card"><div class="row">'
            f'<div class="rank{" opp" if m.watch else ""}">{"&#10003;" if m.verdict == "claim" else "&middot;"}</div>'
            f'<div>{face(m.add)}<span class="name">{_e(m.add.name)}</span>{trend(m.add)} '
            f'<span class="opp">{pos_chip(m.add.position)} {_e(m.add.team or "")} &middot; '
            f'{_e(move_text(m))}</span></div>'
            f'<div class="pts">{m.gain_now * 100:+.1f}</div></div>'
            f'<div class="meta"><span class="{css}">{label}</span>'
            f"<span>title {m.p_base:.1%} &rarr; {m.p_now:.1%}"
            + (f" &plusmn;{2 * m.noise * 100:.1f}" if getattr(m, "noise", 0) else "") + "</span>"
            + (f"<span>playoffs {m.po_base:.0%} &rarr; {m.po_now:.0%}</span>" if getattr(m, "po_base", 0) else "")
            + _costs_this_week(m, report) + "</div>"
            f'<div class="why">{_e("; ".join([*m.reasons, *_this_week(m, report)]))}</div></div>')
    return head + "".join(cards) + _passed(report)


def _costs_this_week(m, report: MatchupReport) -> str:
    """A waiver move that gives up one of this week's starters says so beside
    its title odds; "" for any other."""
    got = getattr(m, "week", None)
    if got is None or m.drop is None or got.gain >= 0 or m.drop.player_id not in report.optimisation.best_win.player_ids:
        return ""
    return f"<span>this week P(win) {got.gain * 100:+.1f}</span>"


def _this_week(m, report: MatchupReport) -> list[str]:
    """What a waiver move does to this week's lineup, made in its simulation."""
    got = getattr(m, "week", None)
    if got is None:
        return []
    if _costs_this_week(m, report):
        return [f"this week it costs you: {m.drop.name} is in your best lineup, and losing that start moves P(win) "
                f"{got.gain * 100:+.1f} (counted in the title odds)"]
    if not got.starts:
        return ["this week he would sit on your bench"
                + (f", as cover for {got.cover.name}" if got.cover is not None else "")]
    if not got.holds:
        return ["this week he is a toss-up to start for you"]
    was = report.optimisation.best_win.player_ids
    now = got.lineup.player_ids
    out = [p.name for _s, p in report.optimisation.best_win.flat() if p.player_id not in now]
    over = f" over {' and '.join(out)}" if out and m.add.player_id not in was else ""
    return [f"this week he starts for you{over}: P(win) {got.gain * 100:+.1f}"]


def _final_nothing(pickups) -> str:
    """The last week with no move in title odds (you may be out of the title
    race): a pickup that still helps win this week is named, not denied."""
    clear = [o for o in pickups or [] if o.clear]
    if clear:
        o = clear[0]
        return (f'<p class="sub"><b>For this week\'s game:</b> {_e(o.player.name)} raises P(win) {o.gain * 100:+.1f} '
                "(Streamers tab has the drop). No pickup changes your title odds.</p>")
    return ('<p class="sub"><b>Nothing to claim:</b> no free agent would start for you as things stand. '
            "The backups above are worth adding only for what they would do if a starter sits.</p>")


def _tonight(report: MatchupReport) -> str:
    """Waivers tonight, in one place: what to put in, in what order, and what
    it costs -- the moves worth making, nothing else. Claims already entered
    are not readable from either platform's feed, so the card is for checking
    them against."""
    snap = report.snapshot
    me = snap.my_team
    moves = [m for m in (report.title_moves or []) if m.verdict == "claim" and not m.watch]
    plans = [p for p in (report.plans or []) if p.verdict == "plan"]
    n = len(snap.teams)
    rank = getattr(me, "waiver_rank", None)
    order = f"your waiver priority is {rank} of {n}" if rank else "your waiver priority is not known"
    rolling = (snap.rules or {}).get("waiver_order") == "rolling" or snap.platform == "espn"
    spend = (" A claim that succeeds sends you to the back of the list, so the claims below are in order of "
             "what they are worth: the first that lands uses your priority." if rolling else "")
    head = f'<h3>Waivers tonight</h3><p class="sub">{order.capitalize()}.{spend}</p>'
    if plans:
        best = max(plans, key=lambda p: p.gain)
        items = "".join(
            f"<li><b>{'Add' if a.on_waivers is False else 'Claim'} {_e(a.name)}</b> ({_e(a.position)} {_e(a.team or '')})"
            + f" &middot; Drop <b>{_e(paired_drop(best, d))}</b>"
            + (f" &middot; {best.claim_odds[a.player_id][0]:.0%} chance another manager claims him"
               if a.on_waivers is not False and a.player_id in best.claim_odds else "") + "</li>"
            for a, d in best.moves)
        return (head + f'<p class="sub"><b>Make the plan</b> ({best.gain * 100:+.1f} points of title odds), in this order:</p>'
                f'<ol class="steps">{items}</ol>' + _plan_note(best)
                + _claims_note())
    if not moves and is_final(snap):
        return head + _final_nothing(report.pickups)
    if not moves:
        return (head + '<p class="sub"><b>Nothing to claim tonight:</b> no pickup raises your title odds enough to be '
                "worth a move. Anything you have already entered is a claim the numbers below do not back.</p>")
    moves = sorted(moves, key=lambda m: -m.gain_now)
    items = ""
    for m in moves:
        free = m.add.on_waivers is False
        odds = "" if free else (f" &middot; a rival lands him {m.rival_share:.0%} of the time if you pass"
                                if m.rival_share else "")
        items += (f"<li><b>{'Add' if free else 'Claim'} {_e(m.add.name)}</b> ({_e(m.add.position)} {_e(m.add.team or '')}), "
                  f"{_e(move_text(m))} &middot; title {m.p_base:.1%} &rarr; {m.p_now:.1%} "
                  f"({m.gain_now * 100:+.1f}){' &middot; no claim: he is yours at once' if free else ''}{odds}</li>")
    return head + f'<p class="sub"><b>Put in, in this order:</b></p><ol class="steps">{items}</ol>' + _claims_note()


def _claims_note() -> str:
    return ('<p class="sub">Check these against the claims you have entered: neither platform shows them to this page, '
            "so a claim not listed here is one these numbers do not back.</p>")


def _passed(report: MatchupReport) -> str:
    """The upside plays that were priced and fell short: the names on every
    waiver list, with what each is worth to this roster."""
    passed = getattr(report, "passed", None) or []
    if not passed:
        return ""
    shown = {m.add.player_id for m in (report.title_moves or [])}
    bits = [f"{p.name} ({p.position}, {why}): {gain * 100:+.1f}" for p, gain, why in passed
            if p.player_id not in shown][:8]
    if not bits:
        return ""
    return ('<p class="sub"><b>Also priced, not in the top moves</b> -- upside plays checked on the same '
            f"seasons, with what each adds to your title odds: {_e('; '.join(bits))}.</p>")


def _plan_note(plan) -> str:
    note = "Pair each drop with its pickup. If a claim fails, keep that player."
    if getattr(plan, "drop_options", None):
        note += (" Choose one drop per step. Each percentage gives title odds if all moves succeed "
                 "and you use the first drop listed for every other step.")
    return f'<p class="sub">{note}</p>'


def _plans(report: MatchupReport) -> str:
    """Two or three waiver moves made together, priced as one."""
    plans = report.plans
    if plans is None:
        return ""
    head = ("<h3>Waiver plans: several moves together</h3>"
            '<p class="sub">Moves interact -- two backs chasing one lineup spot are worth less together, '
            "two dead roster spots turned into a starter and his handcuff can be worth more -- so every "
            "combination of two or three pickups and drops is screened, and the best priced in title odds "
            "against standing pat and against the best single move. <b>Make the plan</b> when it beats that "
            "single move by more than the simulation noise; a <b>close call</b> when by less.</p>")
    if not plans:
        return head + '<p class="sub">No plan beats the best single move; make that one and refresh.</p>'
    cards = []
    for plan in plans:
        label = ('<span class="hold-tag">make the plan</span>' if plan.verdict == "plan"
                 else '<span class="opp">close call</span>' if plan.verdict == "lean"
                 else '<span class="opp">no clear edge on a second run</span>')
        claims = "".join(
            f"<li><b>{'Add' if a.on_waivers is False else 'Claim'} {_e(a.name)}</b> "
            f"({_e(a.position)} {_e(a.team or '')}) &middot; Drop <b>{_e(paired_drop(plan, d))}</b>"
            + (f" &middot; {plan.claim_odds[a.player_id][0]:.0%} chance another manager claims him"
               if a.on_waivers is not False and a.player_id in plan.claim_odds else "") + "</li>"
            for a, d in plan.moves)
        steps = f'<ol class="steps">{claims}</ol>' + _plan_note(plan)
        cards.append(
            '<div class="card"><div class="row"><div class="rank">&#9776;</div>'
            f'<div><span class="name">{len(plan.moves)} moves</span> '
            f'<span class="opp">{_e(", ".join(a.name for a in plan.adds))}</span></div>'
            f'<div class="pts">{plan.gain * 100:+.1f}</div></div>'
            f'<div class="meta">{label}<span>title {plan.p_base:.1%} &rarr; {plan.p_plan:.1%}</span>'
            f"<span>best single move {plan.p_single:.1%}</span>"
            f"<span>&plusmn;{2 * plan.noise * 100:.1f} noise</span></div>"
            f'<div class="why">{steps}{_e("; ".join(plan.reasons))}.</div></div>')
    return head + "".join(cards)


def _names(players) -> str:
    return " + ".join(f"{_e(p.name)} ({_e(p.position)}){trend(p)}" for p in players)


def _trade_card(t) -> str:
    from .trades import acceptance_label

    win = '<span class="hold-tag">win-win</span>' if t.win_win else ""
    if getattr(t, "weak", False):
        win += '<span class="opp">toss-up: inside the simulation\'s noise</span>'
    band = f" &plusmn;{2 * t.noise * 100:.1f}" if getattr(t, "noise", 0) else ""
    return (
        '<div class="card"><div class="row"><div class="rank">&#8644;</div>'
        f'<div><span class="name">Get {_names(t.get)}</span> '
        f'<span class="opp">from {_e(t.partner.name)} &middot; give {_names(t.give)}'
        + (f" &middot; then add {_e(t.my_add.name)}" if getattr(t, "my_add", None) is not None else "")
        + '</span></div>'
        f'<div class="pts">{t.gain * 100:+.1f}</div></div>'
        f'<div class="meta">{win}<span>title {t.p_base:.1%} &rarr; {t.p_new:.1%}{band}</span>'
        + (f"<span>playoffs {t.po_base:.0%} &rarr; {t.po_new:.0%}</span>" if getattr(t, "po_base", 0) else "")
        + f"<span>yes: {acceptance_label(t.p_accept)} (~{t.p_accept:.0%})</span>"
        f"<span>his title {t.their_base:.1%} &rarr; {t.their_new:.1%}</span></div>"
        f'<div class="why"><b>For you:</b> {_e("; ".join(t.why_you))}.<br>'
        f'<b>For him:</b> {_e("; ".join(t.why_them))}.</div></div>')


_TRADE_TABS = (
    ("top", "Top trades", "By expected gain: the chance he says yes times the title odds you gain."),
    ("best", "Best for you", "By title odds gained, among offers with at least a 15% chance of a yes."),
    ("likely", "Most likely yes", "By the chance he says yes, among offers that clearly raise your title odds."),
    ("win_win", "Win/win", "Both teams' title odds rise on our season simulation: yours clearly, his too. "
                           "By expected gain."),
    ("by_team", "By team", "Pick a team: its best offers, by expected gain -- each team's most promising "
                           "deals are priced, not only the ones that made the league-wide lists."),
)


def _trades(report: MatchupReport) -> str:
    """Three views of the same trades: overall, best for you, most likely accepted."""
    board = report.trades
    when = deadline_text(report.snapshot)
    if board is None:
        return (f'<h3>Trades</h3><p class="sub"><b>{_e(when)}.</b> Only waiver moves can change your roster '
                "now.</p>") if when.startswith("Trading closed") else ""
    head = ("<h3>Trades</h3>"
            + (f'<p class="deadline"><b>{_e(when)}.</b> After that only waiver moves can change your '
               "roster.</p>" if when else "")
            + '<p class="sub">Every 1-for-1, 2-for-1 and 1-for-2 with every team, and 2-for-2 among each '
            "side's eight most valuable players; when a deal frees one of your roster spots, the free agent "
            "who adds most fills it and is priced in. <b>For you</b>: priced in "
            "title odds for both teams on the same simulated seasons as the waiver moves. <b>For him</b>: he "
            "cannot see this tool, so his side is judged the way the market values players -- the "
            "platform's projection, a player's name and last season, this season so far, injuries -- "
            "in the proportions measured from Yahoo's rostership, plus whether he gets the best player in "
            "the deal and how active he is. The yes-chance ranks offers; it is a rough estimate, not a "
            "measured rate. Each trade is priced on its own, as an alternative to the others. The numbers "
            "are from a second, larger simulation than the one that picked the trades, so the pick does not "
            "flatter them; &plusmn; is the range that simulation's own noise leaves (95%), and a trade inside "
            "it is marked toss-up.</p>")
    if not board:
        return head + '<p class="sub">No trade both raises your title odds and has a real chance of a yes.</p>'
    uid = _e(report.snapshot.profile)
    radios, labels, panes = [], [], []
    for i, (key, label, note) in enumerate(_TRADE_TABS):
        tid = f"trades-{uid}-{key}"
        radios.append(f'<input class="tab-radio t{i}" type="radio" name="trades-{uid}" id="{tid}"'
                      f'{" checked" if i == 0 else ""}>')
        labels.append(f'<label for="{tid}">{label}</label>')
        if key == "by_team":
            body = _trades_by_team(report)
        else:
            body = "".join(_trade_card(t) for t in getattr(board, key)) or \
                '<p class="sub">Nothing clears this bar.</p>'
        panes.append(f'<div class="tab-pane p{i}"><p class="sub">{note}</p>{body}</div>')
    return (head + '<div class="tabs">' + "".join(radios)
            + '<div class="tab-labels">' + "".join(labels) + "</div>" + "".join(panes) + "</div>")


_TEAMS_JS = """
(function(id){
  var root=document.getElementById(id); if(!root) return;
  var data=JSON.parse(root.querySelector('.al-data').textContent);
  var team=root.querySelector('.al-team'), mode=root.querySelector('.al-mode'), out=root.querySelector('.al-out');
  function esc(t){return String(t).replace(/[&<>"]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c];});}
  data.teams.forEach(function(t,i){
    var o=document.createElement('option'); o.value=i;
    o.textContent=t.name+(t.id===data.mine?' (you)':'')+' '+t.record+' vs '+t.opp; team.appendChild(o);
  });
  function show(){
    var t=data.teams[+team.value]; if(!t){out.innerHTML='';return;}
    var v=t.views[mode.value]||t.views.current||t.views.ideal; if(!v){out.innerHTML='';return;}
    var rows=v.lineup.map(function(r){
      return '<tr><td>'+esc(r.slot)+'</td><td class="unit">'+esc(r.name)+' <span class="opp">'+esc(r.pos)+' '+esc(r.team)+
        (r.status?' '+esc(r.status):'')+(r.locked?' &middot; locked':'')+'</span></td><td>'+r.proj.toFixed(1)+'</td></tr>';
    }).join('');
    var ch=v.changes.length?v.changes.map(function(c){return 'start '+esc(c.in)+(c.out?' over '+esc(c.out):'');}).join('; '):'no changes from the lineup set';
    var head='P(win) '+v.win.toFixed(1)+'%'+(v.current_win!==null?' (as set: '+v.current_win.toFixed(1)+'%)':'')+
      ' &middot; projected '+v.proj.toFixed(1)+(v.opp_proj!==null?' vs '+v.opp_proj.toFixed(1):'');
    out.innerHTML='<p class="sub">'+head+'</p><p class="sub">'+ch+'</p>'+
      '<div class="scroll"><table><thead><tr><th>Slot</th><th class="unit">Player</th><th>Proj</th></tr></thead><tbody>'+
      rows+'</tbody></table></div>';
  }
  team.addEventListener('change',show); mode.addEventListener('change',show); show();
})
"""


def _any_team_lineup(report: MatchupReport) -> str:
    """Pick any team (yours first) and see its best lineup against this
    week's opponent, as set or at its best (:mod:`streamer.roster.all_lineups`)."""
    data = getattr(report, "all_lineups", None)
    if not data or not data.get("teams"):
        return ""
    uid = f"al-{_e(report.snapshot.profile)}"
    payload = json.dumps(data, separators=(",", ":")).replace("</", "<\\/")
    return (
        f'<details class="card" id="{uid}"><summary><strong>Any team\'s best lineup</strong> '
        '<span class="opp">pick a team: the lineup that maximises its P(win) this week</span></summary>'
        '<p><select class="al-team"></select> <select class="al-mode">'
        '<option value="current">vs their opponent\'s current lineup</option>'
        '<option value="ideal">vs their opponent\'s ideal lineup</option></select></p>'
        '<p class="sub">Current: the lineup the opponent has set (their best projected one if none is set). '
        "Ideal: the opponent's best lineup by expected points, late swaps for questionable starters counted. Your team uses the full simulation; other teams use "
        "fewer draws, so their win odds are good to about a point.</p>"
        '<div class="al-out"></div>'
        f'<script type="application/json" class="al-data">{payload}</script>'
        f"<script>{_TEAMS_JS}('{uid}');</script>"
        "</details>"
    )


_TOP_JS = """
(function(id){
  var root=document.getElementById(id); if(!root) return;
  var data=JSON.parse(root.querySelector('.tp-data').textContent);
  var body=root.querySelector('.tp-rows'), more=root.querySelector('.tp-more'), box=root.querySelector('.tp-search');
  var pos='All', sort='vor', limit=40, flex={RB:1,WR:1,TE:1};
  // "Would he start?": worked out at each refresh in the lineup's own simulation (would_start.py).
  var WS=data.ws||{}, asked=null;
  function esc(t){return String(t).replace(/[&<>"]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c];});}
  function norm(t){return String(t).normalize('NFKD').replace(/[\\u0300-\\u036f]/g,'').toLowerCase().replace(/[^a-z0-9 ]/g,'');}
  function chip(p){return '<span class="pc pc-'+esc(p)+'">'+esc(p==='DST'?'D/ST':p)+'</span>';}
  function num(v){return v===null||v===undefined?'--':v.toFixed(1);}
  // Season value's move since last week (value_trend.payload: [change, level, last week]).
  function trb(t){if(!t)return '';var lv=t[1],a=lv>0?'&#9650;':lv<0?'&#9660;':'&#9679;';
    return ' <span class="tr tr'+(lv>0?'+':lv<0?'-':'')+Math.abs(lv)+'" title="'+t[2].toFixed(1)+' a game last week">'+a+(lv?Math.abs(t[0]).toFixed(1):'0')+'</span>';}
  var dir=-1;
  data.rows.forEach(function(r){r.k=norm(r.name+' '+r.team+' '+r.owner);});
  // Highlighted owners (teams and free agents), each in its own colour; mine and free agents start on.
  var PAL=['#2e86de','#e056fd','#10ac84','#ff7f50','#a29bfe','#00cec9','#fd79a8','#6ab04c','#e17055','#74b9ff','#b2bec3','#d63031','#8e44ad','#16a085'];
  var owners=[], mineName='', hl={}, col={}, key='tp-hl-'+id;
  data.rows.forEach(function(r){if(owners.indexOf(r.owner)<0&&r.owner!=='FA')owners.push(r.owner); if(r.mine)mineName=r.owner;});
  owners.sort(); owners.forEach(function(o,i){col[o]=PAL[i%PAL.length];}); col['FA']='#f1c40f'; if(mineName)col[mineName]='#27ae60';
  try{var sv=JSON.parse(localStorage.getItem(key)); if(sv&&typeof sv==='object')hl=sv; else throw 0;}catch(e){hl={FA:true}; if(mineName)hl[mineName]=true;}
  var bar=root.querySelector('.tp-owners');
  if(bar){bar.innerHTML=['FA'].concat(mineName?[mineName]:[]).concat(owners.filter(function(o){return o!==mineName;})).map(function(o){
    return '<button type="button" class="tp-ob" data-o="'+esc(o)+'" style="--hl:'+col[o]+'"><i></i>'+esc(o==='FA'?'Free agents':o)+(o===mineName?' (you)':'')+'</button>';}).join('');
    var sync=function(){bar.querySelectorAll('.tp-ob').forEach(function(b){b.setAttribute('aria-pressed',hl[b.getAttribute('data-o')]?'true':'false');});};
    bar.addEventListener('click',function(ev){var b=ev.target.closest('.tp-ob'); if(!b)return; var o=b.getAttribute('data-o');
      hl[o]=!hl[o]; try{localStorage.setItem(key,JSON.stringify(hl));}catch(e){} sync(); render();});
    sync();}
  var available=root.querySelector('.tp-available');
  available.addEventListener('change',function(){limit=40;render();});
  function render(){
    var words=norm(box.value).trim().split(/ +/).filter(Boolean);
    var list=data.rows.filter(function(r){
      return (!available.checked||r.mine||r.owner==='FA')&&(pos==='All'||(pos==='FLEX'?flex[r.pos]:r.pos===pos))&&words.every(function(w){return r.k.indexOf(w)>=0;});});
    list.sort(function(x,y){var a=x[sort],b=y[sort],na=a===null||a===undefined,nb=b===null||b===undefined;
      if(na||nb)return (na-nb)||(y.vor-x.vor); return (dir<0?b-a:a-b)||(y.vor-x.vor);});
    body.innerHTML=list.slice(0,limit).map(function(r,i){
      var ws=r.owner==='FA'&&WS[r.id];
      return '<tr'+(hl[r.owner]?' class="tp-hl" style="--hl:'+col[r.owner]+'"':'')+'><td>'+(i+1)+'</td><td class="fa-name">'+chip(r.pos)+' '+esc(r.name)+
        ' <span class="opp">'+esc(r.team)+(r.status?' '+esc(r.status):'')+' &middot; '+esc(r.owner)+'</span>'+(ws?' <button type="button" class="ws-btn" data-id="'+esc(r.id)+'" aria-expanded="'+(asked===r.id)+'">Would he start?</button>':'')+'</td>'+
        '<td><b>'+num(r.vor)+'</b></td><td>'+num(r.up)+'</td><td>'+num(r.ros)+'</td><td class="tr-c">'+(trb(r.tr)||'<span class="opp">--</span>')+'</td><td>'+num(r.proj)+(r.fin?' <span class="opp">final</span>':'')+'</td><td class="tp-x">'+num(r.games)+'</td>'+
        '<td class="opp tp-x">'+num(r.lo)+'&ndash;'+num(r.hi)+'</td><td class="tp-x">'+num(r.mkt)+'</td></tr>'+
        (ws&&asked===r.id?'<tr class="ws-row"><td colspan="10"><p class="ws ws-'+esc(ws.v)+'" role="status">'+esc(ws.t)+'</p></td></tr>':'');
    }).join('')||'<tr><td colspan="10" class="opp">No player matches.</td></tr>';
    more.hidden=list.length<=limit;
    more.textContent='Show more ('+(list.length-limit)+' left)';
  }
  root.querySelectorAll('.tp-pos button').forEach(function(b){b.addEventListener('click',function(){
    pos=b.getAttribute('data-pos'); limit=40;
    root.querySelectorAll('.tp-pos button').forEach(function(x){x.setAttribute('aria-pressed',x===b?'true':'false');});
    render();});});
  root.querySelectorAll('.tp-sort').forEach(function(th){th.addEventListener('click',function(){
    var k=th.getAttribute('data-k'); dir=(k===sort)?-dir:-1; sort=k;   // tap again: the other way (fallers first)
    root.querySelectorAll('.tp-sort').forEach(function(x){x.setAttribute('aria-sort',x===th?(dir<0?'descending':'ascending'):'none');});
    render();});});
  body.addEventListener('click',function(ev){var b=ev.target.closest('.ws-btn'); if(!b)return; ev.stopPropagation();
    var k=b.getAttribute('data-id'); asked=asked===k?null:k; render();
    var again=[].filter.call(body.querySelectorAll('.ws-btn'),function(x){return x.getAttribute('data-id')===k;})[0]; if(again)again.focus();});
  box.addEventListener('input',function(){limit=40;render();});
  more.addEventListener('click',function(){limit+=40;render();});
  render();
})
"""


def _with_answers(report: MatchupReport, data: dict) -> dict:
    """A player table's data with the "Would he start?" answers for the free agents in it."""
    ws = getattr(report, "would_start", None) or {}
    ids = {r.get("id") for key in ("rows", "adds", "others") for r in data.get(key) or []}
    return {**data, "ws": {i: a for i, a in ws.items() if i in ids}} if ws else data


def _top_players(report: MatchupReport) -> str:
    """The league's most valuable players, rostered or free, by value over a
    waiver pickup for the rest of the season (:mod:`streamer.roster.top_players`);
    filter by position or FLEX, sort by any column."""
    data = getattr(report, "top_players", None)
    if not data or not data.get("rows"):
        return ""
    uid = f"tp-{_e(report.snapshot.profile)}"
    payload = json.dumps(_with_answers(report, data), separators=(",", ":")).replace("</", "<\\/")
    repl = ", ".join(f"{'D/ST' if k == 'DST' else k} {v:.1f}" for k, v in data["repl"].items())
    lo, hi = data["weeks"]
    chips = "".join(f'<button type="button" data-pos="{p}" aria-pressed="{"true" if p == "All" else "false"}">'
                    f'{"D/ST" if p == "DST" else p}</button>'
                    for p in ("All", "QB", "RB", "WR", "TE", "FLEX", "K", "DST"))
    cols = (("vor", "Value"), ("up", "Upside"), ("ros", "RoS/g"), ("chg", "&Delta;wk"), ("proj", "Wk"), ("games", "G"),
            ("hi", "Range"), ("mkt", "Mkt"))
    tips = {
        "vor": "Points above a waiver pickup at his position, added up over the weeks he is expected to play. Weeks missed count nothing.",
        "up": "That same value in his best tenth of simulated seasons: a breakout, a bigger role, a clean bill of health.",
        "ros": "His season value a game: what he is simulated to score each week he plays.",
        "chg": "How his rest-of-season value a game moved since last week. Green up, red down, yellow flat; deeper colour is a bigger move. Tap for risers, again for fallers.",
        "proj": "This week's projection, or his final score once his game is over.",
        "games": "Games he is expected to play from here to the end of the season, after byes and injury risk.",
        "hi": "His points a week, 10th to 90th percentile of the simulation.",
        "mkt": "What the rest of the league sees him worth a game.",
    }
    heads = "".join(f'<th class="fa-sort tp-sort{" tp-x" if k in ("games", "hi", "mkt") else ""}" data-k="{k}" title="{_e(tips[k])}" aria-sort="{"descending" if k == "vor" else "none"}">'
                    f"{label}</th>" for k, label in cols)
    return (
        f'<div id="{uid}"><h2>Most valuable players</h2>'
        f'<p class="sub"><strong>Value</strong> is points above a waiver pickup at his position, summed over '
        f"weeks {lo}-{hi}: what he is simulated to score each week he plays, less what the pickup would. Weeks "
        "he misses (byes, injuries, a reported timeline) count nothing, so a hurt star drops down. "
        "<strong>Upside</strong> is that value in his best tenth of simulated seasons: a breakout, a bigger "
        "role, a clean bill of health."
        + (f" Pickup level a game: {_e(repl)}." if repl else "") + " RoS/g is his season value a game and &Delta;wk its move since last week (green up, red down, "
        "yellow flat; deeper is bigger -- tap &Delta;wk for the risers, again for the fallers), Wk this week's projection (or his final score, marked final), G games "
        "expected, Range his points a week (10th-90th percentile) and Mkt what the rest of the league sees "
        "him worth a game (those three on wider screens). Tap a column to sort; your players are highlighted. "
        "<b>Tap a player's name for his game log</b>: points, snap share and stat line, week by week."
        + (" <b>Would he start?</b> on a free agent puts him on your roster in the simulation that sets your lineup, "
           "as of the last refresh." if getattr(report, "would_start", None) else "") + "</p>"
        f'<div class="chips fa-pos tp-pos">{chips}</div>'
        '<label><input type="checkbox" class="tp-available"> My team + free agents</label>'
        '<div class="chips tp-owners" aria-label="Highlight teams and free agents"></div>'
        '<p><input type="search" class="tp-search" placeholder="Search by name, team or manager"'
        ' autocomplete="off" aria-label="Search players"></p>'
        '<div class="scroll"><table class="fa-table tp-table"><thead><tr><th>#</th><th class="fa-name">Player</th>'
        f'{heads}</tr></thead><tbody class="tp-rows"></tbody></table></div>'
        '<p><button type="button" class="fa-more tp-more">Show more</button></p>'
        f'<script type="application/json" class="tp-data">{payload}</script>'
        f"<script>{_TOP_JS}('{uid}');</script></div>"
    )


_PICKUP_JS = """
(function(id){
  var root=document.getElementById(id); if(!root) return;
  var data=JSON.parse(root.querySelector('.ad-data').textContent);
  var box=root.querySelector('.ad-search'), body=root.querySelector('.fa-rows'), more=root.querySelector('.fa-more');
  var pos='All', sort='ros', limit=30, open=null;
  function esc(t){return String(t).replace(/[&<>"]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c];});}
  function pts(v){return v===null||v===undefined?'--':(v>=0?'+':'')+v.toFixed(1);}
  function cls(v){return v===null||v===undefined?'':(v>0.05?' class="pos"':(v<-0.05?' class="neg"':''));}
  function norm(t){return String(t).normalize('NFKD').replace(/[\\u0300-\\u036f]/g,'').toLowerCase().replace(/[^a-z0-9 ]/g,'');}
  // Season value's move since last week (value_trend.payload: [change, level, last week]).
  function trb(t){if(!t)return '';var lv=t[1],a=lv>0?'&#9650;':lv<0?'&#9660;':'&#9679;';
    return ' <span class="tr tr'+(lv>0?'+':lv<0?'-':'')+Math.abs(lv)+'" title="'+t[2].toFixed(1)+' a game last week">'+a+(lv?Math.abs(t[0]).toFixed(1):'0')+'</span>';}
  var all=data.adds.map(function(a){return {p:a,priced:true};}).concat((data.others||[]).map(function(a){return {p:a,priced:false};}));
  all.forEach(function(r,i){r.i=i; r.k=norm(r.p.name+' '+r.p.team+' '+r.p.pos);});
  function chip(p){var k=(p==='DST'?'DST':p); return '<span class="pc pc-'+esc(k)+'">'+esc(p==='DST'?'D/ST':p)+'</span>';}
  // Any drop for any free agent: the trade evaluator's season simulation
  // (StreamerTrade.evaluatePickup), read from its data on this page; only when
  // it is the same team's (another team's view may carry none).
  var tried={};
  function engine(){
    if(engine.ok!==undefined) return engine.ok;
    engine.ok=false;
    try{
      var host=document.getElementById(id.replace(/^ad-/,'te-')), t=host&&host.querySelector('.te-data');
      if(t&&window.StreamerTrade){
        var D=JSON.parse(t.textContent), me=D.teams.filter(function(x){return x.me;})[0];
        if(me&&(!data.team||String(me.id)===String(data.team))){engine.D=D;engine.me=me;engine.sim=new StreamerTrade.Sim(D);engine.ok=true;}
      }
    }catch(e){engine.ok=false;}
    return engine.ok;
  }
  function pct(x){return (x*100).toFixed(1)+'%';}
  function tryAny(a){
    if(!a.id||!engine()) return '';
    var D=engine.D,P=D.players;
    if(!P[a.id]) return '<p class="sub">Any drop: not in the season simulation (only free agents it prices are).</p>';
    var mine=engine.me.r.filter(function(pid){return P[pid]&&({QB:1,RB:1,WR:1,TE:1})[P[pid].pos];})
      .sort(function(x,y){return P[x].o-P[y].o;});
    var got=tried[a.id];
    var btns=mine.map(function(pid){var q=P[pid];
      return '<button type="button" class="ad-try'+(got&&got.drop===pid?' on':'')+'" data-add="'+esc(a.id)+'" data-drop="'+esc(pid)+'">'+
        esc(q.n)+' <span class="opp">'+esc(q.pos)+' &middot; '+q.o.toFixed(1)+'/g'+(q.ir?' &middot; IR':'')+'</span></button>';}).join(' ');
    var res='';
    if(got){var r=got.r,t=(r.title_me[1]-r.title_me[0])*100;
      res='<p class="sub"><b>Drop '+esc(P[got.drop].n)+'</b>: '+(r.win_me?'this week <b>'+pct(r.win_me[0])+' &rarr; '+pct(r.win_me[1])+'</b> &middot; ':'')+
        'title <b'+cls(t)+'>'+pct(r.title_me[0])+' &rarr; '+pct(r.title_me[1])+' ('+pts(t)+')</b> &middot; playoffs '+
        pct(r.playoffs_me[0])+' &rarr; '+pct(r.playoffs_me[1])+' &middot; '+pts(r.shift_me)+' points a week the rest of the way'+
        (r.legal?'':' &middot; <b>leaves you short at a position you must fill</b>')+
        '. <span class="opp">1,000 seasons drawn in your browser: rougher than the lines above.</span></p>';}
    return '<p class="sub"><b>Or try him for any of your players</b> (least valuable first):</p><div class="chips ad-tries">'+btns+'</div>'+res;
  }
  // Worked out at each refresh in the lineup's own simulation (would_start.py).
  var WS=data.ws||{}, asked={};
  function would(a){var w=WS[a.id]; if(!w) return '';
    return asked[a.id]?'<p class="ws ws-'+esc(w.v)+'" role="status">'+esc(w.t)+'</p>':
      '<p><button type="button" class="ws-btn" data-id="'+esc(a.id)+'">Would he start?</button></p>';}
  function detail(r){return would(r.p)+moves(r);}
  function moves(r){
    var a=r.p;
    if(!r.priced) return '<p class="sub">Not priced ahead: '+esc(a.why)+'.</p>'+tryAny(a);
    var rows=a.drops.map(function(d){
      var tie=Math.abs(d.title)<=d.noise?' <span class="opp">toss-up</span>':'';
      if(d.flag) tie+=' <span class="opp">'+esc(d.flag)+': worth it only if a starter is out</span>';
      var who=d.none?'<strong>Add, no drop</strong> <span class="opp">open roster spot</span>':
        'Drop <strong>'+esc(d.name)+'</strong> <span class="opp">'+esc(d.pos)+' '+esc(d.team)+' &middot; '+d.ros.toFixed(1)+'/g</span>';
      return '<li><div>'+who+'</div><div class="fa-fx">Title <b'+cls(d.title)+'>'+pts(d.title)+'</b>'+tie+
        ' &middot; This week <b'+cls(d.win)+'>'+pts(d.win)+'</b></div></li>';
    }).join('');
    return '<ul class="fa-drops">'+rows+'</ul>'+tryAny(a);
  }
  function render(){
    var q=norm(box.value).trim(), words=q?q.split(/ +/):[];
    var list=all.filter(function(r){return (pos==='All'||r.p.pos===pos)&&words.every(function(w){return r.k.indexOf(w)>=0;});});
    list.sort(function(x,y){var a=x.p[sort],b=y.p[sort],na=a===null||a===undefined,nb=b===null||b===undefined;
      if(na||nb)return (na-nb)||(y.p.ros-x.p.ros); return (b-a)||(y.p.ros-x.p.ros);});
    var shown=list.slice(0,limit);
    body.innerHTML=shown.map(function(r){
      var a=r.p, isOpen=open===r.i;
      return '<tr class="fa-row'+(isOpen?' open':'')+'" data-i="'+r.i+'" tabindex="0"><td class="fa-name">'+chip(a.pos)+' '+
        esc(a.name)+' <span class="opp">'+esc(a.team)+(a.status?' '+esc(a.status):'')+(r.priced?'':' &middot; not priced')+
        '</span></td><td>'+a.ros.toFixed(1)+'</td><td class="tr-c">'+(trb(a.tr)||'<span class="opp">--</span>')+'</td><td>'+a.proj.toFixed(1)+(a.fin?' <span class="opp">final</span>':'')+'</td></tr>'+
        (isOpen?'<tr class="fa-detail"><td colspan="4">'+detail(r)+'</td></tr>':'');
    }).join('')||'<tr><td colspan="4" class="opp">No free agent matches.</td></tr>';
    more.hidden=list.length<=limit;
    more.textContent='Show more ('+(list.length-limit)+' left)';
  }
  root.querySelectorAll('.fa-pos button').forEach(function(b){b.addEventListener('click',function(){
    pos=b.getAttribute('data-pos'); limit=30;
    root.querySelectorAll('.fa-pos button').forEach(function(x){x.setAttribute('aria-pressed',x===b?'true':'false');});
    render();});});
  root.querySelectorAll('.fa-sort').forEach(function(th){th.addEventListener('click',function(){
    sort=th.getAttribute('data-k');
    root.querySelectorAll('.fa-sort').forEach(function(x){x.setAttribute('aria-sort',x===th?'descending':'none');});
    render();});});
  box.addEventListener('input',function(){limit=30;render();});
  more.addEventListener('click',function(){limit+=30;render();});
  function toggle(tr){var i=+tr.getAttribute('data-i'); open=(open===i)?null:i; render();}
  body.addEventListener('click',function(e){
    var w=e.target.closest('button.ws-btn'); if(w){asked[w.getAttribute('data-id')]=true;render();return;}
    var b=e.target.closest('button.ad-try');
    if(b){var add=b.getAttribute('data-add'),drop=b.getAttribute('data-drop');
      if(engine()){tried[add]={drop:drop,r:StreamerTrade.evaluatePickup(engine.D,add,drop,engine.sim)};render();}
      return;}
    var tr=e.target.closest('tr.fa-row'); if(tr) toggle(tr);});
  body.addEventListener('keydown',function(e){var tr=e.target.closest('tr.fa-row'); if(tr&&(e.key==='Enter'||e.key===' ')){e.preventDefault();toggle(tr);}});
  render();
})
"""


def _try_pickup(report: MatchupReport) -> str:
    """Every free agent, by position: season value and this week's
    projection; tap one for each sensible drop's change in title odds and
    this week's win odds, or no drop when a roster spot is open (priced
    ahead: :mod:`streamer.roster.add_drop`)."""
    data = getattr(report, "add_drop", None)
    if not data or not data.get("adds"):
        return ""
    uid = f"ad-{_e(report.snapshot.profile)}"
    payload = json.dumps(_with_answers(report, data), separators=(",", ":")).replace("</", "<\\/")
    base = data.get("base") or {}
    win = f", this week's win {base['win']:.0f}%" if base.get("win") is not None else ""
    spot = (" You have an open roster spot, so each player's first line is adding him with nobody dropped."
            if data.get("open_spot") else "")
    if data.get("priced_at"):
        spot += (f" Game day: priced at {_e(str(data['priced_at'])[11:16])} UTC, the last full build; "
                 "repriced once the games are over.")
    chips = "".join(f'<button type="button" data-pos="{p}" aria-pressed="{"true" if p == "All" else "false"}">'
                    f'{"D/ST" if p == "DST" else p}</button>' for p in ("All", "QB", "RB", "WR", "TE", "DST", "K"))
    return (
        f'<details class="card" id="{uid}"><summary><strong>Free agents</strong> '
        '<span class="opp">browse by position; tap a player for what adding him does to your team</span>'
        "</summary>"
        f'<p class="sub">Now: title {base.get("title", 0):.1f}%{win}. RoS/g is his season value a game, &Delta;wk '
        "its move since last week, Wk this week's projection; tap a column to sort. Tap a player for each drop's change in points of "
        "probability: title on the full season simulation, this week by rebuilding your best lineup with him "
        "in. A title change inside the simulation's noise is marked toss-up. The top 40 skill players and "
        "every D/ST and K priced get six drops, the next 80 the three cheapest; the rest are listed, "
        f"unpriced.{spot}</p>"
        f'<div class="chips fa-pos">{chips}</div>'
        '<p><input type="search" class="ad-search" placeholder="Search by name or team"'
        ' autocomplete="off" aria-label="Search free agents"></p>'
        '<table class="fa-table"><thead><tr><th class="fa-name">Player</th>'
        '<th class="fa-sort" data-k="ros" aria-sort="descending">RoS/g</th>'
        '<th class="fa-sort" data-k="chg" aria-sort="none">&Delta;wk</th>'
        '<th class="fa-sort" data-k="proj" aria-sort="none">Wk</th></tr></thead>'
        '<tbody class="fa-rows"></tbody></table>'
        '<p><button type="button" class="fa-more">Show more</button></p>'
        f'<script type="application/json" class="ad-data">{payload}</script>'
        f"<script>{_PICKUP_JS}('{uid}');</script>"
        "</details>"
    )


def _league_trades(report: MatchupReport) -> str:
    """Trades made in the league this season, newest first, each with what it
    did to both teams' title odds (and yours) on today's rosters."""
    rows = getattr(report, "league_trades", None) or []
    if not rows:
        return ""

    def pct(pair) -> str:
        return f"{pair[0] * 100:.1f}% \u2192 {pair[1] * 100:.1f}% ({(pair[1] - pair[0]) * 100:+.1f})"

    items = []
    for t, p in sorted(rows, key=lambda tp: tp[0].get("seen", ""), reverse=True):
        head = (f"<strong>{_e(t['a_name'])}</strong> gets {_e(', '.join(t['a_got_names']))}; "
                f"<strong>{_e(t['b_name'])}</strong> gets {_e(', '.join(t['b_got_names']))}")
        if p is None:
            meta = '<span>no longer on the same rosters: not priced</span>'
        else:
            bits = [f"{_e(t['a_name'])} title {pct(p['a_title'])}", f"{_e(t['b_name'])} title {pct(p['b_title'])}",
                    f"{_e(t['a_name'])} {p['a_points']:+.1f} pts/wk", f"{_e(t['b_name'])} {p['b_points']:+.1f} pts/wk"]
            if "you_title" in p:
                bits.append(f"your title {pct(p['you_title'])}")
            meta = "".join(f"<span>{b}</span>" for b in bits)
        items.append(f'<div class="row"><div class="rank">\u21c4</div><div><span class="name">{head}</span> '
                     f'<span class="opp">seen {_e(t.get("seen", ""))}</span></div></div><div class="meta">{meta}</div>')
    return ('<div class="card"><strong>Trades made in the league</strong>'
            '<p class="sub">Found when players swap rosters between refreshes. Each is priced on today\'s rosters '
            'and simulation: title odds without the trade (undone) and with it.</p>' + "".join(items) + "</div>")


def _trade_evaluator(report: MatchupReport) -> str:
    """Any trade with any team, evaluated for both sides as you pick players.

    The data (each player's weekly chances and expected points, and every
    team's title odds against its weekly points) comes from the same
    simulation as the trade cards; the script draws 1,000 seasons in the
    browser (:mod:`streamer.roster.trade_eval`)."""
    from .trade_eval import SCRIPT

    data = getattr(report, "trade_eval", None)
    if not data:
        return ""
    uid = f"te-{_e(report.snapshot.profile)}"
    closed = bool(data.get("closed"))
    payload = json.dumps(data, separators=(",", ":")).replace("</", "<\\/")
    script = SCRIPT.read_text(encoding="utf-8").replace("</", "<\\/")
    if closed:
        # Trading has closed: no trade half to show. The data stays for the
        # free-agent list, which prices any pickup against any drop with it.
        return (f'<div id="{uid}" hidden><script type="application/json" class="te-data">{payload}</script>'
                f"<script>{script}</script></div>")
    return (
        f'<details class="card" id="{uid}"><summary><strong>Evaluate a trade</strong> '
        '<span class="opp">any players between any two teams: title odds, lineups and his answer '
        "(a pickup: open him in the free-agent list)</span></summary>"
        '<div class="te-trade">'
        '<p class="sub"><select class="te-side" aria-label="Giving team"></select> trades with '
        '<select class="te-partner" aria-label="Other team"></select></p>'
        '<div class="te-cols"><fieldset><legend>You give</legend><div class="te-give"></div></fieldset>'
        '<fieldset><legend>You get</legend><div class="te-get"></div></fieldset></div>'
        '<p class="te-sum"></p><p class="sub te-dropline"></p><div class="te-out"></div></div>'
        f'<script type="application/json" class="te-data">{payload}</script>'
        f"<script>{script}\nStreamerTrade.mount('{uid}');</script>"
        "</details>"
    )


def _path(report: MatchupReport) -> str:
    """The way into the playoffs, for a team that needs one: its odds if it
    wins out, and which other results it needs, in those seasons."""
    pa = getattr(report, "path", None)
    if pa is None or pa.p_now >= 0.35 or pa.games_left < 1:
        return ""
    games = "your last game" if pa.games_left == 1 else f"all {pa.games_left} of your games"
    rows = "".join(
        f"<li>Week {r.week}: <b>{_e(r.winner)}</b> over {_e(r.loser)} <span class='opp'>({r.gain * 100:+.0f} points of "
        f"playoff odds)</span></li>" for r in pa.rooting)
    root = (f"<p class='sub'>In those seasons, root for:</p><ul class='sub'>{rows}</ul>" if rows else
            "<p class='sub'>No single other result moves it by more than a couple of points.</p>")
    return (
        "<details open><summary>Your path to the playoffs</summary>"
        f'<p class="sub">Playoff odds now <b>{pa.p_now:.1%}</b>. Win {games} and they are <b>{pa.p_win_out:.1%}</b>.'
        f" That is a floor: the seasons are simulated with the points you really scored, so winning out is credited"
        f" with the wins but not the extra points that win the tiebreak (total points break ties here).</p>"
        + root + "</details>")


def _blocks(report: MatchupReport) -> str:
    """Free agents worth holding this week so a rival whose game matters to
    you cannot start them -- and, when none is, what was checked."""
    screen = getattr(report, "block_screen", None)
    if not screen:
        return ""
    words = _SPOILER_WORDS if getattr(report, "objective", "title") == "wins" else ()

    def say(text: str) -> str:
        for a, b in words:
            text = text.replace(a, b)
        return text

    cards = []
    for b in getattr(report, "blocks", None) or []:
        who = "; ".join(
            f"{_e(r.team)} ({_e(r.why)}): {r.p_adds:.0%} chance he adds someone this week; with "
            f"{_e(b.add.name)} he wins {r.win_with:.0%} instead of {r.win_without:.0%}, which costs you "
            f"{r.marginal * 100:.1f} over his next-best pickup" for r in b.rivals)
        drop = f" &middot; drop {_e(b.drop.name)}" if b.drop is not None else ""
        cards.append(
            f"<div class='card'><p><b>{_e(b.add.name)}</b> <span class='opp'>{pos_chip(b.add.position)} "
            f"{_e(b.add.team or '')}{drop}</span> <b>{b.net * 100:+.1f}</b></p>"
            f"<p class='sub'>Block worth {b.value * 100:+.1f}, holding him on your roster {b.own * 100:+.1f} "
            f"(&plusmn;{2 * b.noise * 100:.1f}). {who}. For this week only: drop him after the games if he is "
            "no use to you.</p></div>")
    rows = []
    for r in screen:
        x = r.get("player")
        if x is None:
            rows.append(f"<tr><td class='unit'>{_e(r['team'])}</td><td colspan='4'>no free agent lifts his "
                        "lineup by a point this week</td></tr>")
            continue
        se, mse = r.get("cost_se", 0.0), r.get("marginal_se", 0.0)
        tiny = abs(r["cost"]) <= 2 * se
        note = ("no measurable effect" if tiny else "ahead of you on waivers" if r["ahead"] else
                f"{r['marginal'] * 100:+.2f} over his next best" if r["marginal"] > 2 * mse
                else "his next best is as good")
        cost = "&asymp;0" if tiny else f"{r['cost'] * 100:.2f}"
        rows.append(f"<tr><td class='unit'>{_e(r['team'])}</td><td class='unit'>{_e(x.name)} "
                    f"{pos_chip(x.position)}</td><td>{cost}</td><td>{r['p_adds']:.0%}</td>"
                    f"<td>{_e(note)}</td></tr>")
    why = "; ".join(dict.fromkeys(f"{_e(r['team'])}: {_e(r['why'])}" for r in screen))
    return say(
        "<details" + (" open" if cards else "") + "><summary>Blocks this week"
        + ("" if cards else ": none worth a roster spot") + "</summary>"
        '<p class="sub">Free agents you could hold so a rival whose game matters to you cannot start them. '
        f"The rivals: {why}. Each is scored with the player for this week only, on the same simulated seasons; "
        "what that costs you counts only over the pickup he would make instead, times the chance he adds "
        "anyone at all. A waiver claim ahead of yours in the order blocks nothing. Shown as a move only when it "
        "clears twice the simulation's noise.</p>" + "".join(cards)
        + '<div class="scroll"><table><thead><tr><th class="unit">Rival</th><th class="unit">His best pickup</th>'
        "<th>Costs you</th><th>He adds</th><th>Block</th></tr></thead>"
        f"<tbody>{''.join(rows)}</tbody></table></div>"
        "<p class='sub'>Costs you: points of title odds you lose if he starts that player this week (&asymp;0: inside "
        "the simulation's noise; the simulation already lets every team stream a defence, kicker or fill-in "
        "from the wire, so a pickup counts only for what he adds over that).</p></details>")


def _seeding(report: MatchupReport) -> str:
    """For a team that is in with games left: where it will seed, what the bye
    and each seed are worth, and what each game and each week's points are."""
    sd = getattr(report, "seeding", None)
    if sd is None or not sd.games:
        return ""
    odds = ", ".join(f"{s}: {p:.0%}" for s, p in sd.seed_odds.items() if p >= 0.005)
    head = (f'<p class="sub">You are in. What is left is the seed: <b>{sd.p_bye:.0%}</b> to get a bye '
            f"(seeds 1&ndash;{sd.byes}), by seed {_e(odds)}. Title odds now are what these add up to.</p>"
            if sd.byes else f'<p class="sub">You are in. Seed odds: {_e(odds)}.</p>')
    games = "".join(
        f"<tr><td>Wk {g.week}</td><td class='unit'>{_e(g.opponent)}</td><td>{g.p_win:.0%}</td>"
        f"<td>{g.bye_win:.0%}</td><td>{g.bye_loss:.0%}</td><td>{g.title_win:.1%}</td><td>{g.title_loss:.1%}</td>"
        f"<td>{(g.title_win - g.title_loss) * 100:+.1f}</td></tr>" for g in sd.games)
    seeds = ""
    if sd.title_by_seed:
        seeds = ("<p class='sub'>What a seed is worth (the other teams in the order they finished): "
                 + ", ".join(f"seed {s} <b>{p:.1%}</b>" for s, p in sd.title_by_seed.items()) + ".</p>")
    first = ""
    if sd.first_round:
        first = ("<p class='sub'>Without a bye your first game is against: "
                 + "; ".join(f"{_e(n)} ({share:.0%} of seasons, you win {pw:.0%})" for n, share, pw in sd.first_round)
                 + ".</p>")
    weeks = ""
    if sd.week_value:
        weeks = (f"<p class='sub'>What {sd.points:.0f} more points from your lineup are worth in each week, in points of "
                 "title odds: " + ", ".join(f"week {k} <b>{v * 100:+.1f}</b>" for k, v in sorted(sd.week_value.items()))
                 + ". A week where a bye or the bracket makes your points count for less is a week to rest a "
                 "risky stream, not to chase.</p>")
    return (
        "<details open><summary>Your seed</summary>" + head
        + '<div class="scroll"><table><thead><tr><th>Week</th><th class="unit">Opponent</th><th>Win</th>'
        "<th>Bye if W</th><th>if L</th><th>Title if W</th><th>if L</th><th>Swing</th></tr></thead>"
        f"<tbody>{games}</tbody></table></div>" + seeds + first + weeks
        + f'<p class="sub">From {sd.n_sims:,} simulated seasons; each game is flipped with everything else as it fell.</p>'
        "</details>")


def _unit_table(report: MatchupReport, attr: str = "unit_table",
                groups: tuple[tuple[str, str], ...] = (("DST", "Defences"), ("K", "Kickers")),
                title: str = "Playoff weeks: defences and kickers",
                note: str = "a unit that is only good in one week is a stream for that week, not a stash") -> str:
    """Defences and kickers (or quarterbacks) by playoff week, yours beside the best on the wire."""
    t = getattr(report, attr, None)
    if not t:
        return ""
    weeks = t["weeks"]
    head = "".join(f"<th>Wk {k}</th>" for k in weeks)
    wts = t["weights"]
    top = max(wts.values()) if wts and max(wts.values()) > 0 else 0.0
    blocks = []
    for pos, label in groups:
        rows = []
        for r in sorted((r for r in t["rows"] if r["pos"] == pos), key=lambda r: (not r["mine"], -r["score"])):
            cells = "".join(("<td><b>%.1f</b></td>" if k in r["best"] else "<td>%.1f</td>") % v
                            for k, v in zip(weeks, r["levels"]))
            own = f"{r['rostered']:.0f}%" if r["rostered"] is not None else "&ndash;"
            tag = " <span class='opp'>(yours)</span>" if r["mine"] else ""
            rows.append(f"<tr><td class='unit'>{_e(r['name'])}{tag}</td><td>{own}</td>{cells}<td>{r['score']:.1f}</td></tr>")
        if rows:
            blocks.append(f"<p class='sub'><strong>{label}</strong></p><div class='scroll'><table><thead><tr>"
                          f"<th class='unit'>{'Unit' if pos in ('DST', 'K') else 'Player'}</th><th>Owned</th>{head}<th>Weighted</th></tr></thead>"
                          f"<tbody>{''.join(rows)}</tbody></table></div>")
    if not blocks:
        return ""
    weight = (" Weighted by what a point is worth in each week to your title odds ("
              + ", ".join(f"week {k} {v / top:.0%}" for k, v in wts.items()) + " of the best week).") if top else ""
    return (f"<h3>{_e(title)}</h3>"
            '<p class="sub">Each free agent\'s projected points for the playoff weeks (this week: the week\'s own projection, as in your '
            f"lineup; later weeks: season level times that week's schedule), yours first. Bold is the best that week, yours or on the wire: {_e(note)}." + _e(weight) + " Projections three weeks out are "
            "rough: trust the order more than the gaps.</p>" + "".join(blocks))


def _stakes(report: MatchupReport) -> str:
    """Must-win weeks, and the record that gets you in."""
    st = report.stakes
    if st is None or not st.games:
        return ""
    must = {g.week for g in st.must_win()}
    rows = []
    for g in st.games:
        flag = ' style="font-weight:700"' if g.week in must else ""
        tag = " &#9888;" if g.week in must else ""
        # This week's game has one win chance on the page: the lineup simulation's (the tile), which
        # knows the lineups as set and the games already played; the season model's is for later weeks.
        p_win = g.p_win
        snap, tile = getattr(report, "snapshot", None), getattr(report, "win_probability", None)
        if snap is not None and tile is not None and int(g.week) == int(snap.week):
            p_win = tile
        rows.append(f"<tr{flag}><td>Wk {g.week}{tag}</td><td class='unit'>{_e(g.opponent)}</td>"
                    f"<td>{p_win:.0%}</td><td>{g.playoffs_win:.0%}</td><td>{g.playoffs_loss:.0%}</td>"
                    f"<td>{g.swing * 100:+.0f}</td></tr>")
    need = st.wins_needed(0.5)
    record = ", ".join(f"{k} wins: {p:.0%}" for k, (p, n) in sorted(st.by_wins.items()) if n >= 30)
    must_line = (f"Must-win: {', '.join(f'week {w}' for w in sorted(must))} -- a result there moves your "
                 "playoff odds more than an average game, usually because the opponent is chasing the same "
                 "spots." if must else
                 f"No single game stands out: each remaining game is worth about "
                 f"{sum(g.swing for g in st.games) / len(st.games) * 100:.0f} points of playoff odds.")
    need_line = (f"You make the playoffs at least half the time with {need} wins; you are on pace for "
                 f"{st.exp_wins:.1f}." if need is not None else "")
    return (
        "<details><summary>Must-win weeks</summary>"
        f'<p class="sub">{_e(must_line)} {_e(need_line)}</p>'
        '<div class="scroll"><table><thead><tr><th>Week</th><th class="unit">Opponent</th><th>Win</th>'
        "<th>Playoffs if W</th><th>if L</th><th>Swing</th></tr></thead>"
        f"<tbody>{''.join(rows)}</tbody></table></div>"
        f'<p class="sub">Playoff odds by final record -- {_e(record)}. Each game is flipped in every '
        "simulated season with everything else held as it fell, so the swing is what that one result is "
        "worth, including what it does to the opponent's record. Your lineup is always set to win the "
        "week in front of you; this is about where the season turns.</p></details>"
    )


def _power_cell(o, i: int) -> str:
    """The team's power rank and all-play win rate (blank without them)."""
    if o.power is None:
        return ""
    rank = 1 + int((o.power > o.power[i]).sum())
    return f"#{rank} <span class='opp'>{o.power[i]:.0%}</span>"


def _pts_cell(values, i: int) -> str:
    """Points a week for one team (blank where unknown)."""
    if values is None or not np.isfinite(values[i]):
        return ""
    return f"{values[i]:.1f}"


def _season(report: MatchupReport) -> str:
    """Playoff and title odds for every team, yours first."""
    o = report.season
    if o is None or o.mine is None:
        return ""
    from .season import wilson

    m = o.mine
    rows = []

    def band(p: float, places: int) -> str:
        lo, hi = wilson(float(p), o.n_sims)
        return f"<span class='opp'> {lo * 100:.{places}f}&ndash;{hi * 100:.{places}f}</span>"

    def win_share(record: str) -> float:
        parts = [float(x) for x in re.findall(r"\d+", record or "")]
        games = sum(parts)
        return (parts[0] + 0.5 * (parts[2] if len(parts) > 2 else 0)) / games if games and parts else 0.0

    def num(values, i: int) -> str:
        return f"{values[i]:.4f}" if values is not None and np.isfinite(values[i]) else ""

    for i in sorted(range(len(o.names)), key=lambda i: -o.p_title[i]):
        me = " style='font-weight:700'" if i == m else ""
        rank = 1 + int((o.power > o.power[i]).sum()) if o.power is not None else ""
        rows.append(f"<tr{me}><td class='unit'>{_e(o.names[i])}</td>"
                    f"<td data-v='{win_share(o.records[i]):.4f}'>{_e(o.records[i])}</td>"
                    f"<td data-v='{o.p_title[i]:.5f}'>{o.p_title[i]:.1%}{band(o.p_title[i], 1)}</td>"
                    f"<td data-v='{o.p_playoffs[i]:.5f}'>{o.p_playoffs[i]:.0%}{band(o.p_playoffs[i], 0)}</td>"
                    f"<td data-v='{o.exp_wins[i]:.3f}'>{o.exp_wins[i]:.1f}</td>"
                    f"<td data-v='{-rank if rank != '' else ''}'>{_power_cell(o, i)}</td>"
                    f"<td data-v='{num(o.pts_ahead, i)}'>{_pts_cell(o.pts_ahead, i)}</td>"
                    f"<td data-v='{num(o.pts_so_far, i)}'>{_pts_cell(o.pts_so_far, i)}</td></tr>")
    t_lo, t_hi = wilson(float(o.p_title[m]), o.n_sims)
    return (
        '<div class="card"><div class="row"><div class="rank">&#127942;</div>'
        f'<div><span class="name">Season outlook</span> '
        f'<span class="opp">{o.p_playoffs[m]:.0%} to make the playoffs, {o.p_bye[m]:.0%} for a bye</span></div>'
        f'<div class="pts">{o.p_title[m]:.1%}</div></div>'
        f'<div class="meta"><span>P(title), 95%: {t_lo:.1%}&ndash;{t_hi:.1%}</span>'
        f"<span>{o.exp_wins[m]:.1f} expected wins</span>"
        f"<span>{o.n_sims:,} simulated seasons</span></div>"
        + "".join(f'<div class="why">{_e(n)}</div>' for n in (o.notes or []))
        + "</div>"
        '<details><summary>Every team\'s odds</summary><div class="scroll"><table class="sortable"><thead><tr>'
        '<th class="unit fa-sort" aria-sort="none">Team</th><th class="fa-sort" aria-sort="none">Rec</th>'
        '<th class="fa-sort" aria-sort="descending">Title</th><th class="fa-sort" aria-sort="none">Playoffs</th>'
        '<th class="fa-sort" aria-sort="none">Exp W</th><th class="fa-sort" aria-sort="none">Power</th>'
        '<th class="fa-sort" aria-sort="none">Pts/wk ahead</th><th class="fa-sort" aria-sort="none">Pts/wk so far</th>'
        '</tr></thead>'
        f"<tbody>{''.join(rows)}</tbody></table></div>"
        '<p class="sub">Each player\'s future is simulated (role drift, injuries, byes, the next man up '
        "taking over -- graded on 2022-2025 seasons it was not fitted to: points per game land in its "
        "middle half half the time, early form carries on as far as it really did, and what a manager can "
        "see of a player moves as much, and means as little, as a real projection did); every team "
        "starts its best lineup each week on what it could see then; the season is played on the real "
        "schedule and the playoffs on the real bracket. Rosters are held as they stand. The small ranges "
        "are 95% intervals for the simulation's own noise (Wilson): what a rerun could move the number "
        "by -- not whether the model's view of the season is right. <b>Power</b> is record-blind: the "
        "share of the other teams' scores a team beats in an average remaining week (all-play), from the "
        "same simulation and the same fading of team strength, so a team with a bad record and a strong "
        "roster ranks high here while its title odds stay low. <b>Pts/wk ahead</b> is the expected points a "
        "week for the rest of the regular season, or the playoff weeks once it is over (a little closer together than raw projections: "
        "managers' waiver moves level rosters), <b>so far</b> what the team has scored a week in the weeks "
        "counted; a big gap between the two means the roster has changed or the points came on luck. "
        "Tap a column heading to sort.</p></details>"
    )


def unit_pwin(report: MatchupReport) -> dict[str, dict[str, dict]]:
    """Position -> NFL team -> this week's P(win) with that D/ST or kicker in
    your lineup, against yours, and why it ranks where it does when that is
    not where his projection puts him -- for the full K and D/ST lists."""
    out: dict[str, dict[str, dict]] = {}
    for pos, opts in (report.streams or {}).items():
        mine = next((o for o in opts if o.current), None)
        if mine is None or len(opts) < 2:
            continue
        by_proj = sorted(opts, key=lambda o: -(o.player.projection or 0.0))
        by_win = sorted(opts, key=lambda o: -o.win_probability)
        favoured = mine.win_probability >= 0.5
        mw = (mine.high - mine.low) if mine.low is not None and mine.high is not None else None
        rows = {}
        for o in opts:
            if not o.player.team:
                continue
            d = (o.win_probability - mine.win_probability) * 100
            nz = 2 * o.noise * 100
            why = []
            if o.current:
                why.append("yours")
            else:
                rp, rw = by_proj.index(o), by_win.index(o)
                if abs(d) <= max(nz, 0.05):
                    why.append(f"within simulation noise of yours (&plusmn;{max(nz, 0.1):.1f})")
                if o.links:
                    why.append(_e(o.links[0]))
                w = (o.high - o.low) if o.low is not None and o.high is not None else None
                if rw != rp and w is not None and mw is not None and abs(w - mw) >= 1.0:
                    wider = w > mw
                    why.append(f"a {'wider' if wider else 'narrower'} range than yours ({max(o.low, 0):.0f}&ndash;{o.high:.0f}), "
                               + ("which costs a favourite" if wider == favoured else "which helps you as "
                                  + ("the underdog" if wider else "the favourite")))
                if rw > rp and not why:
                    why.append("projects a little higher, but his extra points come mostly in weeks you win anyway")
                elif rw < rp and not why:
                    why.append("projects a little lower, but his points come more often in the weeks that decide "
                               "your game")
            # One unit per team: if two share it, the one projected higher.
            prev = rows.get(str(o.player.team))
            if prev is not None and float(prev.get("proj", 0.0)) >= float(o.player.projection or 0.0):
                continue
            rows[str(o.player.team)] = {"pw": o.win_probability, "d": d, "mine": bool(o.current),
                                        "name": o.player.name, "why": "; ".join(why),
                                        "proj": float(o.player.projection or 0.0)}
        out[pos] = rows
    return out


def _stream_note(report: MatchupReport, player) -> str:
    """This week's P(win) with a D/ST or kicker pickup, against the current one."""
    opts = report.streams.get(player.position) or []
    mine = next((o for o in opts if o.current), None)
    this = next((o for o in opts if o.player.player_id == player.player_id), None)
    if mine is None or this is None:
        return ""
    return (f"P(win) this week {this.win_probability:.1%} against {mine.win_probability:.1%} "
            f"with {mine.player.name}")


def _pickups(report: MatchupReport) -> str:
    """Free agents who raise this week's P(win), with the season cost of the move."""
    if report.optimisation.opponent is None:
        return ""
    head = ("<h3>Pickups for this matchup</h3>"
            '<details><summary>How these are scored</summary>'
            '<p class="sub">Every free agent who could start for you this week, added to your roster with '
            "your best lineup rebuilt around him and scored against your opponent on the same simulated "
            "games as your lineup as it stands -- the chance you win this week with him, against without. "
            "Anyone listed was then added for real in that simulation, his drop gone and the lineup chosen again "
            "by the rule that sets yours, and still started. "
            "The title columns are the whole move in points of P(title), on the season simulation: "
            "<b>Wk</b> is this week's win -- the P(win) gain times what this game swings your title odds; "
            "<b>Rest</b> is every week after, his value less that of the player you drop; <b>Net</b> is "
            "the two together, less the waiver priority a claim spends. The verdict goes on Net: a pickup "
            "that wins this week can still cost more later than it gains now. If he is on waivers, the "
            "claim has to clear before his game.</p></details>")
    head += _weak_starters(report)
    if not report.pickups:
        near = getattr(report, "pickup_near", None) or []
        closest = ""
        if near:
            closest = " Closest: " + "; ".join(
                f"{_e(o.player.name)} ({_e(o.player.position)}, {(o.player.projection or 0):.1f} this week"
                + (f", {_e(o.moves_text)}" if o.changes or getattr(o, "cover", None) is not None else "") + f"): {o.gain * 100:+.1f}"
                + ("" if getattr(o, "holds", True) else ", but he loses the spot once the move is made")
                for o in near) + " points of P(win)."
        locked = sum(1 for p in report.snapshot.free_agents if p.locked and p.position in ("QB", "RB", "WR", "TE"))
        played = (f" Free agents whose games have kicked off ({locked}) can no longer help this week."
                  if locked else "")
        return head + (f'<p class="sub"><b>No free agent raises your chance of winning this week.</b>{closest}{played}</p>')
    rows = []
    for o in report.pickups:
        p = o.player
        cells = "".join(f"<td>{v * 100:+.2f}</td>" if v is not None else "<td class='opp'>--</td>"
                        for v in (o.week_title, o.rest_title, o.title_net))
        vs = f"{o.gain * 100:+.1f}" + ("" if o.clear else "*")
        why = [_pickup_verdict(o)] if o.title_net is not None else []
        if o.changes or getattr(o, "cover", None) is not None:
            why.append(_e(o.moves_text))
        if o.drop is not None:
            why.append(f"drop {_e(o.drop.name)}")
        if getattr(o, "rival_note", ""):
            why.append(_e(o.rival_note))
        if p.signals:
            why.append(_e(p.signals[0]))
        rows.append(
            f"<tr><td class='unit'>{face(p)}{_e(p.name)}{trend(p)}</td><td>{pos_chip(p.position)} {_e(p.team or '')}</td>"
            f"<td>{_e(p.nfl_opponent or '')}</td><td>{(p.projection or 0):.1f}</td>"
            f"<td>{o.win_probability:.1%}</td><td>{vs}</td>{cells}</tr>"
            f"<tr><td class='why' colspan='9'>&#8627; {'; '.join(why)}</td></tr>")
    base = report.pickups[0].base
    return (head + '<div class="scroll"><table><thead><tr><th class="unit">Player</th><th>Pos</th><th>Opp</th>'
            "<th>Proj</th><th>P(win)</th><th>vs now</th><th>Wk</th><th>Rest</th><th>Net</th></tr></thead>"
            f"<tbody>{''.join(rows)}</tbody></table></div>"
            f'<p class="sub">Your best lineup as it stands: {base:.1%} on the same games. '
            "* within the simulation's noise. Title columns in points of P(title).</p>")


def _streamers(report: MatchupReport) -> str:
    """Who is available and better than who you have right now, at every
    position: free agents who would start, defences and kickers, each beside
    the player he replaces, best for this week first."""
    from .unit_drift import stream_edge

    opt = report.optimisation
    if opt.opponent is None:
        return ""
    rows = []
    for o in report.pickups:
        if not o.clear:
            continue
        over = [b.name for _slot, b, _s in o.changes if b is not None]
        gone = f"drop {_e(o.drop.name)}" if o.drop is not None else "open roster spot"
        who = (f"over {_e(' and '.join(over))}" if over else f"cover for {_e(o.cover.name)}"
               if o.cover is not None else "in an open slot")
        rows.append((o.gain, o.player, who, gone, o.win_probability, o.title_net))
    for pos in ("DST", "K"):
        opts = report.streams.get(pos) or []
        mine = next((o for o in opts if o.current), None)
        if mine is None or mine.player.actual_points is not None:
            continue
        better = [o for o in opts if not o.current and not o.player.is_out and any(stream_edge(o, mine))]
        if not better:
            continue
        best = max(better, key=lambda o: o.win_probability)
        empty = mine.player.player_id.startswith("__empty_")
        rows.append((best.win_probability - mine.win_probability, best.player,
                     "in an empty slot" if empty else f"over {_e(mine.player.name)}",
                     "needs a roster spot" if empty else f"drop {_e(mine.player.name)}", best.win_probability, None))
    now = opt.best_win.win_probability
    head = ("<h2>Better than who you have</h2>"
            f'<p class="sub">Your best lineup as it stands wins this week <b>{now:.1%}</b> of the time. ')
    if not rows:
        return (head + "Nobody available clearly beats a player you would start: no free agent, defence or "
                "kicker. The closest are below.</p>")
    rows.sort(key=lambda r: -r[0])
    body = "".join(
        f"<tr><td class='unit'>{face(p)}{pos_chip(p.position)} <b>{_e(p.name)}</b>{trend(p)}"
        f"<div class='why'>{who}; {gone} &middot; projected {(p.projection or 0):.1f} &middot; P(win) {win:.1%}</div></td>"
        f"<td><span class='delta'>{gain * 100:+.1f}</span></td>"
        + (f"<td>{net * 100:+.2f}</td>" if net is not None else "<td class='opp'>--</td>") + "</tr>"
        for gain, p, who, gone, win, net in rows)
    return (head + "Each player here was put on your roster in that same simulation, in place of the one named, "
            "and wins you more of the same games. Make one move, then refresh: they do not add up.</p>"
            '<div class="scroll"><table class="beat-table"><thead><tr><th class="unit">Player</th><th>P(win)</th>'
            f"<th>Title</th></tr></thead><tbody>{body}</tbody></table></div>"
            '<p class="sub">P(win) is the change this week, in points. Title is the whole move in points of P(title), the drop and later weeks included; '
            "a minus means he helps this week and costs more later. Defences and kickers are for this week only. "
            "A refresh can still change the call when projections, injuries or betting lines move.</p>")


def _pickup_verdict(o) -> str:
    """Claim, toss-up or pass on the net title odds of the whole move."""
    from .title_moves import MIN_GAIN

    net, bar = o.title_net, max(MIN_GAIN, 2.0 * o.title_noise)
    claim = "claim him" if o.player.on_waivers is not False else "add him"
    if net >= bar:
        word = f"<b>{claim}</b>"
    elif net <= -bar:
        word = "<b>pass</b>"
    else:
        word = "<b>toss-up</b>"
    bits = []
    wk, rest = o.week_title, o.rest_title
    if wk is not None and rest is not None:
        if wk > 0 and rest < 0:
            bits.append("this week's win is worth more than the season you give up" if net > 0
                        else "helps this week, costs more later")
        elif wk > 0 and rest > 0:
            bits.append("helps this week and after")
    if o.claim_cost > 0:
        bits.append(f"after {o.claim_cost * 100:.2f} for the waiver priority")
    if o.title_noise:
        bits.append(f"&plusmn;{2 * o.title_noise * 100:.2f} simulation noise")
    return word + (f" ({', '.join(_e(b) if '&' not in b else b for b in bits)})" if bits else "")


def _weak_starters(report: MatchupReport) -> str:
    """Your starters a free agent out-projects this week, and by whom."""
    from .lineup import _eligible

    fa = [p for p in report.snapshot.free_agents
          if p.position in ("QB", "RB", "WR", "TE") and p.team and not p.is_out and not p.locked
          and not p.unsigned and p.projection is not None]
    weak = []
    # A questionable starter with a late-swap plan is covered: his discounted projection
    # is not what the slot scores (the fallback card says who takes it).
    covered = {f.starter.player_id for f in (getattr(report.optimisation, "fallbacks", None) or []) if f.options}
    for slot, p in report.optimisation.best_win.flat():
        if p.locked or p.actual_points is not None or p.position not in ("QB", "RB", "WR", "TE") \
                or p.player_id in covered:
            continue
        better = sorted((f for f in fa if _eligible(f, slot) and f.week_value > p.week_value),
                        key=lambda f: -f.week_value)
        if better:
            weak.append((slot, p, better))
    starters = sum(1 for _s, p in report.optimisation.best_win.flat() if p.position in ("QB", "RB", "WR", "TE"))
    if not weak:
        return (f'<p class="sub"><b>None of your {starters} starters</b> projects below a free agent or waiver player '
                "who could take his spot this week.</p>")
    items = "".join(
        f"<li><b>{_e(p.name)}</b> ({_e(slot)}, {p.week_value:.1f}): "
        + ", ".join(f"{_e(f.name)} {f.week_value:.1f}" for f in better[:3])
        + (f" and {len(better) - 3} more" if len(better) > 3 else "") + "</li>"
        for slot, p, better in weak)
    n = len(weak)
    return (f'<p class="sub"><b>{n} of your {starters} starters</b> project{"s" if n == 1 else ""} below a '
            f'free agent or waiver player who could take {"his" if n == 1 else "their"} spot this week:</p><ul class="sub">{items}</ul>')


def _streams(report: MatchupReport) -> str:
    """D/ST and kickers ranked by what they do to *this* week's P(win)."""
    from . import unit_drift
    from ..teams import normalize_team

    blocks = []
    for pos, label in (("DST", "Defence"), ("K", "Kicker")):
        opts = report.streams.get(pos) or []
        if len(opts) < 2:
            continue
        mine = next((o for o in opts if o.current), None)
        shown = opts[:5] + ([mine] if mine is not None and mine not in opts[:5] else [])
        rows = []
        for o in shown:
            delta = (o.win_probability - mine.win_probability) * 100 if mine else 0.0
            vs = "yours" if o.current else ("&asymp; same" if abs(delta) < 0.5 else f"{delta:+.1f}")
            links = f"<tr><td class='why' colspan='7'>&#8627; {_e('; '.join(o.links[:2]))}</td></tr>" if o.links else ""
            span = (f"{max(o.low, 0):.0f}&ndash;{o.high:.0f}{range_bar(o.low, o.high)}"
                    if o.low is not None and o.high is not None else "--")
            # Worth a swap only for a point of projection: smaller gaps reshuffle all week with nothing changed.
            gap = float(o.player.projection or 0.0) - float(mine.player.projection or 0.0) if mine else 0.0
            win_gap = (o.win_probability - mine.win_probability) * 100 if mine else 0.0
            # Also worth it when the win chance (what the lineup simulation maximises, with its correlations) is
            # ahead by more than half a point and twice its noise, even if the projection is not.
            by_points, real_win = unit_drift.stream_edge(o, mine) if mine else (False, False)
            move = ("&ndash;" if o.current else f"+{gap:.1f}: worth it" if by_points
                    else f"+{win_gap:.1f} win chance: worth it" if real_win else "same tier")
            moved = unit_drift.note((getattr(report, "unit_drift", None) or {}).get(
                f"{pos}:{normalize_team(o.player.team or '')}"), pos)
            why = (f"<tr><td class='why' colspan='7'>&#8627; {_e(moved)}</td></tr>" if moved else "")
            rows.append(
                f"<tr><td class='unit'>{face(o.player)}{_e(o.player.name)}</td><td>{_e(o.player.nfl_opponent or '')}</td>"
                f"<td>{(o.player.projection or 0):.1f}</td><td>{span}</td>"
                f"<td>{o.win_probability:.1%}</td><td>{vs}</td><td>{move}</td></tr>{why}{links}")
        blocks.append(
            f"<p class='sub'><strong>{label}</strong></p>"
            '<div class="scroll"><table><thead><tr><th class="unit">Unit</th><th>Opp</th><th>Proj</th>'
            f"<th>Range</th><th>P(win)</th><th>vs yours</th><th>Move?</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div>")
    if not blocks:
        return ""
    return ("<h3>Best D/ST and K for this matchup</h3>"
            '<p class="sub">Free agents and your own, each swapped into your recommended lineup and '
            "scored against your opponent on the same correlated simulations. A defence facing your own "
            "quarterback hedges him: that steadies your score, which helps when you are favoured and "
            "hurts when you are not. Gaps under half a point are noise. Range is the 15th to 85th "
            "percentile of the unit's simulated score: a defence's floor is often a point or two, so a "
            "high ceiling with a low floor is a boom-or-bust pick. <b>Move?</b> A swap is worth it only for a full "
            "point of projection, or a win-chance edge over half a point that is beyond the simulation's noise (the "
            "projection ignores how a unit's score ties to your players): the top units sit within a point of "
            "each other and reshuffle with every refresh as the game lines move, so a smaller gap is the same "
            "tier, and a drop can be claimed by someone else.</p>"
            + "".join(blocks))


def _lottery(snapshot: LeagueSnapshot, cfg: Config) -> str:
    """Tickets for each kickoff window still to come, and what to drop."""
    from .lottery import enabled, lottery_tickets

    if not enabled(snapshot, cfg):
        return ""
    try:
        windows = lottery_tickets(snapshot, cfg)
    except Exception:  # noqa: BLE001 - a bonus section never blocks the page
        return ""
    if not windows:
        return ""
    blocks = []
    for w in windows:
        rows = "".join(
            f"<tr><td class='unit'>{face(t.player)}{_e(t.player.name)}</td><td>{pos_chip(t.player.position)}</td>"
            f"<td>{_e(t.player.team or '')}</td><td>{(t.player.projection or 0):.1f}</td>"
            f"<td>{t.p_keep:.0%}</td></tr>"
            f"<tr><td class='why' colspan='5'>&#8627; {_e('; '.join(t.reasons))}</td></tr>"
            for t in w.tickets)
        blocks.append(
            f"<p class='sub'><strong>{_e(w.label)}</strong></p>"
            '<div class="scroll"><table><thead><tr><th class="unit">Player</th><th>Pos</th><th>Tm</th>'
            f"<th>Proj</th><th>Keep?</th></tr></thead><tbody>{rows}</tbody></table></div>")
    watch = drop_watch(snapshot, n=3)
    drops = ""
    if watch:
        drops = ('<p class="sub">Cheapest spots to open for the rotation: '
                 + ", ".join(f"{_e(p.name)} ({(p.ros_value or 0):.1f} a game rest of season)" for p in watch)
                 + ".</p>")
    return (
        "<h3>Game-time lottery tickets</h3>"
        '<p class="sub">Pick one up before each kickoff; keep him if the game changes his value, '
        "otherwise drop him once his game has started and grab the next window's ticket. "
        f"<em>Keep?</em> is the chance he gives you a reason to hold him: a top-{len(snapshot.teams)} week "
        "at his position (the bar measured from 2021-2025), "
        "or the lead back ahead of him going down (they miss the next game 8.5% of the time). "
        "A big game without more opportunity behind it often fades, so treat it as a look, not a lock.</p>"
        + "".join(blocks) + drops)


def pair_slots(mine: dict, theirs: dict) -> list[tuple[str, object, object]]:
    """(slot, your starter, theirs) in your lineup's slot order, each slot's
    players paired best against best (as FantasyPros' matchup page does)."""
    out = []
    for slot in list(mine) + [sl for sl in theirs if sl not in mine]:
        a = sorted(mine.get(slot, []), key=lambda q: -q.week_value)
        b = sorted(theirs.get(slot, []), key=lambda q: -q.week_value)
        for i in range(max(len(a), len(b))):
            out.append((slot, a[i] if i < len(a) else None, b[i] if i < len(b) else None))
    return out


def _kick_et(p) -> str:
    """Kickoff in US Eastern time, "Sun 8:20 PM"."""
    from datetime import datetime
    from zoneinfo import ZoneInfo

    try:
        k = datetime.fromisoformat(p.kickoff).astimezone(ZoneInfo("America/New_York"))
    except (TypeError, ValueError):
        return ""
    return k.strftime("%a %-I:%M %p")


def _head_to_head(report: MatchupReport) -> str:
    """Your recommended starters against your opponent's, slot by slot, with
    a check by the higher projection (or the higher score once played)."""
    opt = report.optimisation
    if opt.opponent is None:
        return ""
    tick = ' <span class="h2h-win" title="higher">&#10003;</span>'

    def cell(q, win: bool) -> str:
        if q is None:
            return "<td class='opp'>--</td><td></td>"
        tag = " <span class='opp'>final</span>" if q.actual_points is not None else (
            f" <span class='opp'>{_e(short_status(q.status))}</span>" if q.status else "")
        pts = f"{q.actual_points:.2f}" if q.actual_points is not None else f"{q.week_value:.1f}"
        parts = q.name.split()
        short = f"{parts[0][0]}. {' '.join(parts[1:])}" if len(parts) > 1 and q.position != "DST" else q.name
        return (f"<td class='unit' title='{_e(q.name)}'>{_e(short)}{tag}</td>"
                f"<td class='h2h-pts'>{pts}{tick if win else ''}</td>")

    rows = []
    for slot, a, b in pair_slots(opt.best_win.starters, opt.opponent.starters):
        va = a.week_value if a is not None else 0.0
        vb = b.week_value if b is not None else 0.0
        rows.append(f"<tr><td class='slot-c'>{_e(slot)}</td>{cell(a, va > vb)}{cell(b, vb > va)}</tr>")
    me, them = opt.best_win.expected, opt.opponent.expected
    rows.append(f"<tr class='h2h-total'><td></td><td class='unit'><b>You</b></td>"
                f"<td class='h2h-pts'><b>{me:.1f}</b>{tick if me > them else ''}</td>"
                f"<td class='unit'><b>{_e(report.opponent_name or 'Them')}</b></td>"
                f"<td class='h2h-pts'><b>{them:.1f}</b>{tick if them > me else ''}</td></tr>")
    notes = ""
    if opt.opp_notes:
        notes += ('<p class="sub">Their lineup as priced: ' + "; ".join(_e(n) for n in opt.opp_notes)
                  + ". A questionable starter of theirs who sits is replaced from their bench too.</p>")
    if opt.opp_bench:
        bench = ", ".join(f"{_e(q.name)} {_e(q.position)} {q.week_value:.1f}" for q in opt.opp_bench[:8])
        notes += f'<details><summary>Their bench</summary><p class="sub">{bench}</p></details>'
    return ("<h3>Head to head</h3>"
            '<table class="h2h-table"><thead><tr><th></th><th class="unit">You</th>'
            '<th class="h2h-pts">Proj</th><th class="unit">Them</th><th class="h2h-pts">Proj</th></tr></thead>'
            f"<tbody>{''.join(rows)}</tbody></table>{notes}")


def _flex_note(opt) -> str:
    if not opt.flex_moves:
        return ""
    bits = [f"put {_e(y.name)} in {_e(fs)} and {_e(x.name)} at {_e(sl)}: {_e(y.name)} plays latest "
            f"({_e(_kick_et(y))} ET), so the flex stays open for a late swap"
            for fs, y, sl, x in opt.flex_moves]
    return '<p class="sub"><b>Slot order:</b> ' + "; ".join(bits) + ".</p>"


def _proj_cell(p) -> str:
    """The projection, and for an injury tag what he projects if he plays. A
    final score shows to the hundredth, as leagues score (a quarterback's
    0.04 a passing yard is never a round tenth)."""
    cell = f"{p.week_value:.2f}" if p.actual_points is not None else f"{p.week_value:.1f}"
    q = p.play_probability
    if p.actual_points is None and 0 < q < 1 and p.projection:
        # On its own line, so a narrow column does not cut it off.
        cell += (f'<span class="ifplays">{p.projection / q:.1f} if he plays, '
                 f"{q:.0%}</span>")
    return cell


def _bench_reason(p, opt) -> str:
    """Why a benched player sits when he projects more than a starter whose
    slot he could fill; empty when he simply projects less."""
    from .lineup import _eligible

    if p.in_ir_slot:
        return "in an IR slot"
    lower = [q for slot, q in opt.best_win.flat() if _eligible(p, slot) and q.week_value < p.week_value]
    if not lower:
        return ""
    if p.locked:
        return "his game has started, so he cannot be moved in"
    if p.on_bye:
        return "on bye"
    if p.is_out:
        return f"listed {p.status.lower() or 'out'}"
    if p.player_id in opt.bench_reasons:
        return opt.bench_reasons[p.player_id]
    q = min(lower, key=lambda x: x.week_value)
    if q.locked:
        done = "scored" if q.actual_points is not None else "is playing, at"
        return (f"projects more than {q.name} ({done} {q.week_value:.1f}), but {q.name}'s game has started, "
                "so his slot is locked: the swap could only have been made before his kickoff")
    return ""


def _bench(snapshot: LeagueSnapshot, opt, has_vegas: bool) -> str:
    """Everyone not in the recommended lineup, with the same numbers."""
    starting = opt.best_win.player_ids
    bench = [p for p in snapshot.my_team.roster if p.player_id not in starting]
    if not bench:
        return ""
    bench.sort(key=lambda p: (p.in_ir_slot, -p.week_value))
    rows = []
    for p in bench:
        tag = ""
        if p.actual_points is not None:
            tag = ' <span class="opp">final</span>'
        elif p.status:
            tag = f' <span class="opp">{_e(short_status(p.status))}</span>'
        vegas = ""
        if has_vegas:
            vegas = (f"<td>{p.vegas_points:.1f}</td>" if p.vegas_points is not None
                     else '<td class="opp">--</td>')
        lo, hi = opt.ranges.get(p.player_id, (None, None))
        spread = ("scored" if p.actual_points is not None
                  else f"{lo:.0f}&ndash;{hi:.0f}{range_bar(lo, hi)}{_ceiling(opt, p)}" if lo is not None else "--")
        why = _bench_reason(p, opt)
        rows.append(
            f"<tr><td class='unit'>{face(p)}{_e(p.name)}{tag}</td><td>{pos_chip(p.position)}</td>"
            f"<td>{_e(p.team or '--')}</td><td>{_proj_cell(p)}</td>{vegas}<td>{spread}</td></tr>"
            + (f"<tr><td class='why' colspan='{6 if has_vegas else 5}'>&#8627; {_e(why)}</td></tr>" if why else "")
        )
    vegas_head = "<th>Vegas</th>" if has_vegas else ""
    return ("<h3>Bench</h3>"
            '<div class="scroll"><table class="bench-table"><thead><tr><th class="unit">Player</th><th>Pos</th><th>Tm</th>'
            f"<th>Proj</th>{vegas_head}<th>Range</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div>")


def _refresh_link() -> str:
    """A link to the workflow's Run button. A static page cannot start a
    workflow itself without shipping a token, so it opens GitHub, where the
    default job, ``refresh``, re-syncs both leagues without spending Odds API
    credits."""
    repo = os.environ.get("GITHUB_REPOSITORY", "").strip()
    if not repo:
        return ""
    url = f"https://github.com/{repo}/actions/workflows/weekly.yml"
    return (f' &middot; <a href="{_e(url)}" title="Opens GitHub: tap Run workflow, job refresh '
            '(no Odds API credits). Takes about two minutes.">&#8635; refresh</a>')


def _compare_lineups(opt) -> str:
    """As set, best P(win) and most points, side by side (no script needed)."""
    rows = []
    options = [("As set", opt.current), ("Best P(win)", opt.best_win), ("Most points", opt.best_ev)]
    for label, lu in options:
        if lu is None:
            continue
        rows.append(f"<tr><td class='unit'>{label}</td><td>{_pct(lu.win_probability)}</td>"
                    f"<td>{lu.expected:.1f}</td></tr>")
    return ('<div class="scroll"><table><thead><tr><th class="unit">Lineup</th><th>P(win)</th>'
            f"<th>Projected</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div>")


def _b64(values: np.ndarray) -> str:
    """Scores in tenths of a point as little-endian int16, base64."""
    return base64.b64encode(np.round(values * 10).clip(-32000, 32000).astype("<i2").tobytes()).decode()


def _b64_bits(flags: np.ndarray) -> str:
    """True/false per simulated week, eight to a byte (lowest bit first), base64."""
    return base64.b64encode(np.packbits(np.asarray(flags, dtype=bool), bitorder="little").tobytes()).decode()


def _editor_data(snapshot: LeagueSnapshot, opt) -> dict | None:
    """What :func:`_editor` carries: your players, their simulated scores, the
    opponent's totals and the preset lineups."""
    from .lineup import _eligible, _in_time, _kick, win_shrink

    if opt is None or opt.samples is None or not opt.sample_ids or opt.opp_samples is None:
        return None
    by_id = {p.player_id: p for p in snapshot.my_team.roster}
    players = [by_id[i] for i in opt.sample_ids if i in by_id]
    if len(players) != len(opt.sample_ids):
        return None
    idx = {p.player_id: k for k, p in enumerate(players)}
    slots = [slot for slot, n in snapshot.starting_slots.items() for _ in range(n)]

    def preset(lu) -> list[int]:
        if lu is None:
            return []
        pools = {slot: [idx[p.player_id] for p in ps if p.player_id in idx] for slot, ps in lu.starters.items()}
        return [pools.get(slot, []).pop(0) if pools.get(slot) else -1 for slot in slots]

    # Late swaps, as the optimiser counts them (lineup.swap_plan): where a
    # questionable starter sits, the best bench player eligible for his slot
    # whose own game has not started takes his place, one cover per starter.
    # Per questionable player: his sit draws, and per slot the roster players
    # who could cover him, best first (free agents and flex reshuffles are not
    # in the browser's copy).
    sits = getattr(opt, "sample_sits", None)
    cover, sit_cols = {}, {}
    if sits is not None and len(sits):
        ranked = sorted(players, key=lambda p: -p.week_value)
        for i, x in enumerate(players):
            q = float(x.play_probability if x.play_probability is not None else 1.0)
            kx = _kick(x)
            col = np.asarray(sits[:, i], dtype=bool)
            if x.locked or q >= 1.0 or q <= 0.0 or kx is None or not col.any():
                continue
            per = {slot: [idx[c.player_id] for c in ranked if c is not x and not c.locked and not c.in_ir_slot
                          and _in_time(c, kx) and _eligible(c, slot)] for slot in dict.fromkeys(slots)}
            if any(per.values()):
                cover[i] = per
                sit_cols[i] = _b64_bits(col)
    return {
        "slots": slots, "cover": cover, "sits": sit_cols,
        "players": [{
            "n": p.name, "pos": p.position, "tm": p.team or "", "p": round(p.week_value, 1),
            "el": [s for s in dict.fromkeys(slots) if _eligible(p, s)],
            "l": bool(p.locked), "f": p.actual_points is not None,
            "st": p.slot if p.starting else "",
        } for p in players],
        "presets": {"set": preset(opt.current), "win": preset(opt.best_win), "pts": preset(opt.best_ev)},
        "m": len(players), "n": int(opt.samples.shape[0]), "k": win_shrink(),
        "s": _b64(np.asarray(opt.samples, dtype=float)), "o": _b64(np.asarray(opt.opp_samples, dtype=float)),
    }


def _editor(snapshot: LeagueSnapshot, opt, key: str = "", first=None) -> str:
    """Try any lineup by hand and see P(win) and the projection move.

    The page carries a slice of the same simulation that chose the lineup
    (5,000 draws of your players and your opponent's total), so a lineup
    scored here is scored exactly as the optimiser scored it, just with
    fewer draws. Players whose game has kicked off cannot be moved.

    ``first``: the optimisation behind the editor already on the page with no
    ``key``. What the two share (your players' draws, most of the size) is
    left out here and read from that one.
    """
    data = _editor_data(snapshot, opt)
    if data is None:
        return ""
    uid = f"ed-{_e(snapshot.profile)}{key}"
    before = _editor_data(snapshot, first) if first is not None and key else None
    if before is not None:
        data = {"like": f"ed-{snapshot.profile}", **{k: v for k, v in data.items() if v != before[k]}}
    # Inside a script element "</" would end it early.
    payload = json.dumps(data, separators=(",", ":")).replace("</", "<\\/")
    return (
        f'<details class="card" id="{uid}"><summary><strong>Try a lineup</strong> '
        '<span class="opp">pick any starters and see P(win) and points change</span></summary>'
        '<div class="ed-buttons">'
        '<button type="button" data-p="set">As set</button>'
        '<button type="button" data-p="win">Best P(win)</button>'
        '<button type="button" data-p="pts">Most points</button></div>'
        '<div class="scroll"><table><tbody class="ed-rows"></tbody></table></div>'
        '<p class="ed-out sub"></p>'
        f'<script type="application/json" class="ed-data">{payload}</script>'
        f"<script>{_EDITOR_JS.replace('__UID__', uid)}</script>"
        "</details>"
    )


_EDITOR_JS = r"""
(function(){
var root=document.getElementById('__UID__');if(!root)return;
// Set up when it is first opened: decoding the simulated weeks is most of what the page would do on load.
if(root.open)start();else root.addEventListener('toggle',start,{once:true});
function start(){
function read(el){return JSON.parse(el.querySelector('.ed-data').textContent);}
var D=read(root);
if(D.like){var B=read(document.getElementById(D.like));Object.keys(B).forEach(function(k){if(!(k in D))D[k]=B[k];});}
function dec(b){var s=atob(b),u=new Uint8Array(s.length);for(var i=0;i<s.length;i++)u[i]=s.charCodeAt(i);return new Int16Array(u.buffer);}
var S=dec(D.s),O=dec(D.o),m=D.m,n=D.n,body=root.querySelector('.ed-rows'),out=root.querySelector('.ed-out'),sel=[];
var base=null;
body.textContent='';                       // put back after viewing another team: drawn already
D.slots.forEach(function(slot,k){
  var tr=document.createElement('tr'),td=document.createElement('td'),td2=document.createElement('td'),s=document.createElement('select');
  td.textContent=slot;
  var fixed=-1;D.players.forEach(function(p,i){if(p.l&&p.st===slot&&D.presets.set.indexOf(i)===k)fixed=i;});
  var o=document.createElement('option');o.value=-1;o.textContent='(empty)';s.appendChild(o);
  D.players.forEach(function(p,i){
    if(p.el.indexOf(slot)<0)return;
    if(p.l&&i!==fixed)return;
    var op=document.createElement('option');op.value=i;
    op.textContent=p.n+' '+p.pos+' '+p.tm+' ('+p.p.toFixed(1)+(p.f?' final':'')+')';s.appendChild(op);});
  if(fixed>=0){s.value=fixed;s.disabled=true;}
  s.addEventListener('change',calc);sel.push(s);td2.appendChild(s);tr.appendChild(td);tr.appendChild(td2);body.appendChild(tr);});
// P(win) as drawn, calibrated as the optimiser's is (lineup.calibrated).
function ncdf(x){var t=1/(1+0.2316419*Math.abs(x)),d=0.3989423*Math.exp(-x*x/2),p=d*t*(0.3193815+t*(-0.3565638+t*(1.781478+t*(-1.821256+t*1.330274))));return x>0?1-p:p;}
function nppf(p){var a=[-39.69683,220.9461,-275.9285,138.3578,-30.66480,2.506628],b=[-54.47610,161.5858,-155.6990,66.80131,-13.28068],c=[-0.007784894,-0.3223964,-2.400758,-2.549733,4.374664,2.938164],e=[0.007784696,0.3224671,2.445134,3.754409],q,r;
 if(p<0.02425){q=Math.sqrt(-2*Math.log(p));return(((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5])/((((e[0]*q+e[1])*q+e[2])*q+e[3])*q+1);}
 if(p>1-0.02425){q=Math.sqrt(-2*Math.log(1-p));return-(((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5])/((((e[0]*q+e[1])*q+e[2])*q+e[3])*q+1);}
 q=p-0.5;r=q*q;return(((((a[0]*r+a[1])*r+a[2])*r+a[3])*r+a[4])*r+a[5])*q/(((((b[0]*r+b[1])*r+b[2])*r+b[3])*r+b[4])*r+1);}
function cal(p){p=Math.min(Math.max(p,1e-6),1-1e-6);return D.k?ncdf(D.k*nppf(p)):p;}
function bits(b){var s=atob(b),u=new Uint8Array(n);for(var r=0;r<n;r++)u[r]=(s.charCodeAt(r>>3)>>(r&7))&1;return u;}
var SIT={};Object.keys(D.sits||{}).forEach(function(i){SIT[i]=bits(D.sits[i]);});
// Each questionable starter's cover in this lineup: the first eligible bench player not already starting or covering.
function covers(ch,slotOf){var used={},out=[];ch.forEach(function(i){used[i]=1;});
  ch.forEach(function(i){var c=D.cover&&D.cover[i];if(!c)return;var l=c[slotOf[i]]||[];
    for(var k=0;k<l.length;k++){if(!used[l[k]]){used[l[k]]=1;out.push([i,l[k]]);break;}}});return out;}
function score(ch,slotOf){var cv=covers(ch,slotOf||{}),w=0;for(var r=0;r<n;r++){var t=0,o=r*m;for(var j=0;j<ch.length;j++)t+=S[o+ch[j]];
  for(var c=0;c<cv.length;c++)if(SIT[cv[c][0]][r])t+=S[o+cv[c][1]];w+=t>O[r]?1:(t===O[r]?0.5:0);}return cal(w/n);}
function calc(){
  var ch=[],seen={},dup=false,pts=0,slotOf={};
  sel.forEach(function(s,k){var v=+s.value;if(v<0)return;if(seen[v])dup=true;seen[v]=1;ch.push(v);slotOf[v]=D.slots[k];pts+=D.players[v].p;});
  if(dup){out.textContent='A player is picked twice.';return;}
  var p=score(ch,slotOf),txt='P(win) '+(p*100).toFixed(1)+'%  ·  projected '+pts.toFixed(1);
  if(base!==null)txt+='  ('+((p-base)*100>=0?'+':'')+((p-base)*100).toFixed(1)+' vs best P(win))';
  out.textContent=txt+'  —  from '+n.toLocaleString()+' of the simulated weeks, so ±0.7; a questionable starter who sits is replaced from your bench, as the recommendation counts it (a free-agent cover is not).';}
function load(k){var pr=D.presets[k]||[];sel.forEach(function(s,i){if(!s.disabled)s.value=(pr[i]===undefined?-1:pr[i]);});calc();}
root.querySelectorAll('button[data-p]').forEach(function(b){b.addEventListener('click',function(){load(b.getAttribute('data-p'));});});
var bw=[],bs={};D.presets.win.forEach(function(v,k){if(v>=0){bw.push(v);bs[v]=D.slots[k];}});base=score(bw,bs);
load('set');
}
})();
"""


def _vegas_section(snapshot, opt, cfg: Config, report=None) -> str:
    """What the sportsbooks would start, and where they disagree with us."""
    from .vegas import disagreements, vegas_lineup

    market = vegas_lineup(snapshot, cfg)
    ours = opt.best_win.player_ids
    theirs = market.player_ids
    decisive = set(ours) | set(theirs)
    bits = []
    # Books post a game's props a day or two out, so early in the week most of
    # the slate has no prices yet. Saying so beats a column of dashes.
    if report is not None and report.eligible:
        covered = report.matched_startable
        if covered < report.eligible:
            bits.append(
                f"The books have priced {covered} of your {report.eligible} startable "
                "players so far; the rest fill in as their games approach."
            )
    swaps = [p for _s, p in market.flat() if p.player_id not in ours]
    benched = [p for _s, p in opt.best_win.flat() if p.player_id not in theirs]
    if swaps:
        pairs = ", ".join(
            f"{_e(a.name)} over {_e(b.name)}" for a, b in zip(swaps, benched)
        )
        bits.append(f"The sportsbook numbers would start {pairs}.")
    else:
        bits.append("The sportsbook numbers would start the same lineup.")
    gaps = disagreements(snapshot, 3, among=decisive)
    if gaps:
        detail = ", ".join(
            f"{_e(p.name)} {'+' if d > 0 else ''}{d:.1f}" for p, d in gaps
        )
        bits.append(f"Biggest disagreements (market minus ours): {detail}.")
    credits = getattr(snapshot, "_vegas_credits", None)
    if credits is not None:
        bits.append(f"Odds API credits left: {credits}.")
    return f'<p class="sub">{" ".join(bits)}</p>'


def _weight_basis(games: int, need: int) -> str:
    return (f"measured on {games} graded games" if games >= need
            else f"a starting weight until {need} games are graded, {games} so far")


def _sources(snapshot, cfg: Config) -> str:
    """Where this week's projections come from, with what weight, and what
    else uses them -- so a missing source is said, not silently dropped."""
    weights = getattr(snapshot, "_week_weights", None)
    if weights is None:
        return ""
    from ..data import fantasypros as fp

    pconf = cfg.odds.get("props") or {}
    fconf = fp.conf(cfg)
    roster = [p for p in snapshot.my_team.roster if p.position not in ("K", "DST") and not p.in_ir_slot]
    platform = {"espn": "ESPN", "yahoo": "Yahoo"}.get(snapshot.platform, snapshot.platform.upper())
    w_plat, plat_games = getattr(snapshot, "_platform_weight",
                                 (float(cfg.raw["roster"].get("platform_projection_weight", 0.5)), 0))
    priced = sum(1 for p in roster if p.market_weight > 0)
    expert = sum(1 for p in roster if p.consensus_weight > 0)
    plat_need = int(cfg.raw["roster"].get("platform_weight_min_games", 150))
    items = [f"<li>our model and {_e(platform)}'s projection, {1 - w_plat:.0%} and {w_plat:.0%}, "
             f"{_weight_basis(plat_games, plat_need)};</li>"]
    if priced:
        items.append(f"<li>the betting market's implied points, <b>{weights.market:.0%}</b> where books priced him "
                     f"(less when only one or two did; {priced} of your {len(roster)} players this week), "
                     f"{_weight_basis(weights.market_games, int(pconf.get('blend_min_games', 150)))};</li>")
    else:
        items.append(f"<li>the betting market's implied points, <b>{weights.market:.0%}</b> where books price him "
                     "-- <b>none in this week's numbers yet</b>: books post a game's props a day or two before "
                     "kickoff, the Sunday-morning run buys them, and a refresh spends no credits, so it uses only "
                     "props already bought;</li>")
    if expert:
        items.append(f"<li>the FantasyPros consensus projection, <b>{weights.consensus:.0%}</b> "
                     f"({expert} of your {len(roster)} players), "
                     f"{_weight_basis(weights.consensus_games, int(fconf.get('week_min_games', 150)))}.</li>")
    else:
        items.append(f"<li>the FantasyPros consensus projection, <b>{weights.consensus:.0%}</b> "
                     "-- not available this run.</li>")
    season = getattr(snapshot, "_season_weight", None)
    ros = (f" Season values move <b>{season[0]:.0%}</b> of the way toward the FantasyPros rest-of-season "
           f"consensus ({_weight_basis(season[1], int(fconf.get('season_min_games', 150)))}), and every "
           "season-long number uses them." if season else "")
    return (
        "<h3>Where this week's projections come from</h3>"
        f'<p class="sub">Each player\'s number blends, where he has one from each:</p><ul class="sub">'
        f"{''.join(items)}</ul>"
        '<p class="sub">Each weight is the one that would have been most accurate on this season\'s '
        "finished games, pulled toward its starting value until enough are graded. The same numbers "
        "set the lineup, P(win), this week's pickups and streams, and this week's part of every "
        f"title-odds number on the page: waiver adds and drops, trades, the roster.{ros}</p>"
        + ('<p class="sub">Consensus projections and rankings: analysis based on data from '
           '<a href="https://www.fantasypros.com">FantasyPros</a>.</p>' if expert or season else "")
    )


def sync_banner(cfg: Config, snap: LeagueSnapshot) -> str:
    synced = freshness.instant(snap.synced_at)
    expiry = synced + freshness.MAX_AGE
    kickoffs = (freshness.instant(p.kickoff) for p in snap.all_players())
    next_start = min((k for k in kickoffs if k and k > synced), default=None)
    return (
        f'<div class="league-sync" role="status" data-expires="{expiry.isoformat()}" '
        f'data-next="{next_start.isoformat() if next_start else ""}">'
        f'<strong>{_e(cfg.profile_label)} roster sync</strong> '
        f'{freshness.eastern(synced)} &middot; expires {freshness.eastern(expiry)}'
        f'{_refresh_link()}<div class="sync-note"></div></div>'
    )


def paused_panel(cfg: Config, snap: LeagueSnapshot | None, status: dict | None, issue: str) -> dict:
    """Leave public rankings available without giving any roster-dependent advice."""
    last = (f"Last roster sync {freshness.eastern(snap.synced_at)} (week {snap.week})."
            if snap else "No readable roster snapshot.")
    attempt = freshness.eastern((status or {}).get("at"))
    failed = status and status.get("ok") is False
    title = "sync failed" if failed else "team advice paused"
    detail = f" Last attempt {attempt}." if attempt != "unknown" else ""
    banner = (
        f'<div class="notice league-sync" role="alert"><strong>{_e(cfg.profile_label)} {title}</strong>'
        f'<div>{_e(issue)} {_e(last + detail)}</div>'
        '<div>Check your league directly before making moves. Lineups, waiver advice, trades and odds '
        f'return after a successful refresh. Public rankings remain available.{_refresh_link()}</div></div>'
    )
    return {"_freshness": banner, "_blocked": True, "_issue": issue,
            "_sync": snap.synced_at if snap and freshness.instant(snap.synced_at) else None}


#: Breaking news shown open on the hub; the rest sit behind "more".
NEWS_SHOWN = 12
NEWS_MAX = 80


def _news(snapshot: LeagueSnapshot, now=None) -> str:
    """The last two days of news about every player in the league: yours
    first, then your opponent's, then everyone rostered, then free agents."""
    from datetime import UTC, datetime

    items = getattr(snapshot, "_news", None) or []
    if not items:
        return ""
    now = now or datetime.now(UTC)

    def ago(t) -> str:
        mins = max((now - t).total_seconds() / 60, 0)
        return f"{mins:.0f}m ago" if mins < 60 else f"{mins / 60:.0f}h ago"

    def row(n) -> str:
        tag = f'<span class="tag t-{_e(n.tag.replace(" ", "-"))}">{_e(n.tag)}</span> ' if n.tag else ""
        head = f'<a href="{_e(n.link)}" rel="noopener">{_e(n.headline)}</a>' if n.link else _e(n.headline)
        acted = f' <b>&middot; {_e(n.acted)}</b>' if n.acted else ""
        return (f"<li>{tag}<b>{_e(n.name)}</b> <span class=\"opp\">{_e(n.position)} {_e(n.team)} &middot; "
                f"{_e(n.whose)} &middot; {_e(ago(n.published))}</span><br>{head} "
                f'<span class="opp">({_e(n.source)})</span>{acted}</li>')

    # Each player's latest first, so a few busy players do not fill the list;
    # their earlier items follow under "more".
    seen: set[str] = set()
    latest = [n for n in items if not (n.name in seen or seen.add(n.name))]
    items = (latest + [n for n in items if n not in latest])[:NEWS_MAX]
    body = "".join(row(n) for n in items[:NEWS_SHOWN])
    more = ""
    if len(items) > NEWS_SHOWN:
        more = (f"<details><summary>{len(items) - NEWS_SHOWN} more</summary><ul class=\"news\">"
                + "".join(row(n) for n in items[NEWS_SHOWN:]) + "</ul></details>")
    return ('<h3>Breaking news</h3><p class="sub">The last 48 hours, about every player in the league: '
            "yours first, then your opponent's, then everyone rostered, then free agents. Headlines from "
            "RotoWire and ESPN; FantasyPros flags who has news. A player ruled out this week is set out "
            "before the platform's tag catches up; the rest is for you to weigh.</p>"
            f'<ul class="news">{body}</ul>{more}')

def _trades_by_team(report: MatchupReport) -> str:
    """One card per team, best offer first, opened to its trades."""
    from .trades import acceptance_label

    board = report.trades
    teams = [t for t in report.snapshot.teams if not t.is_mine]
    lists = getattr(board, "by_team", {}) or {}

    def best(t):
        got = lists.get(t.team_id) or []
        return max((x.expected for x in got), default=-1.0)

    out = []
    for team in sorted(teams, key=lambda t: -best(t)):
        got = lists.get(team.team_id) or []
        if got:
            top = got[0]
            summary = (f"{len(got)} offer{'s' if len(got) != 1 else ''}; best {top.gain * 100:+.1f} title odds, "
                       f"{acceptance_label(top.p_accept)}")
            body = "".join(_trade_card(x) for x in got)
        else:
            summary = "nothing that clearly raises your title odds"
            body = ('<p class="sub">No 1-for-1, 2-for-1 or 1-for-2 with him clears the bar. '
                    "Try your own idea in Evaluate a trade below.</p>")
        out.append(f'<details class="card"><summary><strong>{_e(team.name)}</strong> '
                   f'<span class="opp">{_e(summary)}</span></summary>{body}</details>')
    return "".join(out)

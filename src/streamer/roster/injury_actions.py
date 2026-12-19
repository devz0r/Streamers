"""Game-day instructions derived from the latest matchup optimization."""
from datetime import datetime, timezone
from html import escape
import json
from zoneinfo import ZoneInfo

from . import lineup

ET = ZoneInfo("America/New_York")


def kick(p):
    t = lineup._kick(p)
    return t.astimezone(timezone.utc) if t and t.tzinfo else None


def clock(t):
    return t.astimezone(ET).strftime("%a %-I:%M %p ET")


def timer(t, text, early=False):
    extra = " early-lock" if early else ""
    return (f'<span class="inj-clock{extra}" data-lock="{int(t.timestamp())}">'
            f'{escape(text)} {clock(t)} <b></b></span>')


def instructions(f, p, how):
    move = f.moves.get(p.player_id)
    slot = move[1] if move else f.slot
    steps = []
    if how == lineup.HOW_IR:
        steps.append(f"Move {f.starter.name} to IR if eligible.")
    if how != lineup.HOW_BENCH:
        steps.append(f"Check availability and add {p.name}.")
    if move:
        steps.append(f"Move {move[0].name} to {f.slot}.")
    steps.append(f"Start {p.name} at {slot}.")
    return escape(" ".join(steps))


def early_option(f, roster, starters):
    early = [p for p in roster if p.player_id not in starters and not p.locked and not p.in_ir_slot
             and not p.is_out and not p.unsigned and p.week_value > 0 and kick(p)
             and kick(p) <= f.deadline and lineup._eligible(p, f.slot)]
    return max(early, key=lambda p: p.week_value, default=None)


def actions(snapshot, opt):
    """Return urgent changes first, then contingency plans by next decision."""
    roster = snapshot.my_team.roster
    starters = opt.best_win.player_ids
    for slot, out, replacement in getattr(opt, "changes", []):
        if (not out or not (out.is_out or out.is_questionable) or out.on_bye or out.locked or replacement.locked
                or replacement.is_out or not kick(replacement) or not kick(out)):
            continue
        deadline = min(kick(out), kick(replacement))
        status = "out" if out.is_out else "questionable"
        text = f"{escape(out.name)} is {status}. Start {escape(replacement.name)} at {escape(slot)}."
        if replacement.position != out.position:
            text += " Match all slots to the recommended lineup below."
        yield 0, deadline, text, timer(deadline, "Change before"), out, replacement

    addressed = {out.player_id for _, out, _ in opt.changes if out}
    for x in roster:
        if (x.starting and x.is_out and not x.on_bye and not x.locked and kick(x)
                and x.player_id not in addressed):
            yield 0, kick(x), f"{escape(x.name)} is out. Check the waiver wire.", timer(kick(x), "Act before"), x, None

    for f in getattr(opt, "fallbacks", []):
        x = f.starter
        if x.locked or not kick(x) or not f.deadline.tzinfo:
            continue
        early = early_option(f, roster, starters)
        p = f.priced
        how = next((h for c, h in f.options if p and c.player_id == p.player_id), None)
        text = f"{escape(x.name)} · {x.play_probability:.0%} to play"
        info = [f"Check inactives around {clock(f.deadline)}."]
        deadline = kick(x)
        move = f.moves.get(p.player_id) if p else None
        if p and how and kick(p) and (not move or kick(move[0])):
            deadline = min(deadline, kick(p), kick(move[0]) if move else deadline)
            text += " · If ruled out — " + instructions(f, p, how)
            info.append(timer(deadline, "Finish before"))
        else:
            p = None
            text += " · No reserved backup. Review alternatives before kickoff."
            info.append(timer(deadline, "Starter locks"))
        if early:
            info.insert(0, timer(kick(early), f"Earlier option · {early.name} locks before expected news ·", early=True))
        yield 1, kick(early) if early else f.deadline, text, " ".join(info), x, p


def card(snapshot, opt, link=""):
    rows = sorted(actions(snapshot, opt), key=lambda x: x[:2])
    if not rows:
        return ""
    parts = ['<section class="card injury-actions"><h3>Game-day injury actions</h3>']
    for watch, _, title, detail, _, _ in rows:
        label = "Watch" if watch else "Act now"
        parts.append(f'<div class="inj-item"><strong>{label}</strong> {title}'
                     f'<div class="sub">{detail}</div></div>')
    parts.append('<p class="sub">Check your league before making changes. Recommendations update '
                 'on the next data refresh. No automatic swaps. ' + link + '</p></section>')
    return "".join(parts)


def record(snapshot, opt, cfg, now=None):
    """Log primary recommendations before both locks, with public NFL IDs only."""
    from . import deadlines
    stamp = deadlines.utc(now or datetime.now(timezone.utc))
    synced = deadlines.utc(snapshot.synced_at)
    if not synced <= stamp:
        return 0
    games, _ = deadlines.calendar(cfg, snapshot.season)
    path = cfg.results_dir / "injury_actions.json"
    history = json.loads(path.read_text()) if path.exists() else {}
    count = 0
    roster = {p.nfl_id: p for p in snapshot.my_team.roster if p.nfl_id}
    for entry in history.values():
        if (entry["season"], entry["week"]) != (snapshot.season, snapshot.week):
            continue
        if synced <= deadlines.utc(entry["at"]) or synced < deadlines.utc(entry["last_lock"]):
            continue
        x, b = roster.get(entry["starter"]), roster.get(entry["backup"])
        if not x or not b or entry.get("observed", "") >= synced.isoformat():
            continue
        entry.update(observed=synced.isoformat(), executed=bool(b.starting and not x.starting))
        count += 1
    for watch, _, _, _, x, p in actions(snapshot, opt):
        if not p or not x.starting or not x.nfl_id or not p.nfl_id or (p in snapshot.my_team.roster and p.starting):
            continue
        if not all((snapshot.week, a.team) in games and games[snapshot.week, a.team]
                   and not games[snapshot.week, a.team][3] for a in (x, p)):
            continue
        cutoff = min(t for a in (x, p) for t in (kick(a), games[snapshot.week, a.team][0]))
        if watch:
            f = next(f for f in opt.fallbacks if f.starter.player_id == x.player_id)
            if p.player_id in f.moves:
                cutoff = min(cutoff, kick(f.moves[p.player_id][0]))
        if not stamp < cutoff:
            continue
        key = f"{snapshot.season}-{snapshot.week}-{x.nfl_id}"
        entry = history.setdefault(key, dict(season=snapshot.season, week=snapshot.week,
                                             starter=x.nfl_id, first=stamp.isoformat()))
        if entry.get("at", "") >= stamp.isoformat():
            continue
        if "observed" in entry:
            continue
        if x.is_out:
            entry.setdefault("first_out", stamp.isoformat())
        entry.update(starter_team=x.team, backup_team=p.team,
                     last_lock=max(games[snapshot.week, a.team][0] for a in (x, p)).isoformat())
        entry.update(backup=p.nfl_id, at=stamp.isoformat(), deadline=cutoff.isoformat(),
                     synced=synced.isoformat(), status="watch" if watch else "out" if x.is_out else "bench")
        count += 1
    if count:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(history, sort_keys=True, indent=2) + "\n")
    return count

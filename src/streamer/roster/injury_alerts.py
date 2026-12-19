"""Opt-in RSS decisions and calendar reminders, published with the league page."""
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from email.utils import format_datetime
from hashlib import sha256
from html import escape, unescape
import json
from xml.etree import ElementTree as xml

from ..league import freshness
from .injury_actions import actions, clock, early_option, kick, instructions

SITE = "https://devz0r.github.io/Streamers/"
PROFILES = ("espn", "yahoo")


@dataclass(frozen=True)
class Notice:
    player: str
    kind: str
    title: str
    body: str
    lock: datetime
    check: datetime | None = None


def notices(snap, opt):
    """Only the managed team. Include the earliest lock of a multi-player move."""
    if snap.my_team.team_id in getattr(snap, "_playoff_byes", set()):
        return
    for watch, cutoff, text, _, x, backup in actions(snap, opt):
        if x.actual_points is not None or (backup and backup.actual_points is not None):
            continue
        if not watch:
            kind = "Out" if x.is_out else "Change starters"
            title = f"{kind} · {x.name}" + (f" → {backup.name}" if backup else "")
            yield Notice(x.player_id, "decision", title,
                         unescape(text).replace("lineup below", "lineup in Streamers"), cutoff)
            continue
        plan = next(f for f in opt.fallbacks if f.starter is x)
        early = early_option(plan, snap.my_team.roster, opt.best_win.player_ids)
        if early:
            yield Notice(x.player_id, "early", f"Earlier backup · {early.name}",
                         f"{early.name} locks before expected news on {x.name}. Decide whether to wait.",
                         kick(early))
        locks = [kick(x)]
        if backup:
            locks.append(kick(backup))
            move = plan.moves.get(backup.player_id)
            if move:
                locks.append(kick(move[0]))
        # Probability drift alone must not trigger another notification.
        step = "No reserved backup. Check available alternatives."
        if backup:
            how = next(h for p, h in plan.options if p.player_id == backup.player_id)
            step = "If ruled out — " + unescape(instructions(plan, backup, how))
        title = f"Watch · {x.name}" + (f" · backup {backup.name}" if backup else " · no backup")
        yield Notice(x.player_id, "decision", title,
                     f"Check inactives around {clock(plan.deadline)}. {step}", min(locks), plan.deadline)


def digest(text):
    return sha256(text.encode()).hexdigest()[:24]


def update(profile, season, week, items, previous, now):
    """Stable event identity, revised only for a changed action or deadline."""
    active = {}
    for item in items:
        if not now < item.lock:
            continue
        key = digest(f"{profile}/{season}/{week}/{item.player}/{item.kind}")
        old = previous.get(key, {})
        urgent = item.lock - now <= timedelta(hours=1)
        fields = dict(title=item.title, urgent=urgent, body=item.body, lock=item.lock.isoformat(),
                      check=item.check.isoformat() if item.check else None)
        same = all(old.get(k) == v for k, v in fields.items())
        active[key] = dict(**fields, at=old["at"] if same else now.isoformat())
    return active


def rss(profile, entries, enabled, now):
    root = xml.Element("rss", version="2.0")
    channel = xml.SubElement(root, "channel")
    url = SITE + "#" + profile + "-lineup"
    xml.SubElement(channel, "title").text = f"Streamers · {profile.upper()} injury alerts"
    xml.SubElement(channel, "link").text = url
    xml.SubElement(channel, "description").text = (
        "Active game-day decisions. Verify your lineup before kickoff." if enabled
        else "Advice paused. Check your league directly.")
    xml.SubElement(channel, "ttl").text = "5"
    xml.SubElement(channel, "lastBuildDate").text = format_datetime(now)
    for key, e in sorted(entries.items(), key=lambda pair: pair[1]["at"], reverse=True):
        item = xml.SubElement(channel, "item")
        xml.SubElement(item, "guid", isPermaLink="false").text = key + "-" + digest(e["at"])
        xml.SubElement(item, "link").text = url
        xml.SubElement(item, "pubDate").text = format_datetime(datetime.fromisoformat(e["at"]))
        end = clock(datetime.fromisoformat(e["lock"]))
        prefix = "Lock approaching · " if e["urgent"] else ""
        xml.SubElement(item, "title").text = f'{profile.upper()} · {prefix}{e["title"]} · before {end}'
        xml.SubElement(item, "description").text = escape(e["body"] + " Confirm current status in your league.")
    return xml.tostring(root, encoding="utf-8", xml_declaration=True)


def fold(line):
    """Fold at 75 octets without splitting UTF-8 characters."""
    parts = [""]
    for char in line:
        if len((parts[-1]+char).encode()) > 75:
            parts.append(" ")
        parts[-1] += char
    return "\r\n".join(parts)


def calendar(profile, entries, now):
    def stamp(t):
        return t.astimezone(UTC).strftime("%Y%m%dT%H%M%SZ")

    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Streamers//Injuries//EN",
             "CALSCALE:GREGORIAN", f"X-WR-CALNAME:Streamers {profile.upper()} injuries"]
    # Keep an empty subscription valid even between game weeks.
    lines += ["BEGIN:VTIMEZONE", "TZID:Etc/UTC", "BEGIN:STANDARD", "DTSTART:19700101T000000",
              "TZOFFSETFROM:+0000", "TZOFFSETTO:+0000", "END:STANDARD", "END:VTIMEZONE"]
    for key, e in entries.items():
        lock = datetime.fromisoformat(e["lock"])
        for kind, when in [("lock", lock), ("check", freshness.instant(e["check"]))]:
            if not when or when <= now:
                continue
            title = e["title"].split(" · ", 1)[-1]
            title = title.replace("\\", "\\\\").replace(",", "\\,").replace(";", "\\;")
            title = " ".join(title.splitlines())
            label = "Check inactive list" if kind == "check" else "Lineup deadline"
            if kind == "lock" and e["title"].startswith("Watch"):
                label = "Backup plan deadline"
            lines += ["BEGIN:VEVENT", f"UID:{key}-{kind}@streamers", f"SEQUENCE:{int(datetime.fromisoformat(e['at']).timestamp())}",
                      "DTSTAMP:" + stamp(datetime.fromisoformat(e["at"])), "DTSTART:" + stamp(when),
                      "DURATION:PT5M", "TRANSP:TRANSPARENT", f"SUMMARY:{profile.upper()} {label} · {title}",
                      f"URL:{SITE}#{profile}-lineup", "BEGIN:VALARM", "ACTION:DISPLAY",
                      "TRIGGER:" + ("PT0S" if kind == "check" else "-PT30M"),
                      f"DESCRIPTION:{label} · {title}. Check current status in your league.",
                      "END:VALARM", "END:VEVENT"]
    return ("\r\n".join(map(fold, lines + ["END:VCALENDAR"])) + "\r\n").encode()


def publish(cfg, docs, season, week, items, now):
    path = cfg.results_dir / "injury_notifications.json"
    previous = json.loads(path.read_text()) if path.exists() else {}
    active = update(cfg.profile, season, week, items or [], previous, now)
    prefix = f"injuries-{cfg.profile}"
    (docs / (prefix+".xml")).write_bytes(rss(cfg.profile, active, items is not None, now))
    (docs / (prefix+".ics")).write_bytes(calendar(cfg.profile, active, now))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(active, sort_keys=True, indent=2)+"\n")
    return len(active)


def links(profile):
    if profile not in PROFILES:
        return ""
    url = SITE + f"injuries-{profile}"
    return (f'<details class="card owner-only"><summary><strong>{profile.upper()} injury alerts</strong>'
            ' · Subscribe</summary><p>Copy the <a href="' + url + '.xml">RSS feed</a> into a reader '
            'with notifications enabled for status and replacement changes.</p>'
            '<p>Subscribe to the <a href="'+url.replace("https:", "webcal:")+'.ics">calendar</a> '
            'for inactive checks and reminders 30 minutes before lineup locks. '
            '<a href="'+url+'.ics">Calendar URL</a></p>'
            '<p class="sub">Updates follow roster refreshes. Readers and calendars can delay updates '
            'or ignore alarms. Always verify status and locks in your league.</p></details>')

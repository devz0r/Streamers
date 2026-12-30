"""Rendering the rankings to a static, mobile-first page.

``streamer publish --week N`` writes ``docs/index.html`` (plus an archived
``docs/week_N.html``) so GitHub Pages can serve it at a stable URL. The page is
deliberately plain HTML and CSS with no build step, no framework and no
JavaScript dependencies -- it has to render instantly on a phone and keep
working years from now.
"""

from __future__ import annotations

import html
import json
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd

from .benchmark import load_benchmark
from .calibrate import load_history
from .config import Config, get_config
from .league import freshness
from .models.base import spearman
from .models.ledger import load_ledger
from .rankings import Rankings, two_week_candidates

STATIC = Path(__file__).parent / "static"
#: The page's stylesheet and its enhancement script (search, filters, the
#: remembered tab): the page works without the script -- every switch and tab
#: is CSS -- and the script only adds to it.
STYLE = (STATIC / "page.css").read_text(encoding="utf-8")
SCRIPT = (STATIC / "page.js").read_text(encoding="utf-8")
LIVE_SCRIPT = (STATIC / "live.js").read_text(encoding="utf-8")
GAMELOG_SCRIPT = (STATIC / "gamelog.js").read_text(encoding="utf-8")
#: Files the page links to, copied beside it when it is published.
ASSETS = ("icon.svg", "icon-192.png", "icon-512.png", "apple-touch-icon.png")



def _switch_rules(profiles: list[str]) -> str:
    """Per-profile :checked rules, generated so any number of profiles works."""
    rules = []
    for name in profiles:
        rules.append(
            f"#profile-{name}:checked ~ .wrap .switch label[for=profile-{name}]"
            "{background:var(--accent);color:#fff;}"
        )
        rules.append(
            f"#profile-{name}:checked ~ .wrap #panel-{name}{{display:block;}}"
        )
    return "\n".join(rules)


#: A line icon per tab (24-unit paths, stroked).
ICONS = {
    "hub": "M8 21h8M12 17v4M7 4h10v5a5 5 0 0 1-10 0V4zM17 5h3v2a3 3 0 0 1-3 3M7 5H4v2a3 3 0 0 0 3 3",
    "lineup": "M9 6h11M9 12h11M9 18h11M4.5 6h.01M4.5 12h.01M4.5 18h.01",
    "roster": "M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM22 21v-2a4 4 0 0 0-3-3.87"
              "M16 3.13a4 4 0 0 1 0 7.75",
    "waivers": "M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM19 8v6M22 11h-6",
    "trades": "M8 3L4 7l4 4M4 7h16M16 21l4-4-4-4M20 17H4",
    "streams": "M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z",
    "season": "M8 2v4M16 2v4M3 10h18M5 4h14a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2z",
    "model": "M3 3v18h18M7 16v-5M12 16V8M17 16V7",
    "players": "M12 2l3.1 6.3 6.9 1-5 4.9 1.2 6.8L12 17.8 5.8 21l1.2-6.8-5-4.9 6.9-1z",
    "betting": "M12 1v22M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6",
    "more": "M5 12h.01M12 12h.01M19 12h.01",
}
#: The tabs a phone's bottom bar shows; the rest sit behind "More".
PHONE_TABS = ("hub", "lineup", "streams", "waivers")


def _icon(key: str) -> str:
    width = "3" if key == "more" else "1.8"
    return (f'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="{width}" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="{ICONS.get(key, "")}"/></svg>')


def _section_tabs(profile: str, sections: dict[str, str]) -> str:
    """One league's sections as tabs: a hidden radio per tab, a sticky strip of
    labels (a bottom bar on a phone, the tabs past four behind "More"), and a
    pane each, switched by ``:checked`` sibling rules like the league switch
    -- no script. Empty sections get no tab; the first one present opens."""
    from .roster.page import TABS

    tabs = [(i, key, label) for i, (key, label) in enumerate(TABS) if sections.get(key)]
    if not tabs:
        return ""
    name = _e(profile)
    radios = "".join(
        f'<input class="sec-radio s{i}" type="radio" name="sec-{name}" id="sec-{name}-{key}"'
        f'{" checked" if n == 0 else ""}>' for n, (i, key, _label) in enumerate(tabs))
    extra = [(i, key, label) for i, key, label in tabs if key not in PHONE_TABS]
    labels = "".join(f'<label class="l{i}{" x" if key not in PHONE_TABS else ""}" for="sec-{name}-{key}">'
                     f"{_icon(key)}<span>{_e(label)}</span></label>" for i, key, label in tabs)
    more = sheet = toggle = ""
    if extra:
        toggle = f'<input class="more-toggle" type="checkbox" id="more-{name}" aria-label="More sections">'
        more = f'<label class="more-btn" for="more-{name}">{_icon("more")}<span>More</span></label>'
        sheet = (f'<div class="more-sheet"><label class="more-scrim" for="more-{name}"></label><div class="more-panel">'
                 + "".join(f'<label class="m{i}" for="sec-{name}-{key}">{_icon(key)}<span>{_e(label)}</span></label>'
                           for i, key, label in extra) + "</div></div>")
    panes = "".join(f'<section class="sec-pane q{i}" id="{name}-{key}" data-tab="{key}">{sections[key]}</section>'
                    for i, key, _label in tabs)
    return (f'{radios}{toggle}<nav class="sec-labels" aria-label="Sections">{labels}{more}</nav>{sheet}'
            f"{panes}")


def _betting_tab(cfg: Config) -> str:
    """The betting board from the last refresh (``results/betting_board.json``)."""
    import logging

    from .data.betting_page import render

    try:
        return render(cfg)
    except Exception as exc:  # noqa: BLE001 - a bonus tab never blocks the page
        logging.getLogger(__name__).warning("betting tab skipped: %s", exc)
        return ""


def _section_rules(profiles: list[str]) -> str:
    """The tab rules, one per tab position, and where the strip sticks: below
    the league switch when there is one."""
    from .roster.page import TABS

    rules = []
    for i, (key, _label) in enumerate(TABS):
        rules.append(f".s{i}:checked ~ .q{i}{{display:block;}}")
        rules.append(f".s{i}:checked ~ .sec-labels .l{i}{{color:var(--accent);box-shadow:inset 0 -2px 0 var(--accent);}}")
        rules.append(f".s{i}:checked ~ .more-sheet .m{i}{{color:var(--accent);"
                     "box-shadow:inset 0 0 0 1.5px var(--accent);}")
        if key not in PHONE_TABS:
            rules.append(f"@media (max-width:720px){{.s{i}:checked ~ .sec-labels .more-btn{{color:var(--accent);}}}}")
    rules.append("@media (max-width:720px){" + ",".join(f".s{i}:checked ~ .sec-labels .l{i}" for i in range(len(TABS)))
                 + "{box-shadow:none;background:color-mix(in srgb,var(--accent) 12%,transparent);}}")
    return "\n".join(rules)


def _e(value: object) -> str:
    return html.escape("" if value is None else str(value))


def _num(value, places: int = 1, dash: str = "--") -> str:
    try:
        f = float(value)
    except (TypeError, ValueError):
        return dash
    return dash if not np.isfinite(f) else f"{f:.{places}f}"


def _pct(value, dash: str = "--") -> str:
    try:
        f = float(value)
    except (TypeError, ValueError):
        return dash
    return dash if not np.isfinite(f) else f"{f * 100:.0f}%"


@dataclass
class PublishResult:
    index_path: Path
    archive_path: Path


def render_page(
    ranked: dict[str, Rankings] | Rankings,
    cfg: Config | None = None,
    team_panels: dict[str, dict[str, str] | str] | None = None,
    views: bool = True,
) -> str:
    """Render the whole page to an HTML string.

    ``ranked`` maps profile name to that profile's rankings. When more than one
    is supplied the page carries a segmented switch between them, implemented
    with a hidden radio per profile and ``:checked`` sibling rules -- no
    JavaScript, so switching is instant on a phone and survives a stale cache.
    """
    cfg = cfg or get_config()
    if isinstance(ranked, Rankings):
        ranked = {cfg.profile: ranked}
    profiles = [name for name in cfg.profile_names if name in ranked] or list(ranked)
    if not profiles:
        raise ValueError("nothing to publish")

    conf = cfg.publish
    generated = freshness.eastern(datetime.now(UTC))
    first = ranked[profiles[0]]
    default = cfg.default_profile if cfg.default_profile in profiles else profiles[0]

    iso = datetime.now(UTC).isoformat(timespec="seconds")
    parts: list[str] = [
        "<!doctype html>",
        '<html lang="en"><head>',
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">',
        '<meta name="color-scheme" content="dark light">',
        '<meta name="theme-color" content="#0a0c11" media="(prefers-color-scheme: dark)">',
        '<meta name="theme-color" content="#f3f5f9" media="(prefers-color-scheme: light)">',
        '<meta name="apple-mobile-web-app-capable" content="yes">',
        '<meta name="mobile-web-app-capable" content="yes">',
        '<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">',
        f'<meta name="apple-mobile-web-app-title" content="{_e(conf["site_title"])}">',
        '<link rel="manifest" href="manifest.webmanifest">',
        '<link rel="icon" href="icon.svg" type="image/svg+xml">',
        '<link rel="apple-touch-icon" href="apple-touch-icon.png">',
        '<link rel="preconnect" href="https://fonts.googleapis.com">',
        '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>',
        '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400..800&display=swap">',
        f"<title>{_e(conf['site_title'])} - Week {first.week}</title>",
        f"<style>{STYLE}\n{_switch_rules(profiles)}\n{_section_rules(profiles)}</style>",
        "</head><body>",
    ]

    # The radios must precede .wrap so the :checked sibling selectors reach it.
    for name in profiles:
        checked = " checked" if name == default else ""
        parts.append(
            f'<input class="profile-radio" type="radio" name="profile" '
            f'id="profile-{_e(name)}"{checked}>'
        )

    parts += [
        '<div class="wrap">',
        '<header class="top"><div class="brand"><img src="icon-192.png" alt="" width="32" height="32"><div>',
        f"<h1>{_e(conf['site_title'])}</h1>",
        f'<p class="sub">{first.season} season &middot; page built <time class="ago" datetime="{iso}">'
        f"{generated}</time></p>",
        f'</div></div><span class="week-pill">Week {first.week}</span></header>',
    ]

    if len(profiles) > 1:
        labels = "".join(
            f'<label for="profile-{_e(n)}">'
            f'{_e(cfg.for_profile(n).profile_description)}</label>'
            for n in profiles
        )
        parts.append(f'<div class="switch-bar"><div class="switch">{labels}</div></div>')

    for name in profiles:
        bound = cfg.for_profile(name)
        rankings = ranked[name]
        team = (team_panels or {}).get(name) or {}
        if isinstance(team, str):          # a whole panel, unsplit
            team = {"hub": team}
        units = {pos: [str(t) for t in frame["team"]] for pos, frame in (("DST", rankings.dst), ("K", rankings.kicker))
                 if frame is not None and not frame.empty and "team" in frame}
        knames = ({str(t): str(n) for t, n in zip(rankings.kicker["team"], rankings.kicker["display_name"])}
                  if rankings.kicker is not None and not rankings.kicker.empty and "display_name" in rankings.kicker else {})
        avail = unit_availability(bound, rankings.week, units, knames) if team and not team.get("_blocked") else {}
        pwin = team.get("_units") or {}
        sections = {k: v for k, v in team.items() if not k.startswith("_")}
        sections["betting"] = _betting_tab(bound)
        sections["streams"] = "".join([
            f'<div class="team-streams">{team.get("streams", "")}</div>',
            _badges(rankings, bound), _notices(rankings),
            _two_week_section(rankings, avail),
            _ranking_section("Defense / Special Teams", rankings.dst, "DST", int(conf["top_n"]), bound, avail,
                             pwin.get("DST")),
            _ranking_section("Kickers", rankings.kicker, "K", int(conf["top_n"]), bound, avail, pwin.get("K")),
        ])
        sections["model"] = "".join([team.get("model", ""), _benchmark_section(bound),
                                     _calibration_section(bound, rankings), _ledger_section(bound)])
        parts.append(f'<div class="profile-panel" id="panel-{_e(name)}" data-league="{_e(name)}">')
        if team.get("_freshness"):
            if views or team.get("_blocked"):
                parts.append(team["_freshness"])
            else:
                parts.append(f'<div class="notice">Archived roster from {freshness.eastern(team.get("_sync"))}. '
                             'Use the latest page for current recommendations.</div>')
        if views and team.get("_views"):
            parts.append(_team_picker(name, team, team.get("_sync", iso)))
        parts.append(f'<div class="view-kpis">{team.get("kpis", "")}</div>')
        parts.append(_section_tabs(name, sections))
        parts.append("</div>")

    parts.append(_archive_section(cfg))
    parts.append(_footer())
    parts.append("</div>")
    parts.append(f"<script data-enhance>{SCRIPT}</script>")
    parts.append(f"<script data-enhance>{LIVE_SCRIPT}</script>")
    parts.append(_game_log_block(team_panels))
    parts.append("</body></html>")
    return "\n".join(p for p in parts if p)


def _game_log_block(team_panels) -> str:
    """Every player's season so far, embedded once for the tap-a-name sheet
    (static/gamelog.js), with the script that reads it."""
    # One log per league: the same player scores differently on each sheet
    # (a quarterback's touchdown passes are worth 6 on Yahoo here, 4 on ESPN).
    data = {name: t["_gamelog"] for name, t in (team_panels or {}).items()
            if isinstance(t, dict) and t.get("_gamelog")}
    if not data:
        return ""
    payload = json.dumps(data, separators=(",", ":")).replace("</", "<\\/")
    dist = {name: t["_dist"] for name, t in (team_panels or {}).items() if isinstance(t, dict) and t.get("_dist")}
    dist_tag = ""
    if dist:
        dist_tag = ('<script type="application/json" id="matchup-dist">'
                    + json.dumps(dist, separators=(",", ":")).replace("</", "<\\/") + "</script>")
    return (f'<script type="application/json" id="gamelog-data">{payload}</script>{dist_tag}'
            f"<script data-enhance>{GAMELOG_SCRIPT}</script>")


#: Badge styling and wording per line status. Only an unpriced game is amber:
#: nflverse ships the closing spread and total, so a slate priced from the
#: schedule is properly priced, just not freshly pulled.
_LINE_BADGE = {
    "live": ("ok", "live odds"),
    "fallback": ("", None),        # the source phrase is the label
    "incomplete": ("warn", "incomplete lines"),
}


def _team_picker(league: str, team: dict, stamp: str) -> str:
    """"Viewing as": every team in the league, yours first. Picking another
    team swaps the team tabs for that team's (loaded from ``views/``)."""
    me = team.get("_me") or "Your team"
    opts = [f'<option value="">{_e(me)} (you)</option>']
    views = team.get("_views") or {}
    for tid, v in sorted(views.items(), key=lambda kv: (not kv[1].get("full"), kv[1]["name"].lower())):
        tag = "" if v.get("tabs") else " (not built this refresh)"
        opts.append(f'<option value="{_e(tid)}" data-full="{int(bool(v.get("full")))}"'
                    f'{" disabled" if not v.get("tabs") else ""}>{_e(v["name"])}{tag}</option>')
    return (f'<div class="view-bar"><label>Viewing as <select class="team-pick" data-league="{_e(league)}" '
            f'data-stamp="{_e(stamp)}">{"".join(opts)}</select></label></div>')


def write_views(docs: Path, team_panels) -> int:
    """Each other team's tabs as ``views/<league>/<team id>.json``, fetched
    when that team is picked. Old files are cleared first."""
    import shutil

    root = docs / "views"
    shutil.rmtree(root, ignore_errors=True)
    n = 0
    for league, team in (team_panels or {}).items():
        if not isinstance(team, dict):
            continue
        for tid, v in (team.get("_views") or {}).items():
            if not v.get("tabs"):
                continue
            d = root / str(league)
            d.mkdir(parents=True, exist_ok=True)
            (d / f"{tid}.json").write_text(json.dumps({"name": v["name"], "full": bool(v.get("full")),
                                                       "tabs": v["tabs"], "note": v.get("note", ""),
                                                       "built_at": v.get("built_at"),
                                                       "sync": team.get("_sync"), "team": str(tid)}, separators=(",", ":")),
                                           encoding="utf-8")
            n += 1
    return n


def _badges(rankings: Rankings, cfg: Config) -> str:
    badges = []
    if rankings.context and rankings.context.lines:
        lines = rankings.context.lines
        cls, label = _LINE_BADGE.get(lines.status, ("", None))
        # Only the dominant source; describe() names the rest, so the full
        # phrase here would repeat itself on a mixed slate.
        label = label or lines.primary_label()
        badges.append(
            f'<span class="badge {cls}">{_e(label)}: {_e(lines.describe())}</span>'
        )
    est = rankings.dst["estimator"].iloc[0] if not rankings.dst.empty and "estimator" in rankings.dst else None
    if est:
        badges.append(f'<span class="badge">model: {_e(est)}</span>')
    badges.append(
        f'<span class="badge">{_e(cfg.profile_label)} scoring &middot; '
        f'{cfg.league["teams"]}-team</span>'
    )
    return f'<div class="badges">{"".join(badges)}</div>'


def _notices(rankings: Rankings) -> str:
    """Warn only when something is actually wrong with the numbers.

    A slate priced from the nflverse schedule instead of a live API pull is not
    a problem -- those are the closing spread and total. Shouting about it every
    week trains the reader to ignore the banner for the week it matters, which
    is when a game has no line at all.
    """
    lines = rankings.context.lines if rankings.context else None
    status = lines.status if lines else "incomplete"

    if status == "incomplete":
        items = "".join(f"<div>{_e(w)}</div>" for w in rankings.warnings)
        detail = (
            f"{lines.missing} game(s) on this slate have no spread or total, so "
            "those units are projected without a market anchor."
            if lines and lines.missing
            else "No betting lines could be resolved for this slate."
        )
        return f'<div class="notice"><strong>Heads up.</strong> {detail}{items}</div>'

    if status == "fallback":
        # Quiet and factual. This is a normal, usable state, so it gets a line
        # of prose rather than a banner -- but it still says why.
        source = lines.source_phrase() if lines else "a fallback source"
        why = "; ".join(w for w in rankings.warnings if w)
        note = f" &mdash; {_e(why)}" if why else ""
        return (
            f'<p class="sub">Priced from {_e(source)} rather than a live pull'
            f"{note}. Those are real closing numbers, not estimates.</p>"
        )
    return ""


#: Yahoo's free-agent pages hold 25 players; a shorter list is the whole pool.
YAHOO_PAGE = 25


def _initial_last(name: object) -> str:
    """'D.Carlson' and 'Daniel Carlson' alike: 'd carlson'."""
    t = re.sub(r"[^a-z. ]", "", str(name or "").lower()).replace(".", " ").split()
    return f"{t[0][0]} {t[-1]}" if len(t) >= 2 else " ".join(t)


def unit_availability(cfg: Config, week: int | None = None,
                      ranked_units: dict[str, list[str]] | None = None,
                      kicker_names: dict[str, str] | None = None) -> dict[tuple[str, str], tuple[str, str]]:
    """(position, NFL team) -> (status, whose) for every D/ST and kicker in the
    league's snapshot: "yours", "available", or "taken" with the fantasy team
    that has him. Empty when there is no snapshot, so the rankings still
    render without a league."""
    from .league.store import load_snapshot

    try:
        snap = load_snapshot(cfg, week)
    except Exception:  # noqa: BLE001 - a label must never block the page
        return {}
    out: dict[tuple[str, str], tuple[str, str]] = {}
    for p in snap.free_agents:
        if p.position in ("DST", "K") and p.team and not p.unsigned:
            out.setdefault((p.position, p.team), ("available", ""))
    for team in snap.teams:
        for p in team.roster:
            if p.position in ("DST", "K") and p.team:
                out[(p.position, p.team)] = ("yours", team.name) if team.is_mine else ("taken", team.name)
    # Both platforms now sync every roster, so anything unlisted is simply
    # unknown. Older Yahoo snapshots held only yours and your opponent's; for
    # those, a free-agent list shorter than a page is the complete pool, so a
    # unit not in it is on somebody's roster.
    for pos, teams in (ranked_units or {}).items():
        n_free = sum(1 for p in snap.free_agents if p.position == pos)
        if snap.platform == "yahoo" and 0 < n_free < YAHOO_PAGE:
            for t in teams:
                out.setdefault((pos, t), ("taken", ""))
    # A kicker unit named for a kicker the platform lists as off every NFL
    # roster (released: ESPN shows no team, Yahoo "NA"): Daniel Carlson,
    # cut by the Saints after week 7, was still ranked for them.
    every = list(snap.free_agents) + [p for t in snap.teams for p in t.roster]
    gone = {_initial_last(p.name) for p in every if p.position == "K" and p.unsigned}
    signed = {_initial_last(p.name) for p in every if p.position == "K" and not p.unsigned}
    for team, name in (kicker_names or {}).items():
        key = _initial_last(name)
        if key in gone and key not in signed:
            out[("K", team)] = ("released", "")
    return out


_AVAIL_CHIP = {"yours": ("avail-yours", "yours"), "available": ("avail-open", "available"),
               "taken": ("avail-taken", "taken"), "released": ("avail-taken", "released")}


def _unit_logo(position: str, team: object) -> str:
    """A D/ST's team logo beside its name (kickers: none)."""
    from .roster import faces

    if position != "DST" or not team or not faces.ON:
        return ""
    return (f'<img class="face" src="{_e(faces.logo(str(team)))}" alt="" width="28" height="28" loading="lazy" '
            'decoding="async" referrerpolicy="no-referrer" onerror="this.remove()">')


def _ranking_section(
    title: str, frame: pd.DataFrame, position: str, top_n: int, cfg: Config,
    availability: dict | None = None, pwin: dict | None = None,
) -> str:
    if frame is None or frame.empty:
        return f"<h2>{_e(title)}</h2><p class='sub'>No projections available.</p>"
    out = [f"<h2>{_e(title)}</h2>"]
    if position == "K" and "p_bust" in frame and frame.head(top_n).p_bust.notna().any():
        out.append('<p class="sub"><b>Bust</b> is the chance the team’s kickers score '
                   '5 fantasy points or fewer combined. Shown before kickoff.</p>')
    if pwin:
        out.append('<p class="sub owner-only"><b>P(win)</b> is your chance of winning this week with that unit in your '
                   "lineup, on the same simulated games as the rest of your matchup -- so it carries what the "
                   "projection does not: how his score ties to the players in your game, and how wide his range "
                   "is (a favourite wants steady, an underdog wants swings). Shown for units you can start: "
                   "free agents and your own.</p>")
    for row in frame.head(top_n).itertuples():
        hold = bool(getattr(row, "two_week_hold", False))
        venue = "vs" if getattr(row, "is_home", 1) == 1 else "at"
        meta = [
            f"floor {_num(getattr(row, 'floor', np.nan))}-{_num(getattr(row, 'ceiling', np.nan))}",
            f"P(top-{cfg.startable_rank}) {_pct(getattr(row, 'p_top12', np.nan))}",
        ]
        if position == "DST":
            meta.append(f"proj allowed {_num(getattr(row, 'expected_points_allowed', np.nan), 0)}")
        if position == "K" and (risk := _pct(getattr(row, "p_bust", None), "")):
            meta.append(f"Bust (≤5) {risk}")
        chips = "".join(f"<span>{m}</span>" for m in meta)
        status, whose = (availability or {}).get((position, str(getattr(row, "team", ""))), ("", ""))
        card_class = ""
        if status in _AVAIL_CHIP:
            css, label = _AVAIL_CHIP[status]
            title_attr = f' title="{_e(whose)}"' if whose else ""
            chips = f'<span class="{css} owner-only"{title_attr}>{label}</span>' + chips
            if status in ("taken", "released"):
                card_class = " taken"
        pw = (pwin or {}).get(str(getattr(row, "team", ""))) if status in ("available", "yours", "") else None
        why_pw = ""
        if pw:
            vs = "" if pw["mine"] else f" ({pw['d']:+.1f} vs yours)"
            chips += f'<span class="pw-chip owner-only">P(win) {pw["pw"]:.1%}{vs}</span>'
            if pw["why"] and not pw["mine"]:
                why_pw = f'<div class="why owner-only"><b>P(win):</b> {pw["why"]}</div>'
        if status == "released":
            why_pw = ('<div class="why owner-only"><b>Released:</b> the platform lists him on no NFL roster, so he '
                      "cannot score for this team; the projection is the team's kicking, whoever kicks.</div>")
        if hold:
            chips += (
                f'<span class="hold-tag">hold thru wk {int(getattr(row, "week", 0)) + 1}</span>'
            )
        out.append(
            f'<div class="card{" hold" if hold else ""}{card_class}">'
            f'<div class="row"><div class="rank">{int(row.rank)}</div>'
            f'<div>{_unit_logo(position, getattr(row, "team", ""))}<span class="name">{_e(row.display_name)}</span> '
            f'<span class="opp">{venue} {_e(getattr(row, "opponent", ""))}</span></div>'
            f'<div class="pts">{_num(row.expected_points)}</div></div>'
            f'<div class="meta">{chips}</div>'
            f'<div class="why">{_e(getattr(row, "rationale", ""))}</div>'
            f"{why_pw}</div>"
        )
    return "".join(out)


def _two_week_section(rankings: Rankings, availability: dict | None = None) -> str:
    candidates = two_week_candidates(rankings)
    rows = []
    for position, frame in candidates.items():
        if frame is None or frame.empty:
            continue
        for row in frame.head(6).itertuples():
            status, _whose = (availability or {}).get((position, str(getattr(row, "team", ""))), ("", ""))
            tag = f' <span class="opp owner-only">{status}</span>' if status else ""
            rows.append(
                f"<tr><td>{_e(position)}</td><td class='unit'>{_e(row.display_name)}{tag}</td>"
                f"<td>{int(row.rank)}</td><td>{_e(getattr(row, 'opponent', ''))}</td>"
                f"<td>{int(row.next_rank) if np.isfinite(row.next_rank) else '--'}</td>"
                f"<td>{_e(getattr(row, 'next_opponent', '') or '')}</td></tr>"
            )
    if not rows:
        return (
            "<h2>Two-week stream candidates</h2>"
            "<p class='sub'>Nothing ranks inside the cutoff in both weeks -- "
            "stream week by week.</p>"
        )
    return (
        "<h2>Two-week stream candidates</h2>"
        "<p class='sub'>Favourable this week <em>and</em> next, so a waiver add "
        "can be held rather than churned.</p>"
        '<div class="scroll"><table><thead><tr><th>Pos</th><th class="unit">Unit</th>'
        "<th>Rank</th><th>Opp</th><th>Next</th><th>Next opp</th></tr></thead>"
        f"<tbody>{''.join(rows)}</tbody></table></div>"
    )


def _benchmark_section(cfg: Config) -> str:
    frame = load_benchmark(cfg)
    if frame.empty:
        return (
            "<h2>D/ST and K vs Subvertadown</h2>"
            "<p class='sub'>No weeks benchmarked yet. Paste his rankings into "
            "<code>data/subvertadown_week_N.csv</code> and run "
            "<code>streamer benchmark --week N</code>.</p>"
        )
    rows = []
    for position, grp in frame.groupby("position"):
        edge = float(grp["rank_corr_edge"].mean())
        cls = "pos" if edge >= 0 else "neg"
        won = int((grp["rank_corr_edge"] > 0).sum())
        rows.append(
            f"<tr><td>{_e(position)}</td><td>{len(grp)}</td>"
            f"<td>{_num(grp['streamer_rank_corr'].mean(), 3)}</td>"
            f"<td>{_num(grp['subvertadown_rank_corr'].mean(), 3)}</td>"
            f"<td class='{cls}'>{edge:+.3f}</td>"
            f"<td>{_pct(grp['streamer_top5_hit_rate'].mean())}</td>"
            f"<td>{_pct(grp['subvertadown_top5_hit_rate'].mean())}</td>"
            f"<td>{won}/{len(grp)}</td></tr>"
        )
    return (
        "<h2>D/ST and K vs Subvertadown</h2>"
        "<p class='sub'>Rank correlation against actual finishes, over the units "
        "both systems ranked.</p>"
        '<div class="scroll"><table><thead><tr><th>Pos</th><th>Wks</th><th>streamer</th>'
        "<th>Subvertadown</th><th>Edge</th><th>Top-5 (us)</th><th>Top-5 (him)</th>"
        f"<th>Weeks won</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div>"
    )


def _calibration_section(cfg: Config, rankings: Rankings) -> str:
    history = load_history(cfg)
    if history.empty:
        return ""
    season = history[history["season"] == rankings.season]
    if season.empty:
        season = history
    rows = []
    for position, grp in season.groupby("position"):
        ranked = grp.dropna(subset=["model_rank"])
        per_week = [spearman(g.get("slate_expected_points", g.expected_points), g.actual_points)
                    for _w, g in ranked.groupby("week")]
        top5 = [
            float((g.loc[g["model_rank"] <= 5, "actual_rank"] <= cfg.startable_rank).mean())
            for _w, g in ranked.groupby("week")
        ]
        rows.append(
            f"<tr><td>{_e(position)}</td><td>{grp['week'].nunique()}</td>"
            f"<td>{_num(grp['abs_error'].mean(), 2)}</td>"
            f"<td>{_num(float(np.nanmean(per_week)) if per_week else np.nan, 3)}</td>"
            f"<td>{_pct(float(np.nanmean(top5)) if top5 else np.nan)}</td></tr>"
        )
    note = ("Point errors use each team's last forecast before kickoff. Ranks and top five "
            "use the last complete ranking before the week began. Kicker scores include all team kicks.")
    if "source" in season:
        recovered = season.source.eq("git") | season.slate_source.eq("git")
        if recovered.any():
            note += f" {int(recovered.sum())} of {len(season)} grades use forecasts recovered from Git."
    return (
        "<h2>D/ST and K rankings, graded</h2>"
        f'<p class="sub">{_e(note)}</p>'
        '<div class="scroll"><table><thead><tr><th>Pos</th><th>Weeks</th><th>MAE</th>'
        f"<th>Rank corr</th><th>Top-5 hit rate</th></tr></thead><tbody>{''.join(rows)}</tbody>"
        "</table></div>"
        + _consensus_section(cfg, season)
    )


def _consensus_section(cfg: Config, history: pd.DataFrame) -> str:
    """Ours against the FantasyPros expert consensus on the same weeks: rank
    correlation, and each week's top five."""
    from .dstk_consensus import compare, load

    try:
        cmp = compare(history, load(cfg), cfg.startable_rank)
    except Exception:  # noqa: BLE001 - a benchmark; never block the page
        return ""
    if cmp.empty:
        return ""
    k = cfg.startable_rank
    summary = []
    for pos, g in cmp.groupby("position"):
        better = int((g["ours_top5_pts"] > g["fp_top5_pts"]).sum())
        worse = int((g["ours_top5_pts"] < g["fp_top5_pts"]).sum())
        summary.append(
            f"<tr><td>{_e(pos)}</td><td>{len(g)}</td>"
            f"<td>{_num(g['ours_corr'].mean(), 3)}</td><td>{_num(g['fp_corr'].mean(), 3)}</td>"
            f"<td>{_num(g['ours_top5_pts'].mean())}</td><td>{_num(g['fp_top5_pts'].mean())}</td>"
            f"<td>{_pct(g['ours_top5_hits'].sum() / (5 * len(g)))}</td><td>{_pct(g['fp_top5_hits'].sum() / (5 * len(g)))}</td>"
            f"<td>{better}&ndash;{worse}</td></tr>")
    weekly = []
    for r in cmp.sort_values(["week", "position"], ascending=[False, True]).itertuples():
        diff = r.ours_top5_pts - r.fp_top5_pts
        cls = "pos" if diff > 0.05 else "neg" if diff < -0.05 else ""
        weekly.append(
            f"<tr><td>{int(r.week)}</td><td>{_e(r.position)}</td>"
            f"<td>{r.ours_top5_pts:.1f} <span class='opp'>({r.ours_top5_hits}/5)</span></td>"
            f"<td>{r.fp_top5_pts:.1f} <span class='opp'>({r.fp_top5_hits}/5)</span></td>"
            f"<td class='{cls}'>{diff:+.1f}</td><td>{r.best_top5_pts:.1f}</td>"
            f"<td>{_num(r.ours_corr, 2)} / {_num(r.fp_corr, 2)}</td></tr>")
    return (
        "<h3>Against the FantasyPros expert consensus</h3>"
        '<p class="sub">The same weeks, the same units, the same grades: rank correlation with what each unit '
        f"scored, and each week's top five -- the points they averaged and how many finished top {k}. "
        "Top-5 record: weeks our five outscored theirs, and the reverse.</p>"
        '<div class="scroll"><table><thead><tr><th>Pos</th><th>Weeks</th><th>Corr, ours</th><th>Corr, consensus</th>'
        "<th>Top 5 pts, ours</th><th>Top 5 pts, consensus</th>"
        f"<th>Top-{k} hits, ours</th><th>Top-{k} hits, consensus</th><th>Top-5 record</th></tr></thead>"
        f"<tbody>{''.join(summary)}</tbody></table></div>"
        "<details><summary>Week by week: each top five</summary>"
        '<div class="scroll"><table><thead><tr><th>Week</th><th>Pos</th><th>Ours</th><th>Consensus</th>'
        f"<th>Edge</th><th>Best five</th><th>Corr ours / cons.</th></tr></thead><tbody>{''.join(weekly)}</tbody>"
        "</table></div></details>"
        '<p class="sub">Consensus rankings: data from <a href="https://www.fantasypros.com">FantasyPros</a>, '
        "used for this comparison only.</p>"
    )


def _ledger_section(cfg: Config) -> str:
    ledger = load_ledger(cfg)
    if ledger.empty:
        return ""
    latest = ledger.sort_values(["asof_season", "asof_week"]).groupby(
        ["position", "factor"]
    ).tail(1)
    blocks = []
    for position, grp in latest.groupby("position"):
        grp = grp.reindex(grp["r_hist"].abs().sort_values(ascending=False).index).head(10)
        rows = []
        for row in grp.itertuples():
            delta = row.weight_delta
            cls = "" if (delta is None or not np.isfinite(delta)) else ("pos" if delta > 0 else "neg")
            delta_txt = "--" if (delta is None or not np.isfinite(delta)) else f"{delta:+.3f}"
            rows.append(
                f"<tr><td>{_e(row.label)}</td><td>{_num(row.r_hist, 3)}</td>"
                f"<td>{_num(row.r_current, 3)}</td><td>{_num(row.r_trailing, 3)}</td>"
                f"<td>{_num(row.model_weight, 3)}</td>"
                f"<td class='{cls}'>{delta_txt}</td></tr>"
            )
        blocks.append(
            f"<h3>{_e(position)}</h3>"
            '<div class="scroll"><table><thead><tr><th>Factor</th><th>Hist r</th>'
            "<th>Season r</th><th>Last 4wk</th><th>Weight</th><th>Moved</th></tr></thead>"
            f"<tbody>{''.join(rows)}</tbody></table></div>"
        )
    return (
        "<details><summary>Factor ledger &mdash; what the model is leaning on</summary>"
        "<p class='sub'>Each factor's correlation with actual fantasy points, "
        "historically vs this season. Weights are re-derived every week from a "
        "shrinkage blend of the two.</p>"
        f"{''.join(blocks)}</details>"
    )


def _archive_section(cfg: Config) -> str:
    docs = cfg.docs_dir
    weeks = sorted(
        (int(p.stem.split("_")[1]) for p in docs.glob("week_*.html") if p.stem.split("_")[1].isdigit()),
        reverse=True,
    )
    if not weeks:
        return ""
    links = "".join(f'<a href="week_{w}.html">Week {w}</a>' for w in weeks)
    return f"<h2>Archive</h2><div class='archive'>{links}</div>"


def _footer() -> str:
    return (
        "<footer>"
        "Projections are Vegas-anchored regressions fit on 2021-2025 nflverse data, "
        "re-calibrated weekly against actual results. Floor and ceiling are the 15th "
        "and 85th percentiles of the model's own historical error at that projection "
        "level. Not betting advice."
        "</footer>"
    )


def publish_profiles(
    ranked: dict[str, Rankings],
    cfg: Config | None = None,
    team_panels: dict[str, dict[str, str] | str] | None = None,
) -> PublishResult:
    """Write ``docs/index.html`` and the week's archive copy.

    One page carries every profile, switched client-side, so a single URL on a
    phone home screen covers both leagues.
    """
    cfg = cfg or get_config()
    if not ranked:
        raise ValueError("nothing to publish")
    docs = cfg.docs_dir
    week = next(iter(ranked.values())).week
    try:
        from .dstk_consensus import update as update_consensus

        first = cfg.for_profile(next(iter(ranked)))
        hist = load_history(first)
        season = next(iter(ranked.values())).season
        graded = hist.loc[hist["season"] == season, "week"].unique() if not hist.empty else []
        update_consensus(first, season, week, graded)
    except Exception as exc:  # noqa: BLE001 - a benchmark; never block the page
        import logging

        logging.getLogger(__name__).warning("D/ST and K consensus skipped: %s", exc)
    advice = {}
    for name, panel in (team_panels or {}).items():
        if not isinstance(panel, dict) or "_freshness" not in panel:
            continue
        bound = cfg.for_profile(name)
        # Recheck at publication. Simulations can take minutes and the saved
        # roster may have changed since the report was computed.
        if not panel.get("_blocked"):
            from .league.store import load_snapshot, read_status
            from .roster.page import paused_panel

            status = read_status(bound)
            snap = None
            try:
                snap = load_snapshot(bound, week)
                issue = freshness.advice_issue(snap, status, bound, ranked[name].season, week, datetime.now(UTC))
                if not issue and panel["_sync"] != snap.synced_at:
                    issue = freshness.NO_STATUS
            except Exception:
                issue = freshness.INCOMPLETE
            if issue:
                panel = team_panels[name] = paused_panel(bound, snap, status, issue)
        advice[name] = dict(week=week, season=ranked[name].season, roster_sync=panel.get("_sync"),
                            enabled=not panel.get("_blocked"), reason=panel.get("_issue", ""),
                            team_views=sum(bool(v.get("tabs")) for v in panel.get("_views", {}).values()))
        (bound.results_dir / "advice_status.json").write_text(
            json.dumps(advice[name], indent=2) + "\n", encoding="utf-8")
    from .roster import injury_alerts

    for name in injury_alerts.PROFILES:
        if name not in ranked:
            continue
        bound = cfg.for_profile(name)
        panel = (team_panels or {}).get(name)
        items = panel.pop("_injury_notices", None) if isinstance(panel, dict) else None
        if not advice.get(name, {}).get("enabled"):
            items = None
        injury_alerts.publish(bound, docs, ranked[name].season, week, items, datetime.now(UTC))
    html = render_page(ranked, cfg, team_panels, views=False)

    archive = docs / f"week_{week}.html"
    archive.write_text(html, encoding="utf-8")
    # Re-rendered so the index's archive list includes the week just written.
    index = docs / "index.html"
    index.write_text(render_page(ranked, cfg, team_panels), encoding="utf-8")
    write_views(docs, team_panels)

    payload = {
        "generated_at": datetime.now(UTC).isoformat(),
        "week": week,
        "profiles": {
            name: {
                "label": cfg.for_profile(name).profile_description,
                "season": r.season,
                "line_source": r.line_source,
                "advice": advice.get(name),
                "dst": _json_rows(r.dst),
                "kicker": _json_rows(r.kicker),
            }
            for name, r in ranked.items()
        },
    }
    (docs / "latest.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")

    for asset in ASSETS:
        (docs / asset).write_bytes((STATIC / asset).read_bytes())
    title = cfg.publish["site_title"]
    (docs / "manifest.webmanifest").write_text(json.dumps({
        "name": title, "short_name": title, "start_url": "./", "scope": "./", "display": "standalone",
        "background_color": "#0a0c11", "theme_color": "#0a0c11",
        "icons": [{"src": "icon-192.png", "sizes": "192x192", "type": "image/png"},
                  {"src": "icon-512.png", "sizes": "512x512", "type": "image/png"},
                  {"src": "icon.svg", "sizes": "any", "type": "image/svg+xml"}],
    }, indent=2), encoding="utf-8")

    nojekyll = docs / ".nojekyll"
    if not nojekyll.exists():
        nojekyll.write_text("")
    return PublishResult(index_path=index, archive_path=archive)


def team_panels_for(
    ranked: dict[str, Rankings], cfg: Config, allow_network: bool = True, *, now: datetime | None = None
) -> dict[str, dict[str, str]]:
    """Render the My-team sections (tab key -> HTML, see
    :data:`streamer.roster.page.TABS`) for each profile with a league snapshot.

    Missing or unsafe inputs produce a league warning and public rankings only.
    """
    import logging

    from .league.store import load_snapshot, read_status
    from .roster.page import paused_panel, sync_banner
    from .roster.projections import project_snapshot
    from .roster.vegas import attach as attach_vegas

    log = logging.getLogger(__name__)
    panels: dict[str, dict[str, str]] = {}

    # Load every league first, so the sportsbook props can be pulled once for
    # all of them: pulling per league bought the same games twice.
    loaded: list[tuple[str, Config, object, dict | None, Rankings]] = []
    for name, rankings in ranked.items():
        bound = cfg.for_profile(name)
        status = read_status(bound)
        snap = None
        try:
            try:
                snap = load_snapshot(bound, rankings.week)
            except FileNotFoundError:
                # The last good timestamp is useful, even when the week is wrong.
                try:
                    snap = load_snapshot(bound)
                except FileNotFoundError:
                    pass
            issue = freshness.advice_issue(snap, status, bound, rankings.season, rankings.week,
                                           now or datetime.now(UTC))
            if not issue:
                issue = freshness.slate_issue(snap, rankings)
        except Exception as exc:
            log.warning("%s snapshot check failed (%s)", name, type(exc).__name__)
            issue = freshness.INCOMPLETE
        if issue:
            log.warning("%s advice paused: %s", name, issue)
            panels[name] = paused_panel(bound, snap, status, issue)
            continue
        loaded.append((name, bound, snap, status, rankings))

    if not loaded:
        return panels
    shared = None
    if loaded and allow_network:
        try:
            from .data.props import fetch_props
            from .roster.vegas import teams_for_all

            shared = fetch_props(loaded[0][1], teams=teams_for_all([s for _n, _b, s, _st, _r in loaded]))
            log.info("player props: %d games (%d fetched, %d reused from cache)",
                     shared.events, shared.requested, shared.reused)
        except Exception as exc:  # noqa: BLE001 - props are a bonus column
            log.warning("player props skipped: %s", exc)
        # A second, per-game-priced feed: more books, any day of the week.
        try:
            from datetime import UTC as _UTC
            from datetime import datetime as _dt

            from .data import sgo
            from .data.props import PropsResult

            extra, note = sgo.props_frame(loaded[0][1])
            log.info("SportsGameOdds props: %s", note)
            try:
                from .data import game_lines

                evs, _gnote = sgo.events(loaded[0][1])               # the same pull, from the cache
                games = sgo.without_early(game_lines.parse(evs))
                games["quoted_at"] = sgo.quote_stamps(games["event_id"])
                if games.empty:
                    # Say what the feed's game markets look like (names only) so the reader can be fixed.
                    keys = sorted({k.rsplit("-", 0)[0] for e in evs for k in (e.get("odds") or {})
                                   if k.startswith("points-")})[:12]
                    fields = sorted({f for e in evs for k, o in (e.get("odds") or {}).items() if k.startswith("points-")
                                     for b in (o.get("byBookmaker") or {}).values() if isinstance(b, dict) for f in b})
                    log.info("game lines: none parsed; points keys %s; byBookmaker fields %s", keys, fields)
                else:
                    log.info("game lines: %d quotes, %s", len(games), games.groupby("market")["bookmaker"].nunique().to_dict())
                winds = None
                if allow_network:
                    try:
                        from .roster.weather_skill import game_winds

                        winds = game_winds(loaded[0][1])
                        log.info("wind-unders trial: %d outdoor games with a forecast", len(winds))
                    except Exception as exc:  # noqa: BLE001 - the trial waits for the next refresh
                        log.warning("wind forecasts for the totals trial skipped: %s", exc)
                got = game_lines.build(loaded[0][1], games, winds=winds)
                (loaded[0][1].path("results") / "game_board.json").write_text(json.dumps(got, default=str),
                                                                               encoding="utf-8")
                log.info("game-line board: %d flagged, %d sure bets, %d middles, record %s", len(got.get("rows", [])),
                         len(got.get("arbs", [])), len(got.get("middles", [])), got.get("record"))
            except Exception as exc:  # noqa: BLE001 - a bonus section never blocks the page
                log.warning("game lines skipped: %s", exc)
            for label, fr in (("The Odds API", shared.frame if shared is not None else None), ("SportsGameOdds", extra)):
                if fr is not None and not fr.empty and "stat" in fr:
                    kp = fr[fr["stat"] == "kicking_points"]
                    log.info("kicking-points prices from %s: %d (%d kickers); stats priced: %s", label, len(kp),
                             kp["player"].nunique(), sorted(fr["stat"].dropna().unique().tolist()))
            if not extra.empty:
                if shared is None:
                    shared = PropsResult(extra.iloc[:0], _dt.now(_UTC))
                shared.frame = sgo.merge(shared.frame, extra, loaded[0][1])
                shared.events = max(shared.events, int(shared.frame["event_id"].nunique()))
        except Exception as exc:  # noqa: BLE001 - a second source never blocks the page
            log.warning("SportsGameOdds props skipped: %s", exc)

    if shared is not None and loaded:
        try:
            from .data import props_log, sgo
            from .roster.players import normalize_name as _nn

            lead = loaded[0][2]
            begun = {_nn(p.name) for _n, _b, lg, _s, _r in loaded for p in lg.all_players()
                     if p.team and (p.locked or p.actual_points is not None)}
            near = sgo.without_early(shared.frame)
            if len(near) < len(shared.frame):
                early = shared.frame.drop(near.index)
                props_log.record(early, loaded[0][1], int(lead.season), int(lead.week), begun, name=props_log.EARLY_LOG)
                log.info("early prop lines: %d games, %d players", early["event_id"].nunique(), early["player"].nunique())
            held = props_log.record(near, loaded[0][1], int(lead.season), int(lead.week), begun)
            log.info("prop lines log: %d rows held for week %s", held, lead.week)

        except Exception as exc:  # noqa: BLE001 - a log never blocks the page
            log.warning("prop lines log skipped: %s", exc)

    week_w = None
    if loaded:
        try:
            from .roster.vegas import fit_week_weights

            week_w = fit_week_weights(loaded[0][1])
            log.info("this week's blend: market %.2f (%d graded games), FantasyPros projection %.2f (%d)",
                     week_w.market, week_w.market_games, week_w.consensus, week_w.consensus_games)
            log.info("blend weights by position: %s", week_w.position_note or "pooled")
        except Exception as exc:  # noqa: BLE001
            log.warning("blend weight fit failed, using the priors: %s", exc)
    # Free agents the news has close to signing: ESPN's news is asked for by
    # ESPN id, so a Yahoo player is found by name in the ESPN league.
    from .data import news
    from .roster.players import normalize_name

    espn_ids = {normalize_name(p.name): p.player_id for _n, _b, lg, _s, _r in loaded
                if lg.platform == "espn" for p in lg.all_players()}
    story_ids = {(normalize_name(p.name), p.position, p.team): p.player_id
                 for _, _, lg, _, _ in loaded if lg.platform == "espn" for p in lg.all_players()}
    fp_names: dict[str, str] = {}
    if loaded:
        try:
            from .data import fantasypros as fp

            first = loaded[0]
            ros = fp.rankings(first[1], first[2].season, first[2].week, "ros")
            fp_names = {str(i): str(n) for i, n in zip(ros["fp_id"], ros["name"]) if i is not None and n}
        except Exception as exc:  # noqa: BLE001
            log.warning("FantasyPros ids for news unavailable: %s", exc)
    from .roster import faces

    photos = faces.ON = bool(allow_network and faces.reachable())
    log.info("player photos: %s (%s)", "ESPN's image CDN answers" if photos else "off, ESPN's image CDN not reachable",
             faces.SEEN)
    for name, bound, snap, _status, _rankings in loaded:
        try:
            n = faces.attach(snap, espn_ids) if photos else 0
            if photos:
                log.info("%s: photos for %d players", name, n)
        except Exception as exc:  # noqa: BLE001 - pictures are decoration
            log.warning("player photos for %s skipped: %s", name, exc)
        try:
            for line in news.attach(snap, bound, espn_ids, allow_network=allow_network):
                log.info("%s news: %s", name, line)
            snap._news = news.breaking(snap, bound, espn_ids, fp_names, allow_network=allow_network)
            for line in news.timelines(snap, bound, espn_ids, allow_network=allow_network):
                log.info("%s reported timeline: %s", name, line)
            try:
                from .data import news_llm

                for line in news_llm.shadow(snap, bound, espn_ids, allow_network=allow_network):
                    log.info("%s news read: %s", name, line)
            except Exception as exc:  # noqa: BLE001 - a shadow read never blocks the page
                log.warning("news read for %s skipped: %s", name, exc)
            for line in news.manual_timelines(snap, bound):
                log.info("%s manual timeline: %s", name, line)
            for line in news.qb_calls(snap, bound):
                log.info("%s quarterback news: %s", name, line)
            acted = [f"{n.name}: {n.acted}" for n in snap._news if n.acted]
            log.info("%s breaking news: %d items%s", name, len(snap._news),
                     f"; {'; '.join(acted)}" if acted else "")
        except Exception as exc:  # noqa: BLE001 - news is a bonus; never block the page
            log.warning("player news for %s skipped: %s", name, exc)
    from .roster import play_odds

    try:
        from .roster.projections import load_history as _hist

        play_odds.WEIGHT, graded = play_odds.fit_weight(cfg.for_profile(loaded[0][0]), _hist(loaded[0][1])) \
            if loaded else (0.0, 0)
        log.info("FantasyPros chance to play: weight %.2f (%d graded player-weeks)", play_odds.WEIGHT, graded)
    except Exception as exc:  # noqa: BLE001 - a bonus input
        play_odds.WEIGHT = 0.0
        log.warning("FantasyPros chance-to-play weight skipped: %s", exc)
    from .roster import prop_presence

    try:
        from .roster.projections import load_history as _hist

        steps, counts = prop_presence.fit_steps(cfg.for_profile(loaded[0][0]), _hist(loaded[0][1])) \
            if loaded else ({"has": 0.0, "none": 0.0}, {"has": 0, "none": 0})
        prop_presence.STEP.update(steps)
        log.info("prop presence: steps %s on %s graded player-weeks", {k: round(v, 2) for k, v in steps.items()}, counts)
    except Exception as exc:  # noqa: BLE001 - a bonus input
        prop_presence.STEP.update({"has": 0.0, "none": 0.0})
        log.warning("prop-presence steps skipped: %s", exc)
    from .roster.lineup import use_profile
    from .roster.season import attach_playoffs

    for name, bound, snap, status, rankings in loaded:
        use_profile(bound)                # each league's P(win) calibration, for everything built for it
        try:
            if allow_network:
                log.info("%s: FantasyPros chance to play for %d tagged players", name,
                         play_odds.attach(snap, bound))
        except Exception as exc:  # noqa: BLE001
            log.warning("FantasyPros chance to play for %s skipped: %s", name, exc)
        try:
            if shared is not None:
                log.info("%s: prop lines read for %d tagged players", name, prop_presence.attach(snap, sgo.without_early(shared.frame)))
        except Exception as exc:  # noqa: BLE001
            log.warning("prop presence for %s skipped: %s", name, exc)
        try:
            attach_playoffs(snap, bound)
            projected = project_snapshot(snap, bound, rankings, allow_network=allow_network, now=now)
            issue = freshness.projection_issue(snap, projected, rankings)
            if issue:
                log.warning("%s advice paused: %s", name, issue)
                panels[name] = paused_panel(bound, snap, status, issue)
                continue
            snap._platform_weight = (projected.platform_weight, projected.platform_games)
            try:
                attach_vegas(snap, bound, allow_network=allow_network and shared is not None,
                             prefetched=shared)
            except Exception as exc:  # noqa: BLE001 - props are a bonus column
                log.warning("player props for %s skipped: %s", name, exc)
            # The FantasyPros consensus first: its projection is one of this
            # week's second forecasts, its rankings one of the season's.
            has_fp = False
            try:
                from .roster import consensus

                has_fp = consensus.attach(snap, bound) > 0
                if has_fp:
                    consensus.log_week(snap, bound)       # our own numbers, before any blend
            except Exception as exc:  # noqa: BLE001 - the consensus is a bonus input
                log.warning("FantasyPros consensus for %s skipped: %s", name, exc)
            try:
                from .roster import sleeper_proj

                sleeper_proj.attach(snap, bound, allow_network=allow_network)
            except Exception as exc:  # noqa: BLE001 - Sleeper's projection is a bonus input
                log.warning("Sleeper projections for %s skipped: %s", name, exc)
            try:
                from .roster.vegas import blend_market

                from .roster.vegas import fit_platform_catch_up

                catch_up = 0.0
                if bound._profile.get("platform_catch_up") is not None:
                    try:
                        from .roster.projections import load_history as _hist

                        catch_up, graded = fit_platform_catch_up(bound, _hist(bound))
                        log.info("%s: a last step toward the platform's own projection, %.2f of the way "
                                 "(%d graded player-weeks)", name, catch_up, graded)
                    except Exception as exc:  # noqa: BLE001 - a bonus step; never block the page
                        log.warning("platform catch-up for %s skipped: %s", name, exc)
                blend_market(snap, bound, weight=week_w.market if week_w else None,
                             consensus_weight=week_w.consensus if week_w else 0.0,
                             by_position=week_w.by_position if week_w else None, platform_weight=catch_up)
                snap._week_weights = week_w
            except Exception as exc:  # noqa: BLE001 - the second forecasts are bonus inputs
                log.warning("this week's blend for %s skipped: %s", name, exc)
            try:
                play_odds.record(snap, bound)
            except Exception as exc:  # noqa: BLE001 - a log must never block the page
                log.warning("chance-to-play log for %s skipped: %s", name, exc)
            try:
                prop_presence.record(snap, bound)
            except Exception as exc:  # noqa: BLE001 - a log must never block the page
                log.warning("prop-presence log for %s skipped: %s", name, exc)
            try:
                from .roster import stat_projections
                from .roster.vegas import log_projections

                try:
                    log.info("%s: per-stat projections for %d players", name, stat_projections.attach(snap, bound))
                except Exception as exc:  # noqa: BLE001 - the split is logged when it can be
                    log.warning("per-stat projections for %s skipped: %s", name, exc)
                log_projections(snap, bound)
            except Exception as exc:  # noqa: BLE001 - a log must never block the page
                log.warning("projection log for %s skipped: %s", name, exc)
            try:
                from .roster import lottery

                if lottery.enabled(snap, bound):
                    windows = lottery.lottery_tickets(snap, bound)
                    bars = windows[0].bars if windows else {}
                    lottery.log_tickets(snap, bound, windows, bars)
            except Exception as exc:  # noqa: BLE001 - a log must never block the page
                log.warning("lottery ticket log for %s skipped: %s", name, exc)
            try:
                from .roster import unit_drift, unit_props

                unit_drift.record(bound, snap, rankings)
                log.info("%s: kicker and defence lines: %d logged, %d on cards", name,
                         unit_props.log_week(snap, bound, rankings), unit_props.annotate(snap, rankings))
            except Exception as exc:  # noqa: BLE001 - a log must never block the page
                log.warning("kicker/defence line log for %s skipped: %s", name, exc)
            season_w = None
            if has_fp:
                try:
                    from .roster import consensus
                    from .roster.projections import load_history

                    season_w = consensus.season_weight(bound, load_history(bound))
                    moved = consensus.blend_season(snap, season_w[0])
                    snap._season_weight = season_w
                    log.info("consensus weight in season values %.2f (%d graded games); %d players moved",
                             season_w[0], season_w[1], moved)
                except Exception as exc:  # noqa: BLE001 - the consensus is a bonus input
                    log.warning("FantasyPros season blend for %s skipped: %s", name, exc)
            try:
                from .roster import signing_cards

                signing_cards.refresh_prices(snap)
                if allow_network:
                    signing_cards.record(snap, bound)
            except Exception as exc:
                log.warning("signing diagnostics for %s skipped: %s", name, type(exc).__name__)
            try:
                from .roster.vegas import log_season_values

                log_season_values(snap, bound)
            except Exception as exc:  # noqa: BLE001 - a log must never block the page
                log.warning("season value log for %s skipped: %s", name, exc)
            try:
                from .roster import value_trend

                n_prev = value_trend.attach(snap, bound)
                n_rec = value_trend.record(snap, bound)
                log.info("%s: season values vs last week for %d players (%d recorded)", name, n_prev, n_rec)
            except Exception as exc:  # noqa: BLE001 - a badge must never block the page
                log.warning("season value trend for %s skipped: %s", name, exc)
            try:
                from .roster import scoring_check
                from .roster.projections import load_history

                scoring_check.check(snap, load_history(bound))
                scoring_check.check_sheet(snap, bound._profile)
            except Exception as exc:  # noqa: BLE001 - a check must never block the page
                log.warning("scoring check for %s skipped: %s", name, exc)
            try:
                from .roster import game_log

                snap._game_log = game_log.build(snap, bound, story_ids)
                log.info("%s: game logs for %d players", name, len(snap._game_log))
            except Exception as exc:  # noqa: BLE001 - the sheet is a bonus
                log.warning("game logs for %s skipped: %s", name, exc)
            try:
                from .roster import league_trades

                # Kept only on a live run: an offline build (tests, the golden
                # check) reads the log and leaves the rosters as they were.
                snap._league_trades = (league_trades.record(bound, snap) if allow_network
                                       else league_trades.logged(bound, snap.season))
            except Exception as exc:  # noqa: BLE001 - a card's extra; never block the page
                log.warning("trades made in %s skipped: %s", name, exc)
            game_day = is_game_day(now)
            # (Not ``shared``: that is the sportsbook props pulled for every league.)
            view_shared = {}
            panels[name] = _team_panel(snap, bound, rankings, projected, status, primary=True,
                                       shared=view_shared, game_day=game_day, log_waivers=allow_network)
            panels[name]["_freshness"] = sync_banner(bound, snap)
            panels[name]["_sync"] = snap.synced_at
            log.info("%s advice enabled for week %d, roster sync %s", name, snap.week, freshness.eastern(snap.synced_at))
            view_shared["odds"] = getattr(snap, "_season_odds", None)
            panels[name]["_gamelog"] = getattr(snap, "_game_log", None)
            # This week's simulated points for each player, on the top of his game log.
            for rec in (panels[name]["_gamelog"] or {}).values():
                d = (panels[name].get("_pdists") or {}).get(rec.get("pid"))
                if d:
                    rec["d"] = d
                f = (getattr(snap, "_weekly", None) or {}).get(rec.get("pid"))
                if f:
                    rec["f"] = f
            views = _team_views(snap, bound, rankings, projected, shared=view_shared, game_day=game_day)
            if views:
                panels[name]["_views"] = views
                panels[name]["_me"] = snap.my_team.name
        except Exception as exc:  # noqa: BLE001
            log.warning("%s advice paused (%s)", name, type(exc).__name__)
            panels[name] = paused_panel(bound, snap, status, freshness.PROJECTIONS)
    loaded = [entry for entry in loaded if not panels[entry[0]].get("_blocked")]
    if loaded and allow_network:
        # The betting board, once every league's per-stat projections are on.
        try:
            from .data import betting, props_log
            from .roster.players import normalize_name as _nn

            begun = {_nn(p.name) for _n, _b, lg, _s, _r in loaded for p in lg.all_players()
                     if p.team and (p.locked or p.actual_points is not None)}
            ours = {}
            for _n, _b, lg, _s, _r in loaded:
                for p in lg.all_players():
                    # Props assume he plays: a tagged player's split carries his injury discount.
                    if p.stat_projection and not p.status:
                        ours.setdefault(_nn(p.name), p.stat_projection)
            path = props_log.path(loaded[0][1])
            if path.exists():
                got = betting.build(loaded[0][1], pd.read_parquet(path), begun, ours=ours)
                log.info("betting board: %d sides priced (%d way off), %d new flags, record %s", got["sides"],
                         got.get("way_off", 0), got["new_flags"], got["record"])
        except Exception as exc:  # noqa: BLE001 - a bonus tab never blocks the page
            log.warning("betting board skipped: %s", exc)
    return panels


def publish(rankings: Rankings, cfg: Config | None = None) -> PublishResult:
    """Publish a single profile's rankings."""
    cfg = cfg or get_config()
    return publish_profiles({cfg.profile: rankings}, cfg)


def _json_rows(frame: pd.DataFrame) -> list[dict]:
    if frame is None or frame.empty:
        return []
    cols = [
        c for c in ("rank", "display_name", "team", "opponent", "is_home",
                    "expected_points", "floor", "ceiling", "p_top12", "p_bust",
                    "expected_points_allowed", "two_week_hold", "next_rank", "rationale")
        if c in frame.columns
    ]
    out = frame[cols].copy()
    return json.loads(out.to_json(orient="records"))


# ---------------------------------------------------------------------------
# Any team's view: the same tabs, seen from another team in the league
# ---------------------------------------------------------------------------
#: Tabs whose content is about one team (the rest are league-wide).
VIEW_TABS = ("hub", "lineup", "roster", "waivers", "trades", "season")
#: Lighter settings for another team's view (DECISIONS.md, "Any team's view").
LIGHT = {"lineup_sims": 5000, "title_sims": 1500, "add_skill": 40, "add_units": 3, "add_drops": 3,
         "add_sims": 3000}


def _light_cfg(bound: Config) -> Config:
    import copy

    raw = copy.deepcopy(bound.raw)
    raw["roster"]["sims"] = LIGHT["lineup_sims"]
    return Config(raw=raw, root=bound.root, profile=bound.profile)


def _team_panel(snap, bound: Config, rankings, projected, status, primary: bool = True,
                light: bool = False, seen=None, shared: dict | None = None,
                game_day: bool = False, log_waivers: bool = False) -> dict[str, str]:
    """One team's tabs (tab key -> HTML). ``primary`` is your own team: it
    alone writes the logs (odds, scorecard) and carries the sections only you
    use (every team's lineup, the trade evaluator, waiver plans). ``light``
    runs fewer simulations, for another team's view. ``shared`` carries what
    the league's views have in common: your season odds (every team's title
    and playoff odds are read off that one simulation) and the lighter season
    simulation the light views price their moves on (built by the first).
    On game day skip the trade search and reprice pickups on the current roster."""
    import logging

    from .roster.matchup import build_report
    from .roster.page import team_sections
    from .roster.waivers import recommend

    log = logging.getLogger(__name__)
    name = bound.profile
    cfg = _light_cfg(bound) if light else bound
    report = build_report(snap, cfg, every=primary)
    report.light = light
    if primary:
        try:
            from .roster import all_lineups

            report.all_lineups = all_lineups.build(snap, report.optimisation, sims=int(bound.raw["roster"]["sims"]),
                                                  my_ideal=report.optimisation_ideal)
        except Exception as exc:  # noqa: BLE001 - a bonus section
            log.warning("every team's best lineup for %s skipped: %s", name, exc)
        try:
            from .roster import scorecard
            from .roster.projections import load_history

            report.scorecard = scorecard.build(bound, load_history(bound), snap.platform.upper()
                                               if snap.platform != "yahoo" else "Yahoo")
            season_w = getattr(snap, "_season_weight", None)
            if season_w is not None:
                from .data.fantasypros import conf as fp_conf

                report.scorecard.season_weight = {
                    "weight": round(season_w[0], 2), "games": season_w[1],
                    "measured": season_w[1] >= int(fp_conf(bound).get("season_min_games", 150))}
            scorecard.save(bound, report.scorecard)
        except Exception as exc:  # noqa: BLE001 - grading is a bonus section
            log.warning("scorecard for %s skipped: %s", name, exc)
        try:
            from .roster import start_benchmark

            report.start_scorecard = start_benchmark.publish(bound, snap.season, live=log_waivers)
        except Exception as exc:
            log.warning("Crowd scorecard for %s skipped (%s)", name, type(exc).__name__)
    engine = None
    rules = snap.rules or {}
    in_playoffs = rules.get("playoff_teams") and snap.week > int(rules.get("regular_season_weeks") or 14)
    if getattr(snap, "_playoff_warning", ""):
        log.warning("%s championship simulation withheld: %s", name, snap._playoff_warning)
    elif rules.get("schedule") or in_playoffs:
        if seen is None:
            try:
                from .roster import perception
                from .roster.projections import load_history

                seen = perception.for_snapshot(snap, load_history(bound))
            except Exception as exc:  # noqa: BLE001
                log.warning("market view for %s skipped: %s", name, exc)
        engine = None
        try:
            from .roster import add_drop
            from .roster.title_moves import TitleEngine

            extra = [o.player for o in report.pickups] + (
                add_drop.candidates(snap, LIGHT["add_skill"], LIGHT["add_units"]) if light
                else add_drop.candidates(snap))
            reuse = (shared or {}).get("model") if light else None
            engine = TitleEngine(snap, bound, extra=extra, model=reuse,
                                 **({"n_sims": LIGHT["title_sims"]} if light
                                    else {"confirm_sims": int(bound.raw["roster"].get("confirm_sims", 24000))}))
            # What each remaining week is worth to this team's title odds: the Waivers tab
            # drops its this-week part when this week is worth nothing (a bye, or out).
            snap._week_values = dict(engine.week_weights or {})
            if light and shared is not None and reuse is None:
                shared["model"] = engine.model
            engine.market = {pid: s.value for pid, s in (seen or {}).items()}
            report.season = engine.model.odds()
            odds = (shared or {}).get("odds")
            if not primary and odds is not None and snap.my_team.team_id in odds.team_ids:
                import dataclasses

                # Every team's odds off your simulation, so the views agree.
                report.season = dataclasses.replace(odds, mine=odds.team_ids.index(snap.my_team.team_id))
            if primary:
                log.info("%s championship simulation week %d: %d teams with title odds, total %.6f, %d byes",
                         name, snap.week, int((report.season.p_title > 0).sum()), report.season.p_title.sum(),
                         int(report.season.p_bye.sum()))
                snap._season_odds = report.season
                try:
                    from .roster import weekly

                    snap._weekly = weekly.build(engine.model, snap, bound)
                except Exception as exc:  # noqa: BLE001 - a card's extra; never block the page
                    log.warning("weekly projections for %s skipped: %s", name, exc)
            if primary:
                try:
                    from .roster import odds_log

                    odds_log.record(bound, snap, report.season)
                    odds_log.record_weeks(bound, snap, engine.model)
                    graded = odds_log.grade(bound, snap)
                    if graded:
                        log.info("%s: season odds graded: %s", name, graded["by_week"])
                except Exception as exc:  # noqa: BLE001 - a log must never block the page
                    log.warning("odds log for %s skipped: %s", name, exc)
            report.objective = getattr(engine, "objective", "title")
            # Use the same playoff draws for every team, including game-day
            # views which rebuild the lineup without their own title engine.
            if primary and shared is not None and engine.model.postseason is not None:
                shared["playoff_stakes"] = {t.team_id: engine.model.stakes(t.team_id) for t in snap.teams}
                active = sum(s.playoff.status == "active" for s in shared["playoff_stakes"].values())
                log.info("%s playoff Hub week %d: %d teams with open knockout games", name, snap.week, active)
            report.stakes = ((shared or {}).get("playoff_stakes", {}).get(snap.my_team.team_id)
                             or engine.model.stakes(snap.my_team.team_id))
            report.title_moves = engine.moves(5)
            report.passed = engine.passed
            report.waiver_rank = engine.rank
            try:
                from .roster import unit_drift as _ud

                report.unit_drift = _ud.load(bound, int(snap.season), int(snap.week))
            except Exception as exc:  # noqa: BLE001 - a bonus note
                log.warning("unit drift for %s skipped: %s", name, exc)
            try:
                report.blocks = engine.blocks()
                report.block_screen = getattr(engine, "block_screen", None)
            except Exception as exc:  # noqa: BLE001 - a bonus card
                log.warning("blocks for %s skipped: %s", name, exc)
            try:
                if engine.base_playoffs >= 0.99 and report.stakes is not None and report.stakes.games:
                    report.seeding = engine.model.seeding(snap.my_team.team_id)
            except Exception as exc:  # noqa: BLE001 - a bonus card
                log.warning("seeding card for %s skipped: %s", name, exc)
            try:
                from .roster.title_moves import TitleEngine as _TE

                if engine.base_playoffs > 0.0 and _TE._hold_units_now(snap, bound, engine.base_playoffs):
                    report.unit_table = engine.unit_table(snap)
                if engine.base_playoffs > 0.0 and engine.playoff_weeks_ahead(snap):
                    report.qb_table = engine.unit_table(snap, per=4, positions=("QB",))
            except Exception as exc:  # noqa: BLE001 - a bonus table
                log.warning("playoff units table for %s skipped: %s", name, exc)
            try:
                report.path = engine.model.path(snap.my_team.team_id)
            except Exception as exc:  # noqa: BLE001 - a bonus card
                log.warning("playoff path for %s skipped: %s", name, exc)
            try:
                from .roster import dropped, final_week
                from .roster.matchup import check_title_moves, price_pickups

                dropped.attach(report, engine)
                check_title_moves(report)
                final_week.keep_starters(report, engine)
                price_pickups(report, engine)
            except Exception as exc:  # noqa: BLE001 - pickups keep their P(win) without it
                log.warning("pricing this week's pickups for %s skipped: %s", name, exc)
            try:
                from .roster.roster_view import roster_values

                report.roster_values = roster_values(engine, report, seen)
            except Exception as exc:  # noqa: BLE001 - a bonus section
                log.warning("roster values for %s skipped: %s", name, exc)
            try:
                from .roster import top_players

                report.top_players = top_players.build(snap, engine.model, seen)
            except Exception as exc:  # noqa: BLE001 - a bonus section
                log.warning("top players for %s skipped: %s", name, exc)
        except Exception as exc:  # noqa: BLE001 - odds are a bonus section
            log.warning("title engine for %s skipped: %s", name, exc)
            engine = None
        if engine is not None:
            try:
                from .roster import add_drop

                report.add_drop = (add_drop.build(engine, report, n_drops=LIGHT["add_drops"],
                                                  n_sims=LIGHT["add_sims"], n_full=0,
                                                  n_skill=LIGHT["add_skill"], n_units=LIGHT["add_units"])
                                   if light else add_drop.build(engine, report))
            except Exception as exc:  # noqa: BLE001 - a bonus section
                log.warning("add/drop table for %s skipped: %s", name, exc)
            if primary and not game_day:
                try:
                    from .roster.waiver_plans import PlanFinder

                    report.plans = PlanFinder(engine, report.title_moves, seen=seen).find(3)
                except Exception as exc:  # noqa: BLE001
                    log.warning("waiver plans for %s skipped: %s", name, exc)
            finder = None
            trading_closed = False
            try:
                from .roster.trades import TradeFinder, days_to_deadline

                left = days_to_deadline(snap)
                if left is not None and left < 0:
                    log.info("%s: trading has closed; no trades searched", name)
                    if not game_day and not light:
                        # Kept for the evaluator's pickups (its trade half is hidden).
                        finder = TradeFinder(snap, engine.model, seen=seen)
                        trading_closed = True
                elif game_day:
                    log.info("%s: game day: trade search paused", name)
                elif light:
                    pass                    # other teams' trades are not shown (only yours and full views)
                else:
                    finder = TradeFinder(snap, engine.model, seen=seen,
                                         check=engine.confirmation().model if engine.confirm else None)
                    report.trades = finder.find(5)
            except Exception as exc:  # noqa: BLE001
                log.warning("trade finder for %s skipped: %s", name, exc)
            if finder is not None and not light:
                try:
                    from .roster import trade_eval

                    report.trade_eval = trade_eval.export(snap, engine.model, finder, getattr(finder, "priced", []))
                    report.trade_eval["closed"] = trading_closed
                    report.trade_eval["week"] = trade_eval.week_context(report, engine.model, snap)
                    log.info("trade evaluator for %s: %s", name, report.trade_eval.get("check"))
                    if primary:
                        from .roster import league_trades

                        report.league_trades = [(t, league_trades.price(report.trade_eval, t))
                                                for t in getattr(snap, "_league_trades", None) or []]
                except Exception as exc:  # noqa: BLE001 - a bonus section
                    log.warning("trade evaluator for %s skipped: %s", name, exc)
    if primary:
        try:
            from .roster import final_week

            report.final_week = final_week.build(report)
        except Exception as exc:  # noqa: BLE001 - a bonus section never blocks the page
            log.warning("last-week section for %s skipped: %s", name, exc)
        try:
            from .roster import would_start

            report.would_start = would_start.build(report, engine.worth_mean() if engine is not None else None)
        except Exception as exc:  # noqa: BLE001 - a bonus answer never blocks the page
            log.warning("would-start answers for %s skipped: %s", name, exc)
    try:
        from .roster import sanity

        held = sanity.apply(snap, report)
        if held:
            log.warning("%s: %d recommendation(s) held back by the sanity checks", name, len(held))
            if primary:
                report.notes.append(sanity.note(held))
        if primary or held:
            sanity.record(bound, snap, held)
    except Exception as exc:  # noqa: BLE001 - a check must never block the page
        log.warning("sanity checks for %s skipped: %s", name, exc)
    try:
        from .roster import rec_log

        rec_log.record(bound, snap, report, getattr(engine, "model", None), light=light, mine=primary)
    except Exception as exc:  # noqa: BLE001 - a log must never block the page
        log.warning("recommendation log for %s skipped: %s", name, exc)
    if log_waivers and primary and not game_day and engine is not None:
        try:
            from .roster import waiver_log

            count = waiver_log.forecast(bound, snap, report, engine)
            log.info("%s waiver forecasts: %d new players", name, count)
        except Exception as exc:
            log.warning("%s waiver forecasts unavailable (%s)", name, type(exc).__name__)
    if log_waivers and primary:
        try:
            from .roster import waiver_calibration

            waiver_calibration.save(bound)
        except Exception as exc:
            log.warning("%s waiver evaluation unavailable (%s)", name, type(exc).__name__)
    report.notes.extend(n for n in projected.notes if "not playing" in n)
    report.notes.extend(projected.lock_notes)
    moves = recommend(snap, min_gain=float(bound.raw["roster"]["waiver_min_gain"]))
    if log_waivers and primary and snap.my_team.team_id not in getattr(snap, "_playoff_byes", set()):
        try:
            from .roster import injury_actions

            n = injury_actions.record(snap, report.optimisation, bound)
            log.info("%s injury actions recorded %d", name, n)
        except Exception as exc:
            log.warning("Injury action tracking unavailable (%s)", type(exc).__name__)
    panel = team_sections(snap, report, moves, cfg)
    if primary:
        from .roster import injury_alerts

        if log_waivers:
            panel["_injury_notices"] = list(injury_alerts.notices(snap, report.optimisation))
        panel["hub"] += injury_alerts.links(snap.profile)

        from .roster.page import unit_pwin

        try:
            panel["_units"] = unit_pwin(report)
        except Exception as exc:  # noqa: BLE001 - a bonus column
            log.warning("unit P(win) for the rankings skipped: %s", exc)
        try:
            from .roster import sim_dist

            panel["_dist"] = sim_dist.matchup(report.optimisation, snap.my_team.name, report.opponent_name)
            panel["_pdists"] = sim_dist.players(report.optimisation)
            # A fixed score is a bye or a player ruled out as often as a game
            # that is over: say which, so a bye's zero is not called final.
            for p in snap.all_players():
                d = panel["_pdists"].get(p.player_id)
                if d is not None and "fixed" in d:
                    d["why"] = "bye" if p.on_bye else "out" if (p.is_out and not p.locked) else "final"
        except Exception as exc:  # noqa: BLE001 - the charts are a bonus
            log.warning("score distributions skipped: %s", exc)
    return panel


def view_as(snap, team_id: str):
    """A copy of the snapshot seen from ``team_id``: that team is "yours"
    and its opponent this week comes from the schedule."""
    import copy

    from .league.model import Matchup
    from .roster.all_lineups import pairings

    opp = pairings(snap).get(str(team_id))
    view = copy.deepcopy(snap)
    for t in view.teams:
        t.is_mine = str(t.team_id) == str(team_id)
    view.matchup = Matchup(week=int(snap.week), my_team_id=str(team_id), opponent_team_id=opp) if opp else None
    return view


def is_game_day(now: datetime | None = None) -> bool:
    """Sunday's games under way: from 12:30 on Sunday to 4:00 on Monday,
    US Eastern. ``STREAMER_GAME_DAY`` (1/0) overrides, for testing."""
    import os
    from zoneinfo import ZoneInfo

    forced = os.environ.get("STREAMER_GAME_DAY", "").strip()
    if forced in ("0", "1"):
        return forced == "1"
    et = (now or datetime.now(UTC)).astimezone(ZoneInfo("America/New_York"))
    minutes = et.hour * 60 + et.minute
    return (et.weekday() == 6 and minutes >= 12 * 60 + 30) or (et.weekday() == 0 and minutes < 4 * 60)


def _team_views(snap, bound: Config, rankings, projected, shared: dict | None = None,
                game_day: bool = False) -> dict[str, dict]:
    """Every other team's tabs (team id -> {name, full, tabs, note}). Teams
    named in ``roster.views.full`` get the full simulations; the rest the
    lighter settings, priced on one lighter season simulation shared by all
    of them; every team's title and playoff odds come from yours (with
    ``roster.views.only_full``, only the ``full`` teams are built). On game
    day only the lineup, this week's win odds and the summary are rebuilt;
    older recommendations are withheld. Stops starting new
    views past ``roster.views.budget_minutes``; a team left out says so."""
    import dataclasses
    import logging
    import time

    from .roster.matchup import build_report
    from .roster.page import team_sections

    log = logging.getLogger(__name__)
    conf = (bound.raw.get("roster") or {}).get("views") or {}
    if not conf.get("enabled", True):
        return {}
    shared = {} if shared is None else shared
    full = {str(n).strip().lower() for n in conf.get("full", [])}
    budget = float(conf.get("budget_minutes", 20)) * 60
    seen = None
    if not game_day:
        try:
            from .roster import perception
            from .roster.projections import load_history

            seen = perception.for_snapshot(snap, load_history(bound))
        except Exception as exc:  # noqa: BLE001
            log.warning("market view for %s skipped: %s", bound.profile, exc)
    me = snap.my_team.team_id
    others = sorted((t for t in snap.teams if t.team_id != me),
                    key=lambda t: (t.name.strip().lower() not in full, t.name.lower()))
    if conf.get("only_full"):
        others = [t for t in others if t.name.strip().lower() in full]       # the rest are not built at all
    odds = shared.get("odds")
    out: dict[str, dict] = {}
    t0 = time.monotonic()
    for team in others:
        is_full = team.name.strip().lower() in full
        tid = str(team.team_id)
        if time.monotonic() - t0 > budget:
            out[tid] = {"name": team.name, "full": is_full, "tabs": None}
            continue
        start = time.monotonic()
        try:
            view = view_as(snap, team.team_id)
            if game_day:
                cfg = bound if is_full else _light_cfg(bound)
                report = build_report(view, cfg)
                report.light = not is_full
                if odds is not None and tid in odds.team_ids:
                    report.season = dataclasses.replace(odds, mine=odds.team_ids.index(tid))
                report.stakes = shared.get("playoff_stakes", {}).get(tid)
                panel = team_sections(view, report, [], cfg)
                tabs = {k: panel[k] for k in ("hub", "lineup", "kpis") if panel.get(k)}
                if panel.get("streams"):
                    tabs["team_streams"] = panel["streams"]
                note = "Game day. Only the current lineup, odds and summary are shown for this team."
                out[tid] = {"name": team.name, "full": is_full, "tabs": tabs, "note": note,
                            "built_at": datetime.now(UTC).isoformat(timespec="minutes")}
            else:
                panel = _team_panel(view, bound, rankings, projected, None, primary=False, light=not is_full,
                                    seen=seen, shared=shared)
                tabs = {k: panel[k] for k in (*VIEW_TABS, "kpis") if panel.get(k)}
                if panel.get("streams"):
                    tabs["team_streams"] = panel["streams"]
                out[tid] = {"name": team.name, "full": is_full, "tabs": tabs,
                            "built_at": datetime.now(UTC).isoformat(timespec="minutes")}
        except Exception as exc:  # noqa: BLE001 - one team's view never blocks the page
            log.warning("%s team view skipped (%s)", bound.profile, type(exc).__name__)
            out[tid] = {"name": team.name, "full": is_full, "tabs": None}
        log.info("%s: team view (%s%s) in %.0fs", bound.profile, "full" if is_full else "light",
                 ", game day" if game_day else "", time.monotonic() - start)
    return out

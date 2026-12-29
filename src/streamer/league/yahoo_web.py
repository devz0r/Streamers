"""Read a Yahoo league the way your browser does.

Yahoo stopped provisioning the Fantasy Sports API to new applications in 2026,
so the developer API is closed to most people. The fantasy website is not: it
serves your roster to your own logged-in session every time you open it. This
module uses that same session -- the cookie header copied out of a browser --
exactly as the ESPN adapter uses ``espn_s2``/``SWID``.

The trade is honest and worth stating: this reads pages meant for a browser,
so Yahoo changing their markup can break it, and a session cookie expires
every few months and has to be re-copied. Nothing here writes to a league or
touches an account that is not the cookie owner's own.

``probe`` exists because the parser cannot be written blind: it reports the
*shape* of what comes back -- status, whether the session is still logged in,
which embedded JSON blobs and tables are present -- without echoing cookies or
dumping page content.
"""

from __future__ import annotations

import json
import logging
import os
import re
from dataclasses import dataclass, field
from typing import Any

import numpy as np

from .model import PlayerRow
from .start_rates import percentage

log = logging.getLogger(__name__)

BASE = "https://football.fantasysports.yahoo.com"

#: A browser-shaped User-Agent. Yahoo serves a different (or no) page to
#: something that announces itself as a script.
USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36"
)


#: Cookies that are noise for our purposes -- analytics, ad and consent
#: trackers. Dropping them shortens the header and narrows what is stored.
_JUNK_PREFIXES = ("_ga", "_gid", "_gcl", "_fbp", "_uetsid", "_uetvid", "fpc",
                  "gpp", "cmp", "axids", "tbla_id", "_cb", "__gads", "__gpi")


def normalize_cookie(raw: str, drop_junk: bool = False) -> str:
    """Turn whatever the person pasted into a Cookie header.

    Browsers offer cookies in several shapes and none of them is the one an
    HTTP client wants. Accepted here:

    * an actual ``Cookie:`` header -- ``a=1; b=2`` -- used as-is;
    * rows copied out of the DevTools storage table, where each line is
      ``name<TAB>value<TAB>domain<TAB>path<TAB>expiry...``;
    * one ``name=value`` per line.

    Asking someone to hand-assemble twenty pairs into one line is asking for a
    silent typo, and a malformed cookie fails as "logged out", which looks
    like the wrong problem entirely.
    """
    text = (raw or "").strip()
    if not text:
        return ""
    pairs: list[tuple[str, str]] = []

    lines = [ln for ln in text.splitlines() if ln.strip()]
    tabular = any("\t" in ln for ln in lines)
    if tabular or len(lines) > 1:
        for line in lines:
            line = line.rstrip(";").strip()
            if "\t" in line:
                cells = [c.strip() for c in line.split("\t") if c.strip()]
                if len(cells) >= 2 and "=" not in cells[0]:
                    pairs.append((cells[0], cells[1]))
                    continue
                line = cells[0] if cells else ""
            # A line that is itself a header fragment, or one pair.
            for chunk in line.split(";"):
                chunk = chunk.strip()
                if "=" in chunk:
                    name, _, value = chunk.partition("=")
                    if name.strip():
                        pairs.append((name.strip(), value.strip()))
    else:
        for chunk in text.split(";"):
            chunk = chunk.strip()
            if "=" in chunk:
                name, _, value = chunk.partition("=")
                if name.strip():
                    pairs.append((name.strip(), value.strip()))

    seen: dict[str, str] = {}
    for name, value in pairs:
        if drop_junk and name.lower().startswith(_JUNK_PREFIXES):
            continue
        seen[name] = value            # last one wins, as a browser would
    return "; ".join(f"{k}={v}" for k, v in seen.items())


def cookie_names(cookie: str) -> list[str]:
    """Just the names, for diagnostics that must not echo values."""
    return [c.partition("=")[0].strip() for c in (cookie or "").split(";") if "=" in c]


def credentials() -> dict[str, str | None]:
    """Cookie header and league identifiers from the environment."""
    return {
        "cookie": normalize_cookie(os.environ.get("YAHOO_COOKIE", "")) or None,
        "league_id": os.environ.get("YAHOO_LEAGUE_ID", "").strip() or None,
        "team_id": os.environ.get("YAHOO_TEAM_ID", "").strip() or None,
    }


def _session(cookie: str):
    import requests

    s = requests.Session()
    s.headers.update({
        "User-Agent": USER_AGENT,
        "Cookie": cookie,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
    })
    return s


def fetch(url: str, cookie: str, timeout: float = 25.0):
    """GET ``url`` with the browser session. Returns the response."""
    return _session(cookie).get(url, timeout=timeout, allow_redirects=True)


def looks_logged_out(resp) -> bool:
    """Whether Yahoo bounced us to a login wall instead of the page."""
    final = str(getattr(resp, "url", "")).lower()
    if any(k in final for k in ("login", "signin", "account/challenge")):
        return True
    body = (resp.text or "")[:4000].lower()
    return "sign in" in body and "fantasy" not in body


# ---------------------------------------------------------------------------
# Embedded JSON
# ---------------------------------------------------------------------------
#: Yahoo front ends embed their state in a script tag. The exact variable has
#: changed over the years, so several spellings are tried.
_JSON_PATTERNS = (
    re.compile(r"root\.App\.main\s*=\s*(\{.*?\});", re.S),
    re.compile(r"window\.__INITIAL_STATE__\s*=\s*(\{.*?\});", re.S),
    re.compile(r"window\.__PRELOADED_STATE__\s*=\s*(\{.*?\});", re.S),
    re.compile(r'<script[^>]+type="application/json"[^>]*>(\{.*?\})</script>', re.S),
)


def embedded_json(html: str) -> dict[str, Any] | None:
    """The page's embedded state object, if one of the known shapes is there."""
    for pattern in _JSON_PATTERNS:
        m = pattern.search(html or "")
        if not m:
            continue
        try:
            return json.loads(m.group(1))
        except ValueError:
            continue
    return None


# ---------------------------------------------------------------------------
# Probe
# ---------------------------------------------------------------------------
@dataclass
class ProbeResult:
    """What a page looks like, in terms safe to print."""

    url: str
    status: int = 0
    final_url: str = ""
    logged_out: bool = False
    bytes: int = 0
    title: str = ""
    json_blob: str = ""
    json_top_keys: list[str] = field(default_factory=list)
    tables: list[str] = field(default_factory=list)
    hints: list[str] = field(default_factory=list)
    error: str = ""

    def lines(self) -> list[str]:
        if self.error:
            return [f"  {self.url}", f"    ERROR {self.error}"]
        if not self.status:                     # a summary over several pages
            return [f"  {self.url}"] + [f"    {h}" for h in self.hints]
        out = [
            f"  {self.url}",
            f"    status {self.status}  bytes {self.bytes}  "
            f"{'LOGGED OUT' if self.logged_out else 'session ok'}",
        ]
        if self.final_url and self.final_url != self.url:
            out.append(f"    redirected to {self.final_url}")
        if self.title:
            out.append(f"    title: {self.title[:90]}")
        if self.json_blob:
            out.append(f"    embedded JSON: {self.json_blob} "
                       f"top-level keys: {', '.join(self.json_top_keys[:14])}")
        else:
            out.append("    embedded JSON: none of the known shapes")
        if self.tables:
            out.append(f"    tables ({len(self.tables)}): {'; '.join(self.tables[:10])}")
        for h in self.hints:
            out.append(f"    hint: {h}")
        return out


#: Words a page title may keep in the log. The league page's title is the
#: league's own name, which is not for a public log.
_TITLE_WORDS = {
    "fantasy", "football", "yahoo!", "sports", "player", "players", "list", "scoring", "&",
    "&amp;", "settings", "the", "document", "you", "requested", "was", "not", "found",
    "matchup", "matchups", "schedule", "roster", "team", "league", "standings", "transactions",
}


def scrub_title(title: str) -> str:
    """Keep the generic '|'-separated parts of a page title; hide the rest."""
    parts = []
    for seg in (title or "").split("|"):
        seg = seg.strip()
        if not seg:
            continue
        words = seg.lower().split()
        parts.append(seg if all(w in _TITLE_WORDS for w in words) else f"«t{len(seg)}»")
    return " | ".join(parts)


def _describe_tables(html: str) -> list[str]:
    """id/class of each table, plus its header cells -- structure, not data."""
    out = []
    for m in re.finditer(r"<table\b([^>]*)>(.*?)</table>", html or "", re.S | re.I):
        attrs, body = m.group(1), m.group(2)
        ident = " ".join(
            f"{k}={v}" for k, v in re.findall(r'\b(id|class)="([^"]{0,70})"', attrs)
        ) or "(no id/class)"
        heads = re.findall(r"<th\b[^>]*>(.*?)</th>", body, re.S | re.I)[:9]
        # Header cells can be manager names (the matchup table's columns
        # are the two teams), so they pass the same whitelist as the detail.
        heads = [_scrub_header(re.sub(r"<[^>]+>", "", h))[:16] for h in heads]
        rows = len(re.findall(r"<tr\b", body, re.I))
        out.append(f"[{ident}] rows={rows} th={heads}")
    return out


def probe_page(url: str, cookie: str, league_id: str = "", detail: bool = False) -> ProbeResult:
    """Fetch one page and describe its shape."""
    res = ProbeResult(url=url)
    try:
        resp = fetch(url, cookie)
    except Exception as exc:  # noqa: BLE001
        res.error = f"{type(exc).__name__}: {exc}"
        return res
    res.status = resp.status_code
    res.final_url = str(resp.url)
    res.bytes = len(resp.content or b"")
    html = resp.text or ""
    res.logged_out = looks_logged_out(resp)
    m = re.search(r"<title[^>]*>(.*?)</title>", html, re.S | re.I)
    if m:
        res.title = scrub_title(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", m.group(1))).strip())
    for pattern in _JSON_PATTERNS:
        hit = pattern.search(html)
        if hit:
            res.json_blob = pattern.pattern[:40]
            try:
                res.json_top_keys = sorted(json.loads(hit.group(1)).keys())
            except ValueError:
                res.json_top_keys = ["(did not parse)"]
            break
    res.tables = _describe_tables(html)
    for needle, note in (
        ("data-tst=", "carries data-tst test hooks, usable as parse anchors"),
        ("Ttl-t", "uses Ttl-* atomic classes"),
        ("player-status", "player-status markers present"),
        ("js-team-roster", "js-team-roster container present"),
    ):
        if needle in html:
            res.hints.append(note)
    if detail and not res.logged_out and res.status < 400:
        try:
            res.hints.extend(["detail:"] + detail_page(html, league_id))
        except Exception as exc:  # noqa: BLE001 - diagnostics must not crash
            res.hints.append(f"detail failed: {type(exc).__name__}: {exc}")
    return res


def my_team_id(html: str, league_id: str) -> str | None:
    """The logged-in manager's team id, from the 'My Team' navigation link."""
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html, "html.parser")
    for a in soup.find_all("a"):
        if a.get_text(strip=True).lower() in ("my team", "my roster"):
            m = re.search(rf"/f1/{re.escape(league_id)}/(\d+)", a.get("href", ""))
            if m:
                return m.group(1)
    return None


def probe(league_id: str, team_id: str | None, cookie: str, week: int | None = None,
          detail: bool = False) -> list[ProbeResult]:
    """Describe the handful of pages a snapshot would need."""
    wk = f"?week={week}" if week else ""
    results = [probe_page(f"{BASE}/f1/{league_id}", cookie, league_id, detail)]
    if not team_id:
        try:
            team_id = my_team_id(fetch(f"{BASE}/f1/{league_id}", cookie).text, league_id)
        except Exception:  # noqa: BLE001
            team_id = None
        if team_id:
            results[0].hints.append(f"auto-detected your team id: {team_id}")
    if team_id:
        results.append(probe_page(f"{BASE}/f1/{league_id}/{team_id}{wk}", cookie, league_id, detail))
    results.append(probe_page(f"{BASE}{free_agent_path(league_id, 'O', week or 1, 0)}",
                              cookie, league_id, detail))
    results.append(probe_page(f"{BASE}/f1/{league_id}/matchup{wk}", cookie, league_id, detail))
    # What the season simulator needs: settings, the schedule, waiver order.
    settings = probe_page(f"{BASE}/f1/{league_id}/settings", cookie, league_id, detail)
    try:
        settings.hints.extend(["settings:"] + settings_lines(fetch(f"{BASE}/f1/{league_id}/settings", cookie).text))
    except Exception as exc:  # noqa: BLE001
        settings.hints.append(f"settings read failed: {type(exc).__name__}")
    results.append(settings)
    if team_id:
        try:
            team_html = fetch(f"{BASE}/f1/{league_id}/{team_id}{wk}", cookie).text
            results[1].hints.extend(waiver_hints(team_html))
        except Exception:  # noqa: BLE001
            pass
    results.append(schedule_probe(league_id, team_id, cookie, week or 1))
    if week and week > 1:
        results.append(scores_probe(league_id, cookie, week - 1))
    results.append(standings_probe(league_id, cookie))
    return results


#: Pages that may carry the standings table: the league home page loses it
#: once the playoffs start (2026 week 15: the sync read one team, 0-0).
STANDINGS_PAGES = ("", "?lhst=stand", "/standings", "?module=standings", "?lhst=stand#lhststand",
                   "?module=standings&lhst=stand")


def standings_probe(league_id: str, cookie: str) -> ProbeResult:
    """Which page has the standings table, and how many teams it parses."""
    res = ProbeResult(url="standings pages")
    for suffix in STANDINGS_PAGES:
        try:
            html = fetch(f"{BASE}/f1/{league_id}{suffix}", cookie).text
        except Exception as exc:  # noqa: BLE001
            res.hints.append(f"/f1/<league>{suffix}: {type(exc).__name__}")
            continue
        _name, teams = parse_standings(html, league_id)
        tables = [t.get("id") or ".".join(t.get("class") or [])[:40] for t in
                  __import__("bs4").BeautifulSoup(html, "html.parser").find_all("table")][:8]
        res.hints.append(f"/f1/<league>{suffix}: standings teams parsed {len(teams)}"
                         f"{' (e.g. ' + teams[0]['name'][:20] + ' ' + str(teams[0]['wins']) + '-' + str(teams[0]['losses']) + ')' if teams else ''}; tables {tables}")
    return res


def scores_probe(league_id: str, cookie: str, week: int) -> ProbeResult:
    """Where a finished week's scores sit: on the league page's matchup list
    for that week and on one matchup page, every element whose text is a
    score (a number with two decimals), with its tag, classes and the
    matchup link it sits under. For a parser that settles a week the
    standings have not counted yet."""
    from bs4 import BeautifulSoup

    res = ProbeResult(url=f"scores for week {week}")
    pages = [(f"league page, matchup_week={week}", f"/f1/{league_id}?matchup_week={week}&module=matchups"),
             (f"league page, week={week}", f"/f1/{league_id}?week={week}")]
    pair = None
    for label, path in pages:
        try:
            html = fetch(f"{BASE}{path}", cookie).text
        except Exception as exc:  # noqa: BLE001
            res.hints.append(f"{label}: {type(exc).__name__}")
            continue
        pairs = sorted(p for p in matchup_pairs(html, league_id) if p[0] == week)
        pair = pair or (pairs[0] if pairs else None)
        res.hints.append(f"{label}: {len(pairs)} week-{week} matchup links")
        res.hints.append(f"  parsed: {league_week_scores(html, league_id)}")
        res.hints.extend(_score_spots(BeautifulSoup(html, "html.parser"), league_id)[:24])
    if pair:
        w, a, b = pair
        try:
            html = fetch(f"{BASE}/f1/{league_id}/matchup?week={w}&mid1={a}&mid2={b}", cookie).text
            res.hints.append(f"matchup page week {w}, teams {a} v {b}:")
            res.hints.extend(_score_spots(BeautifulSoup(html, "html.parser"), league_id)[:24])
        except Exception as exc:  # noqa: BLE001
            res.hints.append(f"matchup page: {type(exc).__name__}")
    return res


def league_week_scores(html: str, league_id: str) -> dict[str, float]:
    """Team id -> points from the league page's matchup list for a week
    (``/f1/<league>?matchup_week=W&module=matchups``): each matchup row has
    a half per team (``Grid-h-mid``) holding the team's link and its score in
    large type (``Fz-lg``; the projection beside it is shaded, ``F-shade``).
    Read off the 2026 page by ``scores_probe``."""
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html or "", "html.parser")
    team_link = re.compile(rf"/f1/{re.escape(league_id)}/(\d+)/?(?:[?#].*)?$")
    out: dict[str, float] = {}
    for half in soup.find_all("div", class_="Grid-h-mid"):
        scores = [d for d in half.find_all("div", class_="Fz-lg") if "F-shade" not in (d.get("class") or [])]
        links = [m.group(1) for a in half.find_all("a", href=True) for m in [team_link.search(a["href"])] if m]
        if len(scores) != 1 or len(set(links)) != 1:
            continue                          # a whole row, or not a team's half
        try:
            out[links[0]] = float(scores[0].get_text(strip=True))
        except ValueError:
            continue
    return out


def _score_spots(soup, league_id: str) -> list[str]:
    out = []
    for el in soup.find_all(string=re.compile(r"^\s*\d{1,3}\.\d{2}\s*$")):
        tag = el.parent
        link = tag.find_parent("a") or tag.find_previous("a", href=re.compile(rf"/f1/{re.escape(league_id)}/(matchup|\d+)"))
        href = re.sub(r"^.*?/f1/\d+", "", (link.get("href") if link else "") or "")[:60]
        chain = " < ".join(f"{p.name}.{'.'.join((p.get('class') or [])[:3])}" for p in [tag, *list(tag.parents)[:3]])
        out.append(f"  {el.strip():>7} {chain} | near {href}")
    return out


def schedule_probe(league_id: str, team_id: str | None, cookie: str, week: int) -> ProbeResult:
    """Which pages list a week's games: counts of (week, team, team) links
    found on each candidate -- numbers only."""
    later = week + 2
    res = ProbeResult(url="schedule sources (matchup links found per page)")
    candidates = [
        ("league page", f"/f1/{league_id}", {}),
        (f"league page, week {later}", f"/f1/{league_id}?matchup_week={later}&module=matchups", {}),
        (f"league page, week {later}, lhst", f"/f1/{league_id}?matchup_week={later}&module=matchups"
                                             f"&lhst=matchups", {}),
        (f"league page, week {later}, xhr", f"/f1/{league_id}?matchup_week={later}&module=matchups",
         {"X-Requested-With": "XMLHttpRequest"}),
    ]
    if team_id:
        candidates += [
            (f"team page, week {later}", f"/f1/{league_id}/{team_id}?week={later}", {}),
            (f"matchup page, week {later}", f"/f1/{league_id}/matchup?week={later}&mid1={team_id}", {}),
        ]
    session = _session(cookie)
    for label, path, headers in candidates:
        try:
            resp = session.get(f"{BASE}{path}", timeout=25, headers=headers)
            html = resp.text or ""
            pairs = matchup_pairs(html, league_id)
            weeks = sorted({w for w, _a, _b in pairs})
            teams = {t for _w, a, b in pairs for t in (a, b)}
            links = len(re.findall(rf"/f1/{re.escape(league_id)}/matchup\?", html))
            kind = "json" if html.lstrip().startswith("{") else "html"
            res.hints.append(f"{label}: status {resp.status_code} {kind} {len(html)} bytes, "
                             f"{links} matchup links, {len(pairs)} pairs, weeks {weeks}, "
                             f"{len(teams)} teams")
        except Exception as exc:  # noqa: BLE001
            res.hints.append(f"{label}: {type(exc).__name__}")
    return res


#: Settings rows worth printing: generic league rules, never names.
_SETTING_LABELS = re.compile(
    r"(waiver|playoff|regular season|tie|trade|faab|budget|median|max teams|scoring type|"
    r"roster positions|start week|end week|reseed|consolation|keeper|fractional)", re.I)


def settings_lines(html: str) -> list[str]:
    """Label: value for the league's rule rows. Values are rules text
    ("Continual rolling list", "Week 15, 16 and 17 (6 teams)"), safe to print;
    any row about names is skipped by the label filter."""
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html, "html.parser")
    out = []
    for tr in soup.find_all("tr"):
        cells = [c.get_text(" ", strip=True) for c in tr.find_all(["th", "td"])]
        if len(cells) >= 2 and _SETTING_LABELS.search(cells[0]) and "name" not in cells[0].lower():
            out.append(f"      {cells[0][:40]}: {cells[1][:80]}")
    for dt in soup.find_all("dt"):
        dd = dt.find_next_sibling("dd")
        label = dt.get_text(" ", strip=True)
        if dd is not None and _SETTING_LABELS.search(label) and "name" not in label.lower():
            out.append(f"      {label[:40]}: {dd.get_text(' ', strip=True)[:80]}")
    return out[:40] or ["      (no rule rows found in tr/th/td or dt/dd)"]


def waiver_hints(html: str) -> list[str]:
    """Where the page mentions the waiver order, with the digits kept."""
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html or ""))
    hits = [m.group(0)[:60] for m in re.finditer(r"[Ww]aiver[^.]{0,40}?\d{1,2}", text)]
    return [f"waiver mention: {h}" for h in hits[:5]] or ["no waiver-order mention on this page"]


# ---------------------------------------------------------------------------
# Detailed structure (for writing the parser)
#
# Workflow logs on a public repository are publicly readable, so everything
# printed here must be safe to publish: tag names, class names and Yahoo's
# data-tst test hooks are the same for every user and are kept; any text
# that could be a name, an email or a token is replaced by a placeholder.
# Short structural codes -- positions, slots, injury tags, team codes -- are
# kept, because they are what the parser has to recognise and they identify
# nobody.
# ---------------------------------------------------------------------------
_KEEP_TEXT = re.compile(
    r"^(?:[A-Z]{1,4}|W/R/T|W/R|W/T|Q/W/R/T|IR-R|IR-NR|PUP-R|NFI-R|DEF|FLEX|BN|IR|"
    r"Proj|Fan Pts|Pos|Stats|Player|Bye|Opp|Status|Rank|Team|Owner|Waivers?|FA|"
    r"Questionable|Doubtful|Out|Probable|Injured Reserve|Suspended)$"
)
_KEEP_ATTRS = ("class", "id", "data-tst", "data-pos", "data-ys-playerid", "data-player-id",
               "data-target", "role", "scope", "colspan")


def _scrub_text(text: str) -> str:
    t = re.sub(r"\s+", " ", text or "").strip()
    if not t:
        return ""
    if _KEEP_TEXT.match(t):
        return t
    if re.fullmatch(r"[-+]?\d+(?:\.\d+)?%?", t):
        return "«n»"
    if re.fullmatch(r"\d+-\d+(?:-\d+)?", t):
        return "«rec»"
    # "BUF - QB" / "Buf - QB" style: team code and position, both structural.
    m = re.fullmatch(r"([A-Za-z]{2,4})\s*-\s*([A-Z/,\s]{1,20})", t)
    if m:
        return f"{m.group(1)} - {m.group(2).strip()}"
    # Game status: "Sun 1:00 pm vs NYJ", "Final W 24-17 @ Buf", "Bye".
    g = re.fullmatch(r"((?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)\s+\d{1,2}:\d{2}\s*[ap]m)\s+(vs|@)\s+([A-Za-z]{2,4})", t)
    if g:
        return f"«day time» {g.group(2)} {g.group(3)}"
    g = re.fullmatch(r"(Final|Bye|Live|Halftime|Q\d)\b.*", t)
    if g:
        return f"{g.group(1)}…"
    return f"«t{len(t)}»"


def _scrub_attr(name: str, value) -> str | None:
    if isinstance(value, list):
        value = " ".join(value)
    value = str(value)
    if name == "href":
        path = value.split("?")[0].split("#")[0]
        path = re.sub(r"https?://[^/]+", "", path)
        return re.sub(r"\d+", "«n»", path)[:70]
    if name in ("data-ys-playerid", "data-player-id"):
        return "«n»" if value.strip() else ""
    if name == "id":
        return re.sub(r"\d+", "«n»", value)[:80]
    if name in _KEEP_ATTRS:
        return value[:80]
    if name.startswith("data-") and len(value) <= 24 and not re.search(r"@|\d{6,}", value):
        return value
    return None


def skeleton(node, depth: int = 0, max_depth: int = 9, budget: list | None = None) -> list[str]:
    """Indented tag/attribute outline of ``node`` with text scrubbed."""
    from bs4 import NavigableString, Tag

    budget = budget if budget is not None else [120]
    out: list[str] = []
    if budget[0] <= 0 or depth > max_depth:
        return out
    for child in node.children:
        if budget[0] <= 0:
            break
        if isinstance(child, NavigableString):
            t = _scrub_text(str(child))
            if t:
                out.append("  " * depth + f'"{t}"')
                budget[0] -= 1
            continue
        if not isinstance(child, Tag) or child.name in ("script", "style", "svg", "path"):
            continue
        out.append(_tag_line(child, depth))
        budget[0] -= 1
        out.extend(skeleton(child, depth + 1, max_depth, budget))
    return out


_HEADER_WORDS = {
    "pos", "player", "fan", "pts", "proj", "projected", "%", "start", "started", "ros",
    "rost", "rostered", "opp", "opponent", "bye", "status", "action", "stats", "rank",
    "yds", "td", "int", "att", "rec", "tgt", "ret", "2pt", "fum", "lost", "fg", "pat",
    "made", "miss", "sack", "safe", "pa", "ya", "allow", "allowed", "passing", "rushing",
    "receiving", "returns", "misc", "fumbles", "kicking", "defense", "team", "owner",
    "waivers", "waiver", "forecast", "game", "gp", "pre-season", "current", "o-rank",
    "pct", "avg", "total", "points", "fantasy", "rankings", "trends", "edit", "comp",
    "cmp", "ints", "tds", "tack", "solo", "blk", "kick", "punt", "xpm", "fgm", "time",
}


def _scrub_header(text: str) -> str:
    t = re.sub(r"\s+", " ", text or "").strip()
    if not t:
        return ""
    ok = True
    for tok in re.split(r"[\s/]+", t):
        low = tok.lower().strip(".:*")
        if not low or low in _HEADER_WORDS or re.fullmatch(r"\d{1,2}(-\d{1,2}|\+)?|[%#+]+|w\d+|wk\d+", low):
            continue
        ok = False
        break
    return t if ok else f"«t{len(t)}»"


def _tag_line(tag, depth: int) -> str:
    """``<name attr="scrubbed"...>`` for one element."""
    attrs = []
    for k, v in tag.attrs.items():
        if k in ("href", *_KEEP_ATTRS) or k.startswith("data-") or k == "title":
            if k == "title":
                attrs.append(f'title="{_scrub_text(str(v))}"')
                continue
            sv = _scrub_attr(k, v)
            if sv is not None:
                attrs.append(f'{k}="{sv}"')
    return "  " * depth + f"<{tag.name}{(' ' + ' '.join(attrs)) if attrs else ''}>"


def detail_page(html: str, league_id: str) -> list[str]:
    """Structure worth seeing before writing a parser for this page."""
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html, "html.parser")
    lines: list[str] = []

    # Script-assigned state objects, by name and size only.
    names = []
    for sc in soup.find_all("script"):
        body = sc.string or sc.get_text() or ""
        for m in re.finditer(r"(?:window\.|var |let |const )([A-Za-z_$][\w$.]{2,40})\s*=\s*[\[{]", body):
            names.append(f"{m.group(1)}({len(body) // 1024}KB)")
        if sc.get("type") == "application/json" or sc.get("id", "").lower().endswith("data"):
            names.append(f"<script type={sc.get('type')} id={sc.get('id')}>({len(body) // 1024}KB)")
    if names:
        lines.append("    script state: " + ", ".join(sorted(set(names))[:12]))

    # Team ids linked from this page -- small integers, safe.
    ids = re.findall(rf"/f1/{re.escape(league_id)}/(\d+)(?=[\"'?#/]|$)", html)
    if ids:
        uniq = sorted({int(i) for i in ids})
        lines.append(f"    team ids linked: {uniq}")
    for a in soup.find_all("a"):
        if a.get_text(strip=True).lower() in ("my team", "my roster"):
            m = re.search(rf"/f1/{re.escape(league_id)}/(\d+)", a.get("href", ""))
            if m:
                lines.append(f"    'My Team' nav link -> team id {m.group(1)}")
                break

    # Every table's first data rows, outlined. Nested tables are handled by
    # the real parser, so direct rows only.
    for i, table in enumerate(soup.find_all("table")):
        rows = [tr for tr in table.find_all("tr", recursive=True)
                if tr.find_parent("table") is table and tr.find("td")]
        if not rows:
            continue
        label = table.get("id") or " ".join(table.get("class", [])[:3]) or f"table#{i}"
        lines.append(f"    --- table [{label}] data rows={len(rows)}")
        # Header rows, with spans, so columns can be mapped by name.
        for hr in [tr for tr in table.find_all("tr") if tr.find_parent("table") is table
                   and tr.find("th") and not tr.find("td")]:
            cells = []
            for th in hr.find_all("th"):
                if th.find_parent("tr") is not hr:
                    continue
                span = ""
                if th.get("colspan") not in (None, "1"):
                    span += f"c{th.get('colspan')}"
                if th.get("rowspan") not in (None, "1"):
                    span += f"r{th.get('rowspan')}"
                cls = " ".join(c for c in th.get("class", []) if not c.startswith(("Ta-", "Px-", "Fz-")))[:30]
                cells.append(f"{_scrub_header(th.get_text(' ', strip=True))}"
                             f"{'{' + span + '}' if span else ''}{'[' + cls + ']' if cls else ''}")
            lines.append("      th: " + " | ".join(cells))
        for row in rows[:1]:
            lines.append(_tag_line(row, 3))
            for ln in skeleton(row, depth=4, max_depth=18, budget=[260]):
                lines.append(ln)
        if i >= 6:
            lines.append("    (further tables omitted)")
            break
    return lines


# ---------------------------------------------------------------------------
# Parsing
#
# Anchors, all confirmed against live pages by `yahoo-probe --detail`:
#   * lineup slot        span.pos-label[data-pos]            ("QB", "W/R/T", "BN")
#   * player id and name a.name[data-ys-playerid]            (DEFs link to /nfl/teams/)
#   * NFL team, position span.D-b span.Fz-xxs                ("LAR - QB", "TB - DEF")
#   * columns            the table's last header row, by label ("Proj Pts", "% Ros")
# Columns are looked up by header label, never by position, so Yahoo adding or
# reordering a column moves nothing.
# ---------------------------------------------------------------------------
_STATUS_CODES = re.compile(
    r"^(Q|D|O|P|IR|IR-R|IR-NR|PUP|PUP-P|PUP-R|NFI|NFI-R|SUSP|NA|DTD|COVID-19|INJ)$", re.I
)


_REAL_POSITIONS = {"QB", "RB", "WR", "TE", "K", "DEF", "D", "DST", "D/ST"}


def _num(text: str) -> float | None:
    t = (text or "").strip().replace("%", "").replace(",", "")
    try:
        return float(t)
    except ValueError:
        return None


def leaf_headers(table) -> list[str]:
    """Labels of the table's last header row, one per data column."""
    rows = [tr for tr in table.find_all("tr")
            if tr.find_parent("table") is table and tr.find("th") and not tr.find("td")]
    if not rows:
        return []
    out = []
    for th in rows[-1].find_all("th"):
        if th.find_parent("tr") is not rows[-1]:
            continue
        span = int(th.get("colspan") or 1)
        out.extend([th.get_text(" ", strip=True)] * max(span, 1))
    return out


def column(headers: list[str], *labels: str) -> int | None:
    """Index of the first header matching any of ``labels`` (case-insensitive)."""
    wanted = [lab.lower() for lab in labels]
    for i, h in enumerate(headers):
        if h.strip().lower() in wanted:
            return i
    return None


def data_rows(table) -> list:
    return [tr for tr in table.find_all("tr")
            if tr.find_parent("table") is table and tr.find("td")]


def direct_cells(tr) -> list:
    return [td for td in tr.find_all("td") if td.find_parent("tr") is tr]


def column_cells(tr) -> list:
    """The row's cells, one per header column: a cell spanning several
    columns repeats. A player on bye has one "Bye" cell where the game,
    projection and other columns would be, so counting raw cells puts the
    projection lookup on "% Rostered" (Justin Jefferson projected 100)."""
    out = []
    for td in direct_cells(tr):
        try:
            span = max(int(td.get("colspan") or 1), 1)
        except (TypeError, ValueError):
            span = 1
        out.extend([td] * span)
    return out


def _is_bye(cells: list) -> bool:
    return any(c.get_text(" ", strip=True).lower() == "bye" for c in cells)


def _stat(cells: list, c: int | None, bye: bool = False) -> float | None:
    """A number from column ``c``; None for a bye or a spanned (non-numeric) cell."""
    if c is None or c >= len(cells):
        return None
    if bye and cells[c].get_text(" ", strip=True).lower() == "bye":
        return None
    return _num(cells[c].get_text(strip=True))


def _start_rate(cells, index):
    if index is None or index >= len(cells) or str(cells[index].get("colspan", 1)) != "1":
        return None
    return percentage(cells[index].get_text(strip=True))


def parse_player_cell(td) -> dict | None:
    """Player id, name, NFL team, positions and injury tag from a player cell."""
    link = td.select_one("a.name[data-ys-playerid]") or td.select_one("a[data-ys-playerid]")
    if link is None:
        return None
    pid = str(link.get("data-ys-playerid") or "").strip()
    name = link.get_text(" ", strip=True)
    team, positions = None, []
    # "LAR - QB" normally sits in span.D-b > span.Fz-xxs. Injury tags can share
    # the Fz-xxs styling -- "PUP-R" once parsed as team PUP, position R -- so the
    # D-b span is tried first, status codes are skipped, and a match only counts
    # if every position is a real one.
    candidates = td.select("span.D-b span.Fz-xxs") + td.select("span.Fz-xxs")
    for span in candidates:
        text = span.get_text(" ", strip=True)
        if _STATUS_CODES.match(text):
            continue
        m = re.fullmatch(r"\s*([A-Za-z]{2,4})\s+-\s+([A-Za-z/,\s]+?)\s*", text)
        if not m:
            continue
        found = [p.strip().upper() for p in m.group(2).split(",") if p.strip()]
        if found and all(p in _REAL_POSITIONS for p in found):
            team, positions = m.group(1), found
            break
    status = ""
    for el in td.find_all(True):
        classes = " ".join(el.get("class", [])).lower()
        if "injury" in classes or "status-tag" in classes:
            text = el.get_text(strip=True)
            if text and _STATUS_CODES.match(text):
                status = text.upper()
                break
    if not status:
        # Fall back to a bare status code sitting in the name block.
        block = td.select_one(".ysf-player-name") or td
        for el in block.find_all(["span", "abbr"]):
            own = "".join(t for t in el.find_all(string=True, recursive=False)).strip()
            if own and _STATUS_CODES.match(own):
                status = own.upper()
                break
    return {"player_id": pid, "name": name, "team": team, "positions": positions, "status": status}


def _player_row(cell: dict, slot: str, projection: float | None = None,
                pct_owned: float | None = None) -> PlayerRow:
    from ..teams import normalize_team
    from .model import canonical_position, canonical_slot, canonical_status

    positions = [canonical_position(p) for p in cell["positions"]] or [""]
    position = positions[0]
    try:
        team = normalize_team(cell["team"]) if cell["team"] else None
    except Exception:  # noqa: BLE001 - an unknown code is not worth failing on
        team = None
    eligible = sorted({canonical_position(p) for p in cell["positions"]})
    if position in ("RB", "WR", "TE"):
        eligible.append("FLEX")
    return PlayerRow(
        player_id=cell["player_id"], name=cell["name"], position=position, team=team,
        status=canonical_status(cell["status"]), slot=canonical_slot(slot),
        eligible_slots=eligible, platform_projection=projection, percent_owned=pct_owned,
    )


def parse_roster(html: str) -> tuple[list, dict[str, int], int]:
    """A team page: players, starting-slot counts, bench size."""
    from bs4 import BeautifulSoup

    from .model import NON_STARTING_SLOTS, canonical_slot

    soup = BeautifulSoup(html, "html.parser")
    players, slots, bench = [], {}, 0
    for table in soup.select("table[id^=statTable]"):
        headers = leaf_headers(table)
        c_player = column(headers, "Offense", "Kickers", "Defense/Special Teams", "Player") or 2
        c_proj = column(headers, "Proj Pts", "Proj")
        c_ros = column(headers, "% Ros", "% Rost")
        c_start = column(headers, "% Start", "% Started")
        for tr in data_rows(table):
            label = tr.select_one("span.pos-label[data-pos]")
            if label is None:
                continue
            slot_raw = label.get("data-pos")
            slot = canonical_slot(slot_raw)
            if slot == "BN":
                bench += 1
            elif slot not in NON_STARTING_SLOTS:
                slots[slot] = slots.get(slot, 0) + 1
            cells = column_cells(tr)
            cell_td = tr.select_one("td.player") or (cells[c_player] if c_player < len(cells) else None)
            info = parse_player_cell(cell_td) if cell_td is not None else None
            if info is None:
                continue                              # an empty slot
            bye = _is_bye(cells)
            proj = None if bye else _stat(cells, c_proj, bye)
            ros = _stat(cells, c_ros, bye)
            row = _player_row(info, slot_raw, proj, ros)
            row.percent_started = _start_rate(cells, c_start)
            players.append(row)
    return players, slots, bench


def _cell_num(cells: list, c: int | None) -> float | None:
    return _num(cells[c].get_text(strip=True)) if c is not None and c < len(cells) else None


def parse_standings(html: str, league_id: str) -> tuple[str, list[dict]]:
    """League name and one dict per team: id, name, wins, losses, ties, points_for."""
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html, "html.parser")
    title = soup.title.get_text(strip=True) if soup.title else ""
    league_name = title.split("|")[0].strip()
    table = soup.select_one("table#standingstable")
    teams = []
    if table is None:
        return league_name, teams
    headers = leaf_headers(table)
    c_pf = column(headers, "PF", "Pts For", "Points For")
    c_waiver = column(headers, "Waiver")
    c_moves = column(headers, "Moves")
    for tr in data_rows(table):
        target = tr.get("data-target") or ""
        m = re.search(rf"/f1/{re.escape(league_id)}/(\d+)", target)
        if not m:
            a = tr.select_one(f'a[href*="/f1/{league_id}/"]')
            m = re.search(rf"/f1/{re.escape(league_id)}/(\d+)", a.get("href", "")) if a else None
        if not m:
            continue
        names = [a.get_text(strip=True) for a in tr.select("td.Tst-manager a") if a.get_text(strip=True)]
        wlt = (tr.select_one("td.Tst-wlt").get_text(strip=True) if tr.select_one("td.Tst-wlt") else "")
        parts = [int(x) for x in re.findall(r"\d+", wlt)] + [0, 0, 0]
        cells = direct_cells(tr)
        pf, waiver, moves = (_cell_num(cells, c) for c in (c_pf, c_waiver, c_moves))
        teams.append({"team_id": m.group(1), "name": names[-1] if names else f"Team {m.group(1)}",
                      "wins": parts[0], "losses": parts[1], "ties": parts[2],
                      "points_for": pf or 0.0,
                      # Waiver priority (1 = first claim) and pickups so far.
                      "waiver_rank": int(waiver) if waiver else None,
                      "moves": int(moves) if moves is not None else None})
    return league_name, teams


def _settings_rows(html: str) -> dict[str, str]:
    """``label -> value`` from the settings page's rule table."""
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html, "html.parser")
    table = soup.select_one("table#settings-table") or soup
    rows = {}
    for tr in table.find_all("tr"):
        cells = [c.get_text(" ", strip=True) for c in tr.find_all(["th", "td"])]
        if len(cells) >= 2:
            rows[cells[0].rstrip(":").strip().lower()] = cells[1]
    return rows


def parse_date(text: str, season: int | None = None) -> str | None:
    """"Nov 21, 2026", "November 21", "Sat, Nov 21", "2026-11-21" -> ISO
    date (the season's year when none is given; January belongs to the next)."""
    from datetime import date, datetime

    t = re.sub(r"^(mon|tue|wed|thu|fri|sat|sun)[a-z]*,?\s+", "", text.strip(), flags=re.I)
    t = re.sub(r"\s*\(.*\)$", "", t).replace(".", "").strip()
    for fmt in ("%Y-%m-%d", "%b %d, %Y", "%B %d, %Y", "%b %d %Y", "%B %d %Y", "%m/%d/%Y"):
        try:
            return datetime.strptime(t, fmt).date().isoformat()
        except ValueError:
            pass
    for fmt in ("%b %d", "%B %d"):
        try:
            d = datetime.strptime(t, fmt)
        except ValueError:
            continue
        year = season or date.today().year
        return date(year + (1 if d.month < 6 else 0), d.month, d.day).isoformat()
    return None


def parse_settings(html: str, season: int | None = None) -> dict[str, Any]:
    """The season structure from the league's settings page.

    Yahoo states the playoffs in one line -- "6 teams - Week 15, 16 and 17
    (ends Monday, Jan 4)" -- which gives the field, the first playoff week
    (so the regular season is everything before it) and the round length.
    Returns only what the page stated; an unreadable page returns {}.
    """
    rows = _settings_rows(html)
    out: dict[str, Any] = {}
    playoffs = rows.get("playoffs", "")
    m = re.search(r"(\d+)\s*teams?", playoffs, re.I)
    wk = re.search(r"weeks?\s+([\d,\sand&]+)", playoffs, re.I)
    if m and wk:
        teams = int(m.group(1))
        weeks = [int(x) for x in re.findall(r"\d+", wk.group(1))]
        if teams >= 2 and weeks:
            rounds = max(int(np.ceil(np.log2(teams))), 1)
            out["playoff_teams"] = teams
            out["regular_season_weeks"] = min(weeks) - 1
            out["playoff_round_weeks"] = max(len(weeks) // rounds, 1)
    waiver = rows.get("waiver type", "")
    if waiver:
        low = waiver.lower()
        out["waiver"] = "faab" if "faab" in low or "budget" in low else "priority"
        # A continual rolling list sends a successful claimant to the back;
        # the alternative resets the order by standings every week.
        out["waiver_order"] = "rolling" if "rolling" in low else "standings" if "standing" in low else low
    # "2 days": how long a dropped player waits before a rival can have him.
    wait = re.match(r"\s*(\d+)\s*day", rows.get("waiver time", ""), re.I)
    if wait:
        out["waiver_days"] = int(wait.group(1))
    budget = next((v for k, v in rows.items() if "faab" in k and "budget" in k or k == "waiver budget"), None)
    if budget and _num(budget):
        out["faab_budget"] = float(_num(budget))
    if "play against median score" in rows:
        out["median_game"] = rows["play against median score"].strip().lower().startswith("y")
    if "playoff reseeding" in rows:
        out["reseed"] = rows["playoff reseeding"].strip().lower().startswith("y")
    positions = rows.get("roster positions", "")
    if positions:
        # "QB, WR, WR, ..., BN, BN, IR, IR": each IR listed is one slot.
        out["ir_slots"] = len(re.findall(r"\bIR\+?(?![-\w])", positions))
    trade_end = next((v for k, v in rows.items() if k in ("trade end date", "trade deadline")), "")
    when = parse_date(trade_end, season) if trade_end else None
    if when is not None:
        out["trade_deadline"] = when
    if "playoff tie-breaker" in rows:
        out["playoff_tiebreak"] = "higher seed" if "seed" in rows["playoff tie-breaker"].lower() else "points"
    if out:
        # Yahoo breaks ties in the standings on points scored.
        out.setdefault("tiebreak", "points")
    return out


#: A scoring row's label (lower-case, notes in brackets dropped) -> its key
#: in :func:`streamer.roster.scoring_check.flatten`'s space: offense keys as in
#: ``offense_scoring``, ``k.*`` kickers, ``dst.*`` defences.
_SCORING_ROWS = {
    "passing yards": "pass_yards", "passing touchdowns": "pass_td", "interceptions": "interception",
    "rushing yards": "rush_yards", "rushing touchdowns": "rush_td", "receptions": "reception",
    "receiving yards": "reception_yards", "receiving touchdowns": "reception_td",
    "2-point conversions": "two_point", "fumbles lost": "fumble_lost",
    "field goals 0-19 yards": "k.fg_0_19", "field goals 20-29 yards": "k.fg_20_29",
    "field goals 30-39 yards": "k.fg_30_39", "field goals 40-49 yards": "k.fg_40_49",
    "field goals 50+ yards": "k.fg_50_plus", "point after attempt made": "k.pat_made",
    "field goals missed 0-19 yards": "k.fg_missed_0_19", "field goals missed 20-29 yards": "k.fg_missed_20_29",
    "field goals missed 30-39 yards": "k.fg_missed_30_39", "field goals missed 40-49 yards": "k.fg_missed_40_49",
    "field goals missed 50+ yards": "k.fg_missed_50_plus", "point after attempt missed": "k.pat_missed",
    "sack": "dst.sack", "interception": "dst.interception", "fumble recovery": "dst.fumble_recovery",
    "touchdown": "dst.defensive_td", "safety": "dst.safety", "block kick": "dst.blocked_kick",
    "kickoff and punt return touchdowns": "dst.return_td", "4th down stops": "dst.fourth_down_stop",
    "extra point returned": "dst.extra_point_returned",
}


def _scoring_value(text: str, key: str) -> float | None:
    """A scoring cell's points: "6", "-1", "0.04", or per-yard text ("25
    yards per point", "1 point per 25 yards") as points a yard."""
    t = text.strip().lower()
    per = re.search(r"(\d+(?:\.\d+)?)\s*yards?\s*(?:per|/)\s*(?:1\s*)?point", t) or \
        re.search(r"point\s*(?:per|/|every)\s*(\d+(?:\.\d+)?)\s*yards?", t)
    if per and key.endswith("yards"):
        return 1.0 / float(per.group(1))
    m = re.fullmatch(r"([-+]?\d+(?:\.\d+)?)", t)
    return float(m.group(1)) if m else None


def parse_scoring(html: str) -> dict[str, float]:
    """The league's scoring sheet from its settings page: every row whose
    label is a known stat ("Passing Touchdowns", "Field Goals 50+ Yards",
    "Points Allowed 1-6 points", "Sack") with the league's value for it --
    the page also shows Yahoo's default value for each, which is not it."""
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html, "html.parser")
    out: dict[str, float] = {}
    col = None          # the "League Value" column, once a header names it
    for tr in soup.find_all("tr"):
        cells = [c.get_text(" ", strip=True) for c in tr.find_all(["th", "td"])]
        heads = [i for i, c in enumerate(cells) if "league value" in c.lower()]
        if heads:
            col = heads[0]
            log.info("Yahoo settings: scoring header %s, league values in column %d", cells, col)
            continue
        if len(cells) < 2:
            continue
        label = re.sub(r"\s*\(.*?\)\s*", " ", cells[0]).strip().rstrip(":").lower()
        label = re.sub(r"\s+", " ", label)
        pa = re.fullmatch(r"points allowed (\d+)(?:\s*-\s*(\d+)|(\+))? points?", label)
        hi = (pa.group(2) or ("plus" if pa.group(3) else pa.group(1))) if pa else None
        key = f"dst.pa_{pa.group(1)}_{hi}" if pa else _SCORING_ROWS.get(label)
        if not key:
            continue
        # The league's value, never Yahoo's default beside it: the column a
        # header names, else the first value after the label.
        picks = [cells[col]] if col is not None and col < len(cells) else cells[1:]
        val = next((v for v in (_scoring_value(c, key) for c in picks) if v is not None), None)
        if val is not None:
            out[key] = val
    return out


_MATCHUP_LINK = r"/f1/{league}/matchup\?([^\"'<>\s]+)"


def matchup_pairs(html: str, league_id: str) -> set[tuple[int, str, str]]:
    """Every (week, team, team) pairing linked from a page.

    The league page's matchup list links each game as
    ``/f1/<league>/matchup?week=W&mid1=A&mid2=B``; any page that links a
    game this way contributes it.
    """
    from html import unescape
    from urllib.parse import parse_qs

    out = set()
    for q in re.findall(_MATCHUP_LINK.format(league=re.escape(league_id)), html or ""):
        args = parse_qs(unescape(q))
        try:
            week, a, b = int(args["week"][0]), str(int(args["mid1"][0])), str(int(args["mid2"][0]))
        except (KeyError, ValueError, IndexError):
            continue
        if a != b:
            lo, hi = sorted((a, b), key=int)
            out.add((week, lo, hi))
    return out


def playoff_results(html: str, league: str, week: int) -> list[dict]:
    """Only accept scores from the requested week's matchup list.
    Never use projections, a default 0-0, or an unscoped scoreboard.
    """
    from bs4 import BeautifulSoup

    # The navigation can also link to matchups in other weeks. Prefer the
    # scores and week link in the same matchup row when available.
    soup = BeautifulSoup(html or "", "html.parser")
    rows = [str(li) for li in soup.select("li") if li.select_one("div.Grid-h-mid")
            and li.select_one('a[href*="/matchup?"]') and not li.find("li")]
    out = []
    for row in rows or [html]:
        pairs = matchup_pairs(row, league)
        if not pairs or any(w != week for w, _, _ in pairs):
            continue
        scores = league_week_scores(row, league)
        for w, a, b in sorted(pairs):
            if a in scores and b in scores and np.isfinite([scores[a], scores[b]]).all() and (scores[a] or scores[b]):
                out.append(dict(week=w, teams=[a, b], scores={a: scores[a], b: scores[b]}))
    return out


def _postseason(get, league, week, rules, league_html):
    reg = rules.get("regular_season_weeks")
    if not reg or week <= reg:
        return
    # A cached pairing from a previous snapshot may precede a correction.
    schedule = [row for row in rules.get("schedule", []) if row[0] <= reg]
    schedule.extend([w, a, b] for w, a, b in sorted(matchup_pairs(league_html, league)) if w == week)
    rules["schedule"] = schedule
    rules["playoff_results"] = []
    for w in range(reg + 1, week):
        try:
            html = get(f"/f1/{league}?matchup_week={w}&module=matchups")
            rules["playoff_results"].extend(playoff_results(html, league, w))
        except Exception as exc:
            log.warning("Yahoo playoff scoreboard week %d unavailable (%s)", w, type(exc).__name__)


def scheduled_opponent(schedule: list, week: int, my_id: str) -> str | None:
    """Your opponent this week from the league schedule ([week, a, b] rows)."""
    for row in schedule:
        w, a, b = int(row[0]), str(row[1]), str(row[2])
        if w == int(week) and my_id in (a, b):
            return b if a == my_id else a
    return None


def opponent_id(html: str, league_id: str, my_id: str) -> str | None:
    """The other team linked from your matchup page."""
    ids = {i for i in re.findall(rf"/f1/{re.escape(league_id)}/(\d+)(?=[\"'?#/]|$)", html)}
    ids.discard(str(my_id))
    return sorted(ids, key=int)[0] if len(ids) == 1 else None


#: Offsets (25 a page) of the offensive free agents read, best projection
#: first: the top 150. The wire of a 14-team league is thin, so two pages
#: (the top 50) left out every sleeper with a modest projection; the list
#: stops early where a page has nobody new. About four more page loads.
OFFENSE_PAGES = (0, 25, 50, 75, 100, 125)


def free_agent_path(league_id: str, pos: str, week: int, offset: int, sort: str = "PTS",
                    status: str = "A") -> str:
    """The player-list URL: available players, this week's projection, best first.

    One definition shared by the sync and the probe, so the probe always
    describes the page the sync actually parses. ``sort="OR"`` orders by
    Yahoo's overall rank instead, which reaches the injured players a
    projection of zero buries (IR stashes).
    """
    return (f"/f1/{league_id}/players?status={status}&pos={pos}&cut_type=9"
            f"&stat1=S_PW_{week}&myteam=0&sort={sort}&sdir=1&count={offset}")


def projected_stat_label(soup) -> str:
    """The stat type the player list is showing, e.g. 'Projected Stats (Week 3)'."""
    for sel in ("select[name=stat1] option[selected]", "select#statselect option[selected]"):
        opt = soup.select_one(sel)
        if opt is not None:
            return opt.get_text(" ", strip=True)
    return ""


def waiver_status(owner: str) -> bool | None:
    """The player list's Owner cell for an unowned player: "FA" a free agent
    (added at once), "W (Oct 27)" on waivers until then; None otherwise."""
    owner = owner.strip().upper()
    if owner == "FA":
        return False
    if owner.startswith("W"):
        return True
    return None


def parse_free_agents(html: str, week: int, *, strict: bool = False) -> list:
    """One page of the player list.

    The Fan Pts column holds whatever stat type the page was asked for. It is
    only recorded as Yahoo's weekly projection when the page confirms that is
    what it shows -- a season total mistaken for a weekly projection would
    quietly corrupt the blend.
    """
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html, "html.parser")
    label = projected_stat_label(soup).lower()
    selector_says_projection = "proj" in label and "week" in label
    out = []
    # The player list is whichever table has player cells in its rows. Asking
    # for projections renames the points column ("Proj Pts" rather than "Fan
    # Pts"), and keying the table on one label dropped every free agent.
    for table in soup.find_all("table"):
        rows = [tr for tr in data_rows(table) if tr.select_one("td.player")]
        if not rows:
            continue
        headers = leaf_headers(table)
        c_proj = column(headers, "Proj Pts", "Proj", "Projected Pts")
        c_fan = column(headers, "Fan Pts")
        c_ros = column(headers, "% Ros", "% Rost")
        c_start = column(headers, "% Start", "% Started")
        c_own = column(headers, "Owner")
        # A column labelled as a projection is one; "Fan Pts" only counts when
        # the stat selector confirms it is showing this week's projection.
        c_pts = c_proj if c_proj is not None else (c_fan if selector_says_projection else None)
        for tr in rows:
            info = parse_player_cell(tr.select_one("td.player"))
            if info is None:
                continue
            cells = column_cells(tr)
            bye = _is_bye(cells)
            pts = None if bye else _stat(cells, c_pts, bye)
            ros = _stat(cells, c_ros, bye)
            row = _player_row(info, "FA", pts, ros)
            row.percent_started = _start_rate(cells, c_start)
            row.on_waivers = waiver_status(cells[c_own].get_text(" ", strip=True)
                                           if c_own is not None and c_own < len(cells) else "")
            out.append(row)
        break
    if not out and any(column(leaf_headers(t), "% Ros", "% Rost") is not None and not data_rows(t)
                       for t in soup.find_all("table")):
        # The player table is there with no rows: the list ran out (the
        # waivers hold six players the morning they clear). Not a fault.
        log.info("Yahoo player list page is empty: the end of the list")
        return out
    if strict and (not out or len(out) != len(rows)):
        raise ValueError("unreadable waiver page")
    if not out:
        # Say what the page looked like -- structure only -- so a layout
        # change explains itself in the log instead of just emptying the wire.
        shapes = []
        for table in soup.find_all("table")[:6]:
            heads = [_scrub_header(h) for h in leaf_headers(table)][:12]
            shapes.append(f"{len(data_rows(table))} rows {heads}")
        log.warning("Yahoo free-agent page parsed to no players; tables: %s; stat label: %s",
                    "; ".join(shapes) or "none", _scrub_header(label) if label else "none")
    return out


# ---------------------------------------------------------------------------
# Snapshot
# ---------------------------------------------------------------------------
def mark_waivers(get, league, week, players):
    """Check each position group, including kickers and defenses.

    A repeating page or the request cap leaves unmatched statuses unknown.
    Keep positives from earlier pages even if a later page is unreadable.
    """
    for pos, positions in (("O", {"QB", "RB", "WR", "TE"}), ("K", {"K"}), ("DEF", {"DST"})):
        group = [p for p in players if p.position in positions]
        if not group:
            continue
        seen = set()
        try:
            for offset in range(0, 250, 25):
                html = get(free_agent_path(league, pos, week, offset, "PTS", status="W"))
                rows = parse_free_agents(html, week, strict=True)
                ids = {p.player_id for p in rows}
                for p in group:
                    if p.player_id in ids:
                        p.on_waivers = True
                if len(ids) != len(rows) or seen.intersection(ids):
                    break
                seen.update(ids)
                if len(rows) < 25:
                    for p in group:
                        if p.on_waivers is None:
                            p.on_waivers = False
                    break
                if all(p.on_waivers is True for p in group):
                    break
        except RuntimeError:
            raise
        except Exception as exc:
            log.warning("Yahoo %s waiver list incomplete (%s)", pos, type(exc).__name__)


def fetch_snapshot(season: int, week: int, profile: str, pause: float = 0.6,
                   known: list | None = None):
    """Read the league from Yahoo's website with the browser session.

    The league page, the settings page, every team's roster, your matchup,
    a few pages of the free-agent list, and -- the first time -- one league
    page per remaining regular-season week for the schedule (``known`` is the
    schedule already read, so later syncs skip it). About twenty page loads,
    with a short pause between them: the pace of a person clicking around.
    """
    import time
    from datetime import UTC, datetime

    from .model import IR_ELIGIBLE_STATUSES, LeagueSnapshot, Matchup, TeamRow

    creds = credentials()
    if not creds["cookie"]:
        raise RuntimeError("YAHOO_COOKIE is not set")
    if not creds["league_id"]:
        raise RuntimeError("YAHOO_LEAGUE_ID is not set")
    league, cookie = creds["league_id"], creds["cookie"]
    session = _session(cookie)

    def get(path: str) -> str:
        resp = session.get(f"{BASE}{path}", timeout=25)
        if looks_logged_out(resp):
            raise RuntimeError(
                "Yahoo session has expired or was signed out: re-copy the Cookie header "
                "from a logged-in fantasy page into the YAHOO_COOKIE secret")
        resp.raise_for_status()
        time.sleep(pause)
        return resp.text

    league_html = get(f"/f1/{league}")
    league_name, standings = parse_standings(league_html, league)
    if not standings:
        # In the playoffs the league page shows the bracket, not the standings
        # table; the standings tab still has it (2026 week 15: probed).
        name2, standings = parse_standings(get(f"/f1/{league}?lhst=stand"), league)
        league_name = league_name or name2
        log.info("Yahoo standings read from the standings tab: %d teams", len(standings))
    my_id = creds["team_id"] or my_team_id(league_html, league)
    if not my_id:
        raise RuntimeError("could not find your team on the league page; set YAHOO_TEAM_ID")

    my_players, slots, bench = parse_roster(get(f"/f1/{league}/{my_id}?week={week}"))
    if not my_players:
        raise RuntimeError("your Yahoo team page parsed to no players; the page layout may "
                           "have changed (run `streamer yahoo-probe --detail`)")

    opp_id = opponent_id(get(f"/f1/{league}/matchup?week={week}"), league, my_id)
    rosters: dict[str, list] = {str(my_id): my_players}
    # Every team's roster: the season simulator plays out the whole league.
    for row in standings:
        tid = row["team_id"]
        if tid in rosters:
            continue
        try:
            rosters[tid], _s, _b = parse_roster(get(f"/f1/{league}/{tid}?week={week}"))
        except RuntimeError:
            raise
        except Exception as exc:  # noqa: BLE001 - one unreadable team should not sink the sync
            log.warning("Yahoo roster for team %s failed: %s", tid, type(exc).__name__)
    if opp_id and str(opp_id) not in rosters:
        rosters[str(opp_id)], _s, _b = parse_roster(get(f"/f1/{league}/{opp_id}?week={week}"))
    opp_players = rosters.get(str(opp_id), []) if opp_id else []

    rules = _league_rules(get, league, week, len(standings), league_html, known or [], season)
    _postseason(get, league, week, rules, league_html)
    if not opp_id:
        # With games on, the matchup page links every team on the scoreboard,
        # so it no longer names one opponent; the schedule still does.
        opp_id = scheduled_opponent(rules.get("schedule") or [], week, str(my_id))
        if opp_id:
            log.info("Yahoo opponent taken from the schedule (the matchup page named none)")
            if str(opp_id) not in rosters:
                rosters[str(opp_id)], _s, _b = parse_roster(get(f"/f1/{league}/{opp_id}?week={week}"))
            opp_players = rosters.get(str(opp_id), [])

    free_agents: list = []
    for pos, pages, sort in (("O", OFFENSE_PAGES, "PTS"), ("K", (0,), "PTS"), ("DEF", (0,), "PTS"),
                             ("O", (0,), "OR")):
        for offset in pages:
            path = free_agent_path(league, pos, week, offset, sort)
            try:
                rows = parse_free_agents(get(path), week)
            except RuntimeError:
                raise
            except Exception as exc:
                if sort == "PTS":
                    from .freshness import WIRE

                    raise RuntimeError(WIRE) from exc
                log.warning("Yahoo reserve list unavailable (%s)", type(exc).__name__)
                continue
            have = {p.player_id for p in free_agents}
            if sort != "PTS":
                # The rank-ordered page is read for the injured it reaches;
                # everyone else on it is already on the projection pages.
                rows = [p for p in rows if p.player_id not in have and p.status in IR_ELIGIBLE_STATUSES]
                log.info("Yahoo free agents by rank: %d on a reserve list or out", len(rows))
            else:
                rows = [p for p in rows if p.player_id not in have]
                if not rows:
                    break                    # the end of the list: later pages have nobody new
            free_agents.extend(rows)
    counts = {pos: sum(p.position == pos for p in free_agents) for pos in ("QB", "RB", "WR", "TE", "K", "DST")}
    log.info("Yahoo free agents by position: %s", counts)
    missing = [pos for pos, n in counts.items() if n == 0]
    if missing:
        log.warning("Yahoo free agents: none read at %s -- a player-list page failed", ", ".join(missing))
    mark_waivers(get, league, week, free_agents)
    log.info("Yahoo unowned players: %d on waivers, %d free agents, %d unknown",
             sum(p.on_waivers is True for p in free_agents), sum(p.on_waivers is False for p in free_agents),
             sum(p.on_waivers is None for p in free_agents))

    teams = []
    for row in standings or [{"team_id": my_id, "name": "My team", "wins": 0,
                              "losses": 0, "ties": 0, "points_for": 0.0}]:
        tid = row["team_id"]
        teams.append(TeamRow(team_id=tid, name=row["name"], wins=row["wins"],
                             losses=row["losses"], ties=row["ties"],
                             points_for=float(row["points_for"] or 0.0),
                             roster=rosters.get(tid, []), is_mine=(tid == str(my_id)),
                             waiver_rank=row.get("waiver_rank"), acquisitions=row.get("moves")))
    if not any(t.is_mine for t in teams):
        teams.append(TeamRow(team_id=str(my_id), name="My team", roster=my_players, is_mine=True))
    if opp_id and not any(t.team_id == str(opp_id) for t in teams):
        teams.append(TeamRow(team_id=str(opp_id), name="Opponent", roster=opp_players))

    snap = LeagueSnapshot(
        platform="yahoo", profile=profile, league_id=str(league), league_name=league_name,
        season=season, week=week, slots=slots, bench_size=bench, teams=teams,
        free_agents=free_agents,
        matchup=Matchup(week=week, my_team_id=str(my_id), opponent_team_id=str(opp_id))
        if opp_id else None,
        synced_at=datetime.now(UTC).isoformat(),
        extra={"source": "yahoo-web"},
        rules=rules,
    )
    # Right after Monday night Yahoo moves to the next week but leaves the
    # standings on the one before for a few hours: count the finished week
    # from the league page's scoreboard (model.settle_lagging_week).
    counted = min((t.wins + t.losses + t.ties for t in snap.teams), default=0)
    if week > int(rules.get("regular_season_weeks") or 14):
        # Only the store can verify that the entire NFL slate is final.
        snap._current_scoreboard = playoff_results(league_html, league, week)
    if week >= 2 and counted == week - 2 and week - 1 <= int(rules.get("regular_season_weeks") or 14):
        try:
            from .model import settle_lagging_week

            scores = league_week_scores(get(f"/f1/{league}?matchup_week={week - 1}&module=matchups"), league)
            if settle_lagging_week(snap, scores, week - 1):
                log.info("Yahoo: week %d counted from the scoreboard (the standings had not counted it yet)", week - 1)
            else:
                log.info("Yahoo: standings a week behind; the scoreboard (%d teams) did not settle it", len(scores))
        except RuntimeError:
            raise
        except Exception as exc:  # noqa: BLE001 - the simulation plays the week out without it, as before
            log.warning("Yahoo scoreboard for week %d unavailable: %s", week - 1, type(exc).__name__)
    return snap


def _league_rules(get, league: str, week: int, n_teams: int, league_html: str,
                  known: list, season: int | None = None) -> dict[str, Any]:
    """Settings plus the rest of the regular-season schedule.

    The schedule is only kept when every remaining week is complete (all
    teams paired): a season simulated with weeks missing would hand out
    too few wins and skew every team's odds.
    """
    try:
        page = get(f"/f1/{league}/settings")
        rules = parse_settings(page, season)
        scoring = parse_scoring(page)
        log.info("Yahoo settings: %d scoring rows read", len(scoring))
        if scoring:
            rules["platform_scoring"] = scoring
    except RuntimeError:
        raise
    except Exception as exc:  # noqa: BLE001 - the week's lineup does not need the rules
        log.warning("Yahoo settings page failed: %s", type(exc).__name__)
        return {}
    reg = rules.get("regular_season_weeks")
    if not reg or n_teams < 2:
        return rules
    per_week = n_teams // 2
    pairs = {(int(w), str(a), str(b)) for w, a, b in known}
    pairs |= matchup_pairs(league_html, league)

    def have(w: int) -> int:
        return sum(1 for p in pairs if p[0] == w)

    for w in range(week, reg + 1):
        if have(w) >= per_week:
            continue
        try:
            found = matchup_pairs(get(f"/f1/{league}?matchup_week={w}&module=matchups"), league)
        except RuntimeError:
            raise
        except Exception as exc:  # noqa: BLE001
            log.warning("Yahoo schedule week %s failed: %s", w, type(exc).__name__)
            break
        pairs |= found
        if not any(p[0] == w for p in found):
            break                               # this page does not list that week's games
    missing = [w for w in range(week, reg + 1) if have(w) < per_week]
    if missing:
        log.warning("Yahoo schedule incomplete: weeks %s have fewer than %d games; "
                    "season odds are skipped until it can be read", missing, per_week)
        return rules
    rules["schedule"] = sorted([w, a, b] for w, a, b in pairs if w <= reg)
    return rules

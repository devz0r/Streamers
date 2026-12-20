"""Private, read-only draft collection. No names, cookies or league identifiers in output."""
from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re

from bs4 import BeautifulSoup
import requests


def espn_rows(data, season):
    if isinstance(data, list):
        data, = data
    draft = data["draftDetail"]
    if data["seasonId"] != season or not draft.get("drafted"):
        raise ValueError("Season or completion unknown")
    return [(int(p["overallPickNumber"]), int(p["roundId"]), p["teamId"], p["playerId"],
             p.get("keeper"), p.get("bidAmount")) for p in draft["picks"]]


def yahoo_rows(html, league, teams):
    """By-round web results only. Require explicit overall numbers and team links."""
    rows = []
    for tr in BeautifulSoup(html, "html.parser").select("tr"):
        cells = tr.find_all("td", recursive=False)
        if not cells:
            continue
        number = re.fullmatch(r"#?(\d+)\.?", cells[0].get_text(strip=True))
        if not number:
            continue
        owners = set()
        players = {a["data-ys-playerid"] for a in tr.select("[data-ys-playerid]")}
        for link in tr.select("a[href]"):
            href = link["href"].split("?")[0].rstrip("/")
            team = re.search(rf"/f1/{re.escape(league)}/(\d+)$", href)
            athlete = re.search(r"/nfl/players/(\d+)$", href)
            if team:
                owners.add(team[1])
            if athlete:
                players.add(athlete[1])
        if len(owners) == len(players) == 1:
            n = int(number[1])
            rows.append((n, (n-1)//teams+1, owners.pop(), players.pop(), None, None))
    return rows


def validate(rows, teams, rounds):
    """Only a complete board for the requested format. Seats follow first appearance."""
    if teams < 2 or rounds < 1 or len(rows) != teams*rounds:
        raise ValueError("Incomplete board")
    seats, players, picks = {}, set(), []
    for n, row in enumerate(sorted(rows, key=lambda x: x[0]), 1):
        pick, rnd, club, player, keeper, cost = row
        if (pick != n or rnd != (n-1)//teams+1 or not str(club).isdigit() or int(club) < 1
                or not re.fullmatch(r"-?[1-9]\d*", str(player)) or str(player) in players
                or (keeper is not None and not isinstance(keeper, bool))
                or (cost is not None and type(cost) is not int)):
            raise ValueError("Invalid pick")
        players.add(str(player))
        seat = seats.setdefault(str(club), len(seats)+1)
        picks.append(dict(overall=n, round=rnd, seat=seat, player_id=str(player),
                          keeper=keeper, bid=cost))
    if len(seats) != teams:
        raise ValueError("Wrong league size")
    return picks, seats


def fetch_board(platform, season, teams):
    """Read the configured league only. Never follow a redirect with a Cookie header."""
    from . import espn, yahoo_web

    cfg = (espn if platform == "espn" else yahoo_web).credentials()
    league = cfg["league_id"]
    if not league or not league.isdigit():
        raise ValueError("Missing league")
    if platform == "espn":
        base = "https://lm-api-reads.fantasy.espn.com/apis/v3/games/ffl"
        path = (f"/leagueHistory/{league}?seasonId={season}" if season < 2018 else
                f"/seasons/{season}/segments/0/leagues/{league}")
        r = requests.get(base+path, params={"view": "mDraftDetail"},
                         cookies={"espn_s2": cfg["espn_s2"], "SWID": cfg["swid"]},
                         timeout=25, allow_redirects=False)
        if r.status_code != 200:
            raise ValueError("Unavailable")
        return espn_rows(r.json(), season)
    if not cfg["cookie"]:
        raise ValueError("Missing session")
    with yahoo_web._session(cfg["cookie"]) as session:
        r = session.get(f"{yahoo_web.BASE}/{season}/f1/{league}/draftresults",
                        timeout=25, allow_redirects=False)
        if r.status_code != 200 or yahoo_web.looks_logged_out(r):
            raise ValueError("Unavailable")
        return yahoo_rows(r.text, league, teams)


def snapshots(directory, revisions):
    if not revisions:
        for path in directory.glob("week_*.json"):
            yield json.loads(path.read_text()), None
        return
    import subprocess

    def git(*args):
        return subprocess.check_output(["git", *args], cwd=directory, stderr=subprocess.DEVNULL)

    log = git("log", "--reverse", "--raw", "--no-abbrev", "--format=%H",
              "--diff-filter=AM", "--", "week_*.json")
    for line in log.decode().splitlines():
        if line.startswith(":"):
            yield json.loads(git("cat-file", "blob", line.split()[3])), commit
        elif line:
            commit = line


def history(directory, season, seats, revisions=False, league=None):
    """Observed rosters, never backfilled into draft picks or waiver claims."""
    observations = []
    for snap, commit in snapshots(directory, revisions):
        if snap["season"] != season:
            continue
        if league is None:
            league = str(snap["league_id"])
        if str(snap["league_id"]) != league:
            raise ValueError("Mismatched league")
        clubs = sorted(str(t["team_id"]) for t in snap["teams"])
        if not seats:
            seats.update({club: i for i, club in enumerate(clubs, 1)})
        if not clubs or len(set(clubs)) != len(clubs) or not set(clubs).issubset(seats):
            raise ValueError("Mismatched teams")
        short = any(len(t["roster"]) < sum(snap["slots"].values()) for t in snap["teams"])
        for t in snap["teams"]:
            ids = [str(p["player_id"]) for p in t["roster"]]
            if not all(re.fullmatch(r"-?\d+", pid) for pid in ids):
                raise ValueError("Unexpected player id")
            observations.append(dict(week=snap["week"], observed_at=snap["synced_at"],
                                     seat=seats[str(t["team_id"])], ours=t["is_mine"],
                                     roster=sorted(ids), revision=commit, short_roster_present=short,
                                     missing_teams=len(seats)-len(clubs), slots=snap["slots"],
                                     bench=snap.get("bench_size")))
    return sorted(observations, key=lambda d: (d["week"], d["observed_at"], d["seat"]))


def save(root, platform, season, picks, observations):
    if root.resolve().is_relative_to(Path(__file__).resolve().parents[3]):
        raise ValueError("Private directory required")
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    now = datetime.now(timezone.utc)
    output = root / f"{platform}-{season}-{now:%Y%m%dT%H%M%S%fZ}.json"
    data = dict(version=1, platform=platform, season=season, collected_at=now.isoformat(),
                picks=picks, observations=observations)
    with os.fdopen(os.open(output, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "w") as f:
        json.dump(data, f)

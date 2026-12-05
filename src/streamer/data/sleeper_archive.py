"""An archive of real fantasy leagues from Sleeper's public API.

    SLEEPER_SEED=<username, user id or league id> python -m streamer.data.sleeper_archive \\
        --seasons 2022,2023,2024,2025 --max-leagues 50 --out out/sleeper

Sleeper's read-only API (docs.sleeper.com) needs no key but has no league
search, so leagues are found by walking out from one seed: the seed's
leagues, the managers in them, their leagues, and so on, breadth first, per
season. Kept: finished redraft leagues of 8-14 teams with playoffs and no
defensive players. For each, everything needed to replay the season as it was played:

- ``leagues``: size, scoring (points per catch, passing touchdown), lineup
  slots, playoff teams and first playoff week, waiver type (FAAB or rolling);
- ``teams``: each roster's final record, points and finish, and an anonymous
  manager key (a salted hash of the Sleeper user id; the salt is drawn per
  crawl and never saved, so a key means the same manager across the leagues
  and seasons of one crawl and nothing outside it);
- ``weeks``: each team's starters, bench and points, week by week;
- ``moves``: every completed waiver claim, free-agent add, drop and trade, with
  its week, time and FAAB bid;
- ``drafts``: every pick.

No usernames, display names, team names or Sleeper ids are kept (leagues and
transactions are salted hashes too: a Sleeper league id leads back to its members). Requests are paced at
:data:`PER_SECOND` (Sleeper asks for under 1,000 a minute). Runs as the
``sleeper-archive`` workflow (the sandbox cannot reach Sleeper); the workflow
prints aggregates only. DECISIONS.md, "An archive of real leagues (Sleeper)".
"""

from __future__ import annotations

import argparse
import hashlib
import logging
import os
import secrets
import sys
import time
from collections import Counter, deque
from pathlib import Path

import pandas as pd

log = logging.getLogger(__name__)

BASE = "https://api.sleeper.app/v1"
PER_SECOND = 8.0
REG_WEEKS = 18
#: Sleeper's first fantasy season.
FIRST_SEASON = 2017
SKILL_SLOTS = {"QB", "RB", "WR", "TE", "FLEX", "SUPER_FLEX", "REC_FLEX", "WRRB_FLEX", "K", "DEF", "BN", "IR",
               "TAXI"}


class Client:
    """GETs Sleeper's API at a steady pace, with a few retries; None on a miss."""

    def __init__(self, per_second: float = PER_SECOND, session=None):
        import requests

        self.gap = 1.0 / per_second
        self.last = 0.0
        self.calls = 0
        self.errors = 0
        self.s = session or requests.Session()
        self.s.headers["User-Agent"] = "streamer-fantasy-research/1.0"

    def get(self, path: str):
        for attempt in range(4):
            wait = self.last + self.gap - time.monotonic()
            if wait > 0:
                time.sleep(wait)
            self.last = time.monotonic()
            self.calls += 1
            try:
                r = self.s.get(BASE + path, timeout=30)
            except Exception:  # noqa: BLE001 - network blip: back off and retry
                time.sleep(2 ** attempt)
                continue
            if r.status_code == 429 or r.status_code >= 500:
                time.sleep(5 * 2 ** attempt)
                continue
            if r.status_code != 200:
                self.errors += 1
                return None
            try:
                return r.json()
            except ValueError:
                self.errors += 1
                return None
        self.errors += 1
        return None


def keep(league: dict) -> str | None:
    """Why a league is left out (None: kept)."""
    if not league or league.get("status") != "complete":
        return "not finished"
    st = league.get("settings") or {}
    if int(st.get("type", 0) or 0) != 0:
        return "keeper or dynasty"
    n = int(league.get("total_rosters") or 0)
    if not 8 <= n <= 14:
        return "size"
    if any(s not in SKILL_SLOTS for s in league.get("roster_positions") or []):
        return "defensive players"
    if (st.get("best_ball") or 0) == 1:
        return "best ball"
    if not int(st.get("playoff_week_start", 0) or 0) or not int(st.get("playoff_teams", 0) or 0):
        # Sleeper's own public leagues (12 teams, two games a week, 18 weeks, no
        # playoffs) were three in four of the first big crawl: not a home league.
        return "no playoffs"
    return None


class Crawl:
    def __init__(self, client: Client, seasons: list[int], max_leagues: int, salt: str | None = None):
        self.c = client
        self.seasons = seasons
        self.max = max_leagues
        self.salt = salt or secrets.token_hex(16)
        self.why = Counter()
        self.rows: dict[str, list[dict]] = {k: [] for k in ("leagues", "teams", "weeks", "moves", "drafts")}

    def manager(self, user_id) -> str | None:
        if not user_id:
            return None
        return hashlib.sha256(f"{self.salt}:{user_id}".encode()).hexdigest()[:16]

    def key(self, kind: str, raw) -> str | None:
        """A Sleeper league or transaction id, salted and hashed like a manager."""
        return None if not raw else hashlib.sha256(f"{self.salt}:{kind}:{raw}".encode()).hexdigest()[:16]

    def seed_users(self, seed: str) -> list[str]:
        """The seed as user ids: a username or user id, or a league id (its managers)."""
        u = self.c.get(f"/user/{seed}")
        if u and u.get("user_id"):
            return [str(u["user_id"])]
        users = self.c.get(f"/league/{seed}/users") or []
        return [str(x["user_id"]) for x in users if x.get("user_id")]

    def discover(self, seed_users: list[str], season: int) -> list[dict]:
        """Up to ``max`` kept leagues of ``season``, breadth first from the seed users."""
        users, seen_u, seen_l, out = deque(seed_users), set(seed_users), set(), []
        while users and len(out) < self.max:
            uid = users.popleft()
            for lg in self.c.get(f"/user/{uid}/leagues/nfl/{season}") or []:
                lid = str(lg.get("league_id"))
                if lid in seen_l:
                    continue
                seen_l.add(lid)
                why = keep(lg)
                self.why[why or "kept"] += 1
                if why is None and len(out) < self.max:
                    out.append(lg)
                for m in self.c.get(f"/league/{lid}/users") or []:
                    mid = str(m.get("user_id") or "")
                    if mid and mid not in seen_u:
                        seen_u.add(mid)
                        users.append(mid)
                if len(out) >= self.max:
                    break
        return out

    def fetch(self, lg: dict, season: int) -> None:
        """Everything about one league, into the tables."""
        lid = str(lg["league_id"])
        lk = self.key("league", lid)                  # Sleeper's id would lead back to the members
        st = lg.get("settings") or {}
        sc = lg.get("scoring_settings") or {}
        slots = lg.get("roster_positions") or []
        self.rows["leagues"].append({
            "season": season, "league": lk, "teams": int(lg.get("total_rosters") or 0),
            "rec": float(sc.get("rec", 0) or 0), "pass_td": float(sc.get("pass_td", 4) or 4),
            "slots": ",".join(slots), "superflex": "SUPER_FLEX" in slots,
            "playoff_teams": int(st.get("playoff_teams", 0) or 0),
            "playoff_week_start": int(st.get("playoff_week_start", 0) or 0),
            "waiver_type": int(st.get("waiver_type", 0) or 0),              # 2: FAAB
            "waiver_budget": int(st.get("waiver_budget", 0) or 0),
            "trade_deadline": int(st.get("trade_deadline", 0) or 0),
        })
        owner = {}
        for r in self.c.get(f"/league/{lid}/rosters") or []:
            rs = r.get("settings") or {}
            owner[r.get("roster_id")] = r.get("owner_id")
            self.rows["teams"].append({
                "season": season, "league": lk, "roster_id": int(r.get("roster_id") or 0),
                "manager": self.manager(r.get("owner_id")),
                "wins": int(rs.get("wins", 0) or 0), "losses": int(rs.get("losses", 0) or 0),
                "ties": int(rs.get("ties", 0) or 0),
                "fpts": float(rs.get("fpts", 0) or 0) + float(rs.get("fpts_decimal", 0) or 0) / 100,
                "final_players": ",".join(map(str, r.get("players") or [])),
            })
        last = int(st.get("last_scored_leg") or 0) or REG_WEEKS - 1
        for w in range(1, min(last, REG_WEEKS) + 1):
            for m in self.c.get(f"/league/{lid}/matchups/{w}") or []:
                self.rows["weeks"].append({
                    "season": season, "league": lk, "week": w, "roster_id": int(m.get("roster_id") or 0),
                    "matchup_id": m.get("matchup_id"), "points": float(m.get("points") or 0),
                    "starters": ",".join(map(str, m.get("starters") or [])),
                    "players": ",".join(map(str, m.get("players") or [])),
                })
            for t in self.c.get(f"/league/{lid}/transactions/{w}") or []:
                if t.get("status") != "complete":
                    continue
                adds, drops = t.get("adds") or {}, t.get("drops") or {}
                for pid, rid in adds.items():
                    self._move(season, lk, w, t, "add", pid, rid)
                for pid, rid in drops.items():
                    self._move(season, lk, w, t, "drop", pid, rid)
        bracket = self.c.get(f"/league/{lid}/winners_bracket") or []
        place = {}
        for b in bracket:
            if b.get("p") and b.get("w"):
                place[b["w"]] = min(place.get(b["w"], 99), int(b["p"]))
            if b.get("p") and b.get("l"):
                place[b["l"]] = min(place.get(b["l"], 99), int(b["p"]) + 1)
        for row in self.rows["teams"]:
            if row["league"] == lk and row["season"] == season:
                row["finish"] = place.get(row["roster_id"])
        if lg.get("draft_id"):
            for p in self.c.get(f"/draft/{lg['draft_id']}/picks") or []:
                self.rows["drafts"].append({
                    "season": season, "league": lk, "pick": int(p.get("pick_no") or 0),
                    "round": int(p.get("round") or 0), "roster_id": p.get("roster_id"),
                    "player": str(p.get("player_id") or ""),
                })

    def _move(self, season, lk, week, t, kind, pid, rid) -> None:
        st = t.get("settings") or {}
        self.rows["moves"].append({
            "season": season, "league": lk, "week": week, "type": t.get("type"), "kind": kind,
            "player": str(pid), "roster_id": int(rid or 0), "bid": st.get("waiver_bid"),
            "created": t.get("created"), "transaction": self.key("tx", t.get("transaction_id")),
        })

    def widen(self, users: list[str], stepping: list[int], cap: int = 2000) -> list[str]:
        """The seed users plus the managers in their leagues of the ``stepping``
        seasons (the current one included), so that a seed with no league in a
        past season still leads into it. A league's ``previous_league_id`` (last
        season's league) adds that league's managers too."""
        out, seen = list(users), set(users)
        for uid in list(users):
            for season in stepping:
                for lg in self.c.get(f"/user/{uid}/leagues/nfl/{season}") or []:
                    ids = [str(lg.get("league_id"))]
                    if lg.get("previous_league_id") and str(lg["previous_league_id"]) != "0":
                        ids.append(str(lg["previous_league_id"]))
                    for lid in ids:
                        for m in self.c.get(f"/league/{lid}/users") or []:
                            mid = str(m.get("user_id") or "")
                            if mid and mid not in seen and len(out) < cap:
                                seen.add(mid)
                                out.append(mid)
        return out

    def run(self, seed: str) -> dict:
        users = self.seed_users(seed)
        # Every season Sleeper has had (2017 on): a seed whose last league was years ago still leads in.
        stepping = list(range(max(self.seasons) + 1, FIRST_SEASON - 1, -1))
        users = self.widen(users, stepping)
        log.info("starting from %d managers", len(users))
        found = {}
        for season in self.seasons:
            leagues = self.discover(users, season)
            found[season] = len(leagues)
            for i, lg in enumerate(leagues):
                self.fetch(lg, season)
                if (i + 1) % 25 == 0:
                    log.info("season %d: %d of %d leagues fetched (%d calls)", season, i + 1, len(leagues), self.c.calls)
        return found

    def frames(self) -> dict[str, pd.DataFrame]:
        return {k: pd.DataFrame(v) for k, v in self.rows.items()}


def report(frames: dict[str, pd.DataFrame], found: dict, why: Counter, calls: int, errors: int) -> list[str]:
    """Aggregates only: what was found and whether it can replay a season."""
    out = [f"seed users found; {calls} calls, {errors} misses",
           "leagues looked at: " + ", ".join(f"{k} {v}" for k, v in why.most_common())]
    lg, wk, mv, tm = frames["leagues"], frames["weeks"], frames["moves"], frames["teams"]
    for s, n in found.items():
        line = f"{s}: {n} leagues kept"
        if len(lg) and n:
            x = lg[lg.season == s]
            line += (f"; teams {x.teams.median():.0f} (median), PPR {x.rec.eq(1).mean():.0%}, half {x.rec.eq(0.5).mean():.0%}, "
                     f"superflex {x.superflex.mean():.0%}, FAAB {x.waiver_type.eq(2).mean():.0%}")
            w = wk[wk.season == s] if len(wk) else wk
            if len(w):
                per = w.groupby("league").week.nunique()
                line += f"; weeks with lineups {per.median():.0f} (median)"
            m = mv[mv.season == s] if len(mv) else mv
            if len(m):
                adds = m[m.kind == "add"]
                per = adds.groupby("league").size().reindex(x.league, fill_value=0)
                line += (f"; adds a league {per.median():.0f} (median), waiver {adds.type.eq('waiver').mean():.0%}, "
                         f"trades {m.type.eq('trade').groupby(m.league).any().mean():.0%} of leagues")
            t = tm[tm.season == s] if len(tm) else tm
            if len(t) and "finish" in t:
                line += f"; champion known {t[t.finish == 1].league.nunique() / max(n, 1):.0%}"
        out.append(line)
    if len(tm):
        seasons_per = tm.dropna(subset=["manager"]).groupby("manager").season.nunique()
        out.append(f"managers: {len(seasons_per)}; in 2+ seasons {int((seasons_per >= 2).sum())}, "
                   f"3+ {int((seasons_per >= 3).sum())}")
    return out


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    ap = argparse.ArgumentParser()
    ap.add_argument("--seasons", default="2022,2023,2024,2025")
    ap.add_argument("--max-leagues", type=int, default=50)
    ap.add_argument("--out", default="out/sleeper")
    a = ap.parse_args(argv)
    seed = os.environ.get("SLEEPER_SEED", "").strip()
    if not seed:
        print("no seed: set SLEEPER_SEED (a Sleeper username, user id or league id)")
        return 2
    crawl = Crawl(Client(), [int(s) for s in a.seasons.split(",")], a.max_leagues)
    found = crawl.run(seed)
    frames = crawl.frames()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for k, df in frames.items():
        df.to_parquet(out / f"{k}.parquet", index=False)
    lines = report(frames, found, crawl.why, crawl.c.calls, crawl.c.errors)
    (out / "report.txt").write_text("\n".join(lines) + "\n")
    for line in lines:
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())

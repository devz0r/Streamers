"""In-season commands: sync, lineup, waivers, matchup, yahoo-auth.

Kept out of the main CLI module so the streaming commands stay readable; the
main parser imports :func:`register` to attach these.
"""

from __future__ import annotations

import argparse
import logging
import sys
from dataclasses import dataclass

from ..config import Config
from ..league.freshness import CONFIG, advice_issue, projection_issue, safe_error, slate_issue
from ..league.model import short_status

log = logging.getLogger(__name__)


class AdviceUnavailable(Exception):
    """No current league advice is safe to display."""


@dataclass
class Prepared:
    snapshot: object
    rankings: object
    report: object
    projection_report: object
    vegas: object = None


def _prepare(args: argparse.Namespace, cfg: Config) -> Prepared:
    """Load the snapshot, project every player, optimise the lineup."""
    from datetime import UTC, datetime

    from ..league.store import load_snapshot, read_status
    from ..rankings import rank_week
    from .matchup import build_report
    from .projections import project_snapshot
    from .vegas import attach as attach_vegas

    week = getattr(args, "week", None)
    snapshot = load_snapshot(cfg, week)
    issue = advice_issue(snapshot, read_status(cfg), cfg, cfg.current_season, week or snapshot.week, datetime.now(UTC))
    if issue:
        raise AdviceUnavailable(issue)
    rankings = rank_week(snapshot.week, snapshot.season, cfg, allow_network=not args.offline)
    if issue := slate_issue(snapshot, rankings):
        raise AdviceUnavailable(issue)
    projection_report = project_snapshot(snapshot, cfg, rankings, allow_network=not args.offline)
    if issue := projection_issue(snapshot, projection_report, rankings):
        raise AdviceUnavailable(issue)
    vegas = attach_vegas(snapshot, cfg, allow_network=not args.offline)
    from .vegas import blend_market

    blend_market(snapshot, cfg)
    report = build_report(snapshot, cfg)
    return Prepared(snapshot, rankings, report, projection_report, vegas)


def _fmt_player(p, width: int = 26) -> str:
    tag = ""
    if p.is_out:
        tag = " (OUT)" if not p.on_bye else " (BYE)"
    elif p.is_questionable:
        tag = f" ({short_status(p.status)})"
    name = f"{p.name}{tag}"
    return f"{name:<{width}}"[:width]


def _print_lineup_block(title: str, lineup, cfg: Config, changes=None, vegas: bool = False) -> None:
    print(f"\n{title}")
    head = f"  {'Slot':<6} {'Player':<24} {'Pos':<4} {'Tm':<4} {'Proj':>6}"
    print(head + (f" {'Vegas':>6}" if vegas else "") + f" {'±':>5}")
    changed = {p.player_id for _s, _b, p in (changes or [])}
    for slot, p in lineup.flat():
        mark = " *" if p.player_id in changed else ""
        col = ""
        if vegas:
            col = f" {p.vegas_points:>6.1f}" if p.vegas_points is not None else f" {'--':>6}"
        print(f"  {slot:<6} {_fmt_player(p)} {p.position:<4} {p.team or '--':<4} "
              f"{(p.projection or 0):>6.1f}{col} {(p.projection_sd or 0):>5.1f}{mark}")
    tail = f"  {'':<6} {'expected':<24} {'':<4} {'':<4} {lineup.expected:>6.1f}"
    if vegas:
        total = sum(p.vegas_points for _s, p in lineup.flat() if p.vegas_points is not None)
        tail += f" {total:>6.1f}"
    print(tail + f" {lineup.sd:>5.1f}")


def cmd_sync(args: argparse.Namespace, cfg: Config) -> int:
    from ..league.store import platform_for, record_sync, sync

    codes = []
    for bound in _selected(args, cfg):
        try:
            platform = platform_for(bound)
        except ValueError as exc:
            print(f"  {bound.profile_description}: {exc}")
            continue
        try:
            path = sync(bound, week=args.week, season=args.season)
            print(f"  {bound.profile_description}: synced {platform} league -> {path}")
            record_sync(bound, args.week, ok=True)
            codes.append(0)
        except Exception as exc:
            msg = safe_error(exc)
            record_sync(bound, args.week, ok=False, error=msg)
            if args.skip_missing and msg == CONFIG:
                print(f"  {bound.profile_description}: skipped ({msg})")
                continue
            print(f"  {bound.profile_description}: sync failed: {msg}", file=sys.stderr)
            codes.append(1)
    return max(codes) if codes else 0


def cmd_lineup(args: argparse.Namespace, cfg: Config) -> int:
    for bound in _selected(args, cfg):
        print(f"\n{'=' * 72}\n  {bound.profile_description}")
        try:
            prep = _prepare(args, bound)
        except (FileNotFoundError, AdviceUnavailable) as exc:
            print(f"  {exc}")
            continue
        rep = prep.report
        opt = rep.optimisation
        print(f"  Week {prep.snapshot.week} vs {rep.opponent_name or '?'}: "
              f"P(win) {rep.win_probability:.0%} ({rep.verdict()})")
        if rep.current_win_probability is not None:
            print(f"  current lineup P(win) {rep.current_win_probability:.0%} -> "
                  f"recommended {opt.best_win.win_probability:.0%} "
                  f"({opt.win_gain:+.1%}), {opt.n_lineups} lineups evaluated")
        has_vegas = bool(prep.vegas and prep.vegas.is_usable)
        _print_lineup_block("  Recommended (max P(win)):", opt.best_win, bound,
                            opt.changes, vegas=has_vegas)
        if has_vegas:
            from .vegas import disagreements, vegas_lineup

            market = vegas_lineup(prep.snapshot, bound)
            swaps = [p for _s, p in market.flat() if p.player_id not in opt.best_win.player_ids]
            benched = [p for _s, p in opt.best_win.flat() if p.player_id not in market.player_ids]
            print(f"\n  Sportsbook props: {prep.vegas.description}")
            if swaps:
                for a, b in zip(swaps, benched):
                    print(f"    the market would start {a.name} over {b.name}")
            else:
                print("    the market would start the same lineup")
            decisive = set(opt.best_win.player_ids) | set(market.player_ids)
            if prep.vegas.eligible and prep.vegas.matched_startable < prep.vegas.eligible:
                print(f"    priced {prep.vegas.matched_startable} of "
                      f"{prep.vegas.eligible} startable players so far")
            gaps = disagreements(prep.snapshot, 3, among=decisive)
            if gaps:
                detail = ", ".join(f"{p.name} {d:+.1f}" for p, d in gaps)
                print(f"    biggest disagreements (market minus ours): {detail}")
            if prep.vegas.credits_remaining is not None:
                print(f"    odds API credits remaining: {prep.vegas.credits_remaining}")
        for w in (prep.vegas.warnings if prep.vegas else []):
            print(f"    - {w}")
        if opt.reasons:
            print("\n  Not simply the highest projections, because:")
            for r in opt.reasons:
                print(f"    - {r}")
        if opt.changes:
            print("\n  Changes from your current lineup:")
            for slot, benched, started in opt.changes:
                if benched is not None:
                    print(f"    {slot:<6} start {started.name} over {benched.name}")
                else:
                    print(f"    {slot:<6} start {started.name}")
        else:
            print("\n  Your current lineup is already optimal.")
        if opt.opponent is not None:
            print(f"\n  Opponent projected {opt.opponent.expected:.1f} ± {opt.opponent.sd:.1f}")
        for n in rep.notes + prep.projection_report.notes + prep.projection_report.lock_notes:
            print(f"  note: {n}")
    return 0


def cmd_waivers(args: argparse.Namespace, cfg: Config) -> int:
    from .waivers import drop_watch, recommend

    for bound in _selected(args, cfg):
        print(f"\n{'=' * 72}\n  {bound.profile_description}")
        try:
            prep = _prepare(args, bound)
        except (FileNotFoundError, AdviceUnavailable) as exc:
            print(f"  {exc}")
            continue
        moves = recommend(prep.snapshot, min_gain=float(bound.raw["roster"]["waiver_min_gain"]))
        print(f"  Week {prep.snapshot.week} waiver moves ({len(moves)}):")
        if not moves:
            print("    nothing on the wire clears the bar")
        for i, m in enumerate(moves, 1):
            drop = f" drop {m.drop.name} ({m.drop.position})" if m.drop else ""
            print(f"  {i:>2}. [{m.tag:<7}] ADD {m.add.name} ({m.add.position}, {m.add.team or '--'})"
                  f"{drop}   +{m.score:.1f}")
            print(f"       {m.reason}")
        watch = drop_watch(prep.snapshot)
        print("\n  Drop watch (lowest value on your roster):")
        for p in watch:
            print(f"    {_fmt_player(p)} {p.position:<4} proj {(p.projection or 0):.1f}  ros {(p.ros_value or 0):.1f}")
        for n in prep.projection_report.notes:
            print(f"  note: {n}")
    return 0


def cmd_matchup(args: argparse.Namespace, cfg: Config) -> int:
    for bound in _selected(args, cfg):
        print(f"\n{'=' * 72}\n  {bound.profile_description}")
        try:
            prep = _prepare(args, bound)
        except (FileNotFoundError, AdviceUnavailable) as exc:
            print(f"  {exc}")
            continue
        rep, opt = prep.report, prep.report.optimisation
        me = prep.snapshot.my_team
        print(f"  Week {prep.snapshot.week}: {me.name} ({me.wins}-{me.losses}) vs {rep.opponent_name}")
        print(f"  P(win) {rep.win_probability:.0%} -- {rep.verdict()}")
        print(f"  you   {opt.best_win.expected:6.1f} ± {opt.best_win.sd:4.1f}")
        if opt.opponent:
            print(f"  them  {opt.opponent.expected:6.1f} ± {opt.opponent.sd:4.1f}")
        swing = rep.swing_players(3)
        if swing:
            print("  swing players: " + ", ".join(f"{p.name} (±{p.projection_sd:.0f})" for p in swing))
        if opt.changes:
            print(f"  {len(opt.changes)} lineup change(s) would take you from "
                  f"{rep.current_win_probability:.0%} to {rep.win_probability:.0%} -- see `streamer lineup`")
    return 0


def cmd_yahoo_auth(args: argparse.Namespace, cfg: Config) -> int:
    """One-time browser authorisation; prints the refresh token to store."""
    import json
    import os

    from ..data.odds import _load_dotenv

    _load_dotenv(cfg.root)
    cid = os.environ.get("YAHOO_CLIENT_ID", "").strip()
    sec = os.environ.get("YAHOO_CLIENT_SECRET", "").strip()
    if not cid or not sec:
        print("Set YAHOO_CLIENT_ID and YAHOO_CLIENT_SECRET first (from developer.yahoo.com).",
              file=sys.stderr)
        return 2
    try:
        from yahoo_oauth import OAuth2
    except ImportError:
        print("pip install yahoo-fantasy-api yahoo-oauth", file=sys.stderr)
        return 2
    path = cfg.data_dir / ".yahoo_oauth.json"
    path.write_text(json.dumps({"consumer_key": cid, "consumer_secret": sec}))
    print("A browser window (or a URL to open) will ask you to approve the app.")
    print("Paste the verification code back here when prompted.\n")
    session = OAuth2(None, None, from_file=str(path))
    if not session.token_is_valid():
        session.refresh_access_token()
    data = json.loads(path.read_text())
    token = data.get("refresh_token")
    if not token:
        print("Authorisation did not produce a refresh token.", file=sys.stderr)
        return 1
    # Minting a token says nothing about what it is allowed to read. Yahoo
    # grants Fantasy Sports access through a review, and a token minted from
    # an app without that permission authenticates happily and then fails on
    # every fantasy call -- so check now, while the person is still here.
    print("\nChecking the token can actually read Fantasy Sports...")
    try:
        import yahoo_fantasy_api as yfa

        yfa.Game(session, "nfl").game_id()
        print("  OK -- Fantasy Sports access confirmed.\n")
    except Exception as exc:  # noqa: BLE001
        from ..league.yahoo import explain_error

        print(f"  FAILED -- {explain_error(exc)}\n", file=sys.stderr)
        print("The token below is still the newest one, but it will not work "
              "until that is resolved.\n", file=sys.stderr)

    print("Add this as the YAHOO_REFRESH_TOKEN secret (and to .env for local runs):\n")
    print(f"  {token}\n")
    print(f"The token file at {path} is git-ignored; it will be refreshed automatically.")
    return 0


def cmd_fantasypros_probe(args: argparse.Namespace, cfg: Config) -> int:
    """Describe what the FantasyPros API returns: status, field names and
    counts -- never values, never the key (workflow logs are public)."""
    from ..data import fantasypros
    from ..data.odds import _load_dotenv

    _load_dotenv(cfg.root)
    season = args.season or cfg.current_season
    lines = fantasypros.probe(cfg, season, args.week or 1)
    for line in lines:
        print(line)
    return 0 if all("HTTP 200" in line for line in lines) else 1


def cmd_sgo_probe(args: argparse.Namespace, cfg: Config) -> int:
    """Describe SportsGameOdds' NFL feed: books, stat IDs, field names."""
    from ..data import sgo

    lines = sgo.probe(cfg)
    for line in lines:
        print(line)
    return 0 if lines and "HTTP 200" in lines[0] else 1


def cmd_news_probe(args: argparse.Namespace, cfg: Config) -> int:
    """Describe the free player-news sources: ESPN's fantasy news, Sleeper's
    team field and trending adds, Pro Football Rumors and RotoWire RSS."""
    from ..data import news

    for line in news.probe(cfg):
        print(line)
    return 0


def cmd_sleeper_probe(args: argparse.Namespace, cfg: Config) -> int:
    """Describe Sleeper's free player database: fields filled, a few depth
    charts. Public data, no key."""
    from ..data import sleeper

    lines = sleeper.probe(cfg)
    for line in lines:
        print(line)
    return 0 if lines and "HTTP 200" in lines[0] else 1


def cmd_yahoo_probe(args: argparse.Namespace, cfg: Config) -> int:
    """Describe Yahoo's fantasy pages so the reader can be written against them.

    Prints shape only -- status, session state, embedded JSON keys, table
    structure -- never cookies and never page content.
    """
    from ..data.odds import _load_dotenv
    from ..league.yahoo_web import credentials, probe

    _load_dotenv(cfg.root)
    creds = credentials()
    if not creds["cookie"]:
        print("Set YAHOO_COOKIE first: copy the whole Cookie request header from a "
              "logged-in fantasy page (DevTools -> Network -> any request to "
              "fantasysports.yahoo.com -> Request Headers -> Cookie).", file=sys.stderr)
        return 2
    if not creds["league_id"]:
        print("YAHOO_LEAGUE_ID is not set.", file=sys.stderr)
        return 2
    from ..league.yahoo_web import cookie_names

    names = cookie_names(creds["cookie"])
    print(f"Probing Yahoo with {len(names)} cookies, {len(creds['cookie'])} chars "
          f"(values not shown).")
    print(f"  cookie names: {', '.join(names) or '(none parsed -- check the paste)'}")
    session_like = [n for n in names if n.upper() in ("A1", "A3", "T", "Y", "SSL", "A1S", "B")]
    if not session_like:
        print("  WARNING: none of Yahoo's session cookies (A1, A3, T, Y, SSL) are "
              "present, so this will almost certainly read as logged out.")
    print()
    bad = 0
    for res in probe(creds["league_id"], creds["team_id"], creds["cookie"], args.week,
                     detail=getattr(args, "detail", False)):
        for line in res.lines():
            print(line)
        print()
        if res.error or res.logged_out or res.status >= 400:
            bad += 1
    if bad:
        print(f"{bad} page(s) did not come back usable.", file=sys.stderr)
    return 1 if bad else 0


def _selected(args: argparse.Namespace, cfg: Config) -> list[Config]:
    choice = getattr(args, "profile", None) or "all"
    names = cfg.profile_names if choice == "all" else [choice]
    return [cfg.for_profile(name) for name in names]


def register(sub: argparse._SubParsersAction, add_week) -> None:
    """Attach the in-season commands to the main parser."""
    p = sub.add_parser("sync", help="pull your league (rosters, free agents, matchup) into a snapshot")
    add_week(p)
    p.add_argument("--skip-missing", action="store_true",
                   help="skip a league whose credentials are not set instead of failing")
    p.set_defaults(func=cmd_sync)

    p = sub.add_parser("lineup", help="the lineup that maximises your chance of winning this week")
    p.add_argument("--week", type=int, default=None, help="snapshot week (default: newest)")
    p.add_argument("--season", type=int, default=None)
    p.set_defaults(func=cmd_lineup)

    p = sub.add_parser("waivers", help="ranked add/drop moves from the free-agent pool")
    p.add_argument("--week", type=int, default=None, help="snapshot week (default: newest)")
    p.add_argument("--season", type=int, default=None)
    p.set_defaults(func=cmd_waivers)

    p = sub.add_parser("matchup", help="win probability and what would move it")
    p.add_argument("--week", type=int, default=None, help="snapshot week (default: newest)")
    p.add_argument("--season", type=int, default=None)
    p.set_defaults(func=cmd_matchup)

    p = sub.add_parser("fantasypros-probe",
                       help="describe the FantasyPros API's responses (diagnostic, prints no values)")
    p.add_argument("--week", type=int, default=None)
    p.add_argument("--season", type=int, default=None)
    p.set_defaults(func=cmd_fantasypros_probe)

    p = sub.add_parser("sgo-probe",
                       help="describe SportsGameOdds' NFL feed (diagnostic, prints no prices or names)")
    p.set_defaults(func=cmd_sgo_probe)

    p = sub.add_parser("dstk-blend",
                       help="grade a blend of our D/ST and K rankings with the FantasyPros consensus, 2023-2025")
    p.set_defaults(func=_cmd_dstk_blend)

    p = sub.add_parser("dstk-grade", help="grade this season's D/ST and K picks against the consensus (aggregates only)")
    p.set_defaults(func=_cmd_dstk_grade)
    p = sub.add_parser("news-probe",
                       help="describe the free player-news sources (ESPN, Sleeper, Pro Football Rumors)")
    p.set_defaults(func=cmd_news_probe)

    p = sub.add_parser("sleeper-probe",
                       help="describe Sleeper's free player database (depth charts, injury details)")
    p.set_defaults(func=cmd_sleeper_probe)

    p = sub.add_parser("yahoo-probe",
                       help="describe Yahoo's fantasy pages (diagnostic, prints no secrets)")
    p.add_argument("--week", type=int, default=None)
    p.add_argument("--season", type=int, default=None)
    p.add_argument("--detail", action="store_true",
                   help="also outline table rows, with all text scrubbed")
    p.set_defaults(func=cmd_yahoo_probe)

    p = sub.add_parser("yahoo-auth", help="one-time Yahoo OAuth; prints the refresh token")
    p.set_defaults(func=cmd_yahoo_auth)


def _cmd_dstk_grade(args, cfg) -> int:
    from ..dstk_consensus import season_grade

    for profile in ("espn", "yahoo"):
        for line in season_grade(cfg, profile, int(cfg.raw["season"]["current"])):
            print(line)
    return 0


def _cmd_dstk_blend(args, cfg) -> int:
    from ..dstk_consensus import blend_backtest

    for line in blend_backtest(cfg.for_profile("espn")):
        print(line)
    return 0

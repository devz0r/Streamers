"""Local only. Read credentials from the normal environment, never print responses."""
import argparse
import os
from pathlib import Path

from dotenv import load_dotenv

from streamer.league.draft import fetch_board, history, save, validate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("platform", choices=("espn", "yahoo"))
    parser.add_argument("season", type=int)
    parser.add_argument("--teams", type=int, required=True)
    parser.add_argument("--rounds", type=int, required=True)
    parser.add_argument("--board", action="store_true", help="Request a complete board from the platform")
    parser.add_argument("--revisions", action="store_true", help="Read each tracked snapshot revision")
    parser.add_argument("--history", action="store_true", help="Include same-league repository snapshots")
    parser.add_argument("--directory", type=Path, default=Path.home()/".streamer-drafts")
    args = parser.parse_args()
    if os.getenv("GITHUB_ACTIONS") or not (args.history or args.revisions or args.board):
        parser.error("Run locally with --board and/or --history")
    seats, picks, observations = {}, None, []
    if args.board:
        load_dotenv()
        picks, seats = validate(fetch_board(args.platform, args.season, args.teams), args.teams, args.rounds)
    if args.history or args.revisions:
        directory = Path(__file__).resolve().parents[1]/"data"/"leagues"/args.platform
        league = os.environ[args.platform.upper()+"_LEAGUE_ID"].strip() if args.board else None
        observations = history(directory, args.season, seats, args.revisions, league)
        if not observations or len(seats) != args.teams:
            raise ValueError("Missing history")
    save(args.directory, args.platform, args.season, picks, observations)
    print(args.platform, args.season, "picks", len(picks) if picks else "unknown",
          "team observations", len(observations))


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        raise SystemExit(f"Archive unavailable ({type(error).__name__}). Check access, season and format.") from None

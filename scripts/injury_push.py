"""Opt-in phone push monitor. Run once per two minutes from one Linux host."""
from __future__ import annotations

import argparse
from datetime import UTC, datetime, timedelta
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

import requests

from streamer.league.freshness import MAX_AGE, instant
from streamer.roster.injury_alerts import PROFILES, SITE, clock

REPO = "devz0r/Streamers"
API = "https://api.github.com/repos/" + REPO
WINDOW = timedelta(minutes=15)


def fetch(url):
    response = requests.get(url, timeout=12, allow_redirects=False)
    if response.status_code != 200:
        raise ValueError("Feed unavailable")
    return response.json()


def revision():
    sha = fetch(API + "/git/ref/heads/main")["object"]["sha"]
    if not re.fullmatch("[0-9a-f]{40}", sha):
        raise ValueError("Invalid revision")
    return sha


def load(sha, profile):
    base = f"https://raw.githubusercontent.com/{REPO}/{sha}/results/{profile}/"
    advice = fetch(base + "advice_status.json")
    return advice, fetch(base + "injury_notifications.json") if advice.get("enabled") is True else {}


def plan(profile, advice, items, now):
    """Return due events and whether a new league sync is useful."""
    synced = instant(advice.get("roster_sync"))
    if advice.get("enabled") is not True or not synced or not timedelta(0) <= now-synced < MAX_AGE:
        return [], False
    due, refresh = [], False
    for key, row in items.items():
        end, at, check = map(instant, (row.get("lock"), row.get("at"), row.get("check")))
        if not end or not at or not at <= now < end or end-synced > timedelta(days=8):
            continue
        remaining = (end-now).total_seconds()/60
        # Allow time for the ranking job. Never pull again on every timer tick.
        if 15 <= remaining <= 90 and now-synced >= WINDOW:
            refresh = True
        if remaining <= 10:
            phase = "10 minutes or less"
        elif remaining <= 30:
            phase = "30 minutes or less"
        elif check and now >= check:
            phase = "Check inactives"
        else:
            phase = "Lineup update"
        # Ignore the feed's final-hour flag. It must not duplicate a push.
        fingerprint = [profile, advice["season"], advice["week"], key, row["title"],
                       row["body"], row["lock"], row.get("check"), phase]
        uid = hashlib.sha256(json.dumps(fingerprint).encode()).hexdigest()
        message = f'{row["title"]}. {row["body"]} Lock {clock(end)}. Synced {clock(synced)}. Confirm in your league.'
        due.append((uid, end, phase, message, min(end, synced+MAX_AGE)))
    return sorted(due, key=lambda x: x[1]), refresh


def send(topic, profile, phase, message):
    # Keep the topic out of URLs, logs, command arguments and repository files.
    response = requests.post("https://ntfy.sh/", json={
        "topic": topic, "title": f"{profile.upper()} · {phase}", "message": message,
        "click": SITE + "#" + profile + "-lineup",
        "priority": 4 if phase != "Lineup update" or message.startswith("Out ·") else 3,
    }, allow_redirects=False, timeout=10)
    if response.status_code != 200 or not response.json().get("id"):
        raise ValueError("Push not acknowledged")


def dispatch():
    def gh(*args):
        return subprocess.run(["gh", "api", *args], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                              timeout=20, text=True, check=True).stdout
    workflow = f"repos/{REPO}/actions/workflows/weekly.yml/"
    runs = json.loads(gh(workflow + "runs?branch=main&per_page=10"))["workflow_runs"]
    if any(r["status"] != "completed" for r in runs):
        return False
    gh(workflow + "dispatches", "-X", "POST", "-f", "ref=main", "-f", "inputs[job]=refresh")
    return True


def save(path, state):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, sort_keys=True))
    tmp.replace(path)


def poll(profiles, path, topic=None, refresh=False, now=lambda: datetime.now(UTC)):
    state = json.loads(path.read_text()) if path.exists() else {}
    state = {k: v for k, v in state.items() if instant(v) and instant(v) > now()}
    sha = revision()
    failed = wanted = False
    for profile in profiles:
        try:
            advice, items = load(sha, profile)
            events, sync = plan(profile, advice, items, now())
            wanted |= sync
            pending = [e for e in events if e[0] not in state]
            print(profile, "active decisions", len(events), "due", len(pending), "refresh due", sync)
            if not topic:
                continue
            for uid, end, phase, message, expires in pending:
                if now() >= expires:
                    continue
                send(topic, profile, phase, message)
                state[uid] = end.isoformat()
                save(path, state)
        except Exception as exc:
            print(profile, "monitor error", type(exc).__name__, file=sys.stderr)
            failed = True
    if wanted and refresh and topic and "cooldown" not in state and dispatch():
        state["cooldown"] = (now()+WINDOW).isoformat()
        save(path, state)
        print("Requested one league refresh")
    return int(failed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=PROFILES, action="append")
    parser.add_argument("--send", action="store_true", help="Deliver using STREAMER_NTFY_TOPIC")
    parser.add_argument("--refresh", action="store_true", help="Allow extra game-day workflow runs")
    args = parser.parse_args()
    topic = os.getenv("STREAMER_NTFY_TOPIC", "") if args.send else None
    if args.send and not re.fullmatch(r"[a-zA-Z0-9_-]{32,64}", topic):
        parser.error("Set a random 32–64 character STREAMER_NTFY_TOPIC locally")
    if args.refresh and not args.send:
        parser.error("--refresh requires --send")
    root = Path.home() / ".local/state/streamer"
    if not args.send:
        return poll(list(dict.fromkeys(args.profile or PROFILES)), root / "push.json")
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    with (root / "push.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return poll(list(dict.fromkeys(args.profile or PROFILES)), root / "push.json", topic, args.refresh)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        print("Monitor unavailable", type(exc).__name__, file=sys.stderr)
        sys.exit(1)

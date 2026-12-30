from datetime import UTC, datetime, timedelta
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

LOCK = datetime(2026, 12, 20, 18, tzinfo=UTC)


def before(minutes):
    return LOCK - timedelta(minutes=minutes)


@pytest.fixture
def monitor(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    import injury_push as push
    monkeypatch.setattr(push, "revision", lambda: "a"*40)
    return push


@pytest.fixture
def feed():
    advice = dict(enabled=True, roster_sync=before(120), season=2026, week=16)
    row = dict(title="Watch", body="Check backup", lock=LOCK.isoformat(),
               at=before(119), check=before(90).isoformat())
    return advice, {"id": row}


@pytest.mark.parametrize("minutes,label,refresh", [
    (91, "Lineup update", False), (90, "Check inactives", True),
    (30, "30 minutes or less", True), (15, "30 minutes or less", True),
    (10, "10 minutes or less", False), (0, None, False)])
def test_due(monitor, feed, minutes, label, refresh):
    events, sync = monitor.plan("espn", *feed, before(minutes))
    assert sync is refresh
    assert [e[2] for e in events] == ([label] if label else [])


@pytest.mark.parametrize("override", [dict(enabled=False), dict(roster_sync=before(60 + 24 * 60)),
                                      dict(roster_sync=LOCK), dict(roster_sync="bad")])
def test_suppress(monitor, feed, override):
    feed[0].update(override)
    assert monitor.plan("espn", *feed, before(60)) == ([], False)


def test_retry_and_cooldown(monitor, feed, monkeypatch, tmp_path, capsys):
    calls, refreshes = [], []
    path = tmp_path / "state"
    monkeypatch.setattr(monitor, "load", lambda sha, profile: feed)
    monkeypatch.setattr(monitor, "dispatch", lambda: refreshes.append(True) or True)

    def post(url, json, allow_redirects, timeout):
        calls.append((url, json["title"], allow_redirects, json["priority"]))
        return SimpleNamespace(status_code=200, json=lambda: {} if len(calls)==1 else {"id":"ok"})

    monkeypatch.setattr(monitor.requests, "post", post)

    def run(minutes=65, topic="private"):
        return monitor.poll(["espn", "yahoo"], path, topic, True, lambda: before(minutes))

    assert run(topic=None) == 0
    assert not calls and not path.exists() and not refreshes
    assert run() == 1
    assert run() == 0
    feed[1]["id"].update(urgent=True, at=before(60))
    assert run(59) == 0
    assert calls == [("https://ntfy.sh/", p+" · Check inactives", False, 4)
                     for p in ("ESPN", "YAHOO", "ESPN")]
    assert len(refreshes) == 1
    feed[1]["id"].update(title="Out · replace")
    assert run(50) == 0
    assert len(calls) == 5 and len(refreshes) == 2
    assert "private" not in path.read_text() + "".join(capsys.readouterr())


@pytest.mark.parametrize("busy", [False, True])
def test_dispatch(monitor, monkeypatch, busy):
    commands = []

    def gh(cmd, **kwargs):
        commands.append(cmd)
        runs = [{"status": "queued" if busy else "completed"}]
        return SimpleNamespace(stdout=json.dumps({"workflow_runs": runs}))

    monkeypatch.setattr(monitor.subprocess, "run", gh)
    assert monitor.dispatch() is not busy
    assert len(commands) == (1 if busy else 2)
    if not busy:
        assert commands[-1][-3:] == ["ref=main", "-f", "inputs[job]=refresh"]

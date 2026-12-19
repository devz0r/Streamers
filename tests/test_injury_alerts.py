"""Opt-in injury notifications using fixed game and refresh clocks."""
from dataclasses import replace
from datetime import timedelta
from xml.etree import ElementTree as xml

import pytest

from streamer.roster import injury_alerts as alerts
from test_injury_actions import fixture, optimize, EARLY, KICK


def notices():
    snap, q, b, e = fixture()
    snap.my_team.team_id = "1"
    return snap, q, b, e, list(alerts.notices(snap, optimize(snap)))


@pytest.mark.parametrize("profile", alerts.PROFILES)
def test_watch_update_expiry_and_pause(tmp_cfg, tmp_path, profile):
    cfg = tmp_cfg.for_profile(profile)
    snap, q, b, e, items = notices()
    prefix = tmp_path / ("injuries-" + profile)

    def build(now, rows):
        alerts.publish(cfg, tmp_path, 2026, 7, rows, now)
        root = xml.parse(prefix.with_suffix(".xml"))
        return {item.findtext("title"): item.findtext("guid") for item in root.findall(".//item")}

    initial = build(EARLY, items)
    assert len(initial) == 2
    assert any("Earlier backup" in text and "11:30 AM ET" in text for text in initial)
    q.play_probability = .78
    assert build(EARLY + timedelta(minutes=5), list(alerts.notices(snap, optimize(snap)))) == initial
    changed = [replace(item, body="New backup") if item.kind == "decision" else item for item in items]
    assert len(set(build(EARLY + timedelta(minutes=6), changed).values()) & set(initial.values())) == 1
    soon = build(KICK - timedelta(minutes=60), items)
    assert len(soon) == 1 and "Lock approaching" in next(iter(soon))
    assert build(KICK - timedelta(minutes=30), items) == soon
    assert not build(KICK, items)
    assert not build(KICK, None)
    assert "paused" in prefix.with_suffix(".xml").read_text()
    assert "VEVENT" not in prefix.with_suffix(".ics").read_text()


def test_out_replaces_watch_and_bye_suppresses():
    snap, q, b, e, items = notices()
    e.locked = True
    q.status = "OUT"
    q.projection = 0.
    change, = alerts.notices(snap, optimize(snap))
    assert "Out" in change.title and b.name in change.body and change.lock == KICK
    snap._playoff_byes = {"1"}
    assert not list(alerts.notices(snap, optimize(snap)))


def test_calendar_folding_injection_and_stable_identity():
    item = alerts.Notice("id", "decision", "Watch · " + "é"*60 + ",;\r\nBEGIN:VEVENT",
                         "Check", KICK, KICK-timedelta(minutes=90))
    state = alerts.update("espn", 2026, 7, [item], {}, EARLY)
    result = alerts.calendar("espn", state, EARLY)
    assert max(map(len, result.split(b"\r\n"))) <= 75
    text = result.decode().replace("\r\n ", "")
    assert text.count("\r\nBEGIN:VEVENT\r\n") == 2
    assert "DTSTART:20261018T170000Z" in text and "TRIGGER:-PT30M" in text
    assert "DTSTART:20261018T153000Z" in text and "TRIGGER:PT0S" in text
    assert state == alerts.update("espn", 2026, 7, [item], state, EARLY+timedelta(minutes=1))
    assert set(state).isdisjoint(alerts.update("yahoo", 2026, 7, [item], {}, EARLY))
    assert set(state).isdisjoint(alerts.update("espn", 2026, 8, [item], {}, EARLY))

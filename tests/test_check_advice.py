"""scripts/check_advice.py: recommendations that contradict each other."""

import importlib.util
from pathlib import Path

import pandas as pd

_spec = importlib.util.spec_from_file_location(
    "check_advice", Path(__file__).resolve().parents[1] / "scripts" / "check_advice.py")
ca = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ca)


def _row(hour: int, kind: str, add: str, drop: str | None, week: int = 16, team: str = "5",
         pos: str = "RB") -> dict:
    return {"season": 2026, "week": week, "team_id": team, "team": "Mine", "mine": True, "objective": "title",
            "logged_at": f"2026-12-26T{hour:02d}:00:00+00:00", "kind": kind, "add_id": add, "add_name": add, "add_pos": pos,
            "drop_id": drop, "drop_name": drop, "gain": 0.01}


def _kinds(*rows: dict) -> list[tuple[str, str]]:
    return [(h["kind"], h["player"]) for h in ca.contradictions(pd.DataFrame(rows))]


def test_a_move_dropping_a_player_just_flagged_is_a_reversal():
    rows = [_row(12, "pickup", "Receiver", "Back"), _row(17, "pickup", "Receiver", "Back"),
            _row(21, "move", "Other back", "Receiver")]
    hits = ca.contradictions(pd.DataFrame(rows))
    assert [(h["kind"], h["player"], h["times"]) for h in hits] == [("reversal", "Receiver", 1)]
    assert "17" not in hits[0]["later"] and hits[0]["earlier"] == "pickup: add Receiver and drop Back (+1.0 P(win))"


def test_dropping_a_player_the_same_refresh_starts_is_flagged():
    assert _kinds(_row(12, "lineup", "Starter", "Bench"), _row(12, "move", "New", "Starter")) == [
        ("same page", "Starter")]


def test_what_is_not_a_contradiction():
    # Two moves sharing a drop are alternatives; benching a pickup keeps him; another week or team is another question.
    assert _kinds(_row(12, "move", "A", "X"), _row(12, "move", "B", "X")) == []
    assert _kinds(_row(12, "pickup", "A", "X"), _row(15, "lineup", "B", "A")) == []
    assert _kinds(_row(12, "pickup", "A", "X"), _row(15, "move", "B", "A", week=17)) == []
    assert _kinds(_row(12, "pickup", "A", "X"), _row(15, "move", "B", "A", team="6")) == []
    assert _kinds(_row(12, "lineup", "Bears", "Jets"), _row(12, "stream", "Bills", "Bears")) == []
    assert _kinds(_row(12, "lineup", "Starter", "X"), _row(12, "pickup", "Better", "Starter")) == []
    assert _kinds(_row(12, "move", "A", None), _row(15, "move", "B", None)) == []
    assert ca.contradictions(pd.DataFrame()) == []


def test_repeats_of_one_contradiction_are_counted_once():
    rows = [_row(12, "stream", "Bears", "Jets"), _row(14, "move", "Bills", "Bears"), _row(16, "move", "Lions", "Bears")]
    hits = ca.contradictions(pd.DataFrame(rows))
    assert len(hits) == 1 and hits[0]["times"] == 2


def test_moves_that_miss_the_streaming_tables_first_kicker_are_two_answers():
    table = _row(12, "stream", "Best", None, pos="K")
    assert _kinds(table, _row(12, "move", "Other", "X", pos="K")) == [("two answers", "Best")]
    assert _kinds(table, _row(12, "move", "Other", "X", pos="K"), _row(12, "move", "Best", "X", pos="K")) == []
    assert _kinds(table, _row(12, "move", "Defence", "X", pos="DST")) == []

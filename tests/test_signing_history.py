import pandas as pd
import pytest

from scripts import build_signing_history as history


def test_contract_requires_an_unambiguous_in_window_deal_for_this_franchise():
    start, end = pd.to_datetime(["2022-10-01", "2022-10-08"])
    row = dict(gsis_id="id", year_signed=2022, date_signed="2022-10-04", team="OAK", apy_cap_pct=.006499)

    def match(*rows):
        return history.contract(pd.DataFrame(rows), "id", "LV", 2022, start, end)["minimum"]

    assert match(row)
    assert not match(dict(row, apy_cap_pct=.0065))
    assert match(row, row) is None
    for change in (dict(team="KC"), dict(year_signed=2021), dict(date_signed="2022-03-01"),
                   dict(apy_cap_pct=None), dict(date_signed=None), dict(gsis_id="other")):
        assert match(dict(row, **change)) is None


def test_offline_rebuild_and_csv_round_trip(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(history, "scheduled_count", lambda y: 6)
    schedule, rosters, stats, snaps = [], [], [], []
    for year in range(2020, 2024):
        for week in range(1, 7):
            key = dict(season=year, week=week)
            done = year < 2023 or week < 6
            score = 7 if done else None
            teams = ("OAK", "KC" if week != 4 else "SEA")
            schedule.append(dict(**key, game_type="REG", home_team=teams[0], away_team=teams[1],
                                 home_score=score, away_score=score, gameday=f"{year}-10-0{week}"))
            for team in teams:
                base = dict(**key, team=team)
                rosters.append(dict(**base, game_type="REG", position="RB", gsis_id="mate"+team,
                                    pfr_id="mate"+team, status="ACT"))
                if done:
                    stats.append(dict(**base, season_type="REG", player_id="mate"+team, fantasy_points_ppr=1))
                    snaps.append(dict(**base, game_type="REG", position="RB", pfr_player_id="mate"+team,
                                      offense_snaps=3, offense_pct=.5))
            for gid in ("vet", "same", "sus"):
                if year == 2022 and week <= 5:
                    status, team = "ACT", "OAK"
                    if week < 4:
                        stats.append(dict(**key, team=team, season_type="REG", player_id=gid, fantasy_points_ppr=0))
                    if week == 4:
                        snaps.append(dict(**key, team=team, game_type="REG", position="RB", pfr_player_id=gid,
                                          offense_snaps=1, offense_pct=.2))
                elif year == 2023 and week >= 2:
                    status = ("SUS" if gid != "vet" else "CUT") if week == 2 else "DEV" if week == 3 else "ACT"
                    team = "LV" if gid == "same" else "KC"
                    if week == 4:
                        snaps.append(dict(**key, team="SEA", game_type="REG", position="RB", pfr_player_id=gid,
                                          offense_snaps=1, offense_pct=.2))
                    if week == 5:
                        stats.append(dict(**key, team="KC", season_type="REG", player_id=gid, fantasy_points_ppr=6))
                else:
                    continue
                rosters.append(dict(**key, game_type="REG", team=team, position="RB", gsis_id=gid, pfr_id=gid,
                                    full_name=gid, birth_date=None, status=status, status_description_abbr="x"))
    inputs = dict(rosters_weekly=rosters, snap_counts=snaps, player_stats=stats)
    monkeypatch.setattr(history, "_load", lambda name, year=None:
                        pd.DataFrame([r for r in inputs[name] if r["season"] == year]) if year else
                        pd.DataFrame(schedule if name == "schedules" else []))
    history.build(2023, 2023).to_csv("only.csv", index=False)
    out = pd.read_csv("only.csv")
    history.verify(out)
    assert "'same_team': 1, 'SUS': 1" in capsys.readouterr().out
    assert len(out) == 1
    r = out.iloc[0]
    assert (r.left_team, r.left_as, r.landed_as, r.promotion_week) == ("LV", "CUT/x", "DEV", 4)
    assert r.qualifying == '[[4,"SEA",0.0],[5,"KC",6.0]]'
    assert (r.team_weeks, r.completed) == ("[3,5,6]", "[true,true,false]")
    assert r.debut_wait == 1 and r.ppg == r.ptg == 3 and pd.isna(r.ratio)
    assert history.outcomes([6], [False], [], False)["played"] is None
    out.loc[0, "games"] = 1
    with pytest.raises(ValueError, match="games"):
        history.verify(out)
    snaps.clear()
    with pytest.raises(ValueError, match="missing snaps"):
        history.appearances(None, pd.DataFrame(stats), pd.DataFrame(columns=["season", "week", "team"]),
                            {(2022, 1, "KC")})


def test_fold_never_learns_from_held_year_or_partial_outcomes(tmp_path, monkeypatch):
    from pathlib import Path

    from scripts.validate_signings import Fold, checkpoints, score

    data = pd.read_csv(Path(__file__).parents[1] / "data/signing_history.csv")
    monkeypatch.chdir(tmp_path)
    data.to_csv("history.csv", index=False)
    rows = list(pd.read_csv("history.csv").itertuples())
    history.verify(pd.read_csv("history.csv"))
    held = next(r for r in rows if r.season == 2020)
    past = [r for r in rows if r.season not in (2020, 2026)]
    first = Fold(rows, 2020).predict(held, 0)
    second = Fold(past, 2020).predict(held, 0)
    for label in first:
        assert first[label].play == second[label].play
        assert first[label].level == second[label].level
        assert first[label].wait.tolist() == second[label].wait.tolist()
        assert first[label].wait.sum() == pytest.approx(1)
    assert first["contract"] is first["landing"]
    assert not checkpoints(held._replace(complete=False, played=None))
    result = score(rows)
    assert set(result.year) == set(range(2016, 2026))
    assert len(result[result.k == 0].signing.unique()) == len(data[data.season < 2026])

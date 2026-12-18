"""FantasyPros consensus: parsing, matching, second opinions, and grading."""

from __future__ import annotations

import numpy as np
import pandas as pd

from streamer.data import fantasypros as fp
from streamer.league.model import LeagueSnapshot, PlayerRow, TeamRow
from streamer.roster import consensus, perception, scorecard

ROS = {"players": [
    {"player_name": "Josh Starter", "player_team_id": "ARI", "player_position_id": "QB", "rank_ecr": 10, "pos_rank": "QB1"},
    {"player_name": "Jacoby Backup", "player_team_id": "ARI", "player_position_id": "QB", "rank_ecr": 90, "pos_rank": "QB27"},
    {"player_name": "Drake Maybe", "player_team_id": "NE", "player_position_id": "QB", "rank_ecr": 50, "pos_rank": "QB11"},
]}
PROJ = {"players": [{"name": "Jacoby Backup", "team_id": "ARI", "position_id": "QB", "stats": {"points_ppr": 15.8}}]}


def _fake_get(path, params, cfg, timeout=20.0):
    if "projections" in path:
        return PROJ if params["position"] == "QB" else {"players": []}
    return ROS if params["position"] == "QB" else {"players": []}


def _qb(pid, name, team, ros):
    return PlayerRow(player_id=pid, name=name, position="QB", team=team, ros_value=ros, projection=ros,
                     nfl_id=f"n-{pid}")


def _snap():
    mine = TeamRow(team_id="1", name="Mine", is_mine=True, roster=[_qb("m", "Drake Maybe", "NE", 16.4)])
    other = TeamRow(team_id="2", name="Other", roster=[_qb("s", "Josh Starter", "ARI", 24.0)])
    return LeagueSnapshot(platform="espn", profile="espn", league_id="1", league_name="L", season=2026,
                          week=4, slots={"QB": 1}, bench_size=1, teams=[mine, other],
                          free_agents=[_qb("b", "Jacoby Backup", "ARI", 17.0)], matchup=None, synced_at="")


def test_rankings_and_projections_parse_the_documented_fields(monkeypatch, cfg):
    monkeypatch.setattr(fp, "_get", _fake_get)
    r = fp.rankings(cfg, 2026, 4, "ros")
    assert list(r.pos_rank) == [1, 27, 11] and r.team.tolist() == ["ARI", "ARI", "NE"]
    p = fp.projections(cfg, 2026, 4)
    assert p.points.tolist() == [15.8]


def test_consensus_attaches_by_name_and_team_and_flags_a_big_gap(monkeypatch, cfg):
    monkeypatch.setattr(fp, "_get", _fake_get)
    monkeypatch.setenv("FANTASYPROS_API_KEY", "test")
    snap = _snap()
    assert consensus.attach(snap, cfg) == 3
    b = snap.free_agents[0]
    assert b.ecr_ros_pos_rank == 27 and b.fp_projection == 15.8
    ours = consensus.our_ranks(snap)
    # We have the backup above Maye: on the consensus's own scale he is our #11, not #27.
    assert ours["b"] == 11 and ours["m"] == 27
    assert "lower" in consensus.note(b, ours, cfg) and "QB27" not in consensus.note(b, ours, cfg)


def test_the_market_view_moves_toward_the_consensus(monkeypatch, cfg):
    monkeypatch.setattr(fp, "_get", _fake_get)
    monkeypatch.setenv("FANTASYPROS_API_KEY", "test")
    snap = _snap()
    consensus.attach(snap, cfg)
    base = perception.perceive(snap.all_players(), {}, 2026)
    blended = perception.with_consensus(base, snap, {"consensus_weight": 0.5})
    # The consensus has the backup last of the three: the market sees him lower than before.
    assert blended["b"].value < base["b"].value
    assert blended["s"].value == base["s"].value            # the consensus agrees on the top


def test_start_sit_accuracy_counts_only_same_position_pairs():
    pred = np.array([10.0, 5.0, 8.0, 1.0])
    actual = np.array([12.0, 3.0, 2.0, 9.0])
    pos = np.array(["WR", "WR", "RB", "RB"])
    right, total = scorecard.pair_accuracy(pred, actual, pos)
    assert (right, total) == (1, 2)                          # WR pair right, RB pair wrong


def test_the_scorecard_grades_each_source_beside_ours(forecast_cfg, tmp_path, monkeypatch):
    cfg = forecast_cfg
    monkeypatch.setattr(type(cfg), "results_dir", property(lambda self: tmp_path))
    rng = np.random.default_rng(0)
    n = 60
    actual = rng.normal(12, 5, n)
    log = pd.DataFrame({
        "season": 2026, "week": 3, "player_id": [str(i) for i in range(n)], "nfl_id": [f"n{i}" for i in range(n)],
        "position": ["WR", "RB"] * (n // 2), "blended_projection": actual + rng.normal(0, 3, n),
        "model_projection": actual + rng.normal(0, 4, n), "platform_projection": actual + rng.normal(0, 3.5, n),
        "vegas_points": np.nan, "logged_at": "2026-09-27T16:00:00Z"})
    log.assign(team="KC").to_parquet(tmp_path / "skill_log.parquet")
    history = pd.DataFrame({"player_id": log.nfl_id, "season": 2026, "week": 3, "fantasy_points_ppr": actual})
    card = scorecard.build(cfg, history, "ESPN")
    names = [g.source for g in card.grades]
    assert names[:3] == ["Our final number", "Our model alone", "ESPN's projection"]
    final = card.grades[0]
    assert final.players >= n - 3 and 0.5 < final.pairs <= 1 and final.miss == final.ours_miss
    assert card.per_week and card.per_week[0]["week"] == 3


def _wr(pid, ros, rank, status=""):
    return PlayerRow(player_id=pid, name=pid, position="WR", team="KC", ros_value=ros, projection=ros,
                     nfl_id=f"n-{pid}", ecr_ros_pos_rank=rank, status=status)


def test_season_values_move_toward_the_consensus_order_on_our_scale():
    a, b, c = _wr("a", 15.0, 3), _wr("b", 10.0, 1), _wr("c", 8.0, 2)
    hurt = _wr("d", 12.0, 4, status="OUT")
    mine = TeamRow(team_id="1", name="Mine", is_mine=True, roster=[a, b, hurt])
    snap = LeagueSnapshot(platform="espn", profile="espn", league_id="1", league_name="L", season=2026,
                          week=4, slots={"WR": 1}, bench_size=1, teams=[mine], free_agents=[c],
                          matchup=None, synced_at="")
    assert consensus.blend_season(snap, 0.3) == 3
    # The consensus's order on our values (15, 10, 8): b is its #1, so 30% of the way to 15.
    assert (b.ros_value, c.ros_value, a.ros_value) == (11.5, 8.6, 12.9)
    assert hurt.ros_value == 12.0              # his rank also prices the games he misses: left alone
    assert "raised from 10.0 to 11.5" in b.signals[-1] and "FantasyPros" in b.signals[-1]
    assert consensus.blend_season(snap, 0.0) == 0 and b.ros_value == 11.5


def _season_log(tmp_cfg, n, consensus_knows):
    rng = np.random.default_rng(1)
    talent = rng.uniform(5, 20, n)
    ours = np.maximum(talent + rng.normal(0, 4, n), 0.5)
    order = talent + rng.normal(0, 1, n) if consensus_knows else rng.normal(0, 1, n)
    ranks = (-order).argsort().argsort() + 1
    ids = [f"n{i}" for i in range(n)]
    pd.DataFrame({"season": 2026, "week": 3, "nfl_id": ids, "position": "WR", "fp_projection": np.nan,
                  "ecr_week_pos_rank": np.nan, "ecr_ros_pos_rank": ranks, "our_ros": ours, "clean": True,
                  "logged_at": "2026-09-27T16:00:00Z"}).to_parquet(fp.log_path(tmp_cfg))
    return pd.DataFrame({"player_id": ids, "season": 2026, "week": 3,
                         "fantasy_points_ppr": talent + rng.normal(0, 6, n)})


def test_the_consensus_earns_its_share_of_season_values(forecast_cfg):
    tmp_cfg = forecast_cfg
    prior = float(fp.conf(tmp_cfg)["season_weight_prior"])
    assert consensus.season_weight(tmp_cfg, pd.DataFrame()) == (prior, 0)           # no log yet
    history = _season_log(tmp_cfg, 100, consensus_knows=True)
    assert consensus.season_weight(tmp_cfg, history) == (prior, 100)                 # too few games
    history = _season_log(tmp_cfg, 400, consensus_knows=True)
    right, n = consensus.season_weight(tmp_cfg, history)
    history = _season_log(tmp_cfg, 400, consensus_knows=False)
    wrong, _ = consensus.season_weight(tmp_cfg, history)
    assert n == 400 and right > prior > wrong


def _ranked_wrs(n=20):
    return [_wr(f"w{i}", 20.0 - 0.8 * i, i + 1) for i in range(n)]


def _ir_snapshot(ranked_ir: bool):
    wrs = _ranked_wrs()
    back = _wr("back", 16.0, 4 if ranked_ir else None, status="INJURY_RESERVE")    # back in a month: ranked
    back2 = _wr("back2", 15.5, 6 if ranked_ir else None, status="INJURY_RESERVE")
    done = _wr("done", 17.0, None, status="INJURY_RESERVE")                        # torn ACL: unranked
    deep = _wr("deep", 5.0, None, status="INJURY_RESERVE")                         # too deep to judge
    mine = TeamRow(team_id="1", name="Mine", is_mine=True, roster=wrs[:5] + [back, back2, done, deep])
    return LeagueSnapshot(platform="espn", profile="espn", league_id="1", league_name="L", season=2026,
                          week=4, slots={"WR": 2}, bench_size=6, teams=[mine], free_agents=wrs[5:],
                          matchup=None, synced_at=""), back, done, deep


def test_an_injured_player_the_consensus_stopped_ranking_is_out_for_the_season():
    snap, back, done, deep = _ir_snapshot(ranked_ir=True)
    assert consensus.season_over(snap) == 1
    assert done.ros_value == 0.0 and "out for the season" in done.signals[-1]
    assert back.ros_value == 16.0 and deep.ros_value == 5.0


def test_a_feed_that_ranks_no_injured_player_marks_nobody():
    snap, back, done, _deep = _ir_snapshot(ranked_ir=False)
    two = _wr("two", 18.0, None, status="INJURY_RESERVE")
    snap.teams[0].roster.append(two)
    assert consensus.season_over(snap) == 0 and done.ros_value == 17.0


def test_the_scorecard_also_counts_projected_players_who_did_not_play_and_the_likely_starters(forecast_cfg, tmp_path, monkeypatch):
    cfg = forecast_cfg
    monkeypatch.setattr(type(cfg), "results_dir", property(lambda self: tmp_path))
    rng = np.random.default_rng(0)
    n = 80
    actual = rng.uniform(4, 25, n)
    log = pd.DataFrame({
        "season": 2026, "week": 3, "player_id": [str(i) for i in range(n)], "nfl_id": [f"n{i}" for i in range(n)],
        "position": "WR", "blended_projection": np.concatenate([actual[:70] + rng.uniform(0.5, 2.0, 70),
                                                              rng.uniform(4, 9, 10)]),
        "model_projection": actual, "platform_projection": actual, "vegas_points": np.nan,
        "logged_at": "2026-09-27T16:00:00Z"})
    log.assign(team="KC").to_parquet(tmp_path / "skill_log.parquet")
    # The last ten have no box score in week 3; week 4 exists, so week 3 is over.
    box = pd.DataFrame({"player_id": log.nfl_id[:70], "season": 2026, "week": 3, "fantasy_points_ppr": actual[:70]})
    later = pd.DataFrame({"player_id": ["n0"], "season": 2026, "week": 4, "fantasy_points_ppr": [5.0]})
    card = scorecard.build(cfg, pd.concat([box, later]), "ESPN")
    by = {s: next(g for g in card.grades if g.scope == s and g.source == "Our final number")
          for s in ("played", "all", "starters")}
    assert by["played"].players == 70 and by["all"].players == 80 and card.inactive == 10
    assert by["all"].miss > by["played"].miss               # a projection for a non-player is a miss
    assert by["starters"].players == 30                      # the top 30 WRs by our number
    # A week still being played (no later week in the history) never counts anyone as inactive.
    card = scorecard.build(cfg, box, "ESPN")
    assert card.inactive == 0


def test_each_league_keeps_its_own_consensus_log(tmp_cfg):
    from streamer.config import get_config

    espn, yahoo = get_config().for_profile("espn"), get_config().for_profile("yahoo")
    assert fp.log_path(espn) != fp.log_path(yahoo)
    assert fp.log_path(espn).name == "log_espn.parquet" and fp.log_path(yahoo).name == "log_yahoo.parquet"


def test_a_league_log_starts_from_the_shared_one_and_drops_it_after_two_weeks_of_its_own(forecast_cfg):
    tmp_cfg = forecast_cfg
    import pandas as pd

    from streamer.league.model import PlayerRow

    legacy = fp.cache_dir(tmp_cfg) / "log.parquet"
    pd.DataFrame({"season": [2026], "week": [9], "nfl_id": ["x"], "position": ["WR"], "fp_projection": [10.0],
                  "ecr_week_pos_rank": [5], "ecr_ros_pos_rank": [5], "our_ros": [11.0], "clean": [True],
                  "logged_at": ["2026-11-01T00:00:00Z"]}).to_parquet(legacy)
    path = fp.log_path(tmp_cfg)
    assert path.name != "log.parquet" and pd.read_parquet(path)["legacy"].all()

    def snap(week):
        p = PlayerRow(player_id="1", name="A", position="WR", team="KC", projection=9.0, ros_value=10.0)
        p.nfl_id, p.fp_projection, p.ecr_week_pos_rank, p.ecr_ros_pos_rank = "y", 9.5, 4, 4
        return type("S", (), {"season": 2026, "week": week, "all_players": lambda self, p=p: [p]})()

    consensus.log_week(snap(12), tmp_cfg)
    assert pd.read_parquet(path)["legacy"].fillna(False).any()        # one week of its own: kept
    consensus.log_week(snap(13), tmp_cfg)
    assert "legacy" not in pd.read_parquet(path) and set(pd.read_parquet(path).week) == {12, 13}

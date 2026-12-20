"""Pinned public Sleeper research inputs. Retain only analytical fields in memory."""

from dataclasses import dataclass
import hashlib
from pathlib import Path
import os
import tempfile
import requests
import pandas as pd
import numpy as np

from streamer.roster.draft_opponents import POSITIONS
from streamer.roster.players import normalize_name

REV = "73e88a8687d39920ddffaec2bedd1f8dddab7a68"
BASE = f"https://raw.githubusercontent.com/joscho11/fantasy_draft_studies/{REV}/fantasy_qb_te_draft_timing_study/data/processed/"
FILES = {
    "draft_picks.csv": "47380f6e4394272c4b1793dea1c94b2e2a9775b49ade46fef5f6ca7daaf9a64a",
    "league_seasons.csv": "1d78c670e611c3b80e81e0c76d3e4a7927bde41b3d141820acb7483dd48685c8",
    "team_timing_panel.csv": "6fcffebac4d6aac1337341eb38cbaeeff25f1a4c0e7ad52871965ad243b76769",
}


def verify(path):
    with path.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != FILES[path.name]:
            raise ValueError("Unexpected source content")


def fetch(folder):
    if folder.resolve().is_relative_to(Path(__file__).resolve().parents[1]):
        raise ValueError("Choose a local directory outside Git")
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    for name in FILES:
        target = folder / name
        if target.exists():
            verify(target)
            continue
        with tempfile.TemporaryDirectory(dir=folder) as tmp:
            path = Path(tmp) / name
            with requests.get(BASE + name, stream=True, timeout=60) as resp, path.open("wb") as f:
                resp.raise_for_status()
                os.fchmod(f.fileno(), 0o600)
                for chunk in resp.iter_content(1024 * 1024):
                    f.write(chunk)
            verify(path)
            path.replace(target)


@dataclass
class Room:
    year: int
    points: float
    pass_td: float
    picks: np.ndarray
    names: list
    ids: list
    z: np.ndarray
    top: np.ndarray
    reference: bool

    @property
    def rounds(self):
        return len(self.picks) // 12


def exclusion(meta, b):
    if not meta.primary_sample:
        return "outside_source_primary"
    if (
        meta.team_count != 12
        or meta.qb_start_slots != 1
        or meta.superflex_slots != 0
        or meta.te_start_slots != 1
        or meta.te_premium != 0
        or meta.draft_rounds < 12
        or meta.keeper_pick_count
    ):
        return "format"
    if meta.reception_points != {"ppr": 1, "half_ppr": 0.5, "std": 0}.get(meta.scoring_type):
        return "scoring_mismatch"
    n = 12 * meta.draft_rounds
    i = np.arange(n)
    slots = np.where(i // 12 % 2 == 0, i % 12 + 1, 12 - i % 12)
    if (
        b is None
        or len(b) != n
        or b.isna().any().any()
        or b.is_keeper.any()
        or not b.season.eq(meta.season).all()
        or not b.league_id.eq(meta.league_id).all()
        or not np.array_equal(b.pick_no, i + 1)
        or not np.array_equal(b["round"], i // 12 + 1)
        or not np.array_equal(b.pick_in_round, i % 12 + 1)
        or not np.array_equal(b.draft_slot, slots)
        or b.sleeper_player_id.nunique() != n
    ):
        return "invalid_board"
    if not b.player_position.isin(POSITIONS).all():
        return "unsupported_position"
    if (
        b.roster_id.nunique() != 12
        or b[["draft_slot", "roster_id"]].drop_duplicates().shape[0] != 12
    ):
        return "seat_change"
    return None


def load(folder):
    for name in FILES:
        verify(folder / name)
    keys = ["draft_id", "league_id", "season"]
    meta = pd.read_csv(folder / "league_seasons.csv")
    picks = pd.read_csv(
        folder / "draft_picks.csv",
        usecols=keys
        + [
            "pick_no",
            "round",
            "pick_in_round",
            "draft_slot",
            "roster_id",
            "sleeper_player_id",
            "player_name",
            "player_position",
            "is_keeper",
        ],
        dtype={"sleeper_player_id": str},
    )
    outcome = pd.read_csv(
        folder / "team_timing_panel.csv",
        usecols=keys + ["draft_slot", "roster_id", "points_zscore", "top_6_points"],
    )
    if meta.draft_id.duplicated().any() or meta.duplicated(["league_id", "season"]).any():
        raise ValueError("Duplicate draft or league-season")
    picks["player_position"] = picks.player_position.replace({"DEF": "DST"})
    primary = set(meta.loc[meta.primary_sample, "draft_id"])
    boards = {
        k: g
        for k, g in picks[picks.draft_id.isin(primary)].sort_values("pick_no").groupby("draft_id")
    }
    results = {k: g for k, g in outcome.sort_values("draft_slot").groupby("draft_id")}
    rooms, log = [], []
    seen = set()
    for m in meta.sort_values(["season", "draft_id"]).itertuples():
        b = boards.get(m.draft_id)
        reason = exclusion(m, b)
        if not reason:
            a = results.get(m.draft_id)
            if (
                a is None
                or len(a) != 12
                or not a.season.eq(m.season).all()
                or not a.league_id.eq(m.league_id).all()
                or not np.array_equal(a.draft_slot, np.arange(1, 13))
                or not np.array_equal(a.roster_id, b.roster_id.iloc[:12])
                or not np.isfinite(a[["points_zscore", "top_6_points"]]).all().all()
            ):
                reason = "invalid_outcomes"
            elif (m.season, tuple(b.sleeper_player_id)) in seen:
                reason = "duplicate_board"
            else:
                seen.add((m.season, tuple(b.sleeper_player_id)))
                reference = int(hashlib.sha256(str(m.draft_id).encode()).hexdigest(), 16) % 3 == 0
                rooms.append(
                    Room(
                        m.season,
                        m.reception_points,
                        m.passing_td_points,
                        b.player_position.map(POSITIONS.index).to_numpy(),
                        b.player_name.map(normalize_name).tolist(),
                        b.sleeper_player_id.tolist(),
                        a.points_zscore.to_numpy(),
                        a.top_6_points.to_numpy(),
                        reference,
                    )
                )
        log.append((m.season, reason or "included"))
    return rooms, pd.DataFrame(log, columns=["season", "reason"]).value_counts().reset_index(
        name="rooms"
    ).sort_values(["season", "reason"])


if __name__ == "__main__":
    import sys

    folder = Path(sys.argv[1])
    fetch(folder)
    rooms, audit = load(folder)
    print(audit.groupby("reason").rooms.sum(), len(rooms), sum(len(r.picks) for r in rooms))

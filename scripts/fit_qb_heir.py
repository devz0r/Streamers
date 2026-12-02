"""Fit and grade what a backup quarterback scores while his starter is out.

    python scripts/fit_qb_heir.py

Every 2021-2025 absence of an established starter (four or more starts in the
team's last eight games, including the last one): the backup who played, his
points a game over up to four games of the absence, the starter's level, the
backup's own record (this and last season; the median backup's where he has
under two games) and the team's implied points from the game lines. Compares,
each season held out in turn: the season simulation's old rule (his level plus
0.6 of the gap to the starter) and fits on the starter's level, the implied
points and the backup's own record. Prints the held-out RMSE by season and
the fit on all seasons (futures.QB_HEIR). DECISIONS.md, "A backup quarterback
plays to his offence".
"""
import sys, logging, warnings
sys.path.insert(0, "src"); warnings.filterwarnings("ignore"); logging.disable(logging.WARNING)
import numpy as np, pandas as pd
from streamer.config import get_config
from streamer.roster.projections import load_history
cfg = get_config().for_profile("yahoo")
h = load_history(cfg); h = h[h.position == "QB"].copy()
seasons = sorted(s for s in h.season.unique() if s <= 2025)
sch = pd.read_parquet(cfg.raw_dir / "schedules.parquet"); sch = sch[(sch.game_type == "REG") & sch.season.isin(seasons)]
games, implied = {}, {}
for r in sch.itertuples():
    for team, sign in ((r.home_team, 1), (r.away_team, -1)):
        games.setdefault((r.season, team), []).append(r.week)
        if pd.notna(r.total_line) and pd.notna(r.spread_line):
            implied[(r.season, team, r.week)] = (r.total_line + sign * r.spread_line) / 2
pts = {(r.season, r.team, r.week, r.player_id): r.fantasy_points_ppr for r in h.itertuples()}
by_tw = {k: g for k, g in h.groupby(["season", "team", "week"])}
rows = []
for (season, team), wk in games.items():
    wk = sorted(wk)
    for i in range(4, len(wk)):
        prev = wk[max(0, i - 8):i]
        # The lead: most points among QBs over the team's previous games (2+ played, and the team's top QB in them).
        tally = {}
        for w in prev:
            g = by_tw.get((season, team, w))
            if g is None or g.empty:
                continue
            top = g.sort_values("fantasy_points_ppr", ascending=False).iloc[0]
            tally.setdefault(top.player_id, []).append((w, float(top.fantasy_points_ppr)))
        if not tally:
            continue
        lead = max(tally, key=lambda k: len(tally[k]))
        starts = tally[lead]
        if len(starts) < 4 or starts[-1][0] != wk[i - 1]:
            continue                                   # an established starter who started the last game
        g = by_tw.get((season, team, wk[i]))
        if g is None or g.empty or lead in set(g.player_id):
            continue
        heir = g.sort_values("fantasy_points_ppr", ascending=False).iloc[0].player_id
        # The absence: consecutive team games without the lead, up to 4, the heir's points when he played.
        during, imps = [], []
        for w in wk[i:i + 4]:
            gw = by_tw.get((season, team, w))
            if gw is None or lead in set(gw.player_id):
                break
            if heir in set(gw.player_id):
                during.append(float(pts[(season, team, w, heir)]))
                imps.append(implied.get((season, team, w), np.nan))
        if not during:
            continue
        L_all = np.mean([p for _, p in starts]); L_recent = np.mean([p for _, p in starts[-4:]])
        # The heir's own record as a starter (top QB for his team) before this, any team, this and last season.
        own = h[(h.player_id == heir) & (((h.season == season) & (h.week < wk[i])) | (h.season == season - 1))]
        rows.append(dict(season=season, team=team, week=wk[i], lead=lead, heir=heir, L=L_all, L4=L_recent,
                         y_first=during[0], y=np.mean(during), n=len(during), imp=np.nanmean(imps), imp_first=imps[0],
                         heir_prior=float(own.fantasy_points_ppr.mean()) if len(own) >= 2 else np.nan, heir_n=len(own)))
d = pd.DataFrame(rows).dropna(subset=["imp"])
pass
print("absences:", len(d), "seasons", d.season.min(), "-", d.season.max(), "| mean lead", round(d.L.mean(), 1), "backup during", round(d.y.mean(), 1), "implied", round(d.imp.mean(), 1))

d["B"] = d.heir_prior.fillna(float(d.heir_prior.median()))


def ols(X, y, w):
    W = np.sqrt(w)
    return np.linalg.lstsq(X * W[:, None], y * W, rcond=None)[0]


for s in sorted(d.season.unique()):
    tr, te = d[d.season != s], d[d.season == s]
    b = ols(np.column_stack([np.ones(len(tr)), tr.B, tr.imp]), tr.y.to_numpy(), tr.n.to_numpy())
    p = b[0] + b[1] * te.B + b[2] * te.imp
    old = te.B + 0.6 * (te.L - te.B)
    rm = lambda e: float(np.sqrt(np.average(e ** 2, weights=te.n)))  # noqa: E731
    print(f"held out {s}: n={len(te)}, old rule {rm(te.y - old):.2f}, own level + implied {rm(te.y - p):.2f}, coef {np.round(b, 3)}")
b = ols(np.column_stack([np.ones(len(d)), d.B, d.imp]), d.y.to_numpy(), d.n.to_numpy())
print("all seasons: points a game =", np.round(b, 3), "(constant, own level, implied points)")

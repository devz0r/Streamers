import sys, numpy as np, pandas as pd
d = pd.read_parquet(sys.argv[1])
P, W = "projection", "win chance"
print(f"leagues {len(d)}; weeks where the optimiser changed the lineup: {d.weeks_changed.sum()} of {len(d) * 14} "
      f"({d.weeks_changed.sum() / (len(d) * 14):.1%}); leagues with any change {(d.weeks_changed > 0).mean():.0%}")
for m, label in (("wins", "wins a season"), ("points", "points a season"), ("made", "playoff berth"), ("title", "title")):
    diff = d[f"{W}_{m}"] - d[f"{P}_{m}"]
    se = diff.std(ddof=1) / np.sqrt(len(diff))
    by = {s: round(float(g[f"{W}_{m}"].mean() - g[f"{P}_{m}"].mean()), 4) for s, g in d.groupby("season")}
    base = d[f"{P}_{m}"].mean()
    print(f"  {label:15} projection {base:8.3f}  win chance {d[f'{W}_{m}'].mean():8.3f}  "
          f"difference {diff.mean():+.4f} (se {se:.4f}, z {diff.mean() / se if se else 0:+.1f}); by season {by}; "
          f"better in {sum(v > 0 for v in by.values())} of 4")
ch = d[d.weeks_changed > 0]
if len(ch):
    dw = ch[f"{W}_wins"] - ch[f"{P}_wins"]
    print(f"  leagues where it changed something ({len(ch)}): wins {dw.mean():+.3f} (se {dw.std(ddof=1) / np.sqrt(len(dw)):.3f}), "
          f"per changed week {dw.sum() / ch.weeks_changed.sum():+.3f}")

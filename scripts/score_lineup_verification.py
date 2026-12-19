"""Offline verification and display diagnostics from anonymous lineup replays."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from score_lineup_choices import prepare


def keep(cost, edge, se):
    """Keep projection ties or a separately verified win advantage."""
    return (cost <= 1e-6) | (edge >= np.maximum(.005, 2*se))


def evaluate(panel):
    d = prepare(panel)
    c = d[d.changed]
    if (not np.isfinite(c[["edge", "se", "audit", "audit_se"]]).all().all()
            or (c[["se", "audit_se"]] < 0).any().any()):
        raise ValueError("Invalid paired estimates")
    d["retained"] = d.changed & keep(d.cost, d.edge, d.se)
    d["verified"] = d.choice.where(d.retained, d.base)
    d["verified_score"] = d.win_score.where(d.retained, d.ev_score)
    return d


def paired(g, difference):
    clusters = (difference - difference.mean()).groupby([g.year, g.week]).sum()
    n = len(clusters)
    se = np.sqrt((clusters**2).sum()*n/(n-1)) if n > 1 else np.nan
    return dict(net=difference.sum(), se=se, gained=(difference > 0).sum(), lost=(difference < 0).sum())


def describe(g):
    out = dict(n=len(g), changed=g.changed.sum(), kept=g.retained.sum(),
               points_wins=g.base.sum(), current_wins=g.choice.sum(), gate_wins=g.verified.sum())
    for name, credit, points in [("current", g.choice, g.win_score), ("points", g.base, g.ev_score)]:
        out.update({f"vs_{name}_{k}": v for k, v in paired(g, g.verified-credit).items()})
        out["points_vs_"+name] = (g.verified_score-points).sum()
    return out


def diagnostic(c):
    # Mirror the comparison table's independently rounded whole percentages.
    visible = c.win_prob.map(lambda p: int(f"{100*p:.0f}")) > c.ev_prob.map(lambda p: int(f"{100*p:.0f}"))
    uncertain = c.edge.abs() <= 2*c.se
    return dict(n=len(c), repeat=c.repeat.sum(), swaps=c.swaps.sum(),
                original=c.predicted.mean(), fresh=c.edge.mean(), audit=c.audit.mean(),
                original_mae=(c.predicted-c.audit).abs().mean(), fresh_mae=(c.edge-c.audit).abs().mean(),
                audit_nonpositive=(c.audit <= 0).sum(), audit_at_least_half_pp=(c.audit >= .005).sum(),
                spans_zero=uncertain.sum(), visible=visible.sum(), visible_uncertain=(visible & uncertain).sum(),
                mean_halfwidth=2*c.se.mean(),
                consistent=((c.edge-c.audit).abs() <= 2*np.hypot(c.se, c.audit_se)).sum())


def validate(data):
    expected = {(n, profile, y, draft, w, seat)
                for n, drafts in ((5000, 4), (20000, 2))
                for profile, seats in (("espn", 10), ("yahoo", 14))
                for y in range(2022, 2026) for draft in range(1501, 1501+drafts)
                for w in range(1, 15) for seat in range(seats)}
    keys = ["draws", "profile", "year", "draft", "week", "seat"]
    if (len(data) != len(expected) or set(data[keys].itertuples(index=False, name=None)) != expected
            or not data.short.isin([True, False]).all()):
        raise ValueError("Incomplete replay coverage")


def examples(data):
    lines = ["# How much does the lineup change help?", "",
             "These examples cover every replay decision where the two starter sets differed. "
             "The first two percentages reproduce the rounded comparison in the editor. "
             "The fresh estimate compares the same two lineups on 20,000 new simulations. "
             "Its range is plus or minus two standard errors in percentage points. "
             "It captures only random variation from the simulations. "
             "Actual matchup and projection uncertainty can be much larger.", "",
             "A positive edge favors the P(win) lineup. The independent audit uses another "
             "80,000 draws and plays no part in the decision.", ""]
    for (draws, profile), panel in data.groupby(["draws", "profile"], sort=False):
        d = evaluate(panel)
        lines.extend([f"## {profile.upper()} · {draws:,} draws per selection stage", "",
                      "| Season · week · draft · seat | Points lineup | P(win) lineup | Points given up | Fresh edge and range (pp) | Interpretation | Audit (pp) |",
                      "|---|---:|---:|---:|---:|---|---:|"])
        for r in d[d.changed].itertuples():
            low, high = 100*(r.edge-2*r.se), 100*(r.edge+2*r.se)
            label = "Too close to call" if low <= 0 <= high else (
                "Points lineup favored" if high < 0 else "P(win) lineup favored")
            lines.append(f"| {r.year} · {r.week} · {r.draft} · {r.seat} | {100*r.ev_prob:.0f}% | "
                         f"{100*r.win_prob:.0f}% | {r.cost:.2f} | {100*r.edge:+.2f} ({low:+.2f} to {high:+.2f}) "
                         f"| {label} | {100*r.audit:+.2f} |")
        lines.append("")
    return "\n".join(lines)


def score(data):
    validate(data)
    results, display = [], []
    for draws, panel in data.groupby("draws"):
        d = evaluate(panel)
        for profile, batch in d.groupby("profile"):
            for period, g in [("all", batch), *batch.groupby("year")]:
                keys = dict(draws=draws, profile=profile, season=period)
                for scope, group in [("main", g[g.complete]), ("zero", g)]:
                    for side, cases in [("all", group), ("favorite", group[group.ev_prob >= .5]),
                                        ("underdog", group[group.ev_prob < .5])]:
                        if len(cases):
                            results.append(dict(**keys, scope=scope, side=side, **describe(cases)))
                # Simulation diagnostics can include unresolved real scores.
                changes = g[g.changed]
                for label, sample in [("all", changes), ("ties", changes[changes.cost <= 1e-6]),
                                      ("sacrifice", changes[changes.cost > 1e-6]),
                                      ("blocked", changes[~changes.retained]),
                                      ("kept_cost", changes[changes.retained & (changes.cost > 1e-6)])]:
                    display.append(dict(**keys, group=label, **diagnostic(sample)))
    return pd.DataFrame(results), pd.DataFrame(display)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("panel", type=Path)
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    data = pd.read_csv(args.panel)
    scores, diagnostics = score(data)
    if args.save:
        args.save.mkdir(parents=True, exist_ok=True)
        (args.save / "verification_examples.md").write_text(examples(data), encoding="utf-8")
        scores.to_csv(args.save / "verification_scores.csv", index=False, float_format="%.9f")
        diagnostics.to_csv(args.save / "verification_uncertainty.csv", index=False, float_format="%.9f")
    print(scores.query("season == 'all' and side == 'all'").round(5).to_string(index=False))
    print(diagnostics.query("season == 'all' and group == 'all'").round(5).to_string(index=False))

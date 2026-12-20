# Draft evidence and research plan

## Preserve before rollover

The private files are reproducible from the full Git history through `5e64630f`.
A shallow checkout only sees its own history. From a trusted local checkout with
Python 3.11 and the project installed, run

```sh
.venv/bin/python scripts/archive_draft.py espn 2026 --teams 10 --rounds 16 --revisions
.venv/bin/python scripts/archive_draft.py yahoo 2026 --teams 14 --rounds 15 --revisions
```

These read tracked roster snapshots offline. Use `--history` instead of
`--revisions` for just the last saved snapshot per week. Files go to
`~/.streamer-drafts/`, mode 0600. Keep them private and backed up. Roster
membership can identify a league even without team names. Seats are local to
each file. Never join by seat across files. Unknown picks are null.

For actual picks, on a **private machine already configured for league sync**,
check the round counts against the draft recap and run

```sh
.venv/bin/python scripts/archive_draft.py espn 2026 --teams 10 --rounds 16 --board --revisions
.venv/bin/python scripts/archive_draft.py yahoo 2026 --teams 14 --rounds 15 --board --revisions
```

These round counts assume starters plus bench, excluding IR. For earlier years
use the correct season's league configuration and `--board` alone. No runner
secret export. Neither connector has been verified on the private boards yet.

* ESPN uses the same mDraftDetail view as espn-api, with leagueHistory before
  2018. It checks the returned season and completed draft. Check keepers,
  traded picks and bid semantics against the recap. Seat numbers follow each
  team's first appearance and do not imply original order.
* Yahoo attempts the season-specific draftresults page using the existing web
  session. Only tables with explicit overall numbers, player IDs and league
  team links qualify. Redirects, missing defensive IDs or different markup
  can block it. Keeper and bid data remain unknown. If unavailable, save the
  official by-round recap privately before rollover. After API approval compare
  with yahoo_fantasy_api League.draft_results() using the season's game key.
* Both paths require all overall picks, valid round boundaries, unique player
  IDs and expected team count. Do not substitute week-one rosters for missing
  picks or use a partially parsed board to label players undrafted.

## What to save next

1. Preserve actual league recaps, draft timestamps, keeper rules, original
   seats, traded picks, scoring, playoff rules and draft type. Export winning
   transactions and any available claim outcomes before the season changes.
   A roster change between snapshots cannot identify the transaction type,
   exact time, bid, unsuccessful bidders or intermediate moves.
2. Recover the old assistant's dated projections, platform ranks, draft logs
   and scoring assumptions from a sanitized copy. Review the code separately
   from restricted datasets. Keep secrets and raw licensed data out of Git.
   Compare the old engine as a frozen baseline.
3. For future drafts, record separate daily boards per platform and format
   from camp through kickoff, plus a final snapshot immediately before each
   real draft. Preserve provider IDs, source, retrieval time, as-of time,
   scoring, team count, pool depth, sample size and lineup slots. Keep original
   versions, including corrections. Reject post-pick information and ambiguous
   dates from training and evaluation.
4. Candidate historical sources include nflverse prior-season stats and NFL
   draft capital, timestamped depth charts, injury releases, preseason win
   totals and archived player props. No verified historical projection,
   platform default rank, injury or props panel was found in this checkout.
   Do not substitute closing lines, weekly projections, current depth charts,
   or final-season player lists. Check data rights before collecting or serving.

## Evaluation rules before model development

The existing `roster/league_replay.py` uses Week 1 season value with independent
lognormal noise (0.15), hard QB/RB/WR/TE caps and starter needs, then a snake
order. Units can stream separately. This is useful for paired experiments but
does not reproduce a real draft room, its order, platform rankings, manager
preferences or the decisions to draft D/ST and K. In particular, Week 1 can
contain information that was unavailable on draft night.

1. First reconstruct **availability at the next pick** on actual boards.
   Compare empirical platform ADP and rank baselines with a pooled model using
   roster needs, distance to next pick and recent positional runs. Keep all
   picks of one room together. Report log loss, Brier, calibration and counts
   by season, round, league size and position. A pick rules out availability
   later. Never train on the user's subsequent picks in the same room.
2. Freeze preseason forecasts and the eligible player universe before each
   draft. Use expanding chronological seasons with training-only tuning.
   Grade expected points, ranges, missed games and positional finishes.
   Include rookies and players who never play. Report missing-source fallback
   coverage. Keep 2026 descriptive given prior research exposure, and freeze
   2027 recommendations prospectively.
3. Pair simulations by format, season, slot, opponent tendencies and random
   draws. Compare platform defaults, ADP, projected points, value over
   replacement, the old assistant and position strategies. Let opponents react
   to altered availability. Changing one pick invalidates a fixed later order.
   Test 10-team one-FLEX and 14-team two-FLEX separately with actual scoring,
   including Yahoo's six-point passing touchdowns.
4. Hold weekly management constant across draft policies. Then separately
   vary lineup, waiver and streaming policies. Replace any hindsight about
   injured starters with information available before lineup lock. Report
   paired title-rate changes first, then playoff and bye rates, wins and
   points. Show all seasons, uncertainty clustered by season and room, and
   sensitivity to opponent behavior. Thousands of simulated seats are not
   thousands of independent leagues. Defer results dependent on one season,
   uncalibrated manager behavior or an impractical decision time.
5. Only then build the live board. Require undo, manual entry, offline replay,
   safe reconnection and a timed fallback while the clock runs. Never send a
   pick automatically.

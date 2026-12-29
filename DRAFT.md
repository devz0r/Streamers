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

## Paired historical replay

[Results and interpretation](DECISIONS.md#paired-draft-replay-20-december-2026).
Use a full development checkout with the historical NFL data caches. The
weekly inputs use pickle. Load only trusted files you generated locally.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 STREAMER_CREDIT_FREE=1
work=$(mktemp -d)
for part in espn yahoo units
do
    .venv/bin/python scripts/championship_inputs.py "$work" "$part"
done
.venv/bin/python scripts/replay_drafts.py "$work" "$work/proxy" --week1-proxy
```

For a dated board, put one CSV per league and year in a private directory,
named for example `yahoo-2025.csv`. Use the following header.

```csv
profile,season,as_of,draft_at,player_id,position,value
```

Use ISO timestamps with UTC offsets. Each input must predate the common
draft time, which must precede the season opener. Use unique GSIS IDs,
QB/RB/WR/TE, and positive finite league-specific projected points per game
(higher is better). Include the entire candidate pool as known then, even
players who never played. Never substitute the actual pick list or raw ADP.
The loader checks dates and shape. Independently audit provenance, IDs,
eligibility and completeness before interpreting a dated run.

```sh
.venv/bin/python scripts/replay_drafts.py "$work" "$work/dated" \
    --boards ~/.streamer-boards --profile yahoo --year 2025
```

The output directory must be new. Omitting the two selectors runs both
profiles and 2022–2025. Each repeat covers every seat. Inspect unmatched
counts in seats.csv (players drafted across the whole room who lack any
weekly projection), changed boards, roster depths, and paired gains/losses
in summary.csv. Use --repeats only to examine simulation noise.

## Opponent behavior and availability

[Two-room evaluation](DECISIONS.md#opponent-draft-behavior-20-december-2026).
With Python 3.11, the two private recap CSVs and local nflverse 2025 player
statistics, run the following into a new directory.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python scripts/grade_draft_opponents.py \
    ~/.streamer-drafts /tmp/opponent-audit
```

In addition to the retention fields, provide player and position (QB, RB,
WR, TE, DST, K). Use full chronological snake boards. The CSV outputs
contain aggregate scores and simulated distributions only.

For experiments use `streamer.roster.draft_opponents`. Fit on an independent
room with `fit` and estimate `rank_rates` on that room's pre-draft ranking.
Encode positions by their index in POSITIONS. Use the following sequence
for each proposed pick. Only the observed prefix and the proposed selection
belong in the history. Reconstruct the remaining board after that selection.

```python
counts = next_turn(model, teams, rounds, prefix_including_proposal)
odds = availability(counts, remaining_by_position, rank_probabilities)
```

The result maps (position index, player key) to probability of surviving
until the same manager's next turn. Consecutive picks give certainty.
A final pick returns None. Players outside the top three remaining at each
skill position have no estimate. Keep missing estimates unknown.
A ranking change requires re-estimating the rank probabilities using
historical rankings from that source. Keep draft boards and raw pick
histories private. No live integration or trading of draft picks is assumed.

## Public draft research

The [Sleeper draft study](https://github.com/joscho11/fantasy_draft_studies/tree/73e88a8687d39920ddffaec2bedd1f8dddab7a68/fantasy_qb_te_draft_timing_study)
provides a retrospective convenience sample. We use its processed league,
pick and team outcome files at a fixed revision. No explicit redistribution
license was found. Keep the inputs outside Git, publish only aggregates,
and establish permission before redistribution or commercial use.
No Sleeper account, league discovery or direct live API calls are needed.

From the Python 3.11 development checkout, use a new output directory.
The first command downloads the three public CSVs into a local cache,
verifies SHA-256 checksums and prints inclusion counts. An existing
verified cache works offline. Exclude private recaps by omitting the
optional final argument and its path.

```sh
cache="$HOME/.streamer-research/sleeper-73e88a86"
.venv/bin/python scripts/public_drafts.py "$cache"
OPENBLAS_NUM_THREADS=1 .venv/bin/python scripts/grade_public_drafts.py \
    "$cache" /tmp/public-draft-results --private ~/.streamer-drafts
```

The private transfer check uses the two recap files described above
and nflverse player_stats parquet files for 2017–2025. Use the files
under reports/public_draft_* for aggregate inspection without raw data.
[Results and limits](DECISIONS.md#public-sleeper-drafts-20-december-2026).

## Draft construction study design

Use the 1,358 audited public 12-team rooms and their 16,296 team-seasons.
No outcomes from the two personal leagues enter this analysis. This is
retrospective research. Previous work already examined broad QB/TE depth.

* Through R5, compare no RB (Zero), one RB taken R1–2 (Hero), one RB
  taken R3–5 (delayed), and three or more (Robust) with two RBs.
* Compare the first QB and first TE in R1–4 or R9+ with R5–8.
* For each K and D/ST, compare drafting before the last two rounds and
  skipping with first taking the position in the final two. Require at
  least nine teams drafting the position in that room. This conditions on
  room behavior. The data do not establish mandatory lineup rules.
* A stack pairs the first QB with at least one WR/TE from the same NFL
  team. A handcuff proxy pairs either of the first two RBs with a later
  RB at least three rounds after that RB. Use unambiguous Sleeper IDs
  on Week 1 rosters only. Exclude uncertain classifications and teams
  without a pairing opportunity. Adjust for number of possible pairs
  and round of first QB or RB. No actual depth order is inferred.
* Primary outcome is the source's within-room regular-season points
  z-score. Secondary is top-six points share, in percentage points.
  Compare teams in the same room, controlling for exact draft seat.
  Show season, seat thirds, reception and passing TD splits. Test
  sensitivity to individual player performance by absorbing player-season
  identities of first and second picks separately alongside seat and room.
  This removes part of the strategy itself. No future points feed a pick.
* For cumulative RB/WR counts through each round, show combinations with
  at least 30 teams through R16. For each R1–12 (common to all rooms)
  select the combination with highest average points z-score after removing
  season-by-seat means in earlier seasons only. Require 150 teams in 50
  rooms. Break ties by fewer RBs then fewer WRs. Compare that combination
  with other allocations in the following season, 2022–2025, controlling
  for room and seat. Do not concatenate independently selected counts
  into a draft path. Also show one-year tests of the fixed contrasts.
* Treat fewer than 30 teams per side or 20 shared rooms as sparse.
  Positive across at least three of four nonsparse recent seasons and
  an overall positive 95% lower bound are screening criteria for further
  research only. Report all comparisons. Intervals do not correct for
  multiplicity, repeated managers or common NFL outcomes across rooms.

### Reproduce the construction study

Use the pinned public draft cache above. Download the original
[nflverse weekly rosters](https://github.com/nflverse/nflverse-data/releases/tag/weekly_rosters)
to a separate directory. The checksums refer to the downloaded files.
Locally re-encoded parquet files can have different bytes.

```sh
set -e
cache="$HOME/.streamer-research/sleeper-73e88a86"
rosters="$HOME/.streamer-research/weekly"
.venv/bin/python scripts/public_drafts.py "$cache"
mkdir -p "$rosters"
for y in $(seq 2018 2025); do
    curl -fsSL "https://github.com/nflverse/nflverse-data/releases/download/weekly_rosters/roster_weekly_$y.parquet" \
        -o "$rosters/rosters_weekly_$y.parquet"
done
checks="$PWD/reports/construction_rosters.sha256"
(cd "$rosters" && sha256sum -c "$checks")
out=$(mktemp -d)/results
OPENBLAS_NUM_THREADS=1 .venv/bin/python scripts/draft_construction.py "$cache" "$rosters" "$out"
for f in "$out"/*.csv; do cmp "$f" "reports/$(basename "$f")"; done
```

The analysis itself works offline. Week 1 identifies teammates
retrospectively and cannot be used as draft-day information. The
[results](DECISIONS.md#draft-construction-20-december-2026) include
two additional exploratory checks, exact-round timing and first player
at the position held fixed by season. Neither selects a draft rule.

## Two-pick replay design

First decision experiment, frozen before scoring. Use public 12-team rooms
from 2022–25. At each R4 turn with exactly one RB and at least one WR,
compare taking another RB now and a WR in R5 against the reverse order.
Both paths add one of each. The starting roster and available players
come only from the first three rounds and earlier R4 picks. This tests
timing conditional on the two positions. It cannot price a TE alternative.

* Missing verified room dates preclude current-year market inputs.
  Rank returning RBs and WRs by previous regular season points through
  Week 17, adjusted for points per reception, with stable ID tie breaks.
  Keep even players who subsequently miss the year. No rookie forecasts.
* Simulate intervening position counts with the needs model fitted on
  earlier rooms only, 256 paired draws. Estimate top-three remaining
  rank hazards from earlier seasons' R4–5 picks on the same proxy,
  starting in 2021. Use rank four as a floor for expected value.
  Choose the position with more expected points lost by waiting.
  Compare to higher prior points first, unconditional RB and WR first.
* Grade predicted survival of the best available player at each position
  against actual intervening selections when the current manager did
  not take him. Compare Brier with position-specific historical survival
  by snake seat. Score paired full-season points through Week 17 using
  simulated availability, then separately check the logged opponent
  sequence when the actual R4 selection was outside both top fours.
  The latter assumes opponents keep their original choices unless blocked
  and substitute outside the tracked players. Neither identifies opponent
  reactions. Report season differences and equal-room means, including
  ties. No policy adoption from this proxy experiment.

### Run the two-pick replay

Use the public cache from [public draft research](#public-draft-research)
and local nflverse player_stats and rosters_weekly parquet files for
2020–25 plus snap_counts for seasons with missing player totals (2025).
The scorer requires a new output file.

```sh
cache="$HOME/.streamer-research/sleeper-73e88a86"
.venv/bin/python scripts/public_drafts.py "$cache"
out=$(mktemp -d)/results.csv
OPENBLAS_NUM_THREADS=1 .venv/bin/python scripts/draft_pick_replay.py "$cache" data/raw "$out"
cmp "$out" reports/draft_pick_replay.csv
```

[Results](DECISIONS.md#two-pick-draft-replay-20-december-2026).
The public study provides no verified room timestamps. Current-year ADP,
drafted-player lists and Week 1 rosters are excluded from the decision
board. This conservative proxy misses roster changes and rookies.
Use only as a research diagnostic.

## Preseason projection experiment

Freeze before grading. Use an August 1 ET preseason scenario, independent
of the public rooms' unknown draft dates. Candidates are prior positive
RB/WR scorers with unique prior roster mappings, plus drafted RB/WR rookies.
Use prior regular-season Weeks 1–17, current NFL draft selections and
offseason trades recorded January 15 through July 31. Count vacated
carries and targets from documented trades only. No assumption of complete
free agency or injury recovery. Identity crosswalks supply IDs only.

Fit separate position ridge regressions (training standardization,
penalty 20, predictions floored at zero), expanding from 2019 through
the preceding season. Assess 2022–25 once. Primary metric is player-season
full-PPR MAE through Week 17. Also show RMSE, rookies, veterans, prior
top 36 per position and exposed players. Compare prior points (zero for
rookies), a fitted prior-points and rookie indicator baseline, full model
and removing each group individually. Groups are age, experience, usage,
efficiency, rookie pick capital, trades, traded-away workload and injury
history. Report every season. Require overall improvement with at most
one worse year for further consideration. No selection on these years.

Run the frozen full model, including all groups, through the same two-pick
replay. Train projections for each reception setting and rebuild historical
rank hazards from out-of-year predictions starting in 2021. Compare the
same eligible turns and report logged sensitivity separately since tracked
players and exclusions change. No live adoption or title inference.

### Reproduce preseason projections and replay

From a full Python 3.11 development checkout with public nflverse caches
under data/raw, use the following commands. The new inputs are public
nflverse releases and a pinned DynastyProcess ID crosswalk. Only GSIS
and Sleeper ID columns are read from the latter. Keep all inputs local.

```sh
set -e
cache="$HOME/.streamer-research/sleeper-73e88a86"
.venv/bin/python scripts/public_drafts.py "$cache"
root=$(mktemp -d)
base=https://github.com/nflverse/nflverse-data/releases/download
for y in $(seq 2018 2025); do
    ln -s "$PWD/data/raw/player_stats_$y.parquet" "$root/"
    if [ "$y" -lt 2020 ]; then
        curl -fsSL "$base/weekly_rosters/roster_weekly_$y.parquet" -o "$root/rosters_weekly_$y.parquet"
    else
        ln -s "$PWD/data/raw/rosters_weekly_$y.parquet" "$root/"
    fi
    if [ "$y" -lt 2021 ]; then
        curl -fsSL "$base/injuries/injuries_$y.parquet" -o "$root/injuries_$y.parquet"
    else
        ln -s "$PWD/data/raw/injuries_$y.parquet" "$PWD/data/raw/snap_counts_$y.parquet" "$root/"
    fi
done
ln -s "$PWD/data/raw/schedules.parquet" "$root/"
for source in draft_picks trades; do
    curl -fsSL "$base/$source/$source.parquet" -o "$root/$source.parquet"
done
curl -fsSL https://raw.githubusercontent.com/dynastyprocess/data/b1fabd09eaf6863948ad648eddc65f549e02422b/files/db_playerids.csv -o "$root/ids.csv"
checks="$PWD/reports/preseason_sources.sha256"
(cd "$root" && sha256sum -c "$checks")
OPENBLAS_NUM_THREADS=1 .venv/bin/python scripts/preseason.py "$cache" "$root" "$root/results"
for file in "$root"/results/*.csv; do cmp "$file" "reports/$(basename "$file")"; done
```

If public release files change, review the differences before updating
any fingerprints. [Results](DECISIONS.md#preseason-projections-20-december-2026).

## Role and availability study design

Freeze before grading. Repeat the August 1 preseason study on the same
players and folds. Use July DynastyProcess team snapshots from 2020 on.
Missing 2019 listings and ambiguous identities supply no listing signal.
Team changes include moves without a matched trade. FA means listed
unattached. Neither category proves a transaction or eligibility.
Evaluate these groups by removing each separately from the full fit.

* Listing and movement, including interactions with prior points.
* Competition from other veterans, incoming draft capital and prior
  usage known to have left the team.
* Role via prior late vs early opportunities and relative workload rank
  on the July team. Use no current season regular-season depth charts.
* Prior late injury designations and prior suspended weeks separately.
  These do not establish current injury or suspension status.

Compare the previous features against all additions with the same
position ridge and training folds. Predict Weeks 1–17 points, carries
plus targets and offensive snap weeks by MAE and any offensive snap
by Brier. Clip probability to [0,1] and weeks to [0,16]. Require lower
overall loss and at most one worse year. Report sparse exposures.
Use the full point fit without selection in the paired replay. Check
dependence on individual seasons and repeated players. Separately
describe August 25, 2025 depth rank against actual role. That later
snapshot cannot enter the August 1 model. No production integration.

### Reproduce the role study

Use the public draft cache and temporary root prepared under
[preseason projections](#reproduce-preseason-projections-and-replay).
Add local 2019 and 2020 nflverse snap counts. Fetch only the public
DynastyProcess ID and team files at these historical commits. The
script verifies [checksums](reports/role_sources.sha256), reads only
the GSIS ID, Sleeper ID and team from those files and exports aggregate
reports. Keep the source files outside Git.

```sh
set -e
ln -s "$PWD/data/raw/snap_counts_2019.parquet" "$PWD/data/raw/snap_counts_2020.parquet" "$root/"
status_dir=$(mktemp -d)
while read -r year rev; do
    curl -fsSL "https://raw.githubusercontent.com/dynastyprocess/data/$rev/files/db_playerids.csv" -o "$status_dir/$year.csv"
done <<'REVISIONS'
2020 767b3b0f2ebbfb2ccd9333a63b2432e9cfadbc0c
2021 eb8caa628cbdcd14887c96d2e27192e33e61d31c
2022 7328af2fe2f4fe130431584e6d749757c67fe312
2023 0780d91ff38faa0ec08fdd1ffb5c340f509bc014
2024 24738e8f27d47980acdf3878d2e22d7716579b02
2025 537ad21787adcf1e67a0286d1f3373b3e8832341
REVISIONS
curl -fsSL "$base/depth_charts/depth_charts_2025.parquet" -o "$status_dir/depth2025.parquet"
OPENBLAS_NUM_THREADS=1 .venv/bin/python scripts/preseason_roles.py "$cache" "$root" "$status_dir" "$status_dir/results"
for file in "$status_dir"/results/*.csv; do cmp "$file" "reports/$(basename "$file")"; done
```

[Findings](DECISIONS.md#preseason-roles-and-availability-20-december-2026).

## Market replay design

Freeze before scoring. Use the existing draft-ID hash split. Compute
Sleeper mean pick (undrafted costs pick 181, later picks capped there)
and market order from reference rooms only. Test other rooms in 2022–25.
Undated drafts mean this is a retrospective information experiment.
It cannot validate a live forecast. Never use evaluation picks in the
reference pool. The player universe is the independent preseason panel.

Fit position ridge as in the role study, adding log market pick, pick,
drafted fraction and market order. Optionally add independently archived
Sleeper board rank with market order as fallback. Compare full PPR MAE.
Estimate lower 10th and upper 90th percentiles using prior forward errors
in top-60 vs later ADP buckets, with pooled fallback below 30 observations.
Report coverage. Fit separately for each reception rate.

At the same R4 turns, compare role, market order, blended projection,
lower-bound and expected cost of waiting decisions. Take one RB and
one WR. Forecast passing each of the top four blended candidates per
position from reference picks conditional on surviving the focal pick,
with five prior observations from pooled rank/position rates. Compare
with pooled and ADP cutoff forecasts by Brier on identical observable
cases. Approximate expected fallback from independent survival and a
fourth-rank floor. Evaluate actual pair points using the logged gap
only where every policy is observable and the focal manager selected
outside all tracked lists. Assume blocked opponents substitute outside
the lists. Report equal-room means, exclusions and player concentration
including leave-one-player-out ranges. No adoption from this experiment.

### Run the market experiment

Use the same public draft cache, nflverse root and dated team directory
as [the role study](#reproduce-the-role-study). The market script runs
offline. No private boards or external platform rankings were used in
the reported run.

```sh
market_out=$(mktemp -d)/study
OPENBLAS_NUM_THREADS=1 .venv/bin/python scripts/market_replay.py "$cache" "$root" "$status_dir" "$market_out"
for f in "$market_out"/*.csv; do cmp "$f" "reports/$(basename "$f")"; done
```

Optional `--ranks path.csv` accepts historical Sleeper default ranks with
columns `year,as_of,sleeper_id,rank`. Use one verified platform snapshot
per year from January through July, with explicit UTC offset. The script
checks dates, duplicate IDs and positive finite ranks. Verify provenance
before use. Missing ranks use average tied rank by capped mean pick.
Both sources are capped at rank 181. Keep inputs outside Git. A date
before August 1 ET is insufficient to prove a room drafted later.
[Results](DECISIONS.md#market-replay-20-december-2026).

## Full draft market design

Freeze before scoring. Simulate each seat once per season (2022–25)
in the 10-team ESPN and 14-team Yahoo formats at each of two opponent
settings. Pair schedules, initial priority and opponent preferences.
Use the prior market study's reference rooms only. No known draft dates
or verified platform ranks, so this is a synthetic sensitivity test.
Model all 16 or 15 rounds. Reserve the last two for team D/ST and
team K, use those units in Week 1 and resume common streaming in Week 2.
Grade projected lineups, rolling waivers and actual weekly scores through
the title game using the historical championship engine.

* Benchmark is earliest available market pick subject to starter needs
  and existing position caps. Opponents react to the remaining pool and
  their own roster. Blend market price with a separately sampled reference
  order per opponent at 35% and 65% reference weight.
* Roster policy adds 36 picks to backup QB/TE prices and 12 picks to
  bench RB/WR prices once starters including FLEX are covered. Opponents
  use the same depth adjustments.
* Scarcity additionally favors positions projected to lose more market
  value before our next pick. Roll intervening opponents forward using
  only market prices and their current rosters. Subtract half the
  projected positional price gap, capped at a 24-pick bonus.
* Blend uses scarcity to choose position, then takes the best market
  model projection among RBs or WRs at that position within 12 picks
  of the leader. No change at QB/TE. No updated forecasts during drafts.
* Report paired championship flips, playoff and bye rates, regular wins
  and points, including unchanged decisions. Title rate is primary.
  Require positive overall lift with at most one worse season, consistency
  across opponent settings and adequate evidence beyond shared seasons.
  No production adoption from retrospective market inputs.

After seeing the primary run, repeat the unchanged design with two
additional seeds per seat to check sensitivity to the small number of
title flips. Keep the first run separate and report the extra seeds
even if their conclusions differ. These share the same NFL outcomes.

### Reproduce the full draft

Use the trusted local weekly and unit inputs from
[paired historical replay](#paired-historical-replay) (`work`), plus
the public cache, nflverse root and July files from
[the role study](#reproduce-the-role-study). Weekly inputs are pickles.
Only load caches you generated yourself. Keep all source inputs local.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 STREAMER_CREDIT_FREE=1
out=$(mktemp -d)/full
.venv/bin/python scripts/full_draft.py "$cache" "$root" "$status_dir" "$work" "$out" --repeats 3
for file in "$out"/full_draft_*.csv; do cmp "$file" "reports/$(basename "$file")"; done
```

The default single repeat reproduces the primary run only. Opponent
weights are the share assigned to each manager's sampled reference
order. A larger weight allows greater disagreement. All policies use
the same opponents within each paired scenario. The focal manager
sees only the shared market, their own board and earlier selections.
[Evidence and limitations](DECISIONS.md#full-draft-market-replay-20-december-2026).

## Title optimizer design

Freeze before scoring. Repeat the primary full-draft ADP scenarios,
one seed per seat, 2022–25, both opponent settings and formats. Compare
each legal position's market leader and the next player at the benchmark
position, including the two unit rounds. Replan each turn. For each
candidate complete the snake three times with independent opponent
orders drawn separately from the evaluation room, shared across choices.
Use ADP on future focal turns. Forecast titles from each completion
with 256 paired synthetic seasons, regular wins, points tiebreak,
two byes and a six-team bracket. Keep ADP unless a candidate gains
at least one estimated percentage point. Report all decisions as
aggregate diagnostics. The maximum of noisy estimates is optimistic.

Use prior seasons since 2020 to estimate skill scoring and availability
by position and reference price. Approximate depth and replacement in
the inner simulation. Never supply current NFL results, weekly forecasts
or actual opponent preferences to the selector. Grade decisions with
the unchanged historical weekly engine, including claims and Week 1
drafted units. Require more titles, at most one worse year, consistent
opponent settings and evidence beyond one season. Research only given
the undated reference markets and synthetic opponents.

### Reproduce title search

Use the same trusted inputs and paths as the
[full draft replay](#reproduce-the-full-draft). Never load untrusted
weekly pickle files. The optimizer needs no live APIs.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 STREAMER_CREDIT_FREE=1
out=$(mktemp -d)
.venv/bin/python scripts/title_draft.py "$cache" "$root" "$status_dir" "$work" "$out/primary"
.venv/bin/python scripts/title_draft.py "$cache" "$root" "$status_dir" "$work" "$out/additional" --additional
.venv/bin/python scripts/check_title_draft.py "$out/primary" "$out/additional" "$out/combined.csv"
diff -r "$out" reports/title_draft
```

[Results and limitations](DECISIONS.md#title-search-20-december-2026).
The choices file averages the internal forecast over seats by round.
A switch means departing from the ADP choice on the current board.
Do not add gains across picks or interpret them as measured title lift.

After the primary run, repeat unchanged with the two additional seeds
from the full draft study to check sensitivity. The reconciliation
script compares every ADP seat to the earlier full draft control,
validates playoff indicators and reconstructs the combined results.

## Title search diagnostic design

Freeze before scoring. Reuse the primary 192 synthetic scenarios with
the same schedules, market pools and opponent preferences. These are
diagnostics on previously studied seasons. No tuning or live adoption.

1. Replay every original decision. On its exact observed prefix, repeat
   the search with two independent random streams. Only the original
   choice advances the board. Record exact agreement, switch retention
   and the original alternative's edge on independent draws. For original
   switches also rerun with only the 32 availability patterns changed
   and only the completion and season stream changed. These are sensitivity
   checks, not additive variance components.
2. Grade each skill player once per format and year across ADP and
   original search drafts. Compare expected seasonal points with historical
   league points, including missing stat lines as zero. Report stat-week
   errors and same-position switch gaps. Separate those since changing
   position changes starter requirements.
3. On completed boards, rerun the simplified simulator independently
   with 2,048 seasons and eight schedules. Compare team title Brier with
   equal shares, mean winner rank and within-room rank correlation with
   regular-season points. As a hindsight diagnostic only, substitute actual
   scoring rates and stat weeks after drafting to measure valuation headroom.
   Never pass those inputs to a pick. Reconcile every primary control.
4. Compare ADP, original and triple search. Average three independent
   original-budget probability vectors, retain the one percentage point
   switch threshold and replan after every selection. Once prefixes differ,
   rerun on the new prefix. Grade titles first, then playoffs, byes, wins
   and points. Require overall title improvement with at most one worse
   season and support in both opponent settings before further research.

### Reproduce the title diagnostics

Use the same trusted local sources as [title search](#reproduce-title-search).
The temporary directory holds simulated rows for the grader. Keep it
outside Git. Use only your own trusted weekly pickle caches.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 STREAMER_CREDIT_FREE=1
tmp=$(mktemp -d)
.venv/bin/python scripts/audit_title_search.py "$cache" "$root" "$status_dir" "$work" "$tmp/audit"
.venv/bin/python scripts/title_value_audit.py "$cache" "$root" "$status_dir" "$work" "$tmp/audit/sensitivity.csv"
.venv/bin/python scripts/grade_title_search.py "$tmp/audit" "$tmp/results"
diff -r "$tmp/results" reports/title_diagnostics
```

The primary ADP and search results in reports/title_draft/primary are
controls. Grading requires the same seat outcomes and reconciles the
counts and estimated gains per round. The supplemental ADP sensitivity
run replaces only scoring or only availability **after** roster selection.
Its two control arms must also reproduce their completed-board grades.
[Findings](DECISIONS.md#title-search-diagnostics-20-december-2026).

### Player title experiment

Freeze before grading. Repeat the primary 192 seat scenarios, same
opponents, schedules, units, waiver engine and ADP controls. Compare
paired championships against ADP and original search by profile and
season. Require improvement against both in each format with at most
one losing season each before any replication. This is exploratory on
previously inspected seasons. No automatic adoption.

Fit position-specific ridge (existing standardization and penalty) on
earlier market cohorts from 2020 onward for weeks with a stat line / 17
and PPR per such week (Yahoo adds two per passing TD). Use draft price,
log price, draft frequency, previous production and workload, late
usage, age, rookie draft capital and July free agency. Grade forecast
MAE for conditional rates, weeks and total points against price alone.
Use centered prior walk-forward rate errors by position starting in
2021 as season shocks shared across picks within a search. Weight them
by projected starter shares over 32 availability draws. Replace the
generic season shock, retain weekly noise. Require a one percentage
point gain over ADP on both the original search budget and a separately
seeded head-to-head repeat for that winner only. No second chances.

### Reproduce player title search

Use the trusted inputs from [title search](#reproduce-title-search)
and the checked-in primary seats. Run from the repository root.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 STREAMER_CREDIT_FREE=1
out=$(mktemp -d)
.venv/bin/python scripts/player_title.py "$cache" "$root" "$status_dir" "$work" "$out/player"
diff -r "$out/player" reports/player_title
```

The price and player forecasts cover the same mapped QB, RB, WR and TE
market. A pick beyond 180 or an undrafted player gets price 181. Frequency
is the fraction drafted by pick 180. Prior usage includes carries and
targets in weeks 1–17 and combined carries and targets in weeks 13–17.
Missing history gets zero, missing age gets 25 and only a unique July
FA listing sets the free-agent flag. Rookie capital uses log(300 / pick).
Stat weeks proxy availability. A player with no stat line counts for
weeks and total points only. The season projection multiplies expected
stat weeks by conditional points per week.

For each search, sample a persistent rate error per player and draw,
independently across players. Reuse these across rosters and draft
completions. Pick starters and flex on the forecast before adding any
errors. Unfilled slots retain the original replacement floors. Weekly
team noise has standard deviation 24. Both searches use three completions
and 256 draws per completion. The second stream offsets the seed by
1,000,000. Its mean gain in checks.csv covers every proposed change,
including rejected changes, in probability units. The summary compares
each policy to ADP. Seats contain synthetic scenario outcomes only.

### Title factor experiment

Freeze before scoring. Cross price versus player forecasts, generic team
versus position-specific player season errors, and single versus confirmed
search. Use all eight policies plus ADP on the same 192 primary scenarios.
For each toggle report paired title gains and losses holding the other
two switches fixed, and the equally weighted mean effect over those four
comparisons, by format and season. Secondary outcomes are regular-season
points, playoff berths and switches. Require a positive mean title effect
in both formats and losses in at most one season per format to merit
replication. Compare policies to ADP separately. No production selection
on these previously inspected seasons.

Anchor shared availability uniforms, simulated opponents, schedules and
weekly team noise to the original price search. Use the player fit's
prior residual library in both position-error arms. Draw shocks separately
from the main search stream. Confirm against ADP only at the same one
point threshold, with an independent stream keyed by round. Reconcile
original and ADP controls and compare the all-on arm to the earlier
combined policy to measure sensitivity to simulation draws.

On original search boards, grade player and price season totals for
the same skill candidates by round. Also grade errors in projected
differences versus the ADP candidate and ranking of non-tied outcomes.
These descriptive gaps ignore roster fit and future picks. Use historical
results only after the simulated decisions.

### Reproduce title factors

Use the same trusted inputs as [player title search](#reproduce-player-title-search)
and the checked-in results from both previous runs. From the repository root run

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 STREAMER_CREDIT_FREE=1
out=$(mktemp -d)
.venv/bin/python scripts/title_factors.py "$cache" "$root" "$status_dir" "$work" "$out/raw"
.venv/bin/python scripts/grade_title_factors.py "$out/raw" "$out/report"
diff -r "$out/report" reports/title_factors
```

The first script writes 64 batches of synthetic seats and decisions
plus an aggregate forecast audit. The second checks ADP in all batches,
reconciles the original arm against the previous primary run and checks
the complete set of paired outcomes before producing the reports.

* `original` uses the original price estimates, team season shocks and
  single search. `player` replaces scoring and stat-week forecasts
  together. `position` replaces team season shocks with player shocks
  drawn from historical errors by position. `confirm` repeats the
  proposed pick against ADP with seed offset 1,000,000 times the round.
  Joined names enable those factors together.
* `previous` in summary.csv is the earlier combined run on its original
  random streams. Only the eight matched variants enter effects.csv.
  Each effects row subtracts baseline from enabled. Mean rows average
  the four paired settings per scenario before aggregation. Points are
  changes in mean regular-season points. Titles, playoff berths and
  switches are changes in counts, which can be fractional after averaging.
* margins.csv counts candidate appearances. A pair compares a skill
  alternative against the skill ADP pick on that board. Gap MAE uses
  season points. Ranking accuracy excludes observed ties and gives a
  predicted tie half credit. Later rounds depend on earlier choices.
  Neither the draft search nor the historical season simulator reads
  the audit labels when choosing a pick.

### Draft ranking experiment

Freeze before grading. Use all 576 existing synthetic seat scenarios,
reporting the 192 primary and 384 additional separately. Compare ADP,
total projected points, starter VBD, immediate expected lineup gain and
optimal two-pick expected lineup gain. Reconcile to archived ADP before
adding the previous full-draft policies and title search. The eight
factor variants are available for the primary scenarios only. Use the
same earlier-season player forecasts for the four new policies. VBD
subtracts the best projected unassigned player per position after
league-wide starter allocation including flex, following the supplied
assistant's replacement definition. Its full decision engine has more
inputs and is outside this isolated ranking comparison.

All legal remaining skill players enter the ranking. Use the historical
replay's limits, unit picks, waivers and playoffs. For the lineup rules
use 32 common availability states for existing players, exact independent
availability for additions, and the existing search's replacement floors.
At the next turn model eight equiprobable orders blending mean pick and
a reference room equally. Skip the chosen player and remove as many
players as there are intervening picks. Replan after every observed
pick sequence. Ties prefer immediate gain then earlier ADP for the
two-pick rule. No tuning on outcomes.

Primary outcome is paired championships. Require more titles than both
VBD and ADP in each format on additional scenarios with at most one
losing season per comparison and format, plus positive differences in
both additional seed sets pooled across formats, for further study.
Report wins, points, playoff berths and byes as diagnostics. These are
previously explored seasons with undated markets. No automatic adoption.

### Replication of title factors

Before grading the new rankings, extend the eight archived factor
variants unchanged to reps 1 and 2. Reconcile controls to the archived
additional run. Test the previously selected position plus confirmation
variant versus ADP separately on those 384 scenarios, requiring the
same positive overall and season consistency tests in each format and
positive pooled differences on each rep. Keep the original factor
criterion for the average effect of confirmation. Report all arms.

### What the optimality claim means

For a full championship objective, let a state include all rosters, the
remaining board, pick order and the information available at that time.
At the end of the draft the terminal value is the probability of winning
the title under a specified season model and management policy. At our
pick take the maximum continuation value over legal picks. At opponents'
picks average continuation values under their conditional pick distributions.
This Bellman recursion defines a state-dependent optimum given the model.
A fixed ranking cannot in general maximize it. The transition distributions
are uncertain and a full draft tree is intractable here.

The implemented rule solves a smaller, explicit problem exactly up to
numerical precision. For each legal first pick `x`, let `S_r(x)` be
the legal players still available at the next turn in room `r`.
Let `L(R)` be the highest scoring legal starting lineup from roster
`R` in one availability state, with replacement options. Rank by

```text
Q(x) = mean over rooms r of
       max over y in S_r(x) of E[L(R + x + y) - L(R)]
```

The second choice can depend on the observed board. It cannot depend on
future player health. This is why the maximum is outside the availability
expectation and inside the room average. Each room can attain its own
maximum after observation. No other legal second choice can do better
in that room, so the first pick with the largest average is optimal for
this two-turn problem. On the last skill pick use immediate gain alone.
Two-pick scores measure weekly points added by a pair. They are neither
individual projections nor championship probabilities.

For example, suppose two interchangeable players score ten above their
slot floor, and the only strong player at another position scores nine.
One opponent will take that nine-point player if we pass. With one spot
at each position the nine-point pick is worth 19 together with the next
pick, while taking either ten first leaves only ten if the other slot has
no surplus. Change the opponent order or current roster and the ranking
can reverse.

### Calculation and assumptions

* Allocate dedicated starters by descending score, then fill FLEX with
  the best eligible leftovers. This is exact here because any stronger
  eligible player of the same position can swap into the dedicated slot.
  This argument assumes single positions and a common RB/WR/TE flex.
  The VBD comparison allocates across all teams and excludes bench demand.
* For each of 32 roster availability draws, a candidate starts if its
  conditional points beat the cheaper of the dedicated and eligible flex
  cutoffs. Add the positive difference times availability. To evaluate a
  pair, deduct their overlap when both play. Insert the higher scorer at
  infinite value to obtain the lower scorer's new cutoff. Above the lower
  score the cutoff makes no difference, and below it the higher scorer
  already outranks every affected slot. The overlap is therefore the rise
  in the cutoff capped at the lower player's score. Multiply by the joint
  play probability. Tests compare against full assignment under all four
  availability combinations for both league formats.
* The floors in weekly points are 13 QB, 6 RB, 6 WR, 5 TE and 6 FLEX.
  Stat-week rates proxy independent availability. Player forecasts come
  from the expanding-season player title study. No held-out labels enter
  the rankings. The eight opponent orders sample reference columns with
  replacement. The distribution used by the actual replay opponents is
  distinct and includes positional penalties. The ranking never reads
  their private draws. Equal scores to ten decimals use the stated ties.
* Replanning sacrifices any guarantee beyond two picks. The objective
  omits later opportunity costs, opponent denial, injury correlation,
  breakouts and playoff-specific value. Those omissions matter even if
  the two-turn optimization is solved perfectly.

### Reproduce draft rankings

From the repository root with the same trusted local data as
[the player study](#reproduce-player-title-search), run

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 STREAMER_CREDIT_FREE=1
out=$(mktemp -d)
.venv/bin/python scripts/rank_draft.py "$cache" "$root" "$status_dir" "$work" "$out/seats.csv"
.venv/bin/python scripts/title_factors.py "$cache" "$root" "$status_dir" "$work" "$out/raw" --additional
.venv/bin/python scripts/grade_title_factors.py "$out/raw" "$out/additional" --additional
.venv/bin/python scripts/grade_rank_draft.py "$out/seats.csv" "$out/additional" "$out/report"
diff -r "$out/additional" reports/title_factors_additional
diff -r "$out/report" reports/draft_rankings
```

To regrade without the raw data use the committed seats and additional
results in the last grading command. The summary compares each method
with ADP. In paired.csv the candidate is always the two-pick rule.
Each row compares exactly the same seats and opponent settings. Primary
and additional are disjoint. Combined includes both, and seed1 and seed2
partition additional. Avoid counting aggregate rows as new observations.

### Diagnostic after scoring

After seeing the ranking results, inspect timing without modifying any
policies. Replay each non-final skill pick where a ranking passes on
ADP. Force the identical prefix and the ADP alternative, keep the same
opponents, then check whether the original selection survives and is
legal at the next turn. Only the diagnostic sees the opponent draws.
Report rates per switch and the share of picks at least one league
round more expensive than the best legal ADP choice in reference
pick units. Use the same market and seats. These possible delays
cannot establish that waiting would improve the final roster.

```sh
.venv/bin/python scripts/audit_rank_draft.py "$cache" "$root" "$status_dir" "$work" "$out/timing.csv"
diff "$out/timing.csv" reports/draft_rankings/timing.csv
```

### Projection selection diagnostic

This is a post-hoc audit of the 2022–25 ranking study. The first look
already found 1,071 distinct same-position disagreements and 338 in
rounds 1–5. Freeze these extensions before running them. No new model,
threshold selection, recommendation or claim of independent validation.

1. Rebuild the expanding-year forecasts and reconcile market coverage
   and MAE to the player study. Report signed forecast error (positive
   means too high), MAE and RMSE. Decompose projected minus actual points
   into predicted PPG times excess projected stat weeks, then predicted
   PPG times actual weeks minus actual points. The second term is zero
   for zero weeks. Also show actual weekly rates on observed players.
2. Hold every ADP board fixed. Within the position ADP takes, maximize
   the forecast over the first 1, 2, 4, 8 or all available names in ADP
   order. Compare winner optimism against ADP and the average error of
   that exact choice set. Also subtract the mean error of the same
   format, year, position and 24-pick price band as a descriptive
   adjustment for market cost. Never use outcomes to choose players.
3. On strict disagreements compare predicted and actual differences,
   paired wins and tail outcomes. Count occurrences and distinct ordered
   pairs separately within format and season. Split by phase (1–5, 6–10,
   11+), position, rookie status, projected advantage and price distance.
   Check prior production, missing history and free-agent status. Repeat
   after dropping each season or each individual player across all roles.
4. Separately trace picks on the original ADP, points, starter VBD,
   immediate and two-pick draft paths. Compare selected player errors
   and roster composition. A selected-player error is not an estimate of
   a switch's causal effect on championships. Seeds share the same NFL
   outcomes. Treat all subgroups as descriptive.

### Reproduce projection diagnostics

Use the trusted public market, historical player and July roster inputs
from [the full draft](#reproduce-the-full-draft). Weekly season pickles
are unnecessary. From the repository root run

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 STREAMER_CREDIT_FREE=1
out=$(mktemp -d)
.venv/bin/python scripts/trace_draft_errors.py "$cache" "$root" "$status_dir" "$out/local"
.venv/bin/python scripts/grade_draft_errors.py "$out/local" "$out/report"
diff -r "$out/report" reports/draft_errors
```

The first step builds separate local forecast/outcome, selection and
candidate tables. The selectors receive only the public market and
earlier-season fits. The second step reconciles positional forecast MAE,
scenario keys, pick counts and the archived timing study's non-final
switch counts. It joins outcomes and writes seven aggregate tables.
The estimates use weeks 1–17 PPR with two additional points per passing
TD for the Yahoo proxy. A stat week requires a stat line. A player
without one contributes zero total points and no observed PPG.

* market.csv counts mapped player-seasons separately in each scoring
  format. paths.csv counts actual selections on each policy's own board.
  search.csv holds ADP boards fixed and chooses within one position.
  Widths are upper bounds when fewer players remain. The baseline is the
  earliest legal ADP pick. The ADP pick's projection always comes from the
  same player model. ADP itself is an ordering, not a point forecast.
* Positive bias means overprediction. The week component uses forecast
  PPG to price missing stat weeks. The rate component uses actual stat
  weeks. This accounting choice assigns the interaction between the two
  errors to weeks. Conditional PPG excludes zero-week players, so its
  mean alone cannot reproduce these costs. Over16 flags expected weeks
  above a typical player's opportunity through week 17 with a bye.
* Excess compares selected bias with the mean bias of the exact pool,
  weighting each turn equally. Adjusted excess first centers each error
  on its observed profile, year, position and 24-pick band mean, including
  the player. Market prices cap at 181. This post-hoc adjustment is never
  used for selection. Search splits on price and rookie status describe
  the selected players, whose composition varies with width.
* pairs.csv and phase_year.csv use strict same-position forecast edges
  on ADP boards. Base fields describe the ADP choice. Edge and realized
  are selected minus base in forecast and actual points. Optimism is
  edge minus realized. Win means a strictly higher total. Elite means a
  top-six QB/TE or top-12 RB/WR by points in the mapped pool. Short means
  eight or fewer stat weeks. Rookie means drafted by the NFL that year.
  No history means no previous-season stat week. Free is a July FA flag.
  Numeric comparison bands include their upper endpoints.
* Turn rows count repeated decisions. Pair rows keep one observation per
  format, year and ordered pair within each subgroup. Subgroup counts can
  overlap. Sensitivity removes each season or a single player from both
  roles across every season and format, reporting the extremes for the
  realized gap. Concentration averages distinct comparisons within each
  specified grouping before averaging groups equally. Player-season counts
  merge the two formats unless explicitly grouped by format.

### Market anchor study

Freeze before scoring. Reuse the public 2020–25 market and the player
study's historical inputs, scoring proxies and mapped skill players.
Evaluate 2022–25 in order. Each year reconstruct both the position
price curve and the existing player ridge using only earlier outcomes.
Beginning in 2021, save their out-of-year errors for future fits. Never
pool scoring profiles or use current labels in a decision. The player
ridge already includes ADP. The question is how much of its deviation
from the price curve to keep.

For each endpoint fit a convex blend by squared error. Start at the
price curve. Pool globally, then by position and ADP round group
(1–5, 6–10, later using the format's team count), then the intersection.
Shrink slopes toward the parent with penalties equivalent to 50, 50
and 100 observations differing by two weeks or three points per stat
week. Use the mean of position and phase parents for a cell. Use all
players for weeks, those with stat lines for scoring. Cap blended weeks
at 16. Save the component weights and counts. Compare market, player,
equal component blend and fitted blend on identical players.

Preserve ADP position choice, roster legality and both unit rounds.
Within one league round in reference pick units, take the best strict
season-point improvement over the ADP player. Tie-break by ADP. Compare
player, equal blend and fitted blend with this identical restriction.
The primary policy also requires that the player model improves the
relative valuation versus price, and that the fitted edge clears an
estimated selection penalty. Learn that penalty from prior out-of-year
fitted proposals on ADP boards, grouped by actual draft round phase and
position. Average repeated opponents for each selected player-season
within each group, shrink mean forecast overstatement through the same
hierarchy with 20, 20 and 40 pseudo-cases, floor at zero. With no past
proposals retain ADP. Start 2021 with the price curve for calibration.
These are simulated policies and hypotheses, not live recommendations.

Primary forecast metric is season points MAE versus both inputs. Report
signed error, RMSE, availability and conditional scoring MAE. Audit
fixed ADP boards, strict overrides, selected errors, full draft changes
and historical season outcomes. Compare all 16 archived policies on
identical seats. For further study require more championships than
ADP and the previous overall leader (position plus confirmation) on
the additional 384 scenarios in each format, losses in at most one year
per format versus each, and a pooled advantage in each additional seed
set. Apply the same seasonal consistency check to forecast improvements.
No alternative may replace the primary policy after grading. Simulation
repeats reuse four previously studied NFL seasons. Historical markets
remain undated. No automatic adoption.

### Reproduce market anchor study

Use the same trusted local inputs and variables as
[the draft ranking replay](#reproduce-draft-rankings), including the
weekly simulation cache. Never load a pickle from an untrusted source.
Keep local player records and turn logs outside the repository.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 STREAMER_CREDIT_FREE=1
out=$(mktemp -d)
.venv/bin/python scripts/market_anchor.py "$cache" "$root" "$status_dir" "$work" "$out/local"
.venv/bin/python scripts/grade_market_anchor.py "$out/local" "$out/report"
diff -r "$out/report" reports/market_anchor
```

For each component let x = player minus price and y = observed minus
price. The fitted weight is (sum(xy) + λ × parent) / (sum(x²) + λ),
clipped to [0, 1]. The new estimate is price + weight × x. The product
of the two estimates gives season points. For the penalty, replace x
with one and y with the predicted points gap minus the realized gap.
The first parent is zero. The penalty is a threshold on the best
challenger. If it fails, keep ADP. There is no second search. Empty
cells borrow from the parents. An empty proposal history disables
overrides. The price curve can itself occasionally prefer a later pick.

In weights.csv, phase refers to the player's ADP for forecast weights
and to the turn for the penalty. Counts are local before pooling.
Market and ADP forecast tables use ADP phase. The decisions table uses
the actual draft round, with ADP advancing the board regardless of the
choice. ADP picks there use anchor forecasts. Bias is forecast minus
actual. A distinct switch is a unique ordered pair within a policy,
format and year. The selected column counts unique player-seasons.

For the season replay each choice changes the board. The local_player,
local_equal and local_anchor policies rank nearby candidates using the
player, equal and anchor forecasts respectively. The archived player
policy uses a championship simulation. Guarded is the primary candidate
in paired.csv. Differences are guarded minus comparator. Summary.csv
uses ADP as its reference. The grader reconciles the old forecast
metrics and the outcomes of all ADP controls before comparing policies.
See the [results](DECISIONS.md#market-anchor-21-december-2026).

## Full-PPR market and exact draft design, 29 December 2026

Frozen before scoring. Two questions. Does "nothing reliably beats ADP"
survive when prices come from full-PPR drafts only? And how far are ADP
and the simple rules from the best possible draft inside a stated model?

### Market

Reuse the reference/test hash split. Three markets: `pooled` (as before),
`ppr` (reference rooms paying one point per reception) and `size` (random
mixed rooms cut to the same yearly count, seed = year). The last separates
the effect of scoring from the effect of fewer drafts. Everything built
from prices is rebuilt per market: opponents, eligibility, price curves,
player forecasts and guarded overrides. The pooled arm must reproduce the
archived titles and points before the others are read.

### Outcome

Primary is replayed title odds. Play each season once as before, keep all
teams managing through Week 17, then average the champion over 400 random
schedules and week orders. The same draws are used for every policy at a
seat. This removes schedule and playoff-week luck but not the luck in
which NFL players broke out. Week-order shuffling ignores that rosters
change through the season, so also report the real week order and the
archived single title.

Seats share NFL outcomes, so the unit is the season. Average each policy's
gain over ADP within format and season, average formats, and use a t
interval over four seasons. **A policy beats ADP only if on `ppr` the
interval's low end is above zero, both formats gain, and each format gains
in at least three seasons.** Fourteen policies are tested, so one pass by
luck is plausible and would earn a prospective trial, not adoption.

### Exact model

Opponents take the next name on a known list. Forecasts are correct and
players miss weeks independently. Value is the average best lineup over
the waiver floors in the ranking study. A roster is reachable exactly when
its i-th earliest listed player is listed no earlier than our i-th pick:
before that pick the opponents have taken k - i names and skip only ours.
Solve the resulting mixed-integer program with a certified bound. Report
the shortfall of ADP, points, VBD, immediate and two-pick rules in that
world. Then re-solve every turn on the real board as policies `exact`
(player forecasts) and `exact_price` (price curves) in the replay, first
seed only for time. If they win the model but not the replay, the limit
is the forecasts, not the optimization.

### Forecast yardstick

Not a policy. Remove 10%, 25%, 50% and 100% of each player's forecast
error, then draft by the two-pick rule and by the best nearby player at
ADP's position. This shows how much better forecasts must be to matter,
and the ceiling with perfect knowledge of season totals.

**Added after seeing the yardstick.** Shrinking every error by a fixed share
is noise-free, so it ranks near-ties perfectly and flatters small shares.
Also draft on a noisy signal that explains 5%, 10%, 25% or 50% of the
remaining error variance (forecast + share × error + matching noise, drawn
once per season and seed). This is the yardstick to quote.

### Reproduce the full-PPR and exact draft study

Use the trusted inputs of [the full draft](#reproduce-the-full-draft).
`units` also needs nflverse play-by-play back to 2015 under data/raw.
Each command takes about five minutes on four cores.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 STREAMER_CREDIT_FREE=1
out=$(mktemp -d)
run() { .venv/bin/python scripts/draft_scoring_market.py run "$cache" "$root" "$status_dir" "$work" "$@"; }
for m in ppr pooled size; do run "$out/$m.csv" --market $m; done
for s in search hindsight noisy; do run "$out/$s.csv" --market ppr --set $s; done
run "$out/exact.csv" --market ppr --set exact --reps 0
.venv/bin/python scripts/draft_scoring_market.py grade "$out"/{ppr,pooled,size,search,hindsight,noisy}.csv --output "$out/summary.csv"
.venv/bin/python scripts/draft_scoring_market.py grade "$out/exact.csv" --output "$out/exact_replay.csv"
.venv/bin/python scripts/exact_draft.py "$cache" "$root" "$status_dir" "$work" "$out/certify.csv"
.venv/bin/python scripts/dated_market.py "$cache" ~/.streamer-research/underdog data/raw "$out/dated_market.csv"
```

[Results](DECISIONS.md#full-ppr-market-and-the-exact-draft-29-december-2026).

## Longer season replay design, 29 December 2026

Frozen before scoring any season on this market. Four seasons cannot settle a
two-point edge, so replay more of them.

### Market and seasons

Prices are Fantasy Football Calculator's 12-team PPR averages from the days
before kickoff, 2010–2025. They are mock drafts, dated and full PPR, but
only the average and spread per player are published. Sample 60 rooms per
year from those, treating players as independent, and rank each room. Names
beyond the site's list follow last season's points.

Score 2013–2025. 2012 lists only 92 skill players, so it trains later
forecasts and is not scored. Forecasts train on 2010 up to the year before.
July free-agent files start in 2020, so no year uses that feature. Players
keep their drafted position. Weekly lineup projections use today's settings,
which were fitted on 2021–25. All strategies share them.

**Corrected before any season before 2022 was scored.** The 2013–2015 roster
files carry each player's final status all year, so Adrian Peterson was on
reserve in Week 1 of 2014, a game he played. That zeroed the projections of
players with 8–12% of real five-point games. Those years now treat a player
as active through the last game he appeared in. Zeroed games fell to about
2%, as in 2016–2025.

Before 2021 the NFL season ended in Week 17, when some starters rest. The
fantasy final still falls there, for every strategy alike.

### Tests

The outcome, seats, repeats and season-level t interval are those of the
[full-PPR study](#outcome).

1. **Check the market first.** On 2022–25, each strategy's gain over ADP
   should be within about three points of its gain on Sleeper full-PPR rooms.
2. **Primary: does title search beat ADP on 2013–2021?** No draft study here
   has scored those nine seasons. Title search was the best alternative on
   2022–25. It passes if the interval's low end is above zero, both formats
   gain, and each gains in at least seven of nine seasons.
3. **Secondary:** every other strategy on 2013–2021 under the same rule, and
   everything on all 13 seasons. Eleven strategies are compared, so a
   secondary pass earns a prospective trial, not adoption.

Report the smallest gain the nine seasons could have confirmed.

## Quarterback habit replay design, 29 December 2026

Frozen before any title odds were read (only the round each rule took its
quarterback, in one 2022 run, had been checked). Yahoo only.

**Opponents.** Each of the 13 current opponents draws a first-quarterback round
from its own history: the league mean (5.7) plus a shift shrunk by how repeatable
teams are, with a spread for luck and for thin history. Before that round it takes
no quarterback, and at that round it takes its best one. Shifts are centred, so the
rules differ in knowing who waits, not how long the league waits. Other
positions follow ADP loosened to about 10 spots (`--spread 4`).

**Rules.** `adp` drafts by price. The other three also draft by price, except for
the first quarterback. They take him now if quarterback now plus the other
pick next turn is worth more expected points than the reverse. Points come
from price alone. They differ only in what they believe about opponents:
`league` gives all the same timing, `habits` each its own, `oracle` the actual
rounds (a ceiling nobody can reach).

**Test.** 2013–2025, 14 seats, two weights, six repeats. Seasons are the unit,
with a t interval on title odds.

1. **Primary:** `habits` minus `adp`. Pass if the low end is above zero and at
   least nine of 13 seasons gain.
2. `habits` minus `league`: what knowing the individual teams adds.
3. `oracle` minus `league`: the most that knowledge could add.

A pass earns a trial in the draft room, not adoption.

**Follow-up, written after reading the first result.** The rules above gained
nothing, but `oracle` did worst, which better knowledge should not do. The rule
looks one turn ahead and assumes players go in price order, so it jumps early. `--plan`
replaces it with one that plays out the rest of the draft against 20 sampled
rooms and picks the turn giving the best whole lineup. Same seasons, seats,
repeats and pass mark. It has been checked on lineup strength at price in one
repeat of 2019 and 2023, not on title odds. Because it came second, a pass
would be a lead, not a confirmation.

## Injury forecast design, 29 December 2026

Frozen before scoring. The forecast yardstick says ADP falls once forecasts
explain about 25% more of their remaining error. Can injury history supply any
of that?

**Data.** Last season's reports, reserve lists and snap counts, all known
before the draft. Groups: games missed (one and two years back, weeks
listed, season ended hurt), injury type (soft tissue, knee/foot/Achilles,
head), workload (games under half the usual snaps, scoring rate without
them). A fourth group, on a reserve list in Week 1, can postdate the draft
by a few days, so it is reported apart and cannot pass. Snap counts start
in 2012, so workload is blank for the 2010–2012 training years.

**Test.** Add each group to the position ridge that forecasts weeks played
and points per game, trained only on earlier seasons, scored on 2013–2025
for players with an ADP under 175. The measure is the share of the base
model's squared error removed, for weeks, scoring rate and season points.
Primary: the three history groups together, on season points. **They help if
the t interval over 13 seasons is above zero, and matter if they remove at
least 5%.** Boosted trees with and without them check for interactions.

**Ceiling.** Draft with perfect knowledge of weeks played alone, then of
scoring rate alone, first seed, 13 seasons. This is what a perfect injury
forecast would be worth. It needs the future and is not a policy.

**Changed after a first look at the forecast table.** The Week 1 reserve
group had read final statuses in 2013–2015 (see above) and looked useful.
It now needs a clean file and a missed first game, and is scored on
2018–2025 only. The three history groups are unchanged.

## Looser opponents, 29 December 2026

Frozen after the longer replay was scored and before this run. Three real
Yahoo drafts from the owner's league, 2023–2025 and 12 teams each, put the
top 120 players 10.1 spots from ADP on average, rank correlation 0.95. The
longer replay's opponents miss by about 3. So scale each room's distance
from the average price by four, which gives 10.3. Only draft behavior set
this number, not results.

Rerun ADP, title search, two-pick and the three nearby-player rules on
2013–2025, first seed. These seasons are already scored, so this is a
robustness check: does any gain survive or change sign when more value
falls? It cannot pass a strategy on its own.

### Reproduce the longer replay

`ffc` holds one saved Fantasy Football Calculator PPR file per year,
2010–2025, named `2010.json` and so on. `work` is the 2022–25 weekly folder
from [the full draft](#reproduce-the-full-draft). data/raw needs nflverse
play-by-play from 2008, and rosters, injuries, player stats and
opportunity files from 2009. About 45 minutes on four cores.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 STREAMER_CREDIT_FREE=1
py=.venv/bin/python; out=$(mktemp -d)
$py scripts/early_seasons.py "$work" "$out/w16"
$py scripts/early_seasons.py "$out/w16" "$out/w13" --first 2013 --last 2015
$py scripts/long_replay.py "$ffc" data/raw "$out/w13" "$out/all.csv"
$py scripts/long_replay.py "$ffc" data/raw "$out/w13" "$out/loose.csv" --reps 0 --spread 4 \
  --policies adp position+confirm pair local_player local_equal guarded
$py scripts/injury_forecast.py forecast "$ffc" data/raw "$out/injury.csv"
$py scripts/injury_forecast.py ceiling "$ffc" data/raw "$out/w13" "$out/ceiling.csv"
$py scripts/draft_scoring_market.py grade "$out/all.csv" --output "$out/summary.csv"
```

[Results](DECISIONS.md#thirteen-season-draft-replay-29-december-2026).

## Points-per-game forecast design, 29 December 2026

Frozen before scoring. Points per game is where perfect knowledge is worth
most, so add what is known before the draft to the position ridge that
forecasts it. Groups: last season's luck (points and touchdowns against
expected), trend (Weeks 10–17 against the season, and against the year
before), role (changed team, share of the team's chances, chances vacated by
departed players), teammates (prices of same-position teammates and of the
quarterback), youth (rookie by price, second and third year). Teams come from
Week 1 rosters, which match the games played in every season.

Same players, seasons, walk-forward training and error measure as the injury
study. Weeks played stays the base forecast. **Primary: all five groups
together, on points per game. They help if the 13-season interval is above
zero and matter if they remove at least 5%.** Then, and only then, replay
drafts with them. Groups alone, training on listed players only, and boosted
trees are secondary. Eight are compared, so one pass by luck is plausible.

Run `scripts/rate_forecast.py "$ffc" data/raw rate.csv` with the longer
replay's inputs, plus opportunity and player stats files from 2008. It takes
about 30 seconds. [Results](DECISIONS.md#points-per-game-forecasts-before-the-draft-29-december-2026).

## August price move design, 29 December 2026

Frozen before any result was joined to a move (player matching was checked
first). Do players who rose in August beat their final draft price, because
the price is slow to take in news? If so, riser status could improve on ADP.

**Data.** Dated ADP is not saved for past years. Weekly expert full-PPR rankings
are, from 2019 (a public copy in `dynastyprocess/data`), so moves are expert
moves. The price is the replay's average from the last days before kickoff.
Players: the top 150 by price, about 140 a season, 2019–2025. Each signal is
a log ratio. The last list falls within two days of the price.

- `month`: rise over the last four weeks. **Primary.**
- `fortnight`: rise over the last two weeks (three in 2020).
- `gap`: how much higher the final expert rank is than the price.
- `all`: the three together.

**Test.** Points through Week 17 (mean of both leagues' scoring) minus the
points the price implies from earlier seasons, centred within season and
position. Slopes are learned on the other six seasons.

- **Matters:** removes at least 5% of the remaining error, with the seven-season
  interval above zero. Then replay drafts with it.
- **Lead:** a slope interval clear of zero with the same sign in at least six of
  seven seasons.
- Early and late rounds, and pricing by expert rank, are secondary.
- **Untouched check:** 2026 through Week 16, priced by final expert rank, with
  slopes learned on 2019–2025.

```sh
python scripts/price_moves.py <dynastyprocess/data/files> "$ffc" data/raw moves.csv
```

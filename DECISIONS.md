# Decisions

## Full draft market replay, 20 December 2026

[Design and commands](DRAFT.md#full-draft-market-design) ·
[Primary](reports/full_draft_primary.csv) ·
[Two additional seeds](reports/full_draft_additional.csv) ·
[Combined by season, format and opponent weight](reports/full_draft_summary.csv) ·
[Simulated seats](reports/full_draft_seats.csv)

### How to read this study

Each scenario has four drafts. One manager changes policy. The other
managers keep their preferences but react to earlier selections and
their remaining requirements. Repeat for every seat, both market
settings and both formats in each season. Reference choices and
schedules are seeded. The two settings reuse the same sampled orders.
The seed check repeats the complete comparison so seed zero can be
verified against the original run. Shared NFL outcomes and shared
markets mean these are not independent observations of title odds.

The 12-team Sleeper reference orders are the source of player eligibility
and market prices for both synthetic formats. The benchmark follows
mean pick across all reference boards, counting missing and late picks
at 181. Ties use player ID. Opponents weight a sampled reference board
35% or 65%, giving the remaining weight to mean pick. Each opponent
balances their own roster, including a penalty for backups. The focal
ADP manager uses only hard requirements and caps. Scarcity simulates
the intervening opponents with those depth adjustments and public ADP,
holding the current pick open so it estimates what survives a pass.
Blend uses the market study's full-PPR RB/WR forecast after choosing a
position. If the leader has no projection, retain market order.

The skill limits are 1–2 QB, 2–6 RB, 2–6 WR and 1–2 TE, leaving enough
players to fill one ESPN or two Yahoo FLEX slots. D/ST and K occupy
the last two rounds for all managers. K is a team proxy based on July
listings, taking the earliest price for multiple kickers per team in
each reference draft. Drafted units start Week 1. All teams then stream
weekly in reverse standings order. Coverage and rolling waiver upgrades
start in Week 2. Use the existing weekly projections to start players,
then bank historical points, with 14 regular weeks and a six-team
playoff through Week 17. Yahoo reseeds. No trades.

These are retrospective experiments. Reference drafts may include
later news, and market prices do not represent either platform's
historical ranks. This design cannot price early unit picks or measure
the effects of retaining units. Exclude ambiguous positions and missing
identity or club mappings (0, 5, 6 and 18 reference IDs by season).
The unmatched column counts drafted skill players across the entire
room without a weekly projection all season. The engine retains absent
players as stubs. Other limitations from the preceding championship
work include status timing, closing lines and missing scores as zero.
No 2026 results, personal draft data or platform transactions enter
these simulations.

### Decision

Keep ADP as the benchmark. No alternative passed. No live policy or
ranking change. In 576 paired scenarios (2,304 focal team-seasons)
only the Yahoo blend beat ADP on total titles, by one. It lost in two
years and depended on opponent behavior. It won 7 versus 14 titles at
35% reference weight and 25 versus 17 at 65%. It also lost 32 playoff
berths. No candidate has demonstrated a robust title advantage.

| Format and season | Scenarios per policy | ADP titles | Roster | Scarcity | Blend |
|---|---:|---:|---:|---:|---:|
| ESPN 2022 | 60 | 8 | 5 | 5 | 7 |
| ESPN 2023 | 60 | 7 | 11 | 9 | 8 |
| ESPN 2024 | 60 | 10 | 7 | 6 | 2 |
| ESPN 2025 | 60 | 7 | 4 | 10 | 7 |
| ESPN all | 240 | 32 | 27 | 30 | 24 |
| Yahoo 2022 | 84 | 7 | 7 | 8 | 10 |
| Yahoo 2023 | 84 | 11 | 5 | 6 | 8 |
| Yahoo 2024 | 84 | 2 | 4 | 8 | 7 |
| Yahoo 2025 | 84 | 11 | 3 | 8 | 7 |
| Yahoo all | 336 | 31 | 19 | 30 | 32 |

| Format and policy | Wins | Points | Playoffs | Byes | Finals | Titles gained / lost vs ADP |
|---|---:|---:|---:|---:|---:|---:|
| ESPN ADP | 7.17 | 1713.2 | 155 | 53 | 48 | — |
| ESPN roster | 7.19 | 1711.5 | 155 | 63 | 59 | 22 / 27 |
| ESPN scarcity | 7.11 | 1713.9 | 147 | 58 | 51 | 17 / 19 |
| ESPN blend | 6.85 | 1690.2 | 138 | 42 | 54 | 19 / 27 |
| Yahoo ADP | 7.40 | 1745.9 | 178 | 60 | 65 | — |
| Yahoo roster | 7.13 | 1729.2 | 159 | 51 | 49 | 15 / 27 |
| Yahoo scarcity | 7.24 | 1740.5 | 165 | 61 | 51 | 25 / 26 |
| Yahoo blend | 6.94 | 1708.4 | 146 | 41 | 51 | 26 / 25 |

Wins and regular-season points are averages. Other columns count
simulated seasons. In the primary ESPN run the blend led 10–7 in
titles. On the two additional seeds it trailed 14–25. For Yahoo the
corresponding counts were 12–10 then 20–21. The full repeat reproduced
every primary seat result. More seeds address simulation variation only.
Get verified platform boards and test on new seasons before adoption.

## Market replay, 20 December 2026

[Design and commands](DRAFT.md#market-replay-design) ·
[Projection and interval scores](reports/market_projections.csv) ·
[Survival](reports/market_survival.csv) ·
[Pairs and exclusions](reports/market_pairs.csv)

**Research only.** Player-specific availability and market-informed
scoring improved in each season. The price of waiting helped relative
to the blended board but trailed simply following average draft position
(ADP). No live, simulation or championship policy change.

The public Sleeper data have no start times. Neither public API domain
was accessible. The existing hash split reserves 379 reference rooms
across 2022–25 and leaves 780 test rooms with eligible decisions.
Use earlier seasons for training and independent same-year reference
rooms for market features. Their dates may be later than evaluation
drafts. Shared news, repeated leagues and same-year outcomes limit
independence. No verified platform default ranks were available.
The fallback is ADP order, so default rank effects remain untested.
Do not transfer these estimates to ESPN or Yahoo.

### Player quality and next-turn availability

Use the role study universe. Count each reference room once, censor
selections beyond 180 and undrafted players at 181 and measure frequency
through 180. Fit the same ridge by position and scoring rate on earlier
years. Full PPR MAE below uses one row per player-season. Nominal 80%
intervals use prior forward residuals since 2021. Overall mean width
was 93.88 points. Coverage among the 187 top-60 ADP players was only
74.9%, including 61.2% in 2025. The intervals are too optimistic there.

| Season | Players | Role MAE | Blend MAE | Coverage | RB Brier pooled → player | WR Brier pooled → player |
|---|---:|---:|---:|---:|---:|---:|
| 2022 | 433 | 37.82 | 32.45 | 83.4% | .1627 → .1044 | .0670 → .0564 |
| 2023 | 417 | 34.86 | 33.06 | 79.4% | .1527 → .1056 | .1577 → .1359 |
| 2024 | 397 | 38.71 | 36.52 | 75.1% | .2286 → .0967 | .0887 → .0843 |
| 2025 | 395 | 35.99 | 34.84 | 79.5% | .1736 → .1213 | .1381 → .1225 |
| Overall | 1642 | 36.84 | 34.16 | 79.4% | .1842 → .1073 | .1136 → .1011 |

At each eligible R4 pick, evaluate the top four remaining blended
players per position except the actual pick. Pool within position by
ADP order (1–12, 13–24, 25–36, 37–60, later) at that exact snake gap.
A zero gap guarantees survival. Otherwise shrink individual counts
toward the pool by five observations. Average Brier within room then
across rooms. The 17,242 RB and 17,470 WR observations involve only
49 and 46 players respectively. Giving each player equal weight still
improved all eight position-years. Overall RB Brier went from .1932
to .1519 and WR from .1459 to .1299. Player forecasts still overstated
survival by 2.7 and 2.4 percentage points.

### Logged two-pick comparison

Each method selects one RB and one WR. Higher first uses the named
board, lower uses the estimated tenth percentile, wait uses the larger
expected loss of blended points by waiting. Keep the fourth player as
a floor. Use only the observed opponent gap, assuming blocked opponents
substitute outside tracked lists. Of 4,591 turns, exclude 3,023 with
the actual pick in any tracked list then 472 with exhausted alternatives.
This selected subset has 1,096 decisions in 558 rooms. Equal-room
means below are realized seasonal points per pair.

| Season | Turns | Role | ADP | Blend | Lower | Wait |
|---|---:|---:|---:|---:|---:|---:|
| 2022 | 239 | 370.20 | 361.74 | 290.80 | 222.94 | 284.88 |
| 2023 | 231 | 253.48 | 383.44 | 387.59 | 447.80 | 414.90 |
| 2024 | 371 | 342.15 | 391.95 | 401.65 | 203.24 | 403.80 |
| 2025 | 255 | 102.14 | 307.78 | 164.46 | 270.62 | 173.65 |
| Overall | 1096 | 269.49 | 362.85 | 316.35 | 275.87 | 323.88 |

The inverse sum of squared first-pick shares was 5.0 for role, 33.1
for ADP, 7.4 for blend and 12.7 for wait. These measure concentration,
not independent trials. Deleting all decisions involving one player
on either path and reweighting remaining rooms gave +0.32 to +11.19
for wait versus blend (overall +7.53). Each annual range crossed zero.
ADP versus role ranged from +55.97 to +108.91. Changes in who is
available and the heavy exclusions prevent causal interpretation.
Next collect dated market snapshots and actual room starts, and compare
against ADP on full boards with reactive opponents.

## Preseason roles and availability, 20 December 2026

[Design and commands](DRAFT.md#role-and-availability-study-design) ·
[All scores and ablations](reports/role_scores.csv) ·
[Depth](reports/role_depth.csv) · [Replay](reports/role_replay.csv) ·
[Paired results](reports/role_paired.csv) · [Concentration](reports/role_concentration.csv)

**No live change.** July listings and relative workload improved season
scoring projections. The new board lost in three of four draft seasons.
The concentrated decisions make a room-level standard error a poor
measure of how much evidence we have across different players.

### Evidence and limits

Use the preceding preseason model and its expanding seasons, with the
same 1,642 player-seasons. The July team files were committed on July
31, 29, 28, 27, 25 and 24 ET in 2020 through 2025 respectively.
The 2019 training cohort has no snapshot. Match unique IDs and omit
conflicting links. FA* is unknown. Of 1,642 test rows, five lacked a
usable listing. There were 144 listed free agents, 291 changes from
the last prior team and 265 changes without a matched trade. A team
listing can lag news. Changes do not prove free-agent contracts.
The public boards still lack verified start times.

Prior usage ranks and the change in weekly opportunities from Weeks
1–12 to 13–17 proxy for role. Competition includes prior carries and
targets of other backs or receivers at the same position, incoming
draft capital and opportunities of players listed elsewhere or FA.
The late health group uses prior Weeks 14–17 Out and RES/PUP weeks
(315 exposed). The roster files show no explicit prior SUS weeks for
the held-out RB/WR cohort. Changes in fit when removing that column
come from training rows. **Suspension effects are untestable.** The
transaction archives were inaccessible. No complete dated record of
summer injuries, suspensions or recoveries was available. Do not read
the resulting forecasts as verified eligibility.

### Out-of-season forecasts

Each cell shows previous features → expanded features. Score points,
carries plus targets and weeks with an offensive snap by mean absolute
error. Score any offensive snap by Brier. Lower is better. The latter
three are separate fits using the two feature sets. They do not multiply
the points projection. Require complete snap team-game counts and unique
PFR mappings. A missing player in a covered feed gets zero recorded
offensive snaps. Weeks are through Week 17 and capped at 16.

| Year | N | PPR | Volume | Weeks | Any snap |
|---|---:|---:|---:|---:|---:|
| 2022 | 433 | 39.14 → 37.82 | 32.95 → 31.94 | 4.43 → 4.15 | .1403 → .1230 |
| 2023 | 417 | 35.86 → 34.86 | 29.61 → 28.63 | 4.39 → 4.09 | .1319 → .1199 |
| 2024 | 397 | 38.98 → 38.71 | 31.03 → 31.35 | 4.24 → 4.10 | .1142 → .1080 |
| 2025 | 395 | 36.35 → 35.99 | 29.44 → 28.98 | 4.41 → 4.17 | .1309 → .1161 |
| Overall | 1642 | 37.60 → 36.84 | 30.79 → 30.25 | 4.37 → 4.13 | .1296 → .1169 |

Removing listings raised PPR error by 0.685 (helped all four years)
and removing role raised it by 0.260 (helped three). Competition added
only 0.045 of improvement with two losses. Late health worsened error
by 0.059 with four losses. Listings passed all four outcome screens,
role passed points, volume and weeks, competition passed weeks and
any snap. Health passed none. Among free agents, PPR error fell from
21.29 to 11.74. Among prior top-36 players at each position, it fell
from 62.37 to 62.07. Rookie error rose from 41.07 to 41.67.

The separate nflverse depth snapshot at 3:16 am ET August 25, 2025
covered all 32 clubs. The top 32 backs averaged 229 opportunities
against 207 forecast. The 47 at rank four or later averaged 16
against 29 forecast. The 32 top receivers averaged 98 against 100.
Forty candidates had unknown rank. This is descriptive evidence from
one year. No August 25 inputs entered August 1 predictions.

### Two-pick consequences

Same R4 decisions in 1,158 public rooms. Compare full boards under
both higher-projected-first and availability-aware rules. The logged
sensitivity uses only the common observable turns for both boards.
Differences are new minus previous seasonal points for the pair.

| Year | Turns | Higher first | Timing rule | Logged higher first | Most frequent first pick |
|---|---:|---:|---:|---:|---:|
| 2022 | 1079 | +30.94 | +34.21 | +33.84 | 738 |
| 2023 | 1470 | −22.38 | −14.51 | −40.46 | 872 |
| 2024 | 2346 | −18.41 | −15.68 | −43.62 | 2257 |
| 2025 | 1955 | −10.09 | −10.36 | −5.37 | 1932 |
| Overall | 6850 | −7.84 | −4.77 | −17.60 | |

Only 4,086 turns qualified for both logged boards. Removing the most
common new higher-first choice each year left 341, 598, 89 and 23 turns
respectively. The differences remained +72.79, −19.49, −8.38 and −14.47.
The timing rule beat higher first by 1.55 on the new simulated board but
lost twice. Its logged advantage of 11.29 uses a selected subset.
No championship effects tested. Obtain time-stamped health, eligibility,
actual room dates and market rankings before attempting live integration.

## Preseason projections, 20 December 2026

[Design and reproduction](DRAFT.md#preseason-projection-experiment) ·
[All MAE, RMSE and subgroup rows](reports/preseason_scores.csv) ·
[Replay and availability](reports/preseason_replay.csv) ·
[Paired board comparison](reports/preseason_paired.csv)

**Keep for research.** Projections improved in every season. Rookie
capital, usage and age each helped in all four years. The timing rule
still lost overall, and draft results depended heavily on 2024. No
production or title-model change. No model was refitted after inspection.

### Points through Week 17

One observation per eligible RB or WR season, full PPR. Lower mean
absolute error is better. Each removal compares to the full specification.
The last column counts seasons in which including the group hurt MAE.

| Model | 2022 | 2023 | 2024 | 2025 | All | Worse |
|---|---:|---:|---:|---:|---:|---:|
| Prior, zero for rookies | 42.087 | 42.746 | 44.023 | 43.463 | 43.053 | |
| Fitted prior and rookie indicator | 41.288 | 40.149 | 42.894 | 39.942 | 41.063 | |
| Full | 39.142 | 35.865 | 38.982 | 36.349 | 37.599 | |
| Remove rookie capital | 40.998 | 38.449 | 40.766 | 38.347 | 39.657 | 0 |
| Remove usage | 39.475 | 36.152 | 39.295 | 37.091 | 38.014 | 0 |
| Remove age | 39.302 | 35.904 | 39.275 | 36.384 | 37.731 | 0 |
| Remove experience | 39.100 | 35.955 | 38.877 | 36.109 | 37.528 | 3 |
| Remove efficiency | 38.876 | 35.674 | 38.916 | 36.461 | 37.492 | 3 |
| Remove trade | 39.004 | 35.898 | 38.956 | 36.482 | 37.597 | 2 |
| Remove vacated workload | 38.946 | 35.775 | 38.975 | 36.397 | 37.535 | 3 |
| Remove injuries | 39.061 | 36.103 | 39.080 | 36.001 | 37.578 | 2 |

Overall RMSE fell from 64.42 (prior) and 56.91 (fitted) to 53.22.
Injuries and vacated workload helped RMSE slightly but failed MAE.
Compared to fitted, MAE fell from 57.55 to 41.07 on 212 rookies,
38.62 to 37.09 on 1,430 veterans and 63.58 to 62.37 among the
288 prior top-36 RBs and WRs. Only 26 player-seasons involved matched
trades. There were 164 with recorded vacated volume and 606 with
prior injury flags. Sparse coverage limits conclusions.

All 2,047 completed regular-season games through Week 17 across
2018–25 had stats from both teams. No recorded stats counts as zero
season points, including players who never played again. This is a
scoring convention, not a claim of verified inactivity. Removing the
349 such labels from the evaluation leaves 1,293 cases with fitted
MAE 44.31 versus full 41.53. The narrower replay checks missing totals
separately against reserve and snap evidence.

Age uses birth year for veterans and reported draft age for rookies,
with a slope change at 27. Experience includes a second-year indicator.
Usage includes stat weeks, attempts, targets, opportunities per stat
week and late workload. Yardage rates add ten denominator opportunities.
Rookie capital is log(300 / overall selection). Trade features include
prior points interacted with a move. Vacancies count prior same-position
carries and targets of traded players matched to their last team.
The injury variables count prior Out and RES/PUP weeks. They miss
August injury news. Free-agent changes, undrafted rookies and veterans
without positive prior scoring are absent from the respective inputs.
Historical records can be revised. August 1 is a reconstructed scenario
and cannot establish availability at each undated fantasy draft.

### Draft consequences

Rerun the [two-pick design](DRAFT.md#two-pick-replay-design) with the
full preseason specification at each league's reception rate, rebuilding
rank hazards. Each row averages within room, then across rooms. Higher
first means choosing the higher projected scorer in R4. The two picks
always add one RB and one WR. The logged column compares higher first
across boards on their common observable subset.

| Year | Turns | Old higher first | New higher first | New timing | Timing minus higher | Logged board gain |
|---|---:|---:|---:|---:|---:|---:|
| 2022 | 1079 | 323.71 | 336.30 | 335.26 | −1.04 | +17.44 |
| 2023 | 1470 | 294.21 | 307.83 | 298.00 | −9.83 | −30.07 |
| 2024 | 2346 | 270.88 | 392.90 | 395.21 | +2.31 | +130.34 |
| 2025 | 1955 | 184.60 | 142.94 | 143.15 | +0.21 | −68.90 |
| All | 6850 | 260.78 | 292.29 | 290.76 | −1.53 | +18.14 |

Among 1,158 rooms the higher-first board change gained 31.51 simulated
pair points. Removing 2024 reversed it to −9.81. The 3,875 common logged
turns in 1,127 rooms reversed to −33.03 without 2024. Candidate identities
and calibrated rank hazards change together. Both checks reuse player
outcomes across rooms, so room standard errors understate uncertainty.
A player without scoring stats appeared in 1,751 candidate slots in
2025. Prior reserve flags cannot capture all preseason absences.

On the new board survival Brier improved from .2412 to .2288 for RB
and .2344 to .2217 for WR relative to seat history. Both lost twice.
Top remaining RB survival was predicted at 70.8% versus 53.0% observed.
Do not promote either forecast or the timing adjustment. Obtain dated
availability, platform ranks and actual room times before further tests.
No postseason or championship outcomes were measured.

## Two-pick draft replay, 20 December 2026

[Design and commands](DRAFT.md#two-pick-replay-design) ·
[Aggregate grades, all baselines and room standard errors](reports/draft_pick_replay.csv)

**Reject the timing rule on this board.** It lost to taking the higher
prior scorer first in every season. No draft, lineup or title change.
The public boards lack verified start times and the public timestamp
lookup was unavailable. The experiment isolates a specific timing choice
with a stale board. It cannot measure the return on using accurate
preseason projections.

Of 1,159 audited 12-team rooms in 2022–25, 1,158 had an eligible turn.
In R4, with one RB and at least one WR through R3, take the top remaining
RB then a WR next turn or vice versa. Remove all earlier picks. Rank by
positive previous-year Weeks 1–17 fantasy points plus league reception
credit, using unique prior roster ID and position mappings. No rookies,
injury updates, retirements or full custom scoring. Actual points are
also through Week 17. No lineup optimization or replacement credits.
A missing stat total in 1,815 repeated candidate slots in 2025 was scored
zero after checking reserve listings in 16 weeks and no offensive snaps.
The script stops on unresolved absences.

Train the needs model on all earlier public seasons. Intervening managers
pick twice, updating their own needs. They ignore the focal team's pick,
so both paths share 256 draws of position demand. For each position,
estimate the chance of taking each remaining rank 1–3 or deeper from
earlier R4–5 picks since 2021, with one pseudocount per bucket. Move
ranks up after each removal. Approximate exhaustion of the first three
with the fourth player's value, even if he too might be taken. Choose
the larger projected drop from waiting, breaking ties toward RB.
Use realized player points only to grade both paths under these same
probabilities. This is model-dependent. In the separate logged check
exclude actual focal picks inside either top four and exhausted lists.
Remove intervening opponents' recorded selections from the waiting list.
This assumes a blocked pick is replaced outside that list and ignores
any further adaptation. The resulting subset is selected.

Average within each room then across rooms. Delta is the policy's
two-player seasonal points minus higher prior points first.

| Year | Turns | Higher first | Timing | Delta | Logged turns | Logged delta |
|---|---:|---:|---:|---:|---:|---:|
| 2022 | 1079 | 323.71 | 311.95 | −11.75 | 887 | −3.31 |
| 2023 | 1470 | 294.21 | 294.15 | −0.07 | 1195 | −23.79 |
| 2024 | 2346 | 270.88 | 263.88 | −7.00 | 1428 | −0.55 |
| 2025 | 1955 | 184.60 | 176.64 | −7.96 | 1132 | −26.49 |
| All | 6850 | 260.78 | 254.13 | −6.65 | 4642 | −13.48 |

The rule changed the order 52.3% of the time. Always taking WR first
scored 264.82 in simulation versus 247.50 for RB first. Logged results
reversed that ordering (237.42 vs 252.45). Neither supports a fixed rule.
Room standard errors ignore common player outcomes and repeated managers.

### Survival to the next turn

For each position's best remaining player, omit turns where the actual
manager took him. Score against the real gap before R5. Compare Brier
(lower wins) to prior observed survival by position and seat with one
pseudocount per outcome. Rows cover 6,545 RB and 6,569 WR forecasts.

| Year | RB baseline | RB model | WR baseline | WR model |
|---|---:|---:|---:|---:|
| 2022 | .1575 | .1712 | .1794 | .1884 |
| 2023 | .2135 | .1780 | .1977 | .1672 |
| 2024 | .0613 | .0815 | .2425 | .1694 |
| 2025 | .4695 | .4348 | .2089 | .2001 |
| All | .2292 | .2203 | .2116 | .1813 |

RB deteriorated twice. WR passed the numerical screen, but the
opportunity-cost policy failed and calibration varied markedly. In 2025
the leading RB survived 35.6% against a forecast of 85.7%. A stale
leader can recur across hundreds of rooms. Require timestamped player
projections, actual eligibility and platform ranks before revisiting.

## Draft construction, 20 December 2026

[Design and commands](DRAFT.md#draft-construction-study-design) ·
[Coverage](reports/construction_coverage.csv) ·
[All contrasts and splits](reports/construction_contrasts.csv) ·
[Exact rounds](reports/construction_timing.csv) ·
[RB/WR combinations](reports/construction_allocations.csv) ·
[Forward tests](reports/construction_forward.csv)

**Decision.** Keep draft recommendations and simulation unchanged.
Prioritize testing the cost of passing on a second RB, waiting on TE and
saving K for the end against players actually available at each turn.
These data measure regular-season scoring. They cannot establish a
championship advantage, isolate the effect of the draft from subsequent
management or quantify the value of a specific player falling to a pick.

### What was compared

The preceding public data audit retained 1,358 12-team Sleeper snake rooms
from 2018–25, with one starting QB, one TE, no superflex or TE premium.
All 16,296 team-seasons enter the panel. Pairwise estimates use only
rooms with both strategies, with fixed effects for room and draft seat.
Each row compares the named choice to the reference. The primary outcome
is the source's standardized points within a room. The secondary one is
the difference in the percentage of teams finishing top six in points.
Each interval is a normal 95% interval clustered by room. Repeated managers,
common NFL outcomes across rooms and multiple comparisons can make these
intervals optimistic. The four recent columns give the points difference
in standard deviations for that season. All recent comparisons below met
the predeclared size thresholds. These are annual checks of fixed groups.
Only the allocation experiment below learns choices from prior seasons.

| Choice vs reference | Teams vs ref | Rooms | Points z | Top six, pp [95%] | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Zero vs two RB by R5 | 562 / 2544 | 458 | −.252 | −10.61 [−15.31, −5.90] | +.197 | +.055 | −.397 | −.439 |
| Hero vs two | 2399 / 6786 | 1106 | −.125 | −6.00 [−8.58, −3.42] | +.090 | −.105 | −.245 | −.069 |
| One delayed vs two | 1684 / 5735 | 951 | −.090 | −2.70 [−5.70, +.30] | +.249 | +.020 | −.100 | −.361 |
| Three or more vs two | 2999 / 7586 | 1225 | +.007 | −.72 [−3.05, +1.61] | −.113 | −.042 | +.205 | −.000 |
| QB R1–4 vs R5–8 | 5874 / 6691 | 1348 | −.032 | −.96 [−2.90, +.98] | +.082 | +.015 | +.083 | −.195 |
| QB R9+ vs R5–8 | 3608 / 6209 | 1279 | +.041 | +1.04 [−1.21, +3.29] | −.220 | +.105 | +.147 | +.144 |
| TE R1–4 vs R5–8 | 4692 / 7627 | 1356 | +.027 | −.13 [−2.06, +1.81] | +.091 | −.035 | −.101 | +.186 |
| TE R9+ vs R5–8 | 3926 / 7428 | 1332 | +.101 | +3.16 [+1.08, +5.25] | −.034 | +.136 | +.072 | +.171 |
| D/ST earlier vs final two | 5723 / 4963 | 938 | −.072 | −2.79 [−5.08, −.49] | +.002 | +.001 | −.045 | −.193 |
| D/ST skip vs final two | 587 / 2338 | 435 | +.120 | +5.06 [+.17, +9.95] | +.137 | +.165 | +.033 | +.189 |
| K earlier vs final two | 3672 / 3272 | 621 | −.098 | −3.09 [−5.92, −.27] | +.012 | −.112 | −.137 | −.114 |
| K skip vs final two | 512 / 1758 | 339 | +.098 | +5.69 [+.31, +11.07] | −.048 | +.033 | +.005 | +.258 |
| QB with WR/TE vs without | 5605 / 10332 | 1346 | +.022 | +.38 [−1.40, +2.17] | +.017 | −.002 | −.017 | +.071 |
| QB with WR vs without | 4481 / 11194 | 1320 | −.006 | −.46 [−2.33, +1.42] | −.026 | +.019 | −.054 | −.018 |
| Same-club RB pair vs without | 2147 / 10205 | 1069 | +.024 | +.96 [−1.56, +3.49] | +.087 | −.098 | −.025 | +.116 |

### How much carries over

* On primary points, two RBs over Hero, late TE over middle TE, final-two
  K over earlier K and skipping D/ST over final-two D/ST cleared the
  research screen in the favorable direction. Zero RB actually led two
  RBs in 2022 and 2023. Hero means exactly one back through R5 taken in
  R1–2. The delayed group took its only back in R3–5.
* Hero trailed by 7.9, 3.4 and 6.6 percentage points from seats 1–4,
  5–8 and 9–12. Zero trailed by 7.5, 0.7 and 20.8. Zero trailed by
  12.1 in full PPR and 5.2 in half. Late QB was +2.1 in four-point
  passing TD rooms and −1.5 in six-point rooms. These exploratory
  splits do not establish interactions. Sparse rows lack intervals.
  Blank effects mean no identifiable comparison.
* Absorbing each of the first two picks by player and season
  (`player_adjusted`) left Hero at −5.33 pp and late TE at +1.85 pp.
  Skipping D/ST fell to +1.54 pp with an interval crossing zero on both
  metrics. Skipping K already missed the overall points screen.
  At least nine teams had to draft the unit to include its room.
  Skips may identify active managers or different lineup requirements.
  Never assume that a skip is legal.
* A further exploratory check (`same_player`) controls for the first
  player drafted at that position by season. Early and late QB changed
  to −9.23 and +4.57 pp versus middle. Early and late TE were −6.85 and
  +5.88 pp. Reaching may be costly, but even a fixed player's price can
  change with injury news and draft date. Waiting risks losing the player.
  The exact-round file compares first QB and TE to R7 and counts K and
  D/ST rounds backward with 1 denoting the final round.
* Week 1 NFL teams matched 227,788 of 228,821 skill picks (99.55%).
  Pair comparisons exclude unknowns and require a possible pair.
  The first QB and first two RB definitions, opportunity controls and
  three-round RB separation are in the design. Week 1 teammates do
  not establish the draft-day depth chart. No clear scoring benefit
  appeared for stacks or the handcuff proxy. Tail risk remains open.

### Round-by-round allocation

Each of 48 comparisons selected a cumulative RB/WR count from earlier
years only and evaluated it against other builds in the next year.
All had sufficient support. Descriptive allocation rows include at
least 30 teams and show raw top-six percentages and season/seat-adjusted
points. The forward file reports adjusted differences.

| Checkpoint | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|
| R1 choice and top-six difference, pp | RB −9.14 | WR +8.20 | WR +6.78 | WR −9.40 |
| R5 RB/WR and difference | 2/3 −.86 | 1/3 −.32 | 2/3 +3.19 | 2/3 +7.48 |
| R12 RB/WR and difference | 5/4 +5.22 | 5/4 +.19 | 5/6 +7.65 | 5/4 +4.16 |

Only R12 was positive on points in all four years. Each year's R12
interval included zero. The 2024 choice had just 47 matching teams.
Using independent winners as a single pick sequence would ignore
roster feasibility, player prices and the uncertainty of future picks.

## Public Sleeper drafts, 20 December 2026

[Source, usage and commands](DRAFT.md#public-draft-research) ·
[Audit](reports/public_draft_audit.csv) · [Position forecasts](reports/public_draft_forward.csv) ·
[Round counts](reports/public_draft_rounds.csv) · [Scoring](reports/public_draft_scoring.csv)

The public study lists 3,641 league-seasons, 2018–2025. Its primary
12-team redraft sample contains 1,422 complete boards, one required QB,
no superflex or keeper picks, at least one required TE and no TE premium.
Sequentially exclude 4 format mismatches (require one TE), 7 inconsistent
reception settings, 9 boards with unsupported positions, 42 with changing
seat-to-roster mappings and 2 with inconsistent outcome mapping.
Check unique league-seasons, exact snake order, one pick per player,
one roster per seat and duplicate board sequences. Retain 1,358 rooms,
16,296 team-seasons and 247,968 picks. All inputs remain local. This
sample cannot estimate a league-size effect. The scoring splits describe
settings that co-occur with roster and league differences. Backup counts
in the round report include every selection after a team's first at that
position. Triples count overlapping runs ending on the pick.

### Forecasting

For each test year fit the existing stage, needs and runs specifications
on every earlier public room, resetting history and roster counts at each
boundary. No player results or final standings enter the fit. Average
position log loss within each room then across rooms. Lower is better.

|Test season|Rooms|Picks|Stage|Needs|Runs|
|---|---:|---:|---:|---:|---:|
|2022|212|39,276|1.3673|1.2709|1.2707|
|2023|251|45,516|1.4224|1.3227|1.3205|
|2024|363|66,372|1.3943|1.3018|1.2994|
|2025|333|59,868|1.3982|1.2977|1.2964|
|All|1,159|211,032|1.3966|1.2995|1.2979|

Needs improved log loss and Brier in all four years. Recent runs had
a small log-loss benefit but worsened Brier versus needs in 2022 and
2025. Overall Brier was 0.71313, 0.68032 and 0.68027 respectively.

### Draft behavior and outcomes

[Market dispersion](reports/public_draft_market.csv). For 2022–25 reserve
roughly one third of rooms per year by draft ID hash for mean pick number.
Restrict to skill players drafted in at least half these rooms. Count
other room/player opportunities where at least twelve picks past that
average fit on the board. Of 126,010 opportunities, 15,717 went at least
12 picks early and 22,562 went at least 12 late or undrafted (5,863
undrafted). This is retrospective, with no verified order of drafts within
a year. Never use these averages as a pre-draft forecast.

[Raw groups](reports/public_draft_strategy.csv) ·
[Within-room contrasts](reports/public_draft_contrasts.csv).
Exactly one QB and one TE accounted for 3,115 team-seasons. In the
1,099 rooms also containing teams with multiple QBs and multiple TEs,
average the difference in group means equally across rooms. Single at
both positions was associated with +0.216 regular-season points standard
deviations and +8.64 percentage points in top-six scoring rate (95%
room bootstrap interval +5.75 to +11.27 points, 2,000 resamples).
Within-room gaps against depth only at QB or only at TE were +5.85
and +4.87 points respectively. One manager may recur across seasons.
These are exploratory comparisons selected after examining aggregate
outcomes. Manager skill, drafting from favorable seats and in-season
decisions could explain them. Top-six scoring is neither playoff
qualification nor a title. No causal claim.

### Transfer to the two 2026 rooms

[Scores and risk bins](reports/public_draft_transfer.csv) ·
[Simulation diagnostics](reports/public_draft_simulated.csv) ·
[Training matches](reports/public_draft_coverage.csv) ·
[Previous two-room comparison](reports/draft_opponent_scores.csv)

Fit all public years then repeat on 498 full-PPR rooms in which at least
one kicker and one defense were selected. This is a retrospective format
proxy, not a verified starting requirement. Neither 2026 room contributes
training data. Both have been examined in prior sessions. Their results
are diagnostics, not untouched validation.

Use the same fixed simulation settings and events as the two-room check.
Rank by previous-year regular-season PPR total. Pool rank counts across
rooms, resetting the candidate list each time. Of 228,821 public skill
picks, 192,382 match a normalized name and position on the prior board.
Rookies, name variants, inactive veterans and unobserved roles limit this
proxy. An initial run incorrectly opened 2025 for every prior year.
Discarded those availability estimates, parameterized the filename and
verified nonempty ranking and match coverage for all 32 season-position
cells. The original 2026 two-room reports reproduced byte for byte.

|Test|Needs training|Position loss|Demand loss|Player loss|Player Brier|
|---|---|---:|---:|---:|---:|
|ESPN|Other 2026 room|1.378298|0.343793|0.424293|0.135386|
|ESPN|All public|1.280129|0.284066|0.427862|0.136279|
|ESPN|PPR with units|1.236428|0.277576|0.418481|0.132872|
|Yahoo|Other 2026 room|1.405996|0.324910|0.504411|0.167429|
|Yahoo|All public|1.343253|0.269760|0.500922|0.167085|
|Yahoo|PPR with units|1.346770|0.285013|0.487771|0.161748|

Compared with the prior cross-room training, all-public training improved
position and demand in both, but worsened ESPN player loss. The format
subset improved both player metrics in both leagues. It predicted 346.5
selections against 330 observed in 1,620 ESPN opportunities, and 622.9
against 594 in 2,184 Yahoo opportunities. These are repeated windows,
not independent players. Keep the needs model as a research candidate.
Do not change live odds, the championship replay or draft policy.
Obtain dated boards, actual lineup settings, other league sizes and
permission for any intended commercial use before adoption.

## Opponent draft behavior, 20 December 2026

[Reproduce](DRAFT.md#opponent-behavior-and-availability) ·
[Scores, counts and calibration](reports/draft_opponent_scores.csv) ·
[Room distributions](reports/draft_opponent_rooms.csv)

One 2026 ESPN room (10 × 16) and one Yahoo room (14 × 15). Train on the
other entire room in each direction. These are retrospective transfer
checks. Both drafts were already studied, share the same NFL season and
have different rules. Neither direction establishes prospective accuracy.

Fit penalized multinomial probabilities over six positions. Five stages
cover rounds 1–3, 4–6, 7–9, remaining middle rounds and final three.
Stage intercept penalty 1. Shared slope penalty 4. Needs adds unfilled
position starters, count capped at three, and indicators for already holding
a QB/TE or DST/K of that position. Runs adds count of that position over
the previous four picks. No manager identifiers, individual preferences,
hard roster limits, remaining player quality or direct FLEX covariate.
Simulated rooms need not form legal final lineups.

Score next position before every pick. After each observed selection,
simulate 512 paths with updated seat holdings until the manager's next
pick. Skip final picks and automatic consecutive turns for grading.
Across 135 ESPN and 182 Yahoo gaps score whether at least 1, 2 and 3
players at each position go, using half-count smoothing. Counts and
players repeat across overlapping gaps. Score binary events with log
loss clipped to [0.000001,0.999999] and Brier. Position scores use
multiclass log loss and summed multiclass Brier.

No verified dated ADP. For an independent proxy rank the four skill
positions by positive 2025 regular-season PPR totals, omitting ambiguous
names. Match normalized name and position. Coverage 129/140 ESPN and
170/189 Yahoo skill picks. This omits rookies and can leave retired
players high. From training picks estimate the chance of selecting each
of the first three remaining ranks or another player, pooling positions
with add-one smoothing and 20 prior picks. Advance a player's rank when
someone ahead goes. Average survival over simulated demand. This assumes
constant rank probabilities. Score whether each current top-three player
goes before the next turn (1,620 and 2,184 player opportunities). Risk
bins in the CSV use lower bounds 0, 0.1, 0.25 and 0.5.

|Held out|Model|Position loss|Demand loss|Player loss|Player Brier|
|---|---|---:|---:|---:|---:|
|ESPN|Stage|1.496046|0.360363|0.428793|0.136274|
|ESPN|Needs|1.378298|0.343793|0.424293|0.135386|
|ESPN|Runs|1.377392|0.343556|0.424244|0.135388|
|Yahoo|Stage|1.506652|0.325953|0.505087|0.167406|
|Yahoo|Needs|1.405996|0.324910|0.504411|0.167429|
|Yahoo|Runs|1.406953|0.326155|0.505313|0.167688|

Across 2,048 simulated rooms per model, needs predicts 5.56 ESPN and
7.94 Yahoo teams drafting multiple QBs (seven observed in each), and
6.35 and 7.21 multiple TEs (seven and ten observed). The observed eight
later QB picks per league include third QBs. Yahoo WR count 78 exceeds
the simulated 10th–90th percentile range 62–75. First-pick statistics
use room length plus one for absence. Triples count overlapping windows.
The secondary run diagnostic conditions on the last two picks matching.
Adding runs improves that subset in both rooms but hurts Yahoo overall.
The backup diagnostics condition on holding at least one at that position.

Keep roster needs for further research. Defer the run effect and player
odds in production. Yahoo player Brier worsened slightly despite lower
log loss. Require more rooms, independent draft-day rankings and legal
roster simulation before revisiting championship comparisons.

## Paired draft replay, 20 December 2026

[Commands and board schema](DRAFT.md#paired-historical-replay) ·
[Full season tables](reports/draft_replay.csv) ·
[Simulated seat results](reports/draft_replay_seats.csv)

**Framework check only.** No verified preseason boards were available.
Reused the historical championship replay caches and their scoring checks.
The Week 1 proxy includes information unavailable at draft time. Weekly
status timing, closing lines, absent players treated as zero and the 2022
cancelled game further limit interpretation. No 2026 outcomes, private
draft files or live ranking changes. Two runs agreed on every outcome.

One simulated manager per room changes draft caps. Other managers respond
to the available pool with fixed lognormal valuation noise, sigma 0.15.
The baseline permits two QBs, two TEs, six RBs and six WRs. Limit only QB,
only TE or both to one. Fill starters plus seven ESPN or five Yahoo bench
slots (14 or 13 skill picks). The ESPN double restriction forces six RBs
and six WRs. D/ST and K stream separately for all teams every week, so
this cannot assess drafting them early. No trades. All managers start
the same projected lineup policy, with skill rosters either frozen or
subject to coverage and rolling upgrade claims after Week 1. Draft caps
expire after drafting. Same opponents, seeds and schedules within pairs.
Six playoff teams, two byes and Yahoo reseeding follow championship replay.

Every seat once per year, 2022–2025. Count unchanged boards in totals.
Of 96 paired rooms, every baseline focal team took two QBs, unlike the
supplied drafts. The TE restriction changed 24/40 ESPN and 31/56 Yahoo
boards. No drafted player lacked projections for the entire season.
Shared seasons and synthetic opponents preclude treating these as
independent historical draft rooms.

|Format|Skill waivers|Rooms|Base titles|One QB|One TE|One each|
|---|---|---:|---:|---:|---:|---:|
|ESPN|Off|40|4|3|1|3|
|ESPN|On|40|4|3|4|5|
|Yahoo|Off|56|4|8|4|8|
|Yahoo|On|56|6|9|5|10|

With waivers the one-each policy gained three titles and lost two versus
baseline in ESPN. It gained six and lost two in Yahoo. Yahoo annual net
changes were +1, +1, 0, +2. ESPN changes were +2, 0, −2, +1.
Defer all policy changes. Validate opponent pick distributions against
real rooms, import verified pre-draft valuations and test the frozen
policies prospectively. The 2026 retention comparisons study realized
starts on different teams and do not resolve these simulation biases.

## Draft retention and replacement value, 20 December 2026

The supplied ESPN recap and Yahoo PDF supersede the earlier missing-board
status. Private boards contain 160 and 210 unique platform IDs respectively.
Use a full checkout including history through 5e64630f and local 2026
nflverse player stats and schedule parquet caches. Supply private espn.csv
and yahoo.csv with season, platform, overall, round, seat, position and
platform_player_id. Seats start at one in first-round order. Keep these
files outside Git.

```sh
.venv/bin/python scripts/draft_retention.py ~/.streamer-drafts
.venv/bin/python scripts/draft_retention.py ~/.streamer-drafts --depth 5
```

Match each team to its unique largest drafted-roster overlap on the first
usable snapshot (minimum observed 14 ESPN, 10 Yahoo). All 24 matched
one-to-one. Held means present on the drafting team at the last saved
snapshot of that week. A reacquired player counts. Elsewhere and absent
cannot establish trades or drops. Starts are listed starter slots on the
drafting team in Weeks 3–14. Some snapshots precede final lineup lock.
Second and later selections at a position use 2+, even if promoted or
used at FLEX. Round bands end at 16 ESPN and 15 Yahoo.

Rescore matching player name and team on each league sheet, including
individual kickers. D/ST uses graded team history. Missing lines are
unresolved. For each start with data subtract the mean observed score
among the top three positive projected free agents at the same position
in the last usable snapshot before the week's first kickoff. Use ESPN
platform projections for both leagues since Yahoo lacks wire projections,
restricted to each league's own available pool. Require two scores without
substituting lower ranks. Yahoo Week 3 has no qualifying pregame snapshot.
Unobserved zeroes could bias this estimate. Waiver priority, roster
legality, byes, changing availability and actual replacement choices
are not simulated. FLEX opportunity cost can differ from same-position cost.

### Observed results

Wire N counts starts with both scores. Surplus totals include only these
comparisons. A dash indicates no comparison.


**ESPN**

|Group|Picks|Held W3|W8|W14|Any roster W14|Starts|Scored|Wire N|Surplus|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|DST|10|5|5|5|7|36|36|36|86.3|
|K|10|7|3|1|3|44|44|44|49.0|
|QB|10|9|7|6|6|55|55|55|302.5|
|QB2+|8|7|6|5|5|25|25|25|86.9|
|RB|49|42|33|32|40|221|219|219|1929.8|
|TE|10|10|9|9|10|62|62|62|246.4|
|TE2+|7|5|3|3|4|37|37|37|215.7|
|WR|56|50|39|33|43|261|257|257|1356.2|
|R1–4|40|40|39|38|38|337|334|334|2577.4|
|R5–8|40|38|28|24|31|178|177|177|845.3|
|R9–12|40|37|24|20|27|130|130|130|600.3|
|R13+|40|20|14|12|22|96|94|94|250.0|

**YAHOO**

|Group|Picks|Held W3|W8|W14|Any roster W14|Starts|Scored|Wire N|Surplus|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|DST|11|5|3|1|6|27|27|23|18.3|
|DST2+|1|1|0|0|1|1|1|0|—|
|K|9|8|2|1|6|38|38|30|40.0|
|QB|14|13|12|10|10|86|86|77|501.7|
|QB2+|8|4|4|3|6|27|27|25|196.4|
|RB|63|52|49|42|51|346|341|307|2074.9|
|TE|14|13|12|11|13|114|111|100|561.8|
|TE2+|12|10|9|4|7|63|63|57|127.5|
|WR|78|69|55|48|59|425|416|374|1947.2|
|R1–4|56|56|54|50|50|466|454|406|3123.3|
|R5–8|56|51|46|37|43|342|340|308|1485.3|
|R9–12|56|43|33|24|42|222|219|195|500.0|
|R13+|42|25|13|9|24|97|97|84|359.1|

### Opportunity cost diagnostic

Pair each pick in draft order with the next RB or WR taken by a different
team within one league round, without reusing alternatives within a group.
After observing repeats in the initial comparison, enforce uniqueness.
The alternatives earned starts on different rosters. These are descriptive
totals, not interchangeable player outcomes. Picks with no measured
contribution add nothing to the total. Gaps are first group minus RB/WR,
in fantasy points summed over observed starts. LOO removes one pair at
a time. The last column repeats the comparison with five wire options.

|League|Pick|Pairs|Starts vs alternative|Wire N vs alternative|Surplus vs alternative|Gap|LOO gap range|Five-option gap|
|---|---|---:|---|---|---|---:|---|---:|
|ESPN|QB2+|8|25 / 22|25 / 21|86.9 / 225.1|−138.2|−184.8 to 36.3|−145.0|
|ESPN|TE2+|7|37 / 11|37 / 11|215.7 / 68.8|146.9|62.7 to 182.7|147.3|
|ESPN|K|7|38 / 13|38 / 12|20.3 / 32.3|−12.0|−58.3 to 27.5|−26.2|
|ESPN|First DST|10|36 / 24|36 / 22|86.3 / 73.7|12.6|−10.6 to 82.0|−29.8|
|Yahoo|QB2+|8|27 / 19|25 / 16|196.4 / 37.0|159.4|71.2 to 178.9|147.9|
|Yahoo|TE2+|12|63 / 49|57 / 44|127.5 / 58.4|69.1|16.5 to 115.5|62.6|
|Yahoo|K|8|35 / 20|28 / 18|44.3 / 45.8|−1.5|−29.2 to 25.3|−17.4|
|Yahoo|First DST|11|27 / 12|23 / 10|18.3 / 4.0|14.3|0.7 to 25.7|−8.5|

No backup kickers were drafted. The only backup defense had no paired
start. Test TE depth and Yahoo QB depth in future paired replays. ESPN
QB depth depends on one pair. D/ST signs flip with wire depth. No title
effect, causal benefit or production change established by two rooms.

## Draft preservation audit, 20 December 2026

[Collection commands, source inventory and frozen evaluation plan](DRAFT.md).
No recommendations or forecasts changed. Full-history checkout through
`5e64630f`. Times below are ET. A snapshot is one revision of a weekly
league file, including repeated refreshes. A distinct roster is a seat and
sorted set of platform player IDs, ignoring lineup order.

|2026 evidence|ESPN|Yahoo|
|---|---:|---:|
|Weeks with files|1–15|3–15|
|Snapshot revisions|654|510|
|Team observations including partial reads|6,540|7,127|
|Revisions with missing teams|0|1|
|Further revisions with fewer players than starting slots on a roster|0|21|
|Remaining revisions|654|488|
|Distinct rosters on remaining revisions|255|304|
|First passing revision|Sep 2 4:58 AM, f04a07a5c|Sep 27 3:52 PM, 499df394d|
|Roster entries on that revision|163|218|
|Last observed|Dec 20 4:55 AM|Dec 20 4:56 AM|

No duplicated player IDs across roster entries within a passing snapshot.
The size check only flags obvious gaps. It cannot establish roster completeness.
The first passing snapshots have 163 and 96 non-null platform weekly projections
respectively and no ADP. Neither snapshot establishes original picks. Six
ESPN waiver events and no Yahoo waiver event file were present at the cutoff.
These observations do not establish full transaction or claim histories.

Private credentials absent locally. The public runner-script workflow has
no league access. Board fetch and pick recovery remain unverified. The local
export rejects incomplete boards. The archive excludes names and credentials
and is reproducible outside this public repository.

### Public full-PPR ADP availability

Fantasy Football Calculator, queried by year for 10 and 14 teams. Count
unique player IDs with finite positive ADP. Dates below are the provider's
sample windows. Missing means unverified. Changed counts compare numeric ADP
on shared IDs. This checks market coverage only. Neither query represents
platform-specific ESPN or Yahoo default rankings.

|Year|Window|10 teams|14 teams|Different / shared|
|---|---|---:|---:|---:|
|2016|09-01 to 09-02|188|188|0/188|
|2017|09-03 to 09-04|184|184|0/184|
|2018|09-01 to 09-04|197|197|0/197|
|2019|09-02 to 09-04|200|200|0/200|
|2020|08-30 to 09-01|203|203|0/203|
|2021|08-31 to 09-01|211|211|0/211|
|2022|09-03 to 09-04|157|157|0/157|
|2023|08-30 to 09-01|202|202|0/202|
|2024|08-31 to 09-01|205|205|0/205|
|2025|08-25 to 09-01|249|249|0/249|
|2026|09-08 to 09-15|193|193|0/193|

[Final audit run](https://github.com/devz0r/Streamers/actions/runs/50618711983)
on `8d1d8c42`. Rerun with `.venv/bin/python scripts/draft_market_audit.py`.
The runner reported aggregates via one check annotation after log access
failed and separate notices were truncated. Only the final paired run counts.

Treat these as one generic market. All values matched across team sizes.
The 2026 window starts after the first ESPN roster and extends into the
season. Exclude it from preseason inputs. Earlier years require evidence the
window ended before each draft. No historic ranks, player-level ADP files or
model gains are claimed. Prioritize timestamped boards from the old assistant.

## Injury push, 19 December 2026

Pages is static. Use one opt-in user timer and ntfy for native phone delivery.
Read advice and notifications at the same main SHA. Skip disabled, future,
six-hour-old and locked advice. Send the latest applicable phase on first
observation, then changed decisions, inactive checks and 30/10-minute reminders.
Persist acknowledged event hashes until lock. An ambiguous network timeout can
duplicate a push. A provider acknowledgement cannot prove phone receipt.

Extra refreshes default off. Require an active watch, a sync at least 15 minutes
old, time for the workflow and no busy run among the last ten main runs.
This bounds cost but cannot discover every new injury early. No model changes.

Run `.venv/bin/python -m pytest -q tests/test_injury_push.py` for simulated
delivery and dispatch. The read-only preview in the README saw one ESPN
decision and zero Yahoo decisions. Zero does not establish league health.

Every non-obvious choice made while building `streamer`, with the reasoning and
the evidence. Where a number was chosen, it was chosen by walk-forward backtest,
not by taste.

---

## Data

### nflreadpy, not nfl_data_py
`nfl_data_py`'s last release was 0.3.3 in **September 2024**. The nflverse
maintainers now publish **`nflreadpy`** (0.1.5, November 2025; Python 3.10+,
polars-backed), which is the actively maintained successor and reads the same
nflverse release artefacts. The brief said to check which is current, so:
`nflreadpy`. It is wrapped behind `streamer.data.nflverse` so a future swap
touches one module.

### Training window: 2021-2025
Five seasons, ~2,850 D/ST team-games and ~2,820 kicker-games. Going further back
crosses the 2020 empty-stadium season and the 17-game schedule change, and older
seasons are decayed to near-irrelevance by the recency weighting anyway.

### Three fallbacks for betting lines, not one
The weekly job must never hard-fail on a missing or rate-limited API key, so
`odds.fallback_order` walks: **The Odds API** → **`data/lines_week_N.csv`**
(hand-entered) → **nflverse schedule closing lines** → **last cached pull**.
The third of these was a genuine find: nflverse ships `spread_line`/`total_line`
for *upcoming* games, so even a completely key-less install produces real Vegas
numbers. Whatever source was used is recorded per game and flagged on the
published page.

### Sign conventions
A sportsbook prints the home favourite as `-3.5`; nflverse stores that as
`+3.5`. Everything internally uses the nflverse convention (`team_spread`
positive = this team favoured), and the manual CSV reader flips the sign on the
way in so the file can be typed the way a book displays it.

### Weather is manual-or-neutral by design
No free weather API is reliable and key-free enough to hang an automated weekly
job on. Historical rows train on the observed `temp`/`wind` nflverse ships on
the schedule; upcoming games use `data/weather_week_N.csv` if present, else
neutral. Domes and closed roofs are forced to neutral automatically regardless
of what any CSV claims. Wind is the only weather variable modelled, because it
is the only one with a robust published effect on field goals.

---

## Scoring

### Two profiles, not a scoring "mode"
ESPN and Yahoo differ in ways that reach past arithmetic into the model, so a
profile owns the league size *and* both scoring sheets, and each keeps its own
trained state under `results/<profile>/`. Sharing a fitted model between them
would be wrong: ESPN pays 2.5 for a sack against Yahoo's 1 and adds a
yards-allowed ladder, which changes what the D/ST target *is*, not just its
scale. The raw nflverse cache is shared, because play-by-play does not depend
on scoring.

Both profiles were re-tuned and re-validated independently after the change:

| Profile | Position | Rank corr | Vegas-only | Edge |
|---|---|---|---|---|
| ESPN | D/ST | +0.359 | +0.344 | **+0.015** |
| ESPN | Kicker | +0.171 | +0.122 | **+0.049** |
| Yahoo | D/ST | +0.333 | +0.318 | **+0.015** |
| Yahoo | Kicker | +0.178 | +0.128 | **+0.051** |

### One gap in the supplied ESPN sheet
**18-27 points allowed was absent.** The sheet ran 14-17 at +1 then jumped to
28-34 at -1. ESPN's default for that band is **0**, which is also the only
value that keeps the ladder monotonic across the gap, so 0 is what is
configured. The ladder validator would have rejected the gap outright.

The sheet also listed "Fumble Return TD" and "Fumble Recovered for TD"
separately at 6 apiece; those are the same event and are scored once. Likewise
"Interception Return TD" and "Fumble Return TD" are both the generic
`defensive_td`.

### What FUML means for a D/ST unit
`Total Fumbles Lost (FUML) -2` was supplied among the D/ST lines. A defence
cannot lose an *offensive* fumble -- those belong to the offence -- so the only
reading under which it affects a D/ST score is the unit losing the ball itself:

- a muffed punt or kickoff return, or a botched snap on a punt (special teams
  is part of the D/ST unit); or
- a defender coughing the ball back up after a takeaway.

Both are counted; the second is vanishingly rare (one occurrence in 2024 against
36 return fumbles). League-wide this runs about **0.06 per team-game**, so it is
worth roughly -0.13 points a week on average but a full -2 in the games where it
lands. It is `dst_scoring.fumble_lost` in config, so if the line was actually
ESPN's *offensive* FUML setting that got pasted along -- which would have no
bearing on D/ST or K rankings at all -- setting it to `0.0` reverts it.

### Field-goal buckets are split from accuracy buckets
Scoring needs 0-39 / 40-49 / 50-59 / 60+, because ESPN pays a premium for a
60-yarder and Yahoo does not. Modelling a *kicker's* 60+ accuracy separately
would be meaningless -- there are a handful of such attempts league-wide per
season -- so `FG_FEATURE_BUCKETS` collapses 50-59 and 60+ back into one 50+
accuracy rate. The registries are asserted to partition each other.

### Nothing is hard-coded, and the ladders are validated on load
No scoring value lives anywhere but `config.yaml`; `streamer.scoring` reads them
and `tests/test_scoring.py` asserts that changing the config changes the result.
Both ladders are validated on load for gaps, overlaps and a missing open-ended
top tier -- which is what would have caught the missing 18-27 band above if it
had been left out.

Adding a third league (Sleeper, a custom league) is a config block: a name, a
league size and two scoring sheets. The switch on the published page, the CLI's
`--profile` choices and the per-profile storage all follow from
`config.yaml`.

### Missed field goals are per-bucket, even where a league is uniform
ESPN exposes a single "Total Field Goals Missed" line at -1 and Yahoo penalises
nothing, but both are expressed per distance bucket so a league that only
punishes short misses needs no code change.

### Points allowed includes everything the opponent scored
`points_allowed_excludes_opponent_dst_st: false`. The common public
interpretation charges a D/ST with the opponent's full score, including a
pick-six thrown by your own offence. Hosts vary, so the exclusion is
implemented and configurable — just not the default.

### Attribution rules that are easy to get wrong
These are pinned by tests because they are silent failure modes:
- On a **kickoff**, nflverse sets `posteam` to the *receiving* team, so a
  kick-return touchdown has `td_team == posteam`. On a **punt**, `posteam` is
  the *punting* team. A naive "`td_team != posteam` means the defence scored"
  rule silently drops every kickoff return touchdown.
- A **blocked** field goal counts as a miss for the kicker and a blocked kick
  for the defence.
- Blocked punts, field goals and PATs are three separate code paths feeding one
  `blocked_kicks` column; they are accumulated and summed once.
- Team sacks are counted as sack *plays*, not player credits, so half-sacks
  don't double-count.

---

## Modelling

### The architecture: a Vegas anchor plus regularised adjustments
The brief's first principle is "start from a Vegas-derived baseline, then apply
adjustments", and it turned out to matter enormously that this be implemented
*literally* rather than as a flat regression that happens to include Vegas
features.

- **Stage 1** fits a lightly-regularised ridge on the Vegas block alone
  (implied total, game total, spread, home; plus dome and wind for kickers).
- **Stage 2** fits every factor against what stage 1 leaves behind, heavily
  regularised and scaled by the factor ledger's multipliers.

The property that makes this work: as the stage-2 penalty rises the model
degrades *gracefully back to the Vegas baseline* rather than falling apart. A
flat ridge over the same 25 features does not have that property — it splits
weight across correlated noisy factors and, out of sample, ranked **worse** than
simply sorting by opponent implied total. Measured on 2023-2025:

| Structure | D/ST rank corr | vs Vegas baseline |
|---|---|---|
| Flat ridge, 25 features, alpha 3 | +0.3143 | **-0.0033** |
| Vegas anchor + adjustments | +0.3296 | **+0.0119** |

Every one of the 32 anchor+adjustment configurations tried (2 residual scopes x
2 weighting modes x 4 penalties x 2 positions) beat the baseline. That
robustness, not the single best cell, is why the architecture was adopted.

### Shrinkage is per-position, and D/ST wants very little
This was the largest single improvement to D/ST and it was counter-intuitive.
Rolling priors already apply exponential decay (0.94/game, ~11-game half-life),
which is itself regularisation. Layering a 6-game league-average prior on top
was washing out real defensive identity — exactly the sack-rate signal the
brief calls the most stable weekly D/ST stat. Reducing it is monotonically
better for D/ST:

| `team_rate_prior_games` (DST) | rank corr edge vs Vegas |
|---|---|
| 6.0 | -0.0032 |
| 4.0 | +0.0032 |
| 2.0 | +0.0080 |
| 1.0 | **+0.0119** |
| 0.5 | +0.0130 |

`1.0` is shipped rather than the nominally-best `0.5` because 0.5 sits at the
edge of the tested grid and the two are within noise of each other; 1.0 keeps a
real (if small) prior for week-1 rows. Kickers go the other way and keep `6.0` —
team field-goal rates are noisier than they look.

### Yards allowed gets its own distribution, not a point estimate
ESPN scores total yards allowed on a nine-step ladder, which has exactly the
same `E[tier(x)] != tier(E[x])` problem as points allowed, so it is modelled the
same way by the same `LadderModel`. Its mean regression leans on volume
(opponent plays, drives, pace) and on the defence's own yards-allowed history
rather than on the betting market -- yards accumulate with snaps, and a defence
that concedes efficiency concedes yardage whatever the scoreboard says. It
predicts a mean of 343 against a historical 337, and it is the main reason
ESPN's D/ST rank correlation (+0.359) runs above Yahoo's (+0.333): yardage is a
more predictable quantity than takeaways, so adding it to the target adds more
signal than noise.

### Points-allowed tiers are a distribution, never a point estimate
The ESPN ladder is a step function, so `E[tier(PA)] != tier(E[PA])`. A defence
projected to allow 20.5 points is not "0 points"; it is a mixture that is mostly
0 and -1 with real mass on +3 and +4. `TierModel` predicts mean points allowed,
then samples historical residuals — bucketed by predicted level, because
high-scoring spots are also more variable — and bins the draws onto the ladder.
This is what produces `P(shutout)` and `P(under 14)`.

### Ridge, not gradient boosting
The brief said to fit both and keep whichever backtests better. Ridge wins for
both positions, and not narrowly -- the tree model fails the baseline gate
outright:

| Position | Estimator | Rank corr | Edge vs Vegas | MAE | Fit time |
|---|---|---|---|---|---|
| D/ST | ridge | **+0.330** | **+0.012** | **4.32** | 5s |
| D/ST | gbm | +0.262 | -0.056 | 4.50 | 228s |
| Kicker | ridge | **+0.169** | **+0.049** | **3.72** | 4s |
| Kicker | gbm | +0.041 | -0.078 | 3.89 | 241s |

This is the expected outcome for the shape of the problem: ~2,800 rows, 25
correlated features and a target dominated by variance the features cannot see.
Trees find structure that does not replicate, while a heavily-penalised linear
adjustment stage degrades toward the Vegas anchor instead. Both candidates stay
in the code and `streamer backtest` still evaluates both, because the right
answer could change if the feature set grows.

### Things that were tried and rejected
Recorded because negative results are results:

- **Component-wise D/ST** (separate regressions for sacks, INTs, fumble
  recoveries, touchdowns, then summed with the exact scoring weights). Better
  MAE (4.313 vs 4.317) but clearly worse ranking (-0.0044 vs +0.0119). Each
  component is cleaner, but the summation compounds five sets of errors.
- **EPA features** (`off_epa`, `def_epa_allowed`, `opp_off_epa`). No
  improvement — the information is already in points-per-drive and the pressure
  metrics. Adding features that don't earn their place is a cost, not a hedge.
- **Adaptive anchor-blend λ**, re-estimated weekly from a rolling holdout.
  Helped kickers slightly, but λ chosen by argmax over a short holdout is too
  noisy for D/ST and gave up as much in good seasons as it saved in bad ones.
- **QB-level opponent priors.** The most promising remaining idea and the reason
  it is not shipped: nflverse populates `home_qb_id`/`away_qb_id` only *after*
  games are played (100% null for 2026), so a Week 1 projection would have to
  guess the starter from last season — precisely when that guess is least
  reliable. Noted as future work behind a depth-chart source.

### The kicker model is honest about its ceiling
Weekly kicker scoring is close to irreducible noise: the strongest single public
factor (team implied total) correlates about **0.12** with actual points. The
model still beats a Vegas-only ranking by a wide relative margin (+0.048 rank
correlation, top-5 hit rate 57% vs 50%), but nobody should expect D/ST-like
ordering. Reporting a floor/ceiling band matters more here than the point
estimate.

---

## Self-calibration

### The ledger's multiplier has two parts
`multiplier = signal_prior x divergence`.

- **`signal_prior`** = `clip(|r_full| / median|r_full|, 0.2, 2.0)` — how strong
  this factor is *relative to the others*. Measured over every completed game
  the refit can see, not just prior seasons: it is a claim about absolute
  reliability, and starving it of the current season only makes it noisier.
  This is what stops twenty weak factors collectively drowning out the implied
  total.
- **`divergence`** = `clip(|r_blend| / |r_hist|, 0.25, 3.0)` — how far the
  current season has moved the factor from its historical value. This is the
  required automatic response to a rules or meta shift.

The blend `r = (n_cur * r_cur + k * r_hist) / (n_cur + k)` with `k = 250`
team-week observations means the historical prior dominates in Week 2 and the
current season dominates by Week 12, with no switch to throw.

For ridge the multiplier scales the standardised column, so it lands directly on
the coefficient. Tree models are invariant to monotone rescaling, so there the
ledger acts by *pruning* factors whose multiplier collapses below 0.3.

### Reported weights are total influence, not just the adjustment
A Vegas factor appears in both stages. The ledger reports its anchor coefficient
plus its adjustment coefficient, so "model weight" means what a reader assumes
it means.

### Per-team adjustments update Bayesianly
A team's season-to-date rate is blended with its own multi-season prior at a
strength of 8 pseudo-games, so a defence running hot earns credit in proportion
to the evidence it has produced. One three-sack game moves the number about a
ninth of the way, not all the way.

### Recency weighting
Current-season rows carry 2x weight (the brief's requirement), with an
additional 0.85 decay per season of age on top so 2021 doesn't out-vote 2025.

---

## Validation

### Leakage is prevented structurally, not by discipline
The rolling-prior recursion hands each row the accumulator state *before* that
row is folded in, so a feature cannot see its own result. Rows for unplayed
games carry `is_future = 1` and observe the accumulator without updating it —
otherwise projecting Week N would corrupt the priors used for Week N+1.
`tests/test_features.py` asserts this directly: putting a 1000x spike in the
final game must not change that game's own feature.

### The backtest measures the shipped model
`walk_forward` recomputes the ledger multipliers at every step, exactly as the
weekly refit does, rather than measuring a plain ridge and shipping something
else.

### Reported metrics
Rank correlation (Spearman) is the gate, because streaming only needs the
ordering. MAE and top-5 hit rate are reported alongside because they are what a
user actually experiences — and for D/ST the top-5 hit rate edge (66% vs 62%) is
larger and more stable than the rank-correlation edge.

---

## Interface

### The redesign: an app, not a report
The page read like a log: the four numbers that matter (this week's P(win),
title and playoff odds, the record) were inside the tabs, every card printed
its whole reasoning, tables were plain, and on a phone the tab strip ran off
the screen. Redesigned without dropping anything -- the text of every tab in
both leagues was compared word for word, old against new, built from the
same data; the only differences were trade notes where the other manager's
lineup is a tie (which bench player he "would start over"), which breaks
either way between runs:

- **Summary tiles** above the tabs, each a link to the tab that explains it.
- **A design system** in `static/page.css`: Inter, tabular numbers, raised
  panels, light and dark themes, colour-coded position chips, gains as
  pills, ranges drawn as floor-to-ceiling bars on one scale so they compare
  down a table, and ESPN photos and team logos.
- **On a phone** the tabs are a bottom bar with the four most-used and a
  "More" sheet (still CSS: a checkbox), the Hub drops its row numbers, and
  tables pin the player column.
- **A script that only adds** (`static/page.js`, `data-enhance`): the
  remembered league and tab and `#league-tab` links, search over the open
  tab, position filters, long reasoning folded to three lines behind "Show
  more", "updated 12 min ago" with a stale warning, and the home-screen
  manifest. With JavaScript off every tab, the switch and all the text are
  still there; the tests hold any script to being data or this enhancement.

Photos load from ESPN's image CDN in the reader's browser. The publish step
checks the CDN answers before using any, so a run that cannot reach it ships
none rather than empty frames, and the page drops any single image that
fails.

### The profile switch is CSS-only
The page carries both leagues and a segmented switch between them, built from
one hidden radio per profile plus `:checked` sibling rules. No JavaScript, so it
switches instantly on a phone, survives a stale cache, and keeps the page a
single self-contained file. The rules are generated per profile, so adding a
third league needs only config. A page rendered with one profile omits the
switch entirely.

### A tab per section
The page had grown to one long scroll per league: the hub, then the lineup,
waivers, trades, the season, D/ST and K, and the grading, each a fold or a
heading further down. Each league now has a strip of tabs -- Hub, Lineup,
Roster, Waivers, Trades, D/ST & K, Season, Model -- that sticks under the
league switch, so any section is one tap from anywhere on the page.

They are built like the league switch: a hidden radio per tab, a label per
radio, and generated `:checked` rules, so they need no script and work on a
stale cache. A section with nothing to show gets no tab; a league without a
snapshot shows only D/ST & K and Model. The hub's "details" links are labels
for the tab that explains the move, so they switch tabs rather than
scrolling; tapping a tab returns to the top of the page (the browser brings
the radio, which sits at the top of the league's panel, into view). The
rankings, their line-source badges and notices moved to D/ST & K; the
D/ST and K grading, the benchmark and the factor ledger to Model, beside the
player projections' own grading.

The selected tab is not remembered between visits: the page opens on the
hub, which is the summary, and remembering would take the script the page
has avoided.

### Plain HTML, no framework, no JavaScript
*(Amended: the My-team lineup editor is the one piece of script -- see "Try a lineup" below. Everything else,
including the three-lineup comparison, still renders without it.)*
The published page has to render instantly on a phone over a bad connection and
still work in five years. It is a single self-contained file with inline CSS,
system fonts, and `prefers-color-scheme` for dark mode. Card layout rather than
a table, because a 9-column table on a 390px screen is unreadable. Wide tables
scroll inside their own container so the page body never scrolls sideways.

### Predictions are stored when ranked
`streamer rank` persists what it published to `results/predictions.parquet`, so
`streamer update` scores *what was actually shown* rather than a reconstruction.
If a week was never published, `update` re-fits on games before that week and
says so in the review — still out-of-sample, but labelled as a reconstruction.

### The workflow is scheduled early, and off the hour
It was scheduled for 11:00 UTC (07:00 ET), and the docs promised 07:00 ET. It
never once ran then: every scheduled run through September landed 3.5-4.5
hours late, between 10:38 and 11:26 ET. GitHub treats a cron schedule as a
request, queues scheduled runs behind everyone else's, and is most congested
exactly on the hour. The schedule is now 07:17 UTC Tuesday and Wednesday and
08:17 UTC Sunday: off the hour, and early enough that the same delay still
lands the page by breakfast, and the Sunday page ahead of the 09:30 ET London
games. The promise in the docs is now "early morning", with the page's own
"synced" time as the record of when it actually ran.

Tuesday scores the completed week and publishes the next; Wednesday publishes
again once waiver claims have processed and lines have settled; Sunday
publishes with player props and injury designations. None of them can see
official inactives, which are announced 90 minutes before kickoff -- an
earlier version of these docs claimed the Sunday run knew them.

## In-season suite

### One normalised snapshot, two thin adapters
ESPN and Yahoo expose very different objects (ESPN a typed `League` with box
scores; Yahoo nested JSON keyed by string indices). Both are flattened into one
`LeagueSnapshot` — teams, rosters, slots, the week's matchup and the free-agent
pool — and everything downstream (projections, optimiser, waivers, panel, CLI)
only ever sees that. Network access is confined to the two `fetch_snapshot`
functions, so the whole engine is testable offline from a fixture snapshot, and
the Wednesday workflow, which is where the secrets live, is the only place the
platforms are actually called. Adding a platform means one adapter file.

### Skill projections: opportunity blended with production, damped by Vegas
*(Superseded by "Opportunity moves fast, efficiency slowly" below; kept for the history.)*
D/ST and K reuse the streaming rankings. Every other position gets a blend of
trailing-4 actual PPR and trailing-4 nflverse *opportunity-expected* points
(`ff_opportunity`), shrunk toward the position mean with 3 pseudo-games, then
scaled by `(implied total / trailing implied total) ** 0.5`. Walk-forward on
2021-2025 (13,414 startable player-weeks, trailing >= 5 PPR), rank correlation
with the following week's actual:

| | trailing avg | opportunity only | blend | blend + Vegas (d=0.5) |
|---|---|---|---|---|
| QB | 0.347 | 0.352 | 0.364 | 0.374 |
| RB | 0.451 | 0.467 | 0.473 | 0.479 |
| WR | 0.411 | 0.430 | 0.442 | 0.437 |
| TE | 0.332 | 0.355 | 0.365 | 0.376 |

The blend beats trailing average at every position; the damping exponent was
swept (0, 0.25, 0.5, 0.75, 1.0) and 0.5 is the overall optimum — full Vegas
scaling over-reacts. Residual spread is calibrated per (position, projection
bucket) rather than assumed: it is 7-8 points for a mid-range starter, and on
real 2025 week-10 rosters 73% of actuals landed within one sd and 95% within
two. When the platform publishes its own projection it is averaged in at equal
weight, because it carries injury and depth-chart news the trailing window
cannot see.

### The lineup objective is P(win), not expected points
Maximising expected points is the right answer only when you are evenly
matched. The optimiser draws a shared matrix of 20,000 joint samples for every
player on both rosters, enumerates every valid lineup (flex included, with
low-projection bench pruned), and picks the lineup that beats the opponent's
best lineup in the most draws. An underdog is correctly steered toward
high-variance plays, a favourite toward the floor. The current lineup on the
platform is scored the same way so the panel can say what the swaps are worth.
Injury tags shrink the mean by the chance to play (Q 0.75, D 0.25) and widen
the spread; OUT and bye contribute zero.

### Waivers are priced by what they do to the roster, not by raw points
The first live run against a real ten-team league recommended six backup
quarterbacks as +10 to +15 moves: a 16-point QB "beats" a 5-point bench RB on
raw projection, but neither would start, so the true gain was nil. A move is
now scored by the change in **roster value**: the expected points of the best
lineup the roster can field (greedy, dedicated slots first, exact for a
one-flex structure) plus a small credit for bench depth -- the first and
second bench body at RB/WR and the first at TE/QB, weighted 0.25/0.10 and
0.10 for the chance they are needed in a given week -- measured over
**replacement level**, the best free agent at that position other than the
one being considered. That last part is what makes the backup QB worth almost
nothing when a 15-point QB is always on the wire, and an RB who would start
over your flex worth every point of the difference. The two horizons blend as
before: `w · next-week + (1-w) · rest-of-season`, `w = 0.35 + 0.5 · week/18`.
Drops never go below one QB/TE/K/DST unless the pickup plays that position,
never touch the best player at another position, and are never taken from an
IR slot (dropping an IR player frees no bench spot). Moves are assigned
greedily and re-scored after each accepted move, so the list is a sequence
that can all be made together, each priced on top of the last; ties between
zero-cost drops go to the pickup's own position, so a new defence replaces the
old one rather than a dead receiver. The bar is 0.5 points of roster value,
lower than before because lineup-marginal gains are inherently smaller than
raw ones.

### Injured reserve is a roster state, not an injury tag
ESPN reports `INJURY_RESERVE` and `DAY_TO_DAY`, neither of which the first
status tables knew, so an IR stash was valued as a healthy bench body and
offered as a drop. Long-term statuses now zero rest-of-season value; a player
in an IR *slot* is excluded from lineup enumeration (activating them is a
roster move that needs a free spot) and from drop candidates. When such a
player's tag has cleared to day-to-day the report says so, because the
platform will refuse further moves until the roster is made valid. ESPN also
publishes a projection of 0.0 for anyone it does not project; that is treated
as no projection unless the player is out, so it cannot halve ours.

## Staying current during the season

### The week is decided by the calendar, not by whether scores have landed
The first in-season bug: the published page sat on Week 1 after Week 1 had
been played. The detector asked "what is the highest week with a final
score?", which is a question about the *data feed*, not about the season. Two
things then went wrong at once. nflverse had not yet posted results, so the
answer was "none", and a `max(1, completed)` floor dressed that zero up as
"week 1 is complete" -- so the job both republished week 1 and tried to score
a week that had not been played. Weeks are now read off the schedule's
kickoff dates: a week is complete when its last kickoff is in the past, and
the upcoming week is the first whose last game has not started. Scores are
still consulted, but only to move the week *forward* (a feed ahead of the
calendar, or a rescheduled game), never to hold it back. `completed_week=0`
is now reported honestly and the scoring step is skipped, rather than being
rounded up to a week that never happened.

### Live feeds get a cache TTL; completed seasons keep their cache forever
The same bug had a second cause that the calendar fix alone would have
hidden. Every raw pull is memoised to `data/raw/` for reproducible backtests,
`load_schedules` was documented as refreshing "whenever the caller asks", and
no caller ever asked. Because the weekly job restores `data/raw` from the
previous run, `schedules.parquet` was still the copy fetched before the
season opened -- no scores, and stale closing lines feeding every projection.
`cached_frame` now takes `max_age_hours`: the schedule and the current
season's play-by-play, rosters, player stats and opportunity data expire
after six hours, while finished seasons are immutable and cached
indefinitely. A failed re-fetch still falls back to the cached copy, so an
upstream outage degrades to stale rather than breaking the run.

### Tuesday publishes too
Publishing only on Wednesday meant that from Monday night until Wednesday
morning the page showed recommendations for a week that was already over --
the window where a manager is actually setting up the next week. The Tuesday
run now scores the finished week *and* publishes the next one; Wednesday
publishes again once waivers have processed and the lines have settled.


## Sportsbook player props

### A prop line is a median, and fantasy scoring wants a mean
The naive reading of "over 84.5 rushing yards" is 84.5 expected yards. That is
the *median*, and using it as the mean throws away everything the price says.
Given de-vigged P(X > L) = p and a normal approximation, the mean is
`L + sd * z(p)`: the line, plus however far the market leans. So the spread of
each stat has to come from somewhere, and it is fitted rather than guessed --
2021-2025 nflverse weekly stats, players bucketed by their trailing-4 average
(the level a book would be pricing), sd of the actual result taken within each
bucket, then a line through the buckets. Receiving yards run
`sd ~ 15.1 + 0.357 x line` (so ~37 at a 60-yard line), receptions
`1.15 + 0.277 x line`, passing yards flatten out near 80 because the low end
is backups playing partial games. The fits live in `odds.props.spread`.

### Touchdown markets are Poisson, and anytime-TD is a rate
`player_pass_tds` is a count with a half-point line, so the rate is solved by
bisection on the Poisson survival function -- exact, and it inverts back to
the price it came from (a test asserts that). Anytime-TD is the one that
invites a real error: the price gives P(scores at least one), and using it as
an expected touchdown count silently deletes every multi-touchdown game. The
rate is `-ln(1 - p)`, which at p = 0.45 is 0.598 touchdowns rather than 0.45 --
a third of a touchdown, or two fantasy points, per player.

### De-vig before anything else
Two -110 prices are not a 52.4% chance each; they are a coin flip with the
book's margin on top. Normalising the pair back to 1 recovers the market's
actual view, and the test asserts a de-vigged pair sums to exactly 1. Pinnacle
carries double weight in the consensus because its margin is the thinnest of
the three books; the others are there to cover players Pinnacle has not posted.

### Only pay for players who could start
Props are billed per market per *event*, so a full slate at seven markets is
~112 credits and the free tier is 500 a month. Only games featuring a player
who could actually start for you are fetched -- not the opponent's roster,
whose implied points are never displayed and whose contribution to P(win) is
scored with our own projections, and not players already out, on bye or on IR.
Capped at eight events, that is ~56 credits a run and ~480 a month across the
two weekly publishes. The reported balance is printed on the page, because a
quota that runs out silently in week 11 is worse than one you can watch.

### Spend the month's credits, not a fixed eight games
Props were capped at eight games a run to stay inside the free 500 credits.
On the week-4 Sunday that bought 8 of 16 games, ranked by how many of
your players were in each across both leagues, and left the ESPN lineup
with props for 7 of 14 startable players: Ollie Gordon (MIA), Dalton
Schultz (HOU), Drake Maye (NE) and KC Concepcion (CLE) were in games
nobody bought. The month had 448 credits left and three more Sundays,
with the midweek runs costing about 14 credits a week.

Credits reset on the first of the month, and the free event list reports
the balance. A Sunday run now buys
`(credits left - midweek runs to come x 1 game x 7) / (Sundays left x 7)`
games: 14 on 4 October, and the whole slate on the last Sunday. Your
games go first, then the rest. Your opponent's players and the free
agents who could start for you are in those, and the blend uses their
props too. Other days buy at most two games, and a credit-free refresh
reuses everything already bought rather than the first eight.

Other free sources were looked at:

- **SportsGameOdds** (free plan: 2,500 games a month, all props per game
  counted once, nine bookmakers on the free plan per its own pages). It is
  read as a second feed when its key is set (`streamer.data.sgo`), merged
  into the same consensus: a price both feeds have for a player, stat and
  book counts once, and pick'em sites (PrizePicks and the like) are left
  out, since their lines are not sportsbook prices. The reference covered
  yardage and reception stat IDs but not touchdowns or interceptions, so
  several spellings are accepted and an `sgo-probe` job prints the stat
  IDs, bet types and books the feed really carries before its numbers
  are relied on. A cache of six hours keeps refreshes within the plan.
  The first probe (week 4): six books on player markets on the free plan
  (FanDuel, DraftKings, ESPN Bet, Bovada, Caesars, BetMGM; no Pinnacle),
  receptions under `receiving_receptions`, and touchdowns priced both as
  yes/no and as over 0.5 by the same book -- kept once, as the over/under,
  so one book is one opinion.
  Its first real fetch returned 173 games: every NFL game already priced,
  weeks ahead, each counted against the 2,500. Props for later weeks
  were also averaged into this week's for the players in them. The fetch
  now asks only for games starting in the next 96 hours (`startsAfter`,
  `startsBefore`), drops any outside that window from the cache too, and
  keeps a month's tally that stops fetching at 2,300.
- ESPN's public API documents no player-props endpoint, and nflverse
  carries none.
- Scraping sportsbooks or pick'em sites directly is against their terms.

### Do not buy props nobody has posted yet
The first live pull spent its budget on a Tuesday and came back with two
Buffalo bench players. The event cap was taking the earliest kickoffs, which
that far out means Thursday night football -- but fixing the ranking barely
helped, because the real cause is that books post a game's props a day or two
before kickoff. A midweek request about Sunday is not just wasteful, it
returns nothing. Events further out than `window_hours` (72) are now not
requested at all, which makes the Tuesday and Wednesday runs nearly free and
concentrates the spend on a new early-Sunday publish -- the run where the
props exist, the injury designations are in, and the lineup is actually being set.
Coverage is reported on the page ("priced 6 of your 14 startable players"), so
a column of dashes is explained rather than mysterious.

### The market gets a column, not the last word
The Vegas number sits beside ours rather than replacing it, and the panel
names the players they disagree about. The books know things the trailing
window cannot -- a snap count from Thursday practice -- but they are pricing a
betting market, not a fantasy lineup: no prop exists for most kickers and
defences, and a blank is shown as a blank rather than a zero so a missing
market never quietly benches anyone.


### Whether a game has been played is a fact about the game, not the week
From Thursday evening until the following Tuesday, the published rankings
showed two teams. The slate builder asked "has this week been played?" by
checking whether any play-by-play existed for that `(season, week)` -- and
Thursday Night Football answered yes for the whole week. No placeholder rows
were built for the thirty teams still to kick off, so the inner join against
play-by-play kept only the two teams who had. The window the bug covered is
precisely the window the tool exists for: Sunday morning, setting a lineup.

The question is now asked per `game_id`, against the schedule's final scores
rather than the presence of play-by-play. A game in progress has partial
counts and no final score, so it is treated as unplayed and its half-finished
play-by-play is dropped before the priors are built -- feeding a first quarter
into a team's season rates would be worse than ignoring it, and would also
collide with the placeholder row for the same game.

Worth noting what made this hard to see: nothing failed. No error, no warning,
no empty frame -- just a shorter table, on a page that legitimately varies in
length. The regression tests now pin the partly-played week directly, because
the failure mode is silence.


## Reading Yahoo through the website

### The developer API is closed, the website is not
Yahoo stopped provisioning its Fantasy Sports API in 2026: the permission was
removed from the app form and entitlement moved to a manual review with no
published turnaround. The fantasy website still serves every manager their own
roster, to their own logged-in session, which is exactly how the ESPN adapter
has always worked (with `espn_s2`/`SWID`). So Yahoo is read the same way: the
Cookie header copied from a browser, stored as the `YAHOO_COOKIE` secret. The
OAuth adapter is kept for anyone whose Client ID has been granted access; when
a cookie is configured it takes precedence.

The trade is stated plainly in the README: Yahoo's session cookies are scoped
to all of yahoo.com, so the secret is equivalent to being signed in; they
expire every few months; and a markup change can break the parser. Signing out
of Yahoo invalidates the secret.

### Parsed against probed structure, looked up by header
The parser was not written from memory of what Yahoo's pages used to look
like. `streamer yahoo-probe --detail` fetched the real pages from the workflow
runner and printed their structure -- tag and class outlines, Yahoo's
`data-tst` hooks, header rows with spans -- with all identifying text scrubbed,
since workflow logs on a public repository are public. A test asserts a name,
an email, a crumb token and a player id cannot survive into that output.

The anchors it found: the lineup slot in `span.pos-label[data-pos]`, the
player id and name on `a.name[data-ys-playerid]`, team and position as
`LAR - QB` in the detail span. Every numeric column (projection, % rostered,
points for) is located by its header label rather than its position, so Yahoo
adding or reordering a column does not silently shift values.

### Only trust a projection the page says is a projection
The free-agent list shows whatever stat type it was asked for in its Fan Pts
column. It is asked for the weekly projection, but the value is only recorded
as one when the page's stat selector confirms "Projected ... Week N" -- a
season total read as a weekly projection would quietly skew the blend with
our own model. When the label is missing, free agents simply carry no Yahoo
projection and are projected by our model alone.

### Eight page loads, at a person's pace
League, your team, your matchup, your opponent's team, and four pages of the
free-agent list, with a short pause between each. Your team and opponent are
found from the "My Team" link and the matchup page, so no team-id secret is
needed. An expired session fails with an error that says to re-copy the
cookie, which lands in `sync_status.json` and on the page.


### Recent form, anchored to the player's own record
*(Superseded by "Opportunity moves fast, efficiency slowly" below, which keeps the
long anchor for efficiency and lets opportunity move.)*
The first real Yahoo waiver list recommended picking up Bryce Young to start
over Matthew Stafford, and rated Drake London (a WR1) level with Ray Davis (a
bench back). Neither was a parsing error. The skill model averaged the last
four games and shrank toward the league mean by *career* game count -- so a
veteran was barely shrunk at all, and four games drove the number outright.
Young had two big games; London a cold spell; Davis one garbage-time week-18
game.

The original validation measured within-position ranking, which a streaky
model can still do passably. Lineups and waivers make a different decision:
*of these two players, who scores more?*, across positions, on absolute
numbers. So the test was rebuilt around that -- pairwise start/sit accuracy on
identical random pairs, calibration slope, top-tier bias -- against an exact
replica of production, walk-forward 2022-2025, 18.5k player-weeks:

| | production | + own 17-game prior (k=6) |
|---|---|---|
| picks the higher scorer (any two players, same week) | 70.4% | **71.1%**, better in all 4 seasons |
| calibration slope (1.0 = right) | 0.89 | **1.01** |
| bias on the top 15% of projections | -1.48 | **-0.37** |
| MAE | 5.15 | **5.10** |
| within-position rank corr QB / RB / WR / TE | .427 / .590 / .536 / .475 | **.451 / .601 / .558 / .504** |

The fix: shrink the four-game average toward the player's own ~17-game average
(itself shrunk toward the league mean when thin), with six games of weight.
k=4 and k=8 were within noise of k=6; six is the one that lands the slope at
1.0. Excluding week 18 from the windows made no consistent difference and was
not adopted. The slope of 0.89 is worth dwelling on: the earlier diagnosis in
conversation was "compression toward the middle", which is what the London
example looked like, but measured against production the error ran the other
way -- overreaction -- and the fix corrects both ends at once.

### Waivers compare like with like
Yahoo's player list does not reliably say which stat its points column shows,
so free agents carry no Yahoo projection while rostered players carry one
blended into ours. When that happens, waiver moves value every player on the
model alone (`model_projection`) rather than pitting a blended number against
a model-only one. Rest-of-season value was already model-only for everyone.


### A projection needs evidence the player is playing
The ESPN waiver list recommended Amari Cooper, 0% rostered, to start over a
current receiver. He had not played an NFL game since 2024. History windows
count games played, not time elapsed, so a player out of the league keeps his
old average indefinitely -- a flaw that predated the long-run prior, which
would only have made it worse. Joe Mixon, with no NFL team, came through the
same way under an injury tag.

The rule: a player's history only counts if something current backs it. If
his last game is more than `inactive_weeks` (4) back, the platform's
projection is used when there is one -- a return from injury -- and otherwise
he is treated as inactive. An injured player *on an NFL roster* keeps his
history for rest-of-season value, since his tag already zeroes this week. A
player with no NFL team is inactive unless the platform projects him: ESPN's
free-agent pool carries 242 unsigned skill players, and projects one.


### A platform's zero is a statement about this week
The ESPN lineup recommended starting Josh Jacobs while he was on the
commissioner's exempt list. ESPN has no status for that and listed him as
DAY_TO_DAY, which reads as "probably plays". ESPN *did* project him for 0.0 --
but an earlier rule treated ESPN's 0.0 as "no projection", to stop injured
stashes losing their rest-of-season value, and so discarded the one signal
that was right.

Those were two different questions run together. A zero from a platform that
projects nearly everyone is a statement about *this week*: on the live league
ESPN projected 154 of 160 active rostered players, and the six zeros were
Jacobs and five Doubtful players it had already ruled out. So a platform zero,
for a player on an NFL team and not on bye, now sets this week's projection to
zero -- and says so on the page -- while rest-of-season value is untouched. It
is only trusted when the platform covers at least 80% of active rostered
players, so a feed that has not populated yet cannot bench a whole roster.


### Buy each game's props once
By late September the Odds API balance had fallen from 398 to 134 in eight
days. Most of that was manual runs during development, but part was
structural: each league pulled its own props, so a game holding players from
both leagues was bought twice, and a re-run an hour after a scheduled run
bought everything again.

Now the publish step loads every league first and makes one pull, with the
event budget going to the games that hold the most of your players across both
leagues (kickers and defences excluded, since books do not post props for
them). Each game's payload is cached in memory and under `data/raw/props` for
`cache_minutes` (180); the weekly job restores `data/raw` between runs, so a
manual re-run shortly after a scheduled one pays nothing, while scheduled runs,
a day or more apart, always fetch fresh. A run is capped at 56 credits
whatever the number of leagues. The page says how many games were bought
versus reused.


## Winning the week, and finding the breakout first

The request was three things: lineups that account for correlation (stacks,
players in the same game), lineups that chase upside when behind and protect
the floor when ahead, and waivers that find a breakout -- a backup who
inherits the job, a player whose role just grew -- before his projection
catches up. Each was measured on 2021-2025 before anything was built. The
research scripts' results are summarised here; the shipped numbers are refit
by `scripts/fit_outcome_model.py`.

### Opportunity moves fast, efficiency slowly
The previous projection shrank a four-game blend of points and expected
points toward the player's 17-game record. It treated a touchdown streak and
a new role the same way. Splitting the projection into **volume** (expected
points per game from nflverse `ff_opportunity`: targets, carries, field
position) and **efficiency** (points per expected point) and giving each its
own speed did better. Volume is an exponentially weighted mean (half-life 2.5
games) anchored to the 17-game volume with 2 games of weight. Efficiency is
the 17-game rate shrunk to the position's with 150 expected points of prior,
with a quarter of the weight on the last four games. Walk-forward, same
evaluation as before (19,257 player-weeks, identical random pairs):

| | previous | volume x efficiency |
|---|---|---|
| picks the higher scorer, 2022 / 2023 / 2024 / 2025 | .715 / .733 / .735 / .724 | **.718 / .734 / .739 / .728** |
| MAE, all seasons | 5.019 | **4.958** |
| calibration slope | 1.019 | 0.977 |
| rank correlation QB / RB / TE / WR | .474 / .618 / .505 / .577 | **.481 / .627 / .513 / .582** |
| bias on players whose opportunity fell sharply | -1.30 | **-0.94** |

Better in every season and at every position. Tried along the way:
- half-life 1.5 matched 2.5 on accuracy but over-reacted (slope 0.95);
  half-life 4 was less accurate;
- a volume prior of 1 game was equally accurate but over-reacted, while 3-4
  games lagged real role changes;
- efficiency priors of 40 and 80 points did slightly worse than 150;
- recent efficiency at weights 0 / 0.25 / 0.5 / 1: 0.25 was best by a hair.
  Scoring streaks carry a little signal, not much.

Two things that were **not** adopted:

- *Chasing one-game jumps.* After a single game with 10+ expected points from
  a player averaging under 6, his next four games averaged 6.6, and the
  previous model projected 6.6. Most one-game spikes are game script. A
  faster model over-projected those players by a point.
- *A youth bonus in the mean.* Rookies beat their projections by ~0.3 a game
  where veterans fall ~0.2 short. A 5% rookie bonus removed the bias but
  worsened MAE in 2023 and 2024. Youth goes into waiver upside instead
  (below).

### The next man up
The case the trailing numbers cannot see is a backup who is about to get the
job, because he has never had it. From every game 2021-2025 where a regular
(5+ expected points in his last game for the team) was missing, for the
teammate at his position with the most opportunity:

- First game of the absence, running backs: the next man up averaged **13.9
  points**. Backs projected the same with no absence averaged 10.7. He hit 20+
  25% of the time, against 11%.
- Modelled as inheriting a share of the gap between the two players'
  opportunity, least squares on 2021-23 and tested on 2024-25: RB 0.35
  (bias +4.1 -> +2.8, RMSE 9.6 -> 9.0), QB 0.30, TE 0.10.
- Receivers: a missing WR's targets spread across the WRs, the TE and the
  backs. No single receiver gained enough to beat noise, and every share
  above zero worsened out-of-sample error, so receivers get none.

In the tool, "missing" is read from the snapshot: IR, PUP, NFI and suspension
apply for this week and the rest of the season; OUT or a platform zero for
this week (and 30% of rest of season); Doubtful and Questionable at their
chance of sitting. It moves only the model half of the projection, because
the platform's half already carries depth-chart news. The waiver reason says
it: "next man up: X is on IR (+3.1 projected)".

### Correlated draws, a measured shape, and a coin flip for injury tags
The lineup optimiser already maximised P(win). The simulation underneath it
did not know that players in the same game move together. Residual
correlations by role, 2021-2025, stable between 2021-23 and 2024-25:

| same team | r | opponents | r |
|---|---|---|---|
| QB - WR1 | +0.34 | QB - opposing D/ST | -0.44 |
| QB - WR2 | +0.29 | K - opposing D/ST | -0.29 |
| QB - TE | +0.26 | RB1 - opposing D/ST | -0.26 |
| K - D/ST | +0.24 | WR1 - opposing D/ST | -0.20 |
| QB - WR3 | +0.19 | QB - QB | +0.18 |
| QB - RB1, K - RB1 | +0.11 | D/ST - D/ST | -0.17 |

Receivers on the same team are uncorrelated with each other (targets
compete, but the passing game rises together), and so are the two backs.
Draws are correlated normals (a Gaussian copula) mapped through each
position-and-level's measured residual shape. That shape is right-skewed:
the median sits below the mean and the 99th percentile is 3-4 sd out for
low projections. A Questionable or Doubtful player plays with the tag's
probability and otherwise scores zero, instead of being a narrower normal
around a discounted mean.

Tested and rejected: **player-specific volatility**. Touchdown share of
expected points, receiving share, average depth of target, the player's own
past residuals, youth. Fit on 2022-23, tested on 2024-25: the realised
spread by predicted quartile was flat at every position, and the Gaussian
log-likelihood gain was zero or negative. So "boom-or-bust" labels are not
used. Beyond position and projection level, spread comes from correlation,
injury tags and skew.

### Ties go to projected points
Picking the best of a few hundred lineups on the draws that scored them
favours whichever got lucky. So the top 30 are re-scored on a fresh 20,000
draws. Every lineup the simulation cannot separate from the leader -- within
max(0.5 points of P(win), 2 paired standard errors) -- counts as tied, and a
tie goes to the higher projection. On the synthetic league a favourite at
70-80% keeps a one-point-better player over a steadier one, because a point
of mean is worth more than the variance. The steady player wins only when
projections are level (tested). When the recommendation does differ from
the max-points lineup, the panel names the reason (stack, hedge, range,
injury tag) and the P(win) change.

### Waiver upside is an option, and handcuffs are priced as one
Rest-of-season value adds, for each bench player, `E[max(0, V - bar)]`. V is
his per-game projection a month from now (normal around today's, spread
measured) and bar is the weakest starter whose slot he could fill. How far
projections move over four games, 2021-2025: typically 1.5-2.5 points a
game by position and level. Rookies move 1.23x as far and rise 0.37 a game
more than veterans; second-year players 1.04x and +0.31. The
option is honest about its size: for most free agents it is a few tenths of
a point a game, which is enough to break a tie toward the rookie, not to
invent a move.

The **upside stashes** list covers what a single number cannot: free agents
with a reason to jump who do not yet clear the bar. It is ranked by value to
*your* lineup, so a backup quarterback in a one-QB league does not top it.
Handcuffs -- the RB2 behind a lead back with 12+ a game -- are valued at
8.5% (how often lead backs miss the next game, 2021-2025) times how far the
inherited job would put him above your weakest eligible starter.

### Loose name matches need the same team
The first live run recommended stashing "Jalon Daniels", a TB rookie
quarterback with no NFL snaps. The matcher's fallback -- first initial plus
surname, for "DJ" vs "D.J." -- had matched him uniquely to Jayden Daniels,
and he inherited Jayden's history. The fallback exists for spelling
variants of one player, and one player is on one team. It now requires the
same NFL team; a real spelling variant still matches.


## Sunday, live

### A played game is a fact
Once a player's game kicks off, his lineup spot is frozen; once it is final,
his score is known. The simulator used to draw Drake London's Thursday game
like any other, so on Sunday morning his 28.4 counted as "13.8 plus noise"
and the Yahoo P(win) read 62% where it was really 79%. Now every player on
either roster whose game has started is **locked**: a locked starter keeps
his slot in every candidate lineup and a locked bench player cannot come
in. A player whose game is final plays in every draw at his actual score.
Finals come from nflverse -- weekly player stats for skill players (full PPR),
play-by-play through the training-label scoring code for kickers and
defences, per league. nflverse posts a game some hours after it ends; until
then a finished game's players stay simulated and the panel says so. Kickoff
times come from the schedule in Eastern time.

### Try a lineup
The panel shows the lineup as set, the best-P(win) lineup and the most-points
lineup side by side, and a small editor to pick any starters and watch P(win)
and the projection move. It computes in the browser from 5,000 of the very
draws the optimiser used (the user's players and the opponent's total,
stored as int16 tenths of a point, ~200KB a league), so a hand-built lineup is
scored exactly as the optimiser scores one, to about +-0.7 points of P(win).
Locked players cannot be moved in the editor either. It is the one piece of
script on the page; without it the comparison table still shows.

### A refresh that costs nothing
A static page cannot start a workflow without carrying a GitHub token, and
this repository is public, so the "refresh" link opens the workflow's Run
button instead (one more tap, already signed in on the phone). Its default
job, `refresh`, re-syncs both leagues -- rosters, set lineups, the wire, the
opponent -- and rebuilds the page with `STREAMER_CREDIT_FREE=1`: game lines
fall back to the last pull, and props are served only from what earlier runs
bought (any age within the week); the events list, which is free, is the
only Odds API call. Manual runs default to it, so a stray tap cannot spend
credits; `publish` and `both` still buy what they need.

### Ours, the platform's, or the market's?
Today the lineup maths (correlations, favourite/underdog, P(win)) runs on our
projection blended 50/50 with the platform's; the sportsbook number is shown
beside it and drives the "market would start" line, but does not enter the
simulation. Which deserves more weight cannot be measured yet: there is no
free archive of player props, so there is no history to backtest. From this
week every publish records ours, the platform's and the market's number for
every priced or rostered player before kickoff
(`results/<profile>/skill_log.parquet`). After four or five weeks that is
~1,000 player-games with actuals, enough to fit blend weights the same way
the rest of the model was fit.

### The market gets a weight, and the weight learns
Where a book priced a player, the projection the lineup maths uses is
`(1 - w) * ours + w * market`, on the if-he-plays number with the injury
discount re-applied (props assume he suits up). Locked, out and
platform-ruled-out players are untouched. The weight starts from a prior of
0.4 -- sharp, Pinnacle-weighted prices deserve real weight, but ours carries
opportunity and next-man-up information the prop may not yet reflect -- and
is scaled by book depth (0.6x with one book, 0.85x with two), because a
one-book price is noisier. Every publish then fits it: the projection log
joined to actual points, the weight minimising squared error, shrunk toward
the prior with 300 games of weight, and only once 150 logged games have
results. So it moves toward whichever source has actually been more right
this season, without anyone retuning it. The "market would start" line and
the disagreement list compare against our number before the blend, and the
market lineup now respects locks like the optimiser does.

### Injury tags, measured
The play probabilities for injury tags were guesses (Questionable 75%,
Doubtful 25%). Measured on 2021-2025 official reports against snap counts,
for regular contributors (40%+ of snaps earlier that season): Questionable
RB/WR/TE played **72%** (n=1,238), Questionable QBs **42%** (n=156), and
Doubtful players **0.5%** (n=183) -- a Doubtful tag means out. Practice
status separates Questionable further, but the platforms do not carry it, so
at first it was not used. The page shows a tagged player's projection both
ways: "9.7 (13.5 if he plays, 72%)".

Later, the official reports themselves (nflverse, refreshed every few hours)
supply the last practice once the final report with the game status is out.
Refitted on 2022-2025 the same way: Questionable RB/WR/TE played **57%** after
no practice (n=141), **73%** after a limited one (552), **88%** after a full
one (147); QBs 29% / 39% / 82% (14 / 84 / 11). Against the single rate it was
better in every held-out season (Brier 0.184->0.182, 0.216->0.204,
0.219->0.211, 0.190->0.185). A questionable player's card says which applies.
Before the final report, the single rate stands: a Wednesday rest day is not
a Friday miss.

FantasyPros publishes its own chance to play ("Are they playing?", the
`/injuries` endpoint's `probability_of_playing`), which can carry what a
practice report cannot -- a coach's word, a beat reporter's. There is no
archive of it to test on, so it starts with no say: each run logs ours and
theirs for every questionable or doubtful player whose game is still to come
(`data/raw/fantasypros/play_log.parquet`, with their other data on the runner -- never committed --
the last read before kickoff kept), each
played week grades both against who has a box score, and ours moves the
Brier-best share of the way toward theirs, shrunk toward 0 by 40 cases and
not at all below 40 (`fantasypros.play_odds`). Their number is never shown;
the card notes when it helped set ours.

### How much this week's number leans on the platform's
Our model and the platform's projection were blended 50/50 by assumption.
Each league's log now holds ours and the platform's number for every rostered
or priced player, so the split is fitted on healthy players (both numbers
mean "if he plays") against what they scored, least squares, shrunk toward
0.5 with 300 player-weeks of weight. Weeks 3-4 of 2026 put it at 0.40 for
ESPN (519 player-weeks) and 0.41 for Yahoo (236), but 0.5 was within noise
of either (RMSE 6.173 vs 6.177 on ESPN) and the weeks disagreed (0.22, 0.53),
so it is refitted every run rather than fixed; the Lineup tab says what it is
and on how many games. The betting market and the FantasyPros projection are
blended on top of this number, with their own fitted weights.

### Are the ranges and P(win) honest?
Checked walk-forward: for each season 2022-2025, the spread and outcome
shape were fit on earlier seasons only, then scored on that season's games
(21,721 player-weeks).

| claimed | actually inside | below | above |
|---|---|---|---|
| 70% range (15th-85th) | **71.1%** | 14.9% | 13.9% |
| 90% range (5th-95th) | **90.4%** | | |

Every season lands within 1.1 points of 70%. By position: RB 73%, TE 72%,
WR 70%, QB 67.5% (QB ranges run slightly narrow: a quarterback's week is a
little less predictable than his level says). By projection level: 69-73%.

P(win) was checked on 3,000 synthetic head-to-heads built from real players
in the same week of 2024-25 (QB, 2 RB, 2 WR, TE, flex each side), scored
with their actual points:

| predicted | 0-20% | 20-35% | 35-50% | 50-65% | 65-80% | 80-100% |
|---|---|---|---|---|---|---|
| mean predicted | 14% | 28% | 43% | 58% | 72% | 86% |
| actually won | 15% | 29% | 42% | 57% | 70% | 84% |

Brier 0.214; predicted spread of the difference 26.6 points against 27.0
actual. Correlation made no measurable difference here, because random
lineups rarely stack; it matters for real rosters that do.

Limits: this validates the model's own projection. The live number also
blends in the platform and the market, whose spread has no history yet (the
projection log will provide it), and kicker/defence ranges come from the
streaming models' own error bands.

### Game-time lottery tickets (Yahoo)
Yahoo lets a bench player be dropped once his game has started, so a spare
roster spot can be rotated: a free agent before each kickoff window
(Thursday, Sunday 1 PM, Sunday 4 PM, Sunday night, Monday), kept if the game
changes his value, otherwise dropped for the next window's ticket. The Yahoo
panel lists the best tickets per window still to come, ranked by the chance
he gives a reason to keep him:

- a **top-N week at his position**, N the number of teams (in a 14-team
  league: QB 17+, RB 16+, WR 18+, TE 10+, measured 2021-2025), read off the
  same outcome distribution as the lineup simulator, injury tag included;
- or, for a back next in line behind a lead back, the job opening up (lead
  backs miss the next game 8.5% of the time).

Only positions where such a week would beat the weakest starter he could
replace are considered, so a backup quarterback behind an established
starter is never a ticket. A merely "startable" week was tried as the bar
and rejected: with two flex spots in a 14-team league it is 6 points for a
back, which is not a reason to keep anyone. The section also names the
cheapest roster spots to open for the rotation. Shown for platforms listed
in `roster.lottery_tickets.platforms` (Yahoo only; ESPN locks players at
kickoff).

### Targets, touches and catch rate: already in, now shown
Fantasy production is opportunity plus talent, and the projection is built
that way: opportunity is nflverse expected points, which prices every target
by depth and field position and every carry by yard line; talent is points
per expected point, which includes catching more than expected. Tested
walk-forward whether the raw ingredients add anything on top (2022-2025,
fit 2022-23, tested 2024-25):

- Trailing targets, carries, target share and weighted opportunity correlate
  with the projection's residual at only -0.07 to -0.09. That is the model
  slightly over-projecting high-volume players, which a plain calibration
  captures equally well. On top of it they moved next-game MAE by at most
  0.015 and made the four-game horizon worse for backs.
- Catch rate over expected, receiving and rushing yards over expected,
  touchdowns over expected: residual correlation about zero.
- Splitting efficiency into non-touchdown skill (light shrinkage) and
  touchdown luck (heavy shrinkage): every setting within noise of the
  single efficiency term (pairwise .7209-.7214 vs .7211).
- For lottery tickets, predicting a top-14 week among waiver-level players:
  accuracy (AUC) .700 / .712 / .715 for RB / WR / TE from the projection
  alone, .697 / .711 / .715 with targets, carries, share and catch rate added.

So the model is unchanged. Usage is shown beside waiver, stash and lottery
picks ("7.3 targets (22% share), 1.0 carries a game over his last 3"),
because it is the evidence a manager wants to see for an opportunity call.

### The red-zone role is opportunity; finishing is not a skill
The case for a real touchdown skill: some players become the red-zone
favourite because of size and ability. Measured 2021-2025 on RB/WR/TE:

| | within a season (odd vs even games) | year to year |
|---|---|---|
| red-zone role: expected TDs a game | r = 0.62-0.75 | r = 0.55-0.68 |
| converting above expected: TDs over expected a game | r = 0.02-0.05 | r = 0.02-0.07 |

Size matters to the role (receiver height vs expected TDs, r = +0.28) but
not to conversion (height vs conversion rate r = -0.23 to +0.06). So the
favourite-in-the-red-zone effect is real, sticky, and already in the fast
opportunity half of the projection -- a target at the 5 is worth far more
expected points than one at midfield -- while the finishing rate is noise
and right to shrink. Expected touchdowns a game now appear in the usage
line beside waiver, stash and lottery picks, so the red-zone role is
visible.

### Streams are ranked by this week's P(win), not projection alone
The D/ST and kicker rankings are league-wide; which one to stream is a
question about *your* matchup. The panel now swaps each free-agent unit
(and your own) into the recommended lineup and scores it against the
opponent on the same correlated simulations. That carries the correlations
the ranking cannot: a defence facing your own quarterback (-0.44) or a
kicker whose offence your defence faces is a hedge -- it narrows your
total's spread, which helps a favourite and hurts an underdog -- and a
defence facing *their* quarterback works the other way. Gaps under half a
point of P(win) are shown as ties, because that is what they are; the
effect is real but usually tenths of a point, so projection still leads.
Waiver D/ST and K moves quote the same P(win) figures. Found while testing:
the same-game check only matched one direction (a's opponent is b's team);
it is now symmetric.

### Pickups for this week, at every position
The stream check covered only D/ST and kickers. Every free agent who could
start for you this week is now tried the same way: added to your roster,
your best lineup rebuilt around him (he has to start to help this week),
and scored against your opponent on draws shared with your lineup as it
stands -- chosen on one sample and scored on a fresh one, as the optimiser
does, so the change is the player and not the luck of the draw. Tried: up
to six per position whose projection comes within three points of the
weakest starter they could replace. Each shows every lineup change he
brings, not just who he starts over, because one addition can reshuffle a
flex.

Winning this week is not the whole question. The drop is the bench
player with the least season value who would not start this week (never
one whose game has kicked off, never one that leaves a position short),
and the season engine then prices the whole move -- this week and the
rest of the season, the drop included -- choosing among the cheapest few
drops. On the ESPN league at week 4 the best pickup (Khalil Shakir, in
for Mike Evans) raised P(win) by 1.2 points, clear of the noise, but
cost 0.4 points of title odds through the drop: the table shows both,
and the hub lists a pickup only when the whole move raises title odds (or,
where the season engine could not price him, by this week's win alone,
and says so). On the Yahoo league no free agent beat a starter.

No odds credits are spent on this. Player props are billed per game, not
per player: one request buys every player's lines in a game, and the
weekly pull is capped at the eight games holding most of your startable
players. A free agent in one of those games carries the market's numbers
for free; one elsewhere is projected by the model alone, as before.
Game lines are one request for the whole slate.

### Which units are actually available
Each tab's D/ST and kicker rankings mark every unit as yours, available or
taken in that league, and dim the taken ones, so the top overall stays
visible and the streamable ones stand out. ESPN syncs every roster, so taken
is explicit. Yahoo syncs only yours and your opponent's; but when its
free-agent list for a position is shorter than a page (25) it is the whole
pool, so a unit missing from it is taken. A full page (kickers, usually)
leaves unlisted units unlabelled rather than guessed.

## Winning the championship

### The objective
Lineups maximise P(win the week). Waivers and add/drops should maximise
P(win the title), which is not a projection comparison. It needs three
things: how each player's outlook could move (speculation), whether a
pickup is worth more to *this* roster than the player he replaces, and
whether the claim is worth the waiver priority (or FAAB) it costs. The
first is built and validated; the season simulator and the move/priority
valuation sit on top of it.

### How a player's outlook can move
Measured on 2021-2025 with the production projection:

- **The projection is a random walk.** Weekly steps have sd 0.8-1.15 by
  position, fat-tailed (kurtosis ~1.8), with **no momentum** (this week's
  step vs last week's: r = 0.00-0.09). Spread over k games grows as
  sqrt(k): 0.92 / 1.33 / 1.87 / 2.48 at 1 / 2 / 4 / 8 games (slight mean
  reversion by 8). A trend is already in the projection; the honest
  forecast is a widening cone around it, not a continued line.
- **Absences** (byes excluded), per game, by projection level
  (<8 / 8-12 / 12-16 / 16+): RB 13 / 9 / 6 / 6%, WR 14 / 8 / 6 / 6%,
  TE 11 / 7 / 9 / 2%, QB 46 / 32 / 12 / 5% (a low-level QB is mostly a
  backup losing the job). Half of absences last one game; a quarter four or
  more.
- **A persistent error.** Simulating only drift, absences and weekly noise
  was too confident: 65% of actual six-game averages inside the 80% band.
  The projection's error persists across weeks (a player is better or
  worse than his number, every week). Adding a persistent error of
  1.5 x sqrt(level) and scaling absences 1.2x for role loss the injury count
  misses -- both fit on 2022-23 -- gave, on 2024-25: **82% inside the 80%
  band, 52% inside the 50% band, 9% below / 9% above, mean 8.75 vs 8.87
  actual**, and 81-83% at every position.

`roster/futures.py` simulates that, week by week, with byes and the next
man up inheriting part of a missing lead's job; the parameters are refit by
`scripts/fit_outcome_model.py` into `outcome_model.json`. A bug caught while
porting: the first fit counted weeks a player played below 5 projected
points as missed games; the played-week set now includes every game.

### Rest of season, graded
Season-long moves -- the drop that turns out to be a breakout, the add who
never plays -- run on the simulated futures, so they were graded the way
they are used. `streamer.roster.ros_backtest` replays weeks 3, 4, 5, 6, 8
and 10 of 2022-2025: every QB/RB/WR/TE on an NFL roster that week (active,
game-day inactive or on a reserve list) gets the status a platform would
have shown (IR, or the week's injury report), is projected by the
production `project_snapshot` on the games before that week, simulated to
week 17 with the real byes and every lead/backup pair, and scored on what
holding him returned: points per team game, a missed game counting zero.
11,848 player-weeks.

What it found, before any change:

| Season value | Simulated | Actual | |
|---|---|---|---|
| under 4 | 2.15 | 1.44 | too high |
| 4-7 (the waiver tier) | 4.11 | 3.37 | too high |
| 14-18 | 11.86 | 12.83 | too low |
| 18+ | 15.72 | 16.65 | too low |

and 16% of players finished below the simulated 10th percentile. Waiver
fodder looked better than it was and stars worse -- the bias that adds bad
players and lets good ones go. Taken apart:

- **Reserve lists.** 63% of players on IR at a checkpoint never played
  again that season (50% of those just placed there, 80% after six games
  out; 70% below 6 points a game, 43% above 12); the ones who came back
  took a median four games. The simulator brought nearly all of them back
  after about four: 2.5 points a team game against 1.1 real.
- **Availability by level.** Healthy stars played 90% of their remaining
  games; the simulator said 78%. Fringe players played 55%; it said 68%.
  The absence hazard was looked up by the *hidden true level*, which
  carries a persistent error of about +-6.7 points for a 20-point player --
  so in some seasons Josh Allen was simulated as a backup and missed games
  at a backup's 46% a week (his 10th percentile was 3 points a game).
- **Points per game played.** Zero floors on levels and scores lifted a
  low player's simulated average (a 4-7 point back: 6.2 simulated against
  5.4 projected and 5.1 real); stars' outlooks were too wide.

What changed (`scripts/fit_ros.py`, each piece fitted on two seasons and
graded on the other two, then the reverse):

- a measured reserve-list model: the chance of never coming back by season
  value and games already missed, and the wait for those who do;
- the hazard reads the projection (where it has drifted to), with a
  multiplier by level fitted to how often players actually played (x2.1
  below 4 points, x0.7-0.9 above it);
- the persistent error is multiplicative (mean-preserving, cannot go below
  zero), scaled by position and level so the middle half of the simulated
  range holds half the outcomes (x2 for a fringe back, x0.6 for a star
  receiver);
- an offset by position and level so simulated points per game played
  match what players like him scored.

| Held out | 2024-25 before | after | 2022-23 before | after |
|---|---|---|---|---|
| average miss, points a team game | 2.76 | **2.48** | 2.64 | **2.40** |
| bias | +0.34 | -0.17 | +0.45 | +0.08 |
| below the 10th percentile (10%) | 17% | 10% | 17% | 11% |
| above the 90th (10%) | 6% | 12% | 5% | 9% |
| inside the middle half (50%) | 49% | 48% | 50% | 49% |
| players on IR, bias | +1.42 | -0.09 | +1.27 | -0.25 |

Breakouts in the waiver tier (season value under 10, not on IR) -- the
chance the simulation gave against how often it happened:

| | before | after | happened |
|---|---|---|---|
| RB averages 12+ | 5.3% | 4.3% | 4.2% |
| WR averages 10+ | 8.7% | 5.9% | 5.1% |
| WR averages 12+ | 4.8% | 3.2% | 2.1% |
| TE averages 8+ | 11.1% | 10.6% | 9.2% |

Receiver upside was overstated by more than half and is now much closer;
which players break out is ranked as well as before (AUC 0.84-0.90). By
segment: backups whose lead is out now went from +0.84 to +0.44 points a
team game too high (the bands now hold: 8% below, 10% above), rookies from
+0.45 to -0.15, everyone else from +0.26 to +0.02.

Tried and left out: pulling high season values toward the position mean.
Stars do score below their number on average (about 1.3 a game above 18),
but out of sample the shrink lowered the miss only for receivers above 12
(2.99 to 2.92) and raised it for every other position -- the error at the
top is a few collapses, not a uniform overstatement.

Still imperfect: what is left by level changes sign from one pair of
seasons to the other (season-to-season variation, not a fixable lean);
backups whose lead is out still run about 0.4 high; backup quarterbacks
who become starters are under-forecast (0.9% simulated, 2.4% real, for
14+). Players with no NFL games yet are not in the replay -- the platform's
projection stands in for them on the page. Rerun
`python scripts/fit_ros.py` after a season is added.

### Form that fades, and a read that lags
The hub talked the ESPN team into three quarterbacks. Drake Maye was the
only one through week 3. Then Jacoby Brissett and Jordan Love were
recommended as close-call adds (+0.5 to +0.9 points of title odds each) and
both were claimed. The simulation said the three were worth 21.2 points a
week in the QB slot, against 17.9 for Brissett alone with a waiver-wire
quarterback covering his absences. That is a 3.3-point weekly edge from
holding QBs you mostly do not start.

That was checked against what happened. In 2022-2025, from weeks 3-6, every
trio of healthy quarterbacks within two points of each other (14.5-18.5 a
game; 2,037 trios) was played out week by week. Each week the manager
started whichever had the best mix of his projection and his points since,
and a wire QB (14.9) when none could play. Then the same trios were run
through the simulator:

| QB slot, points a week | Real | Simulated (before) |
|---|---|---|
| second QB adds | +0.57 (+0.33 covering absences, +0.24 picking) | +2.05 (+0.28, +1.77) |
| third QB adds | +0.29 | +1.56 |

Covering for an absent starter was right; picking was not. Simulated
managers picked the better of two near-identical quarterbacks far better
than real ones did. Following our own production projections instead of
points-so-far, real managers did worse still (+0.48 and +0.20). Taken apart
on all positions, it was three things:

- **Form lasted too long.** A player's points per game over his next four
  games, against his season value, said this much about the games after
  them: QB 0.33 real, 0.75 simulated; RB 0.46 / 0.65; WR 0.32 / 0.49; TE
  0.29 / 0.57. Per-game levels were also too spread out: half of real QBs
  should land in the middle half of the simulated points per game played,
  and 66% did. The per-player error had been fitted to the spread of
  rest-of-season points per *team* game, which mixes in absences. A level
  error widened to cover them also made form permanent.
- **The read was too clean.** Simulated managers learned how wrong a
  projection was from games without the luck of those games. Now a read
  after k games carries k / (k + 4) of what the games showed, luck
  included.
- **Simulated managers saw too much.** When our production projection for
  a player moved between checkpoints three to five weeks apart, the move
  showed up in what he scored afterwards only in part: QB 0.35 of it, RB
  0.94, WR 0.63, TE 0.66. The moves themselves were smaller than the
  simulator's: QB 2.9 points against 4.1, RB 2.4 / 3.8, WR 1.9 / 3.0, TE
  1.6 / 2.7. A real projection is slow and partial, and it moves on noise.

`scripts/fit_ros.py` now fits four things together (each fitted on two
seasons, graded on the other two). It already fitted availability by level
and points per game played by position and level. The per-player error now
targets the spread of points per game played among players who kept
playing. Two new dials are added:

- **Visibility.** The share of a player's real change (drift, and what
  games revealed) a manager's read catches. Fitted: QB 0.33, RB 0.46,
  WR 0.32, TE 0.34.
- **Projection noise.** Moves in the read that are not moves in the player,
  fading at the projection's own 2.5-game half-life. Fitted: QB 1.7, RB
  0.9, WR 1.0, TE 0.9 a week.

A simulated move is visibility times the real change plus the noise, so
the move's size and its share that holds up give both dials directly.

Held out, against the previous model:

| | Real | Before | After |
|---|---|---|---|
| early form carries on, QB / RB / WR / TE | 0.23-0.46 / 0.45-0.47 / 0.26-0.40 / 0.23-0.33 | 0.75 / 0.65 / 0.49 / 0.57 | 0.32-0.44 / 0.49-0.52 / 0.33-0.41 / 0.31-0.44 |
| projection move, size QB / RB / WR / TE | 2.5-3.1 / 2.4 / 1.8-1.9 / 1.6-1.7 | 4.0-4.2 / 3.7-3.8 / 3.0 / 2.7 | 2.7-3.0 / 2.3-2.7 / 1.8-1.9 / 1.6-1.7 |
| points per game in the middle half (50%) | | 50-72% | 43-57% |
| QB slot: second / third QB adds | +0.57 / +0.29 | +2.05 / +1.56 | +0.60 / +0.25 |
| waiver-tier breakouts, WR 12+ a game | 2.1% | 3.3% | 2.3% |

The average miss on rest-of-season points per team game is unchanged
(2.48 and 2.41 held out). One thing got worse in appearance: 73-76% of
rest-of-season outcomes now fall inside the 80% band, against 78-79%, and
the misses are low. Of the 15% below the 10th percentile, 11 points are
players who played less than half of their remaining games. The simulator
loses the right share of half-seasons overall (WR 10% against 10%, QB 34%
against 37%), but not to the right players: who is about to lose his job
or his season is not in its inputs. The old, wider error hid that by
widening every band, at the cost of the persistence above. Telling those
players apart is the next thing to model.

On the ESPN roster, the third quarterback is now worth 0.13 points of title
odds. The QB slot gets 17.8 a week from all three against 17.0 from
Brissett alone, and no waiver add is a quarterback. Title odds as a whole
fell with the change. A long shot's title rests on upside, and upside
that lasts is rarer than the simulator thought.

### A back whose work has collapsed
Tyrone Tracy Jr. topped the ESPN waiver list in week 4 at 7.6 a game: the
Giants' lead back late in 2025 (13-27 expected points a game), he had 2, 0
and 1 carries in 2026 and was the No. 3 behind Skattebo and Najee Harris.
Three games are three of the seventeen the season value leans on, so it read
a demotion as a dip. In the replay, backs valued 4+ whose last two games
kept under half their earlier opportunity (by 3+ expected points a game)
returned about 86% of what the model gave them -- 0.82-0.93 in every
held-out season -- while receivers, tight ends and quarterbacks in the same
spot showed no such lean (and backs below 4 swung both ways). Those backs'
season values are now cut to 86% (`roster.usage_collapse`), unless the
drop is an injury the simulation already plays out; the card says so.
Re-run through the replay, the corrected backs are simulated at 4.07 points
a team game against 4.17 real (5.0 before). Tracy goes from 7.6 to 6.5.

### The real depth chart decides who is next in line
The lead at QB, RB and TE is still the player with the most season value;
who comes *next* -- the handcuff the simulation hands the job to if the
lead goes down -- now follows Sleeper's depth chart where it has the team's
room (matched by name, team and position: its ids for the other platforms
are mostly blank), and value otherwise. The model ranked the Giants' backs
Skattebo, Singletary, Tracy, Harris; Sleeper has Harris second. Sleeper
lists an injured starter below his backup (Braelon Allen first, Breece
Hall second), which is why the lead stays the lead by value.

When the lead is *already* out, the backup standing in is still the one
getting the work: the share he inherits was measured on snaps, and a depth
chart can lag them. The first version let the depth chart choose there
too, and moved Miami's job from Ollie Gordon II (8.3 expected points a game
over his last two, with Achane on IR) to Jaylen Wright (8% of the other
snaps) because Sleeper listed Wright first -- Gordon's value fell from 9.4
to 5.8 and the page told you to drop him. That backup now stays next in
line ahead of the depth chart. The depth chart cannot be replayed --
Sleeper keeps no history -- so the replay runs without it.

### The season simulator
Every rostered player (and the top free agents) gets simulated futures;
each simulated season, every team starts the best lineup it could *see*
that week, the regular season is played on the league's real schedule on
top of current records (median game if played), seeds go by record with
the league's tiebreak, and the playoffs are the fixed bracket with byes and
multi-week rounds. On the real ESPN league (10 teams, 14-week season, 6-team
playoffs) 6,000 seasons take about 6 seconds; simulated weekly team scores
average 122 against 124 in real games so far.

Three corrections found by running it on the real league, each of which
would have made depth look far more valuable than it is:

- **Replacement level.** With rosters frozen, a team whose only QB was on
  bye or hurt scored zero at QB, so every backup QB looked like +2 points
  of title odds. Real managers pick up a replacement. A slot whose best
  rostered option falls below the second-best free agent at the position
  (the best D/ST or kicker) is now filled at that level.
- **What managers can see.** The first version let every manager know each
  player's true level from week 1, so they always started the right one.
  The simulation now keeps a visible level -- the projection plus what the
  games have revealed, learning half of its error in ~4 games -- and
  lineups and claims are made on that, while scores come from the truth.
  The six-game calibration (82% in the 80% band) is of scores, so it is
  unchanged.
- **Locks are about this week.** Players whose game had kicked off were
  excluded as drops; waivers process after the games, so they are not.

### Waiver moves in title odds
For each top free agent (per-position quotas, so backup quarterbacks cannot
crowd out backs and receivers) and each plausible drop, on the same
simulated seasons:

- **now**: P(title) adding him and dropping the other from now on;
- **wait**: P(title) holding, and claiming him the week after he breaks out
  (his visible level beats the drop's by 2 and his own start by 2) -- won
  only if your priority beats every rival who also claims;
- **priority cost**: on a rolling waiver order, claiming sends you to the
  back; the cost is the most valuable future wait-and-claim among the other
  top free agents, at your rank against last.

Rival claims: each rival claims a breakout with probability (share of teams
averaging a pickup a week) x 0.35 -- about 2-3 claims per breakout in an
active ten-team league. The 0.35 is an assumption, stated on the page:
failed claims are not published, so it cannot be fitted. Verdicts: **claim
now** when now beats max(wait, standing pat) by more than the priority cost
and by twice the paired simulation noise; **close call** when the edge is
positive but inside the noise; **worth adding, but wait** when waiting is as
good. On the real league at week 3 the best move was Hunter Henry for
Kaelon Black: +1.0 points of title odds now, +0.4 waiting, priority worth
0.3 -- an edge of +0.35 against noise of +-0.40, a close call.

Not yet modelled: rivals getting stronger when they land a breakout you
passed on; FAAB bidding (neither league uses it); trades.

A toss-up never includes a drop priced below standing pat: inside the noise of
the best drop is not a fair alternative to it if it lowers your odds (a card
once offered "Gadsden (12.2%) or Higbee (11.7%)" against 12.0% standing pat).

### Behind in the standings: upside, and the games that matter
A team behind needs seasons where something breaks right, so a player's
spread is worth more to it than to a leader. No multiplier is bolted on for
that: waiver moves are priced in P(title), which already counts only the
seasons that end in a title, so it weighs upside by how far behind you are
-- more at 5% than at 25%. What was missing was the upside itself:

- **Rookies' futures were drawn like veterans'.** Their projections move
  23% more over a month (second-year players 4%), measured with the drift
  in `outcome_model.json`. The simulated walk is now widened by that
  factor. Their expected rise is already in today's projection, so the
  mean is left alone.
- **Upside plays never reached the list.** Candidates were the best free
  agents by average plus spread, so a back one injury from a lead role,
  whose average is low, was never priced. Up to three of each kind are now
  priced on purpose -- next-man-up backs behind a healthy lead, rookies,
  players whose opportunity just rose -- and each card says which kind.

**Must-win weeks.** For each remaining game, every simulated season is
replayed with that one result forced to a win and then a loss, everything
else held as it fell: the swing is what that result is worth to your
playoff and title odds, including what it does to the opponent's record,
so a game against a rival for the same spots swings more. A week is
flagged when its swing is at least 1.25 times the average and 10 points.
With it, the playoff odds by final win total show the record that gets in.
In the ESPN league at week 3 (0-2, about to be 0-3) no game stood out --
each was worth about 14 points of playoff odds -- and the record told the
story: 6 wins got in 29% of the time, 7 wins 87%, on a pace of 5.4.

Pricing the extra candidates is kept affordable: the priority cost is
computed once rather than per candidate, and each candidate is priced
against his four likeliest drops rather than six.

### When drops tie, keep the player others still value
A waiver plan (Meyers, Brissett, Sadiq) dropped Xavier Worthy and Brian
Thomas Jr., both widely rostered. On our projections they were the
weakest receivers, but pricing the alternatives showed the choice of the
last drop was a coin flip for the title: dropping Terrance Ferguson instead
of Thomas Jr. came out at 7.00% against 6.80% (noise +-0.26). The proxy
that picks drop-sets had broken the tie by our projection alone, ignoring
that a player the market still values (Thomas Jr. 9.7 a game, Ferguson 6.3)
can be traded -- and that cutting him hands him to a rival for nothing.

Now, for single moves and plans, drops within 0.2 points of title odds of
the best are treated as ties, and the tie goes to cutting the player the
market (the perception model, consensus included) values least. It is a
tie-break, not a trade-off: a drop that costs title odds is never swapped
in for asset value -- Kenny Gainwell, valued less by the market than either
receiver but more by us, would cost 0.8 points to cut, and stays. The plan
card says when it kept someone and why.

**Superseded: toss-ups are shown, not decided.** The tie-break then cut Kyle
Pitts, and when that was priced directly, keeping him and dropping Worthy
came out slightly ahead (4.62% against 4.27%, noise +-0.32). A fixed
0.2-point tie band is narrower than the simulation's noise, so which way it
fell was luck. Now a drop is a toss-up when the paired difference in title
odds is within two standard errors: the simulation cannot tell the options
apart. All of them are shown with their title odds ("drop Worthy (4.6%) or
Pitts (4.3%)"), and the card adds what the market sees each at, for a
manager picking by feel (a name that can still be traded, a hunch about a
role). Single moves list the best first. A plan changes the drop the
screening chose only for one clearly better, beyond the noise: taking the
luckiest of eight noisy estimates would have overstated the plan (it
turned a +0.8 plan into +1.6). Each alternative is offered once, at the
step where it is worth most. At week 4 in the ESPN league most drops are
toss-ups between two to four players, which is the honest answer: at that
level of detail the season is not predictable.

### Your roster, valued on the same seasons
The Roster tab lists every player you have with four numbers. Season value
(points a game when he plays) and points a week -- his simulated average per
remaining week once injuries, byes, a lost job and the next man up have
played out, with the 10th-90th percentile of that average, his floor and his
upside. Then his **title worth**: how many points of P(title) you lose
without him, his spot filled from the wire, on the same simulated seasons
the hub prices every move on. That is the number to compare across
positions -- a kicker or a third quarterback who projects well is worth next
to nothing to a title, because the wire or the bench covers him -- and the
cost of dropping or trading him. Last, what other managers see him worth (the
trade model's view): far above ours is a player worth more traded than
held, far below a player worth more to you than in any offer. A worth inside
twice its standard error is shown grey.

Title worth also decides which drops get priced. A waiver add used to try
the four players with the lowest season value plus spread; a third
quarterback at 15.7 a game was never one of them, though he barely moves
your title odds. Drops are now tried cheapest to the title first, with the
cheapest at the add's own position always among them (the one he replaces,
whose loss he covers), and the simulation still decides between them. The
same order picks this week's pickup drops, the drops a waiver plan draws
from, the drop that prices waiver priority, and the drop watch. On the
week-4 rosters it changed no recommendation -- the drops it newly priced
lost to the ones already chosen -- but it is now the title, not a proxy for
it, that decides who is even considered.

Cheap to your title is not the same as worthless. On the live week-4 page
Josh Jacobs -- three games missed, his work halved -- was the third
cheapest on the ESPN roster at +0.6 points, while the market still saw him
at 14.1 a game and the hub's best move was trading him. A drop candidate
the market values a point or more above us is marked "trade, don't drop",
in the drop watch and on the Roster tab alike.

### A player gone for more than a season is not injured
Brandon Aiyuk was recommended as a pickup. He last played in October 2024
and is on the 49ers' reserve/left-squad list, but ESPN tags him OUT, and a
player with an injury tag kept his history's value (11.9 a game) and was
simulated as a short absence. The rule was right for a player hurt a few
weeks ago and wrong for a holdout, the reserve/left-squad list or a long
suspension. Now a player who has not played in more than a season (18+
weeks) has no rest-of-season value unless his platform projects him this
week, with a note saying so. A player hurt partway through last season
keeps his value. Beyond Aiyuk this zeroed Joe Mixon, Tank Dell and James
Conner (all tagged, none having played in over a season); the rest of the
players it touches had no value already.

### Grading the projections, and the FantasyPros consensus
"How good are the projections?" deserves a running answer, not an
impression. Every refresh already logs, before kickoff, our model's number,
our final number (model, platform and betting market blended), the
platform's projection and the betting props for each player. The scorecard
joins that log to what the players scored and grades every source two ways,
each on the players it covered with our final number graded on the same
players beside it:

- **start/sit** -- of any two players at the same position, did it rank the
  one who scored more higher (rankings can take this test too);
- **average miss** in points, for sources that give points.

Week 3 of 2026, first grade: in the ESPN league our final number went
73.0% on start/sit against ESPN's 72.3% on the same 217 players, missing by
4.68 against 4.83; in the Yahoo league 69.3% against Yahoo's 67.8% (76
players). Betting props were level with our final number on the players
they priced. One week is noise; the table on the page accumulates.

(An earlier quick check that had ESPN slightly ahead graded the wrong
column -- our number before the market blend -- and only projections logged
before the 1pm games, so late games were graded on stale numbers.)

**FantasyPros** (with the `FANTASYPROS_API_KEY` secret) adds three things.
Their rest-of-season consensus rank, this week's rank and this week's
projection are attached to players at publish time:

- **graded** in the same scorecard (weekly), and our season values are
  graded against their rest-of-season ranks by rank correlation with the
  points a game each player scored since, once three weeks have passed;
- **folded into the market view** used for trade acceptance -- managers
  read these rankings -- as the market value of a player's consensus rank,
  at a provisional half weight until `scripts/fit_perception.py` measures
  it against Yahoo's rostership;
- **flagged** on hub rows and waiver cards where the consensus is well off
  our view (5+ ranks and 30%), a second opinion before acting.

Their data is theirs: it is cached on the runner only
(`data/raw/fantasypros/`, restored between runs, ignored by git), never
committed, and the public page shows only analysis derived from it --
grades and "consensus is much lower on him" -- credited to FantasyPros.
Their ranks and projections themselves are never displayed: under their
API licence (personal, non-commercial use; August 2026 guidance) that is
redistribution, which requires a Commercial agreement, while published
analysis based on the data is allowed with conspicuous credit. There is no
switch to show them, so it cannot happen by accident. The probe
(`streamer fantasypros-probe`, or the workflow's `fantasypros-probe` job)
prints status, field names and counts, never values or the key.

### The next man up, speculated on
Waiver pickups are bets on a change in opportunity. Braelon Allen was #1 on
RotoBaller's and FantasyPros' lists the week Breece Hall hurt his quad
(week-to-week, maybe a game or two, maybe more). The tool did not rank him at
all, and the comparison turned up three problems.

1. **He was never priced.** The title engine considered the best free
   agents by season value, plus handcuffs behind healthy starters. A backup
   starting now because the lead is out fits neither: his season value
   assumes the lead comes back. Free agents stepping in for an absent lead
   are now always priced (two per position; the reason reads "stepping in:
   Breece Hall is not expected to play").
2. **Backups take more of the job than the model gave them.** From every
   2021-2025 absence of a lead (the team plays, he does not), the share of
   the gap in opportunity that best predicts the next man up's first game,
   each season held out in turn: RB 0.55, QB 0.60, TE 0.35 (it had been
   0.35, 0.30, 0.10). Every held-out season picked about the same share, and
   the old values had left these players about 2 points a game
   under-projected (RB bias +2.1 -> +0.4, QB +2.2 -> +0.2, TE +2.0 -> +0.2).
3. **How much of the job he gets is itself a gamble, and it can stick.**
   The share varies a lot from one absence to the next, beyond game-to-game
   noise (spread 0.8 at RB): sometimes he becomes the bell cow, sometimes a
   third back gets the work. When the lead returns, the backup kept about a
   quarter of what he took over (pooled, 99 returns). Backups who took 80%+
   of the gap kept half or more of it a third of the time, the Rico
   Dowdle case. Leads came back at 90% of their volume.

The season simulation now plays this out. The lead's absence is drawn from
the measured lengths (half last one game, a quarter four or more), so how
long Hall is out stays uncertain. The backup's share is drawn fresh for each
absence. When the lead returns, the backup keeps a quarter of his takeover
and the lead loses it. The part of the backup's season value that came from
the absence is taken out of his starting level, because the simulation now
plays the absence out week by week and would otherwise count it twice.
What it is worth still depends on your lineup. For the ESPN team, Allen at
about 9.5 a game while Hall is out competes with your flex options, so he
priced about even. A team with a hole at RB would see it differently.

### Who else is in the backfield
Every backup was expected to take the same share of an absent lead's work
(0.55 at RB, with a wide spread). The tool read box scores and platform
tags, and a back who never touches the ball has no row in a box score. It
could not see that Isaiah Davis had not played an offensive snap for the
Jets, which left Braelon Allen as the only other back.

Snap counts can see it. They come free from nflverse (Pro Football
Reference), the same provider as the box scores, and cost no API credits.
The next man up's **concentration** is his share of the position's offensive
snaps that did not go to the lead, over the team's last four games. On
2021-2025 running back absences (93 with snap data, each season held out in
turn), predicting his first game as `(volume + share x gap) x efficiency`
with `share = 0.62 + 1.38 x (concentration - 0.66)` beat one share for
every backup: RMSE 7.93 -> 7.46, better in all five seasons. Over whole
absences, backups with 75%+ of the other snaps took 0.80 of the gap, and
those under 50% took 0.33. The share is kept between 0.1 and 0.9.

Tight ends did not pass. The relationship ran backwards (the second tight
end with the most snaps is often a blocker) and held in only 3 of 5
seasons, so they keep the one position share. A position is kept only when
it is better overall and worse in at most one season
(`scripts/fit_next_man_up.py` -> `next_man_up.json`). A backup whose name
the snap data does not have is treated as unknown, not as a back who never
plays.

The concentration sets his share in this week's projection and his mean
share in the season simulation (where it is still drawn per absence, and
he keeps a quarter of it once the lead is back). Allen, with 100% of the
Jets' other RB snaps, now projects 12.5 this week against 11.1 (ESPN has
12.8). Ollie Gordon, with 92% of Miami's, is worth 12.0 a game for the
season as the lead back once Achane is out for the year. The card says it:
"next man up: Breece Hall is not expected to play, and 100% of his team's
other RB snaps have been his".

Sleeper's free player database (no key, about once a day) has each team's
current depth-chart order and injury details. It is next, once a probe
(`streamer sleeper-probe`, the workflow's `sleeper-probe` job) confirms
what it returns: this sandbox cannot reach it, but the runner can.

### This week plays at this week's numbers
The season simulation valued every week, the one in progress included, at
each player's season level. That undersold exactly the pickup a waiver
list is built around: with Breece Hall and Josh Jacobs both out, Braelon
Allen projects 11.1 this week and would start for the ESPN team over Kenny
Gainwell (7.7), but the simulation had him at 9.5 against Gainwell's 8.4.
The week in progress now plays at each player's projection for it --
matchup, the platform's and the betting market's numbers, the chance he
sits (the simulation flips that coin itself). Later weeks keep the season
level. For a next man up, the share of the lead's work the simulation
already expects of him that week is netted out, so it is not counted twice.

Allen still priced at about +0.1 for that team. Starting one week at RB2 is
worth about three points in a week worth about a point of title odds per
win, and once Hall is back he does not start there. The upside plays that
were priced and fell short are now listed under the waiver moves with what
each adds ("also priced"), so a name on every waiver list can be seen to
have been considered, and what he would do for this roster.

### An absence that has already run keeps running
Josh Jacobs has not played this season (the commissioner's exempt list).
ESPN tags him day-to-day and projects zero. The simulation drew his absence
fresh from the measured lengths, so he was back next week 45% of the time,
and the ESPN team's backfield looked healthier than it is. Every player now
carries how many of his team's games in a row he has missed, and an absence
in progress draws its remaining length from the same measured distribution
conditioned on having lasted that long. Three games in, an absence ends the
next week about 31% of the time instead of 36%, and runs about 3.4 more
games on average instead of 2.8. The effect is modest because the measured
lengths are not very heavy-tailed. A suspension or an exempt list with no
set end is probably longer than an injury of the same age, but nothing in
the feeds tells them apart, so a note says how long he has been out.

### Claim order spends priority where you would lose the player
Plans listed claims in order of each pickup's own value, with Jacoby
Brissett first. But on a rolling list the first successful claim sends you
to the back, and every claim after it is processed from there: you get
those players only if nobody else claims them. Priority is worth most on
the player someone else would take. A backup quarterback in a one-QB league
mostly clears without it.

Each rival now claims a free agent with a chance that depends on need and
news, scaled by how active he has been:
- he would start for them (this week or on season value): 50%;
- he is starting for an injured lead, and on every waiver list: 25%;
- otherwise: 5%.

These rates are assumptions, like the breakout-claim rate: failed claims
are never published, so they cannot be fitted. The first claim goes to the
pickup whose value times (chance someone claims him minus chance someone
ahead of you does) is largest. The rest follow by value times the chance
nobody else claims them. In the ESPN league at #3 of 10: Sadiq would start
for 6 of 9 rivals (someone claims him 97%, someone ahead of you 43%), so he
goes first; Brissett would start for 1 (63%, 5%). Single-move cards now
give the chance another manager claims him. Plans show what to claim, in
order, and what to drop as a set ("Thomas Jr., Worthy and one of Ferguson
(5.7%) or Shakir (5.6%)"), because which add is paired with which drop does
not change the roster that results. A plan's percentages are the whole
plan's title odds; a single move's card prices that move alone.

Two corrections after the first run. "Would start for them" had counted
any edge at all: Brissett at 17.0 against Jalen Hurts at 16.9 made Team
Morris a likely claimant, and his claim chance came out at 63%. A claim now
needs a clear upgrade of 1.5+ points a game, and Brissett drops to 30%. The
order also leaned on each pickup's value on its own, which carries the
simulation's noise (+-0.3 points). In one run that noise put Meyers or
Brissett first, when what priority is worth on each was 0.15-0.19 points
either way. Every add in a plan helps, so each value is taken halfway to
the plan's average, and in a close call the contested player goes first:
Sadiq (87% claimed, 34% by someone ahead of you) before Brissett (30%, 5%).
The card shows what priority is worth on each.

### A season-ending injury is not a long absence
De'Von Achane tore his ACL and was a free agent in the ESPN league, still
worth 13.7 a game to the model: ESPN tags a season-ending injury and a
four-week one the same way (IR), and the simulation brought him back after a
few games. Nothing in the platforms' feeds says "season over", but the
FantasyPros rest-of-season rankings do: experts stop ranking a player who
will not play again this season and keep ranking one who will be back. So
an injured player on a long-term tag whose value would put him in the top
half of the players ranked at his position, and whom the consensus does not
rank, is now out for the season: no value, with a note. It only applies
when the consensus is seen ranking some injured players (two or more, a
quarter of those judged), so a feed that leaves out every injured player
cannot zero them all. Players on shorter tags keep the simulated absence,
whose length stays a draw.

### A new team is a new role
Zach Ertz was the top waiver add in the ESPN league and on nobody's list.
The Eagles signed him to their practice squad as a stopgap for Dallas
Goedert; in his one game he had 2 targets, and ESPN projected 3.4 points.
We had him at 8.9 a game, because his volume came from his last 17 games,
16 of them as Washington's starter. A player's role belongs to his team,
and the model did not know he had changed teams.

On 2022-2025, players with games for another team in their window (2,580
player-weeks projected 5+) were projected 0.9 a game too high; players who
had not moved were on target (+0.1). The miss was largest before they had
played for the new team: 1.6 with no games yet, 2.2 for a mid-season
signing. So their old-team games now count less toward their volume: at a
fifth of the weight, the best in every held-out season, average miss went
from 3.13 to 2.99, better in every group by games played for the new team.
Efficiency (points per opportunity) is the player's own and keeps every
game. The platform's current team overrides the box scores, so a player who
has just signed is caught before his first game. Ertz now projects 6.5, and
the note says why. Movers are still a little high after the change (about
0.5 a game): some move because they are declining, which the discount does
not try to read.

### A teammate back from an absence
Asked about a trade for Jaylen Warren: Rico Dowdle had missed weeks 3-4,
Warren's carries had gone from 10-11 a game to 17, and Dowdle was due
back. The volume model reads a player's own games, the recent ones most;
it did not know who else was on the field. The next man up covered one
direction -- a lead out now, his backup inherits part of the gap -- but not
the other: when the man comes back he takes his work back, and the games
his teammates had without him kept them valued as if he were still out.

On 2022-2025, against players of the same projected volume, players whose
last four games included one a regular teammate at their position (5+
expected points a game) missed this season, and who was playing again:

- a player who had stood in for the bigger role -- the next man up handing
  the job back -- was projected too high by 1.2 a game at RB (+-0.2), 0.8
  at TE, 0.3 at WR;
- a lead whose second back returned, 0.4 (+-0.35), not clearly different
  from zero: the 17-game anchor and the 2.5-game half-life already fade a
  two-game bump. Leads whose work rose 2+ expected points while the other
  man was out ran 0.8-1.0 high, on few cases.

What a teammate absorbs in the first game of an absence: the busiest
remaining back takes 0.52 of the gap when the lead is out (the next man
up's 0.55), and the lead takes 0.32 of a missing second back's volume --
about 2 expected points a game, which nothing priced. Receivers spread a
missing receiver's targets too thinly to see in any one of them.

So those games are now read less what he was expected to absorb in them:
`bigger` of the gap when the man coming back had the bigger role (measured
from the player's volume in the games they shared), `smaller` of the
returning man's volume when he had the smaller one, scaled by the returning
man's chance of playing -- this week from his tag, the rest of the season
nearly all of it (`roster.teammate_back`). Fitted walk-forward
(`scripts/fit_teammate_back.py`), each position's pair picked on three
seasons and scored on the fourth, on the player-weeks it moves:

| | bigger | smaller | next-week RMSE | bias |
|---|---|---|---|---|
| RB | 0.65 | 0.10 | 6.14 -> 6.06 | -0.67 -> -0.07 |
| WR | 0.35 | 0 | 6.61 -> 6.58 | -0.17 -> +0.11 |
| TE | 0.35 | 0.10 | 5.13 -> 5.09 | -0.35 -> -0.06 |

each better in all four seasons. Replayed through the season checkpoints
(weeks 3-10, real injury tags), against rest-of-season points per game
played: RB bias -0.75 -> -0.18 (RMSE 3.32 -> 3.20), WR -0.55 -> -0.11
(3.05 -> 2.97), TE -0.23 -> +0.12 (2.52 -> 2.48), every season better at
every position; for the players cut 0.3+ -- the ones whose card says so --
-0.80 -> -0.03. TE first fitted at 0.5 overshot in the replay (+0.22) and
was set to 0.35, which was better in every season in both tests.

Two guards. Quarterbacks are left out: a backup who does not play leaves no
box score, so his absence cannot be told from a seat on the bench. And only
a teammate who has played for the team this season counts: Salvon Ahmed,
last seen in 2023 and listed by Miami without a tag, was read as a back
coming back to take Ollie Gordon II's work.

Warren goes from 13.6 to 13.3 a game (Dowdle is questionable, so this week
counts 72% of it). Davante Adams, who drew 10 and 13 targets while Puka
Nacua missed weeks 2-3 and 6 and 9 with him, goes from 16.6 to 16.3.
Michael Mayer, with Brock Bowers back, from 8.6 to 7.9. In the season
simulation a lead still gains nothing when his second back misses a future
game (only a backup inherits from a lead); his season value, measured on
games that include his partner's usual absences, carries that on average,
and adding it did not hold up (below).

### The next man up, later in an absence: tried, not adopted
Once a backup has three or more games in the job, his own recent games carry
the takeover and the inherited share is added on top: on 2022-2025 (2021
included for the fit), running backs in the fourth game of an absence or later
were projected 1.6 a game too high, while in games one and two they were
still 1.4 and 0.5 too low. Three fixes were tried on the same absences:

- the share taken from his volume before the absence began (0.55-0.8 of
  that gap): bias by game evened out, but the error grew (RMSE 7.90 ->
  8.04-8.23 at RB, 4.83 -> 5.07-5.41 at TE) -- what he has actually been
  given since the lead went down says who got the job, and throwing it away
  costs more than the double count;
- the larger of that and his current volume: also worse (7.94, 4.97);
- a share by game of the absence, fitted on four seasons and scored on the
  fifth (RB about 0.6, 0.4, then 0): RB 7.90 -> 7.79 overall but better in
  only 2 of 5 seasons; TE worse (4.83 -> 4.89).

None passed the rule used everywhere else (better overall, worse in at most
one season), so the next man up stays as it is. About 60 backs a season
reach a fourth game in the job; revisit with more seasons.

### A team's targets are shared
Each receiver's volume is projected on its own, so nothing kept a group's
projections adding up to what the team actually throws them: a receiver out
left his targets nowhere, and a group of healthy receivers could be projected
well past the team's usual total. For each team and position, the usual total
is the mean of the group's expected points over the team's last 8 games
(last season's games fill in early on); this week's projected total is the
sum of the projected volumes of the players expected to play (in the team's
last game, or listed by the league and back from a miss, each at his chance of
playing). Each player's volume is scaled by (usual / projected), the ratio
capped at +-30%, to a power.

Walk-forward on 2022-2025, weeks 4-18, the players who played:

| Position | Power | RMSE | Seasons better |
|---|---|---|---|
| WR | 0.3 | 6.034 -> 6.016 | 4/4 |
| WR | 0.5 | 6.034 -> 6.016 | 4/4 |
| WR | 0.75 | 6.034 -> 6.031 | 1/4 |
| TE | 0.5 | 4.996 -> 5.012 | 1/4 |
| RB | 0.5 | 6.161 -> 6.107 | 4/4 |

Receivers take it. The 0.3 power is used: the same gain as 0.5, but no
receiver moves more than about 10% (against 16%), and 13% move 8% or more
(against 31%). Counting only this season's games once four are in, or
weighting last season's at half, changed nothing.

Tight ends were worse: one tight end's role is not the next one's.

Backs were then tested on top of the next man up, which already hands a
missing lead's work to the backup -- the worry was counting it twice. Same
replay, 5,033 RB player-weeks, the next man up applied as production does
(171 team-weeks with a lead out), the group scaled around his boost:

| | RMSE | heirs: bias |
|---|---|---|
| next man up alone (production) | 6.100 | +2.38 |
| team share alone | 6.107 (1/4 seasons) | |
| both, power 0.3 | 6.068 (4/4) | |
| both, power 0.5 | 6.058 (4/4) | +1.56 |

No double count: with the next man up the heir is still projected 2.4 a
game low, and the other backs on those weeks about 1.0 low, with nothing
handing them anything. Leaving the heir out of the scaling was about 0.01
worse. Power picked on three seasons and scored on the fourth chose 0.5
every time (2022 6.268 -> 6.245, 2023 5.941 -> 5.872, 2024 5.941 -> 5.894,
2025 6.226 -> 6.195), so backs use 0.5 and receivers 0.3. Backs move more:
about a quarter of RB weeks by 8%+, at most 16%. The replay knew who
played; live, a questionable back counts at his chance of playing, so a
backfield of two questionable backs lifts each a little in case the other
sits.

This week only. The season value is unchanged: who is out by then is not
known, and the season simulator already plays each absence.

### A lead's gain when his second back is out: tried, not adopted
Looking back, the effect is there: on 2022-2025 checkpoints (weeks 3-10,
534 lead/second-back pairs), a lead's rest-of-season error rises 0.33 a
game (se 0.10) per expected point of his partner's volume times the share
of games the partner went on to miss -- the same 0.32 measured in a single
game. Leads whose partner never missed ran 0.77 high; those whose partner
missed 6+ games, 1.04 low. On average it washes out (-0.10): the season
value, measured on games that include the usual absences, already carries
it.

Played through the season simulator -- while the partner is out, the lead
gains a share of his level, taken back out of his baseline at the
partner's expected absence rate -- shares 0.20/0.32/0.45 moved rest-of-
season RMSE 4.617 -> 4.570-4.588 overall but, picked on three seasons and
scored on the fourth, were worse in 2023 and 2025; a paired bootstrap
puts every change inside noise. Skipping the gain for an absence already
under way, or counting it in the rate, was never picked. Adding the gain
without taking it back out simply raises every lead (+0.33 a game played
too high). Not adopted; the simulator reproduces the effect correctly
(within-pair slope 2.0 against 2.2 real) if more seasons make the case.

One thing it surfaced: simulated leads fall 0.59 a team game short of what
they scored but only 0.15 a game played -- the gap is mostly in how often
they play, so the absence rate for lead backs may be a little high.
Rechecked after "Who loses his season" refitted the hazard by level: lead
backs are simulated to play 86.8% of their team's games against 87.6%
real. Leads valued 16+ still play 2-5% more than simulated in each season,
but that is about 15 players a season and it does not show in their
points (season-value error -1.3 to +1.7 by season), so no separate rate
for them.

### Who loses his season
Rest-of-season 80% bands held 75% of outcomes, short on both sides (12.2%
below the 10th percentile, 12.4% above the 90th), and 9.5 of the 12.2 low
points were players who played under half their remaining games. The
simulator lost about the right share of seasons (32.8% simulated, 34.7%
real) but not to the right players (AUC 0.75-0.79).

A logistic on "plays under half of his team's remaining games", over the
simulator's own chance, fitted on three seasons and scored on the fourth
(10,135 healthy or questionable player-checkpoints, 2022-2025, weeks 3-10),
lifts that to AUC 0.82-0.85 in every season. What says he will lose it,
beyond what the simulator already expected:

- the share of his team's games he has played: the biggest (odds about 6x
  for none against all; a third or fewer, 67% lost against 46% simulated);
- games in a row missed while healthy -- benched or scratched (1/2/3+: 42,
  62, 73% real against 32, 38, 55%);
- the share of last season he missed (3.1x for all of it), or no games last
  season (1.6x);
- tight end (1.9x; 30% real, 19% simulated), quarterback (0.58x);
- depth rank (1.14x a spot) and season value (1.8x per log unit: the
  simulator's level effect was too steep).

Little once these are in: recent snap share, falling opportunity,
efficiency, a team change, draft capital, injury tags and practice status
(recently injured players lose fewer seasons -- they tend to be starters).
Age helped a little (1.09x a year) but is not in the data production
reads, so it is left out.

How it enters the simulator mattered. Scaling each player's absence hazard
moved availability by level (stars playing 88% against 81% real) and
narrowed quarterback bands to 60%: a backup made to sit more never gets
the upside of taking over. Instead each new absence ends his season with
his own chance (`futures.season_loss`, base 12%, capped at 90%), and the
hazard by level was refitted so simulated availability still matches.
Held out:

| | in 80% band | below q10 / above q90 | RMSE | bias |
|---|---|---|---|---|
| before | 75.4% | 12.2 / 12.4% | 3.432 | -0.107 |
| low side widened only | 76.7% | 11.6 / 11.7% | 3.432 | -0.098 |
| one 12% for everyone | 79.0% | 9.5 / 11.6% | 3.429 | -0.093 |
| hazard scaled by player | 77.0% | 11.3 / 11.7% | 3.403 | +0.020 |
| **season-ending chance by player** | **79.7%** | **8.8 / 11.5%** | **3.391** | **-0.090** |

Coverage by season 79.5/81.9/77.3/80.1% (from 75.4/77.2/72.9/76.0%), RMSE
better in every season, bias level or better in three (2025 +0.086 ->
+0.102). By position: QB 66 -> 72%, RB 79 -> 81%, WR 77 -> 80%, TE 76 ->
84%. Production reads only what it already has: this season's and last
season's games, the depth role, and the games missed in a row; a player
out or doubtful has his absence drawn from his tag instead, and a bye is
not an absence. The high tail (11.5% above the 90th percentile, QB 15%) is
what is left.

`scripts/fit_season_loss.py` refits it from the rest-of-season backtest's
checkpoints, on the same inputs production reads
(`futures.season_loss_inputs`, counted by `projections.season_loss_counts`),
over a simulator already at the base share. Run in week 5 of 2026, it
reproduced the study (the same 10,135 cases; held-out AUC 0.835, 0.849,
0.826, 0.826 against the simulator's 0.764-0.790) with coefficients close to
the shipped ones except QB (-0.54 -> -0.19), RB (-0.19 -> -0.05) and season
value (0.80 -> 0.67) -- the base share in the simulator already covers part
of what those carried, and depth rank is read from the role. The shipped
values stay: they are the ones graded end to end above. After a refit,
`scripts/fit_ros.py` matches the hazard by level again.

### Publishing without committing the page
Every refresh committed the rebuilt page, its data and the team views to
`main`: 126 commits in a week. Packed, the whole repository was 47 MB after
three weeks (about 16 MB a week, 0.8 GB a year -- far less than the raw
5 MB-a-commit it looks like, since the pages compress well against each
other), but it is all churn: `docs/index.html`, `docs/latest.json`,
`docs/views/` and the current week's archive page change on every run, and
every clone carries every version.

With Settings > Pages > Source set to **GitHub Actions**, the workflow
(`weekly.yml`) deploys `docs/` as a Pages artifact and no longer commits
those files. It asks GitHub how the site is served each run
(`build_type`: `workflow` or `legacy`), so nothing changes until the setting
is switched and either way can be restored by switching it back.

- Not committed: `docs/index.html`, `docs/latest.json`, `docs/views/`
  (gitignored; the first deployed run takes them out of git). The current
  week's archive page is committed only when the week is published, not on
  refreshes.
- Still committed: `results/`, `reports/`, `data/leagues/` -- the state the
  next run reads. (`data/leagues` is the largest part of the raw churn; its
  past weeks never change again, so it packs well, but it could be next.)
- `docs/views/` is state, not just output: a game-day refresh reuses the
  last run's panels (`publish.read_me_cache`). It is kept between runs with
  Actions cache. If the cache is evicted, the next run rebuilds the views
  from scratch -- slower, same result.
- A run that does not rank (probes, scoring only) deploys nothing, so the
  last deployed page stays up.

### A record of missed games
The season simulator started new absences at one rate for everyone at a
position and projection level. Two things a manager can see say more,
measured over every game a contributor played, 2022-2025 (did he miss his
team's next game?), each season fitted on the other three:

- the share of his team's games he has missed this season: the biggest
  (odds about 3.5x for a player who has missed most of them against one who
  has missed none) -- re-injury, a role already slipping;
- the share of last season he missed (1.8x for all of it).

Age said nothing once the level was known (older players a touch higher,
younger a touch lower, worse held out in 2022), so it is left out.

`futures.hazard_mult` turns the record into a multiplier on the odds of a
new absence (fitted as a logistic over the position-and-level rate, centred
so the average is unchanged, clipped to 0.5-3x); a healthy player with a
full last season sits at about 0.75x. Applied to the rate instead of the
odds it made two seasons worse. Next-game log loss, held out, fell in every
season (0.324/0.292/0.278/0.283 -> 0.318/0.286/0.278/0.281).

Quarterbacks are left out: with them in, availability improved but their
80% bands narrowed (2024 76% -> 70%) -- a backup made to sit more never gets
a starter's upside, as "Who loses his season" found. Without them, in the
replay (each season simulated with the fit from the other three), for
healthy and questionable players:

| | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|
| games-played share, squared error | .0697 -> .0646 | .0667 -> .0600 | .0697 -> .0656 | .0690 -> .0670 |
| points per team game, miss | 2.456 -> 2.426 | 2.315 -> 2.264 | 2.660 -> 2.629 | 2.485 -> 2.446 |
| in 80% band | 77.6 -> 78.6% | 80.4 -> 81.4% | 74.7 -> 75.9% | 76.2 -> 77.2% |
| quarterbacks in 80% band | 83.0 -> 83.6% | 78.4 -> 78.7% | 75.7 -> 75.2% | 73.1 -> 73.6% |

Refitting the level calibrations on top (`scripts/fit_ros.py`) evened the
bias but missed points per team game by more in both held-out halves
(2.398 -> 2.422, 2.218 -> 2.276), so the calibrations stand. Left: players
valued under 4 now play about 6% fewer of their games in the simulation
than they did (3% more before) -- waiver fodder, where it matters least.

Cards show the note when the odds are 1.5x or more. `scripts/fit_hazard_history.py`
refits it (and grades it in the replay first; it writes only if the rule holds).

### The top of the season range, and the backup who takes the job
With who loses his season in, 11.6% of rest-of-season outcomes still fell
above the 90th percentile (QB 15.3%). Replayed on 2022-2025 (11,848
player-checkpoints):

- **Not the level.** Points per game played were above the simulated 75th
  percentile 25.5% of the time, below the 25th 23.6%: the spread of how
  well a player plays is right.
- **The games.** Players above the range played 86% of their team's games
  against 59% simulated, at a season value of 6.1: depth players who won a
  role. Depth players who went on to play 90%+ of games scored 1.3-1.5x
  their season value a game; those who played under half, 0.75x. The
  simulator draws whether he plays separately from how good he is.
- **One season.** Above the range by season: 11.2, 10.1, 14.8, 10.2%. In
  2024 nearly everyone outscored his projection (+0.39 a game); a shift in
  scoring across the league is not something a player's range can know.

Tried, each a lasting tilt per simulated season on a player's absence
hazard (`role_spread`, a mean-one lognormal), tied by `role_corr` to how
wrong his projection is, with `role_scale` putting back the games a spread
adds. Scored by quantile loss over the whole range (a proper score: a
range too wide costs as well as one too narrow), picked on three seasons
and scored on the fourth:

| | quantile loss | above / below range | held-out seasons better |
|---|---|---|---|
| before | 1.7171 | 11.6 / 8.7% | |
| RB, WR spread 0.5, tied to level | 1.7141 | 10.4 / 7.8% | 2 of 4 |
| all positions 0.5-0.8 | 1.7153-1.7199 | 9.0-10.1 / 7.0-7.7% | |
| a backup's hazard read at his stepped-up level | 1.7185 | 11.3 / 8.8% | |
| **QB spread 0.8, scale 1.3, tie 0.5** | QB 2.508 -> 2.483 | QB 15.3 / 13.5% -> 11.4 / 9.9% | **3 of 4** |

At running back and receiver the gain did not hold (2023 and 2025 worse)
and the bottom of the range, already short of 10%, got shorter. At
quarterback it did: a backup takes the job and keeps it (Jaxson Dart, Drake
Maye, Bryce Young, Jacoby Brissett in the replay) or barely plays, and the
simulator had scattered his games instead. QB ranges now hold 79% of
outcomes (71% before); simulated QB availability is unchanged on average
(-0.018 -> 0.000), the mean error flat (4.803 -> 4.805). Overall 80.7% fall
inside the 80% range, 11.0% above it. Backs and receivers stay as they were.

### Who he plays the rest of the way
A season value is a level measured on the games a player has played, against
whoever he played; the season simulator then played every week at that
level, so a back with three soft run defences in weeks 15-17 was worth the
same as one with three hard ones (only byes and the league's own schedule
were counted). Measured on 2022-2025 checkpoints (weeks 3-10, 69,499 future
player-games, points per game played), each week's level scaled by
`factor ** b`, `b` fitted on three seasons and scored on the fourth:

| signal | QB | RB | WR | TE |
|---|---|---|---|---|
| the future games' closing implied totals (a ceiling: not known in advance) | 4/4 | 4/4 | 3/4 | 2/4 |
| implied totals predicted from past lines (offence + defence + home, ridge) | 4/4 | 3/4 | 0/4 | 2/4 |
| the opponent's points allowed to the position, shrunk 6 games | 2/4 | 4/4 | 0/4 | 3/4 |
| both, fitted together | **4/4** | **3/4** (4/4 simpler form) | 0/4 | 2/4 |

Even the ceiling moves little (overall 6.52 -> 6.49 a game): one game's
opponent is a small part of a week's noise. But it is consistent at
quarterback (7.53 -> 7.42, 7.86 -> 7.85, 8.53 -> 8.51, 8.96 -> 8.89) and for
backs, and weeks 15-17 improve with it (QB 8.71 -> 8.65). Receivers do not
follow their opponents at all, and tight ends only weakly, so they stay
schedule-neutral. In use: QB `implied 0.6, allowed 0.3`, RB `0.2, 0.3`
(`roster.schedule`), a factor per future week (this week's own lines already
price this week) that spreads QBs by about +-7% over the rest of the season
and backs by +-4.5%, averaging 1.007 and 1.002 as in the replay. It enters
the season simulator only -- title odds, title-priced waivers and trades,
roster values -- so the season value stays the schedule-neutral level it is
measured as; a card says when the rest of the way, or weeks 15-17, are 4%+
easier or harder.

### Playoff-week matchups for D/ST and kickers
Quarterbacks and backs follow their opponents; defences and kickers had never
been tested, and they are the positions whose points depend most on who is
across the field. Same test (`scripts/fit_schedule_dstk.py`): checkpoints at
weeks 3-10 of 2023-2025, every unit's walk-forward season value against its
points in each later week, the week scaled by `environment ** a * allowed **
b`, fitted on two seasons and scored on the third (RMSE per game):

| signal | D/ST | K |
|---|---|---|
| predicted implied total (a defence: its opponent's) | 3/3, 8.47 -> 8.34 | 2/3, 4.674 -> 4.663 |
| opponent's points allowed to the position, shrunk 6 games | **3/3, 8.47 -> 8.23** | 2/3, 4.674 -> 4.673 |
| both | 3/3, 8.47 -> 8.25 | 2/3, 4.674 -> 4.662 |

Defences follow what their opponents give up to defences, steadily (fitted
weight 0.8-1.0 in every fold), and weeks 15-17 improve with it (8.81 ->
8.55). Kickers pass the rule on their own team's predicted total, barely.
In use: DST `allowed 0.9`, K `implied 0.5` (`roster.schedule`), from the D/ST
and kicker points the rankings pipeline already computes. At week 5 of
2026 a defence's playoff weeks range from about -20% to +23%; a kicker's
+-7%.

The title engine now prices the three free-agent defences and two kickers
with the best playoff weeks (season value times the factor over the weeks
after the regular season), as holds against streaming the slot from the wire
every week -- the replacement level the season simulator already fills it
with.

### D/ST and K against the expert consensus
A public benchmark for our D/ST and K rankings: the FantasyPros weekly
consensus (`/consensus-rankings`, positions DST and K), pulled every run for
the upcoming week and for any graded week the API still serves -- taken only
when the response names that week -- and kept with FantasyPros' other data
on the runner. Each graded week both are scored on the units both ranked:
Spearman correlation with actual points, and the top five's average points
and how many finished in the top `startable_rank`, with a record of weeks
our five outscored theirs. Their rankings are never shown. The consensus
for the current week refreshes until the week turns over, so on Sunday it
may carry later news than ours did -- a slight edge to them, not us.

### Blending the expert consensus into D/ST and K: tried, not adopted
Four weeks of 2026 had the FantasyPros consensus ahead on top-five points, so
the obvious move -- mix it into ours -- was tested on 2023-2025, where the
API still serves each week's consensus (`streamer dstk-blend`, run on the
runner: their rankings stay in its cache, the log carries aggregates only).
Our walk-forward predictions with the shipped settings, against theirs, on
the units both ranked:

| 2023-2025 | rank corr | top-5 points | top 5 finishing top 12 |
|---|---|---|---|
| D/ST, ours | **0.356** | 14.89 | 65% |
| D/ST, consensus | 0.332 | **15.03** | 66% |
| D/ST, Vegas baseline | 0.341 | 14.46 | 63% |
| K, ours | **0.201** | **10.08** | **75%** |
| K, consensus | 0.143 | 9.60 | 71% |
| K, Vegas baseline | 0.102 | 9.25 | 70% |

Blends (percentile mix, weight picked on two seasons and scored on the
third, on correlation or on top-five points) were worse in two of three
held-out seasons at both positions (D/ST 2024 0.373 -> 0.365, 2025 0.355 ->
0.350; K 2025 0.215 -> 0.203). Over three seasons ours ranks both fields
better and picks better kickers; their D/ST top five edges ours by 0.14 a
unit, inside the noise. This season's four weeks are a small sample; the
Model tab keeps grading both.

### Breaking news, for everyone
Injury tags, depth charts and box scores reach the model through the
platforms and nflverse, hours or days after the news. The page now carries
the news itself, about every player in the league, and refreshes often
enough for it to matter.

**Who has news.** No free source lists every player's news in one call:
ESPN's fantasy news answers one player at a time (its bulk forms return
500/400/404), ESPN's NFL headlines are 50 stories not tied to players,
Pro Football Rumors' and RotoWire's RSS carry 15 and 5 items. FantasyPros'
news feed does -- its latest 100 items league-wide, each with a player id
-- and the key is already there. It is used only to know *who* has news:
FantasyPros' text is never shown (its licence), so a player it flags who
cannot be found on ESPN appears as "news at FantasyPros" with a link.

**What the news says.** ESPN's player feed (RotoWire's blurbs and ESPN's
headlines, free) for every player FantasyPros flags in the last two days,
re-asked when the flag is newer than the copy kept, and for your roster and
your opponent's every run. Each headline is tagged -- out, injury, healthy,
role up, role down, move, legal -- and listed on the hub: yours first, then
your opponent's, then everyone rostered, then free agents, newest first.

**What it changes.** One thing, because it is unambiguous: a RotoWire
headline published this NFL week that rules a player out of his next game
("Jefferson (ankle) ruled out for Sunday") sets him OUT (IR when it says
so) before the platform's tag catches up, unless his game has started or
the headline is about an in-game injury ("won't return"). The rest -- a
limited practice, a new starter, a benching -- is shown, not priced: the
injury-tag odds, depth charts and opportunity model already read those
once the platforms and box scores have them, and a keyword is not evidence
enough to move a projection on its own.

**How often.** A credit-free refresh every two hours through the US day and
hourly on Sunday mornings and afternoons. GitHub has started this
workflow's scheduled runs hours late, so the times drift; the page stays
within a few hours of the news, and the Refresh link is immediate.

### Free agents the news has close to signing
Tyreek Hill, unsigned after a dislocated knee in 2025, was on a bench in
both leagues and worth exactly nothing to the model: no team, last game
more than a season ago. Meanwhile the Chiefs had reached out to his agent,
his agent was negotiating with several teams, and his Yahoo ownership had
gone 5% -> 22% -> 31% in three weeks. The box scores and the platforms only
catch up once he has signed.

The news now feeds the price (`data/news.py`). For every player on no NFL
roster who is on a fantasy roster, 2%+ owned or among Sleeper's most-added
of the day, ESPN's news about him -- RotoWire's blurbs and ESPN's headlines,
free, no key -- is read for its most advanced stage in the last two weeks:
**signed** (a headline naming a team), **close** ("expected to sign",
"closing in", "finalizing"), **talks** (negotiations, visits, workouts, a
team reaching out). Sleeper's database, which moves a signing within hours,
can say signed before the platforms do. A legal case in the news is
flagged. Pro Football Rumors' and RotoWire's RSS feeds were probed and left
out: they carry only the last 15 and 5 items.

He is then valued as if on the new team (his old games at the old-team
weight, so Hill's 12.5 becomes 11.1 for Kansas City, or the same discount
for a team not yet named), worth nothing this week, and played in the
season simulation only if he signs and gets on the field:

- what follows a signing is measured: of 17 veterans signed in season after
  weeks on no roster (2022-2025), 13 played that season; 8 of those within a
  week of signing, the rest 4-9 weeks later. After their debut they scored
  7.7 a game against 8.8 projected at signing -- a small sample, so no
  further discount is applied;
- the chance he signs by stage (signed 1.0, close 0.8, talks 0.5) and the
  weeks before he does (0, 1, 2) are judgment, not measured: there is no
  free archive of this news to fit them on. They are in the config and on
  the card. Each run now logs every stage the news reaches for a free agent
  (`results/signing_log.parquet`, first sighting of each) and resolves it:
  he turns up on a team (Sleeper or the league), or is still unsigned four
  weeks on. Once a stage has 5 resolved sightings its odds become the
  observed rate shrunk toward the judgment by 10 cases
  (`free_agent_news.learn`), so the guess gives way to the record. The weeks
  before signing stay judgment. (The FantasyPros weekly weight already
  learns the same way: refitted each run on the logged games, 0.15 on 286
  in week 5.)

The waiver and trade screens, which read season value without the
simulation, count him for the share of the rest of the season he is
expected to play. Hill today: talks with Kansas City, 11.1 a game when he
plays, 38% to play this season, about a quarter of the rest of it -- 2.7 a
game to the screens, against 0 before. The card says what the news said.

### The consensus as a second forecast of season value
Ownership and name value track what people expect a player to score, so
when the model rates a well-known receiver far below the market (Brian
Thomas Jr. 7.9 a game against a market 9.7; Xavier Worthy 7.6 against
9.4), it helps to know which view has usually been right. For name value,
we checked on 2022-2025. When our season value for a receiver sat 1.5+
points below name value in weeks 3-6 (159 cases), ours missed what they
went on to score by 3.08 a game on average. Name value missed by 3.66, and
an even average of the two by 3.27. Later weeks look the same. In the 27
cases most like these two (we said 7.8, name value 9.4), they averaged 6.6
a game, and 30% reached the name-value number. Name value leans on last
year: Thomas Jr. scored 16.7 a game as a rookie, then 9.9, and 5.3 so far
this season. The model leans on the role now, and that role has shrunk.

Expert consensus is a different forecast. The experts read news, depth
charts and coaching changes that none of our inputs see. There is no free
archive of their rankings to backtest, so the consensus now gets a share of
every season value, and has to earn it:

- **Order, not level.** A player's consensus value is our season value of
  whoever holds his consensus rank at his position. The blend moves players
  past each other but never shifts a whole position.
- **Healthy players only.** An injured player's rest-of-season rank also
  counts the games he will miss; our per-game value leaves those to the
  season simulation, so the two are not on the same footing.
- **Earned weight.** Every refresh logs our own season value (before the
  blend) and the consensus rank before kickoff. The weight is the one that
  best predicts what the logged players then scored that week, shrunk
  toward a prior of 0.3 by 300 games of evidence. The prior alone stands
  until 150 games are graded. The same scheme sets the betting-prop weight.
  The prior is below an even split because our values beat name value
  where the two disagreed, and the experts are untested here.
- **Visible.** A player moved 0.3+ points carries a note ("season value
  raised from 7.9 to 8.6: the FantasyPros expert consensus rates him
  higher than our model does"), and the scorecard says what share the
  consensus has and what it rests on. Their ranks are never shown.

Everything built on season values follows: drops, adds, plans, trades and
title odds. The rest-of-season benchmark still grades our own values
against their ranks, so the weight and the benchmark answer the same
question from two sides.

### The consensus projection as a second forecast of this week
The FantasyPros weekly projection was pulled, logged and graded on the
scorecard, but no decision used it: this week's numbers blended our model,
the platform's projection and the betting market, and stopped there. It now
joins the market as a second forecast of this week, the same way:

- **One fit for both.** This week's projection is
  `ours + w_m (market - ours) + w_c (consensus - ours)`, where a player has
  each, so the two weights are fitted together on the logged games -- two
  sources that agree are not counted twice. Each is shrunk toward its prior
  by its own graded games (300 games of evidence), and the prior stands
  until 150 are graded: 0.4 for the market as before, 0.3 for the
  consensus, matching its season weight. At week 4 the market's weight
  had been measured down to 0.26; the consensus had 13 graded games, so its
  prior stands.
- **If he plays.** Both are blended on the if-he-plays number and the
  injury discount re-applied, as props were. A consensus projection near
  zero says he sits; the platform's tag carries that, so it is not blended.
- **Everywhere this week's number is used.** The lineup, P(win), this
  week's pickups and streams, and the week in progress of every simulated
  season -- so waiver adds and drops, trades and the roster's title worth
  all see it. The season values carry the rest-of-season consensus as
  before; the betting market has no rest-of-season number, so it reaches
  season-long decisions only through this week.

The Lineup tab says what went in: each source, its weight, how many of your
players it covered, and what the weight rests on. A source missing from a
run is said rather than dropped silently. That came from a real gap. From
Thursday night to Sunday morning of week 4, every page ran without betting
props and showed no Vegas column, with no reason given. Refreshes spend no
credits; Wednesday's run had bought only the Thursday game, the one inside
the 72-hour window, and the Sunday run had not yet fired. GitHub was running
it four hours late.

### Where our season values defer to the market
A trade the hub ranked first (Drake London for Cam Skattebo and Michael
Wilson, +2.5 points of title odds) rested on our model valuing Wilson at
16.1 a game against about 12.6 in the market, after one 17-target game;
FantasyPros called it a big loss. Rather than trust either, the question
was put to history: 2022-2025, weeks 3-13, 8,158 player-weeks of players
with a name (4+ games last season), comparing our projection and the
name-value view (reputation and season so far in the measured 46:13
proportions) with what each player actually scored per game the rest of
the season.

Our projection won overall (average miss 3.01 against 3.15) and won big on
big disagreements (3.9 against 5.8 at 3.5+ points apart): blanket
shrinking toward the market made it worse out of sample. Two cells were
different, out of sample as well as in (fitted on three seasons, tested on
the fourth, each in turn):

| Case | Cases | Our miss | Calibrated | Kept of our gap |
|---|---|---|---|---|
| Receiver we mark up, weeks 3-6 | 95 | 2.75 | 2.57 | 24% |
| Quarterback we mark down, weeks 3-6 | 64 | 3.10 | 2.85 | 38% |

Both are early-season overreactions to a few games, which is what a
2.5-game opportunity half-life risks. In those cells only, the season value
becomes market + k x (ours - market), with a note on the player; the
weekly projection (lineups) is untouched. A receiver we mark *down* -- the
London case -- stands: in 22 such cases the player scored 15.3 a game
against our 14.9 and the market's 17.4.

Wilson's season value became 13.4 and the trade +1.3. Cells are refit by
`scripts/fit_market_calibration.py`, which keeps one only if it beats our
projection by 3%+ on held-out seasons, with 60+ cases, and shrinks (k < 1).

### The championship hub
The panel had grown a section per idea. The hub, at the top, puts every
move on one list in one unit -- points of title odds -- best first:
lineup changes, D/ST and K streams, waiver claims (blocks marked), multi-
move waiver plans and trades.

Season moves are already priced in title odds. A move that only changes
this week moves P(win the week), and a win this week is worth a measured
amount of title odds: the must-win calculation forces this week's game to
a win and to a loss in every simulated season. The move's value is the
change in P(win) times that swing. Waiver claims are listed net of the
waiver priority they spend. A trade adds its gain only if he says yes, so
it is ranked by the expected gain (gain x chance of a yes), with the gain if
accepted beside it; offers of the same players to different teams are one
decision, listed once. (Ranked by raw gain, long-shot offers filled the top
of the list on the first live run.)

Each move is priced on its own against the roster as it stands, so the
numbers do not add up; the advice is to make the top one and refresh. The
detail sections -- season outlook and must-win weeks, lineup extras,
waivers and plans, trades, streams and stashes -- fold away below, and
each hub row links to the one that explains it. The matchup and the
recommended lineup stay open.

### Rivals on the wire
Standing pat used to mean the free agent stays on the wire all season. In
a real league, when he breaks out somebody claims him. Now, in each
simulated season, each rival claims a breakout at the league's activity
rate (the same assumption as before); among the rivals who claim, the best
waiver priority wins, and that team gets him from the following week in
place of its weakest player. The draws are per player, so the same rival
does not land every breakout in a season.

That changes three things. **Standing pat** includes a rival landing him.
**Waiting** gets him only when your priority beats every rival who also
claims; otherwise that rival has him. **Adding now** also denies him to
everyone. A pure block -- a player who barely helps you but would help
the team you are chasing -- is priced the same way.

Measured on both leagues at week 4, it matters less than expected: a rival
landing one of the top breakout candidates moved your title odds by -0.15
to +0.23 points -- inside the noise, and sometimes negative, since the
rival who lands him can beat a team you are chasing. With 10-14 teams, one
player moves one rival a little. Blocking is priced into every move and
named on a card only when it is worth at least 0.3 points; it should
surface late in a tight race, against the team just above you.

To keep the extra pricing affordable, the lineup simulation now keeps
players on the last axis of its arrays (the per-slot best-player search
runs about a third faster), and candidates too far short on their own
merits for blocking to rescue them are not priced for it.

### A mid-week move cannot reach back into played games
Between Sunday and the Tuesday turnover, the simulator's first week is the
one in progress, with finished scores fixed. Pricing a pickup by putting
him on the roster for that whole week credited you with points he scored
on the wire -- a free agent with 30 on Sunday looked like a 30-point
upgrade for a week you cannot change. Every roster a move produces is now
settled against the team's current one: a newcomer whose game has kicked
off joins from next week, and a departing player whose game has kicked off
still counts this week. Waiver moves, plans and both sides of a trade use
it.

### The week turns over when Monday night is over
The week detector compared the schedule's Eastern game dates with the UTC
date, so the week turned at midnight UTC -- 8pm Eastern on Monday, during
the Monday night game. A refresh then synced the next week while the
platform's standings still showed the old record, and the simulator,
starting at the new week, dropped the unfinished one: no loss counted,
none simulated, title odds too high. Two fixes. A week is over at its last
kickoff plus four hours. And if the standings still lag the calendar (the
platform finalises overnight), the simulator plays the uncounted week out
with today's rosters, says so on the page, and treats it as history for
waiver and trade pricing: nobody added now can play in it.

### Waiver plans: several moves priced together
Single moves are priced one at a time, and moves interact: two backs
chasing one lineup spot are worth less together than apart; two dead
roster spots turned into a starter and a handcuff can be worth more. A plan
is two or three (add, drop) pairs made together.

Every combination of the ten most promising free agents and your eight
weakest skill players is screened on roster value (the waiver engine's
measure: lineup, bench depth, bench upside), keeping the best drop-set for
each group of adds and only plans that beat the best single move on paper.
The best twelve are priced in P(title) on the title engine's seasons,
against standing pat and against the best single move on the same seasons,
and a plan is listed only when it beats that single move by more than
twice the paired noise ("make the plan"); one that beats it by less is
shown as a close call, since the single move then gets most of the gain. A plan one pickup away from a better one is folded into it as
an alternative ("about as good: X instead of Y").

Claims go in order of what each is worth alone: on a rolling list the
first successful claim spends your priority and the rest land when nobody
ahead of you wants the same player. A drop the market still values well
above our projection is flagged to shop in a trade first. On the real
leagues at week 3: ESPN's best plan (Aiyuk, Love, Henry) reached 7.1% title
odds against 6.0% for the best single move and 5.5% standing pat (noise
+-0.26); Yahoo's (Dobbins, Otton, Bernard) 16.6% against 14.6% and 13.2%.
A later ESPN sync listed Aiyuk out, and its best plan fell to +0.5 over the
best single move against +-0.58 of noise: a close call, which is what the
page now says instead of hiding it.
Screening takes about a second, pricing about five.

### IR stashes

Both leagues give every roster IR slots, and the waiver engine used them only
to keep injured players off the drop list. A free agent on a reserve list
(IR, PUP, suspended) was never priced at all -- the candidate pool skipped
anyone out long-term -- yet he costs no roster spot while he sits in an empty
IR slot, and on the ESPN wire at week 5 that meant De'Von Achane (13.6 a game
when healthy) and Jaxson Dart (16.0) went unseen. Yahoo's wire did not even
list them: its free-agent pages are sorted by this week's projection, and an
injured player's is zero.

- **How many slots.** ESPN states them (``position_slot_counts``); Yahoo
  lists them in the settings page's roster positions. An older snapshot
  falls back on the most any team has filled.
- **Who is priced.** The six free agents on a reserve list with the best
  season value join the waiver candidates. The season simulator already
  draws whether and when each comes back -- the reserve-list model fitted
  on 1,277 cases, 2022-2025 (most never return that season; the rest miss
  about four more games) -- so nothing new is assumed about the injury.
- **How he joins the roster**, each priced on the same seasons, the best
  taken: an open IR slot (nobody goes now; your least valuable player goes
  the week he is back on the field, when he needs a bench spot); a filled
  IR slot (its occupant is dropped now, and the same later drop applies);
  or a bench spot for one of the usual drops. Any IR-eligible candidate
  (OUT counts in both leagues) gets the IR ways, not only the long-term out.
- **Waiting** means claiming him the week he is back, against the rivals who
  want him then -- the breakout rule, with his return as the breakout.
- **Yahoo** reads one more page of free agents, ordered by Yahoo's overall
  rank, and keeps only the players on a reserve list or out from it.

At week 5 in the ESPN league (both IR slots full), Achane is the top waiver
move, a close call: about +0.4 to +0.9 points of title odds for a bench drop
the simulation cannot separate. Swapping him for Dylan Sampson's IR slot
priced a little lower, because it costs Sampson now *and* a bench player when
Achane returns.

### Trades: what helps you, and what he will accept
The waiver wire in a ten-team league is shallow; a roster short on points
has to find them on other rosters. Every 1-for-1, 2-for-1 and 1-for-2 of
skill players with every team is screened, and each trade answers two
questions about two different people.

**Does it help you?** Our projections and our simulated futures: your
P(title) with the new roster, priced for both teams at once on the title
engine's seasons, kept when the gain clears 0.3 points and twice the paired
noise.

**Will he say yes?** He cannot see this tool, so his view has to be
modelled, and it was measured rather than guessed. Yahoo's "% rostered" is
the whole market's revealed opinion of every player. On 237 players at
week 3 (logit of % rostered, position intercepts), it is explained by:

| What he sees | Weight | 90% interval |
|---|---|---|
| The platform's projection | 41% | 18-73% |
| Reputation: last season's points a game (the one before at half weight), shrunk to the projection over 4 games | 46% | 24-64% |
| This season so far, shrunk over 2 games | 13% | -2 to 27% |

Out of sample the blend explains 68% of rostership; our projection alone
explains 60% and adds nothing once the three are in -- the market does not
value players the way we do, and that gap is what makes a trade work.
Selling a player the market rates above us (a big name in a shrinking role)
and buying one it rates below us helps you and looks good to him. Being on
IR reads about 1.4 points a game lower; each game missed last season about
0.08 (injury history barely registers). `scripts/fit_perception.py` refits
the weights into `perception.json`; the season-so-far weight should grow as
the sample does.

His perceived gain is the change in his roster value on that blend (his
best lineup plus bench depth). The chance he accepts is a logistic in it,
even money at +1 point a game (people value what they own above what they
are offered), shifted by up to 0.75 when an uneven deal gives him -- or
takes from him -- a clearly best player, scaled by engagement (0.6 for a
team with no pickups, 1.0 at one a week), and topping out at 80%. That
shape is an assumption: offers and refusals are not published, so it
cannot be fitted. It ranks offers; the percentage is not a measured rate.

Three views of the same priced trades: **top** by expected gain (chance of
a yes x title odds gained), **best for you** by title odds among offers
with at least a 15% chance, **most likely yes** by the chance among offers
that clearly help. Each card says why for both sides: sell-high and
buy-low gaps, who he would start over, name value, a hot or cold start,
injuries, how active he is. On the ESPN league at week 3, 999 trades
screened and 66 priced took 20 seconds; the top offer (London for Swift)
had an 86% yes-chance and +1.3 points of title odds.

### The trade deadline, two-for-twos, and the spot a deal frees
Trades are the biggest lever a manager has until the deadline, and the tool
did not know when that was. ESPN states it (`tradeSettings.deadlineDate`),
Yahoo's settings page lists a "Trade End Date"; both are read into the
league rules. The trades tab and every trade on the hub say how many days
are left once it is two weeks out, and after it passes no trades are
searched and the tab says trading has closed.

The search was 1-for-1, 2-for-1 and 1-for-2. It now adds 2-for-2 among each
side's eight most valuable players (28 x 28 pairs a team, beside the smaller
shapes' ~1,300): a deal that swaps two starters for two can fit both rosters
where no smaller one does. And a deal that frees one of your roster spots
used to leave it empty -- the simulator filled the slot at replacement level
only when a lineup had a hole -- so a 2-for-1 was priced a bench spot short.
The free agent who adds most to your roster now fills it, is named on the
offer ("then add X") and is priced in; the page's trade evaluator, which
swaps players only, leaves those deals out of its exact list and accuracy
check.

At week 5 in the ESPN league: 3,306 offers screened, 84 priced, 43 seconds;
45 of the priced offers and the top of the list are two-for-twos.

### Grading our own season odds
Nothing had checked whether "41% to make the playoffs" means 41%. Every run
now appends each team's playoff chance, title chance and expected wins to
`results/<profile>/odds_log.parquet` (the last run of a week replaces earlier
ones). When the regular season is over and the standings have counted every
game, `odds_log.grade` scores each logged week's playoff chances against who
actually got in (Brier score, against always saying the league rate),
calibration by bucket, and expected wins against actual; the run log prints
the by-week scores. Nothing is shown on the page until a season has been
graded -- that is the point of keeping the record from now on.

### D/ST and the quarterback across from it: tested, no
The D/ST model reads the opponent's *team* sack, interception and pressure
rates, which describe whoever played quarterback before; a backup starting
this week keeps his starter's numbers. Tested walk-forward 2023-2025
(`scripts/fit_dst_opp_qb.py`), the opposing starter (most dropbacks in the
game) rated from his own earlier dropbacks only -- sack rate, interception
rate, EPA per dropback, each shrunk 150 dropbacks toward the league, and the
gaps between his rates and his team's:

| | MAE | rank correlation | top-5 hit rate | top-5 points |
|---|---|---|---|---|
| shipped | 6.2014 | 0.3564 | 0.652 | 14.89 |
| + opposing QB's own rates | 6.1970 | 0.3542 | 0.648 | 14.96 |
| + "new starter this week" flag | 6.2015 | 0.3572 | 0.652 | 14.85 |

Neither is better in two of three seasons on both MAE and rank correlation.
In the 236 games against a starter who did not start the team's previous
game, the QB's own rates changed nothing (MAE 6.7508 against 6.7506); those
defences did beat their projection by 0.65 a game, but on 236 games with a
7-point spread that is inside one standard error (about 0.45), and the flag
that halved it made those games' MAE worse. The opponent's implied total,
which falls when a backup starts, already carries most of it. Not used.

### The factor ledger: tested against a plain ridge
The ledger scales each standardised D/ST and K feature by `clip(|r_blend| /
|r_hist|, 0.25, 3)` after standardising, which changes its effective ridge
penalty by up to 144x between two features. A review asked whether it earns
that. Walk-forward 2023-2025 with the shipped settings, ledger on against a
plain standardised ridge (`scripts/test_ledger.py`):

| | MAE | rank correlation | top-5 hit rate | top-5 points |
|---|---|---|---|---|
| **D/ST, ledger** | 6.2014 | 0.3564 | 0.652 | 14.89 |
| D/ST, plain | 6.2076 | 0.3501 | 0.633 | 14.73 |
| K, ledger | 3.7187 | 0.1743 | 0.552 | 9.50 |
| K, plain | 3.7184 | 0.1777 | 0.552 | 9.48 |

D/ST: the ledger is better in all three seasons on MAE and rank correlation,
and in two of three on top-5 points; kept. Kicker: a tie (MAE 3.7187 against
3.7184, rank correlation 0.003 worse, top-5 identical), well inside what one
season's noise moves; it neither helps nor hurts, so it stays rather than
change a setting on no evidence.

### Kicker wind forecast
Typical wind recovers about three quarters of what recorded wind is worth
(see "Kicker wind"); a forecast should do better in a windy week. Built, but
off until it has proved itself:

- `data/forecast_wind.py`: stadium coordinates for the 32 home teams (and
  neutral sites by stadium name), Open-Meteo's free forecast (no key) for the
  kickoff hour and the next three, mean wind and gust. Domes are never asked.
- A forecast model's 10 m wind is not nflverse's recorded wind, so it is
  mapped onto the recorded scale (`recorded = a + b x forecast`) and blended
  with the stadium's typical wind by lead time: full inside 2 days, falling
  linearly to zero at 7. The lead-time shape is a judgment: Open-Meteo's
  archive of forecasts as issued holds only near-term ones, so it cannot be
  fitted.
- `scripts/fit_wind_forecast.py` (the `wind-fit` job on the runner, which can
  reach Open-Meteo; the development sandbox cannot) calibrates `a`, `b`
  leave-one-season-out on 2022-2025 games and backtests kickers against
  typical wind, overall and on windy games. With no `wind_forecast.json` the
  module does nothing; the file is written only if the forecast beats typical
  wind on MAE and rank correlation in at least two of three seasons.

### Kicker wind
The kicker model trains on the wind recorded at each game, but a game still
to be played has none -- nflverse's schedule has wind for 0 of the 386
games not yet played -- and production filled it with `weather.default_wind_mph`
(0, calm), about 7 mph under the outdoor average. Walk-forward 2023-2025
(`scripts/fit_kicker_wind.py`, the backtest with the test games' wind
replaced by what could have been known):

| wind given to the model | MAE | rank correlation | top-5 hit rate |
|---|---|---|---|
| recorded (cannot be known ahead) | 3.7155 | 0.1705 | 0.556 |
| calm (production's fill) | 3.7480 | 0.1488 | 0.522 |
| **the home stadium's typical wind** | **3.7229** | **0.1609** | **0.541** |

Typical wind recovers about three quarters of what the recorded wind is
worth, better than calm on MAE and rank correlation in all three seasons;
calm also biased outdoor kickers high (+0.23 against -0.08). A game with no
recorded or given wind now gets the mean wind of its home team's outdoor
games over the last two seasons and this one so far (`weather_source`
"typical"); domes stay neutral and a team with no history keeps the 0 default.
A manual `data/weather_week_N.csv` still overrides. A real forecast (a free
service such as Open-Meteo) would beat the typical wind; it is not wired in.

### Do the platforms already discount questionable players? No
Our last step multiplies by the chance he plays; if a source had already
done so, a questionable player would be discounted twice. Checked on the
logs (weeks 3-5): among players tagged questionable the platforms' average
projections are *higher* than for healthy players (ESPN 9.2 against 7.9,
Yahoo 17.8 against 14.0), so they are if-he-plays numbers, the same meaning
as ours, and betting props are voided when a player sits. FantasyPros'
projection is logged on the runner only and was not checked there. Only 23
questionable players per league: no evidence of a double discount, not proof.

### Fitting every blend weight together: not yet
The projection is a chain: our model blended with the platform (weight
0.53, fitted on healthy players), then the betting market and FantasyPros
blended on top of that result, each stage fitted against the previous
stage's output, so the second stage already accounts for the first. Taken
together the effective shares are roughly our model 18%, the platform 20%,
the market 22%, FantasyPros 40% -- so a gain to our model alone shows up in
the final number at about a fifth of its size (the gains reported for
individual changes were measured on the model alone). The platform weight is
stable across held-out weeks (0.40-0.60 in both leagues). A single joint fit
cannot be checked fairly yet: the market numbers logged before the shape and
fill fix ran 1.5 a game low and no longer count, and FantasyPros' log is on
the runner. Once 150 rows built the new way are graded it can be tried the
way the position weights were (hold each week out; use it only if it wins).

### Grading the number we publish, on everyone it covered
The scorecard graded each source on players who played, and mostly on
numbers easier than the decision they inform. Now three views of the same
logged, pre-kickoff final numbers (this season's logs are untouched by any
change fitted on 2022-2025, so they are the clean test):

- **Players who played** (as before);
- **Counting the projected players who did not play, as zero** -- a
  projection for someone who ends up inactive is a miss; a week still being
  played is never counted this way (a late game's players have not had their
  chance), only weeks the history has moved past;
- **Likely starters only** (top 12 QB, 24 RB, 30 WR, 12 TE by our final
  number each week), inactive counted.

Weeks 3-5 of 2026, ESPN league: miss 4.43 (played) -> 4.33 (inactive counted,
50 projected players, our number already discounts doubtful ones); ESPN's
projection 4.62 -> 4.55. On likely starters alone the edge nearly vanishes:
miss 6.70 against ESPN's 6.78, start/sit 59.8% against 59.6%; in the Yahoo
league 6.46 against 6.47 and start/sit 61.8% against Yahoo's 62.5%. The
earlier lead over the platforms was mostly on the bench and waiver players
the platforms treat loosely; among the players who matter each week the
models are close. The page shows all three tables.

### Turning a prop line into a mean
A review of the design pointed at the Vegas number, and the logs agreed: for
healthy players with props, weeks 3-5 of 2026, actual points less the Vegas
number were +1.49 at RB, +1.61 at WR, +1.14 at TE (QB -0.05), while our
model and the platforms sat near zero. Two causes, both in how a line
became a mean:

- **A bell curve around the line.** A balanced line is the median, and
  yardage is skewed -- a long touchdown sits far above the line, a quiet
  game can only fall to zero -- so the mean is above it. Measured on nflverse
  2021-2025 player-games bucketed by the trailing-4 level a book prices
  (`scripts/fit_prop_shape.py`, fitted 2021-2023 and scored on 2024-2025),
  the bias of each conversion against the real mean:

  | | bell curve | measured shape |
  |---|---|---|
  | rushing yards | -6.30 | -0.20 |
  | receiving yards | -6.46 | +0.25 |
  | receptions | -0.30 | -0.09 |
  | passing yards | +3.20 | +0.68 |

  About a point a game for a receiver, 0.6-1 for a back. Lines are now
  converted on the measured shape (`streamer/data/prop_shape.json`: the
  median and the quantiles around it at each level, interpolated): the line
  is the `1 - P(over)` quantile, the mean is the median plus that level's
  mean-less-median. Touchdowns and interceptions keep the count conversion.
- **Markets no book posted counted as zero.** A back with no receptions prop
  lost his catches. Each priced player's unposted stats (`COMPONENTS` by
  position) are now filled with his own per-game average over his last 8
  games, and his points re-scored on the whole line.

The market's weight had been fitted on the biased numbers: 0.10 on these
logs, 0.35 with each position's bias removed (in-sample, indicative only).
Rows built the old way no longer set it: each logged Vegas number carries
its build (`vegas_version` 2) and the line behind it, and the prior (0.4)
stands until 150 rows built the new way are graded.

### Snap share as an early sign
Expected points move once targets and carries do; who is on the field moves
first. Replayed on 2022-2025 (`scripts/fit_snaps.py`, 12,953 back, receiver
and tight-end weeks with 4+ games for the team that season, through the
production projection with its implied-total scaling). Offensive snap share
(Pro Football Reference via nflverse, joined by team, week and name):

- backs whose snap share over the last 2 games was 15+ points above their
  earlier games beat the projection by 1.06 a game; 15+ below, fell 1.56
  short (all backs +0.08); tight ends +1.19 / +0.08; receivers +0.39 / -0.69;
- two signals: `delta` (last 2 games less earlier) and `gap` (snap-share
  percentile at the position less his share-of-group-work percentile: on
  the field more than he is used), as `exp(trend x delta + gap x gap)`,
  picked on three seasons and scored on the fourth:

| | trend | snaps vs use | both |
|---|---|---|---|
| **RB** | 2 of 4 | 4 of 4 | **6.355 -> 6.322, 4 of 4; (0.25, 0.5) every fold** |
| WR | 1 of 4 | 0 of 4 | 1 of 4 |
| **TE** | 3 of 4 | **5.259 -> 5.253, 4 of 4; 0.25 every fold** | 3 of 4 |

The largest single gain of this round, for backs. In use (`roster.snap_trend`):
RB `trend 0.25, gap 0.5`, TE `gap 0.25`, this week only; backs move about
+-10% (5th-95th percentile), and a card says which signal moved him. At week
6 of 2026: Braelon Allen (41% -> 90% of snaps) +13%, CJ Donaldson +21%,
Najee Harris -12% (30% of the backfield's work on 18% of the snaps). Route
participation is not used: no free archive covers these seasons.

### Blend weights by position
The weights on the betting market and the FantasyPros projection are one
pair for every position. Fitted position by position on the 3 graded weeks
so far (779 market rows; QB 72, RB 200, TE 186, WR 321) they differ a lot
-- market 0.3 at QB, 0.25 at WR, 0.1 at RB, 0 at TE -- but each graded week
held out in turn, the position weights (shrunk toward the pooled one by
0-600 games) scored *worse* than the pooled weight at every shrinkage
(34.89 -> 34.95-35.12 squared error), more so the less they were shrunk:
three weeks cannot tell a real position difference from noise, and there is
no archive of props to replay.

So the fitter now decides for itself, every run (`vegas._position_weights`):
each graded week is held out, pooled and per-position pairs (shrunk 300
games toward the pooled one) are fitted on the rest and scored on it, and a
position gets its own weights only when they win by 0.1% of squared error
overall across at least 3 weeks, with at least 100 graded rows of its own.
Today it finds -0.16% and everyone keeps the pooled pair; the run log says
so. As the season grows, and with the whole waiver wire now graded, it can
switch on without anyone remembering to look.

### Each player's own range
A week's range -- the 10th to 90th percentile on the page, the boom chance,
and the spread every lineup and P(win) simulation draws from -- came from
position and projection level alone: a touchdown-or-nothing back and a
twelve-catch back at the same projection got the same range. Replayed on
2022-2025 (`scripts/fit_player_spread.py`, 20,512 player-weeks through the
production projection and range): each player's spread multiplied by
`exp(c + beta x z)` over his last 17 games -- touchdown dependence (6 x
expected TDs / expected points), targets / (targets + carries), his own
swing (sd of points less expected points, shrunk 6 games toward the
position's), and this week's team total -- fitted on three seasons to the
quantile loss at the 10th and 90th percentiles, scored on the fourth, with
the Brier score of a top-12 week as a second grade:

| | width only | width + style | top-12 Brier | |
|---|---|---|---|---|
| QB | 1 of 4 | 2.675 -> 2.688, 0 of 4 | worse | no |
| **RB** | 3 of 4 | **2.0331 -> 2.0213, 4 of 4** | **0.09451 -> 0.09433** | **kept** |
| **WR** | 2 of 4 | **1.9899 -> 1.9844, 4 of 4** | **0.06611 -> 0.06609** | **kept** |
| TE | 3 of 4 | 1.6234 -> 1.6213, 4 of 4 | 0.11402 -> 0.11419 (worse) | no |

His own swing matters most (about +5% per standard deviation); for backs,
a bigger share of catches narrows the week. Fitted on all four seasons and
written to `outcome_model.json` (`player_spread`, RB and WR); z-scores are
capped at +-3. At week 5 of 2026 it widens Jahmyr Gibbs, James Cook and
Davante Adams 11-16% and narrows backups like Tyjae Spears 10-15%.

### This week's defence and game script
This week's projection was scaled by the implied team total only -- the
game's scoring, not who the opponent is at the player's position, and not
whether his team should be ahead or behind. Replayed on 2022-2025
(`scripts/fit_game_context.py`, 20,524 player-weeks through the production
projection *with* the implied-total scaling, so the spread's effect on the
total is already in): `pred x allowed ** a x exp(b x spread / 7)`, `allowed`
the opponent's points allowed to the position (shrunk 6 games, last season
at half weight, as the season simulator reads it), spread positive when
favoured; `(a, b)` picked on three seasons, scored on the fourth.

| | defence only | spread only | both |
|---|---|---|---|
| QB | 7.663 -> 7.647, 2 of 4 | 0 of 4 | 2 of 4 |
| **RB** | **6.181 -> 6.173, 3 of 4 (fourth tied); a = 0.3-0.4** | 0 of 4 | same as defence |
| **WR** | 0 of 4 | **6.084 -> 6.081, 3 of 4; b = -0.03 every fold** | 2 of 4 |
| TE | 3 of 4 but worse overall | 0 of 4 | -- |

Backs follow the run defence they face beyond what the total says;
receivers on underdogs do slightly better (trailing teams throw). Both are
small -- hundredths of a point a week -- but steady in every fold. In use
(`roster.game_context`): RB `allowed 0.3` (the low end), WR `spread -0.03`,
about -3% for a receiver on a 7-point favourite. A card says so when the
defence moves a back 3%+ or the spread a receiver 2%+.

### A new quarterback for the receivers

*Superseded: switched off once graded inside the full pipeline ("Edges that did not hold up in the full pipeline").*
When a backup starts, this week's implied team total falls and every
projection on the team scales with it (`vegas_damping`). Replayed on
2022-2025 (`scripts/fit_qb_change.py`, 17,947 back/receiver/tight-end weeks
through the production projection *with* that scaling): each team-week's
starter is the quarterback with the most attempts, a player's own
quarterback the starter of his last six games for the team, and quality is
passing EPA per attempt over every earlier game, shrunk 200 attempts toward
the league.

With a starter half a league spread or more below his recent quarterbacks,
receivers still scored 0.75 a game under projection (0.16 otherwise); tight
ends and backs showed nothing. A smooth factor on the quality gap failed
(shrinkage flatters backups with few attempts), but a plain cut on those
weeks -- `cut` x the share of his recent games someone else threw --
passed, picked on three seasons and scored on the fourth:

| new starter | weeks | RMSE | seasons better | cut picked |
|---|---|---|---|---|
| worse by 0.25+ sd | 1,024 | 5.405 -> 5.319 | 3 of 4 | 0.15-0.20 |
| **worse by 0.5+ sd** | 643 | 5.372 -> 5.235 | **4 of 4** | 0.15-0.20 |
| worse by 0.75+ sd | 434 | 5.239 -> 5.078 | 4 of 4 | 0.15-0.225 |
| TE, worse by 0.5+ sd | 382 | 4.622 -> 4.641 | 2 of 4 | -- |

In use for receivers: 0.5 sd, cut 0.15 (the low end of what every fold
picked), this week only (`roster.qb_change`). This week's starter is the
first quarterback on the Sleeper depth chart who is not out or on a bye.
At week 5 of 2026 it moves Baltimore's receivers 10-15% with Tyler Huntley
in for Lamar Jackson; the card names the starter.

### Every player we project is graded
The projection log (`results/<profile>/skill_log.parquet`) kept every
rostered player and the free agents with betting props -- 100-435 player-weeks
a week -- so the waiver players you actually choose between, the ones with
no props, were never graded. It now keeps the whole wire except players on
no team, out for the season or unsigned. Grading already counts only players
with a box score that week, so the extra rows cost nothing in accuracy; they
give the blend weights and the scorecard two to three times the player-weeks
to learn from, and show how the model does on the waiver pool.

### Correcting the projection in-season? Tested, no
The blend weights and every input re-fit each week, but our own projection
was never corrected by how it had been missing this season. Tested
(`scripts/fit_in_season.py`): 2022-2025 replayed week by week through the
production volume model and its 80% range, each week corrected only from
that season's earlier weeks at the position, the shrinkage picked on three
seasons and scored on the fourth:

| | bias shift, RMSE | seasons | spread scale, quantile loss | seasons |
|---|---|---|---|---|
| QB | 7.708 -> 7.708 | 0 of 4 | 2.6723 -> 2.6722 | 3 of 4 |
| RB | 6.211 -> 6.211 | 0 of 4 | 2.0326 -> 2.0335 | 0 of 4 |
| WR | 6.129 -> 6.128 | 2 of 4 | 2.0039 -> 2.0039 | 0 of 4 |
| TE | 4.948 -> 4.948 | 0 of 4 | 1.6134 -> 1.6135 | 0 of 4 |

A season's lean was small every year (within about +-0.5 a game) and did not
carry from early weeks to later ones; the fits chose heavy shrinkage. The
80% ranges already held 78-85% of scores. The QB spread "pass" is a
1-in-27,000 change: not shipped. What adapts in-season stays as it is: the
position rates, each player's window, and the blend weights.

### Last season's stand-in games
Colby Parkinson projected 6.7 on 1-2 targets a game: late in 2025 he stood
in for an injured Tyler Higbee (4-7 targets, nine touchdowns in twelve
games), and with three thin games this season those still carried his
17-game window. The teammate-return correction read only this season's
absences. It now reads last season's too (`teammate_back.prior_season`), and
only where it is the same situation:

- his own game, for the team he plays for now;
- a regular teammate at his position (5+ expected points a game) who is on
  that team now and has played for it this season;
- who was on that team's **injured reserve or game-day inactive list that
  week** (nflverse weekly rosters) -- a documented absence while on the team,
  so weeks before a signing or after a trade or cut never count.

On/off at the shares already fitted (nothing new tuned), walk-forward
2023-2025 (`scripts/fit_teammate_back_prior.py`), on the player-weeks it
moves:

| | moved | RMSE | seasons better |
|---|---|---|---|
| RB | 498 of 3,274 | 6.029 -> 5.956 | 3 of 3 (bias -1.32 -> -1.06, -0.42 -> -0.06, -0.44 -> -0.18) |
| WR | 1,075 of 5,334 | 5.951 -> 5.933 | 3 of 3 |
| TE | 272 of 2,304 | 5.125 -> 5.094 | 2 of 3 |

At week 5 of 2026 the players it moves are last season's stand-ins whose
starter is back: Devin Singletary (Cam Skattebo) 7.7 -> 4.5, Audric Estime
(Alvin Kamara) 10.5 -> 7.7, Darius Slayton (Malik Nabers) 8.1 -> 6.3, Luke
Musgrave (Tucker Kraft), Parkinson (Higbee) 7.4 -> 6.8.

### A receiver back takes targets from the tight end? Tested, no
Tyler Higbee's role jumped to 11 targets in a week Puka Nacua missed, then 6
with Nacua back; the teammate-return correction only reads returns at the
player's own position, so Nacua's return did not lower Higbee. A `cross`
share was added -- a returning regular at the other receiving position takes
back that share of his volume -- and fitted the usual way
(`scripts/fit_teammate_back.py --cross`, same-position shares held at the
config's, picked on three seasons, scored on the fourth):

| | player-weeks it moves | held-out RMSE | seasons better | best share |
|---|---|---|---|---|
| TE (a receiver back) | 2,015 | 5.562 -> 5.562 | 0 of 4 | 0 in every season |
| WR (a tight end back) | 2,183 | 6.662 -> 6.660 | 1 of 4 | 0.05-0.15 |

Tight ends' projections were not too high after a receiver came back -- if
anything slightly low (bias +0.2) -- so the two-game form the volume model
reads already fades a one-week bump enough. Rejected; `cross` is left unset
(the code reads it, so a later refit can turn it on).

### Trades with a team you pick
The trade lists priced the league's 24 most promising offers on each of
three orderings, at most five per team, so a team that never made those
lists had nothing priced -- and you could not ask "what is the best I can
do with Team Morris?". Each team's six most promising screened offers (by
the chance of a yes times what they add to your roster) are now priced as
well, and the Trades tab has a fourth view, **By team**: one card per team,
best offer first, its up-to-five best trades by expected gain, or a line
saying none clearly raises your title odds. On the ESPN league that prices
82 offers instead of about 50, in under half a minute.

### An offer his owner would laugh at
The Yahoo board's second trade was Xavier Worthy for Kenyon Sadiq and
Tyreek Hill, +3.7 points of title odds, "chance of a yes ~62%" -- for a
rookie tight end the waiver columns called the top add of the week (20% to
29% rostered overnight) and a receiver they called droppable. Four things
were wrong, three of them in how he was read:

- **Hill was not on a team.** ESPN listed him with none; Yahoo tags such
  players NA (not active) and keeps their old team, so on Yahoo he was a
  Dolphin with an injury tag, projected from his 2025 games at 12.4 a
  game. That value made the trade look like +3.7 for you, and put him in
  four more of the top offers as a "buy low" throw-in. NA now means not on
  an NFL roster, like no team at all: no value until the platform projects
  him (or he signs), and the card says so.
- **"The best player in the deal" was any lead at all.** Worthy was 0.4 a
  game ahead of Sadiq in the market's eyes and earned the full consolidation
  shift. It now grows with the lead and is full only at 1.7 points a game
  (about the spread of managers' opinions of one player, the scale of the
  rostership fit).
- **His lineup was ignored.** Punisher started Sadiq and Darren Waller in
  his flex spots over a healthy Brian Thomas Jr.; to him each is worth at
  least what the market gives Thomas, whatever it gives them. A player he
  starts over a healthy bench option who could fill that slot is now valued
  at least at that option's market value. Only raised: a lineup can be a
  week old, set before the news, so a bench player is never marked down for
  sitting there. The card says it ("he starts Kenyon Sadiq over Brian Thomas
  Jr., so he rates him above the market's 8.9 a game").
- **No offer is a sure thing.** At a large perceived gain the curve reached
  the manager's engagement, 97% for an active one. Offers go unseen, get
  countered, and read worse because a rival proposed them (reactive
  devaluation), so the ceiling is now 80% -- an assumption, like the rest
  of the curve.

On the same snapshot, without the FantasyPros blend the runner adds, the
offer now comes out at 17%: 30% on the market's view alone, and his lineup
takes it the rest of the way. What the market still says is worth keeping
in view: Worthy is rostered in 65% of Yahoo leagues and Sadiq in 29%, so the
broad market has not caught up with the columns. A manager who reads them
is harder to sell to than the blend says, and the rostership trend is not
in it yet (every sync's snapshot is committed, so the history to fit it on
is building).

### Evaluate any trade, on the page
The trade lists are the engine's picks. A trade you are offered, or one you
want to offer, is usually not on them, so the Trades section also has an
evaluator: pick a team, tick players on both sides (any number), and both
teams' title and playoff odds, weekly points, lineups, forced drops, his
view of the deal and his chance of a yes appear as you tick.

A page cannot play 6,000 seasons per click, so the work is split:

- **Each team's odds against its weekly points** come from the full
  simulation at publish time: every team's scores shifted by -8 to +8
  points a week, every team's title and playoff odds read at each shift.
- **What a trade does to a team's weekly points** is simulated in the
  browser, 1,000 seasons in about 50 ms, from each player's week-by-week
  chance of playing, expected points when he does, and how far that
  expectation spreads across the seasons -- all summarised from the same
  simulation, with the best lineup set each week.

A trade moves each team's odds by its own weekly change and the other
team's (the games they play, the places they chase), read off the curves.

The obvious shortcut -- the change in static season values -- does not
work: tested on 120 trades priced exactly (Yahoo, week 4), it tracked the
exact change in your title odds at a correlation of only 0.45, because it
ignores byes and injuries and overstated a trade's weekly effect by about
half. The simulation's own weekly change, read off the curves, tracked it
at 0.89. Shipping the simulation itself would need about 2 MB per league
per refresh for a similar result (400 seasons: 0.84), committed with every
page. The summary above, 110-160 KB, comes to 0.81 (Yahoo) and 0.89 (ESPN);
without the spread of each player's expectation it was 0.53, so the spread
is what carries it. Each refresh re-measures
it on the trades the finder priced exactly, and the page shows the typical
error: at publish on week 4, 0.6-0.8 points of title odds against a full
simulation whose own noise on a trade is about 0.4. When the ticked trade
is one the finder priced, the exact figures are shown beside the estimate.

The page's script mirrors a Python reference (`trade_eval.py`) line for
line, on the same data and the same random numbers (a hash of player,
season and week, so both languages draw identical seasons); a test runs
both on the same trades and requires every number and every reason to
match. Building it found one bug in the trade finder: a two-for-one could
drop a team's only D/ST to make room, because roster minimums were checked
only at the skill positions. They now cover every position, capped at what
the roster already had (a league without kickers), as waiver plans do.

### Yahoo, on the same engine
The Yahoo sync now reads what the simulator needs, from pages a logged-in
browser already gets:

- **Settings.** The rules table states the playoffs in one line -- "6
  teams - Week 15, 16 and 17" -- which gives the field, the regular
  season (everything before the first playoff week) and the round length.
  Also the waiver type (a continual rolling list), reseeding, and whether
  a median game is played.
- **Waiver order and activity.** The standings table carries each team's
  waiver priority and its pickups so far -- the same two numbers ESPN
  gives, so priority cost and rival claim odds work unchanged.
- **Every roster**, one team page each.
- **The schedule**, from the league page's matchup list, one page per
  remaining week. It is read once a season and reused from earlier
  snapshots, and kept only when every remaining week is complete: a week
  with games missing would hand out too few wins and skew every team.

Two rules the ESPN league does not have, now modelled for both:

- **Reseeding.** After each playoff round the best seed left plays the
  worst seed left. A fixed bracket would send the top seed into the 4/5
  winner even after the 6 seed pulls an upset.
- **Only a rolling list charges for a claim.** On an order that resets by
  standings each week (or FAAB), a claim costs no future priority.

A fourteen-team league is about 260 simulated players; 6,000 seasons and the
candidate moves take under a minute and about 1 GB.

The probe that found these pages printed table headers and page titles
without scrubbing them, which put two managers' first names and the league
name in a public workflow log. Both now pass the same whitelist as the rest
of the probe output, and a test holds them to it.


### Playoff-week factors for held units, checked on their own

The D/ST and kicker cards that say "held for the playoff weeks" rest on the
schedule factor for weeks 15-17 as it stands in October. The original fit
(`fit_schedule_dstk.py`) scored every later week; `scripts/fit_playoff_units.py`
scores only weeks 15-17, from checkpoints 4-9, 2023-2025:

- **D/ST: keeps.** RMSE 8.784 flat -> 8.551 at the production exponents
  (better 2 of 3 seasons, 2023 a hair worse); a shrink fitted held-out on
  the other seasons' playoff weeks comes out near 1 (0.95 on all), so the
  factor is not overstated. The five units with the best playoff schedule
  scored 15%, 20% and 38% over their baseline relative to the rest, in each
  season.
- **K: thin.** RMSE 4.741 -> 4.728 (2 of 3), but the factor barely moves
  (sd 0.045) and the best-schedule kickers beat the rest only in 2025. A
  kicker card leaning on its playoff weeks is leaning on very little; left
  as is because it rarely decides one.

Even where the matchups are real, a defence stashed in October holds a
bench spot for two months, and the simulation prices that spot too cheaply.
So playoff-week defences and kickers are now priced only from three weeks
before the regular season ends (week 12 of 14), or earlier once the team's
playoff odds reach 95% (`roster.playoff_units` in config.yaml). Before that
they show up only as next-week streamers.

A card whose edge is inside the simulation's noise was labelled "Close
call: lean claim", which read as advice. It is now "Toss-up: no clear
edge", and its note says the simulation cannot tell it from standing pat.

### Kicker wind forecast: tested on the runner, dropped

`wind-fit` (Open-Meteo archived forecasts, 2023-2025, calibrated
leave-one-season-out: RMSE vs recorded wind 5.17 raw, 4.96 calibrated)
against the stadium's typical wind: MAE 3.7197 -> 3.7193, rank correlation
0.171 -> 0.173, better in 0 of 3 seasons on both measures. Windy games
(forecast 12+ mph) improved, but there were 9. No `wind_forecast.json` is
committed, so the forecast module stays inert and kickers keep the typical
wind fill.

### Kicker drive stalls: tested, not kept

Subvertadown frames kickers by where drives stall. The kicker model
already carries field-goal tries per drive, red-zone touchdown rate and
field goals' share of scores; `scripts/fit_kicker_stall.py` adds the split
behind tries per drive, each a shrunk, leak-free team rate set against the
opposing defence:

- **range**: drives reaching the opponent's 35 (about 45% of drives);
- **stall**: the share of those that end without a touchdown;
- **kick**: the share of those stalls that end in a field-goal try, which
  captures fourth-down habits and how far the coach trusts the kicker;
- **long stalls**: drives dying between the 25 and the 35.

From these it builds expected tries per game. Walk-forward 2023-2025:

| Variant | MAE | Rank corr | Top-5 hit |
|---|---|---|---|
| Production | 3.7187 | 0.1743 | 0.552 |
| Plus expected tries | 3.7185 (2 of 3 better) | 0.1764 | 0.552 |
| Plus every component | 3.7198 (0 of 3 better) | 0.1766 | 0.541 |

The composite clears the letter of the rule by two ten-thousandths of a
point, which is noise. Its correlation with the tries actually taken is
-0.006, so it has no signal for the thing it estimates; the team's implied
total manages only +0.011. A kicker's tries in any one game are close to
unpredictable from what is known beforehand, and what can be known is
already in the Vegas total. Not shipped.

The first run counted kickoffs, which nflverse attaches to the kicking
team's drive at the 35, so 72% of drives "reached range". The script uses
snaps, tries and punts only. The production red-zone flag (the 20) is
essentially untouched by this.

### Similar past matchups: kept for kickers, not for defences

Subvertadown shows each kicker and defence the most similar historical
matchups and what they scored. `scripts/fit_analogs.py` tests that as a
forecast. For every week, each unit is matched to its `k` nearest earlier
games on standardised pre-game features, its own and the opponent's, and
takes their mean score. That mean is scored alone and blended with the
shipped model's walk-forward projection; `k` and the weight were picked on
two seasons and scored on the third.

- **D/ST: dropped.** Every variant (Vegas features only, or with team
  ratings; pool from 2021 or from 2015) was worse than the model in all
  three seasons, or no better. The held-out weight came out at 0-0.15.
- **K: kept, as half and half.** Matching on implied total, spread, total,
  dome, field-goal tries per drive, red-zone touchdown rate for and
  against, and the kicker's long-try share, with 100 neighbours from 2015
  on. Production features, MAE (rank correlation):

| Season | Model | Half and half | Analog alone |
|---|---|---|---|
| 2023 | 3.606 (0.156) | 3.571 (0.181) | 3.558 (0.162) |
| 2024 | 3.823 (0.189) | 3.796 (0.227) | 3.779 (0.230) |
| 2025 | 3.737 (0.177) | 3.733 (0.164) | 3.748 (0.136) |
| 2026, weeks 1-5 | 3.810 (0.017) | 3.789 (0.034) | 3.774 (0.041) |

  The held-out weight chose 0.8-1.0, but the analog alone lost in 2025, the
  latest full season. Half and half is better on MAE in all four seasons
  and on rank correlation in three, so that is what ships. It is not a bias
  fix: a linear recalibration of the model alone made it worse (3.737 over
  2023-2025). The pool runs from 2015 because the 2021-on pool lost.

The pool is built each run from play-by-play back to `since` (six extra
seasons, cached with the rest). If those cannot load, the pool falls back to
the training seasons. A kicker without lines keeps the model's number. Each
kicker's line on the page names the similar-matchup average. The backtest
and model selection still grade the model alone. Config `model.analogs`.

### Sleeper projections: kept, as a last blend step

Sleeper publishes weekly PPR projections for every skill player, free, and
serves past weeks. `scripts/fit_sleeper_projections.py` (runner job
`sleeper-fit`; the sandbox cannot reach the host) graded them on 2023-2025
against our production model replayed on the games before each week
(weeks 4-10, 12, 14; 1,205 players who played and were projected 3+):

| | MAE | Rank corr | Bias |
|---|---|---|---|
| Our model alone | 5.168 | 0.608 | -0.11 |
| Sleeper | 5.119 | 0.625 | +0.50 |
| Blend, weight fitted on the other seasons (0.45-0.60) | 5.045 | 0.628 | |

The blend is better in all three seasons (5.146 -> 5.088, 5.202 -> 5.082,
5.154 -> 4.966). By position Sleeper is better for RB, WR and TE and worse
for QB (6.90 against 6.53), where the 50/50 is level with ours.

This season, weeks 3-5 (108 graded rows), against the published blend
(model, platforms, betting props and FantasyPros): published 4.633, Sleeper
alone 4.592, and the published blend moved toward Sleeper by 10% / 20% /
30% / 50% gave 4.622 / 4.612 / 4.603 / 4.586.

Two reasons for only 0.25 in the config, not the fitted 0.5:

- **The historical test compared against our model alone.** The platform,
  betting and FantasyPros numbers cannot be reproduced for past weeks, so how
  much Sleeper adds *on top of them* rests on 108 rows.
- **The archived projections may not be strictly pre-kickoff.** Past weeks
  were pulled after the fact; Sleeper may have updated them for who actually
  played. Players who did not play are excluded from the grade, which limits
  but does not remove that. The live number is pulled fresh at each refresh,
  before kickoff.

So it enters as one more step in `blend_market`: after the betting and
FantasyPros steps, on the if-he-plays number, the blended projection moves
`roster.sleeper_projection.weight` of the way to Sleeper's. The number it
saw (`sleeper_projection`) and its weight are logged with every projection
(`skill_log.parquet`) and graded on the scorecard as another source, so
the weight can be refit on genuine pre-kickoff values once enough weeks
are in (the same gate as the betting weight). A player Sleeper does not
cover is left as before.

#### Matching by name: Sleeper had covered one player in five

Cade Otton was recommended as a start while he was a free agent, then lost
to Tyler Higbee the moment he was added. His own number never moved (7.67
before and after). Higbee's did: 7.25 -> 8.52, when Sleeper raised its
projection for him from 4.4 to 9.4. Otton had no Sleeper number at all. The
reason: Sleeper's projections were matched through the `gsis_id` in its
player database, which is filled mostly for veterans. In the week-6 log,
only 20% of projected players had a Sleeper number (Higbee, a 2016 draftee,
did; Otton, 2022, did not), so the blend's last step moved some players and
not others.

Rows without a `gsis_id` are now matched by name on the same team and
position, as the depth charts already were (`sleeper.match`); a name shared
by two players on one team and position is left unmatched. The fit script
uses the same matcher, and was rerun on everyone (2023-2025, 4,063 graded
rows, 20-35% matched by id, the rest by name):

| | MAE | Rank corr |
|---|---|---|
| Our model alone | 5.071 | 0.599 |
| Sleeper | 4.922 | 0.640 |
| Blend, weight fitted on the other seasons (0.70) | 4.886 | 0.640 |

Better in all three seasons (4.898 -> 4.740, 5.105 -> 4.901, 5.210 -> 5.016).
The newly matched players gain more than the veterans did (5.017 -> 4.793,
against 5.186 -> 5.098). This season, weeks 3-6 (618 rows), moving the
published blend toward Sleeper by 0 / 10 / 20 / 30 / 50% gave 5.332 / 5.327 /
5.326 / 5.325 / 5.329. The weight stays at 0.25: the best published-blend
gain is at 20-30%.

Free agents and rostered players otherwise go through the same pipeline:
the same model, platform blend, FantasyPros projection and betting props. The
props are bought for the games holding your players in either league, which
this week covered 26 teams; a free agent elsewhere is blended without them.

### Player comparisons: kept for quarterbacks only

The kicker comparison worked (similar past matchups), so
`scripts/fit_player_comps.py` asks the same of every skill position. Each
player-week is described by what was known before it: expected points per
game over his last 4 and 8 games, PPR points, targets, carries and target
share over the last 4, and his team's implied total and spread. Its
forecast is the mean score of the `k` nearest earlier player-weeks at his
position, in a pool back to 2015. It was judged against our production
model replayed on the games before each week, on weeks 4-14 (every other
week) of 2023-2025, for players who played and were projected 3+
(4,145 rows). `k` and the weight were picked on two seasons and scored on
the third.

- **All positions together: dropped.** MAE 5.036 -> 5.036, better in 1 of 3
  seasons. The comparisons alone were worse than the model at every `k`.
- **By position:** QB 6.334 -> 6.187 (2 of 3 seasons; rank correlation
  0.42 -> 0.45). RB, WR and TE were each slightly worse.

QB was found by slicing, so it was then tested on weeks it had not been
seen on: the odd weeks 5-13 of 2023-2025 and weeks 3-6 of 2026, with the
setting fixed in advance at `k` 100 and weight 0.8:

| Season | Model | 80% comparison | Comparison alone |
|---|---|---|---|
| 2023 | 5.904 | 5.834 | 5.839 |
| 2024 | 6.256 | 6.115 | 6.139 |
| 2025 | 7.023 | 7.045 | 7.096 |
| 2026 | 6.222 | 5.933 | 5.881 |

That is better in three of four seasons (6.351 -> 6.232), with rank
correlation up in three. It ships for quarterbacks. The model's own number
moves 80% of the way to the comparison mean, before the platform, betting,
FantasyPros and Sleeper blends, which is where the test measured it. Replayed
through the production code, 2024 went 6.256 -> 6.070 and 2026 went
6.222 -> 5.821, with 97% of quarterbacks getting a comparison. Each
quarterback's card says what similar past weeks averaged. Config
`roster.comps`.

Because the final number blends in other sources, the change to what is
published is smaller than the model-level gain. The quarterback model also
under-projected in these replays (bias -0.5 to -1.2), which is worth a look
on its own.

### Yahoo sign-in expiry alert

The Yahoo cookie lapses about weekly, and until then the Yahoo tab silently
showed the last good sync. The `Sync leagues` step now keeps its output; if
the sync failed with "Yahoo session has expired", a follow-up step opens one
issue titled "Yahoo sign-in expired" (never a second while one is open), which
the GitHub mobile app pushes to a phone, and a later successful sync closes
it. The workflow gains `issues: write`. The issue holds instructions only,
no cookie value.

### Rest-of-season comparisons: kept, at 20%

The weekly player comparisons helped only quarterbacks; this asks the same
of the season value, which drives waivers, trades and title odds.
`scripts/fit_ros_comps.py` describes each player at a checkpoint by his
games before it: games played, points and expected points per game, targets,
carries and target share; his last four games; last season's points and
expected points per game; career games since 2015; and the week. Its
forecast is how the 100 player-checkpoints most like him at his position
finished (rest-of-season points per game). Only earlier seasons are used,
because a same-season player's finish is still in the future at the
checkpoint. Graded against our season value replayed through `ros_backtest`
at weeks 3, 4, 5, 6, 8 and 10 of 2022-2025: players without an out or IR
tag, valued 3+, with 3+ games left (5,801 player-checkpoints). Weight and
`k` were picked on three seasons and scored on the fourth.

| Season | Ours | Blend | Rank corr |
|---|---|---|---|
| 2022 | 2.633 | 2.617 | 0.708 -> 0.713 |
| 2023 | 2.623 | 2.628 | 0.751 -> 0.751 |
| 2024 | 2.905 | 2.900 | 0.714 -> 0.716 |
| 2025 | 2.693 | 2.670 | 0.680 -> 0.683 |

That is MAE 2.713 -> 2.704 per game, better in three of four seasons. The
held-out weight was 0.20-0.25 every time. The comparisons alone were worse
than ours (2.83 at best).

The gain is small and borderline: 0.0125 a game, about two standard errors
when clustered by player-season. It is concentrated where it matters. For
players we value at 14+ a game the gain is 0.058; under 7 a game it is
-0.009. By checkpoint it is largest at weeks 3-5 and gone by week 10. So
it is applied as tested and no further:

- 20% toward the comparison mean;
- weeks 3-10 only;
- players without an out or IR tag;
- on the model's season value, before the FantasyPros consensus blend.

Replayed through the production code, 2025 went 2.693 -> 2.670 and 2024
went 2.905 -> 2.894, moving 98% of players. A card notes the comparison when
it is a point or more from our value. The finished-season pool is cached in
`data/raw` and costs about 1.3 seconds a projection. Config
`roster.ros_comps`. By position only WR passed on its own; the pooled
version is what ships. `scripts/fit_ros_comps.py` and
`scripts/fit_player_comps.py` turn their own comparison off for the
baseline, since the page now applies it.

### Late swaps: a covered questionable starter is worth more

The lineup simulation treated a questionable starter as a coin flip: in the
draws where he sat, his slot scored zero. But inactives come out about 90
minutes before each game, and both leagues lock players game by game. If
your bench has an eligible player whose game has not started by then, a
starter ruled out is simply swapped. So a questionable player in a 4:25
game with a 4:25 or Sunday-night backup costs almost nothing when he sits.
A questionable player in the 1:00 window, with only 1:00 backups, still
costs his whole slot.

The optimiser now keeps, for every draw, whether each questionable starter
sat (`sample_points(..., sits=)`). For every lineup it pairs each
questionable starter with the best bench player who could still replace
him: eligible for his slot, not out, not in an IR slot, and kicking off no
earlier than 90 minutes before him. Each bench player covers at most one
starter. In the draws where the starter sat, the bench player's draw is
added. This applies to your side only; the opponent's lineup is taken as
set. The recommended lineup's swaps are spelled out on the page ("if X is
ruled out, start Y in his place"). The win odds count on the user making
that swap.

Kickoffs come from the nflverse schedule already used for locks
(`PlayerRow.kickoff`). One limitation: the page's hand lineup editor scores
from the same draws without the swap, so for a lineup with a covered
questionable starter it shows slightly lower odds than the recommendation.

### Live scores in the browser

During games the page used each starter's pre-game projection until nflverse
published the final stats, often a day later. More full refreshes would have
been the wrong fix: 6-8 minutes each, more Yahoo page loads on your cookie,
and every projection rebuilt when only the scores moved.

The page now reads live scores itself, with no workflow runs. ESPN's public NFL
scoreboard and game summaries answer browsers on other sites
(`Access-Control-Allow-Origin: *`, probed with the `live-probe` job).
`roster/live.py` puts a live card at the top of the Lineup tab. It carries both
sides' starters (your lineup as set and your opponent's), their ESPN athlete
ids (ESPN's league ids are ESPN's; Yahoo's are matched through nflverse's
roster table, with the name as a fallback), the league's scoring rules, and
2,000 of the draws that priced the matchup, starter by starter.
`static/live.js` turns each box score into fantasy points with those rules
and rescores the draws:

- a finished game counts what he scored;
- one not started counts the draw;
- one in progress counts his points so far plus the draw's share of the time
  left: the mean scaled by the share left, the spread by its square root;
- a defence in progress is blended instead: the current points (its
  points-allowed tier moves with the score) weighed against the draw by the
  time left.

P(win) is the share of draws you finish ahead, shown beside the pre-game
figure, with both scores so far and the projected finals. It polls once a
minute while the page is open and a game is on, and stops when every game is
final. The card stays hidden until a game has started.

Checked against week 5's fifteen finished games (`live-check` job,
agreement only):

- skill players against nflverse's PPR points: 99.4% exact (336 players); two
  were 2 points low, probably two-point conversions written differently;
- kickers against our recorded actuals: 100% (30);
- defences: 90% (30); three were 2 points high.

Blocked kicks and the return unit's own muffed punts are not in the box score,
so they are read from the play-by-play. The card says the platform's own score
is the final word.

### Live P(win): early pace does not predict the rest of the game

One idea was to weight each live draw by how well it fits the game so far: a
quarterback on a hot pace would make the draws where he is good count more,
and through them, his receivers' draws. Tested on 2022-2025 play-by-play
(13,864 player-games with a projection of 5 or more; fantasy points rebuilt
quarter by quarter matched nflverse's finals exactly for 98.8% of games). At
the end of each quarter, the final score was predicted from the points so
far and the pre-game projection, and graded by CRPS (the whole predicted
range, in points):

| end of | as built | weighted, strongest tested | weakest tested |
|---|---|---|---|
| Q1 | **3.44** | 4.32 | 3.44 (a tie) |
| Q2 | **2.70** | 3.78 | 2.70 (a tie) |
| Q3 | **1.93** | 2.90 | 1.93 (a tie) |

Every weighting did worse, in every season; the lighter the weight, the
closer it came to the method as built, and it never beat it. A player's early
points say almost nothing about the rest of his game beyond his projection:
the points already scored count, and what is left is about what was expected.

The same data checked how the method as built shrinks the spread for the time
left. Scaling it by the square root of the share remaining beat powers of
0.35, 0.65, 0.8 and 1.0 in every season (CRPS 2.66-2.77 by season, against
2.67-2.84 for the alternatives). So the live P(win) is unchanged.

### Yahoo's free agents: the top 150 offensive players, not 50

The Yahoo sync read two pages of the offensive free-agent list (the top 50
by this week's projection), plus the top kickers and defences. In a 14-team
league the wire is thin: the Week 6 snapshot held 100 free agents, with only
6 running backs and 13 tight ends, so a sleeper with a modest projection
never reached the Yahoo waiver advice or the title engine's pickup list. It
now reads up to six pages (`yahoo_web.OFFENSE_PAGES`, offsets 0 to 125) and
stops at the first page with nobody new, so the list ends where Yahoo's does.
Players are de-duplicated by id. About four more page loads per sync, at the
same pace as before. Nothing else about how free agents are priced changed.

### Players on IR can be traded

The trade finder and the page's trade evaluator left out every player in an
IR slot, on both sides, though both platforms let an injured player be
traded. Now they are offered and asked for like anyone else, and roster
room is counted in active spots (`trades._active_change`, mirrored in
`trade_eval.active_change` and its script): an incoming player who can sit
on IR takes a free IR slot instead of forcing a drop, and an outgoing one
from IR frees no bench spot. The leagues' IR-slot count is not in the
synced settings, so it is the most any team is using (`ir_capacity`: 2 in
both leagues today), a lower bound. Season values and the simulation already
carry an injured player's return (his reported timeline or the measured
absence), so what he is worth in a trade is priced as before.

### A power ranking beside the title odds

Title odds are not "the best teams": they mix roster strength with the
record already banked, the schedule left, byes and seeding. A team at 6-1
with an average roster can out-rate a 3-4 team with the league's best.
`SeasonOdds.power` is the record-blind answer: each team's all-play win rate
over the rest of the regular season (the share of the other teams' scores it
beats in an average simulated week, ties half), from the same simulation and
the same `strength_fade` as the odds, so early in the season it does not
exaggerate gaps that waivers will close. The season table gains a Power
column, rank and percentage. It orders teams the way the weekly score
distribution does, so a steady team and a boom-or-bust one with the same
mean differ only a little; expected points a week would not separate them at
all. Graded loosely: real all-play results each week are available to check
it against as the season goes (not done yet).

The table also shows the expected points a week for the rest of the regular season
(`pts_ahead`, after the fade) and the points a week scored so far (`pts_so_far`): a big gap
between them means the roster has changed (injuries, a trade) or the points came on luck.
CMoney (Yahoo) on 2026-10-26: 134.5 so far, 110.0 ahead, from a roster that lost no one but
has Samuel, Croskey-Merritt and Montgomery out.

### Logging the lottery tickets, to test prop prices and FantasyPros ranges later

The ticket's big-week chance already rests on the blended projection (our
model, the betting market's props where he has them, FantasyPros, Sleeper).
What could still sharpen it is the market's touchdown price for a low-
projected back or tight end, or FantasyPros' high/low range for a backup
with an uncertain role. Neither has history for past seasons (the props log
began this season and skips most deep players), so they cannot be validated
on 2022-2025 and are not used.

Every shown ticket is now logged (`lottery.log_tickets`, from the publish
run for your team: `results/<profile>/ticket_log.parquet`, one row per
season, week, window and player, replaced until kickoff) with the model
projection, FantasyPros' projection, the props mean and stat lines, %
rostered, the bar and the three chances. `lottery.grade_tickets` joins the
week's real points and reports the big-week chance said against the hit rate
by band. After a few hundred ticket-weeks (about 4-6 weeks), test whether
the prop price or the expert range beat the current shape held-out by
season, and switch over only if they do.

### Lottery tickets: where the percentages come from, and two fixes

"Chance of a top-14 week" is read off the player's projection and the same
outcome distribution the lineup simulator uses, against a bar: the 14th-best
score at his position in an average week, 2021-2025 (RB 16.0, WR 18.4, TE
9.8, QB 16.7), injury tag included. "Next in line" is the league-wide chance
a lead back misses the next game (8.5%, 2021-2025) and "Keep?" combines the two.

**Graded** on 2022-2025 replay projections of 0.5-12 points (n = 17,229),
predicted against hit, by position and projection band: receivers, tight
ends and backs within about a point, QBs about half too high (QB projected
4-10: 7-16% predicted, 5-9% hit).

**Two changes.**
- `boom_scale: {QB: 0.65}` (config). Scale picked on three seasons and scored
  on the fourth: 0.60-0.70, log loss 0.2391 -> 0.2306, better in 4 of 4.
  Backs (best scale 0.95, better 1 of 4), tight ends (1.1, 3 of 4) and
  receivers (1.15, 3 of 4) gained under 0.2% and are left alone.
- The handcuff's 8.5% is now the lead back's own: odds-scaled by his
  `hazard_mult` (the season simulation's per-player absence hazard, from his
  record of missed games). A lead who has missed games lately says so on the
  card.

Still a league-wide average per lead back for the job-opens part otherwise,
and "keep" assumes a spike without more opportunity behind it fades.

### Playoff and title odds during your game

The live card (static/live.js) already rescored your matchup as games went
on. It now also shows your playoff and title odds with this game going the
way the live P(win) says. The season model prices each remaining game both
ways (`Stakes`: P(playoffs) and P(title) if you win it and if you lose it,
everything else held as it fell). The card carries this week's pair
(`live.season_stakes`) and moves the odds along the line between them by how
far the live P(win) has come from its kickoff value. Nothing moves before
kickoff, a certain win or loss lands on the "if you win/lose" figure, and
it never goes outside 0-100%.

It is this game only. Other matchups and the rest of the season are held as
modelled until the next refresh counts finished games (`locked.py`: a game
final and published locks its players' scores into the season simulation).
Not shown in a playoff week, for a team the season model does not cover, or
when the stakes are missing. Not graded: the live P(win) is the raw draw,
without the 0.78 calibration of `lineup.calibrated`, so it reads a little
surer than the lineup tab's.

### Defences and kickers in the replay, and a calibrated P(win)

The replayed leagues now have a D/ST and a K slot. Each team streams both
every week, worst record first, best projected first, from the shipped
streaming models' walk-forward projections. Every 2022-2025 unit-week is
projected from earlier games only (`backtest.walk_forward`, the selected
estimator and penalty; `league_replay.unit_rows`). Free units are the
wire's replacement level in the season model, and a unit's link to the QB
facing it is drawn as in production.

**The units themselves hold up.** Points on projection within a week: D/ST
1.07 +- 0.06, K 1.03 +- 0.15. The ten best projected each week scored
above their projection (D/ST 13.6 against 13.2, K 8.8 against 8.6), so
streaming the top of the list carries no selection bias.

**This week's P(win) was too sure of the favourite.** With full lineups,
favourites won 59.1% against 61.4% predicted; the 60-70% bin won 59.6%
(95% interval 57.6-61.6%) against 64.3%. The margin's spread is right
(9.8 / 24.5 / 50.3 / 75.1 / 89.9% of results under the predicted 10 / 25 /
50 / 75 / 90th percentiles), but the projected gap between two lineups holds
up only 0.83 of the way. That gap was already there on the skill side (0.84);
the units add variance, not bias. Skill-only, a pull toward 50% did not pass;
with the units in, it does.

`lineup.calibrated` maps p to Phi(k Phi^-1(p)), `WIN_SHRINK` k = 0.78 (0.91
since the level calibration took most of the gap out at its source: "The top of
the weekly number"). Held
out by season, each fold picked 0.76-0.82, Brier 0.2373 -> 0.2366 and log
loss 0.6673 -> 0.6657, better in all four. It applies to every P(win) the
lineup code reports: the optimiser, swap explanations, stream and pickup
options, and the in-page lineup editor (the same mapping in its script).
It is monotone, so the chosen lineup never changes, though gains near 50%
read about a fifth smaller. The live in-game P(win) was at first left
unmapped (it was not graded); see below.

(Found 2026-11: the recommended lineup's own P(win), taken from the
confirmation draws, had been left unmapped, so the headline tile showed the
raw draw while the "as set" figure was mapped. It is mapped now too. The
score charts behind the tile are histograms of exactly those draws; once a
game kicks off they are redrawn from the live draws, and the tile shows the
live P(win).)

**The live number starts where the pre-game one stood.** Left unmapped, the
live P(win) jumped at the first kickoff from the mapped pre-game figure to the
raw draw (57.8% to 60% for a 60% draw) with nothing having happened, and its
"before kickoff" figure disagreed with the tile. The live card now maps the
draw with an exponent that starts at the pre-game `k` and moves with the share
of the game's uncertainty still to play; how it moves was then graded
("Grading the live win chance", below).

### Rivals competing for the same waiver players: need still does not predict

Re-tested "Who actually gets picked up" with the weeks collected since. Every
unowned QB/RB/WR/TE in week w, and whether another team held him in
week w+1 (ESPN 2,735 player-weeks, 2.2% added; Yahoo 316, 10.1%). The claim
chance by % rostered, against the same plus the share of rivals he would
start for (`would_start`), leave-one-week-out log loss:

| | % rostered | + rival need | + season value |
|---|---|---|---|
| ESPN | 0.08912 | 0.08909 | 0.08909 |
| Yahoo | 0.33595 | 0.33491 | 0.33491 |

Need adds nothing in ESPN (0.00003) and the coefficient is negative in both
(ESPN -0.9, Yahoo -4.0), the wrong way for competition for the same players.
Yahoo's 0.001 comes from a negative sign on 316 player-weeks, not demand.
Managers follow the platform's % rostered, not their own holes. So no
rival-need term is added to `claim_odds`; each target's chance stays the
fitted rate by % rostered, the ones ahead of you in the waiver order taking
him in proportion. Worth rerunning at the end of the season (the Yahoo
sample is small).

### Late scratches and in-game injuries: nothing to add

Does the model need to treat an active player as possibly missing the game
(ruled out late) or leaving it hurt? Checked on the replay's weekly
projections for untagged players projected at 4+ (a game he missed scoring 0):

- **They play.** Lead players with no injury tag played 99.5% (RB1), 99.6%
  (WR1), 97.6% (WR2), 97.7% (TE) and 93.6% (QB) of their team's games.
- **Our numbers are not too high.** The average miss against the
  projection is +0.4 to +0.5 for RB1, WR and TE (the projection runs a little
  low), -0.35 +- 0.19 for the lead QB. Tagged (Q) players: played 72.3%,
  projected 7.65 against 7.63 scored: the chance-to-play mixture already
  prices them.
- **Backups look like scratches but are not.** Untagged QBs projected at 4+
  played 73.6% of the time (bias -2.0); these are quarterbacks behind the
  starter, and the depth chart already handles them.
- **The tails are right.** Of played games by players projected 12+, 3.7%
  scored under 3 points, and the weekly margin's spread calibrates
  (9.2 / 24.0 / 50.3 / 75.8 / 90.6% under the predicted 10 / 25 / 50 / 75 /
  90th percentiles).

A late-scratch hazard on top would lower means that are already unbiased or
low and would double count the tag mixture, so none is added. In-game
injuries are inside the outcome shapes (fitted on every game he was on the
field for).

### An odds check for model changes

`scripts/grade_league_odds.py --leagues 6 --check odds_baseline.json` plays
24 replayed leagues and fails if weekly P(win), P(playoffs) or P(title) Brier
scores are worse than the baseline by more than 0.003, 0.006 and 0.004 (set
above the spread between a few leagues and 25). The `odds-check` workflow
runs it by hand (it reads the weekly run's nflverse cache and rebuilds the
replay's weekly projections and the D/ST and K backtest); it is not wired to every push.
`--write-baseline` refreshes the file when a change is meant to move the
scores. Baseline (6 leagues a season): P(win) 0.2268, P(playoffs) 0.1589,
P(title) 0.0859.

### Early-season strength: no preseason pull, and production now logs its own

On the replayed leagues, team strength at week 1 was the weakest point. With
each roster frozen at week 1, real rest-of-season points rose only 0.71 for
each point of the model's expected points (0.84-1.03 at weeks 4-13). Before
adding a preseason pull toward the average, I looked for where the extra
spread starts:

- **Players' season values at week 1 are not it.** The simulator's
  per-player expectation (points per team game) against what followed:
  slope 0.99 at week 1, 0.86-0.97 at weeks 2-5, QBs on the narrow side
  (1.0-1.2), TEs a little wide (about 0.8). Within tiers of similar players
  (6, 12 or 24 at a position) it is 0.9-1.1. So the small gaps between
  players drafted near each other are as real as the large ones.
- **The team model mostly corrects the plain sum.** A "best lineup by
  season value" total is far more spread out (slope 0.53-0.74). The season
  model brings it to 0.84-1.03 from week 4 on with absences, byes and the
  wire.
- **What is left is one checkpoint.** Week 1 alone, about +-0.08, on replay
  values that lack the FantasyPros consensus production blends in at
  week 1 (weight about 0.5).

That is not enough to fit a pull, so none is applied. What production
lacked was a way to grade its own numbers:

- The projection log (`skill_log`) gains `ros_value`, the final season value
  after the consensus blend (`vegas.log_season_values`, after
  `blend_season`).
- The odds log gains each team's expected points for the rest of the
  regular season (`SeasonOdds.exp_points`, after the strength fade) and its
  points so far. At season's end `odds_log.grade` reports a
  `strength_slope` for each logged week: real points the rest of the way on
  expected, both against the league average, the replay's measure. The
  ESPN and Yahoo leagues then say for themselves whether week-1 and
  early-season strength needs a pull.

### Edges that did not hold up in the full pipeline

The league replay ("Grading the odds on replayed leagues") showed rosters
built on our numbers came out weaker than those numbers said. Graded alone,
players' weekly projections looked right, so the question was which part of
a projection a lineup or a claim leans on that does not hold up.

**The replay now reads the closing lines.** `ros_backtest.project(...,
lines=True)` scales each past week by its closing implied totals from the
nflverse schedule (`historical_implied`), as production scales by the
market's. Without them, the matchup adjustment stood in for the line and
looked twice as strong as it is (2.0 -> 0.98 once the lines were in), so
fits on the old replay would have misled production. The season-value fits
keep the old default (`lines=False`).

**Each part of the weekly number, graded.** One rebuild of 2022-2025 with
every part of our model's weekly number recorded. Actual points were
regressed on the season value plus each part's points, within position and
week; 1 means the part holds up as built. A game he missed scores 0, as the
weekly number prices it. (Dropping missed games first made the first-game-back
cut look wrong: it is right about backups who do not play.)

| Part of the weekly number | Slope |
|---|---|
| Season value | 0.97 +- 0.02 |
| The betting line | 1.04 +- 0.09 |
| Matchup and game script | 0.98 +- 0.27 |
| Snap-share trend | 0.93 +- 0.22 |
| Next man up | 1.01 +- 0.16 |
| Teammates' share (a receiver or back out) | 0.65 +- 0.13; RB 0.50 |
| A clearly worse quarterback (`qb_change`, WR) | -0.08 +- 0.14 |

**Two changes, held out by season** (each fitted on three seasons, scored on
the fourth):
- `qb_change` off. k = 0 in all four seasons, RMSE on the receivers it
  moved 7.27 -> 7.11, better in 4 of 4. Inside the full projection
  (snaps, shares, the line) the cut double counted. Its own fit graded
  against the volume model alone. The mechanism stays, tested; the season
  simulator's version was dropped earlier for the same reason.
- RB `team_share` power 0.5 -> 0.33. About two thirds of a back's share swing
  held up (k 0.60-0.70); better in 4 of 4, small.

Rebuilt with both, this week's projection over every player-week projected
at 3+: RMSE 6.833 -> 6.817, better in all four seasons (6.871 -> 6.824 on the
5,806 that moved; receivers 7.055 -> 6.913).

**Fading team strength.** On the same leagues with each roster frozen at the
checkpoint, the model's strength estimate holds up better (slope about 0.87
against 0.68 with claims). So about half of the gap is churn: managers level
rosters through the wire, the weakest claiming first. `SeasonModel` now
fades each team's expected edge over the league by `strength_fade` per week
ahead (`_fade`, computed from today's rosters and the same for any override,
so what a move adds passes through whole; this week untouched). Held out by
season, 0.95 was picked in three of four, P(playoffs) + P(title) Brier better
in 3 of 4 (0.2519 -> 0.2516: small). Real leagues churn more than the replay:
ESPN kept 70.5% of its week-1 skill players by week 7, the replay 85.2%.

**Re-graded**, the same 100 replayed leagues with lines in, before and after:

| | Before | After | Seasons better |
|---|---|---|---|
| This week's P(win), Brier | 0.2323 | 0.2312 | 3 of 4 |
| P(playoffs), Brier | 0.1704 | 0.1665 | 3 of 4 |
| P(title), Brier | 0.0881 | 0.0854 | 3 of 4 |
| P(title), standings-only on the same leagues | 0.0888 | 0.0871 | |

P(title) now beats the standings-only baseline: by 0.0017 against 0.0007
before.

**Still open.**
- Heavy favourites are a little overconfident (70-80%: 74.3% predicted,
  70.9% won).
- Season strength still regresses (slope 0.55-0.83).
- Week-1 values in the replay lack the consensus blend that production
  has.

### Grading the odds on replayed leagues

Every part of the season engine had been validated on its own; the numbers
a manager reads -- this week's P(win), P(playoffs), P(title), expected wins --
had not been graded as a whole. `roster/league_replay.py` drafts and plays
ten-team leagues on 2022-2025 with real players and real scores, as our
leagues run: QB/RB/RB/WR/WR/TE/FLEX, six bench spots, full PPR, weeks 1-14
regular season, six playoff teams over weeks 15-17 with byes for the top
two. Each week's projections come from the games before it only
(`ros_backtest.project`). Managers draft on their own noisy read of season
values, fill the starting spots they cannot field from the wire, make at most
one upgrade claim a week (worst record first), and start their best projected
lineup. P(win) comes from the lineup tab's correlated draws; the
`SeasonModel` odds come at weeks 1, 4, 7, 10 and 13. The baseline knows only
the standings (every remaining game a coin flip). `scripts/grade_league_odds.py`
runs 25 leagues a season: 7,000 games and 5,000 team-checkpoints.

**This week's P(win)** -- informative and close to calibrated: Brier 0.2316
(coin flip 0.25), log loss 0.655, the same in every season. Favourites won
61.4% against 62.0% predicted. The 70-80% bin is a little overconfident
(74.2% predicted, 70.9% won, 95% interval 68.0-73.6%); the margin's spread
is right (9.4/24.9/50.1/75.5/90.3% of results under the predicted
10/25/50/75/90th percentiles). At the checkpoints the season model's own
P(win) for the week (Brier 0.2338) was worse than the lineup draws' (0.2278)
on the same games.

**P(playoffs)** -- informative and calibrated: Brier 0.1658 against 0.1731 for
the standings alone, better at every checkpoint and in three of four seasons
(2024 even). Calibration bins all within or near their intervals.

**P(title)** -- calibrated but carrying almost nothing beyond the standings:
Brier 0.0861 against 0.0859, log loss 0.3030 against 0.3009 (frozen rosters:
0.0864 against 0.0873). What the model adds over the standings is worth
about half its weight (a logistic fit puts 0.5 +- 0.2 on it at every
checkpoint; 0.6-0.9 for P(playoffs)).

**Why: the optimizer's curse, not miscalibrated players.** Graded alone, the
replay's weekly projections are if anything a little cautious (slope of
actual on projection 1.07 +- 0.02 over 13,140 player-weeks). But a lineup
starts whoever projects highest, and a draft or claim takes whoever's season
value is highest, and the players picked that way are the ones whose numbers
ran high. So rosters built on our numbers are weaker than our numbers say:

| | Slope (1 = calibrated) |
|---|---|
| Weekly projected margin, real on projected | 0.87 +- 0.03 (0.75 in weeks 1-4) |
| Rest-of-season team points, real on expected | 0.58-0.84 by checkpoint (frozen rosters 0.52-1.01) |

Churn adds a little: the standings-only baseline does better when managers
make upgrade claims, which pull weak teams back toward the pack. A blanket
recalibration fitted on three seasons and scored on the fourth barely helps
(title Brier 0.0861 -> 0.0855; playoffs unchanged), so nothing is applied
on top of the odds. The fix belongs where the bias starts: discounting a
selected player's edge over the ones passed over.

**Limits.**
- Replay projections are our model alone. Production blends in the betting
  market, FantasyPros and Sleeper: on 2026 weeks 1-6 the blend's slope was
  0.95 +- 0.06 against 0.90 +- 0.06 for our model alone.
- Rival managers in real leagues pick by the platform's numbers, not ours,
  so the curse hits our own team harder than our rivals'.
- The replay has no D/ST, K or trades.
- Parts of the model (outcome shapes, correlations, hazards) were fitted on
  these same seasons.

### Teammates and opponents in the season simulation

Until now the season simulator (`futures.simulate`) drew every player's week
on its own, while the week's lineup optimiser already linked players in the
same game. A quarterback's big week is usually his receivers' big week too,
and a bad week for the defence facing him. Independent draws made a stacked
team's weekly total too narrow. That matters for P(win) each week, and so
for the standings and the title odds.

Now each simulated week, the players in each NFL game are drawn together
through the fitted residual correlations by role in `outcome_model.json`,
the same table the lineup optimiser uses (QB and his WR1 +0.34, QB and TE
+0.26, QB and the defence facing him -0.44, the two QBs +0.18). It is a
Gaussian copula, so each player's own distribution is unchanged. The games
come from the NFL schedule (`season.nfl_opponents`). The setting is
`roster.season_correlation`.

**Held out**, on the 2022-2025 replay (24 checkpoints), with the
correlations refit leaving out each test season. Graded on weekly totals
against what happened:

| Weekly total | 80% band, independent -> linked | Dispersion ratio | CRPS |
|---|---|---|---|
| Team stack (QB+WR1+WR2+TE), n=8,089 | 75.5% -> 78.8% | 1.30 -> 1.10 | 10.823 -> 10.823 |
| Whole game (both stacks), n=3,842 | 71.8% -> 78.3% | 1.50 -> 1.16 | 16.523 -> 16.468 |
| Single player, n=8,089 | 88.4% -> 88.5% | 0.93 -> 0.93 | 4.578 -> 4.577 |

The bands and the dispersion improve in every season, for both stacks. CRPS
is dominated by misses in the mean, which this change does not touch. It is
better overall for games (worse in 2023 only) and flat for team stacks
(worse in 2023 and 2024, each by under 0.3%). Kept on the band and
dispersion grades, which are what a correlation changes. The remaining
dispersion above 1 suggests teammates' longer-run errors are linked too (a
whole offence better than expected). That is not modelled yet.

The replay has no D/ST or kickers, so their links (most strongly QB and the
defence facing him) rest on the fitted table alone, as in the lineup
optimiser.

**Tried and dropped: receivers losing part of their level while their lead
QB is out.** Graded against the volume model alone, with no betting line
(`fit_qb_change.py --no-line`; the season simulation's future weeks have
none), receivers with a clearly worse new starter fall short by 22.5% times
the share of their recent games the old starter threw. That was better in
all four held-out seasons on those weeks (5.43 -> 5.19 RMSE); tight ends and
backs showed nothing. In the season simulation, though, it made receivers'
rest-of-season points per team game worse on the replay:
- all receivers: bias +0.39 -> +0.48, CRPS 1.587 -> 1.595;
- receivers whose lead QB is out at the checkpoint: bias +0.30 -> +0.64,
  CRPS 1.363 -> 1.407, worse in three of four seasons.

Their season values already carry it, and the weekly projection keeps its
own cut (`qb_change`) for the week a backup starts. Not shipped.

### A review of the title odds: intervals, the second run, dropped players

An outside review of how P(title) is computed; the first fixes:

* **Intervals.** Each title and playoff percentage now carries a 95%
  Wilson interval for the simulation's own noise (a 10% title chance is
  +-0.8 points at 6,000 seasons, +-1.5 at the 1,500 of a quick refresh; "+-0.4"
  had been one standard error, not a margin). It says what a rerun could
  move, not whether the model is right.
* **The second run only prices the choice.** Moves, plans and trades are
  chosen and ordered on one simulation and priced on an independent one --
  but the shortlist had been re-ranked and filtered on the second run too,
  which picks its favourable noise in turn. Now the first run chooses and
  orders; the second only supplies the numbers and the verdict (a move it
  reads as no gain shows as "wait", a plan as "no clear edge on a second
  run", a trade as a toss-up).
* **A dropped player goes back to the wire.** One worth more than the free
  agents there is claimed by a rival the next week (the claim draw used for
  breakouts). Doing that exposed a bug: a rival landing a player made room
  by cutting his lowest season value, which could be his only tight end --
  an empty slot, so a rival landing a breakout read as a gain for you. He
  now cuts a bench body (not in his best lineup), or failing that his
  weakest at the new man's position.
* **ESPN's playoff-game tiebreak** is read from the league
  (playoffMatchupTieRule): season points where it says so, else the higher
  seed. Standings tiebreaks and playoff-game tiebreaks are separate rules.
* **Deterministic tests**: a fixed bracket against a reseeded one on
  hand-set scores, tied playoff games both ways, a two-week round, exactly
  one champion and a full field every season, title odds summing to 100%,
  and a move that changes nothing moving the title odds by exactly zero.

Still to do, in order: link teammates' and opponents' outcomes in the
season simulation (shared game effects, a QB's absence for his receivers);
late scratches and in-game injuries that bench depth cannot always cover,
and shared ownership of the wire; then grade weekly P(win) and title odds
on replayed leagues.

### ESPN: division winners get the byes

In the ESPN league each division's winner is seeded first (1 and 2 by
record, then points) and takes a first-round bye; the other four spots go
by record, divisions aside. The simulator seeded everyone by record. Now,
where the profile says so (``league.division_byes``, ESPN only) and the
sync has each team's division (ESPN's divisionId), each simulated season
seeds the division winners first. Yahoo is unchanged. On this week's
snapshot it moves little -- the two favourites are in different divisions
-- but it is the league's rule, and a weak division's winner gets the bye.

### Head to head, the opponent's bench, and the latest game in the flex

The Lineup tab and the live card now pair your starters with your
opponent's slot by slot (best against best within a slot, as FantasyPros'
matchup page does), with a check by the higher projection -- live, by
whoever is on track to finish higher: his points plus the projection's
share of the time left.

The opponent's bench is now in the simulation where a manager would use it:
a starter already out or on bye in his set lineup is taken to be replaced
by his best healthy bench player whose game has not started (nearly every
manager makes that fix; the page lists it), and a questionable starter who
sits in a draw is replaced from his bench by the same rule as yours (his
inactives, a bench player still to play). Small projection edges are not
assumed chased: there is no record of how often managers reshuffle. P(win)
had been counting an opponent's ruled-out starter as a zero.

Within the lineup chosen, each flex slot holds the latest kickoff among the
starters at its occupant's position (games not yet started only): if
someone is ruled out late, the flex can still take a player from any later
game, a dedicated slot only its own position. Same starters, same odds; the
page says which two to swap.

### A teammate's "ruled out" is not his

The breaking-news step sets a player out when this week's RotoWire headline
starts with his name and says he is ruled out. "Marks is lined up to start
... with David Montgomery (groin) ruled out" set Woody Marks out -- the
Yahoo opponent's starting back, zeroed, and the matchup read 80% instead of
about 68% -- and "Wilson will be the lead back ... after Zach Charbonnet
(knee) was ruled out" did the same to Emanuel Wilson. An out tag that
follows another player's "Name (injury)" is now that player's (the rule the
timeline reader already used), and "lined up / set / in line to start"
reads as a bigger role.

### "Is back" only when he plays this week

Darius Cooper's card said "DeVonta Smith is back" with Smith ruled out. The
teammate-return correction reads an out tag as 0% to play this week and
70% of the rest of the season, so it rightly left Cooper's week alone and
trimmed only his season value, but the card said "back" either way. Now,
under 50% to play this week, it reads "out this week but expected back
later ... this week unchanged". And where the news reports a timeline
(reported_share), that, not the flat 70% (or 0% for IR), is the share of
the season the absent player is taken to play, for both the next man up and
the teammate-return correction: a season-ending injury hands his backup the
whole season, a 2-week one most of nothing. The flat shares were judgment
too; no history of news exists to grade either against.

### Who actually gets picked up

The chance another manager takes a player this week was a guess: each
active rival claims with chance 0.5 if he would start for him. Over 13
rivals that read 98-99% for Kendre Miller and Darren Waller, who sat on the
Yahoo wire for days. Measured on the stored weekly snapshots (3,051 unowned
player-weeks: was he on a rival's roster the next week?), "would start for
rivals" says nothing (ESPN, would start for 3-5 rivals: 1.6% picked up);
platform-wide % rostered does. Fitted per league (scripts/fit_claim_odds.py,
claim_odds.json): ESPN picks up 2.2% of its unowned players a week, from
about 1% under 10% rostered to a third above 60% (log loss 0.087 against a
flat 0.106); Yahoo 10.1%, barely moved by % rostered (0.322 against 0.328).
Miller (45% rostered) now reads about 22% on Yahoo. The ones ahead of you in
the order are taken to get him in proportion to their number. Refit as the
snapshots accumulate. The separate assumption of how many managers chase a
real breakout (CLAIM_INTEREST) is unchanged: that is a different event,
and no record of it exists to fit.

### Free agents are added, not claimed

Every unowned player was priced as a waiver claim: "98% chance another
manager claims him", a claim order, waiver priority spent. Most of them are
free agents, added at once with no claim and no priority spent; only players
recently dropped (or, in some leagues, everyone until waivers clear) are on
waivers. Both platforms list the two together, so the sync now reads which
is which: ESPN by asking for the players on waivers on their own (its
free-agent call keeps no status; the bare filter was refused, so it is
built as espn-api builds its own), Yahoo from its waivers-only player list
(status=W; the main list has no owner column, as the first run showed). A free agent has no claim odds, costs no priority, and
goes first in a plan ("add now"); unknown status keeps the old behaviour.
The chance a rival adds him later, if he breaks out, is unchanged.

### The best of many is the luckiest

Waivers price twenty-odd free agents (each with several drops) and trades
dozens of deals on one simulation of the season, then show the best. The
best of many noisy estimates is the luckiest: Malik Willis showed +1.2 title
points on the Yahoo page, a third quarterback behind Stafford and Brissett.

Measured on the Yahoo league, 12 seeds x 10 moves: each run's own error bar
is about right (spread between runs 1.14x the stated standard error), but
among the nine moves with no real edge, the one each run ranked first read
+0.55 on its own run and +0.09 across the other eleven. The fix is the
standard one: the shortlist (the moves shown and three more; the trades on
any board and a few more) is priced again on a second, independent
simulation (seed + 7919), and the numbers, the claim/lean verdict and the
order come from that. A move or trade that falls short there is not shown.
The card says so, with what the first pass read. Cost: about 40 seconds per
league per full build. On the same snapshot Willis reads "wait" either way;
Pierre Strong Jr. (the one clear edge) stays a claim.

Waiver plans were at first left as they were (they must beat the best
single move, itself the luckiest of its pool), but a plan of three adds
carried Malik Willis as a third quarterback on Yahoo: the best of many
plans on one set of seasons is as lucky as the best single move. Plans
shown are now priced again on the same independent simulation, against the
confirmed single moves, and kept only if they still beat them there.

### The market's view, refit at week 7

The perception weights (how managers value a player) were fitted at week 3,
when this season was 13% of the blend. Refit on Yahoo's % rostered at week 7
(338 players): platform 0.41 -> 0.11, reputation 0.46 -> 0.43, this season
0.13 -> 0.46 (90% interval 0.29-0.67); out-of-sample R^2 0.824 against our
projection alone at 0.814. A breakout is now read as managers read it:
Kenneth Walker III (25.2 a game this season, 13.5 his old reputation) 17.3 ->
19.5 in the market's eyes, Puka Nacua 23.6 -> 23.3.

The chance a manager accepts is still an assumed curve (no record of offers
and answers exists to fit it); it ranks offers, and the percentage is not a
measured rate.

### Back from a season-start reserve list

The teammate-return correction (a back's work while the lead was out is
read at what he keeps once the lead is back) only counted a teammate who had
played for the team this season. That guard was for players carried on a
roster without a snap (Salvon Ahmed), but it also skipped anyone back from a
season-start IR: Zach Charbonnet, on Seattle's IR weeks 1-6 and questionable
after a full practice in week 7, did not count, so Emanuel Wilson's 14-21
carries a game were priced as his to keep (10.3 a game for the season) and
he was recommended as a pickup. Now a teammate who has not played this season
counts when his team carried him on a reserve list this season (weekly
rosters, weeks before this one only).

Walk-forward 2023-2025 at the shares already fitted (scripts/
fit_teammate_back_reserve.py), on the player-weeks it moves: RB RMSE 6.75 ->
6.67 (27 player-weeks, better in 2024 and 2025, worse in 2023), TE 6.25 ->
6.20 (10, better in 1 of 2), WR 4.94 -> 4.95 (worse overall, left out).
Small samples, but the rule held for backs and tight ends; it is on for
those (``teammate_back.reserve_return``). Wilson: 10.3 -> 8.5 a game for the
season, 9.7 -> 8.8 this week; George Holani 5.4 -> 2.5.

### The league's most valuable players

A Players tab ranks every player the season simulation carries (all rosters
and the free agents worth pricing) on value over replacement: the points he
is simulated to score above a waiver pickup at his position, summed over the
weeks left (this week through 17). Replacement is the second-best free
agent's season value a game (the best for D/ST and K), as waivers and trades
already use. A week he does not play counts nothing, since you would start the
pickup either way: byes, injuries, reported timelines and the next man up all
come from the same simulated seasons as the title odds, so Adams out 6-10
weeks ranks on the few weeks he has left. Raw points were the alternative and
were rejected: they rank every quarterback first and make a kicker look like
a receiver. Filters by position and FLEX (RB/WR/TE); sortable by season
value, this week, games, range and the market's view. No fitting, so nothing
to validate: it reads numbers already graded elsewhere.

Its first day showed Jared Goff above Josh Allen, and that exposed a bug in
the season simulation: a player on bye this week has a 0% chance to play
this week, and the simulator read that as an injury, drawing several more
missed games after the bye. Allen played 6.1 of his 10 games left instead of
about 9. Every player on bye was undervalued in the title odds, trades and
waivers from week 5 (the first byes) until the fix. The replays the
simulator was fitted on never mark a bye this way, so no fitted setting
changed; the live pages were wrong.

### Reported injury timelines

The recommendation to trade for Davante Adams exposed a gap: he was out with a
reported 6-10 weeks, tagged plain OUT (his team had stashed him in an IR slot,
but the platform tag is not an IR status), and the season simulator treated a
plain OUT as an ordinary absence: back in about two games (45% one game, 19%
two). Nothing read the news for how long. The status tag was all it knew.
Anyone with a reported multi-week injury and no IR tag had the same error,
and the rest-of-season value, title odds and trade pricing built on it.

`data.news.timelines` now reads the time out of the news about every player
who is out (or whom the news flags with an injury) and ESPN's feed carries a
recent RotoWire or ESPN item for: "expected to miss 6-10 weeks", "out four to
six weeks", "about a month", "a couple of weeks", "season-ending", "out for the
season", a torn ACL or Achilles. Past counts ("has missed the last three
weeks"), "Week 7" and a number with nothing about missing time are not read.
A report counts down from the day it was written, rounded to whole weeks, and
a newer item that says he practiced fully or was cleared cancels it. It sets:

- `reported_back`: the earliest and latest NFL week he is back (99 for a
  season-ending injury). The simulator draws his return week evenly from the
  range, in every simulated season, byes not counted as games, instead of the
  generic draw or the reserve-list table. A confirmed return
  (`roster.known_returns`) still wins.
- `reported_share`: the share of the rest of the season he plays on
  average, which scales his value in the quick screens that rank trades and
  claims before the simulation prices them.
- a note on his card, and a row in `results/<profile>/timeline_log.parquet`
  (player, report time, the range, when he was logged), so each report can
  be graded against the week he actually came back.

The first live run found real problems, all fixed before relying on it. It
read an injured-reserve stint's floor ("required to miss *at least four
games*") as a four-game timeline, "the Packers' *Week 7 game*" as seven
games, a signing story's mention of a *past* torn Achilles as a
season-ending injury, an ESPN article about forty players as news about each
of them, and a team that "*fears* a season-ending injury" before an MRI as
a confirmed one. Each is now not a timeline: a floor (at least, minimum,
requisite), a hedge (fear, hope, possible, could, may, if, without a
timeline), a week label, a past count. ESPN's articles are read only for a
sentence that names the player, from the last seven days. The log keeps the
sentence it read from, so a wrong one can be found. Hurts, whom the first run
also marked out for the season, was right (blood clots, "miss the rest of the
season"). Adams's 6-10 weeks is in an ESPN article, not a blurb, which is why
the first version missed him; the RotoWire blurb said only that he
ruptured a hamstring and would have a procedure.

On the Adams case: the generic draw had him back in week 8 in 48% of
simulated seasons and playing 79% of the time by week 12. With the report he
plays 0% until week 13, 20% that week, and 92% by week 17.

Not validated held out: there is no history of past news to test on. Reports
are used as given, evenly across their range; the log exists to find out
whether to shade them (teams return players early and late). Until then a
reported range is the best information there is, and the generic draw was
known to be wrong for it.

The second live run still read 13 of 26 wrong, every one a number or phrase
that was not about his time away: stat lines ("over six games", "sat out a
combined 19 games in 2023", "three Week 6 practices"), past counts ("the
Chargers' prior two games"), a list article whose "out for the season"
belonged to the item before his, and a blurb about him that gave another
player's injury ("after Jayden Reed (neck) will undergo season-ending
surgery"). Now a count needs words for time away right before it ("will
miss", "out", "ruled out for the next", "sidelined for") or after it ("a
six-week recovery"); a list in an article is read item by item (split at
semicolons); a time that follows another player's "Name (injury)" is his,
not ours; a time given before his name in a sentence that names him is
someone else's (Ekeler got Jonathon Brooks' six weeks); and "6-to-8 weeks"
reads as a range. Every sentence from those runs
is a test case.

### Bye weeks thin the wire

The season simulation filled any hole from the wire at one fixed
replacement level for every week: the second-best free agent today. Two
things it missed. A free agent on bye that week fills nothing. And when
several teams need the same fill-in, they cannot all get the second-best
one.

`SeasonModel` now builds the wire week by week (`_wire_by_week`). For each
starting slot and future week it lists the free agents off bye that week,
best first, starting where `replacement_levels` starts: each position's
second best (the best for D/ST and K), merged at FLEX. With no byes and no
competition it reproduces the old level exactly. With the switch off it
reproduces the old numbers to the bit (checked on the live ESPN league).

The competition step works in two passes. First, every team's holes are
counted per simulated week on today's rosters. A hole is a slot whose
best rostered option falls below the wire. Then each lineup is scored
against what the others leave (`_wire_level`). A team's fill comes from
as far down the list as the rival claimants ahead of it reach: the other
teams' holes at that slot that week, times the share of them ahead in
waiver order. Today's order is used for the next two weeks
(`PRIORITY_WEEKS`), because the order turns over as claims are made.
After that every team sits in the middle.

Claims compete at QB, RB, WR, TE and FLEX only (`roster.wire_compete`).
Competing at D/ST and K as well cost a team that streams them every week
4 points of playoff odds (66.1% -> 62.1%, ESPN). That number is not
believable. The list ranks streamers by season value, but a real stream
follows the week's matchups, so the 4th-best option in a given week is
much closer to the best than the season list suggests. D/ST and K
therefore get byes only, until there is a matchup-aware version.

What it moved (4,000 simulated seasons, today's rosters):

- ESPN: at most 0.7 points of playoff odds. Yours went 66.1% -> 65.7%
  (title 12.0% -> 11.7%). Almost all of that is your week-11 receiver byes.
- Yahoo: concentrated where byes stack. Near Ja'marr 67.8% -> 64.9%, CMoney
  +1.7, Macky +2.0. Yours went 80.4% -> 81.3%, because rivals' holes now
  cost them more.

There is no held-out test. Past weekly free-agent pools are not kept, so
this is a modelling correction checked for sense, not a fitted gain.
`roster.wire_thinning: false` turns it off.

### Late swaps from the wire, cover pickups and the night-game refresh

A questionable starter in the last game of your week, such as Mike Evans on
Monday night, had no swap at all. By his inactives every bench player's game
is over, so none of them can come in. On ESPN they cannot be dropped either
once their games have begun. The only replacement then is a free agent
playing that night, and only if the roster has room to add him.

- **Free agents count as late swaps** (`lineup.Wire`, `swap_plan`). The
  matchup report keeps the best few free agents per position
  (`matchup.late_wire`) and the room the roster will have when the
  inactives come out: empty bench spots, and empty IR slots (a starter
  ruled out can move into one; ESPN lets an OUT player sit there). A
  free agent covers a starter only if his game starts no earlier than 90
  minutes before the starter's, he is eligible for the slot, and there is
  room. Each spot is used once. A bench player is preferred unless the
  free agent projects higher. A drop is never counted on: by then the
  bench is locked, and the drop is the manager's call anyway. Config
  `roster.late_wire` switches it off.
- **The start/sit choice sees the real fallback.** With a Monday free agent
  available, a questionable Monday starter is worth more than a sure
  Sunday player of the same expected points. The optimiser now starts him
  where that holds; before, he only counted as a coin flip against zero.
- **Cover pickups are priced** (`pickup_options`). A free agent no longer
  has to start to help: he can be held on the bench as cover for a
  questionable starter in a game that kicks off before his. He is priced
  the same way, as P(win) against the opponent on shared draws, with late
  swaps counted on both sides, so his worth is what he adds over the
  fallback you already had. The page says "hold him on the bench to
  replace X if he is ruled out".
- **The Lineup tab shows "If a questionable starter is ruled out".** For
  each one: when his inactives come out (ET), and his replacements, best
  first, with what each takes (from your bench, your open roster spot, or
  moving him to IR and then adding a free agent). It also marks which one
  the win odds count on, and warns that the free-agent pool cannot tell a
  free agent from a player on waivers.
- **The night games get a refresh after their inactives.** It runs at 6:55
  PM ET on Thursday, Sunday and Monday. The cron is in UTC, so it has two
  entries (22:55 and 23:55), one for each side of the clock change. Before
  this, the 22:41 UTC run came just before the inactives and the next one
  after kickoff.

### Quarterback bias: not systematic, no correction

The weekly replays showed quarterbacks projected 0.5 to 1.2 points low in
some seasons, which looked like a standing under-projection.
`scripts/check_qb_bias.py` replays the production projection at weeks 5-13
(every other week) of 2022-2025 and 3-6 of 2026, with the quarterback
comparisons on and off. Mean error (projection minus actual) with the
comparisons on / off:

| Season | On | Off |
|---|---|---|
| 2022 | +0.59 | +0.21 |
| 2023 | -0.07 | -0.08 |
| 2024 | -0.78 | -0.95 |
| 2025 | +0.10 | +0.19 |
| 2026 (weeks 3-6) | -1.18 | -0.85 |

Over 2022-2025 it averages about zero (-0.04 on). It is a scoring-environment
swing from season to season (quarterbacks averaged 15.2 in 2024 and 16.2 so
far in 2026, against 14.4-14.9 projected), not a model flaw. Within a season,
shifting each week's projections by the shrunk mean error of the earlier
checkpoints (prior strength 40, 80, 160 games; shift 50% or 100%) made the
miss worse in every variant (6.002 -> 6.007 at best) and better in at most
two of five seasons. The error is not persistent enough week to week to
learn from. No correction was added.

The comparison blend moved 2026 the wrong way (-0.85 to -1.18): it leans on
past seasons, and this season's quarterbacks are scoring above them. Over
2022-2025 it still helped (the earlier test), and it is 20% of the way off
the model's own number for quarterbacks at most, so it stays.

### First game back from an absence: a discount, 80% and 69%

Players coming off an absence often play limited snaps in their first game.
`scripts/fit_first_game_back.py` replays the production weekly projection
for every week 3-15 of 2023-2025 and splits the players who played by how
many of their team's games in a row they missed before it (only those who
had played earlier that season, so a rookie or a new signing is not a
return). Judged against the projection's if-he-plays number, because the
injury-tag discount hides the comparison among players who did play.

| Games missed | n | Projected (if plays) | Scored | Scored / projected |
|---|---|---|---|---|
| 0 | 8,510 | 9.59 | 10.04 | 1.05 |
| 1 | 487 | 6.29 | 5.06 | 0.80 |
| 2-3 | 252 | 7.17 | 4.85 | 0.70 |
| 4+ | 27 | 9.45 | 7.57 | 0.80 |

Over-projected in every one of the three seasons for the 1 and 2-3 groups,
at every position (QB +4.5 points, WR +2.0, TE +1.7, RB +1.3 for 2+
missed). With a multiplier per group (1 missed; 2 or more) fitted on two
seasons and scored on the third, the miss fell 5.039 -> 5.003 overall, better
in 3 of 3 seasons, and 4.45 -> 4.01 for the 766 players back, bias +1.61 ->
-0.02. Fitted on all three seasons: 0.80 for one missed game, 0.69 for two or
more. Applied to the model's weekly number before the platform, betting,
FantasyPros and Sleeper blends, for players who have played this season; a
card says so ("first game back after missing his team's last N").

Replayed through the production code on weeks 4-14: 2025 5.164 -> 5.120 on the
if-he-plays basis and 2024 flat (4.934 -> 4.936): the effect was weakest that
year (bias +0.5 to +1.0 against +1.5 to +3.5). The platform and betting blends
dilute the discount on the published number, since the platforms do not apply
it. `roster.first_game_back` in config.yaml; the season value is untouched.

### D/ST and K ranges in the stream picks

The ranking cards already show floor-ceiling and P(top-12) for each unit. The
D/ST & K tab, where free-agent units are swapped into your lineup and scored on
this week's win odds, now shows the same 15th-85th percentile range (with its
bar) from the simulated draws, so a pick can be read as a floor against a
ceiling as well as a win probability.

### Yahoo bye weeks read "% rostered" as the projection

On 2026-10-13 the Yahoo title odds collapsed: one team 67%, two others 16%
each, and every other playoff team under 1% (Drakes on a Plane: 4-1, 66%
playoffs, 0.3% title). Those three teams were simulated at 155-170 points a
week and 180-200 in the playoffs, against 110-125 for everyone else.

The cause was in the Yahoo page reader. On a player's bye, the row has one
"Bye" cell spanning the game and points columns, so the cells are fewer
than the headers. Looking a column up by position then landed the
projection on "% Rostered": Justin Jefferson projected 100, the Vikings
D/ST 95, Evan McPherson 73. For skill players on bye this did no harm, since
their week is zeroed anyway. But a D/ST or kicker on bye is missing from this
week's own rankings, so its season value fell back to the platform number.
That handed those three rosters a 70-95-point unit for every remaining week,
playoffs included. It had been there every week; week 6 was the first with
rostered D/ST and K on bye (Minnesota and Cincinnati).

Fixed three ways:

- **The reader.** `column_cells` expands spanned cells so every column
  lines up, and a bye row gets no projection, in both the roster and
  free-agent readers.
- **The projection.** It ignores a platform projection for a player on bye,
  or one above what the position can plausibly score (`PLATFORM_MAX`).
- **Next week's ranking.** A D/ST or kicker on bye takes its season value
  from our own ranking for next week, not from a default.

With the week-6 snapshot the Yahoo odds return to normal: the best team is
about 21%, and Drakes on a Plane is about 15% title and 81% playoffs.

### An empty D/ST or K slot still gets stream options

The "Best D/ST and K for this matchup" table priced each free-agent unit
against the one in your recommended lineup. With no D/ST rostered (ESPN,
week 6, after the Jets were dropped), there was no unit to price against,
and the D/ST table vanished. That is exactly when it matters most, because
the slot scores zero. Now an empty slot is shown as "yours" at zero, every
free-agent unit is priced against it, and the hub says "your defence slot is
empty". The kicker table, sorted by this week's win odds rather than by
projection, is otherwise consistent with the full rankings. The order
differs where a unit's link to either lineup moves the odds. A platform can
list a different kicker for a team than nflverse's starter (ESPN shows Blake
Grupe for LA, our rankings Harrison Mevis); the row carries the team's
kicker projection either way.

### Try a pickup: any free agent against every sensible drop

The Waivers tab gains a "Try a pickup" section. Pick a free agent, and each
sensible drop is shown with its change in title odds and in this week's win
odds. A static page cannot run the season simulation per click, so every pair
is priced during the refresh (`roster/add_drop.py`):

- **Which players.** The top 120 skill-position free agents and the top 6
  defences and kickers by season value. The top 40 skill players and every
  unit are priced against the 6 drops cheapest to your title (always
  including the cheapest at his position), the next 80 against the 3
  cheapest. Every other free agent is listed unpriced, with the reason
  (below those priced at his position, out long term, or not on an NFL
  roster). Players whose
  game has started, and players in IR slots, are not drop options.
- **Title odds.** The add and the drop on the full season simulation
  (`TitleEngine.value_now`), with the simulation's own noise. A change
  inside it is marked "toss-up".
- **This week's win odds.** Your best lineup rebuilt with him in and the
  drop gone. It is chosen on one sample and scored on a fresh one, against
  your opponent's lineup, on draws shared by every pair.

You find a player by **searching** (name, team or position, accents and
punctuation ignored), not from a menu: the first version's menu of 30
rarely held the player you were looking for. Pricing about 130 players
costs about a minute per league per refresh (about 0.1 s per add/drop
pair); the data is about 150 KB.
It does not account for waiver priority or for the chance another team
claims him first; the waiver cards above still do.

### Any team's best lineup

The Lineup tab gains "Any team's best lineup". Pick a team (yours is the
default) and see the lineup that maximises its P(win) this week against its
opponent, two ways:

- **Current:** against the lineup the opponent has set (their best projected
  lineup if none is set yet).
- **Ideal:** against the opponent's best projected lineup, respecting games
  already started (`optimise(..., opponent_mode="ideal")`).

Each view gives P(win), the odds with the lineup as set, both projected
totals, the changes from the set lineup, and the lineup slot by slot. Opponents
come from the league schedule, so every team this week is covered. Your team
uses the full simulation; the others use 4,000 draws, so their odds are good
to about a point. It all runs in the refresh (a few seconds per league).

### Win/win trades, as the other manager sees them

The Trades tab gains a "Win/win" view. A trade is win/win when both of these
hold:

- **Your side:** it clearly raises your title odds. The gain must clear the
  simulation's noise, the same bar as the other lists.
- **His side:** he sees his roster gain at least 0.3 points a game
  (`SEEN_WIN`), judged the way managers value players (`perception`: the
  platform's projection, a player's name and last season, this season so
  far).

He cannot see title odds, so his side is judged on the market view, not
on ours. The finder now also prices the trades he sees as best, best for
you first, so the list is not limited to deals that made the other views.
Each win/win card also says what our projections think of his side. In the
week-6 ESPN run, all five win/win trades raised your title odds by 1.1-3.9
points while lowering his by 0.3-2.6 on our numbers. He gains on how the
market rates players, not on what we project, which is exactly why he would
say yes. The hub's "win-win" tag now means the same thing; it used to mean
his title odds rose on our model. With a fifth tab, the trade tab labels
wrap onto a second row on a phone.

#### Win/win back to both teams' title odds

The perception version above looked little different from the other lists:
a deal he sees as a gain is mostly a deal he is likely to accept, which "Most
likely yes" already shows. So win/win is back to its first meaning: **both
teams' title odds rise on our season simulation**, yours by more than the
noise. To find them, the finder now also prices the deals that raise his
roster value on our projections (best for you first), not only those that
made the other lists. The chance he says yes is still judged on how he sees
it, and each card still shows it.

### Confirmed returns: Josh Jacobs off the exempt list

Josh Jacobs (ESPN roster) had missed GB's first five games on the
commissioner's exempt list, tagged day-to-day. The simulator read that as an
injury absence five games old: the measured absence lengths, conditioned on
lasting more than five games, kept him out for most of the season, and
`season_loss` (low share of games played, none this season) gave a 54% chance
that any later absence would end his season. The news (removed from the list
Monday, eligible for week 7) settles both.

`roster.known_returns` (config) takes name -> the week he is back. While that
week is still to come, the simulator sits him for exactly the weeks before it
(byes not counted), the season-loss read is replaced by the base share (a
suspension ending says nothing about a lost job or a fragile body), and his
card says so. Everything else is unchanged: his week-6 zero, his season value
(11.5 a game, with MarShawn Lloyd back), and the first-game-back discount in
week 7 (measured on all returners, 2023-2025; suspension returns were not
separated). On the week-6 ESPN snapshot this moves your title odds 11.4% ->
12.0% and playoff odds 63.6% -> 66.1%. An entry is ignored once its week
arrives, so it can be left in place.

### Kicker props and the opposing QB's interception line: logged, graded first

The kicker and D/ST models already rest on Vegas through the game lines
(team and opponent implied totals) and beat a ranking by those alone. Two
player-prop lines add something the game line does not know:

- **A kicker's kicking points** (`player_kicking_points`: field goals x 3
  plus extra points): drives that stall into field goals, his range, the
  weather. Bought with the other props from this week on, one more credit
  per game (8 markets, not 7; the monthly pacing buys a game or so fewer on
  a Sunday). The line is converted to a mean on a normal with sd 3.5, flat
  across levels (kicker games 2019-2024: 3.4-3.8 at every level). It is not
  shown as Vegas points: the leagues score field goals by distance, so
  kicking points are not fantasy points.
- **The opposing quarterback's interceptions** (`player_pass_interceptions`,
  already bought for the skill-player blend): the starter's posted line (a
  line filled in from his recent games does not count).

There is no free history of props, so neither can be backtested, and the
skill log only started keeping each quarterback's lines in week 6. So both
are logged each week beside our projection for the unit
(`results/<profile>/unit_log.parquet`, `roster/unit_props.py`), replaced
until his game starts, and shown on the unit's card, without moving its
projection. `scripts/grade_unit_props.py` grades them against what the
units scored, leaving one week out:

- **kickers:** `(1 - w) * ours + w * c * line`, with `c` (kicking points to
  fantasy points) and `w` fitted on the other weeks;
- **defences:** `ours + b * (his line - that week's average)`, with `b`
  fitted on the other weeks.

Once there are 60 graded rows over 3 weeks or more, each is kept only if
it is better overall and worse in at most one week in four, the usual rule.
About 25-30 of each are priced a week, so the first verdict is about three
weeks out.

#### Free agents: browse by position, and adds with no drop

"Try a pickup" became "Free agents": every free agent the page knows, with
position filters (All, QB, RB, WR, TE, D/ST, K), a name/team search, and
columns for season value a game and this week's projection (tap either to
sort, 30 rows at a time). Tapping a player opens what adding him does: each
sensible drop with its change in title odds and this week's win odds, as
before. When your roster has an open spot (fewer players outside IR than
starting slots plus bench), the first line is adding him with nobody
dropped, priced on the same simulations (`TitleEngine._won` on the roster
plus him; this week's best lineup rebuilt with him in). Players beyond the
~130 priced are listed and say why they are not priced.

### Any team's view: one "Viewing as" picker for every tab

Each league's panel now opens with "Viewing as", defaulting to your team.
Picking another team swaps the team tabs (Hub, Lineup, Roster, Waivers,
Trades, Season, the summary tiles and the matchup part of D/ST & K) for that
team's, worked out as if it were yours: its lineup against its opponent this
week, its pickups and drops, its title odds and moves, its trades. The
league-wide parts (the D/ST and K rankings, the Model tab) do not change.

- **How:** the snapshot is copied with that team marked as yours and its
  opponent from the schedule (`publish.view_as`), and the same code builds
  its tabs (`publish._team_panel`). Your team's view alone writes the logs
  (season odds, scorecard) and carries the sections only you use (every
  team's lineup, the trade evaluator, waiver plans).
- **Lighter for the others** (`publish.LIGHT`): 5,000 lineup draws instead of
  20,000, 1,500 season simulations instead of 6,000, and 40 skill free agents
  plus 3 defences and kickers, priced against 3 drops each. Their odds are
  good to a point or two, and the page says so. **Let Kevin Cook** (config
  `roster.views.full`) gets the full settings.
- **Page weight:** each other team's tabs are written to
  `views/<league>/<team id>.json` and loaded only when picked, so the page
  itself is no heavier. The weekly archive copy has no picker (its views
  would be overwritten by later weeks).
- **Time:** views stop being started past `roster.views.budget_minutes` (20)
  per league; a team left out is listed as not built this refresh.

#### Trimming the refresh: faster scoring, one simulation, game day

The first refresh with every team's view took 16 minutes (ESPN: your panel
2 min, Let Kevin Cook 2 min, eight light views 25 s each; Yahoo: 1.5 min and
thirteen light views). Profiled, 105 of a full panel's 186 seconds went to
one function: scoring a roster's best lineup in every simulated week
(`SeasonModel.team_scores`), called by the title moves, the free-agent
table and the trades.

- **Faster lineup scoring.** Each slot took its best player by building
  three full-size arrays (every simulation x week x player). It now marks a
  player used in place and takes each slot's best among only the players
  eligible for it. Bit-identical on every roster tried in both leagues,
  about 1.6x faster.
- **Each roster priced once.** A roster's title odds are cached in the
  engine (the free-agent table and the title moves price many of the same
  add/drop pairs).
- **One simulation per league for the odds.** Every team's title and
  playoff odds in its view are read off your season simulation, so all the
  views agree with yours exactly; the light views also share one lighter
  simulation to price their moves on, instead of building one each.
- **Game day** (`publish.is_game_day`: Sunday 12:30 to Monday 4:00 US
  Eastern), when the page refreshes about every hour: other teams rebuild
  only their lineup, this week's win odds and the summary, keeping the rest
  from the last full build; your trade search and free-agent pricing are
  kept from the last full build too (`views/<league>/_me.json`), and those
  sections say when they were priced. Your lineup, win odds, late swaps and
  title odds still update every run.

Light views no longer search trades at all: the search was about 70% of
each one's time, and only your trades and the full views' (Let Kevin Cook)
are wanted. Your own trade search never used the other teams' views.

### Games on the field with no stat line

nflverse's weekly player stats have no row for a skill player who played
offensive snaps and carried, caught and scored nothing. Every trailing
average in the projection (volume, efficiency, the last-17-games windows)
skipped those games, so backups and rotational players ran high: in weeks 3-5
of 2026 players projected under 3 points by the model alone were projected
2.65 and scored 1.79 (the published blend, which also uses the platform,
Vegas, FantasyPros and Sleeper, was at 1.77). The same gap made the
touchdown model overrate backup receivers until it was trained on every game
a player was on the field.

`roster/idle.py` adds a zero-point row for every game a QB/RB/WR/TE had an
offensive snap and no stat line (matched by name and position from the snap
counts), at the top of `project_snapshot`, so everything downstream sees
them. `scripts/check_active_zero.py` replays the production projection on the
games before weeks 4, 6, 8, 10, 12 and 14 of 2023-2025, the switch off and on
(`roster.idle_games`), graded on every snap-active player, a zero counting as
a zero (5,859 player-weeks):

| | MAE | Bias | Rank corr |
|---|---|---|---|
| Before | 4.091 | -0.15 | 0.717 |
| After | 4.008 | -0.33 | 0.722 |

Better in all three seasons (3.981 -> 3.893, 4.095 -> 4.014, 4.204 -> 4.123)
and at every position (tight ends most, 2.985 -> 2.814). Players projected
under 3 went from 1.93 to 1.53 against 1.61 scored; those between 3 and 6
from 4.32 to 3.90 against 3.83. The mid and high groups are unchanged. It
moves live values modestly: fringe players' season values fall 0.2-0.6 a
game (Tyler Higbee 9.4 -> 8.8), starters not at all.

A variant that kept the position averages (the shrinkage target) to real
stat lines only was no better (4.0245). **Known limit:** a game he left
injured after a few snaps also counts as a zero game (Rashee Rice, 6 snaps in
week 4, 14.6 -> 12.2); injury exits are a small share of the games and the
net is positive, but the weeks after a long absence read low until he is back
on the field.

## Lineup tab: against the opponent's optimal lineup

The Lineup tab has an **Opponent: As set / Optimal** toggle. "Optimal" faces
the opponent's best projected lineup among players whose games have not
started (`optimise(..., opponent_mode="ideal")`), and your recommended lineup,
P(win), head to head, bench, fallbacks and lineup lab are all re-optimised
for it during the refresh. A page cannot redo that per click: P(win) is
scored against the opponent's whole correlated distribution, and the best
lineup can change with it (more upside as an underdog), so both versions are
computed in Python and the toggle only switches between them. The toggle
appears only when the optimal lineup differs from the set one; the choice is
remembered per league in the browser. The extra optimisation also feeds your
own "ideal" row in "Any team's best lineup", so nothing is simulated twice.

**Late swaps count in "optimal".** First version picked the opponent's most
projected lineup. On week 8 ESPN that benched Matthew Golden (questionable,
10.0 with the sit folded in) for Jameson Williams (11.3) -- worse than their
set lineup, which starts Golden and swaps Williams in if he sits, so your
P(win) went *up* against the "optimal" one (65% -> 67%). Optimal now ranks
lineups by projected points plus each questionable starter's chance of
sitting times his bench replacement (`lineup.best_expected`, the same swap
the simulation makes); the top 200 by projection are re-ranked. The
"already optimal" note now sits at the top of the Lineup tab, not the bottom.

## Pickups for this matchup: this week's win, the rest, and the net

The single "Season" column is split in three, all in points of P(title):
**Wk** = the P(win) gain times this game's title swing (title odds if you
win it less if you lose it, from the stakes); **Rest** = the whole move's
title odds less that -- the weeks after, his value net of the player you
drop (who may be claimed by a rival); **Net** = the whole move on the season
simulation (add him, drop that player, every week this one included), less
the waiver priority a claim spends (`TitleEngine.priority_cost`, 0 for a
free agent). The verdict -- claim/add, toss-up, pass -- goes on Net against
the same bar as the title moves (0.2 points or twice the noise). Above the
table: which of your starters an available player out-projects this week,
and by whom.

## Season value: the move since last week, beside every player

Each player's season value (`ros_value`, points a game when he plays) is
compared with his value at the end of last week and shown as a badge: green
up, red down, yellow flat, the fill deeper for a bigger move -- on your
roster, the waiver cards and pickup tables, Try a pickup (a sortable
&Delta;wk column), trade cards, and the Players list (&Delta;wk sorts risers
first, a second tap fallers first), so other teams' players show it too.

**Absolute, not relative.** The change is in points a game: a percentage
explodes at the bottom of the pool (0.5 -> 1.5 is +200%) and would paint the
wire with noise, while lineups and titles are won on points a game. Bands:
under 0.3 is flat (about the week-to-week noise of the season value), then
0.3-1, 1-2, over 2. The tooltip gives last week's value and the percentage.

**History.** `results/<league>/value_history.parquet`: one row per player
per week, overwritten through the week, so last week's row is the value at
the last refresh before the week turned. Until it has a week, the projection
log's `ros_value` stands in (most rostered players and the logged free
agents). A model change that moves values across the board should bump
`value_trend.MODEL_EPOCH`; that week's badges then say part of the move is
the model.

## Tap a name: the season's game log

Tapping any player's name, in any table or card on any tab (including the
other teams' views and the tables drawn in the browser), opens a sheet with
his season so far: a bar per week (points, opponent), his season value and its
move since last week, and a week-by-week table of points, offensive snap
share and stat line (carries/yards, receptions of targets, passing line,
field goals), with byes and games he did not play marked.

**How the name is found.** Names are not marked up one by one: on a tap the
script reads the text under the finger (`caretRangeFromPoint`), looks for a
known player name in it (two to four words, suffixes and punctuation ignored,
the team in the same row to tell two of the same name apart) and opens his
log. A tap on a link, button, form control, summary or sort header keeps its
own behaviour; a tap on a name inside a pickup row opens the log instead of
expanding the row (tap the numbers to expand).

**Data.** `roster/game_log.py` reshapes nflverse's weekly stats (and snap
counts) into one compact record per skill player and kicker, 150-200 KB for a
league (about a third of that gzipped), embedded once for both leagues
(`#gamelog-data`). Players are matched by the id projections already found,
else by name and team. Defences have no weekly stat line in nflverse and are
left out.

**Waiver moves: "watch", not "worth adding".** A pickup whose "wait" verdict
came from losing title odds now (adding him costs more than he gives) and
gaining none by waiting for a breakout read "Worth adding, but wait" -- as if
it were a recommendation (Dontayvion Wicks: -0.4 now, +0.0 waiting). It is
now `TitleMove.watch`: labelled "Watch: not worth a move yet", greyed, shown
after the real moves, and with a heading saying no pickup raises your title
odds when nothing else clears. "Worth adding, but wait" stays for a player
whose breakout claim gains title odds even though adding now does not.

## Steadier title odds: the same dice for the same player, and a bigger check

**The problem.** Trades, waiver moves and roster values jumped between
refreshes (Puka Nacua + Josh Jacobs for Jahmyr Gibbs + Michael Wilson read
+2.5, then +1.2, then +3.8), and a move just made was sometimes recommended
undone at the next refresh.

**Measured** (ESPN week 8 snapshot, projected offline, six-season engine
runs; scratch scripts, not committed):

* Same inputs, five seeds: your title odds 10.2-11.1%; the Nacua trade
  +3.1 to +4.6 (sd 0.52, matching its reported paired noise of 0.52); the top
  waiver moves and even the drop changed between runs.
* Same seed, player lists shuffled -- what any pickup or drop anywhere in
  the league did, since each player's draws came from his position in one
  shared stream: the trade went +4.25 / +4.22 / +3.12 and the recommended
  drop switched from Malik Washington to Concepcion. Two refreshes were two
  unrelated simulations.

So refresh-to-refresh swings of about +-0.7 on a trade were pure noise (two
independent +-0.5 numbers), and larger ones partly noise, partly news.

**Changes.**

1. *Common random numbers across refreshes* (`futures._streams`): each
   player's draws come from his own streams, keyed on his id and the purpose
   (level, absences, role, weekly luck, drift, projection noise, takeover),
   and each NFL game's shared draw from a stream keyed on the game and its
   players, members in id order. After: the same shuffles give identical
   title odds, trade value and waiver moves (10.00%, +4.57, same drops, three
   orders). The numbers are not more accurate for it -- each is still one
   simulation with its own error -- but they now move only when an input
   does, which is why the error bar is shown with them. The rival-claim
   draws in the title engine are keyed the same way. Distributions are
   unchanged (the same draws, assigned differently); every futures test
   passes as before, and a new one checks a player's seasons are the same
   whatever else is simulated.
2. *A bigger independent check* (`roster.confirm_sims: 24000`): every number
   shown -- trades, waiver moves, this week's pickups' title odds -- comes
   from the independent check simulation, now 24,000 seasons (the screen
   that picks the candidates stays at 6,000). Four times the seasons halves
   the noise: the Nacua trade +-0.51 -> +-0.26. Locally a full engine at 24k
   took about 5 minutes and 1.8 GB; production runs only the check at that
   size.
3. *Shown honestly*: trade cards and waiver moves carry the 95% noise band
   (+-2 sd), pickups for this matchup say it in the verdict, and a trade
   whose check gain is inside its band is labelled "toss-up" -- it was
   already flagged (`Trade.weak`) but never shown.

No higher bar for reversing a move: the aim is the right move the first
time, and a toss-up says so rather than naming a winner.

## Position limits, and every recommended pickup priced

ESPN caps how many players a roster may hold at a position (this league: 6
backs; IR slots not counted). `espn_api` does not read the cap, so the
waiver engine recommended a seventh back (Sione Vaki) with a receiver as the
drop -- a move ESPN refuses. The sync now reads `rosterSettings.
positionLimits` as ESPN sends them into `rules["position_limits"]`
(`league.espn.position_limits`; 0 there is no limit), and everything that
adds a player keeps to it: when an add would put you over his position's
limit only a player at that position can make room (`_droppable`,
`drop_candidates`: waiver moves, this week's pickups, Try a pickup), an open
roster spot is not offered for him, and trades and multi-move waiver plans
that leave either side over a limit are not priced. Yahoo leagues have no
such limits here.

Try a pickup also prices every player the waiver moves recommend: it took the
top free agents by season value, and Vaki (3.3 a game, recommended for his
upside) fell below the cut and read "not priced".

*Fix, same day:* `positionLimits` is keyed by player position id (1 QB, 2 RB,
3 WR, 4 TE, 5 K, 16 D/ST), not the lineup-slot ids `espn_api` maps (4 WR, 6
TE). Read with the slot ids, the TE limit of 3 came out as "WR 3", every
roster (4-7 receivers) looked over it, and one refresh priced trades and
receiver drops under it. This league's limits are RB 6, TE 3, D/ST 3. Trades
and plans are now blocked only by a limit they break (`breaks_limit`: over it
after, and more there than before), so a roster already over a limit is not
locked out of deals that leave that position alone.

## Late swaps through the flex

A questionable starter's cover had to be eligible for his own slot, so Emeka
Egbuka (WR slot) was offered only receivers -- though a receiver starting at
FLEX could slide into the WR slot and any back, receiver or tight end take
the FLEX. `lineup._reach` now allows that: a flex starter eligible for the
slot, whose own game has not begun by the inactives (one already playing is
locked in place), moves over and the cover takes his flex spot. The late
swap the win odds count on (`swap_plan`) and the "If a questionable starter
is ruled out" list both use it, and the list names the extra step ("move X
to WR and start Y at FLEX").

## Every league on its own scoring sheet (Yahoo quarterbacks were mis-scored)

**The bug.** The config said "both configured leagues are full PPR on the
platform defaults" and gave Yahoo ESPN's offensive sheet: 4 a touchdown pass,
-2 an interception. The Yahoo league pays **6 and -1**. Every Yahoo number
built on nflverse's points -- quarterback projections and season values, the
season simulation, P(win), trades, waivers, the game log -- was on the wrong
sheet for quarterbacks (about 3.5 a game low for a starter; Josh Allen 23.3
-> 27.1 a game, Joe Burrow 21.0 -> 26.6). Backs, receivers and tight ends were
unaffected (the sheets agree on them), as was ESPN. Found when the game log's
quarterback points did not match the Yahoo app.

**The fix.**

* `config.yaml`: the Yahoo profile's `offense_scoring` is the league's own
  (pass_td 6, interception -1), checked against Yahoo's points for every
  2026 game of Allen and Burrow: 14 of 14 exact.
* `scoring.rescore`: nflverse's `fantasy_points_ppr` and ff_opportunity's
  expected points re-scored onto a league's sheet from the stats behind them
  (`STANDARD_OFFENSE` is the sheet nflverse uses). `load_history` returns
  points on the bound league's sheet, so everything downstream follows; the
  comparison pools are cached per sheet (`scoring_tag`).
* FantasyPros and Sleeper weekly projections are re-scored from the
  projected stats they send (`rescore_feed`); a quarterback whose stats
  cannot be read is left out rather than mixed in on the wrong sheet.
* The game log is built per league (the same quarterback's week reads 26.6
  on ESPN, 31.6 on Yahoo) and the sheet opens the log of the league tapped in.
* `roster.scoring_check`: every refresh compares each player's season average
  where the platform reports one (ESPN does; the Yahoo sync does not) with
  ours, and logs a warning when a position is off. ESPN matches.

Checked offline on the Yahoo rosters: quarterbacks' season values +3.5 a game
on average, weekly projections +2.0 (Yahoo's own projection, already on its
sheet, was part of the blend), backs, receivers and tight ends unchanged.

**Closing the gap: Yahoo's own sheet is read and compared every refresh.**
The Yahoo sync now reads the league's scoring modifiers from the settings
payload Yahoo returns (`yahoo.platform_scoring`: `stat_modifiers`, named
through `stat_categories`) into `snapshot.extra["platform_scoring"]`, and
every refresh compares them with `offense_scoring` in config.yaml
(`scoring_check.check_sheet`), warning on any difference -- the check that
would have caught the 4-point touchdown pass in week 1. The parser is
written to the payload `yahoo_fantasy_api` documents and tested on that
shape; Yahoo is not reachable from the development sandbox, so the first
refresh's log is the real test: "scoring sheet matches the platform's (N
stats checked)", or a warning naming the difference / "had no readable
offensive modifiers" if the payload differs from what was expected.

## Kicker and defence scoring checked against both leagues' sheets

Both sheets supplied line by line. **Yahoo** matched config exactly (kickers
3/3/3/4/5 by distance, no missed-FG penalty, PAT 1; D/ST sack 1, INT 2, fumble
recovery 2, TD 6, safety 2, block 2, return TD 6, 4th-down stop 1, extra
point returned 2, points-allowed 10/7/4/1/0/-1/-4). **ESPN** matched but for
one line: a **sack is 2**, not ESPN's default 2.5. Every ESPN defence had come
out above ESPN's own season average (20 of 20, about 0.9 a game); with the
sack at 2 the gap is 0.0-0.6 (median 0.25 -- about one sack recorded
differently over eight games) and 40% exact. Kickers match ESPN's averages
exactly (25 of 25). The stored 2026 ESPN D/ST results (`results/espn/
history.parquet`, 242 rows) were rescored (mean -1.14 a game); features and
the D/ST model rebuild from play-by-play on the sheet each run. A test pins
both leagues' kicker and D/ST sheets to the supplied values.

### Hold a defence or stream it
`scripts/replay_dst_hold_vs_stream.py` replays 2023-2025 from the walk-forward
D/ST projections, on each league's sheet, weeks after a checkpoint (3-10) to
17: keep one unit against starting the best-projected defence on the wire
each week. Points a week, hold minus stream:

| wire | ESPN (10) hold #1 / #3 | Yahoo (14) hold #1 / #3 |
|---|---|---|
| realistic (6 / 8 held, 2 / 3 streamers pick first) | -0.19 / +0.30 | -0.02 / +0.59 |
| you get the best matchup (N-1 held, no other streamers) | -2.34 / -2.13 | +0.05 / +0.15 |

Season to season the gap swings by 1-3 points either way, so the realistic
wire is a tie; streaming wins when you reach the best matchup first, and by
more on ESPN, whose sheet rewards sacks and yards allowed. In 2026 through
week 8, on the real free-agent pools, the user's own streams scored 11.4
(ESPN) and 10.2 (Yahoo) a game in the weeks Jacksonville played, against
Jacksonville's 11.1 and 10.4.

Found along the way: a D/ST's (and kicker's) "season value" is its
`baseline_points` -- this week's Vegas-only projection, not a season level.
Predicting the rest of the season's points a game (weeks 3-10 checkpoints),
the league mean beats it in every season (RMSE 3.12/2.73/3.00 against
3.38/3.28/3.41); season-to-date points shrunk 16 games toward the mean tie
the mean (3.27/2.75/2.82). Not yet changed.

### A season level for defences and kickers
The season value of a D/ST or kicker was `baseline_points`, this week's
Vegas-only projection, so this week's matchup was carried into every later
week of the season simulator (title odds, trades, waiver holds, the value
list): Jacksonville facing Baltimore read 13.3 a game for the season on
ESPN, against a league mean of 8.3. Now (`roster.unit_level`,
`scripts/fit_unit_level.py`): `line * baseline + (1 - line) * shrunk`,
`shrunk` the unit's points so far this season pulled toward the league's
mean unit by `shrink` games. Fitted on two of 2023-2025, scored on the third,
rest-of-season points a game from checkpoints at weeks 3-10:

| | fitted (a, k) per fold | held-out RMSE | current | league mean |
|---|---|---|---|---|
| D/ST | 0.1/24, 0.3/48, 0.2/inf | 3.080, 2.699, 2.882 | 3.307, 3.235, 3.351 | 3.037, 2.708, 2.956 |
| K | 0.7/8, 0.6/16, 0.8/8 | 1.431, 1.795, 1.858 | 1.436, 1.806, 1.900 | 1.569, 2.086, 1.918 |

In use: D/ST 0.2 and 48, K 0.7 and 8 (all three seasons). Defences barely
differ over a season; a kicker's team total is a lasting trait of his
offence. Week 9 of 2026: the spread of D/ST season values falls from 2.5 to
0.6 a game (ESPN), Jacksonville to 9.6; kickers barely move. The weekly
schedule factor (`roster.schedule`) still moves each later week.

### When to buy the props
Would fresher prop prices (a paid plan, more pulls) beat what is bought now?
`scripts/grade_prop_timing.py` rebuilds every pull from the projection log's
git history and scores each player's first and last price before his kickoff.
Week 8 of 2026 (the only week with a full history so far): the last price
was a median 1 hour before kickoff, the first 87 hours; RMSE 6.32 -> 6.29
(ESPN, 267 players; gain +0.03, 90% interval -0.08 to +0.15) and 7.07 ->
7.04 (Yahoo, 234; +0.04). A price three and a half days old is nearly as
good as the closing one for players who play; late inactives are the
injury model's job, not the price's. No change to when or how much is
bought; rerun as weeks accumulate.

### Is there a betting edge?
`scripts/grade_market_edge.py`, weeks 6-8 of 2026: where our model's number
and the market's (prop lines converted to fantasy points) disagree, which
side did the player land on? Against the market's *mean*, "under" wins
59-64% for anyone (fantasy points are skewed), so the test is against its
median, held out by week:

| | all | we disagree by 1+ | by 2+ |
|---|---|---|---|
| ESPN | 55.5% of 849 (+-2.8) | 57.7% of 452 (+-3.9) | 59.6% of 218 (+-5.6) |
| Yahoo | 53.1% of 742 (+-3.0) | 55.7% of 424 (+-4.0) | 54.7% of 181 (+-6.1) |

Above the 52.4% a -110 bet needs, but three weeks, with week 6 near 50%,
and the two leagues share most players. And fantasy points are not a
sportsbook market: a bet is on one stat, and we make no per-stat
projections. Not a betting tool; a lead, rechecked as weeks accumulate.

### Kicker props: never posted
The kicking-points market (`player_kicking_points`) was bought from week 6
to be graded before it could move a kicker's projection. The unit log has no
kicker row in weeks 6-9 in either league, and a refresh logging each feed's
prices (week 9) found none from The Odds API's books (Pinnacle, FanDuel,
Caesars) or SportsGameOdds, while both priced the usual skill markets. The
market is dropped from the purchase (7 markets a game, not 8); the parsing
stays, so a book that starts posting it can be added back in config.

### Projecting each stat
`scripts/fit_stat_projections.py`: the skill projection's core (volume x
efficiency) run on each stat nflverse's `ff_opportunity` gives an expectation
for -- receptions, receiving / rushing / passing yards, touchdowns of each
kind, interceptions, two-pointers -- and summed on each sheet, against the
same core on fantasy points. Walk-forward 2022-2025, same 15,101
player-weeks, priors fitted on three seasons and scored on the fourth:

| RMSE | 2022 | 2023 | 2024 | 2025 | all |
|---|---|---|---|---|---|
| ESPN, points | 7.015 | 6.985 | 7.132 | 7.126 | 7.064 |
| ESPN, per stat | 7.013 | 6.990 | 7.133 | 7.111 | 7.061 |
| Yahoo, points | 7.316 | 7.302 | 7.501 | 7.495 | 7.403 |
| Yahoo, per stat | 7.319 | 7.310 | 7.501 | 7.475 | 7.401 |

A tie: projecting stats costs nothing. Touchdowns, interceptions and
two-pointers want four times production's efficiency prior (mostly luck);
yards and catches the same prior. `roster/stat_projections.py` now splits
every skill player's projection (before the market) into those stats, scaled
together to it, and the projection log keeps the split (`stat_projection`).

The market blend per stat (`scripts/fit_stat_market_blend.py`), weeks 6-8
of 2026 held out one at a time, each stat's weight fitted on the other two,
against today's single weight on fantasy points:

| RMSE | week 6 | week 7 | week 8 | mean |
|---|---|---|---|---|
| ESPN, one weight | 6.282 | 6.611 | 7.373 | 6.755 |
| ESPN, per stat | 6.283 | 6.582 | 7.359 | 6.741 |
| Yahoo, one weight | 6.732 | 7.040 | 7.952 | 7.241 |
| Yahoo, per stat | 6.710 | 6.865 | 7.911 | 7.162 |

It passes the rule (better overall, worse in one week by 0.001), but on
three weeks with weights fitted from two (0.3-1.0 for yards and catches,
0 for touchdowns: the market's anytime-TD odds did not beat our shrunk
touchdown rate). Not switched yet: the logged split lets it be refitted on
every graded week, and it goes in once five or more weeks hold up.

Rerun with week 9 (14 of its 15 games; Monday night not yet in the stats),
each week held out with the weights fitted on the other three:

| RMSE | week 6 | week 7 | week 8 | week 9 | mean |
|---|---|---|---|---|---|
| ESPN, one weight | 6.280 | 6.611 | 7.370 | 6.672 | 6.733 |
| ESPN, per stat | 6.287 | 6.570 | 7.363 | 6.758 | 6.744 |
| Yahoo, one weight | 6.701 | 7.027 | 7.947 | 7.028 | 7.176 |
| Yahoo, per stat | 6.675 | 6.874 | 7.920 | 7.085 | 7.138 |

The first week scored that the original fit never saw went against it in both
leagues. ESPN now fails the rule (worse overall, and in two weeks); Yahoo
still passes (worse in week 9 only). Four weeks, not the five set, so it stays
off in both; rerun after weeks 10 and 11. The yardage and catch weights move
0.25-0.45 from week to week, which is what a split fitted on a few hundred
player-weeks looks like.

### A best-price board
`data/betting.py`, shown on a Betting tab (both leagues): for each player and
stat the books' over/under quotes are scaled to sum to one (taking out each
book's margin), and a book's price is judged against the *other* books'
weighted average (Pinnacle counts double): expected profit per unit staked =
that fair chance x the price's decimal odds - 1. It needs three books on the
same line; one-sided markets (anytime touchdown) cannot be scaled and are
left out. No projection of ours is involved, so it does not wait on the
per-stat market test. Every price flagged at 2%+ is logged once
(`results/bet_log.parquet`, at the first pull that showed it) and graded two
ways: whether it won (nflverse stats, one unit a bet) and closing-line value,
the closing fair chance of its side less the chance its price implied.
Closing-line value needs weeks, not a season, to say whether flags are real.

The board then priced only books on the line most others quoted, which threw
out exactly the case worth finding: one book far off the rest. Now every
quote is priced. The other books' quotes (margin out) are fitted to one curve
of the player's outcomes -- the measured shape for yards, a Poisson for
catches, touchdown passes and interceptions (a smooth curve misprices 0.5
and 1.5) -- so any line gets a chance; books on the same line still give it
directly. Beside it, our own chance from the per-stat projection on the same
shape, and a combined one leaning toward the books per stat (the provisional
weights of the per-stat blend). The board and the record split three ways:
**way off** (10%+ expected on both the books' read and ours), **books' read**
(2%+ against the other books alone) and **our projection only** (the books
agree and we do not: unproven, graded on its own). On the week-9 log before
Sunday's props: nothing way off, 5 prices 2%+ on the books' read, 125 sides
where only our projection disagrees.

### Hedging: sure bets and middles
The Betting tab also lists bets across books on the same player and stat. A
**sure bet** is the best over and the best under, at different books on one
line, whose implied chances sum to under one: staking `(1 / over odds) / sum`
on the over returns the same either way. A **middle** is an over at a lower
line at one book and an under at a higher line at another: both win if the
result lands between (chance from the books' consensus curve), otherwise one
wins and one loses about the books' margin; shown only when the expected
profit per unit staked is positive. On the week-9 log (1,529 quotes): no sure
bets, one middle above zero (Daniel Jones rushing yards, over 6.5 at -102 and
under 8.5 at -115, 5% to land between, +1.4%). Sure bets last minutes and
refreshes are hours apart, so the counts per refresh are kept in the board
file to show how often any appear.

### Streaming in the season simulation
The season simulation filled a D/ST or kicker slot from the wire at the best
free agent's season level each week, but a streamer starts the week's best
matchup, which scores more. Replayed 2023-2025 (`scripts/fit_stream_premium.py`,
levels as `roster.unit_level`, rosters holding the top 60% by level, the
other streamers picking first): the week's pick over the best free agent's
level, by season --

| | 10 teams | 14 teams |
|---|---|---|
| D/ST | x1.29 / 1.22 / 1.33 | x0.87 / 1.20 / 0.94 |
| K | x1.05 / 1.04 / 1.07 | x1.11 / 1.28 / 1.22 |

Noisy (in a fourteen-team league three streamers ahead of you leave little),
so one multiple each, the mean of the six: D/ST 1.14, K 1.13
(`season.STREAM_PREMIUM`), on the wire's best unit every week of the
simulation and on the D/ST and K replacement level of the value list. With it
the simulation's streamed defence sits about where a top held one does, as
the hold-or-stream replay found.

### A new quarterback from the news, not a week later
Who is "in line to start" for the receivers' quarterback-change factor came
from Sleeper's depth charts, which can take days to follow a benching or a
trade. Now this week's news comes first (`news.qb_calls`): a headline naming
a quarterback before "will start", "named the starter", "takes over as
starter" makes him the starter; "benched", "will not start", "demoted" takes
him out of line. Hedged sentences ("could start if...") and calls with
another name between his and the phrase ("Brissett is out, and Minshew will
start") are not read. Breaking news keeps two days, so the calls are kept for
the week (`results/qb_calls.json`): a Wednesday naming still counts on
Sunday. It moves the receivers' factor only; a backup named to start still
gets his projection from the depth-chart and next-man-up logic.

### A third quarterback
Trades that open a roster spot fill it with the free agent who adds most to
roster value, and on Yahoo that was Malik Willis -- a third quarterback
behind Stafford and Shough -- in most offers. Roster value credited every
bench player's upside (his chance to outgrow the starter he could replace)
on its own, so a third quarterback's counted in full though he can only
take the job after the second. Now, at a position with one starting job and
no flex (quarterback), only the bench body with the most upside counts.
Also, the "starters who project below a free agent" list no longer names a
questionable starter whose late swap is planned (the fallback card covers
who takes his slot): Stafford at his discounted 9.5 was listed against
free-agent quarterbacks while Shough and the planned swap covered him.

### Back from a long absence
A player more than `inactive_weeks` (4) since his last game needed a status
tag to keep his history; with none, the platform's projection became his
projection *and his season level*. Breece Hall, out weeks 4-8 with a quad
and untagged on ESPN for his return, went from 12.9 a game (his games) to
10.9 -- ESPN's cautious number for his first game back -- while on Yahoo,
still tagged Q, he kept 12.6. Now a player out 4-18 weeks whom the platform
projects at 60%+ of his history's level is a return from injury and keeps
his history (the first-game-back discount still applies to the week); a
projection far below it (a benched starter now a backup) still takes the
platform's number, and gone for more than a season is unchanged.

### Game lines
The Betting tab also checks moneylines, spreads and totals (`data/game_lines.py`),
from the same SportsGameOdds pull as the props (billed per game, so no extra
cost). Each book's two prices, margin out, against the other books' read; a
spread or total at a different number is priced on the chance of each final
margin and total, measured on nflverse games since 1999 (totals since 2015)
whose closing line sat near the market's: a pick'em-priced -3 puts 8.5% of
games exactly on 3, so -2.5 covers 54% and -3.5 46%; through 7 is about 4.7%;
totals move about 2% a point. Sure bets (moneyline, or the same number), and
middles across numbers priced on the same distributions. Flags at 2%+ are
logged once (`results/game_bet_log.parquet`) and graded on the final score.
No opinion of ours on who wins: main lines are the sharpest market, so few
should show; stale books and different numbers are where any are.

### An audit of the Betting tab's arithmetic (week 9)

Read end to end against the logged lines (`results/prop_lines.parquet`, 9,909
quotes) and the first week's flags. What was wrong, with the evidence:

**Prices reused from a feed's cache were stamped as current.** The log stamped
every row with the run's time. But The Odds API is bought on three mornings a
week and reused for up to seven days by the two-hourly refreshes, and
SportsGameOdds is cached six hours. In the log, Pinnacle's price was unchanged
between its first and latest entry for 394 of 394 players and FanDuel's for
63%, against 10-27% for the books the second feed supplies: they were the
same purchase, re-stamped. So the 90-minute stale filter could not see them,
the "Age" column read zero, Pinnacle (weighted double) anchored the consensus
on a price hours or days old, and a frozen FanDuel price could be flagged as
the best on offer. Now each row carries `quoted_at`, the time its feed was
read; the log keeps that time; where both feeds have a book the one read more
recently counts; the board row shows its own book's age; and a sure bet needs
both prices read within 30 minutes of each other.

**The record counted one bet several times.** A flag is logged per line and
book, so a side that stayed flagged while its line moved was several rows:
801 rows for 349 bets, 395-292 (+73.2 units) for what was 169-136 (+21.9).
The record now counts a player, stat and side once, at the first price
flagged (`betting.first_flags`).

**"The market moved toward" was measuring something else.** `clv` is the
closing fair chance less the chance the bet's *price* needed -- whether the
bet beat the close -- and a bet flagged only by our projection starts below
that by construction, so "10% moved toward" said nothing. And a bet whose line
had moved off its number by the close (the clearest movement there is) had no
close at all. Now the close is priced at the bet's own line on the closing
books' curve when no book still quotes it, and the record reports two things:
how often the bet beat the close, and `move`, the closing fair chance less the
fair chance at the flag. On week 9, the books'-read flags: 23-21, +0.5 units;
57% beat the close; the market moved toward 18% of them and away from 65%
(-1.9 points on average, against +4.3% expected). The other books mostly moved
to the outlier, not the outlier back -- what stale consensus prices would
produce. Projection-only leans: 146-115, +21.4 units, one week, +9% a game
with a standard error of 7 across 14 games; the market moved toward 33% and
away from 41%. Neither is evidence of an edge yet.

**A whole-number line on a count stat.** Poisson stats took "over 2" as two or
more; it is three or more, and a two pushes. No book in the log posts one
(every line is on a half), so nothing shown was affected; fixed with the push
priced (`p_push`).

**Long-shot moneylines.** Scaling a book's two prices to sum to one overstates
the long shot. 2006-2025 (5,414 games): sides read at 15% or less won 8.9% of
271 against 12.0% read; above 15% the read is within a point or two. Power and
Shin's method were closer there (10.3%, 11.0%) and better overall (log loss
0.60968 against 0.60981) but worse in two of six four-season stretches, so
the read stands and moneyline sides under 15% are not flagged
(`game_lines.LONGSHOT`).

Checked and left alone:

- *Catches as Poisson.* Against the market's own mean, weeks 6-9 (563
  player-games), the variance is 1.10 times the mean; a negative binomial at
  1.2 fits better overall but worse in two of the four weeks.
- *The yardage curve's width.* Around the market's centre, weeks 6-9: results
  within 10 yards 32% for receiving against the curve's 30% (584), 38% for
  rushing against 31% (272). The curve (built from trailing-four-game levels)
  is a little too wide, which understates an off-number line's edge: the
  conservative side. To refit around the market's own centre once a season of
  lines is logged.
- *Shifting margins to the line.* `_dist` shifts each game by how far its line
  sat from the one asked for. Against not shifting, out of season: log loss on
  covers 0.6832 against 0.6840 (spreads), 0.6872 against 0.6892 (totals), push
  chances the same. Kept.
- *Parlays.* Legs from different games at one book, chances multiplied: sound
  as far as the legs' chances are.

### Grading the live win chance

`scripts/grade_live_odds.py` plays the replayed leagues of 2022-2025 (six a
season, 1,680 head-to-head games, the production projections, lineups and
draws) and reads each game at every NFL kickoff window's start, end of the
first quarter, half and end of the third -- earlier windows final, later ones
not started, each starter's points so far from the play-by-play (skill players
play by play, within 0.06 of the official line; kickers and defences from the
production scorers on the plays and score so far, exact at the final). 35,532
in-game states, each scored against who won.

**The player model holds.** A skill player in progress is `now + f m +
sqrt(f)(draw - m)`. What he actually adds is 1.01-1.06 times `f m` at each
quarter's end, with a spread 1.01-1.04 times `sqrt(f) sd` (10,907
player-games). Leaning on his pace so far predicts the rest a hair better (a
weight of 0.02-0.08) and the matchup's P(win) no better (Brier 0.13262 as
is, 0.13264 at 0.05), so it is left out.

**A defence in progress was wrong.** It was blended toward its draw, `(1 - f)
now + f draw`, which throws away half of a big first half and has it far too
sure of where it ends (real spread about the forecast 4.2 / 5.8 / 6.8 points
at the three readings against the formula's 1.7 / 3.5 / 5.2). A defence
starts with the sheet's points for nothing allowed (11 on ESPN's, 10 on
Yahoo's) and gives them back as the game goes; its score so far carries
straight through (a coefficient of 0.95-1.07 on `now` at every reading). So:
`now + f (m - base) + sqrt(f)(draw - m)`, `base` read from the league's own
tiers -- nothing fitted, and at kickoff (`now = base`) it is the draw. Its
forecast of the final beats the blend in every season at every reading (RMSE
3.81 against 4.23, 5.17 against 5.82, 6.35 against 6.84) and matches a
regression fitted for the purpose; states with a defence in progress, Brier
0.15661 against 0.15906, better in all four seasons -- on ESPN's sheet. On
Yahoo's it was not (below).

**The mapping.** Phi(k Phi^-1(p)) with `k` a function of `left`, the margin's
variance now over its variance before kickoff:

| mapping | log loss | Brier |
|---|---|---|
| as drawn (what the card did until this week) | 0.39180 | 0.13159 |
| the pre-game 0.78 throughout | 0.39915 | 0.13298 |
| a straight line from 0.78 to 1 (shipped the same morning, ungraded) | 0.39259 | 0.13169 |
| **1.12 - 0.34 left^2** | **0.39104** | **0.13146** |

The pre-game pull toward 50% fades fast, and past the midpoint the draws are
slightly too *cautious*: as drawn, a side at 80-90% won 85.6% against 85.0%,
at 90-97% 94.9% against 93.7%; the exponent that fits each slice best runs
0.86, 0.94, 1.04, 1.08, 1.12 from most left to least. So the exponent starts
at the pre-game 0.78 (the live number begins where the tile stood) and ends
past 1. Its end and easing power, fitted on three seasons and scored on the
fourth: 1.12 and 2 picked in three folds, 1.08 and 2 in the other; log loss
0.39117 against 0.39180 as drawn and 0.39259 for the straight line, better
than both in all four seasons. After it, favourites' bins read 84.8% against
85.1% and 93.8% against 93.9%.

The gain over the draws as they are is small: resampling NFL weeks (leagues in
a season share its games), -0.00075 log loss with a 95% interval of -0.0019 to
+0.0004, better in 90% of resamples. It passes the rule and keeps the live
number continuous with the tile; it is not a large correction. The straight
line was worse than doing nothing, which is what grading is for.

Not graded: the Yahoo sheet, and lineups changed mid-week.

**Whether a starter is playing.** A questionable starter's draws carry the
chance he sits (zeros in about a quarter of them at a 75% tag), and the live
card kept them after he had caught three passes; and a starter ruled out
after the last build (or a healthy scratch) kept being credited his
projection for the time left until his game ended. The box score settles it:
a pass, carry or target means he is in; none yet means less and less as the
game goes on. Of starters projected 6+ who played, 2022-2025, the share with
no pass, carry or target yet:

| played | 10% | 25% | 50% | 75% |
|---|---|---|---|---|
| QB | 14.8% | 5.1% | 4.2% | 3.2% |
| RB | 30.2% | 8.5% | 1.5% | 0.7% |
| WR | 56.2% | 25.2% | 4.8% | 1.9% |
| TE | 59.4% | 28.8% | 6.4% | 1.2% |

and a starter with no tag played 93.5% of the time (a questionable one at
about his tag's chance: 76.7% against 72.2% tagged). So the card now treats
him as in once he has touched the ball -- his sat draws replaced by played
ones, his remaining mean his mean if he plays -- and, with nothing yet, as in
with chance `prior x none_yet / (prior x none_yet + 1 - prior)`, `prior` his
tag's chance capped at 0.935 (`static/live.js`, `playing`). Nothing is fitted
beyond the measured table. On the replay (the table and the 0.935 from the
other three seasons for each season graded), through the shipped mapping:
log loss 0.39104 -> 0.39071 over all states, better in 2022-2024 and 0.00011
worse in 2025; states with a questionable starter in progress (2,874) 0.43129
-> 0.42823, better in all four; states with a starter in progress and no
touch yet (3,833) 0.46477 -> 0.46182, better in three.

### Fresher prices on game days, and an alert

After the audit the board runs mostly on SportsGameOdds, read every six hours:
on a Sunday a price could be most of a day old by kickoff. A shorter cache for
the whole slate is expensive (the free plan counts every game returned, 2,500 a
month, and a 96-hour window holds about 15), so the re-read is aimed:
games kicking off within `fast_hours` (6) are re-read on their own once their
last read is `fast_minutes` (50) old -- a call limited to that window, merged into
the cached pull, each game keeping its own read time (`sgo.EVENT_FETCHED`, which
the rows' `quoted_at` follows) -- and it stops at `fast_share` (85%) of the month's
budget. On a Sunday that is about a hundred games (ten at 1 PM re-read hourly from
7 AM, four at 4 PM, the night game), a few hundred a month, which the six-hour pull
leaves room for; the monthly tally is checked rather than assumed, since the
Actions cache holding it is not readable from here. The Odds API, bought on three
mornings a week, is unchanged: where a book is in both feeds the fresher read counts.

A newly recommended price (both the other books' read and the combined one
positive, not logged before) is written to `results/betting_alert.json` each
build, and the workflow posts it to one rolling "Betting alerts" issue, which the
GitHub app pushes to a phone (as the Yahoo sign-in alert does). Only what the Betting
tab shows, no secrets; it says plainly the edge is unproven.

**A defence on Yahoo's sheet.** The same forecast, graded on Yahoo's D/ST sheet
(shutout 10, no yardage tiers; the walk-forward defence projections and points
rebuilt under it), did not hold: RMSE of a defence's final score 4.66 against
the blend's 4.62 (worse in three of four seasons at the half and the end of the
third). Yahoo's sheet is steeper in points allowed and has no yardage, so a
defence's points so far are worth less than they read as the opponent scores. A
regression `final ~ a now + b m + c` was better on both sheets with stable
coefficients, and `now (1 - decay f^2) + f (m - giveback)` captures it in two
numbers per sheet. Fitted on three seasons and scored on the fourth: ESPN decay
0.00 and giveback 10.4 (the shutout 11 reproduces it, RMSE 5.216 against 5.210),
Yahoo decay 0.57 and giveback 4.6 (stable, 0.52-0.65 and 4.3-4.9 by fold), RMSE
4.347 held out 4.355 against the blend's 4.624 and the shutout form's 4.662,
better in all four seasons. Through the matchup (8,454 states with a defence in
progress) Brier 0.15499 against 0.15620 for the blend and 0.15555 for the
shutout form, better than the blend in all four seasons. ESPN is unchanged
(no numbers set: no decay, the sheet's shutout points); Yahoo's are
`live_decay` and `live_giveback` in `dst_scoring` (`config.yaml`),
which the page reads from the card's scoring.

**Not settled: the win-chance mapping on Yahoo.** The same replay under Yahoo's
sheet is a hybrid (defences and kickers on Yahoo's, skill players still on
nflverse's PPR, whose pass touchdown is 4 not Yahoo's 6, and the projections
the ESPN-sheet ones), so it is not a Yahoo league. On it the mapping (1.12 end,
power 2) is no better than the raw draws: log loss 0.39859 fitted, 0.39789 as
drawn, better in 1 of 4 seasons, +0.0009 worse in total (NFL weeks resampled: 95% -0.0003 to
+0.0022). The pre-game `k` (0.78) was fitted on the ESPN-sheet replay too. Grading it on Yahoo
properly needs a replay with Yahoo's skill scoring and projections; until then
the live mapping is graded for ESPN's league only and applied to both.

### The top of the weekly number

"Grading the odds on replayed leagues" left this open: rosters built on our
numbers came out weaker than the numbers said, the favourite's projected gap
held up only about 0.8 of the way, and the notes put it down to the
optimiser's curse -- "the fix belongs where the bias starts". The weekly win
chance was instead pulled toward 50% after the fact (`WIN_SHRINK` 0.78).

**It is not only selection; the number bends.** Over every player the weekly
projection is calibrated (a point more projected is a point more scored: 1.03
for backs, 1.01 for receivers, 2022-2025 walk-forward). Among the players a
lineup actually chooses between it is not:

| the pool a week | points scored on points projected | by season |
|---|---|---|
| top 30 backs | 0.81 | 0.75, 0.66, 0.72, 1.01 |
| top 36 receivers | 0.77 | 0.77, 0.84, 0.79, 0.69 |
| top 12 tight ends | 0.82 | 0.99, 0.81, 0.53, 0.81 |
| top 12 quarterbacks | 1.21 | 1.31, 1.02, 1.58, 0.89 |

By fifth of the pool, backs projected 9.7 / 11.4 / 13.1 / 15.2 / 18.9 scored
10.7 / 12.2 / 13.7 / 15.5 / 18.1; receivers 10.2 / 11.6 / 12.8 / 14.6 / 18.4
scored 10.8 / 12.5 / 13.3 / 14.4 / 17.8. From about 12 points up, a projected
point is worth about three quarters of one; below, a little more than one. If
the number were calibrated at every level, choosing the highest could not
bias it; it is the bend that selection finds. The same shape shows in 2026's
production log (weeks 3-9, starter-calibre backs, receivers and tight ends,
within week and position): our model 0.85 +- 0.09, the published blend 0.88,
the market's number 0.86, ESPN's own 0.94.

**The fix** (`roster/level_calibration.py`, `level_calibration.json`): per
position a line with one knot at 12, `a + b x + c max(x - 12, 0)`, fitted on
untagged players' if-he-plays number -- backs -1.22, 1.158, -0.341; receivers
-0.91, 1.149, -0.437 (22 reads as 20.8 and 20.0; 12 as 12.7 and 12.9; 8 as
8.0 and 8.3) -- and applied to the model's own weekly number before the
platform's, the experts' and the market's are blended in. Scaled below 3 so
it stays continuous; monotone, so no order within a position changes. A card
says so when it moves a player a point or more.

Held out by season (`scripts/fit_level_calibration.py`; each season scored on
the line fitted on the other three, the coefficients within a few hundredths
across folds):

| | as it is | calibrated | seasons better |
|---|---|---|---|
| RMSE, backs and receivers projected 3+ (11,504) | 6.7651 | 6.7562 | 3 of 4 |
| RMSE, the 30 and 36 a week (4,488) | 8.1505 | 8.1364 | 3 of 4 |
| scored on projected, the 30 and 36 a week | 0.79 | 0.93 | |

2025 is the season it loses (6.653 -> 6.670): the one season the numbers did
not bend. On 2026's log, with the line fitted on 2022-2025: our model's
starter-calibre RMSE 7.836 -> 7.803 and scored-on-projected 0.84 -> 1.00
(seven weeks; backs and receivers better, tight ends not, which is why they
are left out).

**What it does to the win chance.** Eighty replayed leagues, played on the
projections as they are, every game priced both ways on the same lineups
(5,600 games; each line fitted on the other three seasons):

| | as they are | calibrated |
|---|---|---|
| real margin on projected margin | 0.80 (0.83, 0.80, 0.74, 0.80) | 0.89 (0.94, 0.88, 0.81, 0.89) |
| favourites, drawn / won | 61.5% / 59.3% | 60.5% / 59.5% |
| log loss, as drawn | 0.66465 | 0.66224 |
| log loss, with its `k` (0.78; held out 0.90-0.93) | 0.66328 | 0.66201 |

Against today's number: -0.0013 log loss (NFL weeks resampled, 95% -0.0026 to
+0.0001), with 2022 and 2024 clearly better (-0.0042, -0.0017) and 2023 and
2025 worse by less than their noise (+0.0004, +0.0005, each +-0.003). So by
season it is two better and two level, not the three the rule asks for; the
projection itself passes the rule, the gap holds up better in every season,
and given the calibrated projection the `k` that fits is 0.91 (better than
0.78 in all four seasons), so `WIN_SHRINK` is 0.91 -- most of the pull toward
50% is no longer needed. The live card's exponent (1.12 - (1.12 - k) left^2)
was regraded on the calibrated projections with the new `k`: still better than
the raw draws in three seasons of four, the same two numbers.

Tried beside it, on the same games: blending the week's number 20% toward the
season value before the line (the week's deviation from the season value
holds up 0.82 +- 0.06 for backs, receivers and tight ends) -- a little better
overall (-0.0015) but worse in two seasons, and one more number; a free knot
per position -- for receivers it found lines that turn down above 19 in two
folds; tight ends in -- no better; quarterbacks in -- worse (their fit is
driven by backups who do not play).

**The season value bends the same way** (backs -1.21, 1.158, -0.341; receivers
-0.95, 1.138, -0.360), and the season simulator now reads every player's level
through that line (`level_calibration.season_level`; the wire's fill-in levels
too). Only the simulator: the season value shown, and what trades, claims and
the top-players list are priced on, is as before. Twenty-four replayed
leagues, the same leagues both ways, lines held out by season:

| | as they are | calibrated | seasons better |
|---|---|---|---|
| P(playoffs), Brier | 0.17862 | 0.17805 | 4 of 4 |
| P(title), Brier | 0.09313 | 0.09269 | 3 of 4 |
| team strength, real on expected | 0.675 | 0.734 | |

Small, and in the right direction on everything. The week's number alone
barely moves the season odds (0.17851, 0.09312): the season is the season
value.

`odds_baseline.json` was rewritten on the calibrated projections (P(win)
0.2351, P(playoffs) 0.1699, P(title) 0.0902 on six leagues a season). Those
three are not comparable with the old file's: a change to the projections
changes every league's claims and so its history, and six leagues a season
swing P(playoffs) by about 0.01 from that alone (the same seeds on today's
code, uncalibrated, score 0.1786 and 0.0931). Comparisons of a change belong
on the same leagues, as above.

Not done: the Yahoo league's depth (14 teams) and scoring are not replayed;
the blend's other parts (the platform's, the market's numbers) show the same
bend on seven weeks of 2026 and are left as they come.

### Replaying the Yahoo league

Every replay grading had been of one league shape: ten teams, ESPN's sheet. The
Yahoo league is fourteen teams with two flex spots, a five-man bench, six
playoff teams reseeded after each round, 6-point passing touchdowns and -1
interceptions. `league_replay.LeagueFormat` (`ESPN`, `YAHOO`) now carries the
shape through the draft, lineups, holes, the season model's snapshot and the
real bracket (reseeding included), and `grade_league_odds.py`,
`grade_live_odds.py`, `fit_level_calibration.py` and
`grade_season_pieces.py` take `--profile`: that league's format, its sheets
(the history behind the projections is rescored to it; Yahoo quarterbacks
project 4-5 points higher) and its walk-forward projections.

What held, and what did not, on Yahoo:

| | Yahoo-format replay | change |
|---|---|---|
| the level calibration of the weekly number (backs, receivers) | better in 3 of 4 seasons (RMSE 6.770 -> 6.761) | kept |
| this week's P(win): real margin on projected | 1.09 (ESPN 0.89): gaps hold up in full | `win_shrink: 1.0` |
| the pull toward 50% (k = 0.91) against none | log loss 0.63312 -> 0.63164, better in 3 of 4; the paired run (5,488 games) fitted k 1.03, this one 1.14 | none for Yahoo |
| the season simulator reading season values through the line | P(playoffs) 0.18093 -> 0.18129, P(title) 0.06261 -> 0.06276, better in 2 of 4 | `season_levels: false` |
| the live card's mapping | better than the raw draws in all four seasons (-0.0013 log loss, NFL weeks resampled 95% -0.0020 to -0.0006) | kept |
| a defence in progress (Yahoo's two numbers) | Brier 0.13918 against the blend's 0.13969, better in 3 of 4 | kept |
| reading whether a starter plays from the box score | better overall; questionable starters 0.39606 -> 0.39277 log loss | kept |

P(playoffs) and P(title) on Yahoo beat the standings alone in every season
(0.1694 against 0.1810; 0.0628 against 0.0645). `lineup.use_profile(cfg)` sets
each league's own calibrations before anything is priced for it (the page
build, `matchup.build_report`); the lineup editor and the live card carry the
league's k to the browser.

### The season simulator, piece by piece

P(playoffs) and P(title) had been graded as wholes. Underneath them the
simulator does one thing -- draws every team's score for every week left --
and the standings, seeds and bracket are bookkeeping on those draws.
`scripts/grade_season_pieces.py` keeps the draws at each checkpoint of the
replayed leagues and grades them against what each team scored. The
bookkeeping is pinned by a test for both formats: the simulator's seeding and
bracket, fed the real results, name the real playoff field and champion.

| piece | ESPN (20 leagues) | Yahoo (8) |
|---|---|---|
| each week's spread: real scores inside the simulated 10-90% | 79-82% | 77-82% |
| teams told apart, 1-3 weeks ahead (real gap on simulated gap) | 0.89 | 0.81 |
| 4-7 weeks ahead | 0.78 | 0.76 |
| the rest of the season summed, from week 1: simulated sd / real | 145 / 110 | 159 / 118 |
| from week 4 | 108 / 91 | 117 / 105 |
| the week under way: every team, simulated minus real | +5.4 a week | +7.9 |
| the week under way: teams told apart | 1.27 | 1.24 |

Three things are off, and they mostly cancel:

- **The week under way.** The simulator lets every team stream a free agent
  into any slot whose starter is weaker than the wire, this week as in weeks
  to come: every team about 5 points higher than its own lineup projects, and
  the weak propped up. A switch that fills only holes this week
  (`roster.stream_this_week`) was graded: P(playoffs) 0.17079 -> 0.17078,
  P(title) 0.08993 -> 0.08998. Nothing; left on as it was. (The lineup tab,
  not the simulator, prices this week's game on the page.)
- **Too much season-long luck.** Each simulated player carries a lasting error
  on his level (`persistent_error`, validated player by player), and at team
  level it adds up to more than real teams show -- real managers bench and
  replace what is not working.
- **Strength a little overstated** a few weeks ahead (0.76-0.89).

Narrowing the season-long luck alone fixed the width (from week 1, 145 -> 120
at `persistent_error` 0.75 against the real 107) and made the odds worse
(P(title) 0.08993 -> 0.09030, worse in every season): the extra width had
been covering the overstated strength. So the two knobs were graded together
-- `persistent_error` 1.5 / 1.0 / 0.75 / 0.5 against `strength_fade` 1.0 /
0.95 / 0.92 / 0.89 / 0.86 / 0.83, the pair picked on three seasons and scored
on the fourth:

| | today (1.5, 0.95) | held out | seasons better |
|---|---|---|---|
| ESPN, P(playoffs) + P(title) Brier | 0.16932 + 0.09098 | 0.16980 + 0.09105 | 2 of 4 |
| Yahoo | 0.18154 + 0.06267 | 0.18403 + 0.06309 | 0 of 4 |

No pair beats today's by more than 0.0003, and none holds out: the settings
stay. The simulator's errors offset each other at the settings it has; doing
better would mean modelling what the errors stand in for -- managers
replacing what fails, rival claims -- not turning these two dials.


## Manual timelines

`roster.manual_timelines` (config.yaml) sets a player's return by hand: `[first week back, last week back]` or `season`. It is for what the news parser skips on purpose (an IR floor of "at least four games", "at most three weeks"). It sets `reported_back` after `news.timelines`, so the simulation draws his return week evenly from the range and the reserve-list table is not used. Ranges already past are ignored. Josh Jacobs [11, 13] (out at most three weeks) and Puka Nacua [14, 18] (IR expected: four-game minimum) are the first entries; the Puka range is an assumption, not a report.

### The ESPN defence bias in 2026 was the old sack value, not the model
This season's ESPN D/ST ran 1.2 points a game under its projection (weeks 1-9, 272 defence-weeks), against -0.3 on Yahoo and -0.5 to +0.1 a season in the 2023-2025 backtest. The sack-is-2 fix (Nov 4) rescored the stored actuals but not the projections already logged: weeks 1-8 were projected with a sack worth 2.5 and graded with it worth 2. At about 2.5 sacks a game that is 0.5 x 2.5, or 1.2 points, which is the whole gap. Week 9, the first projected on the corrected sheet, read +1.7 (one week, noise). No model change; the scorecard's ESPN D/ST miss for weeks 1-8 is inflated by that shift (rank grades are not, a constant shift leaves ranks alone). `dstk-grade` (run on the runner, aggregates only) grades this season's picks against the consensus and a Vegas ranking: no gap beyond one standard error in either league through week 9.

### A player tagged out on his bye is still hurt; manual returns can carry a chance
The absence draw returned "no absence" for anyone on a bye, to stop a bye reading as an injury. It also erased a real injury when the two coincided: a player tagged Out whose team was on bye was drawn as certain to play the week after (DeVonta Smith and Kyle Monangai, ESPN, week 10, three games missed each). An Out tag on a bye now draws his remaining absence from the games already missed, as any Out tag does; a healthy player on bye is unchanged. `roster.manual_timelines` also takes `{back: week, chance: p}`: back that week with that chance, otherwise out longer by a drawn absence. Entered from the practice reports and Rapoport's report: Monangai 85%, Smith 45% for week 11.

### Week-by-week expected points on the player card
Tapping a player shows his rest of the season by week (`roster/weekly.py`), read off the season simulation that prices title odds and trades: expected points counting his chance of playing (injury, bye, the man ahead of him), the opponent where the model reads one (QB, RB, D/ST, K; receivers and tight ends are matchup-neutral, since an opponent factor did not help them in held-out seasons), his chance of playing, and the 10th-90th range if he plays. This week's row is the full weekly projection, untouched; the future weeks are scaled together to total the season value times his expected games (the figure the rest of the page uses). On this week's data the unscaled sum was within 7% of that for nine players in ten, so the scale is small; it is held to 0.7-1.4. The simulation's own level calibration is therefore not shown through these rows.

### When a hurt player is back

The season simulation drew a hurt player's absence from two tables: how long absences last by position (given the games already missed), and for a reserve list a chance of being gone for the season by level with a measured wait. Neither read the injury report. `roster/return_model.py` does (`roster.return_model`, on).

**The panel** (`scripts/fit_return_model.py`): every team game a QB/RB/WR/TE missed in 2016-2025 while on the injury report (out, doubtful, questionable) or a reserve list is a checkpoint; each later team game he had not yet returned for is a row -- did he play it? 98,581 rows from nflverse's injury reports, weekly rosters and player stats. A bye is not a game; the 2020-2021 COVID and opt-out lists are left out; 2015's roster statuses are incomplete, so it starts in 2016.

**The fit**: a logistic on what is known at the checkpoint -- games missed in a row, how many games ahead, the injury's group (hamstring, ankle, knee, concussion...), his last practice (none, limited, full) and whether that is a week old, the report's status, a reserve list (with its own terms before 2020, when the rules let two players a team back), whether the same injury already cost him games this season, his level, position, the week, and a bye right after. L2 with C = 0.1; the reserve-list practice terms are penalised a quarter as much (rare and decisive: a reserve-list player back at practice played his next game 22% of the time against 3%, which the plain penalty flattened to 9%).

**Held out by season** (each season predicted from the other nine), log loss on "does he play this game", against the tables in use:

| value 6+ a game | rows | tables | model | seasons better | with a week-old practice |
|---|---|---|---|---|---|
| all | 23,373 | 0.320 | 0.272 | 10 of 10 | 0.274, 10 of 10 |
| not on a reserve list | 5,660 | 0.692 | 0.569 | 10 of 10 | 0.572, 9 of 10 |
| reserve list | 17,713 | 0.201 | 0.177 | 10 of 10 | 0.178, 10 of 10 |
| the next game only | 5,595 | 0.389 | 0.341 | 10 of 10 | 0.346, 10 of 10 |

The tables were fitted on 2022-2025, so those seasons flatter them. Their loss off a reserve list is inflated by a few absences longer than the table reaches; the first build, before spells were followed across a bye, read 0.638 against 0.608. Cumulative return curves (out one game, out three or more, questionable and sat, quarterbacks, reserve early and late) match what happened to within a few points at every horizon. What it learned that the tables could not: back after a bye 60% of the time against 39% without one; listed out 30% against questionable-and-sat 57%; limited practice 57% against none 31%.

**In the simulation**: a player tagged out with a game this week misses it and the model is asked about the games after; one tagged out on his bye has no game to miss, so the first game back is in question with the bye's week of rest (this replaces the fix above for an out tag on a bye); a reserve list likewise; a questionable player who sits is drawn the same way. The report is read from nflverse's file for the season, nothing later than the week being priced. A confirmed return, a reported timeline and a manual one still override it. The card of a player who is out says what was read and the chance he plays his next games.

**End to end** (`ros_backtest`, 24 checkpoints of 2022-2025, each season's model fitted without it), players who were hurt at the checkpoint and worth 6+ a game, rest-of-season points per team game and share of games played:

| | n | points miss | share-of-games miss | seasons better |
|---|---|---|---|---|
| all hurt | 974 | 3.308 -> 3.251 | 0.227 -> 0.217 | 3 of 4 on both (2025: 3.06 -> 3.10, 0.243 -> 0.244) |
| out | 216 | 3.311 -> 3.262 | 0.209 -> 0.201 | |
| reserve list | 378 | 2.883 -> 2.815 | 0.259 -> 0.243 | |
| questionable, doubtful | 380 | 3.728 -> 3.678 | 0.205 -> 0.199 | |

The simulation's shortfall on hurt players (they out-scored it by 0.63 a game) closes to 0.47; healthy players do not move. Not read: the kind of reserve list (designated to return shows only through practice), news reports (they come through the timelines), and how severe an injury is beyond its group.

### Props as a read on who plays
A book that expects a player out takes his lines down, so for a questionable or doubtful player whose game's props were pulled, whether *he* is still in them reads as the market's view of whether he plays (`roster/prop_presence.py`). A game that was not pulled says nothing -- props are bought on a credit pace, so an absent line is mostly an unpulled game: a game counts as pulled once 8 players have lines, and a player is "taken down" only against his own game's pull. Players tagged out have no chance to move and are not read.

Not tested: the feeds keep no archive of props, and this season's log starts in week 9. So it follows the FantasyPros chance to play (`play_odds`): every run logs ours and whether he has lines (`results/prop_play_log.parquet`: names and counts only), each week is graded against who had a box score, and each group (has lines / taken down) moves his chance by a log-odds step fitted on those weeks, shrunk toward zero by 40 cases and not used at all below 30 graded cases in that group. Until then nothing about a chance changes (the step is 0 in both groups); the run logs the steps and case counts ("prop presence: steps ... on ... graded player-weeks"). Expect weeks to months: about a dozen tagged players a week have their game pulled.

### Weather and skill players: tested, no
Raised by a manager's read that rain favours running backs. `scripts/grade_weather_skill.py` (screening test, run on the runner for Open-Meteo): outdoor games 2022-2025, each QB/RB/WR/TE game predicted from his own trailing five-game average scaled by his team's implied total, then again with the game's rain (mm over the kickoff window, capped at 6), wind above 12 mph and cold below 40F as forecast; fitted on three seasons, scored on the fourth. If weather does not help against this base it cannot help the full model, which has all of it and more.

486 of 736 outdoor games had an archived forecast (the rest timed out), 7.6% of them with more than 0.5 mm of rain. Rain games ran 1.2-1.7 points a player below dry ones at every position, runners included (RB -2.13 against -0.96 above trailing average; WR -2.85 against -1.12). Teams in the rain threw 28.5 times and ran 22.3, against 29.2 and 21.2 dry: a shift of about one carry, which did not reach the backs' points.

| | MAE without -> with weather | seasons worse | rain effect per mm |
|---|---|---|---|
| QB | 6.609 -> 6.594 | 1 of 4 | -0.51 |
| RB | 6.032 -> 6.031 | 2 of 4 | -0.33 |
| WR | 6.084 -> 6.082 | 1 of 4 | -0.41 |
| TE | 5.211 -> 5.210 | 3 of 4 | -0.32 |

RB and TE fail the rule; QB and WR pass its letter by 0.002-0.015 points a game, which is nothing. Recorded wind and cold alone (every outdoor game, no forecast) moved nothing either (MAE within 0.01, RB and WR worse in 2-3 of 4 seasons). Weather stays out of the skill model; kickers keep wind (the existing result). Rain does lower scoring a little for everyone, but by less than a game's noise and not in the direction the run-game story predicts.

### Breakout audit: who the waiver engine never looked at

`scripts/audit_breakouts.py` replays weeks 2-12 of 2022-2025 through the production projections and asks, of each waiver-level player who was startable over his team's next five games (played three or more, at or above the 25th back or receiver, 10th tight end or quarterback over the same games), whether the engine's own selection would have priced him the week before. Nothing is fitted. "Waiver-level" has no archive behind it, so a player counts as rostered if he is in the top N at his position (10 teams: QB 15, RB 50, WR 55, TE 18) by our season value, last season's points a game, this season's so far, or is a rookie taken in the first 50 picks; the first cut, by our value alone, called Lamar Jackson and a returning Cooper Kupp waiver pickups.

**How many were in front of the simulation**: 102 of 212 breakout player-weeks (48%); at the flex positions 64 of 147 (44%): backs 59%, receivers 39%, tight ends 38%. 86 different back, receiver and tight end seasons in four years, about 21 a season.

**What the routes are worth** (flex positions; 0.8% of unpriced players broke out): the best few by value 7.5% (56 of the 64 caught); stepping in 3.7%; next in line 3.0%; IR stash 2.1%.

**Two things wrong with who gets priced:**
- *The upside classes go to quarterbacks.* The rookie and role-growing classes take the best three by season value across positions, and a backup quarterback's is the highest: 60 of 71 rookie slots and 72 of 76 role-growing slots were quarterbacks; stepping in was 71 quarterbacks and 72 tight ends to 9 backs and no receivers. At back and receiver the upside classes are, in practice, the handcuffs alone.
- *The lists are short where breakouts are common.* Ranked by value plus spread, the top 3 tight ends held 31% of tight end breakouts and the top 10 held 73%, still at 8.6% a player -- above the 6.5% of the seven backs or receivers priced now. Receivers: top 7 38%, top 15 60% (4.8%). Backs: top 7 54%, top 10 62%, top 20 76%.

**What did not hold up:**
- *A fitted breakout score.* A boosted model on season value and its spread, the week's projection, recent and expected points, rookie and draft capital, the starter ahead being out, injury status and every sign we read, fitted on three seasons and choosing the same number to price in the fourth, caught 99 of 212 against the engine's 102: better at quarterback (50 against 38), worse at back (15 against 22) and receiver (14 against 22). Season value plus spread is already the better screen there.
- *Widening on a sign alone.* Unpriced rookies broke out 0.8% of the time, role-growing 1.1%, new team 0.9%: the base rate. Expected points of 8+ over the last two games was the one read with lift (4%, 10 of the 83 missed).

**The ceiling**: of the 83 missed at the flex positions, 31 showed nothing we read and 9 broke out because the starter ahead went down afterwards.

**The simulation is honest about them**: for waiver-level players its chance of a startable rest of season averaged 1.13% against 1.40% that happened, within a point in every band above 2% (10-20%: said 13.8%, happened 13.7%), and it tells them apart (AUC 0.857, season value alone 0.820). So the gap is who is priced, not how.

### Waiver candidates widened: who gets priced
From the breakout audit above. `TitleEngine` now prices the best 10 tight ends, 15 receivers and 10 backs by value plus spread (was 3, 7 and 7; quarterbacks stay 3), and the rookie and role-growing classes take their best two at each of back, receiver and tight end and one quarterback (`UPSIDE_BY_POS`), where they had taken the best three across positions and so gone almost entirely to backup quarterbacks. Replayed on the same 2022-2025 weeks, the share of waiver-level breakouts priced the week before went from 48% to 64% (backs 59% to 70%, receivers 39% to 60%, tight ends 38% to 74%, quarterbacks 58% to 57%; flex positions 44% to 67%, better in all four seasons, 2024 30% to 50%). Almost all of it is the longer value lists (93 of the 99 flex breakouts priced came in by value); the two classes added 2 and 3.

Tried and removed: a class for free agents whose last two games carried 8+ expected points a game. Before the lists were widened it had lift (4%, against 0.8% unpriced); after, the players it would add broke out 0-1% of the time and it brought in 1 of 136 breakouts, for four to six more players to simulate each week.

Cost: the engine prices 57 candidates, not 36 (about a minute more on the page build; on the stored ESPN league 23 s to 37 s at 3,000 simulations). The confirming simulation is what the shown numbers come from, so a longer list does not raise the chance of showing a lucky pick. Not changed: stepping in and next in line (already per position), IR stashes, defences and kickers.

### Build time halved, output unchanged (611 s to 298 s on the runner)
Profiled the offline page build: half of it was `SeasonModel.team_scores` (the best lineup per simulated week), called 33,000 times, mostly pricing waiver moves. What changed, each proved identical with the golden check (`scripts/golden_page.py refs`, both builds at one frozen instant):

- A rival who lands a player in some simulated seasons is re-scored in those seasons only (`_sims`); the rest reuse his scores as they stand. The same for your own roster on a wait-and-claim.
- A title is read from `SeasonModel.champion`, not the full `odds()` with its standings and power summaries.
- An add/drop pair priced for the waiver moves is reused by the add/drop table; the wire level per slot and team is kept.
- `drive_table` counts scrimmage plays as a column sum, not a function call per drive (1.5 s to 0.2 s, six calls a build).
- `futures.simulate` works `(players, sims)` in memory, since nearly every step is one player at a time (24,000 seasons: ESPN 13.9 s to 9.2 s, Yahoo 22.7 s to 12.9 s); the result is handed back in the old shape.

Tried and dropped: rewriting the lineup loop with flat indexing. The roster copy is laid out players-first in memory, not as the code assumed, so the first version changed results; done correctly it saved about a quarter of one function.

What is left, by the second profile: pricing each add/drop pair on every simulated season (about a quarter of the build), the confirming 24,000-season simulations, the trade search (about a tenth).

### Build time, second round: 351 s to 228 s on the same runner, output unchanged
Same method as above (profile, change, prove identical with the golden check; both builds in one run, so the same machine). The first figure is main after the first round on this run's runner; the earlier 298 s was another runner.

- A lineup slot's result is kept (`SeasonModel._slot_memo`, 256 MB a simulation, least recently used out first): a roster that differs by one player re-does only the slots he can fill. The per-pick arrays are kept and added in the same order, so the sum is the same to the last bit.
- Lineups read `(players, sims * weeks)` arrays: a player's seasons are one row.
- A slot's best player is found a row at a time (`_first_best`): 1.3 to 3.6 times quicker than `argmax` down the columns for the handful of players a slot has, the same pick, ties to the first. Used only when the levels hold no NaN.
- `SeasonModel.champion` replays the overridden teams' games and points on the regular season already played (wins are halves, so a result taken out and put back is exact); a median-game league still replays everything.
- What a slot scores from the wire is worked out once per slot and team; the weekly player history is read once while its files are unchanged (it was read about 30 times a build).
- The golden check sets `STREAMER_GAME_DAY=0`: run on a Sunday afternoon it was comparing the part-build the page does then.

Looked at and left: `futures.simulate` is now the largest single cost, flat across random draws, interpolation and the correlated game draws -- nothing to skip without changing what is drawn. The add/drop table's this-week win odds are one matrix multiply per pair; summing only the starters' columns could differ in the last digit. The trade search is hand-tuned already and stops at the deadline.

## Season audit at week 10: inputs, decisions, and the title odds

Three scripted checks on this season's two real leagues (`scripts/audit_inputs.py`, `scripts/audit_decisions.py`, `scripts/season_audit/`; outputs in `reports/season_audit_*_week10.txt`). Nothing in the model was changed by them.

**Inputs.** Weekly projections were on par with the best outside sources (ESPN miss 4.37 against props 4.26, FantasyPros 4.29, Sleeper 4.34, ESPN 4.49; Yahoo 5.01 against 5.11, 4.98, 4.81, 5.94) and unbiased league-wide. Yahoo quarterbacks ran 2.8 a game low in weeks 3-8 (the 6-point passing touchdown fix of Nov 4; -0.3 since). Tight ends ran about 0.8 a game high in both leagues, every source included. Kicker order was no better than chance for anyone (rank correlation 0.05). The rest-of-season benchmark (our own values against the consensus ranks, 0.60-0.67 against 0.69-0.75) grades our values *before* the consensus is blended in; production blends it at a measured 0.55, so the values decisions use are mostly closer to the consensus than that benchmark shows.

**Decisions** (followed almost exactly, so this grades the model). Lineups were as good as any source's (weeks 4-10: ours 855 and 863 points against 865/872/869 and 830/858/855 for the platform/props/Sleeper; hindsight 977 and 940). Moves gained +34 points over seven weeks in ESPN against leaving the week-3 roster alone, -4 in Yahoo; no ESPN game was flipped by them. The one pattern that cost points: tight-end churn (Pitts dropped, 10.6 a game since; the streamed tight ends averaged 8.1 a start in ESPN and about 3 in Yahoo) -- the same position the projections over-rate. Defence streaming was worth 1-2 a week.

**The title odds.** The simulator plays both leagues' rules (6 teams, byes for 2, weeks 15-17, ESPN division winners seeded first, Yahoo reseeded, points as the standings tiebreak, the higher seed taking a tied playoff game) and its odds sum to 6 and 1. Its team strengths follow our season values (correlation 0.95 ESPN, 0.85 Yahoo against the best lineup on those values), and our values beat this season's points a game as forecasts of the weeks after (rank correlation 0.68 against 0.63 ESPN, 0.70 against 0.67 Yahoo, every position) -- so the odds rightly move away from points-so-far where rosters have changed or players are hurt (ESPN: your current lineup is the league's weakest with Puka and Jacobs out, 14% to make the playoffs against 30% on points so far; Yahoo: Dak Around & Find Out 144 a week so far, 118 simulated ahead).

The one structural bias is the optimizer's curse documented in "Grading the odds on replayed leagues": rosters built on our numbers are weaker than our numbers say, and rivals who pick on the platform's numbers are hit less. This season agrees without proving it: your starters fell short of our weekly projection by 0.70 and 0.65 a start against -0.02 and +0.57 for every other team's (2nd-worst of 10 and of 14; but by the same margin on the platform's projections, so luck is not ruled out); and the production season values rate your Yahoo lineup 4.7 a week more generously, against what its players have scored this season, than the average roster (about 1 sd; ESPN +0.7, nothing). Each 2.5 a week your team is overrated takes about 2.5 points off a Yahoo title chance of 15.3% (5 a week: 10.5%) and about 0.4 off ESPN's 1.7%. Read the Yahoo number as 10-15%, not 15%. The same bias inflates the gain the engine reads for a pickup or trade (candidates are chosen for high values), which fits the small realised gains above.

**Not gradable yet.** The odds log has carried each team's expected points only since week 7, logged at each week's end, so this season gives one or two weeks of scores after each forecast; P(playoffs) and P(title) are graded when the season ends (`odds_log.grade`).

**Next, in order:** (1) a discount for the selection bias where it starts -- a chosen player's edge over the ones passed over -- graded on the replayed leagues under the validation rule; (2) log each team's simulated points for each week ahead and each game's P(win), so forecasts can be graded mid-season; (3) grade the post-blend season values in the rest-of-season benchmark beside our own; (4) the tight-end over-projection.

### Yahoo's own projection, as a last step (and the selection discount that was not needed)

Step 1 after the week-10 audit was to discount a chosen player's edge over the ones passed over, the fix "Grading the odds on replayed leagues" left for the optimizer's curse. Working it through:

- **The population form of the curse is already taken out at the source.** "The top of the weekly number" found the numbers bend at the top (a projected point among starter-calibre players worth about three quarters of one) and fixed it; the ESPN simulator reads season values through that line. Yahoo's simulator does not (the line failed a 32-league Yahoo-format replay). On this week's snapshots turning it on for Yahoo moves your title odds 13.98% -> 13.95% and ESPN's 0.73% -> 0.72%, so it was not re-tested.
- **Choosing on a calibrated number cannot bias it; what is left is what rivals know that our number does not.** Rivals start and claim on the platform's projection. On 2026 weeks 3-10, points scored on our final number and (the platform's number - ours): ESPN +0.17 (95% -0.08 to +0.41, 2,207 player-weeks) -- ESPN's number adds nothing; Yahoo +0.68 (+0.28 to +1.17, 1,113), starter-calibre +0.84 (+0.42 to +1.31). No row was logged after its player's kickoff, so this is not the platform seeing the game.
- **It does not explain your starters' shortfall.** Your Yahoo starters and everyone else's sat the same distance below Yahoo's number (+0.62 and +0.58 a start), so its extra knowledge accounts for -0.02 of the 1.18 a start by which rivals' starters beat our number more than yours; in ESPN, -0.00 of 0.67. The own-team gap in the audit reads as luck, and no discount for your roster is applied -- the replay, where every manager picks on our numbers, could not have validated one anyway.

**The fix, where the information is lost.** Yahoo's number does go into our model (`fit_platform_weight`), but the market's and the experts' numbers are blended on top and know nothing of it, which thins it to about an eighth of the final number. A last step after the blend, `c` of the way from the final number to the platform's, fitted on the other weeks (least squares, shrunk toward 0 by 300 games), held out week by week:

| Yahoo, 2026 weeks 3-10 | RMSE before -> after | weeks better | `c` by fold |
|---|---|---|---|
| every player who played (1,113) | 7.568 -> 7.509 | 8 of 8 | 0.49-0.55 |
| starter-calibre | 7.912 -> 7.836 | 8 of 8 | |
| backs, receivers, tight ends only (no quarterback-sheet confound) | 7.180 -> 7.150 | 8 of 8 | 0.45-0.51 |
| ESPN, every player (2,207) | 6.059 -> 6.062 | 4 of 8 | 0.06-0.24 |

One season, so held out by week, as the other in-season blend weights are. In production (`vegas.fit_platform_catch_up`, `blend_market(platform_weight=...)`) the weight is fitted each run on the number *before* the step (`pre_platform_projection`, now logged, so the fit does not chase its own output), for players with no injury tag and a platform number, and only where the profile asks (`platform_catch_up: {prior: 0.0}`, Yahoo). First run: 0.54 on 1,072 graded player-weeks; 124 of 329 logged Yahoo players moved, by up to 0.85 points. It changes this week's numbers (lineups, P(win), the week under way in the season simulation), not season values: Yahoo's season-long projections are not read.

### Weekly forecasts are logged, so the season model can be graded mid-season
The season odds (P(playoffs), P(title)) can only be graded when the season ends, and the odds log carries each team's rest-of-season expected points only as one sum. Each run now also writes, read off the same simulated scores the odds come from (`odds_log.record_weeks`): `results/<profile>/team_weeks_log.parquet` (every team's mean score and spread for every week ahead) and `game_odds_log.parquet` (every regular-season game's win chance for the team listed first, with the mean and spread of the margin). The last run of a week replaces earlier ones. Both are gradable a week later against real scores (a team's week is its points-for after it less before it, from the saved snapshots) and results; nothing reads them yet. Check of the first run on the real snapshots: ESPN 70 team-weeks and 20 games, Yahoo 98 and 28.

### The tight-end over-projection: noise, not a fix (left as it is)
Step 4 after the week-10 audit. On 2026 weeks 3-10 tight ends who played were not over-projected overall (final number minus points: ESPN -0.22, Yahoo -0.08; slope of points on the final number 0.87 and 0.85). The excess sat in the 8-12 point band (ESPN +1.0 and +1.6, Yahoo +1.0 and +0.8) and in the top 12 a week (+0.71 and +0.77, of which the market, expert and Sleeper blend adds about 0.15 over the model's +0.57 and +0.54). By week the top-12 error swings from -2.3 to +3.1, and it is about one standard error on 96 tight-end starts.

**The history does not show the same shape, so a line fitted on it would not fix this one.** On the 2022-2025 walk-forward (2,766 untagged tight-end weeks projected 3+), the bias by band is 3-6 +0.08, 6-8 -0.90, 8-10 +0.04, 10-12 -0.50, 12+ +0.95: the misses are at the very top and are under-projections in the 8-12 band, the opposite of 2026. Each line was fitted without each season in turn and scored on that season:

| tight-end line | RMSE, held-out seasons better | top 12 a week better | size of the change |
|---|---|---|---|
| a + b x | 2 of 4 | 3 of 4 | at most 0.004 |
| a + b x, half way | 3 of 4 | 3 of 4 | at most 0.002 |
| knot at 12 | 3 of 4 (2022 worse by 0.03) | 2 of 4 (2022 worse by 0.10) | |
| knot at 12, half way | 3 of 4 | 3 of 4 | at most 0.02, and the top-12 over-projection *grows* in three seasons |

The top-12 slope by season is 0.98, 0.88, 0.49 and 0.80 (it was 0.99, 0.81, 0.53 and 0.81 when the calibration was first fitted): one bad season, not a steady bend. Nothing meets the validation rule by a margin worth a change, so tight ends stay off the calibration and no per-position blend weight is added (the market and Sleeper share is 0.15 a start). The cost the audit found from tight-end churn is a decision problem (swaps on small projected edges), not a projection one.

### The season values decisions use, graded (step 3)
The rest-of-season benchmark now grades the blended season value (`used`, read from the skill log, logged from week 7) beside our own and the consensus: rank correlation within position with points per game since, players with 3+ games. First refresh after the change (Nov 17):

| league, value as of | ours | used | consensus | share of the gap closed |
|---|---|---|---|---|
| ESPN, week 7 (237 players, 4 weeks since) | 0.641 | 0.695 | 0.712 | 76% |
| ESPN, week 8 (143, 3 weeks since) | 0.626 | 0.704 | 0.702 | 103% |
| Yahoo, week 7 | 0.669 | 0.684 | 0.735 | 23% |
| Yahoo, week 8 | 0.622 | 0.682 | 0.696 | 81% |

The value used is above our own in every row and at or near the consensus in three of four: most of the gap the audit's benchmark showed does not reach decisions. Two weeks, overlapping players, so this is a reading, not a test of the 0.55 weight; it fills in as weeks are added.

### Grading the weekly forecast logs
`scripts/grade_forecasts.py` (`odds_log.week_scores`, `odds_log.grade_weeks`) scores `team_weeks_log` and `game_odds_log` against real results, by how many weeks ahead each forecast was made. A team's score for week w is its points-for in the snapshot taken in week w+1 less the one taken in week w. It prints, per lead: the miss of each team's mean (average and absolute) and the standard deviation of miss/sd (1 when the spread is right), and for each game the log loss and Brier score against a coin flip, favourites' stated chance against how often they won, and calibration buckets. Aggregates only. The logs began in week 11 and no logged week has been played, so it prints nothing yet; it fills in as weeks pass (a team's week needs the next week's snapshot).

### Tight-end season values pulled together (instead of a minimum edge for tight-end swaps)
The audit found tight-end churn cost points. The proposed fix was a minimum projected edge before a tight-end swap is recommended. Tested on the 2022-2025 walk-forward, it is the wrong fix: small edges are real. Among the tight ends a swap chooses between (ranks 6-25 a week by season value), a projected edge under 1 point a game was followed by a real edge in all four seasons, over the rest of the season (+0.23 to +0.70 on 0.48 projected), the next four weeks and this week alike. A minimum edge would throw those away.

What is wrong is the size of every tight-end edge. Over the rest of the season a tight end valued a point above another out-scored him by **0.68** of a point (0.52, 0.90, 0.58, 0.70 by season; this week's number: 0.85). Backs and receivers: 0.97 and 1.07. Against weekly points *in the games he plays* the season value is calibrated (slope 0.98-1.03, no line helps). The gap is in what holding him yields: absences, lost roles, touchdown luck that does not last. The season simulator draws absences and role changes, but its expected points still separate tight ends too much. Real gaps over simulated gaps: tight ends 0.68 (0.54-0.84 by season), backs 0.91, receivers 0.87. On 2026 the blended values used show the same (ESPN 0.59, Yahoo 0.55, weeks 7-9, realized through week 10).

**The fix** is a season line for tight ends, read by the season simulator (which prices title moves, trades and the odds): `1.35 + 0.85 x`, a pull toward 9 a game. Fitted by playing the top 40 tight ends a week forward through the simulator's own futures, each season held out in turn (`scripts/fit_te_season_line.py`), RMSE of simulated against real points a game over the rest of the season:

| | held out, mean | better | fits by fold (pivot, factor) |
|---|---|---|---|
| ESPN scoring | 3.366 -> 3.329 | 3 of 4 (2025 3.409 -> 3.439) | (11, 0.85), (9, 0.85), (8, 0.85), (10, 0.8) |
| Yahoo scoring | 3.365 -> 3.315 (grid to 9) | 3 of 4 | the same picks |
| pulling down only the top (knot 5-10) | 3.366 -> 3.375 | 1 of 4 | rejected |

It is on in both leagues: ESPN reads every season line, and Yahoo, which kept backs' and receivers' season values as they are, now reads the tight-end line only (`season_levels: [TE]`, a list of positions). Weekly numbers are unchanged; the tight-end weekly line still fails (above).

On this week's real leagues (offline builds of the week-11 page, with and without the line): your title odds ESPN 2.32% -> 2.52%, Yahoo 14.58% -> 14.75%. ESPN's recommended moves go from none to one watch-only quarterback add (net -0.06 points); Yahoo's tight-end claim (Okonkwo for Washington) goes from "claim" (+0.41%) to "lean" (+0.28%). No clear claim became a bad one. The Yahoo grid in the table above stopped at a 9-a-game pivot; ESPN's, which went to 11, picked the same line on all four seasons' average.

### A team's kicking line goes to its kicker, not a second one listed
Kickers are projected as a team's kicking (the streaming model), and every kicker the platform listed on a team was handed that line. ESPN lists Justin Tucker on the Chiefs behind Harrison Butker, so Tucker showed as a free agent projected 9.1 against Arizona -- Butker's number. Now the line goes to the kicker who has been kicking for the team (`pipeline.resolve_starting_kickers`); any other kicker listed there is a backup, projected 0, with a note naming the kicker. Only where that kicker is himself listed on the team and not out: a team that has released or lost him keeps the line for whoever it lists. This week it catches 2 in ESPN (Tucker, Ben Sauls) and 8 practice-squad kickers in Yahoo, each behind the team's actual kicker.

### Try any pickup with any drop
The page recommends waiver moves with the drop it prefers; a pickup with a drop of your own choosing could not be priced. The trade evaluator now also prices a pickup: any free agent in the simulation (the title engine's candidates, about 130 a league) for any player of yours, read the same way as a trade with nobody on the other side (`trade_eval.evaluate_pickup`, mirrored in `trade_eval.js`; a test requires the two to agree exactly). It shows title and playoff odds before and after, and the change in weekly points over the rest of the season. Once a league's trade deadline has passed the evaluator used to be skipped; it is now built for pickups, its trade half hidden, and shown with the waiver moves. First use (ESPN, week 12): Deshaun Watson for Aaron Rodgers moves your title odds 0.33% -> 0.36% (+0.6 a week); for Ryan Flournoy, 0.33% -> 0.41% (+0.95).

### One win chance per team in the kicker and defence lists
The full kicker and D/ST lists show each unit's P(win) under its NFL team. With a team's backup kicker now projected 0 (above), both of a team's kickers were priced as options, and the backup's number could overwrite the starter's: Dominic Zvada (projected 9.5) showed 23.1%, 8.4 points under Cam Little's, which was Ben Sauls's win chance with a kicker who scores nothing. A unit projected 0 is no longer an option (`lineup.stream_options`), and if two units still share a team the list keeps the one projected higher (`page.unit_pwin`).

### The playoff path card
For a team whose playoff odds are low (under 35%) the page now shows its way in (`SeasonModel.path`, `page._path`, above "Must-win weeks"): P(playoffs) if it wins every game it has left, and, in those seasons, which other results it most needs (each other game flipped both ways, everything else as simulated), top six by points of playoff odds. It was worked out by hand for the ESPN Hail Mary question; ESPN week 12 reads 2.9% now, 16.7% winning out, needing Fighting Amish over Pulled Hammys (+13 points), Team Morris over Farm Club Bybee (+13), Cheesehead over St Francis (+13). The win-out figure is a floor: the simulated seasons keep the points the team really scored, so winning out is credited with the wins and not the extra points that win the points tiebreak. Takes 0.1 s.

### This week's win chance in "Try a pickup"
Title odds barely separate moves for a team far from the title (ESPN, 0.4%), while this week's game is what such a team plays for. The pickup evaluator now also shows this week's P(win) with the move: the change in your expected starting points this week (the browser simulation's lineup for that week alone, before and after), read through this week's matchup -- the recommended lineup's P(win) and the spread of the margin (both lineups' spreads as independent), `trade_eval.week_context` -- as a shift of the margin's normal score (`shifted_win`; the same normal CDF in Python and the script, which a test requires to agree). A newcomer whose game has kicked off adds nothing this week. ESPN week 12: adding Deshaun Watson (18.5 projected this week, against 13.5 and 12.3 for Rodgers and Ward) takes this week from 36.9% to 41.4% (+3.9 points) whoever is dropped, while title odds move between 0.37% and 0.43% depending on the drop.

### Ranking moves by playoff odds when the title is out of reach: not adopted
The idea: for a team with tiny title odds (ESPN: 0.4%, about 24 titles in 6,000 seasons), rank moves by playoff odds or this week's win chance, which rest on more seasons, instead of title odds. Tested on week 12's projected snapshots, every team in both leagues taking a turn as "you" (24 teams): 12 pickups each (a top free agent for the team's weakest player), ranked by each objective on one 6,000-season simulation, and each pick scored by its title odds on six independent ones (36,000 seasons). Regret is the true title odds lost against the best of the 12, in points:

| teams | ranked by title odds (today) | by playoff odds | by this week's win chance | true spread of the 12 moves |
|---|---|---|---|---|
| all 24 | 0.035 | 0.169 | 0.207 | 0.359 |
| playoff odds under 10% (7) | 0.008 | 0.010 | 0.005 | 0.028 |
| 10-50% (6) | 0.085 | 0.007 | 0.131 | 0.194 |
| 50% and up (11) | 0.026 | 0.358 | 0.378 | 0.659 |

For a Hail Mary team the objective does not matter: the 12 moves differ by 0.03 points of true title odds, and all three rankings land within 0.01 of the best. The 10-50% band's gain from playoff odds is two ESPN teams in one week (Farm Club Bybee 0.34 of it); switching below 50% was better in ESPN and worse in Yahoo on one week's 24 teams, too thin to change the engine on. Title odds stay the objective. What a team in a must-win week needs to see is shown instead: this week's win chance for any pickup, and the playoff path card. `scripts/mustwin_objective.py`.

### A big-week chance under each player's range
For a close start/sit call an underdog is choosing a spread, and the range alone (15th to 85th percentile) hides how much of it is a big game. Each player in the recommended lineup and on the bench now shows his chance of 20 or more points ("12% for 20+"), counted in the same simulated draws as the range and the win chance (`Optimisation.ceilings`, `page._ceiling`). Not shown once he has scored. The 20-point bar is one number for all positions, a display threshold and not a fitted one; the lottery tickets keep their own position-specific bars.

### Weekly forecasts: every run kept, graded on the last one before kickoff
The weekly forecast logs replaced a week's earlier runs with the latest, so by the time a week was graded the only forecast left was the last one made, after the week's games: Yahoo's favourites came out "96% sure, won every game" on week 11. Now every run is appended (`odds_log.record_weeks`; weeks already begun are not logged, which bounds the size), and the grade (`odds_log.grade_weeks`, `scripts/grade_forecasts.py`) uses, for each team-week and game, the last forecast made before the week's first kickoff (`first_kickoffs`, from the schedule's Eastern kickoff times). Weeks 11 and earlier cannot be recovered: their pre-kickoff runs were overwritten. The first clean grade is week 12 (Thanksgiving's Bears-Lions game on Nov 26 is its first kickoff), gradable once the week-13 snapshot lands.

### One consensus log per league
Testing a higher consensus weight for Yahoo's season values (its blended values closed only a fifth to a third of the gap to the consensus in the benchmark) turned up a bug first: the FantasyPros consensus log (`data/raw/fantasypros/log.parquet`, runner-only) was one file for both leagues, keyed by season, week and player. Each league's run overwrote the other's rows for the same players, so both leagues' season and weekly consensus weights were fitted on a mix of the two leagues' values, graded on one league's scoring, and the rest-of-season benchmark's "ours" column read the same mix -- the Yahoo reading above is not clean. Now each league has its own log (`fantasypros.log_path`: `log_espn.parquet`, `log_yahoo.parquet`), read by the season weight, the weekly blend, the scorecard and the benchmark. So the weights do not fall back to their priors in the middle of week 12, each league's log starts from a copy of the shared one marked legacy; its own runs replace those rows week by week, and the rest are dropped once it has two weeks of its own (`consensus.log_week`). The weight test itself (held out by week, and whether to fit on rest-of-season points rather than single weeks) waits for two clean weeks per league: around week 14.

### This week's absences for players with no tag
Healthy quarterbacks showed about an 87% chance of playing this week (Ward, Rodgers, Watson; untagged starters 95-96%). The season simulation drew new absences in the week in progress at the same weekly rate as weeks ahead, on top of the injury tag that already decides who plays this week. Measured, 2022-2025: players who played a week and were not listed Out, Doubtful or Questionable on the next game's final injury report (20,486 cases) missed that game 13% of the time overall -- the hazard is about right for fringe players (a quarterback at 6-10 a game: 20.3% missed, 20.5% drawn; benchings), and 2-4 times too high for starters (10+ a game: 2.3% missed, 5.6% drawn; backs at 14+: 0.9% against 4.0%). A table by position and level, fitted on three seasons, lost to the model's smooth hazard in all four held-out seasons, so the hazard stays; instead, for the week in progress only, it is scaled by 0.4 for players at 10+ a game (`futures.this_week` in outcome_model.json; 0.35-0.45 by fold), better in 4 of 4 held-out seasons (log loss 0.33315 -> 0.32915; starters alone, 4 of 4). A 16-a-game receiver with no tag now plays 97.8% of this week's simulated games (98.4% measured), 94% a week later. `scripts/fit_this_week_absence.py`. The level is his trailing four-game points in the fit and his projection in the simulation, which the weekly hazard was itself fitted on. Early in a week, before the final injury report, some untagged players will still be tagged; the table measures game-day tags, so Tuesday's numbers lean slightly optimistic.

### Out indefinitely: longer, but too few to act on (not adopted)
The news reader skips "out indefinitely" (no time in it) and hedged reports ("fear", "could"), so such a player is drawn an ordinary absence -- Drake Maye, fractured ankle, came out at 15.9 a game for the rest of the season. `scripts/indefinite_probe.py` (runner job `indefinite-probe`, Nov 25) read ESPN's news for every skill player listed Out in 2025-2026 (266 players) and counted the team games each then missed:

| | absences | missed 4+ | missed 6+ | came back that season | median games missed |
|---|---|---|---|---|---|
| first Out designation (what the simulation draws from) | 409 | 27% | 14% | 67% | 2 |
| reported out indefinitely | 5 | 60% | 40% | 20% | 5 |

Longer, as expected, but five absences, all 2026 (ESPN keeps 50 items a player, which does not reach 2025), so it cannot be held out by season. The reader is unchanged; such a player is set by hand in `roster.manual_timelines` (Maye: weeks 17-19). Worth re-running after the season and next season, when the cases have built up.

### What the betting history says about our per-stat numbers
970 settled bets with our chance and the books' (weeks 9-11; leans, where only our projection disagrees, were 864 of them): our chance averaged 59.9% on the side we liked, the books' 50.7%, and the bets won 50.9%. The weight on our number that fitted best mixed into the books' was 0.2 (receptions and passing touchdowns 0.4-0.45, receiving yards 0.25), and held out by week that mix beat the books alone in 1 of 3 weeks; only 27% of leans beat the closing price. Rushing yards: 41% over 128 leans, overs 39%, unders 43%. The exception is the largest disagreements: our chance 15+ points above the books' won 58.9% against the books' 50.1% (168 bets, +16%, positive every week, the market moving toward 47% of them and away from 30%), mostly receptions and receiving yards -- found after trying several splits, so a lead and not a result. Applied on the betting tab: (1) leans also show their expected profit on the books' read with a fifth of ours (`betting.OURS_SHARE`), which is what the record supports, beside the combined read that has run far ahead of results; (2) leans on rushing yards are not shown (still logged); (3) strong leans (`betting.STRONG_GAP` 0.15) are listed separately, "on trial", graded only on bets flagged from Nov 25 on (`FORWARD_FROM`), and promoted to a recommendation only after 150 settled and only if profitable with the market moving toward more of them than away; the first three weeks are shown for reference, labelled as not evidence. Nothing in the projections changes: the weekly numbers already blend the market where it has lines.

### Streaming defences and kickers: a "Move?" column and why a number moved
In Yahoo week 12 the same three defences traded places all week (Broncos 6th -> 2nd, Commanders 2nd -> 5th, Browns 7th throughout) and a manager acting on each refresh dropped, re-added and was left holding the wrong one. The cause is on the page's own text: a defence's number is made from the game lines (its opponent's implied total, the spread), the opponent's total moved from 17.8 to 16.5 for Denver (Pittsburgh's quarterback changing from Rodgers to Rudolph) and the other two moved 0.3-0.7 a refresh, while the top seven sit within a point of each other. (An earlier explanation here, that only 10 of 32 defences had lines behind their number on Tuesday, was wrong: those are the units with a player-prop line, interceptions or kicking points, which are logged and graded and not yet in the projection.) The streaming tables now carry a Move? column -- "same tier" under a full point of projection against yours (`unit_drift.MOVE_POINTS`), else the gain and "worth it" -- and, under a unit whose number moved 0.3 points or its opponent's implied total 0.5, what moved since the week's first reading (`unit_drift`, kept in `results/<profile>/unit_drift.json`, one week). The one-point rule is read from this week's wobble, not fitted: the refresh-to-refresh moves in the top seven.

### Spoiler mode: an eliminated team plays for its remaining games
Once a team is out of the playoffs in every simulated season with regular-season games left (ESPN after week 12: 3-9, two games left), its title odds are zero whatever it does, and every move the title engine priced read +0.0. The engine now switches its objective for such a team (`TitleEngine.objective = "wins"`): each simulated season scores the share of its remaining regular-season games it wins (`_left_wins`), and every move, plan, stand-pat and wait-and-claim comparison is made on that, through the same verdicts and noise checks; the page says so in a banner and re-words "title odds" in the waiver, roster and stream sections (`page.spoiler`). Not the "must-win" ranking that was tested and not adopted -- that replaced a still-positive title chance with a proxy; here there is nothing left for title odds to rank. ESPN week 13: 47.7% a game as the roster stands; Bengals D/ST for Patriots D/ST 49.4%. Puka Nacua's hand-set timeline changed to `season` (out for the season), which had him back in week 14.

### Move? counts a real win-chance edge; the grader refuses to run without the schedule
The Move? column in the streaming tables called a defence "same tier" on a projection gap under a point, so Bengals over Commanders (8.59 against 8.44 in the lineup simulation, win chance +0.7 points against a noise of 0.2: they work against the Saints quarterback in the lineup) read as no move. It is now also "worth it" when the win-chance gap is over half a point and twice its simulation noise (`page._streams`): the win chance is what the lineup simulation maximises, with the ties to your players the projection does not carry. And `scripts/grade_forecasts.py` stops with a message when the schedule file is missing (a rebuilt container loses it): without kickoff times every week was graded on its last forecast, made after the games, and the first output looked fine.

### Recommended bets: read together
The recommended tier (a book's price beats the other books' read by 2%+) went 94-99 to Dec 1 (-6.3 units, -3.3%; the books' read said 51.8%, they won 48.7%), and after the flag the market moved toward the flagged book's price 61% of the time and away from it 21%: the "wrong" price was usually the first. Each quote carries the time its game was read from one of two feeds, and the board judged a price against every book read within 90 minutes of the newest -- so a book that had just moved on news, set against others read up to an hour and a half before, looked mispriced, and the others then followed it. Where the flagged book's own price had just changed, 18-29 (-21%); where every quote had been read within 15 minutes, 43-36 (+10.1%, 79 bets; the prop log keeps only the first and latest pull of each line, so this split is approximate and was found after looking). By book, ESPN Bet's flags went 5-14. The board now judges a price only against quotes read within 15 minutes of it (`betting.SAME_PULL_MINUTES`; grading the close keeps 90), and the tier is on trial on the page, its record counted from Dec 2 (`MARKET_FORWARD_FROM`), like the strong leans.

Spoiler mode now prices this week's game only (`TitleEngine._left_wins`; the remaining-games average stays as the fallback for a team without a game this week or a median league). Averaged over both remaining games it recommended claiming the 49ers D/ST (9th this week, a good week-14 matchup) over the Bengals (4th this week, Kansas City in week 14) -- but a defence is streamed again next week, and next week's moves are priced next week.

### A backup quarterback plays to his offence
Spencer Rattler (11.8 a game) was Yahoo's top waiver move (+0.7 points of title odds) the week Tyler Shough (22.0) went out: the season simulation gave a next man up 60% of the gap to his starter while the starter was out, with a wide spread, so Rattler played at 18 on average and above 22 in about a fifth of seasons. The 60% was fitted on the gap in *opportunity* and the next man up's first game, pooled with backs and tight ends' logic. Measured on what backups actually scored (`scripts/fit_qb_heir.py`; 2021-2025, 125 absences of an established starter, up to four games each, each season held out): the starter's level predicts nothing (held-out RMSE 6.54, the same as a flat guess; its weight 0.02 once the team's implied points are in), the old rule 6.48 (better than flat in 3 of 5 seasons), the team's implied points 6.06 (5 of 5), and the backup's own record plus the implied points 5.92 -- better than the old rule overall and in 4 of 5 seasons (2022 5.53 against 5.32). What carries over is the offence around him, as the betting line prices it with him playing, not the starter's production. The season simulation now draws a backup quarterback around the share that puts him at `-2.03 + 0.233 x his own level + 0.756 x his team's implied points` (`futures.qb_heir_share`, `QB_HEIR`; the line's implied total for this week, 21.5 where none) while his starter is out, with the same spread as before; backs and tight ends are unchanged. Rattler (New Orleans, implied 18.5): about 14.7 while Shough is out, a share of 0.28; the same backup on a 26-point offence would take 0.75 of the gap. On week 13's offline build he dropped out of Yahoo's waiver moves.

### Head-to-head: lineups
Does setting lineups by win chance (the lineup tab's optimiser, `lineup.optimise`: correlated draws against this week's opponent, a lineup that gives up projected points only when it wins more by a margin) win more than starting the best projected players? `scripts/h2h_lineups.py`, on 1,000 replayed 10-team leagues (250 a season, 2022-2025, walk-forward projections, skill positions only): each league played twice from the same draft, one team setting its regular-season lineups each way, everyone else starting the best projected both times (`league_replay.play(chooser=...)`). The optimiser chose a different lineup in 94 of 14,000 team-weeks (0.7%; 9% of leagues), and those changes did not win more: per season, wins 7.051 -> 7.046 (-0.005, standard error 0.005), points -0.25 (0.24), playoff berths 60.8% -> 60.5%, titles 10.3% -> 10.1%, none better in more than 2 of 4 seasons; in the 92 leagues it changed anything, -0.053 wins per changed week (0.054). Nothing measurable either way: on our numbers the best projected lineup is almost always the one that wins most, and the rare departures (a wider range for an underdog, a hedge for a favourite) are worth no more than the noise. The live season agreed (our lineups 855 and 863 points, weeks 4-10, against 830-872 for the platform's, the market's and Sleeper's). Limits: the replay has no defences or kickers, the playoff weeks use projected lineups both ways (the bracket is drawn after the season), and the opponents start their best projected lineup. The lineup tab is kept (it is the same lineup 99% of the time, and it shows the win chance and ranges); the value the decision layer could add is in the moves -- the waiver and trade half of this test, after the regular season.

### Spoiler mode: every game left, defences and kickers this week only
Pricing this week's game only (above) made a starter on bye this week free to drop: ESPN week 13 offered Derrick Henry (Baltimore's bye) and Breece Hall (the Jets' bye) as "toss-up" drops for Chris Rodriguez Jr., Devin Singletary and Austin Ekeler, though both play week 14, the last game left. Spoiler mode now scores the share of the remaining regular-season games won again (`TitleEngine._left_wins`), with your scores from `_my_scores`: after this week your defence and kicker are filled from the wire (streamed, the same for every roster), so a defence is still judged on this week's matchup alone and a held player counts for every game he has left. The page now says "win chance over your games left" (and in the move and drop lines, which had kept "title"). Tests: a starter on bye this week costs win chance to drop; a defence leaves the later weeks unchanged.

### Every recommendation, graded
Nothing recorded what the page recommended, so hit and miss rates did not exist: the week-10 audit graded only the moves you made. Each build now logs, for every team whose tabs it builds (yours, and the other teams' "Viewing as" views, flagged `light` where they run on fewer simulations), every recommendation on them (`roster/rec_log.py`, `results/<profile>/rec_log.parquet`): waiver moves (add, drop, verdict, stated gain and its noise, whether the drop was a toss-up), this week's pickups, a defence or kicker ranked above the one started, and each lineup change from the lineup as set. A team's earlier run on the same day is replaced. Each row carries `p_hit`, the season simulation's own chance that the add (or the player started) outscores the player he replaces over the next three weeks (one for pickups, streams and lineups), so the stated chances are graded too.

`scripts/grade_recommendations.py` (`rec_log.grade`) reads, per team, week and kind, the last run before the players' kickoff (the advice that could still be followed) and scores the points edge of the add over the drop over one week, three weeks and the rest of the season on the league's scoring sheet (missed games and byes count 0, as on a roster; defences and kickers from their scored results). It prints hits and average edge by kind and verdict for your team and the others, the big hits and misses (10+ points either way), the stated chance against how often it happened, and the five biggest hits and misses among waiver moves. It starts with this week's builds, so this season gives a few weeks; with 24 teams logged a week it is about 100 waiver moves a week to grade. Not logged yet: trades (both leagues' deadlines have passed) and waiver plans.

### Sanity checks on every recommendation
One rule for each kind of mistake caught by hand this season (`roster/sanity.py`), applied to every team's tabs before the page is written: a drop whose season value is 4+ a game above the add's, both skill players and the drop not hurt (the bye-week drop that read as free); a third quarterback (more than the league can start, plus one); a claim-now add who is out for the season (an IR stash is the point of one, so exempt); a pickup that starts a player who is out or on bye; an add already on a roster; a drop you do not have. A move or plan that breaks one is held back, a drop option that breaks one comes off its card, and each is logged with its rule in `results/<profile>/sanity_log.parquet`; your page says how many were held back. The lineup is logged, not changed. First real build (week 13): three held back, all third quarterbacks (ESPN: Milton and Rattler for Cameron, with Ward and Darnold held and one QB slot; Yahoo: Herbert for Washington, with Darnold and Stafford held). Not covered: a defence ranked differently on two tabs (the tabs read one ranking) and injury tags that disagree across platforms (only the platform's tag is read). The 4-point margin is a first guess; the held-back log shows if it is too tight.

### A higher bar for drops the market rates: tested, not adopted
The idea: a bad drop is permanent and hands a rival the player, and our season values lose to the expert consensus on their own, so when the market rates the drop well above the add, ask for a bigger gain. Tested on every real add/drop pair between consecutive week-end rosters in both leagues from week 7 (when the values decisions use were first logged), all 24 teams, skill positions (`scripts/drop_bar_probe.py`; 118 pairs, 105 with both values; the market's view is platform-wide % rostered, since the FantasyPros consensus stays on the runner and is already blended into the values at 0.55). Points a week afterwards, add less drop:

| horizon | n | per point of our value gap | per 100 points of % rostered gap |
|---|---|---|---|
| next 3 weeks | 45 | +0.43 +- 0.19 | +0.96 +- 2.90 |
| rest of season (to week 12) | 85 | +0.45 +- 0.21 | +0.96 +- 2.81 |

The market's gap adds nothing beyond ours (and points the wrong way for the rule). Where our value favoured the add and the market rated the drop 20+ points higher, the add beat the drop in 4 of 4 and 5 of 5. What the market's view does predict is who picks the drop up: a rival held him within two weeks 28% of the time (13% otherwise), which the title engine already prices (rivals on the wire). The biggest drop regrets (Carnell Tate, Ollie Gordon II, Jalen Coker) were drops our values also rated above the add -- what the new sanity checks hold back at a 4-point gap. Two things to come back to: our value gap turned into about half as many points (slope 0.45), which reads as overconfident gaps but is confounded here (managers' own moves, drops often hurt, intercept +3.6); and the sample is far too small to rule out a small effect. Both go to the waiver head-to-head after week 14 (thousands of replayed moves, with a drop bar as one arm), and the recommendation log now grades the drops the page itself suggests.

### The news, read by a language model (shadow mode)
The phrase parser (`news.timelines`) reads a return time only where the news uses a phrase it knows ("expected to miss 4-6 weeks", "season-ending"); "out indefinitely", "at least four games", "after the bye" and the like are skipped, and five timelines this season were set by hand (`roster.manual_timelines`; Drake Maye was read as returning). `data/news_llm.py` reads the same ESPN player feed (RotoWire blurbs and ESPN headlines, never FantasyPros text) for the same players, plus anyone questionable, with Claude (`claude-opus-5-5` at low effort, structured output, server-side refusal fallback), given today's date, the NFL week and his team's remaining schedule, and asks: does he play this week, the earliest and latest week he is back, season over, out with no timetable, and the sentence it rests on. Shadow mode: nothing in the model reads it. Both readings are logged side by side (`results/<profile>/news_llm_log.parquet`) and `scripts/grade_news_llm.py` grades them against the week each player next played (coverage, right inside the range, weeks off), and "plays this week" against the platform's tag. It replaces the parser and the hand-set timelines only if it is better there. Answers are cached by the news they read, so an unchanged story is not asked again; at most 40 new asks a league a run (`roster.news_llm`). Runs only where the `ANTHROPIC_API_KEY` Actions secret is set; without it, nothing happens. Cost at Opus prices: about 1.6 cents a new story; `model: claude-haiku-5-5` would be about 40 times cheaper if the grade shows it reads as well.

### An archive of real leagues (Sleeper)
The waiver and trade decisions are tested on leagues we simulate (drafts and every manager's moves played by a rule), and checked on 24 real teams. Sleeper's read-only API (no key) keeps whole past seasons of real leagues: settings, weekly lineups and points, every waiver claim, add, drop and trade with its week and FAAB bid, the draft, and the playoff bracket. `data/sleeper_archive.py` walks out from one seed (the seed's leagues, the managers in them, their leagues, breadth first, per season), keeps finished redraft leagues of 8-14 teams with no defensive players, and writes five tables (`leagues`, `teams`, `weeks`, `moves`, `drafts`). It keeps no usernames, display names, team names or Sleeper ids (a league id leads back to its members); managers, leagues and transactions are salted hashes, with the salt drawn per crawl and never saved: a manager's key is the same across the leagues and seasons of one crawl and means nothing outside it. Paced at 8 requests a second (Sleeper asks for under 1,000 a minute). It runs as its own workflow (`sleeper-archive`, its own concurrency group, so it never holds up a refresh); the sandbox cannot reach Sleeper. The seed comes from the `SLEEPER_SEED` secret (or the run's input) and is masked; the log carries aggregates only, the tables are a run artifact. Uses, once the probe shows the data is there: who was really on the wire each week and when the big pickups were claimed (the breakout audit had to guess what was rostered); how hard managers chase a breakout (`CLAIM_INTEREST`, assumed today); trades, and P(playoffs) and P(title), graded on thousands of real seasons; and whether the same managers keep winning, and what they do differently.
First probe (50 leagues a season, 2022-2025, 18 minutes, 8,035 calls, none failed): starting from 23 managers reached through a 2019 league, 200 leagues kept (181 keeper or dynasty, 29 the wrong size, 18 best ball, 2 with defensive players left out); every kept league has 17 weeks of lineups and points, 234-340 adds a league (about 40% by waiver claim), trades in 64-82% of leagues, the champion in 90-96%; 1,354 managers, 463 in two or more seasons and 190 in three or more. The sample is the seed's neighbourhood (half-PPR 46-88% of leagues), not a random draw; a bigger crawl spreads it. A run can keep its tables as a public GitHub release (`release` input): with no names and no Sleeper ids in them.
First full crawl (500 leagues a season, 3 hours, 80,470 calls, none failed; release `sleeper-archive-20261205-47434258505`): three in four kept leagues were one mass-produced format -- 12 teams, half-PPR, no kicker, $100 FAAB, two games a week over 18 weeks (36 a team) and no playoffs, Sleeper's own public leagues -- which is why only 20-25% had a champion and 80% of adds were claims. Leagues with no playoff week are now left out ("no playoffs"). The 473 ordinary leagues in that release (101-129 a season) read like the probe: champion known 96%, half-PPR 61% and PPR 36%, FAAB 72%, trades in 66%, 2,593 managers (930 in two or more seasons, 620 in three or more). A second crawl with the filter is the archive to use.
The shadow reader now runs a list of models over the same news (`roster.news_llm.models`: Claude Opus 5.5, Sonnet 5.5 and Haiku 5.5, all at low effort), one log row per player per model, each cached separately, and `scripts/grade_news_llm.py` grades the parser and every model on its own rows (and each model's "plays this week" against the platform's tag). Haiku has no server-side refusal fallback, so it is asked without one. A cheaper model replaces Opus only if it reads as well on enough settled players; the switch is `models` order in config.yaml (the first is the one the model would use). Per new story about 1.6 cents (Opus), 0.8 (Sonnet), 0.04 (Haiku).
Second full crawl, with the playoffs filter (release `sleeper-archive-20261205-47459039297`; 3 hours 18 minutes, 93,702 calls, none failed): 7,220 leagues of the 17,000 looked at were the no-playoff public format, 6,710 keeper or dynasty, 849 best ball; 2,000 kept (500 a season, 2022-2025), 22,578 team-seasons, 366,414 team-weeks of lineups and points, 896,932 add/drop/trade rows, 341,976 draft picks. Champion known 92-96%, trades in 65-77% of leagues, 63-69% PPR, 18-28% superflex, FAAB 54-60%, 12,726 managers (2,791 in two or more seasons, 1,101 in three or more). Checked: no duplicate leagues, no playoff-less leagues, and no Sleeper ids (the all-digit 16-character values are salted hashes that happen to have no letters). This is the archive to use; the first release (473 ordinary leagues among public-format ones) stays up.

### How hard managers chase a breakout
The title engine priced "wait and claim him if he breaks out" (and the cost of a rival landing him) on an assumption: each active rival claims any one breakout with chance 0.35 (`CLAIM_INTEREST`), so in an active 12-team league somebody takes him about 89% of the time. Failed claims are never published, but whether a breakout was on *someone's* roster the next week is exactly "at least one manager claimed him", and the Sleeper archive has it for 2,000 real leagues (`scripts/fit_breakout_chase.py`, run by the `sleeper-analysis` workflow; nflverse weekly points on each league's own scoring). A breakout: a QB/RB/WR/TE on no roster who scored 20+ from under 8 a game, with two or more earlier games that season. Of 11,322, 35% were on a roster the next week (the old assumption: 88%) and 43% within two -- backs 50%, receivers 44%, tight ends 30%, quarterbacks 9%. Stricter definitions agree: 25+ points 42%; 20+ two weeks running while still unrostered 47% (653); a role jump (12+ carries and targets twice from under 7) 42% (40). Your leagues, 2026 weeks 3-12, the same 20+ event: ESPN 56% of 18, Yahoo 38% of 13, quarterbacks 0 of 10. Fitting `1 - (1 - c * activity) ** teams` by position, held out by season (log loss against the old 0.35): QB 0.01 (better in 4 of 4), RB 0.12 (3 of 4), WR 0.09 (4 of 4), TE 0.06 (3 of 4); all positions 0.07. These are now `CLAIM_INTEREST_BY_POS` (0.07 elsewhere) and `_claimant` draws each rival's claim at the breakout's position. So a wait-and-claim is worth more than it was and blocking a rival less, most of all at quarterback; the page says how many rivals chase. Limits: "taken" counts only next week's rosters (a claim and a quick drop is missed), Sleeper's managers may be less active than yours (your ESPN league is the busier one), and the event is one or two big weeks, not the engine's own simulated breakout.
The "Try a pickup" table prices every pairing on purpose, so a third quarterback is flagged there, not held back: the row says "third quarterback: worth it only if a starter is out" (`add_drop._flag`, the same rule as the sanity checks). It came up with Spencer Rattler at +0.8 title points on Yahoo (Darnold, Stafford questionable, Shough on IR) -- within one or two of that table's noise, and the best of many pairings on one simulation, which the table does not check again.

### "Try a lineup" counts the late swap, like the recommendation
The box scored a lineup on the stored draws with a questionable starter who sat scoring 0, while the recommended lineup's P(win) counts putting a bench player in for him at inactives (`lineup._swap_totals`). So the same lineup read lower in the box (Let Kevin Cook, week 13: 49.5% against 53%, with DeVonta Smith questionable). The box now gets each questionable player's sit draws and, per slot, the roster players who could cover him (eligible, not locked or on IR, game not yet started by his inactives), and adds the first one not already starting or covering -- the same rule as `swap_plan`, without the free-agent covers and flex reshuffles, which it says. Its "vs best P(win)" baseline is scored the same way. A test runs the box's own script in node and matches it to the draws scored in Python (0.483 before, 0.655 after, on a 50% questionable starter with a 9-point bench cover).

### Weather and skill players, by kind of weather (ten seasons of recorded weather)
"Weather and skill players: tested, no" rested on four seasons of archived forecasts, about 37 rain games and one wind threshold. `scripts/grade_weather_bins.py` uses what was recorded at every outdoor or open-roof game, 2016-2025 (1,878 games: nflverse's kickoff wind and temperature, and the play-by-play's weather line for rain, snow and missing wind), in bins: wind 15-19 mph (159 games), 20+ (42), rain (123), snow (22), below freezing (88). Players averaging 6+ over their last five games. Points beyond the betting line (residual on trailing average, after the team's implied total), held out by season over ten seasons:

| | rain | wind 15-19 | wind 20+ | snow | freezing | MAE | seasons better |
|---|---|---|---|---|---|---|---|
| QB | -2.07 | -1.50 | -0.97 | -0.65 | -1.49 | 6.587 -> 6.567 | 8 of 10 |
| WR | -1.28 | -0.73 | -0.64 | -0.72 | -0.59 | 6.111 -> 6.107 | 8 of 10 |
| TE | -1.11 | -0.77 | -1.90 | -0.99 | -0.62 | 5.306 -> 5.288 | 10 of 10 |
| RB | -0.62 | -0.48 | +0.61 | +0.85 | +0.19 | 6.124 -> 6.125 | 4 of 10 |

Teams do run more (20+ mph wind: -2.6 passes, +2.2 runs a game; rain -1.8/+1.8; snow -4.8/+2.9, against 36.5 and 25.8 in calm dry games) but the backs' points do not rise. So the earlier "no" was too small a sample for passers and pass-catchers: bad weather costs a QB 1-2 points, a WR or TE about 1, beyond what the game total prices; backs nothing either way. The whole-season gain is small (few games), the gain in the games it touches is not. Not yet in the projections: the test used recorded weather, production would use the forecast (a weaker signal), so the next step is a held-out test of a forecast-based adjustment for QB/WR/TE in the weekly number.

### Weather in the weekly projection
After "Weather and skill players, by kind of weather": does it hold on our model's own weekly number, and on a forecast? `scripts/fit_weather_factors.py` on the 2022-2025 walk-forward replay (14,774 played player-weeks projected at 3+): per kind of weather, the multiplier is (points / projection in that weather) over the same in calm dry outdoor games, shrunk toward 1 by 150 player-games, fitted on three seasons and scored on the fourth.

- **One multiplier a position and kind (20 numbers)**: bad-weather RMSE 6.542 -> 6.531, 3 of 4 seasons, but QB and WR only 2 of 4: too many numbers for four seasons.
- **One multiplier a kind, every position, wind 15+ merged (`--pooled`)**: 6.542 -> 6.521, 3 of 4 (2025 worse); RB 3 of 4, WR 3 of 4, TE 4 of 4, QB 2 of 4. Rain 0.90, wind 0.947; snow 0.999 and freezing 1.004, so those two are dropped. The line scaling already carries part of the weather, which is why this is smaller than the screening test's effect.
- **Backs apart from pass-catchers (`--groups`)**: the split shows the expected gap (rain 0.945 against 0.901, wind 0.987 against 0.937) but predicts worse (6.542 -> 6.539, 2 of 4), and backs in rain were predicted best with the shared 0.90. So no separate number for backs: on our number, weather is a tiebreaker between a back and a receiver, not an edge.
- **On the forecast as issued** (Open-Meteo's archive, fetched on the runner by `scripts/fetch_weather_forecasts.py`; 496 of 736 outdoor games had one; rain = 1+ mm over the four kickoff hours above 34F, wind = 15+ mph), multipliers fitted on the other seasons' recorded weather: bad-weather RMSE 6.448 -> 6.433, 3 of 4 seasons (2025: 6.439 -> 6.445), every position better on average (QB 7.255 -> 7.246, RB 6.813 -> 6.795, WR 6.324 -> 6.305, TE 5.249 -> 5.242).

Adopted (`roster/weather_skill.py`, `roster.weather_skill` in config.yaml): for an outdoor or open-roof game starting within two days, a rain forecast multiplies our model's weekly number for QB/RB/WR/TE on both teams by 0.90 and a 15+ mph wind forecast by 0.947 (both: 0.852), with a line on the player's card. Only the model's number moves; the props, the consensus and Sleeper already know the forecast and are blended in after. Not applied earlier in the week (the archive tested holds near-kickoff forecasts). A small gain: about 0.015 RMSE in the games it touches.

### An "out" belongs to the name just before it
Week 13, ESPN: Devin Singletary was set OUT "ahead of the platform" (projection 0) from a RotoWire headline about Cam Skattebo being ruled out ("Singletary figures to handle a large workload ... after Cam Skattebo ... was ruled out"). The guard against another player's news only knew "Name (injury) ruled out"; a name without the bracket was read as the subject's. Now an "out" whose nearest name before it (past a bracketed injury and "is/was/has been") is someone else's is that player's news (`news._someone_else`). The shadow language-model readers had all read the same item as "plays this week: yes".

### Pickups are evaluated in the free-agent list
"Evaluate a pickup" was two unsorted menus (every simulated free agent, then every player of yours) in the trade evaluator, apart from the free-agent list that already searches, filters by position and sorts. Now each free agent's row in the list, priced ahead or not, opens to "or try him for any of your players": your skill players as buttons, least valuable first; one tap prices that pickup with the trade evaluator's season simulation (`StreamerTrade.evaluatePickup`, unchanged), title, playoffs and this week, under the lines priced ahead. The list reads the evaluator's data from the page, only when it is the same team's (`add_drop` now carries the team and every free agent's id), and says so when a free agent is not in the simulation. The trade evaluator lost its pickup menus; once trading has closed it renders no box at all, only its data. Checked in Chromium on a page built from the test league: the browser's figures match `trade_eval.evaluate_pickup` (title 30.2% -> 20.6%, playoffs 59.1% -> 44.2%) and the console is clean.

### A week the platform has not counted is no score
The forecast grader read week 13 as every team scoring 0: the week 14 snapshot's points-for equalled week 13's (the platform had not counted those games), so the difference was zero and graded as a real score, adding about +118 points of miss to each team's average (+65 overall). `odds_log.week_scores` now leaves out any team whose total did not move; the grade returns to the pre-week-13 numbers (ESPN +2.7, Yahoo +8.5 miss; sd of miss/sd 1.04 and 0.85). Open: why ESPN's points-for did not move for week 13 in the snapshots taken Monday night and Tuesday morning, which should be checked before week 14's grade is read.

### Betting record after week 13 (not yet a verdict)
`settle` against `results/prop_lines.parquet` (the page's own call): model leans 777-746, -25.6 units, but only 31% beat the closing price; market leans 120-127, -9.9 units, 51% beat the close; strong leans 133-89, +38.2 units on 222 settled, 37% beat the close; strong leans forward from 25 November 45-30, +12.4 units on 75 settled. The strong-lean trial needs about 150 settled and a closing-line test, both still short; its record is good but its closing-line hit rate is below half, so it stays a trial.

### Clinched with a week to play: what the bye, each seed and each week are worth
Yahoo, after week 13: 9-4, third on points among three 9-4 teams, a playoff place clinched, one regular-season week left. Should the model change what it maximises? `scripts/seed_report.py` (the league prepared as the page build does, offline; 20,000 simulated seasons):

- **Where it stands.** Title 20.5%, bye 27.8%; seed 1 or 2 28%, seed 3 63%, seed 4 9%. Week 14 against CMOM: 80% to win; a win leaves the bye at 35%, a loss at 0. The game flipped in every season with all else as it fell: title 16.6% lost, 21.4% won (+4.8 points). Given a win, the bye is 99% if CMoney beats Dak Around & Find Out and 15% if not (that 15% is Near Ja'marr losing to PaceCar and being passed on points, 5.4 behind them).
- **What a seed is worth** (placed at each seed, the others in the order they finished): seed 1 29.0%, seed 2 29.8%, seed 3 17.6%, seed 4 18.2%, seed 5 18.2%, seed 6 19.0%. The bye is about 12 points of title odds; third against fourth is nothing (third is, if anything, the harder draw: Macky, 7-6 with the league's second-most points, as the sixth seed 63% of the time). So there is nothing to manage but winning, and no case for a softer landing.
- **What a point is worth, by week.** Five more points this week: title +0.24 (of which the points tiebreak is 0.03); in week 15 +1.08, week 16 +1.95, week 17 +1.99. A projected point in weeks 16-17 is worth about eight of this week's and two of week 15's.

So the objective is right as it is: the title engine prices every move in title odds on the simulated bracket (seeds, byes, reseeding, points as the standings tiebreak), which already knows this week counts only through the bye; and the lineup's P(win) is the right target (this week the tiebreak is an eighth of a point's value; in an elimination week P(win) is the objective). What does need to change is around it:

1. **Rivals in the playoffs.** `claim_odds` and the waiver order count all 13 rivals alike. On 1,865 real leagues (`scripts/playoff_activity.py`, the Sleeper archive) teams that miss the playoffs make 1.27 pickups a team-week early on, 0.80 in the last three regular-season weeks and 0.21 in the playoff weeks (a pickup in 12% of team-weeks); playoff teams 1.45, 1.18 and 0.85. In the playoff weeks the competition for a claim is the other playoff teams.
2. **What a clinched team is shown.** The path card exists only for a team trying to get in. A clinched team needs the bye odds, what has to happen for it, the title odds by seed, and each week's worth.
3. **Blocking the opponent** in an elimination week: the free agents that most raise *his* win chance against you, against what holding one costs you (often nothing: a bench player who never starts in the playoff weeks).
4. **A finished week the platform has not counted** is simulated (with a note) until the standings catch up; at the week 14-15 turn that leaves the bracket uncertain on the page for a few hours when the scores already settle it.

## Seeding card and playoff units weighted by week (week 14, 2026)

Once a team is in (P(playoffs) at least 99%) with regular-season games left,
the Season tab shows "Your seed": seed and bye odds; each remaining game
flipped with everything else as it fell (bye and title odds if won and if
lost); title odds with the team placed at each seed and the others in the
order they finished; the likely first-round opponents without a bye; and what
five more points are worth in each remaining week (`SeasonModel.seeding`,
`SeasonModel.week_values`). On the Yahoo team after week 13 (20,000 seasons)
those week values were +0.24, +1.08, +1.95 and +1.99 points of title odds for
weeks 14-17: a point in week 16 or 17 is worth about twice one in week 15,
which counts for nothing in the seasons with a bye.

Free-agent defences and kickers held for the playoffs were picked by a flat
average of the playoff weeks. They are now picked by those week values
(`TitleEngine._rank_units`): the best few by the weighted level, plus the best
for each of the two most valuable weeks, so a unit that is only good in week
17 is still priced. The D/ST & K tab gains a table of each unit's projected
points by playoff week, yours first, each week's best on the wire in bold
(`TitleEngine.unit_table`), shown from the same point the units are held.
Weeks with no positive value fall back to the flat average. Not graded: the
pricing itself is unchanged, only which units reach it and the order shown.

## Live rivals: claim rates by phase and playoff status (week 14, 2026)

Every rival used to claim a breakout at the same rate all season. On 1,865
real Sleeper leagues (`scripts/playoff_activity.py`) teams that miss the
playoffs make 1.27 pickups a team-week early, 0.80 in the last three
regular-season weeks and 0.21 in the playoff weeks; teams that make them
1.45, 1.18 and 0.85. Each rival's claim rate is now scaled by his phase's
rate over the league's early-season average (`PICKUPS_BY_PHASE`), his group
set by whether he makes the playoffs in each simulated season, and the phase
by the week he would claim (the breakout's next week; this week's waivers for
a claim now). It applies to the rival who lands a breakout you pass on
(`_claimant`), to "chance another manager claims him this week"
(`claim_odds`; the league's fitted rate is kept exact in the early season and
scaled from there), and so to what your waiver priority is worth. On the
Yahoo team in week 14, Jacoby Brissett's claim risk went from 12% to 9% and
the priority cost from 0.1 to 0.0 points of title odds; the moves and their
order did not change. Not graded on its own: the rates are measured, and the
waiver head-to-head after week 14 covers the claim model as a whole.

## Blocks this week (week 14, 2026)

A pickup used to be priced on your roster alone: holding a free agent so a
rival cannot start him earned nothing, apart from a breakout a rival would
claim. `TitleEngine.blocks` prices that. The rivals: your opponent, and in the
regular season every team whose result this week moves your title odds by at
least half a point (`BLOCK_MIN_SWING`; his game flipped with everything else
as it fell). For each, the free agents who would most raise his lineup's
projection this week (`BLOCKS_EACH`, at least `BLOCK_MIN_GAIN` points) are
simulated with the season and scored on his roster for this week only. The
block is worth the chance he adds someone this week (his activity, the claim
rate for a starter, how live he is) times what his getting the player costs
you over his next-best pickup, on the same seasons. A waiver claim ahead of
yours in the order blocks nothing. With the best drop it is a card on the
Waivers tab only when the block and the whole move each clear twice their
noise; otherwise the card lists what was screened.

The simulation already lets every team stream a fill-in from the wire (its
second-best free agent at a position, the best defence and kicker with a
streaming premium), so a pickup counts only for what he adds over that:
kickers and most defences add almost nothing, and two similar free agents
cancel. On the Yahoo team in week 14 the rivals were CMOM (your opponent),
Dak Around (title odds 27.1% if they lose, 17.9% if they win), Near Ja'marr
and I'M FREE OF BO NIX; no block cleared the noise -- Dak Around's best
pickups, the Seahawks and Browns defences, cost you nothing measurable.
Not graded: the parts (the season simulation, the claim rates) are.

## Cameo games for a new starter (week 14, 2026)

The volume model reads every game a player appears in as a game of his role,
so a quarterback's kneel-downs, mop-up drives and relief appearances halved a
new starter's projection: Anthony Richardson, IND's starter after Daniel Jones
was released, was projected for 115 passing yards off two one-carry cameos
and one start. Now, for the quarterback in line to start this week (news,
then the depth chart: `qb_change.this_weeks_starters`), his games where he
was not his team's leading passer are left out (`qb_change.cameo_games`,
config `roster.qb_change.drop_cameos`), for the model and for the
comparisons with similar past weeks alike. Replayed 2022-2025, weeks 3-18,
on the 742 starter-weeks with a cameo among the games read
(`scripts/fit_qb_cameos.py`), with the comparisons blended in at 80% as
production does:

| | RMSE | MAE | bias |
|---|---|---|---|
| as before | 7.404 | 5.908 | -1.55 |
| cameos out of the model only | 7.344 | 5.869 | -1.30 |
| cameos out of the model and comparisons | **7.198** | **5.776** | **-0.67** |

Better on both measures in all four seasons (RMSE 2022 7.08 -> 6.94, 2023
7.21 -> 7.03, 2024 7.53 -> 7.29, 2025 7.66 -> 7.42); the gain is largest with
two or more cameos. The "next man up" bump needs no change: it is the gap
between the missing starter's volume and the heir's, so it shrinks when the
heir is already projected on his starts. Week 14 on Yahoo: Richardson 13.2
-> 16.9 (season value 11.5 -> 17.7), Spencer Rattler 12.1 -> 17.2, Jacoby
Brissett unchanged at 18.4. Quarterbacks only: other positions have no
clean "start" in the box score (snap shares would be the test).

## Drops chosen under the third-quarterback rule (week 14, 2026)

The sanity check holds back a move that leaves more active quarterbacks than
the league can start plus one, but the engine chose drops without that rule:
Anthony Richardson's best move was priced with Ty Johnson as the drop
(keeping Stafford and Darnold), the check held it back, and his card
vanished -- while the waiver plans, which had priced the same single move,
still quoted it as "best single move 22.3%". Drops are now chosen under the
check's rule (`title_moves.drop_limits`: quarterbacks capped at the starting
spots plus one, in the waiver moves, this week's pickups and the plans), so a
quarterback added beyond that replaces a quarterback. On the same snapshot
Richardson now leads the list (+2.0, drop Darnold or Stafford, a toss-up)
and nothing is held back.

## Playoff-week quarterbacks (week 14, 2026)

A quarterback-heavy team streams the position, so the Waivers tab gains the
same table the D/ST & K tab has (`TitleEngine.unit_table(positions=("QB",))`,
`report.qb_table`): your active quarterbacks and the best free agents (not on
a reserve list) by projected points for each playoff week -- season level
times that week's schedule -- with each week's best on the wire in bold, and a
weighted column by what a point in each week is worth to your title odds
(`SeasonModel.week_values`). Shown while the playoff weeks are still ahead and
the team can make the playoffs. The page reads the same schedule factors as
the cards (game total and opponent, most heavily for quarterbacks).

Position check behind it, on our own projections, 2022-2025 weeks 3-17, the
fantasy-relevant starters at each position: quarterbacks miss by 48% of their
points (running backs 60%, receivers 62%, tight ends 67%) and bust under half
their projection 15% of the time (22-25% elsewhere), but picking the higher of
two quarterbacks is no easier than for backs (start/sit 61.5% against 62.9%
at running back, 60.4% receiver, 59.1% tight end): the position is bunched.
So the order of streamers two or three weeks out is the useful part; the gaps
are not.

## A dropped player's next team (week 14, 2026)

A player you drop who is better than the wire at his position goes back on
it, and a rival who takes him costs you; the engine counted that for backs,
receivers, tight ends and quarterbacks at the breakout-chase rate per rival
(`CLAIM_INTEREST_BY_POS`), and for defences and kickers not at all. Measured
on 405,187 drops in 2,000 Sleeper leagues, 2022-2025
(`scripts/fit_drop_claims.py`): another team had him for that week's or the
next week's games 18-22% of the time at every position (defences 22%,
kickers 18%), rising with how widely he was rostered across the archive's
leagues that week (backs from 10% when under 5% rostered to 25% when over
75%; kickers 5% to 31%), and about half as often in the playoff weeks. The
old rates said 60% or more for a back or receiver in a 14-team league, 7%
for a quarterback, nobody for a defence or kicker. A logistic curve in the
share rostered, per position, beat both the old rates and a flat rate in all
four held-out seasons (a flat rate in 3 of 4 for backs).

Now (`roster.drop_claims`, `TitleEngine._drop_claimant`): the chance anyone
takes a dropped player is that curve at his platform "% rostered", shared
among the rivals by how live each is (the early-season total matched to the
curve, then each rival scaled by phase and playoff status, as in "Live
rivals"); the best waiver priority among them gets him. A defence or kicker
counts when he beats what a team streams from the wire (the best free agent
times the streaming premium). The card says so when it matters: "{drop} back
on the wire: a rival takes him in X% of seasons (most often Y), which costs
you Z -- counted in the number above". Who takes him is still by waiver
order, not by who most needs him: the archive has no projections to tell a
team's need.

### Star or backup: the same drop is not the same claim

The curve above reads only position and share rostered, so a healthy Josh
Allen dropped read about 26% to be taken -- the top of the quarterback
curve. Rerun with each dropped skill player's form (points a game so far,
ranked inside the league's starting spots, from nflverse) and whether he
played the week before: of 108,128 drops with a record, healthy starters were
taken 20-25% of the time against 12-17% for the rest, and even healthy top-
quarter starters only 25-31%. That is not a star on the wire: a star who
played last week and was dropped had almost always just been hurt in that
game, and the archive has no injury tags to say so; a healthy star is all
but never dropped, so it cannot be measured. Adopted: for quarterbacks, the
curve with starter and health terms (`roster.drop_claims_multi`, held out
better in 3 of 4 seasons; for backs, receivers and tight ends it was not:
2, 2 and 1 of 4, so their curve stays on ownership alone). And, stated as an
assumption since it cannot be measured: a player you drop who is healthy and
would clearly start for a rival (the claim-odds rule: 1.5 points a game over
his starter there) is claimed by that rival as a pickup who starts for him
would be (`CLAIM_IF_STARTS` times his activity and liveness), on top of the
curve -- so a healthy star goes to a team that needs him in nearly every
season, and a backup only at the measured rate. Live, health is the
platform's tag, which the archive lacked.

### Not for defences and kickers

The catch-up weight is fitted on skill players (the skill log) but was applied
to every player, so a defence's or kicker's number was pulled toward Yahoo's
too: the Seahawks read 11.0 on the D/ST & K tab (the ranking) and 9.8 in the
lineup (61.5% of the way to Yahoo's 9.0). Graded on Yahoo 2026 weeks 3-13 --
our ranking's number, Yahoo's from the week's saved snapshot, the points
scored -- held out by week:

| | ours | with the 0.615 step | fitted weight | Yahoo alone |
|---|---|---|---|---|
| D/ST (152) | 5.066 | 5.129 (better 5 of 11 weeks) | 0 in 10 of 11 folds | 5.204 |
| K (142) | 4.687 | 4.745 (3 of 11) | 0 in every fold | 4.794 |

The step now leaves defences and kickers alone, so the lineup, P(win) and the
D/ST & K tab read one number.

## Projection audit, week 14 (2026)

Every logged projection this season graded against the points scored, each
league on its own sheet, a player with no box score counted as 0 when his team
played (Yahoo from week 9: its 6-point passing touchdown reached the history
in week 8, and before it every Yahoo quarterback number was 2-3 points low --
fixed then, and it reads correctly now: Yahoo less ESPN on the same
quarterback-weeks +3.0 to +3.5 at every stage, against +3.55 scored). The log's
``projection`` column is our number before the market blend; the final number
is ``blended_projection``.

**Fixed: backup quarterbacks projected as starters.** A quarterback with no
recent start was projected from his old games as if he starts: Carson Wentz
13.7, Tanner McKee 13.3, Jacoby Brissett 13.7, Anthony Richardson 12.8 (week
9, behind Daniel Jones), none of whom took a snap -- shown on the free-agent
list as streamers. ESPN projects a backup 0 and we read that as "sits"; Yahoo
gives a backup no number at all, so nothing corrected the model. The books
post passing props for every quarterback they expect to start: of untagged
quarterbacks in a game with props, 98% of those with a line started, 8-12% of
those without. Now (`vegas.backup_quarterbacks`): a quarterback with no prop
line while his team's game is priced, not named to start in the news, not
first on the depth chart and untagged keeps `BACKUP_QB_SHARE` (0.35) of his
final number this week -- what 26 such quarterback-weeks delivered (220.6
projected, 76.3 scored, a few in a muddled depth chart started). Fitted on one
league and scored on the other: RMSE 10.21 -> 6.35 (Yahoo), 6.89 -> 5.66
(ESPN). His season value is unchanged.

**Fixed: a quarterback's rushing line read on a running back's shape.** The
prop-line-to-mean conversion (`prop_shape.json`) pooled every position, so a
5.5-yard quarterback line took the 7-yard breakaway tail of backs at 15 a
game: 2026's converted quarterback rushing ran 19.7 a game against 13.8
scored (223 player-weeks, 5.9 standard errors), most of the market's 1-point
quarterback overshoot. A quarterback-only shape (`rushing_yards@QB`, fitted
2021-2025 by `scripts/fit_prop_shape.py`) is read for quarterbacks: held out
on 2024-2025 bias +2.38 -> +0.68 yards; on 2026's posted lines, which it never
saw, bias -4.97 -> -2.84, RMSE 16.00 -> 15.42, better in 6 of 6 weeks. The
betting board's line centring still reads the pooled shape for quarterback
rushing props (`betting.center`); its bets are not recommended until the
trial passes, and it is noted for that review.

**Checked, no change:**
- Untagged players overall: -0.09 (ESPN), backs and receivers within 0.2 of
  scored in both leagues; out, IR and doubtful players correctly at 0.
- Tight ends ran 1.0-1.5 under their numbers in weeks 9-13 in both leagues,
  and the books' lines missed by as much (-1.7 to -1.9); weeks 1-8 were on.
  A league-wide cold stretch, not a pipeline error.
- Anytime-touchdown prices, the 4% one-sided margin: still about 6% high
  overall (backs 10-15%), but a refitted margin was better in only 3 of 6
  held-out weeks: not adopted.
- Defence and kicker rankings: every bias within about one standard error
  (ESPN's early defence gap is the November sack-scoring fix).
- Every weekly number on the page reads the same final projection; the big
  defence cards read the rankings, equal to it now that defences and kickers
  are not blended.
- Questionable players who played beat their number by 0.5-0.6 (about 1.5-2
  standard errors): the chance-to-play discount may be slightly heavy; left
  for the play-odds grading.

## When the projections and the lines missed together (week 14, 2026)

Asked: the misses our projections shared with the betting lines (tight ends,
weeks 9-13) -- could they have been predicted, what went with them, and has
the market missed the same way before?

**What it was not.** Not games going under: 2026 games ran 1.35 points over
their closing totals in weeks 9-13, as in weeks 1-8 (+1.0). Not quarterback
changes: tight ends whose starter had not changed missed by as much (-1.82)
as those with a new one (-1.81). It was broad: 63% of tight-end weeks
projected 5+ came in under their number (53% in weeks 1-8), the ten biggest
misses (Kraft, Gesicki, LaPorta, Warren, Loveland, Pitts...) 79% of the total.

**Could it have been predicted? No.** On our 2022-2025 replay a position's
miss over the last 1-3 weeks barely relates to its miss the next week
(correlation -0.01 and +0.07); carrying it forward helped 3 of 4 held-out
seasons by under 0.01 RMSE and hurt the fourth. Stretches like it happen most
seasons, at a different position each time (tight ends weeks 9-13 2022
-1.58, receivers 2025 -1.09, quarterbacks 2025 -1.41), and none repeats by
calendar.

**Part of it was ours.** The books' tight-end receiving lines were right
(overs 51%); our line-to-mean conversion adds a receiver's long-catch tail to
every line. That is right for tight ends in history (2024-2025 held out:
+0.54), so 2026's shortfall is this season's tight ends, not the conversion.
For backs it is not right: a back-only receiving shape (`receiving_yards@RB`)
held out on 2024-2025 (bias +1.51 -> -0.18 yards, bucket miss 1.51 -> 1.22)
and on 2026's posted lines it never saw (-1.75 -> -0.16, better in 6 of 6
weeks), and is adopted. Tight-end and receiver shapes were not (worse on one
of the two tests each).

**Where the market itself misses.** The 2026 prop market is calibrated:
2,706 settled props, overs 49.4% against 49.5% implied, no stat beyond 1.6
standard errors -- no general over-shading to lean against. On game totals
2010-2025 (4,134 games, closing lines), nothing known before kickoff held in
both eras -- divisional games, short rest, primetime, the stage of the season
and the size of the total or spread all flip -- except moderate wind:
outdoor games with 10-19 mph went under 55.6% of the time (886 games, z 3.4,
+6% a bet at -110; 12 of 16 seasons over 50%), while the closing total moves
only about a point for it; 20+ mph is priced in full. Two cautions: the wind
is the reading at kickoff, not the forecast a bettor had, and the last two
seasons were the weakest (46%, 52%) -- the market may be closing it. Our
player projections already take wind of 15+ mph down (`weather_skill`, held
out on forecasts); 10-14 mph is not, and would need the forecast test before
it is.

## Moderate wind (week 14, 2026)

**Player projections: 10-14 mph not adopted.** `scripts/fit_weather_factors.py
--pooled --wind10` adds a 10-14 mph bin beside the production ones (rain, wind
15+, snow, freezing), fitted on three seasons of recorded weather and scored on
the fourth with every bin read from the forecast as issued (496 of 736 outdoor
games 2022-2025 have an archived forecast). Fitted on recorded weather it reads
-3.6% (wind 15+ -6.0%, rain -10.6%), but against the production bins on
forecasts it was better in 2 of 4 seasons and worse in 2, mean RMSE 6.8887 ->
6.8888. The forecast at 10-14 mph does not carry what the measured wind does.

**Game totals: a forward trial.** On 2010-2025 closing totals, outdoor games
with 10-19 mph at kickoff went under 55.6% of the time (886 games, z 3.4, 12 of
16 seasons over 50%; the books lower a total about a point for it; 20+ mph is
priced in full) -- on the wind measured at kickoff, which no bettor had, and
weakest in the last two seasons (46%, 52%). Too few games with an archived
forecast (about 200) to settle it backwards, so it is graded forwards
(`game_lines.flag_wind`, `wind_under_log.parquet`): each refresh reads the
forecast for every outdoor game in the next two days (`weather_skill.game_winds`)
and logs the best under on each one at 10-19 mph, once a game, whatever our read
of the price; settled on the final score, with the share of closing totals that
moved toward the under. The betting tab shows it under "Wind unders: on trial"
-- not a recommendation until it wins and beats the close over enough games.

## Settling a finished week from the scoreboard (week 14, 2026)

Both platforms move to the next week right after Monday night's game but leave
the standings -- wins, losses and points for, together -- on the week before
for several hours: at the week 13-14 turn, from about 12:25 AM to 6 AM ET
Tuesday on ESPN and Yahoo alike. The season model saw it (games counted one
short) and played the finished week out at random with a note, so the bracket
and every odds number read as uncertain for those hours when the scores already
settled them. Worse on ESPN: asked for the new week's box scores, `espn_api`
returns the current matchup week's, so the "week 14" snapshot carried the week
13 game -- last week's opponent, its final score (93.78-57.46) as this week's,
and last week's lineup slots.

Now, at sync (`model.settle_lagging_week`): when the standings are exactly one
week behind and every game of that week has both final scores, each result goes
on both teams' records and its points on both totals; the next sync reads the
platform's own standings again, so a week is never counted twice. ESPN: when
its matchup week is behind the week synced, the box scores it returned are last
week's -- they settle that week and are not read as this week's game, whose
opponent comes from the schedule (`espn.settle_from_box_scores`,
`scheduled_opponent_id`). Yahoo: the league page's matchup list for the week
(`/f1/<league>?matchup_week=W`), read by `yahoo_web.league_week_scores` --
checked on the runner against week 13: all 14 teams' scores equal the
points-for Yahoo added when it caught up. A league with a median game is left
to the simulation (its median result is not on the scoreboard). The season
card says when a week was counted this way.

## A dropped starter's slot this week (week 14, 2026)

Sunday at 2:30 PM ET the engine offered "add J.K. Dobbins, drop the Seahawks":
the Seahawks were in the lineup for the 4:25 game, and the only other defence
(Buccaneers) was on the bench with its 1:00 game under way -- it could not be
moved in. The simulation filled the emptied slot from the wire for free (a
second move) and let a bench player whose game had kicked off into the
lineup, so the Seahawks read as worth nothing to drop.

Now, for the week under way: a bench player whose game has kicked off cannot
fill a slot (for every team: `_this_week_is_settled`), and dropping one gives
back nothing this week (his points were never counted); and when your own
moves are priced, a slot your roster cannot fill stays empty this week
instead of taking a free agent (`team_scores(no_wire_now=True)`, read by
`TitleEngine._my_scores`). Your roster as it stands is scored the same way
(`TitleEngine._my_base`, now the baseline in title mode too: before, the
baseline was the simulation's own roster score, which streamed and used
locked bench players, so every move was measured against a slightly
different team). Weeks after this one are streamed from the wire as before.
Before the week's games a hole is still priced at nothing this week -- the
move as written leaves it; a second pickup to fill it is its own move.

## Yahoo standings in the playoffs (week 15, 2026)

Once the playoffs start, Yahoo's league page shows the bracket and drops the
standings table, so the first week-15 sync read one team ("My team", 0-0, 0
points) and every season number on the page broke. Probed on the runner
(`yahoo_web.standings_probe`): the standings tab, `/f1/<league>?lhst=stand`,
still carries the table (14 teams). The sync now reads it whenever the league
page has none.

### News reader: Sonnet dropped from the shadow test (week 15)
First grade of the three models reading the same news (week 13 only; the API credit ran out on Dec 7). "Plays this week" against whether he played: ESPN 189 player-weeks, Opus right 183, Haiku 169, Sonnet 166 (the platform's tag 130); Yahoo 91, Opus 89, Haiku 86, Sonnet 83 (tag 68). Return timelines: too few settled to separate the models (ESPN Opus 12 of 12, Haiku 12 of 13, Sonnet 11 of 11; the phrase parser 6 of 8). Sonnet was the worst at "plays this week" and is not the cheapest, so it is dropped (`roster.news_llm.models`). Haiku, about 40 times cheaper than Opus, stays in shadow two more weeks so the timeline comparison has settled cases; it makes about three times as many wrong "plays this week" calls as Opus so far. Nothing in the model reads either yet.

### Consensus weight for season values, held out by week (week 15)
`scripts/fit_consensus_weight.py` (job `consensus-fit`; the consensus log stays on the runner, aggregates only), on each league's own clean log, weeks 12-14 graded. Each week is scored at the weight fitted on the other two; mean squared error against the week's points:

| league | ours alone | held-out weight | the page's weight today | weights fitted per held-out week | flat region |
|---|---|---|---|---|---|
| ESPN (739) | 46.61 | 46.56 | 46.15 (0.41) | 0.45, 0.20, 0.65 | 0.40-0.50 |
| Yahoo (711) | 50.30 | 50.09 | 49.51 (0.48) | 0.60, 0.25, 0.75 | 0.50-0.60 |

The consensus helps (every weight from 0.1 to 0.9 beats ours alone in both leagues), but three weeks cannot pin the weight down: fitted week by week it swings from 0.2 to 0.75, and that swing costs about what the blend gains. The page's weight, shrunk toward the 0.3 prior by 300 games, does better than the unshrunk held-out fit (it is fitted on all three weeks, so it is not a clean held-out number, but the curve is flat from 0.4 to 0.6). Yahoo's weight has already risen on its own (0.48, from 0.30 when its log was mixed with ESPN's), so the higher Yahoo weight this test was for is happening through the existing fit. No change. The rest-of-season target (points a game after the week, what a season value is for) has only one week with two later games; it is rerun after week 16.

### Playoff-week tables: only weeks you play, yours bolded when best (week 15)
The D/ST & K table and the QB table listed every playoff week from 15, and bold marked the best free agent each week. Now weeks already behind you, and weeks the season model says you do not play (a bye, or after you are out; their weight is zero), are left off, and bold marks the best that week among your own units and the wire, so a defence or kicker you hold is bolded when nobody available beats it. On Yahoo this week (the 2 seed's bye) the tables show weeks 16 and 17 only.

### Head-to-head: waivers and trades (after week 14)
Does the page's decision layer win more than a simple rule? `scripts/h2h_moves.py` on 240 replayed 10-team leagues (60 a season, 2022-2025, walk-forward projections, skill positions only). Each league is played from the same draft once per arm, one team (seed mod 10) managed each way, every other team by the replay's rule (fill a spot it cannot field; one upgrade claim a week when a free agent's season value beats its weakest player's by 1.5). The hook is `league_replay.play(mover=..., trader=...)`. Per season, against the rule:

| arm | wins | points | playoffs | titles | better in |
|---|---|---|---|---|---|
| no upgrade claims | -0.44 (se 0.08) | -32 | -7.9 pts | -3.7 pts | 0 of 4 |
| title engine (its best "claim" move each week, held back as the page holds back) | +0.32 (0.11) | +22 (5) | +6.2 pts (3.1) | +1.7 pts (2.8) | 4 of 4 (wins, points) |
| engine with a drop bar (never drop a player rated above the add) vs the engine, in the 73 leagues where they differ | +0.01 (0.12) | +0.4 (4.3) | +4.1 pts (3.0) | +4.1 pts (4.5) | 3 of 4, inside the noise |
| rule plus the trade finder's top offer, weeks 3-11, accepted at its own chance of a yes | +1.74 (0.13) | +136 (8) | +25 pts | +27.5 pts | 4 of 4 |

The engine's moves: 8.7 a season (the rule's 6.0), the same edge a move (+28.7 real points add over drop for the rest of the season, the rule's +29.4), fewer drop regrets (15% lose by 30+, the rule's 20%), 4% dropping a player rated above the add. It is the first test of the title engine as a whole against outcomes, and it passes the held-out rule on wins and points (titles too noisy at 240 leagues). The drop bar adds nothing measurable: not adopted (the 4-point sanity check stays). Moves at all are worth about 0.4-0.8 wins a season.

Trades: 1,225 accepted (5.1 a league; 59% average chance of a yes, 3.9 offers a league declined), 86% of them 2-for-1 consolidations with a free agent filling the open spot. The team gave up more raw points than it got (-45 a trade) and still gained 136 lineup points: the finder buys starters with depth. The finder priced each trade at +5.6 points of title odds on average; five a season came to +27.5 realized, about what it priced. What this does not test is the chance of a yes: the replay's managers accept at the finder's own estimate and never counter or trade with each other, and real managers say yes far less often (the trade grading on the Sleeper archive, after the season). Read it as: a trade the finder likes is worth making when it is accepted. Nothing changes on the page. Not run: the engine without its second simulation (`engine_quick`, timing only).

### Grading the season odds on real leagues (Sleeper) and on ours (week 15)
Are the page's P(playoffs) and P(title) better than odds from the standings alone (`coin_flip_odds`: current records, every remaining game a coin flip)? `scripts/grade_sleeper_odds.py` (job `sleeper-analysis`, script `grade_sleeper_odds`) on 922 real Sleeper leagues, 2022-2025 (non-superflex, playoffs from week 15), priced at weeks 4, 7, 10 and 13 from the real rosters and walk-forward projections, graded against the real playoff field and champion. 42,504 team-checkpoints. Sleeper ids map to ours through Sleeper's own table plus nflverse's (Sleeper's leaves most NFL ids blank; the first run found 6 players a team and is void). With both, 13 of a median 15 players are found (87%).

| | model Brier | standings-only | model better in |
|---|---|---|---|
| P(playoffs) | 0.1406 | 0.1423 (+1.2%) | 4 of 4 seasons; weeks 4, 10, 13 (week 7 -0.5%) |
| P(title) | 0.0746 | 0.0753 (+0.9%) | 4 of 4 seasons; every week |

Calibration is close throughout: said 40% happened 39.7%, said 77% happened 77.8%, said 99% happened 98.1%; for titles said 14% happened 13.1%, said 39% happened 39.1%. The edge over standings is small (most of what decides a playoff spot by week 13 is the record already banked) but it passes the held-out rule. On our own two leagues (`scripts/grade_my_odds.py`, 24 teams, logged odds against the final field) the model and standings tied within noise (ESPN 0.215 vs 0.203, Yahoo 0.070 vs 0.068): too few teams to tell. No change; the odds stand as they are.

### Veterans signed in season: until they play (week 15)
Joe Mixon (last game 2024, unsigned all of 2026) signed with Seattle on 9 December. The page priced him on his chance of signing until the news said he had, then at his value when he plays (12.3 a game, 72% of his 2024) times the measured chance a signing plays and how long his debut takes (`futures.PLAYS_AFTER_SIGNING`, `DEBUT_WAIT`, 17 veterans 2022-2025). Two gaps, both closed:

- **A week without a debut now counts against him.** The chance and the wait were the ones at signing, every week. Now they are the measured signings still waiting that many weeks on (`futures.after_signing`): 13/17 at signing, 8/12 a week on, 5/9 two weeks on. The weeks come from the signing log's first sighting of him signed (`data.news.signed_dates`).
- **A platform listing no longer ends it.** Once a platform lists him on the new team and drops the not-active tag, he was an ordinary player: nothing without a platform projection, or the platform's projection as his season value. Now a player on a new team, more than a season since his last game, seen signing by the log, with no platform projection and no tag, is priced the same way until he plays. A platform projection means he is active, and the ordinary path stands (tested in `test_roster_projections.py`).

The measured odds stay those of the 17 for now; the larger history below says where they should go next.

### Signing history: every in-season veteran signing, 2016-2026 (week 15)
`scripts/build_signing_history.py` (job `runner-script`), from nflverse's weekly rosters, player stats, snap counts and OverTheCap contracts; the table is `data/signing_history.csv` (611 signings of skill players who had scored before, after 3+ weeks on no roster). Of the 143 who averaged 6+ PPR in their last 4+-game season, 57% played that season, at a median 0.61 of their old points a game. Where the team put him is the league's verdict, and it splits them cleanly:

| landed | n | played | points a game when he played | of his old level (median) | points a team game |
|---|---|---|---|---|---|
| active roster | 69 | 81% | 7.8 | 0.65 | 4.3 |
| practice squad | 55 | 35% | 4.5 | 0.38 | 0.8 |
| backs, active roster | 29 | 93% | | 0.66 | 5.4 |
| backs, practice squad | 22 | 36% | | 0.31 | 0.5 |

A deal above the minimum (38) played 63% at 11.4 a game, the minimum (105) 55% at 5.4; teams with a teammate just on injured reserve did not play the signing more (51% vs 64%). Time unsigned, age and how he left split far less. Nothing is fitted from it yet: the fit, held out by season, is the next step, with the landing (active or practice squad) and the contract first.
Correction (same day): the 143 include returns that are not signings -- players coming back from a suspension (14, "left as" SUS), the PUP list (6), the exempt list (5) or "not with team" (5), and some same-team returns the weekly rosters show as a gap (Tom Brady, 2016 week 5, his suspension) -- which inflate the active-roster row and the contract split. Leaving out the SUS/PUP/EXE/NWT rows (113 left): played 54%, a median 0.54 of the old level; active roster 51, played 75%, 6.7 a game when he played, 2.9 a team game; practice squad 52, played 35%, 4.7 a game, 0.8 a team game. The contract split above is wrong as well: `minimum` is `apy_pct < 0.0065`, so a signing with no contract found counted as more than the minimum. Of the 113, 93 have a minimum deal (played 55%, 5.3 a game), 10 have more (played 70%, 12.7 a game) and 10 have none found; several of the 10 are not in-season deals at all (Tom Brady 2016 and Marcus Mariota 2020 carry their regular contracts), so the contract says nothing yet. The builder does not yet record the team he left, so same-team returns cannot be removed from the file; in 2022-2025 (where the cached rosters allow the check) 35 of 219 signings were to the team he had left, 4 of the 38 that averaged 6+. The fit has to drop both.

### Consensus weight for players with few games this season (week 15)
Should the FantasyPros consensus count for more where our model has little to go on? `scripts/fit_consensus_weight.py` now splits players with three or fewer games this season. ESPN 55 player-weeks, Yahoo 44: in sample the best weight is higher (0.60 and 0.80, against 0.40-0.50 for everyone else), but held out by week it fails (ESPN worse than ours alone in all three weeks, Yahoo 2 of 3), and the page's weight today already takes most of the gain (ESPN 45.09 against the best 44.92). No separate weight. The players this was for -- a veteran signing with no games -- are not in the consensus log at all (no team, or not active), so this cannot speak for them; it is rerun with the rest-of-season target after week 16.

### News reader: why a veteran was available, and his role (week 15)
The shadow reader (`data/news_llm.py`) now also reads veterans the news has signed or close to it (`PlayerRow.signing_team`, set by `news.attach`; they were skipped as unsigned before), and for them reports `why_available` (injury, released, retired, suspension, contract, personal, not_stated) and `team_role` (starter, rotation, depth, practice_squad, not_stated) with the sentence it rests on. Only from the items given; "not_stated" when they say nothing, and a long wait is never read as a reason. Nothing reads it: the fields are logged beside the others (`news_llm_log.parquet`, with `signing`), and `scripts/grade_news_llm.py` prints, for signed veterans, how many played afterwards by reason and by role. They are to be compared with what the signing history says without any reading (where the team put him, the contract). Older cached answers (no new fields) are still valid and log as not applicable; no cache was invalidated. The reader decides nothing about a player's price until that comparison shows it adds to the landing spot and the contract.

### Veteran signing rebuild and predeclared tests (week 15)

Builder [9a190341](https://github.com/devz0r/Streamers/commit/9a190341c8dbebbd2fe0f7ded934b0d860d0ebb6)
ran successfully on the work branch in [run 49785375529](https://github.com/devz0r/Streamers/actions/runs/49785375529).
The storage redirect denied log access. The CSV here is from the identical builder run locally with fresh public
nflreadpy 0.1.5 downloads, SHA256 `35772c5763e73e71fb35f960a58a1aa2c353c5ac871ab70dc0114c7b9971fdb4`.
The runner bytes remain unverified. From a clean checkout with empty data/raw run
`.venv/bin/python scripts/build_signing_history.py > build.log` and extract with
`sed -n '/^=== CSV ===$/,/^=== END ===$/p' build.log | sed '1d;$d' > candidate.csv`.
The feeds change over time. This snapshot has final scores through Dec 14, 2026 and rosters through week 15.

All scheduled finals (2013–20 each 256, 2021 and 2023–25 each 272, 2022 271, 2026 208)
had both clubs in all three regular-season feeds. All offensive skill snap rows mapped to player IDs.
Count one franchise/week with a stat or offensive snap, including zero on a snap without stats, also
for the prior four-game threshold. The last qualifying **earlier season** supplies prior PPR. This
reconstruction found 652 candidates. Removing 176 same-franchise returns first, then 5 SUS, 2 PUP,
7 NWT and 2 EXE left 460. The last on-roster team and last status can come from different rows.
No other codes excluded. In particular the older TR* and RS* codes are not evidence of a suspension.
The first weekly status is a proxy for landing. A later ACT week is an outcome. Weekly files may miss
short spells or already reflect a promotion. 2016 has 70 DEV rows across 27 teams, just 19 skill rows,
against 4,933 across 32 clubs in 2017. Its zero qualifying DEV signings cannot establish a real absence.

PPR sums follow the player across teams. Wait and PTG use the original club's completed games.
For 2026 only observed games count, so an interim PTG of zero does not settle a pending debut.
For opportunity use the scheduled game count at signing (including the later cancelled 2022 BUF–CIN
game), subtracting only games already completed. No date_signed in the OverTheCap feed, only a
year, so all 460 minimum flags are unknown. Same-year camp deals cannot be distinguished.
Reserve changes in the preceding three weeks versus the preceding three before those require six
weeks of context. This is a need proxy, with no inference about starters. Lead share requires two
prior games. Both exclude the signing week.

**Protocol fixed before viewing scores.** Run `.venv/bin/python scripts/validate_signings.py` offline.
Hold out each year 2016–25. Keep 2026 descriptive only. Include all clean prior-season cases, including
nonpositive priors. Repeat scoring on the 6+ subset using the same fits as a diagnostic only. Score
each distinct signing at k=0 and across all at-risk checkpoints with a planned game remaining
(including k=0, equal total weight per signing). Stop at debut. For waits condition on a debut,
score residual game counts with summed squared CDF error on 0–17 (RPS). Truncate waits to available
games and put an empty tail at the last opportunity. Separate never-play mass. Compare the historical
17-case curve (source years overlap) with training-fold empirical probabilities and wait distributions.
Use Jeffreys smoothing on global play rates. Pool within elapsed k (use signing distribution if empty),
then remaining opportunity (1–4, 5–9, 10+), then landing (ACT, DEV, other), then position within landing.
Test elapsed detail by additionally splitting the landing and position cell by exact remaining games
at each k. Shrink each child toward its parent with ten parent cases fixed in advance, estimating
all rates and effective weights from the training fold. Use the same folds for PPG among players,
prior alone versus training median, then shrunk group medians. Combined PTG at signing is predicted
PPG times play probability times expected fraction of games from debut on, assuming uninterrupted
play after debut. Compare each complete combination to historical odds and waits with prior PPR.
Add minimum, positive need and lead share ≥60% separately within landing versus landing alone.
Missing features inherit the parent prediction. No reason/role history or comparable live season
value series exists here. No retrospective cap or multiplier to live season value is eligible.

Primary metrics are play log loss (clip to [0.000001,0.999999] only for logs), RPS and MAE.
Show Brier too. Include every season with paired observations, even sparse ones. Require a lower
overall loss and at most one worse year against each relevant simpler comparator, improvements in
multiple exposed years, sufficient support and a credible live input. Ties and unexposed years
give no wins. Flag within-year contrasts with either side below five. Report counts before scores.

#### Decision before live integration

No new predictive signal. The **weekly landing proxy passes the primary tests**. For 422 signings
(170 debuts), play log loss at signing was 0.53959 vs 0.66646 pooled and 0.97211 historical,
better in all ten years. At 2,449 checkpoints it was 0.51588 vs 0.61378 (worse in 2025) and
0.72006 (worse in 2016). Wait RPS at 537 player checkpoints was 0.74623 vs 0.90739 and
1.14707. These gains are broad. However, weekly statuses can incorporate same-week moves or
inactivity known only after the forecast. We have no timestamped pre-kickoff editions for past
years. In 2026 even P07 occurs under both DEV and ACT. We can describe the first recorded roster
week, but cannot prove that status was knowable at signing in the folds. The 6+ diagnostic also
lost to historical play odds in four seasons. Keep landing descriptive pending point-in-time evidence.

Scoring did not pass. Among players, median-based pooled PPG lost to prior PPR in three seasons
and landing lost to pooling in six. PTG with the complete landing combination beat historical
in all years but lost to pooling in three. As a separate check after scoring, holding prior PPR
fixed to isolate availability also cut PTG MAE (1.73551 to 1.06046) but lost to pooling in 2016–18.
These comparisons use historical PPR and assume every game from debut on. They cannot establish
a scale for an already discounted league-specific value. No change to that level. Pure pooling
failed the at-risk play rule. Position, finer opportunity cells, need and lead all failed the
primary rule. Need slightly helped at-risk Brier while worsening log loss. No dated contracts or
historical reason/role observations. No refit. The additional no-elapsed diagnostic compares
position at k against its signing prediction given the same remaining opportunity, without selection.

2026 check only, through week 14 finals. All three ACT players and four of 35 DEV players debuted
(12 and six games respectively). The other 31 are pending. Mixon is one. He was HOU RES/R05 in
2025, last played in 2024 (14 regular games, 17.18 PPR), SEA DEV/P07 in weeks 14 and 15 of 2026.
The logged ESPN sentence says Tuesday (Dec 8), the first logged sighting was Wednesday Dec 9 at
10:14 a.m. ET. Use the latter as a sighting, not an exact transaction date. Seattle played the Giants
Dec 13 at 4:25 p.m. ET, final 38–10. No Mixon game. Do not use his case in fitting.

The following tables are the complete script output. The contract fallback equals landing on every
row, with zero exposed signings every year and no estimable effect. E counts changes in signing-level
loss, so identical predictions and ties cannot count as wins. Each displayed overall change is computed
before rounding. The first three rows of the audit period have very little historical DEV coverage
in the source years used to measure gaps. Interpret their gaps with caution.

#### Counts and contrasts

Year | N | 6+ | ACT/DEV/other | QB/RB/WR/TE | played/pending | need/lead/contract known
---|---|---|---|---|---|---
2016 | 20 | 4 | 20/0/0 | 2/9/6/3 | 14/0 | 17/20/0
2017 | 24 | 5 | 14/10/0 | 4/10/6/4 | 12/0 | 17/23/0
2018 | 48 | 10 | 24/23/1 | 7/9/23/9 | 21/0 | 33/48/0
2019 | 41 | 6 | 17/18/6 | 1/15/15/10 | 22/0 | 34/41/0
2020 | 48 | 11 | 3/43/2 | 6/11/21/10 | 13/0 | 38/47/0
2021 | 51 | 13 | 14/37/0 | 4/16/24/7 | 22/0 | 41/50/0
2022 | 51 | 10 | 11/38/2 | 5/11/30/5 | 17/0 | 34/49/0
2023 | 47 | 10 | 5/40/2 | 7/12/17/11 | 20/0 | 29/46/0
2024 | 45 | 2 | 3/41/1 | 3/13/18/11 | 11/0 | 34/45/0
2025 | 47 | 1 | 4/43/0 | 4/11/22/10 | 18/0 | 37/47/0
2026 | 38 | 2 | 3/35/0 | 7/6/19/6 | 7/31 | 26/38/0

Year | 6+ ACT/DEV/other | 6+ QB/RB/WR/TE | 6+ debuts | 6+ known need/lead/contract
---|---|---|---|---
2016 | 4/0/0 | 0/3/1/0 | 4 | 2/4/0
2017 | 4/1/0 | 3/2/0/0 | 1 | 3/5/0
2018 | 7/2/1 | 4/2/4/0 | 6 | 8/10/0
2019 | 3/1/2 | 1/4/1/0 | 3 | 5/6/0
2020 | 2/8/1 | 4/4/3/0 | 5 | 10/11/0
2021 | 7/6/0 | 4/4/5/0 | 7 | 12/13/0
2022 | 2/6/2 | 2/3/4/1 | 4 | 9/10/0
2023 | 3/7/0 | 4/4/2/0 | 8 | 6/9/0
2024 | 0/2/0 | 0/1/1/0 | 0 | 2/2/0
2025 | 0/1/0 | 0/0/1/0 | True | 1/1/0
2026 | 0/2/0 | 1/1/0/0 | 0 | 1/2/0

Within-season contrasts give debuts/signings on each side. An asterisk marks a side below five. A dash means one or both groups absent. Contract is unavailable throughout.

Year | ACT vs DEV | need vs none | lead ≥60% vs below
---|---|---|---
2016 | — | 4/5 vs 7/12 | 7/11 vs 7/9
2017 | 10/14 vs 2/10 | 2/4 vs 5/13* | 9/18 vs 2/5
2018 | 18/24 vs 3/23 | 5/9 vs 10/24 | 15/40 vs 6/8
2019 | 15/17 vs 4/18 | 6/11 vs 12/23 | 13/27 vs 9/14
2020 | 2/3 vs 10/43* | 2/16 vs 7/22 | 12/40 vs 1/7
2021 | 12/14 vs 10/37 | 4/17 vs 12/24 | 18/43 vs 3/7
2022 | 9/11 vs 7/38 | 3/9 vs 6/25 | 11/36 vs 6/13
2023 | 5/5 vs 15/40 | 4/6 vs 8/23 | 17/38 vs 3/8
2024 | 3/3 vs 7/41* | 0/15 vs 7/19 | 11/38 vs 0/7
2025 | 3/4 vs 15/43* | 6/8 vs 6/29 | 12/38 vs 6/9

#### All eligible signings

Each cell is baseline / candidate / change in loss. N counts distinct signings, K counts checkpoints. E counts signings with changed loss. E=0 is uninformative. Overall rows give years better/worse, excluding ties. N/A means no observed paired target. Contract is N/A in every season for every target (no dated deals). PPG has no elapsed detail at signing. Historical PPG is the unscaled prior.


**Play at signing**


legacy → pool | N | K | E | play | Brier
---|---|---|---|---|---
2016 | 20 | 20 | 20 | 0.62186/0.90393/+0.28207 | 0.21419/0.34374/+0.12955
2017 | 24 | 24 | 24 | 0.85759/0.68085/-0.17674 | 0.32007/0.24426/-0.07581
2018 | 48 | 48 | 48 | 0.93126/0.67926/-0.25199 | 0.35316/0.24305/-0.11010
2019 | 41 | 41 | 41 | 0.81447/0.71447/-0.10000 | 0.30070/0.25992/-0.04078
2020 | 48 | 48 | 48 | 1.12770/0.60347/-0.52423 | 0.44139/0.20673/-0.23466
2021 | 51 | 51 | 51 | 0.93848/0.65756/-0.28092 | 0.35640/0.23301/-0.12339
2022 | 51 | 51 | 51 | 1.05403/0.63986/-0.41418 | 0.40830/0.22407/-0.18423
2023 | 47 | 47 | 47 | 0.94536/0.66618/-0.27919 | 0.35949/0.23741/-0.12209
2024 | 45 | 45 | 45 | 1.15880/0.61177/-0.54703 | 0.45536/0.21080/-0.24456
2025 | 47 | 47 | 47 | 0.99552/0.65858/-0.33694 | 0.38202/0.23353/-0.14849
All | 422 | 422 | 422 | 0.97211/0.66646/-0.30565 (9/1) | 0.37150/0.23676/-0.13474 (9/1)

legacy → landing | N | K | E | play | Brier
---|---|---|---|---|---
2016 | 20 | 20 | 20 | 0.62186/0.60265/-0.01921 | 0.21419/0.20874/-0.00545
2017 | 24 | 24 | 24 | 0.85759/0.54020/-0.31739 | 0.32007/0.18063/-0.13944
2018 | 48 | 48 | 48 | 0.93126/0.50634/-0.42491 | 0.35316/0.16376/-0.18940
2019 | 41 | 41 | 41 | 0.81447/0.51744/-0.29703 | 0.30070/0.16927/-0.13143
2020 | 48 | 48 | 48 | 1.12770/0.53680/-0.59090 | 0.44139/0.17615/-0.26524
2021 | 51 | 51 | 51 | 0.93848/0.50754/-0.43094 | 0.35640/0.16816/-0.18824
2022 | 51 | 51 | 51 | 1.05403/0.48823/-0.56581 | 0.40830/0.15754/-0.25076
2023 | 47 | 47 | 47 | 0.94536/0.62209/-0.32327 | 0.35949/0.21786/-0.14163
2024 | 45 | 45 | 45 | 1.15880/0.45447/-0.70434 | 0.45536/0.14349/-0.31187
2025 | 47 | 47 | 47 | 0.99552/0.65804/-0.33748 | 0.38202/0.22772/-0.15430
All | 422 | 422 | 422 | 0.97211/0.53959/-0.43252 (10/0) | 0.37150/0.17956/-0.19194 (10/0)

pool → landing | N | K | E | play | Brier
---|---|---|---|---|---
2016 | 20 | 20 | 20 | 0.90393/0.60265/-0.30128 | 0.34374/0.20874/-0.13500
2017 | 24 | 24 | 24 | 0.68085/0.54020/-0.14066 | 0.24426/0.18063/-0.06362
2018 | 48 | 48 | 48 | 0.67926/0.50634/-0.17292 | 0.24305/0.16376/-0.07930
2019 | 41 | 41 | 41 | 0.71447/0.51744/-0.19703 | 0.25992/0.16927/-0.09065
2020 | 48 | 48 | 48 | 0.60347/0.53680/-0.06667 | 0.20673/0.17615/-0.03058
2021 | 51 | 51 | 51 | 0.65756/0.50754/-0.15002 | 0.23301/0.16816/-0.06486
2022 | 51 | 51 | 51 | 0.63986/0.48823/-0.15163 | 0.22407/0.15754/-0.06653
2023 | 47 | 47 | 47 | 0.66618/0.62209/-0.04408 | 0.23741/0.21786/-0.01955
2024 | 45 | 45 | 45 | 0.61177/0.45447/-0.15730 | 0.21080/0.14349/-0.06731
2025 | 47 | 47 | 47 | 0.65858/0.65804/-0.00054 | 0.23353/0.22772/-0.00581
All | 422 | 422 | 422 | 0.66646/0.53959/-0.12687 (10/0) | 0.23676/0.17956/-0.05720 (10/0)

landing → position | N | K | E | play | Brier
---|---|---|---|---|---
2016 | 20 | 20 | 20 | 0.60265/0.59726/-0.00539 | 0.20874/0.20435/-0.00439
2017 | 24 | 24 | 24 | 0.54020/0.49490/-0.04529 | 0.18063/0.16866/-0.01197
2018 | 48 | 48 | 48 | 0.50634/0.45495/-0.05139 | 0.16376/0.14284/-0.02092
2019 | 41 | 41 | 37 | 0.51744/0.48542/-0.03202 | 0.16927/0.15413/-0.01513
2020 | 48 | 48 | 47 | 0.53680/0.54123/+0.00444 | 0.17615/0.17591/-0.00024
2021 | 51 | 51 | 51 | 0.50754/0.46601/-0.04153 | 0.16816/0.15218/-0.01598
2022 | 51 | 51 | 50 | 0.48823/0.43977/-0.04846 | 0.15754/0.13925/-0.01829
2023 | 47 | 47 | 47 | 0.62209/0.60642/-0.01567 | 0.21786/0.21188/-0.00598
2024 | 45 | 45 | 44 | 0.45447/0.45492/+0.00045 | 0.14349/0.14746/+0.00397
2025 | 47 | 47 | 47 | 0.65804/0.71304/+0.05500 | 0.22772/0.24070/+0.01298
All | 422 | 422 | 415 | 0.53959/0.52185/-0.01773 (7/3) | 0.17956/0.17186/-0.00770 (8/2)

position → detail | N | K | E | play | Brier
---|---|---|---|---|---
2016 | 20 | 20 | 18 | 0.59726/0.62606/+0.02880 | 0.20435/0.21438/+0.01002
2017 | 24 | 24 | 21 | 0.49490/0.50444/+0.00953 | 0.16866/0.17213/+0.00347
2018 | 48 | 48 | 41 | 0.45495/0.45983/+0.00488 | 0.14284/0.14489/+0.00206
2019 | 41 | 41 | 32 | 0.48542/0.51137/+0.02595 | 0.15413/0.16080/+0.00666
2020 | 48 | 48 | 40 | 0.54123/0.54320/+0.00197 | 0.17591/0.17677/+0.00085
2021 | 51 | 51 | 46 | 0.46601/0.46960/+0.00359 | 0.15218/0.15580/+0.00362
2022 | 51 | 51 | 46 | 0.43977/0.44510/+0.00533 | 0.13925/0.14224/+0.00299
2023 | 47 | 47 | 40 | 0.60642/0.61092/+0.00450 | 0.21188/0.21302/+0.00114
2024 | 45 | 45 | 41 | 0.45492/0.50601/+0.05109 | 0.14746/0.16981/+0.02235
2025 | 47 | 47 | 45 | 0.71304/0.77490/+0.06186 | 0.24070/0.25806/+0.01736
All | 422 | 422 | 370 | 0.52185/0.54098/+0.01912 (0/10) | 0.17186/0.17875/+0.00689 (0/10)

landing → need | N | K | E | play | Brier
---|---|---|---|---|---
2016 | 20 | 20 | 17 | 0.60265/0.60612/+0.00347 | 0.20874/0.20865/-0.00009
2017 | 24 | 24 | 17 | 0.54020/0.56583/+0.02564 | 0.18063/0.19071/+0.01007
2018 | 48 | 48 | 32 | 0.50634/0.50569/-0.00065 | 0.16376/0.16417/+0.00041
2019 | 41 | 41 | 34 | 0.51744/0.51692/-0.00052 | 0.16927/0.16666/-0.00260
2020 | 48 | 48 | 38 | 0.53680/0.53950/+0.00270 | 0.17615/0.17602/-0.00013
2021 | 51 | 51 | 41 | 0.50754/0.51423/+0.00669 | 0.16816/0.17163/+0.00347
2022 | 51 | 51 | 34 | 0.48823/0.47961/-0.00861 | 0.15754/0.15524/-0.00231
2023 | 47 | 47 | 28 | 0.62209/0.62404/+0.00195 | 0.21786/0.21890/+0.00104
2024 | 45 | 45 | 34 | 0.45447/0.46461/+0.01014 | 0.14349/0.14916/+0.00567
2025 | 47 | 47 | 37 | 0.65804/0.69115/+0.03312 | 0.22772/0.23788/+0.01017
All | 422 | 422 | 312 | 0.53959/0.54614/+0.00656 (3/7) | 0.17956/0.18190/+0.00234 (4/6)

landing → lead | N | K | E | play | Brier
---|---|---|---|---|---
2016 | 20 | 20 | 20 | 0.60265/0.62579/+0.02314 | 0.20874/0.21908/+0.01034
2017 | 24 | 24 | 23 | 0.54020/0.58136/+0.04116 | 0.18063/0.19526/+0.01462
2018 | 48 | 48 | 48 | 0.50634/0.50290/-0.00344 | 0.16376/0.16230/-0.00145
2019 | 41 | 41 | 40 | 0.51744/0.51393/-0.00351 | 0.16927/0.16591/-0.00336
2020 | 48 | 48 | 47 | 0.53680/0.55833/+0.02153 | 0.17615/0.18270/+0.00655
2021 | 51 | 51 | 50 | 0.50754/0.49049/-0.01705 | 0.16816/0.16221/-0.00594
2022 | 51 | 51 | 48 | 0.48823/0.47535/-0.01288 | 0.15754/0.15293/-0.00461
2023 | 47 | 47 | 46 | 0.62209/0.63121/+0.00912 | 0.21786/0.22392/+0.00606
2024 | 45 | 45 | 45 | 0.45447/0.44493/-0.00954 | 0.14349/0.14137/-0.00212
2025 | 47 | 47 | 47 | 0.65804/0.67320/+0.01517 | 0.22772/0.22881/+0.00109
All | 422 | 422 | 414 | 0.53959/0.54281/+0.00323 (5/5) | 0.17956/0.18043/+0.00087 (5/5)

**Play at risk**


legacy → pool | N | K | E | play | Brier
---|---|---|---|---|---
2016 | 20 | 51 | 20 | 0.54520/0.94071/+0.39551 | 0.18151/0.36005/+0.17854
2017 | 24 | 115 | 24 | 0.68941/0.66461/-0.02481 | 0.22896/0.23696/+0.00800
2018 | 48 | 273 | 48 | 0.62142/0.60305/-0.01837 | 0.21895/0.21005/-0.00890
2019 | 41 | 174 | 41 | 0.66755/0.72415/+0.05660 | 0.22666/0.26043/+0.03377
2020 | 48 | 279 | 48 | 0.78995/0.50006/-0.28989 | 0.29598/0.16637/-0.12961
2021 | 51 | 276 | 51 | 0.77841/0.65390/-0.12451 | 0.25599/0.23191/-0.02407
2022 | 51 | 334 | 51 | 0.73765/0.51400/-0.22365 | 0.25596/0.17373/-0.08223
2023 | 47 | 359 | 47 | 0.73274/0.68728/-0.04545 | 0.24239/0.23873/-0.00366
2024 | 45 | 300 | 45 | 0.75244/0.45850/-0.29395 | 0.28024/0.14867/-0.13157
2025 | 47 | 288 | 47 | 0.75919/0.61941/-0.13978 | 0.26255/0.21614/-0.04641
All | 422 | 2449 | 422 | 0.72006/0.61378/-0.10628 (8/2) | 0.25021/0.21420/-0.03601 (7/3)

legacy → landing | N | K | E | play | Brier
---|---|---|---|---|---
2016 | 20 | 51 | 20 | 0.54520/0.57775/+0.03255 | 0.18151/0.19746/+0.01595
2017 | 24 | 115 | 24 | 0.68941/0.50370/-0.18571 | 0.22896/0.16272/-0.06625
2018 | 48 | 273 | 48 | 0.62142/0.43171/-0.18970 | 0.21895/0.13271/-0.08623
2019 | 41 | 174 | 41 | 0.66755/0.54048/-0.12707 | 0.22666/0.17331/-0.05335
2020 | 48 | 279 | 48 | 0.78995/0.48018/-0.30977 | 0.29598/0.15943/-0.13655
2021 | 51 | 276 | 51 | 0.77841/0.53790/-0.24051 | 0.25599/0.17933/-0.07666
2022 | 51 | 334 | 51 | 0.73765/0.41548/-0.32217 | 0.25596/0.13082/-0.12513
2023 | 47 | 359 | 47 | 0.73274/0.66575/-0.06699 | 0.24239/0.22679/-0.01561
2024 | 45 | 300 | 45 | 0.75244/0.39891/-0.35353 | 0.28024/0.12508/-0.15516
2025 | 47 | 288 | 47 | 0.75919/0.64384/-0.11534 | 0.26255/0.22206/-0.04049
All | 422 | 2449 | 422 | 0.72006/0.51588/-0.20418 (9/1) | 0.25021/0.16949/-0.08072 (9/1)

pool → landing | N | K | E | play | Brier
---|---|---|---|---|---
2016 | 20 | 51 | 20 | 0.94071/0.57775/-0.36296 | 0.36005/0.19746/-0.16258
2017 | 24 | 115 | 24 | 0.66461/0.50370/-0.16090 | 0.23696/0.16272/-0.07425
2018 | 48 | 273 | 48 | 0.60305/0.43171/-0.17134 | 0.21005/0.13271/-0.07733
2019 | 41 | 174 | 41 | 0.72415/0.54048/-0.18367 | 0.26043/0.17331/-0.08711
2020 | 48 | 279 | 48 | 0.50006/0.48018/-0.01988 | 0.16637/0.15943/-0.00694
2021 | 51 | 276 | 51 | 0.65390/0.53790/-0.11600 | 0.23191/0.17933/-0.05258
2022 | 51 | 334 | 51 | 0.51400/0.41548/-0.09852 | 0.17373/0.13082/-0.04290
2023 | 47 | 359 | 47 | 0.68728/0.66575/-0.02153 | 0.23873/0.22679/-0.01194
2024 | 45 | 300 | 45 | 0.45850/0.39891/-0.05958 | 0.14867/0.12508/-0.02359
2025 | 47 | 288 | 47 | 0.61941/0.64384/+0.02444 | 0.21614/0.22206/+0.00592
All | 422 | 2449 | 422 | 0.61378/0.51588/-0.09790 (9/1) | 0.21420/0.16949/-0.04470 (9/1)

landing → position | N | K | E | play | Brier
---|---|---|---|---|---
2016 | 20 | 51 | 20 | 0.57775/0.53164/-0.04611 | 0.19746/0.17801/-0.01945
2017 | 24 | 115 | 24 | 0.50370/0.48405/-0.01966 | 0.16272/0.15636/-0.00635
2018 | 48 | 273 | 48 | 0.43171/0.38433/-0.04738 | 0.13271/0.11713/-0.01559
2019 | 41 | 174 | 38 | 0.54048/0.50988/-0.03061 | 0.17331/0.15895/-0.01436
2020 | 48 | 279 | 47 | 0.48018/0.48967/+0.00949 | 0.15943/0.16091/+0.00148
2021 | 51 | 276 | 51 | 0.53790/0.50184/-0.03607 | 0.17933/0.16636/-0.01297
2022 | 51 | 334 | 50 | 0.41548/0.38255/-0.03293 | 0.13082/0.12001/-0.01081
2023 | 47 | 359 | 47 | 0.66575/0.64678/-0.01897 | 0.22679/0.21790/-0.00889
2024 | 45 | 300 | 44 | 0.39891/0.41088/+0.01197 | 0.12508/0.13160/+0.00652
2025 | 47 | 288 | 47 | 0.64384/0.72364/+0.07980 | 0.22206/0.23823/+0.01617
All | 422 | 2449 | 416 | 0.51588/0.50500/-0.01087 (7/3) | 0.16949/0.16384/-0.00565 (7/3)

position → detail | N | K | E | play | Brier
---|---|---|---|---|---
2016 | 20 | 51 | 18 | 0.53164/0.54243/+0.01079 | 0.17801/0.18336/+0.00535
2017 | 24 | 115 | 21 | 0.48405/0.49708/+0.01304 | 0.15636/0.15986/+0.00350
2018 | 48 | 273 | 41 | 0.38433/0.38697/+0.00264 | 0.11713/0.11891/+0.00178
2019 | 41 | 174 | 32 | 0.50988/0.53872/+0.02884 | 0.15895/0.16347/+0.00451
2020 | 48 | 279 | 40 | 0.48967/0.48318/-0.00650 | 0.16091/0.15899/-0.00192
2021 | 51 | 276 | 46 | 0.50184/0.50683/+0.00499 | 0.16636/0.16950/+0.00314
2022 | 51 | 334 | 46 | 0.38255/0.38163/-0.00092 | 0.12001/0.12012/+0.00011
2023 | 47 | 359 | 40 | 0.64678/0.63674/-0.01005 | 0.21790/0.21438/-0.00352
2024 | 45 | 300 | 41 | 0.41088/0.43871/+0.02782 | 0.13160/0.14218/+0.01057
2025 | 47 | 288 | 45 | 0.72364/0.78237/+0.05873 | 0.23823/0.25095/+0.01272
All | 422 | 2449 | 370 | 0.50500/0.51750/+0.01250 (3/7) | 0.16384/0.16726/+0.00342 (2/8)

landing → need | N | K | E | play | Brier
---|---|---|---|---|---
2016 | 20 | 51 | 17 | 0.57775/0.55243/-0.02532 | 0.19746/0.18562/-0.01184
2017 | 24 | 115 | 17 | 0.50370/0.51263/+0.00893 | 0.16272/0.16451/+0.00179
2018 | 48 | 273 | 33 | 0.43171/0.41406/-0.01765 | 0.13271/0.12686/-0.00585
2019 | 41 | 174 | 34 | 0.54048/0.54251/+0.00202 | 0.17331/0.16863/-0.00468
2020 | 48 | 279 | 38 | 0.48018/0.47773/-0.00245 | 0.15943/0.15832/-0.00111
2021 | 51 | 276 | 41 | 0.53790/0.54983/+0.01193 | 0.17933/0.18277/+0.00344
2022 | 51 | 334 | 34 | 0.41548/0.40568/-0.00980 | 0.13082/0.12824/-0.00259
2023 | 47 | 359 | 29 | 0.66575/0.67239/+0.00664 | 0.22679/0.22669/-0.00010
2024 | 45 | 300 | 34 | 0.39891/0.41662/+0.01770 | 0.12508/0.13135/+0.00627
2025 | 47 | 288 | 37 | 0.64384/0.67026/+0.02642 | 0.22206/0.22860/+0.00654
All | 422 | 2449 | 314 | 0.51588/0.51892/+0.00304 (4/6) | 0.16949/0.16928/-0.00022 (6/4)

landing → lead | N | K | E | play | Brier
---|---|---|---|---|---
2016 | 20 | 51 | 20 | 0.57775/0.55309/-0.02466 | 0.19746/0.18715/-0.01032
2017 | 24 | 115 | 23 | 0.50370/0.49724/-0.00646 | 0.16272/0.16122/-0.00150
2018 | 48 | 273 | 48 | 0.43171/0.41284/-0.01887 | 0.13271/0.12433/-0.00839
2019 | 41 | 174 | 40 | 0.54048/0.51543/-0.02505 | 0.17331/0.16307/-0.01025
2020 | 48 | 279 | 47 | 0.48018/0.49970/+0.01952 | 0.15943/0.16639/+0.00696
2021 | 51 | 276 | 50 | 0.53790/0.51499/-0.02292 | 0.17933/0.17007/-0.00926
2022 | 51 | 334 | 48 | 0.41548/0.40439/-0.01109 | 0.13082/0.12680/-0.00402
2023 | 47 | 359 | 46 | 0.66575/0.67815/+0.01240 | 0.22679/0.22689/+0.00011
2024 | 45 | 300 | 45 | 0.39891/0.39942/+0.00051 | 0.12508/0.12592/+0.00084
2025 | 47 | 288 | 47 | 0.64384/0.66265/+0.01881 | 0.22206/0.22501/+0.00295
All | 422 | 2449 | 414 | 0.51588/0.51140/-0.00447 (6/4) | 0.16949/0.16659/-0.00291 (6/4)

no elapsed → position | N | K | E | play | Brier
---|---|---|---|---|---
2016 | 20 | 51 | 11 | 0.55459/0.53164/-0.02295 | 0.18856/0.17801/-0.01055
2017 | 24 | 115 | 17 | 0.46427/0.48405/+0.01978 | 0.14911/0.15636/+0.00726
2018 | 48 | 273 | 37 | 0.39684/0.38433/-0.01251 | 0.12210/0.11713/-0.00498
2019 | 41 | 174 | 26 | 0.50441/0.50988/+0.00546 | 0.16048/0.15895/-0.00153
2020 | 48 | 279 | 46 | 0.49337/0.48967/-0.00369 | 0.16101/0.16091/-0.00010
2021 | 51 | 276 | 41 | 0.48921/0.50184/+0.01263 | 0.15929/0.16636/+0.00707
2022 | 51 | 334 | 42 | 0.39760/0.38255/-0.01505 | 0.12551/0.12001/-0.00550
2023 | 47 | 359 | 42 | 0.59612/0.64678/+0.05067 | 0.20773/0.21790/+0.01017
2024 | 45 | 300 | 42 | 0.39222/0.41088/+0.01866 | 0.12569/0.13160/+0.00592
2025 | 47 | 288 | 40 | 0.72605/0.72364/-0.00241 | 0.23918/0.23823/-0.00095
All | 422 | 2449 | 344 | 0.49920/0.50500/+0.00580 (5/5) | 0.16281/0.16384/+0.00103 (6/4)

**Wait at signing**


legacy → pool | N | K | E | wait
---|---|---|---|---
2016 | 14 | 14 | 12 | 0.65484/0.56635/-0.08849
2017 | 12 | 12 | 12 | 1.34498/1.29224/-0.05274
2018 | 21 | 21 | 20 | 1.19270/1.04980/-0.14291
2019 | 22 | 22 | 21 | 1.13331/1.12627/-0.00704
2020 | 13 | 13 | 13 | 1.19217/0.99893/-0.19324
2021 | 22 | 22 | 22 | 1.63627/1.51044/-0.12582
2022 | 17 | 17 | 16 | 1.28877/1.27496/-0.01381
2023 | 20 | 20 | 20 | 2.26547/2.46636/+0.20089
2024 | 11 | 11 | 11 | 1.18288/1.05537/-0.12751
2025 | 18 | 18 | 18 | 1.63186/1.44964/-0.18223
All | 170 | 170 | 165 | 1.39051/1.32458/-0.06593 (9/1)

legacy → landing | N | K | E | wait
---|---|---|---|---
2016 | 14 | 14 | 12 | 0.65484/0.53310/-0.12174
2017 | 12 | 12 | 12 | 1.34498/1.26459/-0.08039
2018 | 21 | 21 | 20 | 1.19270/0.78658/-0.40612
2019 | 22 | 22 | 21 | 1.13331/0.74810/-0.38521
2020 | 13 | 13 | 13 | 1.19217/0.90768/-0.28449
2021 | 22 | 22 | 22 | 1.63627/1.25839/-0.37787
2022 | 17 | 17 | 16 | 1.28877/0.94607/-0.34270
2023 | 20 | 20 | 20 | 2.26547/1.91735/-0.34812
2024 | 11 | 11 | 11 | 1.18288/0.77289/-0.41000
2025 | 18 | 18 | 18 | 1.63186/1.18260/-0.44926
All | 170 | 170 | 165 | 1.39051/1.05481/-0.33570 (10/0)

pool → landing | N | K | E | wait
---|---|---|---|---
2016 | 14 | 14 | 12 | 0.56635/0.53310/-0.03325
2017 | 12 | 12 | 12 | 1.29224/1.26459/-0.02765
2018 | 21 | 21 | 20 | 1.04980/0.78658/-0.26322
2019 | 22 | 22 | 19 | 1.12627/0.74810/-0.37817
2020 | 13 | 13 | 13 | 0.99893/0.90768/-0.09124
2021 | 22 | 22 | 22 | 1.51044/1.25839/-0.25205
2022 | 17 | 17 | 15 | 1.27496/0.94607/-0.32889
2023 | 20 | 20 | 20 | 2.46636/1.91735/-0.54901
2024 | 11 | 11 | 11 | 1.05537/0.77289/-0.28249
2025 | 18 | 18 | 18 | 1.44964/1.18260/-0.26703
All | 170 | 170 | 162 | 1.32458/1.05481/-0.26977 (10/0)

landing → position | N | K | E | wait
---|---|---|---|---
2016 | 14 | 14 | 12 | 0.53310/0.59758/+0.06448
2017 | 12 | 12 | 12 | 1.26459/1.32975/+0.06516
2018 | 21 | 21 | 20 | 0.78658/0.75792/-0.02866
2019 | 22 | 22 | 18 | 0.74810/0.74279/-0.00531
2020 | 13 | 13 | 10 | 0.90768/0.97834/+0.07065
2021 | 22 | 22 | 22 | 1.25839/1.19257/-0.06583
2022 | 17 | 17 | 15 | 0.94607/0.86790/-0.07817
2023 | 20 | 20 | 18 | 1.91735/1.94012/+0.02277
2024 | 11 | 11 | 10 | 0.77289/0.72174/-0.05115
2025 | 18 | 18 | 17 | 1.18260/1.19680/+0.01420
All | 170 | 170 | 154 | 1.05481/1.05044/-0.00438 (5/5)

position → detail | N | K | E | wait
---|---|---|---|---
2016 | 14 | 14 | 10 | 0.59758/0.61725/+0.01966
2017 | 12 | 12 | 8 | 1.32975/1.33220/+0.00245
2018 | 21 | 21 | 16 | 0.75792/0.74536/-0.01256
2019 | 22 | 22 | 13 | 0.74279/0.78220/+0.03941
2020 | 13 | 13 | 10 | 0.97834/1.05788/+0.07954
2021 | 22 | 22 | 15 | 1.19257/1.20659/+0.01402
2022 | 17 | 17 | 14 | 0.86790/0.88555/+0.01765
2023 | 20 | 20 | 13 | 1.94012/1.91354/-0.02659
2024 | 11 | 11 | 8 | 0.72174/0.73813/+0.01639
2025 | 18 | 18 | 12 | 1.19680/1.17615/-0.02065
All | 170 | 170 | 119 | 1.05044/1.06118/+0.01075 (3/7)

landing → need | N | K | E | wait
---|---|---|---|---
2016 | 14 | 14 | 9 | 0.53310/0.53508/+0.00198
2017 | 12 | 12 | 7 | 1.26459/1.27444/+0.00985
2018 | 21 | 21 | 14 | 0.78658/0.78117/-0.00541
2019 | 22 | 22 | 16 | 0.74810/0.76443/+0.01632
2020 | 13 | 13 | 9 | 0.90768/0.89281/-0.01487
2021 | 22 | 22 | 16 | 1.25839/1.23803/-0.02036
2022 | 17 | 17 | 7 | 0.94607/0.91178/-0.03429
2023 | 20 | 20 | 12 | 1.91735/1.93964/+0.02229
2024 | 11 | 11 | 7 | 0.77289/0.75016/-0.02273
2025 | 18 | 18 | 12 | 1.18260/1.15997/-0.02263
All | 170 | 170 | 109 | 1.05481/1.04867/-0.00614 (6/4)

landing → lead | N | K | E | wait
---|---|---|---|---
2016 | 14 | 14 | 12 | 0.53310/0.54770/+0.01460
2017 | 12 | 12 | 11 | 1.26459/1.29478/+0.03019
2018 | 21 | 21 | 20 | 0.78658/0.79499/+0.00841
2019 | 22 | 22 | 19 | 0.74810/0.66937/-0.07873
2020 | 13 | 13 | 13 | 0.90768/0.91933/+0.01165
2021 | 22 | 22 | 21 | 1.25839/1.28645/+0.02805
2022 | 17 | 17 | 15 | 0.94607/0.95257/+0.00650
2023 | 20 | 20 | 20 | 1.91735/1.97796/+0.06062
2024 | 11 | 11 | 11 | 0.77289/0.76571/-0.00717
2025 | 18 | 18 | 17 | 1.18260/1.17303/-0.00957
All | 170 | 170 | 159 | 1.05481/1.05982/+0.00501 (3/7)

**Wait at risk**


legacy → pool | N | K | E | wait
---|---|---|---|---
2016 | 14 | 25 | 12 | 0.70752/0.53734/-0.17018
2017 | 12 | 33 | 12 | 1.06205/0.89552/-0.16653
2018 | 21 | 48 | 20 | 1.01680/0.87964/-0.13716
2019 | 22 | 54 | 21 | 0.95876/0.84435/-0.11441
2020 | 13 | 42 | 13 | 1.39559/0.83981/-0.55578
2021 | 22 | 76 | 22 | 1.28207/0.88645/-0.39562
2022 | 17 | 52 | 16 | 1.16881/0.93708/-0.23173
2023 | 20 | 104 | 20 | 1.28824/1.29626/+0.00801
2024 | 11 | 37 | 11 | 1.33089/0.91427/-0.41662
2025 | 18 | 66 | 18 | 1.29358/0.92259/-0.37099
All | 170 | 537 | 165 | 1.14707/0.90739/-0.23969 (9/1)

legacy → landing | N | K | E | wait
---|---|---|---|---
2016 | 14 | 25 | 12 | 0.70752/0.39684/-0.31068
2017 | 12 | 33 | 12 | 1.06205/0.60013/-0.46192
2018 | 21 | 48 | 20 | 1.01680/0.56462/-0.45218
2019 | 22 | 54 | 21 | 0.95876/0.57000/-0.38876
2020 | 13 | 42 | 13 | 1.39559/0.88213/-0.51346
2021 | 22 | 76 | 22 | 1.28207/0.70687/-0.57521
2022 | 17 | 52 | 16 | 1.16881/0.79258/-0.37624
2023 | 20 | 104 | 20 | 1.28824/1.17827/-0.10998
2024 | 11 | 37 | 11 | 1.33089/0.84216/-0.48873
2025 | 18 | 66 | 18 | 1.29358/0.91016/-0.38342
All | 170 | 537 | 165 | 1.14707/0.74623/-0.40085 (10/0)

pool → landing | N | K | E | wait
---|---|---|---|---
2016 | 14 | 25 | 12 | 0.53734/0.39684/-0.14050
2017 | 12 | 33 | 12 | 0.89552/0.60013/-0.29539
2018 | 21 | 48 | 20 | 0.87964/0.56462/-0.31501
2019 | 22 | 54 | 20 | 0.84435/0.57000/-0.27436
2020 | 13 | 42 | 13 | 0.83981/0.88213/+0.04232
2021 | 22 | 76 | 22 | 0.88645/0.70687/-0.17958
2022 | 17 | 52 | 15 | 0.93708/0.79258/-0.14451
2023 | 20 | 104 | 20 | 1.29626/1.17827/-0.11799
2024 | 11 | 37 | 11 | 0.91427/0.84216/-0.07211
2025 | 18 | 66 | 18 | 0.92259/0.91016/-0.01243
All | 170 | 537 | 163 | 0.90739/0.74623/-0.16116 (9/1)

landing → position | N | K | E | wait
---|---|---|---|---
2016 | 14 | 25 | 12 | 0.39684/0.41805/+0.02121
2017 | 12 | 33 | 12 | 0.60013/0.57927/-0.02086
2018 | 21 | 48 | 20 | 0.56462/0.52521/-0.03942
2019 | 22 | 54 | 18 | 0.57000/0.56274/-0.00726
2020 | 13 | 42 | 10 | 0.88213/0.94985/+0.06772
2021 | 22 | 76 | 22 | 0.70687/0.67154/-0.03533
2022 | 17 | 52 | 15 | 0.79258/0.77158/-0.02099
2023 | 20 | 104 | 18 | 1.17827/1.22599/+0.04773
2024 | 11 | 37 | 10 | 0.84216/0.80962/-0.03254
2025 | 18 | 66 | 18 | 0.91016/0.88294/-0.02722
All | 170 | 537 | 155 | 0.74623/0.73983/-0.00640 (7/3)

position → detail | N | K | E | wait
---|---|---|---|---
2016 | 14 | 25 | 10 | 0.41805/0.42420/+0.00615
2017 | 12 | 33 | 8 | 0.57927/0.58483/+0.00556
2018 | 21 | 48 | 16 | 0.52521/0.50337/-0.02183
2019 | 22 | 54 | 13 | 0.56274/0.57688/+0.01414
2020 | 13 | 42 | 10 | 0.94985/1.01698/+0.06713
2021 | 22 | 76 | 15 | 0.67154/0.67347/+0.00194
2022 | 17 | 52 | 14 | 0.77158/0.81191/+0.04033
2023 | 20 | 104 | 13 | 1.22599/1.23915/+0.01316
2024 | 11 | 37 | 8 | 0.80962/0.82260/+0.01297
2025 | 18 | 66 | 12 | 0.88294/0.86890/-0.01405
All | 170 | 537 | 119 | 0.73983/0.75018/+0.01035 (2/8)

landing → need | N | K | E | wait
---|---|---|---|---
2016 | 14 | 25 | 9 | 0.39684/0.38577/-0.01107
2017 | 12 | 33 | 7 | 0.60013/0.59677/-0.00336
2018 | 21 | 48 | 14 | 0.56462/0.54580/-0.01882
2019 | 22 | 54 | 16 | 0.57000/0.54980/-0.02019
2020 | 13 | 42 | 9 | 0.88213/0.87859/-0.00355
2021 | 22 | 76 | 16 | 0.70687/0.68746/-0.01941
2022 | 17 | 52 | 7 | 0.79258/0.76100/-0.03158
2023 | 20 | 104 | 12 | 1.17827/1.18073/+0.00246
2024 | 11 | 37 | 7 | 0.84216/0.81104/-0.03112
2025 | 18 | 66 | 12 | 0.91016/0.92037/+0.01021
All | 170 | 537 | 109 | 0.74623/0.73356/-0.01267 (8/2)

landing → lead | N | K | E | wait
---|---|---|---|---
2016 | 14 | 25 | 12 | 0.39684/0.38361/-0.01323
2017 | 12 | 33 | 11 | 0.60013/0.57303/-0.02710
2018 | 21 | 48 | 20 | 0.56462/0.54539/-0.01923
2019 | 22 | 54 | 20 | 0.57000/0.52306/-0.04693
2020 | 13 | 42 | 13 | 0.88213/0.88894/+0.00681
2021 | 22 | 76 | 21 | 0.70687/0.70424/-0.00263
2022 | 17 | 52 | 15 | 0.79258/0.80865/+0.01607
2023 | 20 | 104 | 20 | 1.17827/1.20865/+0.03038
2024 | 11 | 37 | 11 | 0.84216/0.84610/+0.00395
2025 | 18 | 66 | 17 | 0.91016/0.94265/+0.03249
All | 170 | 537 | 160 | 0.74623/0.74384/-0.00239 (5/5)

no elapsed → position | N | K | E | wait
---|---|---|---|---
2016 | 14 | 25 | 5 | 0.34196/0.41805/+0.07609
2017 | 12 | 33 | 5 | 0.68436/0.57927/-0.10510
2018 | 21 | 48 | 11 | 0.51104/0.52521/+0.01417
2019 | 22 | 54 | 9 | 0.46339/0.56274/+0.09934
2020 | 13 | 42 | 12 | 1.03356/0.94985/-0.08371
2021 | 22 | 76 | 12 | 0.80711/0.67154/-0.13557
2022 | 17 | 52 | 10 | 0.72698/0.77158/+0.04461
2023 | 20 | 104 | 17 | 1.19582/1.22599/+0.03017
2024 | 11 | 37 | 8 | 0.75024/0.80962/+0.05938
2025 | 18 | 66 | 15 | 0.98891/0.88294/-0.10597
All | 170 | 537 | 104 | 0.74969/0.73983/-0.00986 (4/6)

**PPG**


legacy → pool | N | K | E | PPG
---|---|---|---|---
2016 | 14 | 14 | 14 | 3.07050/1.76185/-1.30866
2017 | 12 | 12 | 12 | 2.95222/3.95991/+1.00768
2018 | 21 | 21 | 21 | 3.47633/3.56778/+0.09146
2019 | 22 | 22 | 22 | 1.86769/1.68154/-0.18616
2020 | 13 | 13 | 13 | 3.70336/3.80208/+0.09872
2021 | 22 | 22 | 22 | 3.58615/3.33173/-0.25442
2022 | 17 | 17 | 17 | 2.84463/1.43211/-1.41251
2023 | 20 | 20 | 20 | 3.70126/3.07334/-0.62792
2024 | 11 | 11 | 11 | 2.08621/1.56779/-0.51841
2025 | 18 | 18 | 18 | 1.27116/1.11056/-0.16061
All | 170 | 170 | 170 | 2.86916/2.52868/-0.34048 (7/3)

legacy → landing | N | K | E | PPG
---|---|---|---|---
2016 | 14 | 14 | 14 | 3.07050/1.78275/-1.28775
2017 | 12 | 12 | 12 | 2.95222/3.93641/+0.98419
2018 | 21 | 21 | 21 | 3.47633/3.59232/+0.11599
2019 | 22 | 22 | 22 | 1.86769/1.79682/-0.07088
2020 | 13 | 13 | 13 | 3.70336/3.80614/+0.10278
2021 | 22 | 22 | 22 | 3.58615/3.39992/-0.18623
2022 | 17 | 17 | 17 | 2.84463/1.42701/-1.41762
2023 | 20 | 20 | 20 | 3.70126/3.04666/-0.65460
2024 | 11 | 11 | 11 | 2.08621/1.42330/-0.66291
2025 | 18 | 18 | 18 | 1.27116/1.12508/-0.14609
All | 170 | 170 | 170 | 2.86916/2.54437/-0.32480 (7/3)

pool → landing | N | K | E | PPG
---|---|---|---|---
2016 | 14 | 14 | 14 | 1.76185/1.78275/+0.02091
2017 | 12 | 12 | 12 | 3.95991/3.93641/-0.02350
2018 | 21 | 21 | 19 | 3.56778/3.59232/+0.02454
2019 | 22 | 22 | 20 | 1.68154/1.79682/+0.11528
2020 | 13 | 13 | 13 | 3.80208/3.80614/+0.00407
2021 | 22 | 22 | 22 | 3.33173/3.39992/+0.06819
2022 | 17 | 17 | 16 | 1.43211/1.42701/-0.00511
2023 | 20 | 20 | 20 | 3.07334/3.04666/-0.02668
2024 | 11 | 11 | 11 | 1.56779/1.42330/-0.14449
2025 | 18 | 18 | 18 | 1.11056/1.12508/+0.01452
All | 170 | 170 | 165 | 2.52868/2.54437/+0.01569 (4/6)

landing → position | N | K | E | PPG
---|---|---|---|---
2016 | 14 | 14 | 14 | 1.78275/2.09620/+0.31344
2017 | 12 | 12 | 12 | 3.93641/3.64147/-0.29494
2018 | 21 | 21 | 21 | 3.59232/3.48797/-0.10435
2019 | 22 | 22 | 19 | 1.79682/1.94076/+0.14395
2020 | 13 | 13 | 10 | 3.80614/3.69677/-0.10937
2021 | 22 | 22 | 22 | 3.39992/3.31275/-0.08717
2022 | 17 | 17 | 16 | 1.42701/1.54050/+0.11350
2023 | 20 | 20 | 18 | 3.04666/2.87504/-0.17162
2024 | 11 | 11 | 10 | 1.42330/1.56326/+0.13996
2025 | 18 | 18 | 17 | 1.12508/1.06773/-0.05734
All | 170 | 170 | 159 | 2.54437/2.52960/-0.01477 (6/4)

landing → need | N | K | E | PPG
---|---|---|---|---
2016 | 14 | 14 | 11 | 1.78275/1.91130/+0.12854
2017 | 12 | 12 | 7 | 3.93641/3.96857/+0.03216
2018 | 21 | 21 | 15 | 3.59232/3.55744/-0.03488
2019 | 22 | 22 | 18 | 1.79682/2.05862/+0.26181
2020 | 13 | 13 | 9 | 3.80614/3.79860/-0.00754
2021 | 22 | 22 | 16 | 3.39992/3.51559/+0.11567
2022 | 17 | 17 | 8 | 1.42701/1.48002/+0.05301
2023 | 20 | 20 | 12 | 3.04666/3.15077/+0.10411
2024 | 11 | 11 | 7 | 1.42330/1.42194/-0.00137
2025 | 18 | 18 | 12 | 1.12508/1.57375/+0.44867
All | 170 | 170 | 115 | 2.54437/2.66616/+0.12179 (3/7)

landing → lead | N | K | E | PPG
---|---|---|---|---
2016 | 14 | 14 | 14 | 1.78275/2.05926/+0.27650
2017 | 12 | 12 | 11 | 3.93641/4.00445/+0.06804
2018 | 21 | 21 | 21 | 3.59232/3.54734/-0.04497
2019 | 22 | 22 | 20 | 1.79682/1.96430/+0.16749
2020 | 13 | 13 | 13 | 3.80614/3.76380/-0.04235
2021 | 22 | 22 | 21 | 3.39992/3.40811/+0.00819
2022 | 17 | 17 | 16 | 1.42701/1.39207/-0.03493
2023 | 20 | 20 | 20 | 3.04666/3.01651/-0.03015
2024 | 11 | 11 | 11 | 1.42330/1.37364/-0.04966
2025 | 18 | 18 | 17 | 1.12508/1.19080/+0.06573
All | 170 | 170 | 164 | 2.54437/2.58259/+0.03822 (5/5)

**PTG**


legacy → pool | N | K | E | PTG
---|---|---|---|---
2016 | 20 | 20 | 20 | 1.71578/0.54784/-1.16794
2017 | 24 | 24 | 24 | 2.02015/1.36058/-0.65957
2018 | 48 | 48 | 48 | 1.93474/1.07294/-0.86181
2019 | 41 | 41 | 41 | 1.49114/0.72822/-0.76292
2020 | 48 | 48 | 48 | 1.76880/0.85065/-0.91815
2021 | 51 | 51 | 51 | 2.29322/1.11047/-1.18276
2022 | 51 | 51 | 51 | 1.85503/0.56560/-1.28943
2023 | 47 | 47 | 47 | 1.97659/0.88499/-1.09160
2024 | 45 | 45 | 45 | 1.35887/0.44709/-0.91178
2025 | 47 | 47 | 47 | 0.95891/0.44233/-0.51658
All | 422 | 422 | 422 | 1.73551/0.79095/-0.94456 (10/0)

legacy → landing | N | K | E | PTG
---|---|---|---|---
2016 | 20 | 20 | 20 | 1.71578/0.76698/-0.94880
2017 | 24 | 24 | 24 | 2.02015/1.29972/-0.72042
2018 | 48 | 48 | 48 | 1.93474/1.07908/-0.85566
2019 | 41 | 41 | 41 | 1.49114/0.73953/-0.75161
2020 | 48 | 48 | 48 | 1.76880/0.72939/-1.03941
2021 | 51 | 51 | 51 | 2.29322/1.04845/-1.24478
2022 | 51 | 51 | 51 | 1.85503/0.45400/-1.40104
2023 | 47 | 47 | 47 | 1.97659/0.74005/-1.23655
2024 | 45 | 45 | 45 | 1.35887/0.29985/-1.05902
2025 | 47 | 47 | 47 | 0.95891/0.34139/-0.61752
All | 422 | 422 | 422 | 1.73551/0.72181/-1.01370 (10/0)

pool → landing | N | K | E | PTG
---|---|---|---|---
2016 | 20 | 20 | 20 | 0.54784/0.76698/+0.21915
2017 | 24 | 24 | 24 | 1.36058/1.29972/-0.06085
2018 | 48 | 48 | 48 | 1.07294/1.07908/+0.00614
2019 | 41 | 41 | 41 | 0.72822/0.73953/+0.01131
2020 | 48 | 48 | 48 | 0.85065/0.72939/-0.12126
2021 | 51 | 51 | 51 | 1.11047/1.04845/-0.06202
2022 | 51 | 51 | 51 | 0.56560/0.45400/-0.11160
2023 | 47 | 47 | 47 | 0.88499/0.74005/-0.14494
2024 | 45 | 45 | 45 | 0.44709/0.29985/-0.14724
2025 | 47 | 47 | 47 | 0.44233/0.34139/-0.10094
All | 422 | 422 | 422 | 0.79095/0.72181/-0.06914 (7/3)

landing → position | N | K | E | PTG
---|---|---|---|---
2016 | 20 | 20 | 20 | 0.76698/1.03765/+0.27066
2017 | 24 | 24 | 24 | 1.29972/1.36478/+0.06505
2018 | 48 | 48 | 48 | 1.07908/1.15778/+0.07870
2019 | 41 | 41 | 37 | 0.73953/0.81756/+0.07803
2020 | 48 | 48 | 47 | 0.72939/0.71095/-0.01844
2021 | 51 | 51 | 51 | 1.04845/1.04444/-0.00401
2022 | 51 | 51 | 50 | 0.45400/0.46630/+0.01230
2023 | 47 | 47 | 47 | 0.74005/0.70800/-0.03205
2024 | 45 | 45 | 44 | 0.29985/0.30777/+0.00791
2025 | 47 | 47 | 47 | 0.34139/0.35667/+0.01528
All | 422 | 422 | 415 | 0.72181/0.75276/+0.03094 (3/7)

position → detail | N | K | E | PTG
---|---|---|---|---
2016 | 20 | 20 | 18 | 1.03765/1.19794/+0.16030
2017 | 24 | 24 | 21 | 1.36478/1.41048/+0.04570
2018 | 48 | 48 | 41 | 1.15778/1.23023/+0.07245
2019 | 41 | 41 | 32 | 0.81756/0.88323/+0.06567
2020 | 48 | 48 | 40 | 0.71095/0.70477/-0.00618
2021 | 51 | 51 | 46 | 1.04444/1.00196/-0.04248
2022 | 51 | 51 | 46 | 0.46630/0.46234/-0.00397
2023 | 47 | 47 | 40 | 0.70800/0.69742/-0.01058
2024 | 45 | 45 | 41 | 0.30777/0.36775/+0.05998
2025 | 47 | 47 | 45 | 0.35667/0.39897/+0.04230
All | 422 | 422 | 370 | 0.75276/0.78119/+0.02843 (4/6)

landing → need | N | K | E | PTG
---|---|---|---|---
2016 | 20 | 20 | 17 | 0.76698/0.85185/+0.08487
2017 | 24 | 24 | 17 | 1.29972/1.32828/+0.02856
2018 | 48 | 48 | 32 | 1.07908/1.08180/+0.00272
2019 | 41 | 41 | 34 | 0.73953/0.87967/+0.14015
2020 | 48 | 48 | 38 | 0.72939/0.72083/-0.00855
2021 | 51 | 51 | 41 | 1.04845/1.07689/+0.02844
2022 | 51 | 51 | 34 | 0.45400/0.47577/+0.02178
2023 | 47 | 47 | 28 | 0.74005/0.77886/+0.03881
2024 | 45 | 45 | 34 | 0.29985/0.31468/+0.01483
2025 | 47 | 47 | 37 | 0.34139/0.37195/+0.03056
All | 422 | 422 | 312 | 0.72181/0.75579/+0.03398 (1/9)

landing → lead | N | K | E | PTG
---|---|---|---|---
2016 | 20 | 20 | 20 | 0.76698/0.95269/+0.18571
2017 | 24 | 24 | 23 | 1.29972/1.32376/+0.02403
2018 | 48 | 48 | 48 | 1.07908/1.10704/+0.02796
2019 | 41 | 41 | 40 | 0.73953/0.80614/+0.06661
2020 | 48 | 48 | 47 | 0.72939/0.70478/-0.02460
2021 | 51 | 51 | 50 | 1.04845/1.05130/+0.00285
2022 | 51 | 51 | 48 | 0.45400/0.43754/-0.01646
2023 | 47 | 47 | 46 | 0.74005/0.73264/-0.00741
2024 | 45 | 45 | 45 | 0.29985/0.28981/-0.01004
2025 | 47 | 47 | 47 | 0.34139/0.32588/-0.01551
All | 422 | 422 | 414 | 0.72181/0.73357/+0.01175 (5/5)

legacy → position | N | K | E | PTG
---|---|---|---|---
2016 | 20 | 20 | 20 | 1.71578/1.03765/-0.67813
2017 | 24 | 24 | 24 | 2.02015/1.36478/-0.65537
2018 | 48 | 48 | 48 | 1.93474/1.15778/-0.77696
2019 | 41 | 41 | 41 | 1.49114/0.81756/-0.67358
2020 | 48 | 48 | 48 | 1.76880/0.71095/-1.05785
2021 | 51 | 51 | 51 | 2.29322/1.04444/-1.24878
2022 | 51 | 51 | 51 | 1.85503/0.46630/-1.38873
2023 | 47 | 47 | 47 | 1.97659/0.70800/-1.26859
2024 | 45 | 45 | 45 | 1.35887/0.30777/-1.05110
2025 | 47 | 47 | 47 | 0.95891/0.35667/-0.60224
All | 422 | 422 | 422 | 1.73551/0.75276/-0.98275 (10/0)

legacy → detail | N | K | E | PTG
---|---|---|---|---
2016 | 20 | 20 | 20 | 1.71578/1.19794/-0.51784
2017 | 24 | 24 | 24 | 2.02015/1.41048/-0.60967
2018 | 48 | 48 | 48 | 1.93474/1.23023/-0.70451
2019 | 41 | 41 | 41 | 1.49114/0.88323/-0.60791
2020 | 48 | 48 | 48 | 1.76880/0.70477/-1.06403
2021 | 51 | 51 | 51 | 2.29322/1.00196/-1.29126
2022 | 51 | 51 | 51 | 1.85503/0.46234/-1.39270
2023 | 47 | 47 | 47 | 1.97659/0.69742/-1.27918
2024 | 45 | 45 | 45 | 1.35887/0.36775/-0.99112
2025 | 47 | 47 | 47 | 0.95891/0.39897/-0.55993
All | 422 | 422 | 422 | 1.73551/0.78119/-0.95432 (10/0)

legacy → need | N | K | E | PTG
---|---|---|---|---
2016 | 20 | 20 | 20 | 1.71578/0.85185/-0.86393
2017 | 24 | 24 | 24 | 2.02015/1.32828/-0.69187
2018 | 48 | 48 | 48 | 1.93474/1.08180/-0.85294
2019 | 41 | 41 | 41 | 1.49114/0.87967/-0.61147
2020 | 48 | 48 | 48 | 1.76880/0.72083/-1.04797
2021 | 51 | 51 | 51 | 2.29322/1.07689/-1.21633
2022 | 51 | 51 | 51 | 1.85503/0.47577/-1.37926
2023 | 47 | 47 | 47 | 1.97659/0.77886/-1.19773
2024 | 45 | 45 | 45 | 1.35887/0.31468/-1.04419
2025 | 47 | 47 | 47 | 0.95891/0.37195/-0.58696
All | 422 | 422 | 422 | 1.73551/0.75579/-0.97972 (10/0)

legacy → lead | N | K | E | PTG
---|---|---|---|---
2016 | 20 | 20 | 20 | 1.71578/0.95269/-0.76309
2017 | 24 | 24 | 24 | 2.02015/1.32376/-0.69639
2018 | 48 | 48 | 48 | 1.93474/1.10704/-0.82771
2019 | 41 | 41 | 41 | 1.49114/0.80614/-0.68500
2020 | 48 | 48 | 48 | 1.76880/0.70478/-1.06402
2021 | 51 | 51 | 51 | 2.29322/1.05130/-1.24192
2022 | 51 | 51 | 51 | 1.85503/0.43754/-1.41750
2023 | 47 | 47 | 47 | 1.97659/0.73264/-1.24396
2024 | 45 | 45 | 45 | 1.35887/0.28981/-1.06906
2025 | 47 | 47 | 47 | 0.95891/0.32588/-0.63302
All | 422 | 422 | 422 | 1.73551/0.73357/-1.00194 (10/0)

**PTG holding prior PPR fixed**


legacy → pool | N | K | E | Fixed
---|---|---|---|---
2016 | 20 | 20 | 19 | 1.71578/0.92043/-0.79535
2017 | 24 | 24 | 23 | 2.02015/1.57945/-0.44070
2018 | 48 | 48 | 46 | 1.93474/1.40382/-0.53092
2019 | 41 | 41 | 37 | 1.49114/0.95511/-0.53603
2020 | 48 | 48 | 45 | 1.76880/1.05702/-0.71177
2021 | 51 | 51 | 50 | 2.29322/1.47789/-0.81533
2022 | 51 | 51 | 47 | 1.85503/1.06348/-0.79156
2023 | 47 | 47 | 45 | 1.97659/1.31759/-0.65900
2024 | 45 | 45 | 39 | 1.35887/0.75977/-0.59910
2025 | 47 | 47 | 41 | 0.95891/0.54591/-0.41300
All | 422 | 422 | 392 | 1.73551/1.10185/-0.63366 (10/0)

legacy → landing | N | K | E | Fixed
---|---|---|---|---
2016 | 20 | 20 | 19 | 1.71578/1.64482/-0.07097
2017 | 24 | 24 | 23 | 2.02015/1.95678/-0.06337
2018 | 48 | 48 | 46 | 1.93474/1.63225/-0.30250
2019 | 41 | 41 | 37 | 1.49114/0.86068/-0.63046
2020 | 48 | 48 | 45 | 1.76880/0.87239/-0.89641
2021 | 51 | 51 | 50 | 2.29322/1.40050/-0.89272
2022 | 51 | 51 | 47 | 1.85503/0.89854/-0.95650
2023 | 47 | 47 | 45 | 1.97659/1.10800/-0.86859
2024 | 45 | 45 | 39 | 1.35887/0.55073/-0.80814
2025 | 47 | 47 | 41 | 0.95891/0.38375/-0.57516
All | 422 | 422 | 392 | 1.73551/1.06046/-0.67504 (10/0)

pool → landing | N | K | E | Fixed
---|---|---|---|---
2016 | 20 | 20 | 19 | 0.92043/1.64482/+0.72439
2017 | 24 | 24 | 23 | 1.57945/1.95678/+0.37733
2018 | 48 | 48 | 46 | 1.40382/1.63225/+0.22843
2019 | 41 | 41 | 37 | 0.95511/0.86068/-0.09442
2020 | 48 | 48 | 45 | 1.05702/0.87239/-0.18464
2021 | 51 | 51 | 50 | 1.47789/1.40050/-0.07739
2022 | 51 | 51 | 47 | 1.06348/0.89854/-0.16494
2023 | 47 | 47 | 45 | 1.31759/1.10800/-0.20959
2024 | 45 | 45 | 39 | 0.75977/0.55073/-0.20903
2025 | 47 | 47 | 41 | 0.54591/0.38375/-0.16216
All | 422 | 422 | 392 | 1.10185/1.06046/-0.04138 (7/3)

#### 6+ prior PPR diagnostic

Each cell is baseline / candidate / change in loss. N counts distinct signings, K counts checkpoints. E counts signings with changed loss. E=0 is uninformative. Overall rows give years better/worse, excluding ties. N/A means no observed paired target. Contract is N/A in every season for every target (no dated deals). PPG has no elapsed detail at signing. Historical PPG is the unscaled prior.


**Play at signing**


legacy → pool | N | K | E | play | Brier
---|---|---|---|---|---
2016 | 4 | 4 | 4 | 0.26826/0.93211/+0.66384 | 0.05536/0.35865/+0.30329
2017 | 5 | 5 | 5 | 1.21119/0.54403/-0.66716 | 0.47889/0.17822/-0.30067
2018 | 10 | 10 | 10 | 0.73973/0.80291/+0.06318 | 0.26713/0.30203/+0.03490
2019 | 6 | 6 | 6 | 0.85759/0.81036/-0.04723 | 0.32007/0.30161/-0.01846
2020 | 11 | 11 | 11 | 0.91117/0.61135/-0.29981 | 0.34413/0.21140/-0.13273
2021 | 13 | 13 | 13 | 0.81226/0.74145/-0.07080 | 0.29971/0.27241/-0.02730
2022 | 10 | 10 | 10 | 0.97546/0.73816/-0.23729 | 0.37301/0.26850/-0.10451
2023 | 10 | 10 | 10 | 0.50399/0.77742/+0.27343 | 0.16125/0.29146/+0.13021
2024 | 2 | 2 | 2 | 1.44692/0.54354/-0.90338 | 0.58478/0.17582/-0.40895
2025 | 1 | 1 | 1 | 0.26826/0.93650/+0.66823 | 0.05536/0.36967/+0.31430
All | 72 | 72 | 72 | 0.80848/0.73449/-0.07399 (6/4) | 0.29801/0.26866/-0.02935 (6/4)

legacy → landing | N | K | E | play | Brier
---|---|---|---|---|---
2016 | 4 | 4 | 4 | 0.26826/0.34103/+0.07276 | 0.05536/0.09165/+0.03629
2017 | 5 | 5 | 5 | 1.21119/0.91776/-0.29343 | 0.47889/0.35333/-0.12556
2018 | 10 | 10 | 10 | 0.73973/0.91025/+0.17052 | 0.26713/0.34137/+0.07425
2019 | 6 | 6 | 6 | 0.85759/0.45472/-0.40288 | 0.32007/0.13837/-0.18170
2020 | 11 | 11 | 11 | 0.91117/0.60060/-0.31057 | 0.34413/0.21465/-0.12949
2021 | 13 | 13 | 13 | 0.81226/0.59508/-0.21717 | 0.29971/0.20609/-0.09362
2022 | 10 | 10 | 10 | 0.97546/0.56712/-0.40834 | 0.37301/0.18928/-0.18373
2023 | 10 | 10 | 10 | 0.50399/0.77772/+0.27373 | 0.16125/0.28716/+0.12591
2024 | 2 | 2 | 2 | 1.44692/0.32352/-1.12340 | 0.58478/0.07640/-0.50838
2025 | 1 | 1 | 1 | 0.26826/1.46311/+1.19485 | 0.05536/0.59057/+0.53521
All | 72 | 72 | 72 | 0.80848/0.66229/-0.14619 (6/4) | 0.29801/0.23507/-0.06294 (6/4)

pool → landing | N | K | E | play | Brier
---|---|---|---|---|---
2016 | 4 | 4 | 4 | 0.93211/0.34103/-0.59108 | 0.35865/0.09165/-0.26700
2017 | 5 | 5 | 5 | 0.54403/0.91776/+0.37373 | 0.17822/0.35333/+0.17511
2018 | 10 | 10 | 10 | 0.80291/0.91025/+0.10734 | 0.30203/0.34137/+0.03934
2019 | 6 | 6 | 6 | 0.81036/0.45472/-0.35564 | 0.30161/0.13837/-0.16323
2020 | 11 | 11 | 11 | 0.61135/0.60060/-0.01075 | 0.21140/0.21465/+0.00325
2021 | 13 | 13 | 13 | 0.74145/0.59508/-0.14637 | 0.27241/0.20609/-0.06632
2022 | 10 | 10 | 10 | 0.73816/0.56712/-0.17104 | 0.26850/0.18928/-0.07921
2023 | 10 | 10 | 10 | 0.77742/0.77772/+0.00030 | 0.29146/0.28716/-0.00430
2024 | 2 | 2 | 2 | 0.54354/0.32352/-0.22002 | 0.17582/0.07640/-0.09942
2025 | 1 | 1 | 1 | 0.93650/1.46311/+0.52661 | 0.36967/0.59057/+0.22090
All | 72 | 72 | 72 | 0.73449/0.66229/-0.07220 (6/4) | 0.26866/0.23507/-0.03358 (6/4)

landing → position | N | K | E | play | Brier
---|---|---|---|---|---
2016 | 4 | 4 | 4 | 0.34103/0.21652/-0.12451 | 0.09165/0.05163/-0.04002
2017 | 5 | 5 | 5 | 0.91776/0.73082/-0.18694 | 0.35333/0.28368/-0.06965
2018 | 10 | 10 | 10 | 0.91025/0.90882/-0.00143 | 0.34137/0.33485/-0.00652
2019 | 6 | 6 | 4 | 0.45472/0.39111/-0.06361 | 0.13837/0.11203/-0.02634
2020 | 11 | 11 | 11 | 0.60060/0.68855/+0.08795 | 0.21465/0.25026/+0.03562
2021 | 13 | 13 | 13 | 0.59508/0.52935/-0.06573 | 0.20609/0.17748/-0.02860
2022 | 10 | 10 | 9 | 0.56712/0.53028/-0.03684 | 0.18928/0.17165/-0.01763
2023 | 10 | 10 | 10 | 0.77772/0.80024/+0.02251 | 0.28716/0.29949/+0.01233
2024 | 2 | 2 | 2 | 0.32352/0.30323/-0.02029 | 0.07640/0.06972/-0.00667
2025 | 1 | 1 | 1 | 1.46311/1.88125/+0.41814 | 0.59057/0.71843/+0.12786
All | 72 | 72 | 69 | 0.66229/0.64172/-0.02058 (7/3) | 0.23507/0.22604/-0.00903 (7/3)

position → detail | N | K | E | play | Brier
---|---|---|---|---|---
2016 | 4 | 4 | 4 | 0.21652/0.22149/+0.00497 | 0.05163/0.05560/+0.00397
2017 | 5 | 5 | 3 | 0.73082/0.66505/-0.06577 | 0.28368/0.25525/-0.02843
2018 | 10 | 10 | 8 | 0.90882/0.89562/-0.01320 | 0.33485/0.32132/-0.01353
2019 | 6 | 6 | 4 | 0.39111/0.39415/+0.00304 | 0.11203/0.11361/+0.00158
2020 | 11 | 11 | 9 | 0.68855/0.72297/+0.03442 | 0.25026/0.26493/+0.01467
2021 | 13 | 13 | 11 | 0.52935/0.54426/+0.01490 | 0.17748/0.18578/+0.00829
2022 | 10 | 10 | 8 | 0.53028/0.54848/+0.01820 | 0.17165/0.17977/+0.00812
2023 | 10 | 10 | 7 | 0.80024/0.80542/+0.00518 | 0.29949/0.29858/-0.00090
2024 | 2 | 2 | 2 | 0.30323/0.34416/+0.04093 | 0.06972/0.08479/+0.01507
2025 | 1 | 1 | 1 | 1.88125/1.53513/-0.34613 | 0.71843/0.61555/-0.10287
All | 72 | 72 | 57 | 0.64172/0.64337/+0.00165 (3/7) | 0.22604/0.22627/+0.00023 (4/6)

landing → need | N | K | E | play | Brier
---|---|---|---|---|---
2016 | 4 | 4 | 2 | 0.34103/0.29419/-0.04684 | 0.09165/0.07344/-0.01821
2017 | 5 | 5 | 3 | 0.91776/1.01616/+0.09840 | 0.35333/0.38997/+0.03664
2018 | 10 | 10 | 7 | 0.91025/0.91160/+0.00136 | 0.34137/0.34177/+0.00040
2019 | 6 | 6 | 5 | 0.45472/0.41514/-0.03957 | 0.13837/0.12135/-0.01703
2020 | 11 | 11 | 10 | 0.60060/0.61520/+0.01460 | 0.21465/0.22396/+0.00932
2021 | 13 | 13 | 12 | 0.59508/0.62850/+0.03341 | 0.20609/0.22034/+0.01426
2022 | 10 | 10 | 9 | 0.56712/0.57646/+0.00934 | 0.18928/0.19392/+0.00464
2023 | 10 | 10 | 6 | 0.77772/0.84313/+0.06541 | 0.28716/0.30790/+0.02074
2024 | 2 | 2 | 2 | 0.32352/0.29576/-0.02776 | 0.07640/0.06596/-0.01044
2025 | 1 | 1 | 1 | 1.46311/1.38252/-0.08059 | 0.59057/0.56108/-0.02948
All | 72 | 72 | 57 | 0.66229/0.68017/+0.01788 (4/6) | 0.23507/0.24206/+0.00699 (4/6)

landing → lead | N | K | E | play | Brier
---|---|---|---|---|---
2016 | 4 | 4 | 4 | 0.34103/0.23562/-0.10541 | 0.09165/0.05003/-0.04162
2017 | 5 | 5 | 5 | 0.91776/1.12265/+0.20489 | 0.35333/0.41651/+0.06317
2018 | 10 | 10 | 10 | 0.91025/0.97807/+0.06782 | 0.34137/0.35914/+0.01777
2019 | 6 | 6 | 5 | 0.45472/0.41600/-0.03871 | 0.13837/0.12171/-0.01667
2020 | 11 | 11 | 11 | 0.60060/0.61422/+0.01362 | 0.21465/0.22375/+0.00911
2021 | 13 | 13 | 13 | 0.59508/0.58097/-0.01412 | 0.20609/0.19992/-0.00617
2022 | 10 | 10 | 9 | 0.56712/0.54275/-0.02437 | 0.18928/0.17956/-0.00972
2023 | 10 | 10 | 9 | 0.77772/0.77558/-0.00215 | 0.28716/0.28959/+0.00244
2024 | 2 | 2 | 2 | 0.32352/0.27197/-0.05155 | 0.07640/0.05670/-0.01970
2025 | 1 | 1 | 1 | 1.46311/1.60236/+0.13924 | 0.59057/0.63773/+0.04716
All | 72 | 72 | 69 | 0.66229/0.67321/+0.01092 (6/4) | 0.23507/0.23760/+0.00253 (5/5)

**Play at risk**


legacy → pool | N | K | E | play | Brier
---|---|---|---|---|---
2016 | 4 | 7 | 4 | 0.31678/1.03619/+0.71941 | 0.07662/0.40408/+0.32746
2017 | 5 | 33 | 5 | 0.72554/0.33046/-0.39508 | 0.26839/0.09486/-0.17353
2018 | 10 | 57 | 10 | 0.51671/0.85888/+0.34217 | 0.17001/0.32117/+0.15115
2019 | 6 | 23 | 6 | 0.60670/0.69776/+0.09106 | 0.21348/0.25663/+0.04315
2020 | 11 | 41 | 11 | 0.75194/0.62720/-0.12474 | 0.27618/0.22341/-0.05277
2021 | 13 | 52 | 13 | 0.59420/0.69767/+0.10347 | 0.20561/0.25813/+0.05252
2022 | 10 | 56 | 10 | 0.64449/0.60117/-0.04332 | 0.22780/0.21589/-0.01191
2023 | 10 | 68 | 10 | 0.60485/1.09148/+0.48663 | 0.16321/0.40196/+0.23875
2024 | 2 | 15 | 2 | 0.86970/0.23884/-0.63086 | 0.33259/0.05451/-0.27808
2025 | 1 | 5 | 1 | 0.48742/1.37520/+0.88778 | 0.15181/0.55080/+0.39898
All | 72 | 357 | 72 | 0.61692/0.74057/+0.12365 (4/6) | 0.20927/0.27074/+0.06147 (4/6)

legacy → landing | N | K | E | play | Brier
---|---|---|---|---|---
2016 | 4 | 7 | 4 | 0.31678/0.48783/+0.17105 | 0.07662/0.15809/+0.08147
2017 | 5 | 33 | 5 | 0.72554/0.31191/-0.41363 | 0.26839/0.08676/-0.18162
2018 | 10 | 57 | 10 | 0.51671/0.77947/+0.26276 | 0.17001/0.27640/+0.10638
2019 | 6 | 23 | 6 | 0.60670/0.38006/-0.22664 | 0.21348/0.11200/-0.10147
2020 | 11 | 41 | 11 | 0.75194/0.59897/-0.15296 | 0.27618/0.21411/-0.06207
2021 | 13 | 52 | 13 | 0.59420/0.50835/-0.08585 | 0.20561/0.16855/-0.03706
2022 | 10 | 56 | 10 | 0.64449/0.47956/-0.16493 | 0.22780/0.15993/-0.06788
2023 | 10 | 68 | 10 | 0.60485/1.02887/+0.42402 | 0.16321/0.36319/+0.19997
2024 | 2 | 15 | 2 | 0.86970/0.18579/-0.68391 | 0.33259/0.03436/-0.29823
2025 | 1 | 5 | 1 | 0.48742/1.55069/+1.06327 | 0.15181/0.62039/+0.46857
All | 72 | 357 | 72 | 0.61692/0.60819/-0.00873 (6/4) | 0.20927/0.20790/-0.00137 (6/4)

pool → landing | N | K | E | play | Brier
---|---|---|---|---|---
2016 | 4 | 7 | 4 | 1.03619/0.48783/-0.54836 | 0.40408/0.15809/-0.24599
2017 | 5 | 33 | 5 | 0.33046/0.31191/-0.01855 | 0.09486/0.08676/-0.00809
2018 | 10 | 57 | 10 | 0.85888/0.77947/-0.07941 | 0.32117/0.27640/-0.04477
2019 | 6 | 23 | 6 | 0.69776/0.38006/-0.31770 | 0.25663/0.11200/-0.14463
2020 | 11 | 41 | 11 | 0.62720/0.59897/-0.02823 | 0.22341/0.21411/-0.00930
2021 | 13 | 52 | 13 | 0.69767/0.50835/-0.18932 | 0.25813/0.16855/-0.08958
2022 | 10 | 56 | 10 | 0.60117/0.47956/-0.12161 | 0.21589/0.15993/-0.05596
2023 | 10 | 68 | 10 | 1.09148/1.02887/-0.06261 | 0.40196/0.36319/-0.03878
2024 | 2 | 15 | 2 | 0.23884/0.18579/-0.05304 | 0.05451/0.03436/-0.02015
2025 | 1 | 5 | 1 | 1.37520/1.55069/+0.17549 | 0.55080/0.62039/+0.06959
All | 72 | 357 | 72 | 0.74057/0.60819/-0.13237 (9/1) | 0.27074/0.20790/-0.06284 (9/1)

landing → position | N | K | E | play | Brier
---|---|---|---|---|---
2016 | 4 | 7 | 4 | 0.48783/0.38888/-0.09895 | 0.15809/0.12635/-0.03174
2017 | 5 | 33 | 5 | 0.31191/0.25918/-0.05274 | 0.08676/0.06997/-0.01680
2018 | 10 | 57 | 10 | 0.77947/0.76711/-0.01237 | 0.27640/0.27419/-0.00221
2019 | 6 | 23 | 4 | 0.38006/0.31761/-0.06244 | 0.11200/0.08535/-0.02665
2020 | 11 | 41 | 11 | 0.59897/0.64976/+0.05079 | 0.21411/0.23275/+0.01864
2021 | 13 | 52 | 13 | 0.50835/0.46618/-0.04217 | 0.16855/0.15227/-0.01629
2022 | 10 | 56 | 9 | 0.47956/0.43666/-0.04289 | 0.15993/0.14053/-0.01940
2023 | 10 | 68 | 10 | 1.02887/0.95507/-0.07381 | 0.36319/0.34384/-0.01935
2024 | 2 | 15 | 2 | 0.18579/0.19697/+0.01118 | 0.03436/0.03808/+0.00373
2025 | 1 | 5 | 1 | 1.55069/1.90804/+0.35735 | 0.62039/0.71796/+0.09758
All | 72 | 357 | 69 | 0.60819/0.58132/-0.02687 (7/3) | 0.20790/0.19843/-0.00947 (7/3)

position → detail | N | K | E | play | Brier
---|---|---|---|---|---
2016 | 4 | 7 | 4 | 0.38888/0.40073/+0.01185 | 0.12635/0.13383/+0.00748
2017 | 5 | 33 | 3 | 0.25918/0.23468/-0.02450 | 0.06997/0.06208/-0.00788
2018 | 10 | 57 | 8 | 0.76711/0.75267/-0.01443 | 0.27419/0.26756/-0.00662
2019 | 6 | 23 | 4 | 0.31761/0.32414/+0.00652 | 0.08535/0.08717/+0.00182
2020 | 11 | 41 | 9 | 0.64976/0.65025/+0.00049 | 0.23275/0.23390/+0.00115
2021 | 13 | 52 | 11 | 0.46618/0.47933/+0.01315 | 0.15227/0.15886/+0.00659
2022 | 10 | 56 | 8 | 0.43666/0.43025/-0.00641 | 0.14053/0.13704/-0.00349
2023 | 10 | 68 | 7 | 0.95507/0.96888/+0.01381 | 0.34384/0.34382/-0.00002
2024 | 2 | 15 | 2 | 0.19697/0.21492/+0.01795 | 0.03808/0.04503/+0.00695
2025 | 1 | 5 | 1 | 1.90804/1.89635/-0.01169 | 0.71796/0.69047/-0.02749
All | 72 | 357 | 57 | 0.58132/0.58263/+0.00131 (4/6) | 0.19843/0.19822/-0.00021 (5/5)

landing → need | N | K | E | play | Brier
---|---|---|---|---|---
2016 | 4 | 7 | 2 | 0.48783/0.44098/-0.04684 | 0.15809/0.13988/-0.01821
2017 | 5 | 33 | 3 | 0.31191/0.32817/+0.01625 | 0.08676/0.09383/+0.00707
2018 | 10 | 57 | 8 | 0.77947/0.75506/-0.02442 | 0.27640/0.26759/-0.00881
2019 | 6 | 23 | 5 | 0.38006/0.33889/-0.04117 | 0.11200/0.09394/-0.01806
2020 | 11 | 41 | 10 | 0.59897/0.59595/-0.00302 | 0.21411/0.21415/+0.00004
2021 | 13 | 52 | 12 | 0.50835/0.52559/+0.01723 | 0.16855/0.17367/+0.00512
2022 | 10 | 56 | 9 | 0.47956/0.47046/-0.00910 | 0.15993/0.15625/-0.00368
2023 | 10 | 68 | 6 | 1.02887/1.06398/+0.03511 | 0.36319/0.37161/+0.00842
2024 | 2 | 15 | 2 | 0.18579/0.19244/+0.00665 | 0.03436/0.03544/+0.00108
2025 | 1 | 5 | 1 | 1.55069/1.55925/+0.00856 | 0.62039/0.61976/-0.00063
All | 72 | 357 | 58 | 0.60819/0.60646/-0.00173 (5/5) | 0.20790/0.20626/-0.00164 (5/5)

landing → lead | N | K | E | play | Brier
---|---|---|---|---|---
2016 | 4 | 7 | 4 | 0.48783/0.40077/-0.08706 | 0.15809/0.12138/-0.03670
2017 | 5 | 33 | 5 | 0.31191/0.36272/+0.05081 | 0.08676/0.10568/+0.01892
2018 | 10 | 57 | 10 | 0.77947/0.81547/+0.03599 | 0.27640/0.27812/+0.00172
2019 | 6 | 23 | 5 | 0.38006/0.33285/-0.04721 | 0.11200/0.09236/-0.01965
2020 | 11 | 41 | 11 | 0.59897/0.63170/+0.03273 | 0.21411/0.22714/+0.01303
2021 | 13 | 52 | 13 | 0.50835/0.46157/-0.04679 | 0.16855/0.14949/-0.01906
2022 | 10 | 56 | 9 | 0.47956/0.44320/-0.03636 | 0.15993/0.14631/-0.01362
2023 | 10 | 68 | 9 | 1.02887/1.00090/-0.02797 | 0.36319/0.34840/-0.01479
2024 | 2 | 15 | 2 | 0.18579/0.15864/-0.02715 | 0.03436/0.02574/-0.00862
2025 | 1 | 5 | 1 | 1.55069/1.74051/+0.18981 | 0.62039/0.67922/+0.05884
All | 72 | 357 | 69 | 0.60819/0.59745/-0.01074 (6/4) | 0.20790/0.20096/-0.00694 (6/4)

no elapsed → position | N | K | E | play | Brier
---|---|---|---|---|---
2016 | 4 | 7 | 1 | 0.21681/0.38888/+0.17207 | 0.05170/0.12635/+0.07465
2017 | 5 | 33 | 4 | 0.54773/0.25918/-0.28855 | 0.19647/0.06997/-0.12651
2018 | 10 | 57 | 9 | 0.89444/0.76711/-0.12734 | 0.31976/0.27419/-0.04558
2019 | 6 | 23 | 3 | 0.36301/0.31761/-0.04540 | 0.10391/0.08535/-0.01856
2020 | 11 | 41 | 10 | 0.66952/0.64976/-0.01976 | 0.24770/0.23275/-0.01494
2021 | 13 | 52 | 8 | 0.51285/0.46618/-0.04667 | 0.17268/0.15227/-0.02042
2022 | 10 | 56 | 8 | 0.47256/0.43666/-0.03590 | 0.15251/0.14053/-0.01198
2023 | 10 | 68 | 8 | 0.86715/0.95507/+0.08791 | 0.32309/0.34384/+0.02075
2024 | 2 | 15 | 2 | 0.18631/0.19697/+0.01067 | 0.03409/0.03808/+0.00400
2025 | 1 | 5 | 1 | 1.88125/1.90804/+0.02679 | 0.71843/0.71796/-0.00046
All | 72 | 357 | 54 | 0.61682/0.58132/-0.03550 (6/4) | 0.21559/0.19843/-0.01716 (7/3)

**Wait at signing**


legacy → pool | N | K | E | wait
---|---|---|---|---
2016 | 4 | 4 | 4 | 0.90054/0.83515/-0.06540
2017 | 1 | 1 | 1 | 1.07692/1.17448/+0.09755
2018 | 6 | 6 | 6 | 1.16306/0.88045/-0.28261
2019 | 3 | 3 | 2 | 0.40585/0.36206/-0.04379
2020 | 5 | 5 | 5 | 1.04968/0.87905/-0.17063
2021 | 7 | 7 | 7 | 0.75881/0.62203/-0.13678
2022 | 4 | 4 | 4 | 0.55724/0.59684/+0.03961
2023 | 8 | 8 | 8 | 2.17522/2.42475/+0.24954
2024 | 0 | 0 | 0 | N/A
2025 | 1 | 1 | 1 | 1.65972/1.66031/+0.00059
All | 39 | 39 | 38 | 1.14681/1.10459/-0.04222 (5/4)

legacy → landing | N | K | E | wait
---|---|---|---|---
2016 | 4 | 4 | 4 | 0.90054/0.60969/-0.29085
2017 | 1 | 1 | 1 | 1.07692/0.27348/-0.80345
2018 | 6 | 6 | 6 | 1.16306/0.83244/-0.33062
2019 | 3 | 3 | 2 | 0.40585/0.09336/-0.31249
2020 | 5 | 5 | 5 | 1.04968/0.72994/-0.31974
2021 | 7 | 7 | 7 | 0.75881/0.29277/-0.46604
2022 | 4 | 4 | 4 | 0.55724/0.43190/-0.12533
2023 | 8 | 8 | 8 | 2.17522/1.78299/-0.39223
2024 | 0 | 0 | 0 | N/A
2025 | 1 | 1 | 1 | 1.65972/1.03595/-0.62377
All | 39 | 39 | 38 | 1.14681/0.78753/-0.35928 (9/0)

pool → landing | N | K | E | wait
---|---|---|---|---
2016 | 4 | 4 | 4 | 0.83515/0.60969/-0.22546
2017 | 1 | 1 | 1 | 1.17448/0.27348/-0.90100
2018 | 6 | 6 | 6 | 0.88045/0.83244/-0.04801
2019 | 3 | 3 | 2 | 0.36206/0.09336/-0.26869
2020 | 5 | 5 | 5 | 0.87905/0.72994/-0.14910
2021 | 7 | 7 | 7 | 0.62203/0.29277/-0.32926
2022 | 4 | 4 | 3 | 0.59684/0.43190/-0.16494
2023 | 8 | 8 | 8 | 2.42475/1.78299/-0.64177
2024 | 0 | 0 | 0 | N/A
2025 | 1 | 1 | 1 | 1.66031/1.03595/-0.62436
All | 39 | 39 | 37 | 1.10459/0.78753/-0.31707 (9/0)

landing → position | N | K | E | wait
---|---|---|---|---
2016 | 4 | 4 | 4 | 0.60969/0.70883/+0.09914
2017 | 1 | 1 | 1 | 0.27348/0.15169/-0.12179
2018 | 6 | 6 | 6 | 0.83244/0.75087/-0.08157
2019 | 3 | 3 | 2 | 0.09336/0.05264/-0.04073
2020 | 5 | 5 | 4 | 0.72994/0.65543/-0.07451
2021 | 7 | 7 | 7 | 0.29277/0.31833/+0.02556
2022 | 4 | 4 | 3 | 0.43190/0.45116/+0.01926
2023 | 8 | 8 | 6 | 1.78299/1.64440/-0.13859
2024 | 0 | 0 | 0 | N/A
2025 | 1 | 1 | 1 | 1.03595/1.25288/+0.21693
All | 39 | 39 | 34 | 0.78753/0.75303/-0.03449 (5/4)

position → detail | N | K | E | wait
---|---|---|---|---
2016 | 4 | 4 | 4 | 0.70883/0.70823/-0.00060
2017 | 1 | 1 | 1 | 0.15169/0.10534/-0.04635
2018 | 6 | 6 | 5 | 0.75087/0.71266/-0.03821
2019 | 3 | 3 | 2 | 0.05264/0.04350/-0.00914
2020 | 5 | 5 | 4 | 0.65543/0.60831/-0.04712
2021 | 7 | 7 | 4 | 0.31833/0.33006/+0.01173
2022 | 4 | 4 | 3 | 0.45116/0.53534/+0.08418
2023 | 8 | 8 | 5 | 1.64440/1.63243/-0.01197
2024 | 0 | 0 | 0 | N/A
2025 | 1 | 1 | 1 | 1.25288/1.26442/+0.01154
All | 39 | 39 | 29 | 0.75303/0.74774/-0.00529 (6/3)

landing → need | N | K | E | wait
---|---|---|---|---
2016 | 4 | 4 | 2 | 0.60969/0.57112/-0.03857
2017 | 1 | 1 | 0 | 0.27348/0.27348/+0.00000
2018 | 6 | 6 | 6 | 0.83244/0.81491/-0.01753
2019 | 3 | 3 | 2 | 0.09336/0.04356/-0.04981
2020 | 5 | 5 | 4 | 0.72994/0.73733/+0.00739
2021 | 7 | 7 | 6 | 0.29277/0.28892/-0.00385
2022 | 4 | 4 | 2 | 0.43190/0.41478/-0.01712
2023 | 8 | 8 | 6 | 1.78299/1.78926/+0.00627
2024 | 0 | 0 | 0 | N/A
2025 | 1 | 1 | 1 | 1.03595/0.83781/-0.19813
All | 39 | 39 | 29 | 0.78753/0.77175/-0.01578 (6/2)

landing → lead | N | K | E | wait
---|---|---|---|---
2016 | 4 | 4 | 4 | 0.60969/0.63093/+0.02124
2017 | 1 | 1 | 1 | 0.27348/0.22405/-0.04943
2018 | 6 | 6 | 6 | 0.83244/0.84642/+0.01399
2019 | 3 | 3 | 2 | 0.09336/0.04029/-0.05307
2020 | 5 | 5 | 5 | 0.72994/0.73433/+0.00438
2021 | 7 | 7 | 7 | 0.29277/0.30392/+0.01115
2022 | 4 | 4 | 3 | 0.43190/0.41841/-0.01349
2023 | 8 | 8 | 8 | 1.78299/1.82728/+0.04429
2024 | 0 | 0 | 0 | N/A
2025 | 1 | 1 | 1 | 1.03595/0.95570/-0.08025
All | 39 | 39 | 37 | 0.78753/0.79471/+0.00719 (4/5)

**Wait at risk**


legacy → pool | N | K | E | wait
---|---|---|---|---
2016 | 4 | 7 | 4 | 1.07933/0.78941/-0.28993
2017 | 1 | 1 | 1 | 1.07692/1.17448/+0.09755
2018 | 6 | 16 | 6 | 1.04514/0.66664/-0.37850
2019 | 3 | 3 | 2 | 0.40585/0.36206/-0.04379
2020 | 5 | 14 | 5 | 1.28883/0.83163/-0.45720
2021 | 7 | 12 | 7 | 0.98834/0.58817/-0.40017
2022 | 4 | 8 | 4 | 0.68720/0.61840/-0.06880
2023 | 8 | 40 | 8 | 1.12452/1.31333/+0.18881
2024 | 0 | 0 | 0 | N/A
2025 | 1 | 5 | 1 | 1.35694/0.87543/-0.48152
All | 39 | 106 | 38 | 1.00890/0.80895/-0.19995 (7/2)

legacy → landing | N | K | E | wait
---|---|---|---|---
2016 | 4 | 7 | 4 | 1.07933/0.42279/-0.65655
2017 | 1 | 1 | 1 | 1.07692/0.27348/-0.80345
2018 | 6 | 16 | 6 | 1.04514/0.62349/-0.42165
2019 | 3 | 3 | 2 | 0.40585/0.09336/-0.31249
2020 | 5 | 14 | 5 | 1.28883/0.77154/-0.51729
2021 | 7 | 12 | 7 | 0.98834/0.31691/-0.67143
2022 | 4 | 8 | 4 | 0.68720/0.50852/-0.17868
2023 | 8 | 40 | 8 | 1.12452/1.11030/-0.01422
2024 | 0 | 0 | 0 | N/A
2025 | 1 | 5 | 1 | 1.35694/0.79952/-0.55742
All | 39 | 106 | 38 | 1.00890/0.60969/-0.39922 (9/0)

pool → landing | N | K | E | wait
---|---|---|---|---
2016 | 4 | 7 | 4 | 0.78941/0.42279/-0.36662
2017 | 1 | 1 | 1 | 1.17448/0.27348/-0.90100
2018 | 6 | 16 | 6 | 0.66664/0.62349/-0.04315
2019 | 3 | 3 | 2 | 0.36206/0.09336/-0.26869
2020 | 5 | 14 | 5 | 0.83163/0.77154/-0.06009
2021 | 7 | 12 | 7 | 0.58817/0.31691/-0.27126
2022 | 4 | 8 | 3 | 0.61840/0.50852/-0.10987
2023 | 8 | 40 | 8 | 1.31333/1.11030/-0.20303
2024 | 0 | 0 | 0 | N/A
2025 | 1 | 5 | 1 | 0.87543/0.79952/-0.07591
All | 39 | 106 | 37 | 0.80895/0.60969/-0.19927 (9/0)

landing → position | N | K | E | wait
---|---|---|---|---
2016 | 4 | 7 | 4 | 0.42279/0.45326/+0.03048
2017 | 1 | 1 | 1 | 0.27348/0.15169/-0.12179
2018 | 6 | 16 | 6 | 0.62349/0.57912/-0.04436
2019 | 3 | 3 | 2 | 0.09336/0.05264/-0.04073
2020 | 5 | 14 | 4 | 0.77154/0.74125/-0.03029
2021 | 7 | 12 | 7 | 0.31691/0.35211/+0.03520
2022 | 4 | 8 | 3 | 0.50852/0.50959/+0.00107
2023 | 8 | 40 | 6 | 1.11030/1.03315/-0.07716
2024 | 0 | 0 | 0 | N/A
2025 | 1 | 5 | 1 | 0.79952/0.93719/+0.13767
All | 39 | 106 | 34 | 0.60969/0.58998/-0.01971 (5/4)

position → detail | N | K | E | wait
---|---|---|---|---
2016 | 4 | 7 | 4 | 0.45326/0.44884/-0.00442
2017 | 1 | 1 | 1 | 0.15169/0.10534/-0.04635
2018 | 6 | 16 | 5 | 0.57912/0.53246/-0.04667
2019 | 3 | 3 | 2 | 0.05264/0.04350/-0.00914
2020 | 5 | 14 | 4 | 0.74125/0.69109/-0.05016
2021 | 7 | 12 | 4 | 0.35211/0.36658/+0.01447
2022 | 4 | 8 | 3 | 0.50959/0.58355/+0.07396
2023 | 8 | 40 | 5 | 1.03315/1.02829/-0.00486
2024 | 0 | 0 | 0 | N/A
2025 | 1 | 5 | 1 | 0.93719/0.96437/+0.02718
All | 39 | 106 | 29 | 0.58998/0.58391/-0.00607 (6/3)

landing → need | N | K | E | wait
---|---|---|---|---
2016 | 4 | 7 | 2 | 0.42279/0.38422/-0.03857
2017 | 1 | 1 | 0 | 0.27348/0.27348/+0.00000
2018 | 6 | 16 | 6 | 0.62349/0.62178/-0.00171
2019 | 3 | 3 | 2 | 0.09336/0.04356/-0.04981
2020 | 5 | 14 | 4 | 0.77154/0.74760/-0.02394
2021 | 7 | 12 | 6 | 0.31691/0.31019/-0.00672
2022 | 4 | 8 | 2 | 0.50852/0.49140/-0.01712
2023 | 8 | 40 | 6 | 1.11030/1.07201/-0.03830
2024 | 0 | 0 | 0 | N/A
2025 | 1 | 5 | 1 | 0.79952/0.81485/+0.01533
All | 39 | 106 | 29 | 0.60969/0.58814/-0.02154 (7/1)

landing → lead | N | K | E | wait
---|---|---|---|---
2016 | 4 | 7 | 4 | 0.42279/0.41560/-0.00719
2017 | 1 | 1 | 1 | 0.27348/0.22405/-0.04943
2018 | 6 | 16 | 6 | 0.62349/0.61634/-0.00715
2019 | 3 | 3 | 2 | 0.09336/0.04029/-0.05307
2020 | 5 | 14 | 5 | 0.77154/0.74963/-0.02191
2021 | 7 | 12 | 7 | 0.31691/0.30488/-0.01202
2022 | 4 | 8 | 3 | 0.50852/0.48687/-0.02165
2023 | 8 | 40 | 8 | 1.11030/1.11350/+0.00320
2024 | 0 | 0 | 0 | N/A
2025 | 1 | 5 | 1 | 0.79952/0.84343/+0.04390
All | 39 | 106 | 37 | 0.60969/0.59709/-0.01259 (7/2)

no elapsed → position | N | K | E | wait
---|---|---|---|---
2016 | 4 | 7 | 1 | 0.41997/0.45326/+0.03329
2017 | 1 | 1 | 0 | 0.15169/0.15169/+0.00000
2018 | 6 | 16 | 5 | 0.57592/0.57912/+0.00320
2019 | 3 | 3 | 0 | 0.05264/0.05264/+0.00000
2020 | 5 | 14 | 4 | 0.86449/0.74125/-0.12324
2021 | 7 | 12 | 2 | 0.38878/0.35211/-0.03667
2022 | 4 | 8 | 2 | 0.55026/0.50959/-0.04067
2023 | 8 | 40 | 6 | 0.90154/1.03315/+0.13161
2024 | 0 | 0 | 0 | N/A
2025 | 1 | 5 | 1 | 0.77740/0.93719/+0.15980
All | 39 | 106 | 21 | 0.58153/0.58998/+0.00845 (3/4)

**PPG**


legacy → pool | N | K | E | PPG
---|---|---|---|---
2016 | 4 | 4 | 4 | 6.33141/1.44534/-4.88607
2017 | 1 | 1 | 1 | 1.57917/3.71504/+2.13587
2018 | 6 | 6 | 6 | 7.89305/7.03955/-0.85350
2019 | 3 | 3 | 3 | 5.06435/3.62366/-1.44070
2020 | 5 | 5 | 5 | 6.12470/5.64341/-0.48129
2021 | 7 | 7 | 7 | 5.66518/4.78144/-0.88374
2022 | 4 | 4 | 4 | 5.60299/2.18168/-3.42131
2023 | 8 | 8 | 8 | 6.89133/5.95442/-0.93691
2024 | 0 | 0 | 0 | N/A
2025 | 1 | 1 | 1 | 1.23571/3.17984/+1.94413
All | 39 | 39 | 39 | 6.11575/4.71368/-1.40207 (7/2)

legacy → landing | N | K | E | PPG
---|---|---|---|---
2016 | 4 | 4 | 4 | 6.33141/1.52057/-4.81084
2017 | 1 | 1 | 1 | 1.57917/3.51486/+1.93569
2018 | 6 | 6 | 6 | 7.89305/7.10797/-0.78508
2019 | 3 | 3 | 3 | 5.06435/3.65967/-1.40468
2020 | 5 | 5 | 5 | 6.12470/5.58651/-0.53819
2021 | 7 | 7 | 7 | 5.66518/4.86709/-0.79809
2022 | 4 | 4 | 4 | 5.60299/2.15153/-3.45147
2023 | 8 | 8 | 8 | 6.89133/5.87741/-1.01392
2024 | 0 | 0 | 0 | N/A
2025 | 1 | 1 | 1 | 1.23571/3.58615/+2.35044
All | 39 | 39 | 39 | 6.11575/4.72917/-1.38658 (7/2)

pool → landing | N | K | E | PPG
---|---|---|---|---
2016 | 4 | 4 | 4 | 1.44534/1.52057/+0.07523
2017 | 1 | 1 | 1 | 3.71504/3.51486/-0.20018
2018 | 6 | 6 | 5 | 7.03955/7.10797/+0.06842
2019 | 3 | 3 | 3 | 3.62366/3.65967/+0.03601
2020 | 5 | 5 | 5 | 5.64341/5.58651/-0.05690
2021 | 7 | 7 | 7 | 4.78144/4.86709/+0.08564
2022 | 4 | 4 | 3 | 2.18168/2.15153/-0.03016
2023 | 8 | 8 | 8 | 5.95442/5.87741/-0.07701
2024 | 0 | 0 | 0 | N/A
2025 | 1 | 1 | 1 | 3.17984/3.58615/+0.40631
All | 39 | 39 | 37 | 4.71368/4.72917/+0.01549 (4/5)

landing → position | N | K | E | PPG
---|---|---|---|---
2016 | 4 | 4 | 4 | 1.52057/2.12530/+0.60474
2017 | 1 | 1 | 1 | 3.51486/3.48309/-0.03177
2018 | 6 | 6 | 6 | 7.10797/7.02954/-0.07843
2019 | 3 | 3 | 3 | 3.65967/3.78560/+0.12593
2020 | 5 | 5 | 4 | 5.58651/5.47162/-0.11489
2021 | 7 | 7 | 7 | 4.86709/4.68535/-0.18174
2022 | 4 | 4 | 3 | 2.15153/2.26188/+0.11035
2023 | 8 | 8 | 6 | 5.87741/5.65317/-0.22424
2024 | 0 | 0 | 0 | N/A
2025 | 1 | 1 | 1 | 3.58615/3.65743/+0.07128
All | 39 | 39 | 35 | 4.72917/4.70780/-0.02137 (5/4)

landing → need | N | K | E | PPG
---|---|---|---|---
2016 | 4 | 4 | 2 | 1.52057/1.59832/+0.07775
2017 | 1 | 1 | 0 | 3.51486/3.51486/+0.00000
2018 | 6 | 6 | 6 | 7.10797/7.09424/-0.01373
2019 | 3 | 3 | 3 | 3.65967/4.25640/+0.59673
2020 | 5 | 5 | 4 | 5.58651/5.53887/-0.04764
2021 | 7 | 7 | 6 | 4.86709/4.90759/+0.04050
2022 | 4 | 4 | 2 | 2.15153/2.15085/-0.00068
2023 | 8 | 8 | 6 | 5.87741/5.94090/+0.06349
2024 | 0 | 0 | 0 | N/A
2025 | 1 | 1 | 1 | 3.58615/4.31446/+0.72831
All | 39 | 39 | 30 | 4.72917/4.81373/+0.08456 (3/5)

landing → lead | N | K | E | PPG
---|---|---|---|---
2016 | 4 | 4 | 4 | 1.52057/1.49720/-0.02337
2017 | 1 | 1 | 1 | 3.51486/3.61700/+0.10215
2018 | 6 | 6 | 6 | 7.10797/7.08675/-0.02122
2019 | 3 | 3 | 3 | 3.65967/3.90914/+0.24947
2020 | 5 | 5 | 5 | 5.58651/5.61863/+0.03212
2021 | 7 | 7 | 7 | 4.86709/4.87632/+0.00923
2022 | 4 | 4 | 3 | 2.15153/2.07635/-0.07518
2023 | 8 | 8 | 8 | 5.87741/5.78494/-0.09247
2024 | 0 | 0 | 0 | N/A
2025 | 1 | 1 | 1 | 3.58615/4.15327/+0.56712
All | 39 | 39 | 38 | 4.72917/4.73896/+0.00979 (4/5)

**PTG**


legacy → pool | N | K | E | PTG
---|---|---|---|---
2016 | 4 | 4 | 4 | 4.42533/0.37337/-4.05195
2017 | 5 | 5 | 5 | 4.89095/0.76135/-4.12960
2018 | 10 | 10 | 10 | 4.65030/1.64592/-3.00438
2019 | 6 | 6 | 6 | 4.02982/2.15166/-1.87816
2020 | 11 | 11 | 11 | 4.94697/2.05441/-2.89257
2021 | 13 | 13 | 13 | 4.72271/2.06366/-2.65904
2022 | 10 | 10 | 10 | 4.82796/0.96339/-3.86457
2023 | 10 | 10 | 10 | 4.87935/2.63199/-2.24736
2024 | 2 | 2 | 2 | 5.53140/0.50055/-5.03085
2025 | 1 | 1 | 1 | 0.79496/2.15037/+1.35541
All | 72 | 72 | 72 | 4.68862/1.71112/-2.97750 (9/1)

legacy → landing | N | K | E | PTG
---|---|---|---|---
2016 | 4 | 4 | 4 | 4.42533/0.56883/-3.85649
2017 | 5 | 5 | 5 | 4.89095/0.93586/-3.95509
2018 | 10 | 10 | 10 | 4.65030/1.89537/-2.75493
2019 | 6 | 6 | 6 | 4.02982/2.19052/-1.83929
2020 | 11 | 11 | 11 | 4.94697/1.97838/-2.96859
2021 | 13 | 13 | 13 | 4.72271/2.04510/-2.67760
2022 | 10 | 10 | 10 | 4.82796/0.86422/-3.96374
2023 | 10 | 10 | 10 | 4.87935/2.45419/-2.42517
2024 | 2 | 2 | 2 | 5.53140/0.27125/-5.26016
2025 | 1 | 1 | 1 | 0.79496/2.46302/+1.66806
All | 72 | 72 | 72 | 4.68862/1.71652/-2.97210 (9/1)

pool → landing | N | K | E | PTG
---|---|---|---|---
2016 | 4 | 4 | 4 | 0.37337/0.56883/+0.19546
2017 | 5 | 5 | 5 | 0.76135/0.93586/+0.17451
2018 | 10 | 10 | 10 | 1.64592/1.89537/+0.24944
2019 | 6 | 6 | 6 | 2.15166/2.19052/+0.03886
2020 | 11 | 11 | 11 | 2.05441/1.97838/-0.07602
2021 | 13 | 13 | 13 | 2.06366/2.04510/-0.01856
2022 | 10 | 10 | 10 | 0.96339/0.86422/-0.09918
2023 | 10 | 10 | 10 | 2.63199/2.45419/-0.17781
2024 | 2 | 2 | 2 | 0.50055/0.27125/-0.22931
2025 | 1 | 1 | 1 | 2.15037/2.46302/+0.31265
All | 72 | 72 | 72 | 1.71112/1.71652/+0.00540 (5/5)

landing → position | N | K | E | PTG
---|---|---|---|---
2016 | 4 | 4 | 4 | 0.56883/0.94162/+0.37278
2017 | 5 | 5 | 5 | 0.93586/1.66600/+0.73014
2018 | 10 | 10 | 10 | 1.89537/2.07223/+0.17687
2019 | 6 | 6 | 4 | 2.19052/2.28860/+0.09808
2020 | 11 | 11 | 11 | 1.97838/2.00820/+0.02981
2021 | 13 | 13 | 13 | 2.04510/2.05117/+0.00607
2022 | 10 | 10 | 9 | 0.86422/0.87134/+0.00712
2023 | 10 | 10 | 10 | 2.45419/2.38939/-0.06479
2024 | 2 | 2 | 2 | 0.27125/0.26029/-0.01095
2025 | 1 | 1 | 1 | 2.46302/2.53613/+0.07311
All | 72 | 72 | 69 | 1.71652/1.81903/+0.10250 (2/8)

position → detail | N | K | E | PTG
---|---|---|---|---
2016 | 4 | 4 | 4 | 0.94162/1.18089/+0.23927
2017 | 5 | 5 | 3 | 1.66600/1.60003/-0.06597
2018 | 10 | 10 | 8 | 2.07223/2.10722/+0.03498
2019 | 6 | 6 | 4 | 2.28860/2.42472/+0.13612
2020 | 11 | 11 | 9 | 2.00820/2.02902/+0.02082
2021 | 13 | 13 | 11 | 2.05117/1.94149/-0.10968
2022 | 10 | 10 | 8 | 0.87134/0.92216/+0.05082
2023 | 10 | 10 | 7 | 2.38939/2.25973/-0.12966
2024 | 2 | 2 | 2 | 0.26029/0.32332/+0.06302
2025 | 1 | 1 | 1 | 2.53613/2.48795/-0.04818
All | 72 | 72 | 57 | 1.81903/1.81745/-0.00158 (4/6)

landing → need | N | K | E | PTG
---|---|---|---|---
2016 | 4 | 4 | 2 | 0.56883/0.56275/-0.00608
2017 | 5 | 5 | 3 | 0.93586/0.96545/+0.02959
2018 | 10 | 10 | 7 | 1.89537/1.90139/+0.00602
2019 | 6 | 6 | 5 | 2.19052/2.46368/+0.27316
2020 | 11 | 11 | 10 | 1.97838/1.97681/-0.00157
2021 | 13 | 13 | 12 | 2.04510/2.05171/+0.00661
2022 | 10 | 10 | 9 | 0.86422/0.90882/+0.04460
2023 | 10 | 10 | 6 | 2.45419/2.36842/-0.08576
2024 | 2 | 2 | 2 | 0.27125/0.22866/-0.04258
2025 | 1 | 1 | 1 | 2.46302/2.58210/+0.11908
All | 72 | 72 | 57 | 1.71652/1.73754/+0.02102 (4/6)

landing → lead | N | K | E | PTG
---|---|---|---|---
2016 | 4 | 4 | 4 | 0.56883/0.60221/+0.03337
2017 | 5 | 5 | 5 | 0.93586/1.08080/+0.14494
2018 | 10 | 10 | 10 | 1.89537/1.99768/+0.10232
2019 | 6 | 6 | 5 | 2.19052/2.31431/+0.12379
2020 | 11 | 11 | 11 | 1.97838/1.96422/-0.01416
2021 | 13 | 13 | 13 | 2.04510/2.05614/+0.01104
2022 | 10 | 10 | 9 | 0.86422/0.85862/-0.00560
2023 | 10 | 10 | 9 | 2.45419/2.38124/-0.07295
2024 | 2 | 2 | 2 | 0.27125/0.17419/-0.09705
2025 | 1 | 1 | 1 | 2.46302/2.57489/+0.11187
All | 72 | 72 | 69 | 1.71652/1.74074/+0.02422 (4/6)

legacy → position | N | K | E | PTG
---|---|---|---|---
2016 | 4 | 4 | 4 | 4.42533/0.94162/-3.48371
2017 | 5 | 5 | 5 | 4.89095/1.66600/-3.22494
2018 | 10 | 10 | 10 | 4.65030/2.07223/-2.57806
2019 | 6 | 6 | 6 | 4.02982/2.28860/-1.74122
2020 | 11 | 11 | 11 | 4.94697/2.00820/-2.93878
2021 | 13 | 13 | 13 | 4.72271/2.05117/-2.67154
2022 | 10 | 10 | 10 | 4.82796/0.87134/-3.95663
2023 | 10 | 10 | 10 | 4.87935/2.38939/-2.48996
2024 | 2 | 2 | 2 | 5.53140/0.26029/-5.27111
2025 | 1 | 1 | 1 | 0.79496/2.53613/+1.74117
All | 72 | 72 | 72 | 4.68862/1.81903/-2.86960 (9/1)

legacy → detail | N | K | E | PTG
---|---|---|---|---
2016 | 4 | 4 | 4 | 4.42533/1.18089/-3.24444
2017 | 5 | 5 | 5 | 4.89095/1.60003/-3.29091
2018 | 10 | 10 | 10 | 4.65030/2.10722/-2.54308
2019 | 6 | 6 | 6 | 4.02982/2.42472/-1.60510
2020 | 11 | 11 | 11 | 4.94697/2.02902/-2.91795
2021 | 13 | 13 | 13 | 4.72271/1.94149/-2.78121
2022 | 10 | 10 | 10 | 4.82796/0.92216/-3.90580
2023 | 10 | 10 | 10 | 4.87935/2.25973/-2.61962
2024 | 2 | 2 | 2 | 5.53140/0.32332/-5.20809
2025 | 1 | 1 | 1 | 0.79496/2.48795/+1.69299
All | 72 | 72 | 72 | 4.68862/1.81745/-2.87117 (9/1)

legacy → need | N | K | E | PTG
---|---|---|---|---
2016 | 4 | 4 | 4 | 4.42533/0.56275/-3.86258
2017 | 5 | 5 | 5 | 4.89095/0.96545/-3.92549
2018 | 10 | 10 | 10 | 4.65030/1.90139/-2.74891
2019 | 6 | 6 | 6 | 4.02982/2.46368/-1.56613
2020 | 11 | 11 | 11 | 4.94697/1.97681/-2.97016
2021 | 13 | 13 | 13 | 4.72271/2.05171/-2.67099
2022 | 10 | 10 | 10 | 4.82796/0.90882/-3.91915
2023 | 10 | 10 | 10 | 4.87935/2.36842/-2.51093
2024 | 2 | 2 | 2 | 5.53140/0.22866/-5.30274
2025 | 1 | 1 | 1 | 0.79496/2.58210/+1.78714
All | 72 | 72 | 72 | 4.68862/1.73754/-2.95108 (9/1)

legacy → lead | N | K | E | PTG
---|---|---|---|---
2016 | 4 | 4 | 4 | 4.42533/0.60221/-3.82312
2017 | 5 | 5 | 5 | 4.89095/1.08080/-3.81014
2018 | 10 | 10 | 10 | 4.65030/1.99768/-2.65261
2019 | 6 | 6 | 6 | 4.02982/2.31431/-1.71551
2020 | 11 | 11 | 11 | 4.94697/1.96422/-2.98275
2021 | 13 | 13 | 13 | 4.72271/2.05614/-2.66656
2022 | 10 | 10 | 10 | 4.82796/0.85862/-3.96935
2023 | 10 | 10 | 10 | 4.87935/2.38124/-2.49811
2024 | 2 | 2 | 2 | 5.53140/0.17419/-5.35721
2025 | 1 | 1 | 1 | 0.79496/2.57489/+1.77994
All | 72 | 72 | 72 | 4.68862/1.74074/-2.94788 (9/1)

**PTG holding prior PPR fixed**


legacy → pool | N | K | E | Fixed
---|---|---|---|---
2016 | 4 | 4 | 4 | 4.42533/2.07957/-2.34575
2017 | 5 | 5 | 5 | 4.89095/2.52517/-2.36578
2018 | 10 | 10 | 10 | 4.65030/3.13389/-1.51640
2019 | 6 | 6 | 6 | 4.02982/2.86738/-1.16244
2020 | 11 | 11 | 11 | 4.94697/2.99394/-1.95303
2021 | 13 | 13 | 13 | 4.72271/3.07622/-1.64649
2022 | 10 | 10 | 10 | 4.82796/2.72450/-2.10346
2023 | 10 | 10 | 10 | 4.87935/3.53081/-1.34854
2024 | 2 | 2 | 2 | 5.53140/2.93454/-2.59686
2025 | 1 | 1 | 1 | 0.79496/0.74317/-0.05178
All | 72 | 72 | 72 | 4.68862/2.93857/-1.75005 (10/0)

legacy → landing | N | K | E | Fixed
---|---|---|---|---
2016 | 4 | 4 | 4 | 4.42533/4.74506/+0.31973
2017 | 5 | 5 | 5 | 4.89095/4.74750/-0.14345
2018 | 10 | 10 | 10 | 4.65030/4.52269/-0.12761
2019 | 6 | 6 | 6 | 4.02982/2.47199/-1.55783
2020 | 11 | 11 | 11 | 4.94697/2.62795/-2.31902
2021 | 13 | 13 | 13 | 4.72271/3.22905/-1.49366
2022 | 10 | 10 | 10 | 4.82796/2.52050/-2.30746
2023 | 10 | 10 | 10 | 4.87935/3.37722/-1.50213
2024 | 2 | 2 | 2 | 5.53140/1.65664/-3.87477
2025 | 1 | 1 | 1 | 0.79496/1.65392/+0.85896
All | 72 | 72 | 72 | 4.68862/3.30008/-1.38854 (8/2)

pool → landing | N | K | E | Fixed
---|---|---|---|---
2016 | 4 | 4 | 4 | 2.07957/4.74506/+2.66548
2017 | 5 | 5 | 5 | 2.52517/4.74750/+2.22233
2018 | 10 | 10 | 10 | 3.13389/4.52269/+1.38879
2019 | 6 | 6 | 6 | 2.86738/2.47199/-0.39539
2020 | 11 | 11 | 11 | 2.99394/2.62795/-0.36599
2021 | 13 | 13 | 13 | 3.07622/3.22905/+0.15283
2022 | 10 | 10 | 10 | 2.72450/2.52050/-0.20400
2023 | 10 | 10 | 10 | 3.53081/3.37722/-0.15359
2024 | 2 | 2 | 2 | 2.93454/1.65664/-1.27791
2025 | 1 | 1 | 1 | 0.74317/1.65392/+0.91074
All | 72 | 72 | 72 | 2.93857/3.30008/+0.36152 (5/5)

### A signing clock and two different values (week 15)

The log's normalized name and position work across league IDs. Include stage, canonical club and
NFL season. Recover legacy years from Eastern time (Jan–Feb belong to the previous season), recover
a blank signed club from the resolved team where possible, otherwise keep it separate. Deduplicate
refreshes. A move via another club or a later explicitly dated re-signing starts a new spell. A
same-club cut and return with neither kind of evidence is indistinguishable from a refresh.
A confirmed signing is already signed. Talks and close retain their learned stage odds and lags.

Count the club's regular-season games kicked off after first sighting with both final scores by
the snapshot. Without explicit final status allow four hours from kickoff for a historical score
to count. This can delay credit for a short game. With no team schedule, fall back to whole elapsed
weeks. No bye advances the clock when the schedule is present. The on-team path uses the same clock.
With no NFL opportunity the odds are zero. Otherwise preserve the historical curve, including its
long tail. Its season odds are distinct from expected fantasy weeks through week 17. Exclude this
week in both the calculation and simulation, without charging a bye as a missed game. The share
is before unrelated future injuries. With one completed Seattle game and week 15 current, 8/12
times 3/8 times 2/3 gives 1/6. Previously the formula allowed a current game the simulator sat.

The first card signal gives both the league points when playing and their product with that share.
Any nflverse landing label is the first matched weekly observation in the history, display only.
The sighting must fall in that game week, with matching franchise and player. Historical figures
use all prior complete seasons at that landing, averaging PPG equally across debutants. Logged
reason or role text needs supporting language from a matching report. Recent work is described
as usage, without inferring a starter's absence. The refresh writes public derived figures to
`results/<profile>/signing_values.json` for verification without rounding the page back into odds.

### Signing clock: a resolved talks sighting counts (week 15)
The signing log keyed by club (previous entry) started Brandon Aiyuk's and Kendre Miller's clocks on 16 Dec, the first "signed" row for Washington and Dallas, though their talks sightings had resolved onto those clubs on 25 Nov and 11 Nov (the log saw them on the club then). Both were priced as fresh signings (76% to play, 31% of fantasy weeks). `news.signed_dates` now takes a talks or close sighting that resolved onto a club as the first time he was seen signed there, when it is earlier than the club's "signed" row, within the window, not across a signing with another club in between, and not for an explicit repeat spell (`tests/test_news.py`). Mixon is unaffected (his first sighting was already a "signed" row).

### Signing roster status, logged at the time (week 15)
Where a veteran signed in season landed (active roster or practice squad) was the strongest signal in the held-out test of the signing history, but it stays display only because nflverse's weekly files for past seasons may already show moves made after the signing ("Veteran signing rebuild and predeclared tests (week 15)"). `roster/signing_status.py` starts the archive that test lacked: each refresh, for every player priced as a signing (called at the end of `news.attach`, before the projections can end a signing's price), it records what three public sources list right then -- nflverse's weekly roster for the current season (status and code for the latest week with the club, re-fetched when six hours old), Sleeper's player database (team, status) and the platform (team, tag, whether it projects him) -- in `results/signing_status_log.parquet`, one row per change per player, club, season and league, so the log is a dated timeline. Nothing reads it. It is graded once enough of these signings have resolved: does the status known at the time predict a debut as well as the weekly files did in hindsight? Until then the landing stays display only.

### Waivers on a bye week, and the schedule note's weeks (week 15)
The Waivers tab's add/drop pairs and drop watch blend this week's projection with the season value, the weight on this week rising through the season (`waivers.horizon_weight`: 77% at week 15). On Yahoo's week-15 bye that ranked pickups and drops mostly on week-15 projections that could not score a point; the Hub, priced in title odds, was already right. Now `waivers.week_weight` puts no weight on this week when the season model says it is worth nothing to the team's title odds (`SeasonModel.week_values`, the weights the playoff tables use, attached to the snapshot beside the title engine): a playoff bye, or a team out of it. Otherwise the blend is unchanged -- only the degenerate case moves, so no held-out test applies. The card's schedule note (`schedule.describe`) said "playoff weeks 15-17" while averaging only the weeks still to come (16-17 in week 15), and its "rest of the way" counted week 18, which is no one's fantasy week; it now leaves week 18 out, names only the playoff weeks it averages, and skips the playoff note when those are the rest of the way.

### Practice-squad signings priced from the practice-squad history (week 15)
Joe Mixon, on Seattle's practice squad, was a "claim now" on Yahoo's Hub at +0.3 points of title odds, over dropping the Buccaneers' D/ST: priced at 67% to play this season, the 17-case curve for every signing. The landing model of the held-out test ("Veteran signing rebuild and predeclared tests (week 15)": pooled by completed games without a debut and the club's remaining games, split by active roster or practice squad, shrunk by ten cases) beat that curve and the pooled one on play log loss in all ten held-out seasons at signing, and on the wait. It was held back because nflverse's weekly files for past seasons may already show moves made after the signing. That is a doubt about the history, not about a listing read when it is published: today's weekly roster says practice squad now. So a current signing that nflverse's current weekly roster lists with his club for this week or last, as active (ACT) or practice squad (DEV), is now priced from that model refitted on every complete season 2016-2025 (`roster/signing_landing.py`, identical to the validator's "landing" predictions on 200+ checkpoints in `tests/test_signing_landing.py`): his chance of playing this season and the wait for his first game, used alike by the expected share and the season simulation (`news.price_signing`, `futures.signing_delays`). No listing, a reserve or inactive tag, or a source outage keeps the 17-case curve. The card's price line says which history prices him. The per-game value when he plays is unchanged (that test failed). Mixon at week 15 (one Seattle game missed, four left): 16% to play, against 67%.

The forward check is `results/signing_status_log.parquet` ("Signing roster status, logged at the time"): whether these listings, read when published, predict debuts as the history said.

A claim on a signing also needs a clearer edge now: `title_moves.claim_bar` asks one point of title odds (`SIGNING_MIN_GAIN`, judgment) besides twice the simulation's noise, since a signing's price rests on a thin history the noise does not measure. Below it the move is a lean.

### Independent replacement scoring experiment

A candidate gave each team and repeated starting-slot instance its own stable replacement score draw, keeping the same draw across paired roster comparisons. The current model uses the same score noise for each team filling the same slot. Distinct replacements should not be perfectly correlated, although different slots can sometimes represent the same real player, so independence is also an approximation.

A paired ESPN replay used eight leagues per season, 2,000 simulations, the same walk-forward weekly projections and freshly generated D/ST and kicker projections. Each season has 400 team checkpoints from 80 distinct teams. Brier scores are lower-is-better.

| Season | Playoffs current | Playoffs candidate | Title current | Title candidate |
|---|---:|---:|---:|---:|
| 2022 | 0.161585 | 0.161090 | 0.085729 | 0.085510 |
| 2023 | 0.155895 | 0.155965 | 0.088729 | 0.088836 |
| 2024 | 0.190324 | 0.191064 | 0.084097 | 0.083906 |
| 2025 | 0.156232 | 0.156740 | 0.089300 | 0.088937 |
| Overall | 0.166009 | 0.166214 | 0.086964 | 0.086797 |

The title score improved overall and in three seasons, but playoff calibration deteriorated overall and in three seasons. The sample is small and repeated checkpoints are not independent. Defer the candidate and retain the incumbent. The candidate passed the full test suite and a focused test of independence and stable paired draws. The cached walk-forward file at `data/backtest/dstk_walkforward.parquet` lacks the floor and ceiling fields required by this grader, so rebuild units using the command below rather than using that file.

The original diff is preserved on [archive/replacement-scoring](https://github.com/devz0r/Streamers/tree/c2fa2fc8f95d23bf392204bf554ad762d32a342a). Both recovered experiments were tested on a newer main. Each commit diff matched its original patch byte for byte. Recomputing all 80 Brier entries in these two sections from the saved paired outputs matched to six decimals. This checked scoring without regenerating the simulations. Generated data and caches remain local.

For historical reproduction, use a clean, disposable full clone per experiment with the project's Python 3.11 environment installed editable and access to public nflverse inputs. Each command block checks out the historical control and applies the archived change only in that clone. Use fresh cache paths and share them between arms. Compare the two `odds.parquet` files by season and overall. The Brier score is the mean squared difference between `p_playoffs` and `made`, or between `p_title` and `won_title`.

```sh
set -e
git fetch origin archive/replacement-scoring
git switch --detach d6d6e196
out=$(mktemp -d)
echo "$out"
export STREAMER_CREDIT_FREE=1 OPENBLAS_NUM_THREADS=1
for arm in baseline candidate; do
    if [ "$arm" = candidate ]; then
        git diff c2fa2fc8^ c2fa2fc8 | git apply --index
    fi
    .venv/bin/python scripts/grade_league_odds.py --leagues 8 --sims 2000 \
        --weekly "$out/weekly.pkl" --units "$out/units.parquet" --out "$out/$arm"
done
```

### Availability on the simulated waiver wire

The incumbent ranks free agents off bye by per-game value and prices a skill slot at the second-best available level before waiver competition. It can include a Yahoo NA player with a stale team, and it excludes the reserve list for the whole horizon. The candidate builds the same ladder for each simulation and week. It removes owned players and unsigned players without a timed signing forecast. It reuses the season model's initial absence, injury return and signing draws, and excludes a started game from the current wire. The same availability draw applies across all teams and slots. The tested change leaves scoring noise, the second-best rule, the one-player fallback, the streaming premium, and the waiver competition approximation as before. It does not simulate new injuries among wire players, alternate future claims, or the specific players who fill starters' slots. Static comparison values shown on the page are outside this experiment.

The Dec. 16, 2026 Yahoo snapshot at 2:41 p.m. ET and its saved projected values reproduced the unopposed Week 16 RB floor changing from 5.35 to 4.65 points. The corresponding ESPN snapshot at 2:40 p.m. ET moved from 5.84 to 5.94 on the same check, with reserve returns restoring some depth. This was a wire-only diagnostic using saved public-safe values and platform status, with no signing forecasts attached.

Compare on the same replayed leagues, weekly walk-forward projections and walk-forward D/ST and kicker forecasts. Each format uses eight leagues per season, 2,000 draws, and checkpoints at Weeks 1, 4, 7, 10 and 13. Compare playoff and title Brier as the primary metrics. Require improvement overall and deterioration in at most one season on each primary score to enable the candidate for a format. Compare the season simulator's current-week win probability on the same games as a diagnostic. No parameters were selected on these scores. Existing absence models were fitted on overlapping years and the replay contains neither archived signing forecasts nor platform-specific NA rows. This is a paired historical evaluation of the wire rule. The fixed signing case and the current snapshot exercise availability inputs absent from the replay. Checkpoints from a league and leagues sharing NFL results are dependent.

| Format | Season | Team checkpoints | Playoffs incumbent | Playoffs candidate | Title incumbent | Title candidate |
|---|---:|---:|---:|---:|---:|---:|
| ESPN | 2022 | 400 | 0.161585 | 0.161712 | 0.085729 | 0.085642 |
| ESPN | 2023 | 400 | 0.155895 | 0.156005 | 0.088729 | 0.088608 |
| ESPN | 2024 | 400 | 0.190324 | 0.190430 | 0.084097 | 0.084095 |
| ESPN | 2025 | 400 | 0.156232 | 0.156185 | 0.089300 | 0.089255 |
| ESPN | Overall | 1,600 | 0.166009 | 0.166083 | 0.086964 | 0.086900 |
| Yahoo | 2022 | 560 | 0.174980 | 0.174887 | 0.064294 | 0.064268 |
| Yahoo | 2023 | 560 | 0.168880 | 0.168835 | 0.059278 | 0.059387 |
| Yahoo | 2024 | 560 | 0.155163 | 0.155045 | 0.063877 | 0.063874 |
| Yahoo | 2025 | 560 | 0.170975 | 0.170898 | 0.063975 | 0.064060 |
| Yahoo | Overall | 2,240 | 0.167500 | 0.167416 | 0.062856 | 0.062897 |

| Format | Season | Matchups at checkpoints | Season win Brier incumbent | Season win Brier candidate |
|---|---:|---:|---:|---:|
| ESPN | 2022 | 200 | 0.247372 | 0.247315 |
| ESPN | 2023 | 200 | 0.233009 | 0.232766 |
| ESPN | 2024 | 200 | 0.235515 | 0.235794 |
| ESPN | 2025 | 200 | 0.224627 | 0.226688 |
| ESPN | Overall | 800 | 0.235131 | 0.235641 |
| Yahoo | 2022 | 280 | 0.240262 | 0.239067 |
| Yahoo | 2023 | 280 | 0.229253 | 0.229293 |
| Yahoo | 2024 | 280 | 0.236224 | 0.235772 |
| Yahoo | 2025 | 280 | 0.216553 | 0.216285 |
| Yahoo | Overall | 1,120 | 0.230573 | 0.230104 |

Defer for both formats. ESPN's title Brier improved in four seasons, but playoff Brier worsened in three and by 0.000074 overall. Yahoo's playoff Brier improved in four seasons, but title Brier worsened in two and by 0.000041 overall. The separate weekly lineup odds were identical in all 5,376 replayed games. Both formats had matching checkpoints and outcomes between arms. The ESPN control reproduced the previous experiment's control byte for byte. The candidate passed the full test suite with focused tests for unowned players, locked players, known return dates, byes, and a signing shared across RB and FLEX.

The original diff is preserved on [archive/wire-availability](https://github.com/devz0r/Streamers/tree/9d2271ddc5b06e708bc5861926ccc66cb070f555). Use a separate disposable clone as described above. This grader runs both arms from the patched checkout because the switch defaults to off. Score playoffs and titles as above. For matchup Brier compare `p_win_season` with `won` only where the season forecast exists in `games.parquet`.

```sh
set -e
git fetch origin archive/wire-availability
git switch --detach ca67804f
git diff 9d2271dd^ 9d2271dd | git apply --index
out=$(mktemp -d)
echo "$out"
export STREAMER_CREDIT_FREE=1 OPENBLAS_NUM_THREADS=1
for profile in espn yahoo; do
    .venv/bin/python scripts/grade_league_odds.py \
        --profile "$profile" --leagues 8 --sims 2000 --weekly "$out/$profile-weekly.pkl" \
        --units "$out/$profile-units.parquet" --out "$out/$profile-baseline"
    .venv/bin/python scripts/grade_league_odds.py \
        --profile "$profile" --leagues 8 --sims 2000 --weekly "$out/$profile-weekly.pkl" \
        --units "$out/$profile-units.parquet" --wire-availability --out "$out/$profile-candidate"
done
```

### Reconsidering starters at kickoff

The current optimizer can already respect locks and use finals when refreshed. Its pregame plan reserves a backup once. With two independent receivers each 80% likely to play and a 10-point bench receiver available at the same time, that assignment recovers 2.0 expected points. Covering whichever receiver sits recovers 3.6, including just one replacement if both sit. The focused test checks all four combinations.

The candidate is on the [kickoff-decisions branch](https://github.com/devz0r/Streamers/tree/da281073725445ab9304ebe8d8f518426606de6b). It groups draws by scratches and acts on the announcements in time order. Earlier lineups lock, unlocked starters can move through FLEX, and a later scratch can trigger another choice. It compares the lineup with the most expected points including cover to the highest simulated win chance. A switch needs a win edge exceeding both half a percentage point and two paired standard errors on fresh draws. For a confirmed switch it reports the contiguous whole-point range around the current margin where the same two lineups clear that threshold. The range holds outstanding players and their distributions fixed.

**Protocol.** Test each format independently on 24 seeded drafts per season, 2022–2025. Follow one team per draft for Weeks 1–14. Use the same weekly rosters, pickups, opponents and league scoring for all arms. Count half a win for a tie. Require more head-to-head wins overall than rerunning the current optimizer, gains in at least two seasons, and losses in at most one. Points are diagnostic. The baseline projection and win models have seen some of these years. This tests a fixed decision policy on historical games with walk-forward player projections. Leagues sharing NFL outcomes are dependent.

* **Plan** starts the incumbent pregame lineup and uses its preassigned bench backups for scratches as the slots allow.
* **Refresh** reruns the incumbent optimizer with new information, preserving locks.
* **Cover** chooses expected points with conditional coverage at the same updates.
* **Dynamic** also allows the confirmed win-based switches. All three updated policies begin with the same pregame lineup. At five minutes before each roster kickoff, reprice when a new status or final is available. Selection and confirmation each use 2,000 draws.

Use nflverse schedule kickoffs, and approximate announcements using ACT and INA from the weekly roster at 90 minutes before kickoff. A confirmed active takes his projection conditional on playing. The weekly roster is a proxy for the announcement, with no archived publication time. Use scores only ten minutes after the last recorded play timestamp for that game. Keep projections for games in progress. The replay uses full-week injury reports and closing lines as in the league replay, which may be more than an early-week manager knew. It covers skill positions and bench moves, holds the opposing lineup fixed, and uses a common standings and waiver path. It cannot measure the impact of moving waiver priority, streaming, opponent reactions, in-game box scores, or playoff advancement.

**Results.** A week is one managed team against one opponent. Scratches count weeks with at least one pregame starter marked INA. Refresh changes compare final starters to Plan, Dynamic changes compare to Refresh, and pivots compare Dynamic to Cover. Gained and lost count wins versus Refresh. All points are totals over those team-weeks.

**ESPN**

| Season | Weeks | Scratches | Plan W | Refresh W | Cover W | Dynamic W | Plan pts | Refresh pts | Cover pts | Dynamic pts | Refresh changes | Dynamic changes | Pivots | Gained | Lost |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2022 | 336 | 43 | 166 | 167 | 166 | 166 | 33253.60 | 33243.24 | 33195.16 | 33210.48 | 49 | 12 | 2 | 0 | 1 |
| 2023 | 336 | 32 | 164 | 163 | 163 | 163 | 33117.12 | 33029.62 | 33076.58 | 33053.26 | 34 | 12 | 2 | 0 | 0 |
| 2024 | 336 | 44 | 165 | 165 | 165 | 165 | 33671.10 | 33616.24 | 33647.16 | 33639.86 | 50 | 8 | 2 | 0 | 0 |
| 2025 | 336 | 12 | 181 | 182 | 182 | 182 | 33761.34 | 33868.76 | 33838.28 | 33849.68 | 27 | 3 | 1 | 0 | 0 |
| Overall | 1344 | 131 | 676 | 677 | 676 | 676 | 133803.16 | 133757.86 | 133757.18 | 133753.28 | 160 | 35 | 7 | 0 | 1 |

**Yahoo**

| Season | Weeks | Scratches | Plan W | Refresh W | Cover W | Dynamic W | Plan pts | Refresh pts | Cover pts | Dynamic pts | Refresh changes | Dynamic changes | Pivots | Gained | Lost |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2022 | 336 | 86 | 173 | 173 | 173 | 173 | 33745.30 | 33818.90 | 33791.40 | 33798.00 | 74 | 5 | 1 | 0 | 0 |
| 2023 | 336 | 61 | 147 | 147 | 147 | 147 | 33035.20 | 33160.86 | 33201.58 | 33195.96 | 64 | 5 | 4 | 0 | 0 |
| 2024 | 336 | 53 | 186 | 187 | 187 | 187 | 35908.90 | 35957.30 | 35973.40 | 35973.40 | 48 | 3 | 0 | 0 | 0 |
| 2025 | 336 | 31 | 175 | 175 | 175 | 175 | 34471.26 | 34436.96 | 34431.16 | 34428.26 | 32 | 1 | 1 | 0 | 0 |
| Overall | 1344 | 231 | 681 | 682 | 682 | 682 | 137160.66 | 137374.02 | 137397.54 | 137395.62 | 218 | 14 | 6 | 0 | 0 |

**Decision.** Defer both the new coverage policy and the score-based switches. Relative to Refresh, Dynamic changed 35 of 1,344 ESPN lineups, lost one matchup in 2022, and scored 4.58 fewer points overall. On Yahoo it changed 14 of 1,344, tied on wins every year, and scored 21.60 more points. Across 9,525 updates the win rule cleared its threshold 15 times. It changed 13 final lineups versus Cover, flipped zero results, and cost 5.82 points total. Evidence on contested backup situations is sparse. In the 362 team-weeks with an original starter inactive, Dynamic changed 11 final lineups versus Refresh with identical matchup outcomes. This provides little evidence about the specific case of multiple simultaneous scratches. Rerunning the incumbent itself gained one net win over Plan in each format, also too small to establish a reliable edge.

Reproduce from the experiment commit with Python 3.11 and the public historical inputs for the league replay, weekly rosters, schedules and play-by-play. Use trusted local caches produced by `grade_league_odds.weekly_projections` for each profile. The original ESPN cache is `/workspace/replacement-weekly.pkl` and Yahoo's is `/workspace/wire-yahoo-weekly.pkl`. These commands build missing caches.

```bash
export STREAMER_CREDIT_FREE=1 OPENBLAS_NUM_THREADS=1
for profile in espn yahoo; do
    cache="/workspace/kickoff-$profile.pkl"
    PYTHONPATH=scripts .venv/bin/python - "$profile" "$cache" <<'PY'
import sys
from grade_league_odds import weekly_projections
from streamer.config import get_config
from streamer.roster import lineup

cfg = get_config(sys.argv[1])
lineup.use_profile(cfg)
weekly_projections(cfg, sys.argv[2])
PY
    for season in 2022 2023 2024 2025; do
        .venv/bin/python scripts/grade_kickoff.py "$profile" "$cache" "$season" \
            "/workspace/grade-$profile-$season.csv" --leagues 24 --sims 2000
    done
    .venv/bin/python scripts/score_kickoff.py /workspace/grade-"$profile"-202[2-5].csv
done
```

### Conditional waiver queues under rolling priority

**Decision.** Keep the current recommendations in both formats. Ship the separate confirmation fix. In the second 2022 Yahoo draft the independent simulation changed the eight cheapest cuts, leaving a shortlisted pickup without a legal single in that pool. The comparison raised a KeyError. If this happens, retain the original legal single's drop and reprice it on the independent simulation. Use the existing second-pass choice whenever available. The regression test forces this loss of a pairing. Rerunning all 16 Yahoo 2022 drafts completed with the fix. The other seven batches completed without triggering that path.

**Protocol.** The [experiment](https://github.com/devz0r/Streamers/tree/0ed2863deb21144610b4ceda54ec7e8db1e30315) uses 16 seeded drafts per format and year from 2022 through 2025, one manager and one intervention per draft. The seed is 1000 times the year plus i from 1 to 16. Manager i modulo league size acts in week 3, 6, 9 or 12 by i modulo four. Replay identical drafts up to that week. Vary the list, then play through Week 17 with the resulting rosters and priority. Score real player results with each format's rules. Compare titles first, requiring more overall, gains in multiple seasons, at most one worse season and no decline in total regular-season wins. Compare with the incumbent and the best screened single. Keep year and format separate. Drafts share NFL outcomes, so a handful of flips is weak evidence.

* **incumbent** takes the highest-gain confirmed plan, otherwise the strongest ordinary confirmed claim or no move. Use the existing title engine with 1,200 seasons, candidate setting 8, two drops per target and five shortlisted moves. This represents a decision from the recommendations, with a smaller search budget than production.
* **single** chooses at most one claim or holds. **candidate** optimizes up to three ordered requests. Search up to five distinct adds and three cuts drawn from the incumbent, shortlisted moves and inexpensive drops. Reusing a cut creates a fallback. Check each reachable intermediate roster for minimums and limits. Immediate adds go first without spending priority. For contested claims, use the chance a rival ahead wants the player until the first success, then the chance any rival does. Price all branches on common simulated seasons. Charge the existing priority cost once on branches that spend it.
* **chosen** switches only if the selected list beats the incumbent and holding on fresh simulations, and also beats the single when submitting multiple requests. Require at least 0.002 in objective units and two paired standard errors. Keep the shortlist fixed for this test, with a new seed offset by 100003. Require a nonnegative edge over the incumbent when one common draw determines interest in all targets instead of independent draws.
* Across all three alternatives, keep the incumbent on unsupported decisions, including an incumbent with an invalid partial roster. Include those drafts in totals. This explains multi-request lists in the single column. Supported drafts by year were 11/10/12/13 ESPN and 8/11/12/8 Yahoo. All 43 unsupported cases had three incumbent requests. For each policy, changed lists and title gains/losses are paired against the incumbent. Points and wins cover the regular season. Ties count half.

**Replay assumptions.** Use the public league replay's weekly projections, scoring, draft and playoff formats (10 teams ESPN, 14 Yahoo). Start in reverse draft order. Cover lineup holes first without spending priority. Treat all remaining pickups as contested in the decision week. At their turn rivals seek one upgrade of at least 1.5 season points per game, taking the best remaining player if possible while protecting projected starters. Misses preserve priority and immediately advance to the next request. A win goes to the back. All teams use the rival rule in other weeks. Include QB, RB, WR and TE. Omit trades, IR moves, kickers and defenses. A failed list cannot be reconstructed from successful transactions. The replay uses simulated demand and the existing fallback interest model because historical ownership and losing requests are unavailable. Weekly status information and closing lines can postdate the waiver deadline. Treat this as a paired stress test. The actual pickup rates below describe these simulated rivals only.

**ESPN**

| Season | Policy | Drafts | Changed | Wins | Points | Playoffs | Titles | Titles gained | Titles lost |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2022 | incumbent | 16 | 0 | 115 | 21266.64 | 10 | 2 | 0 | 0 |
| 2022 | single | 16 | 10 | 111 | 21415.58 | 11 | 0 | 0 | 2 |
| 2022 | candidate | 16 | 11 | 109 | 21361.08 | 10 | 0 | 0 | 2 |
| 2022 | chosen | 16 | 3 | 114 | 21309.16 | 10 | 2 | 0 | 0 |
| 2023 | incumbent | 16 | 0 | 115 | 22439.26 | 10 | 2 | 0 | 0 |
| 2023 | single | 16 | 10 | 109 | 22356.46 | 9 | 0 | 0 | 2 |
| 2023 | candidate | 16 | 10 | 114 | 22551.44 | 10 | 0 | 0 | 2 |
| 2023 | chosen | 16 | 2 | 112 | 22422.00 | 9 | 2 | 0 | 0 |
| 2024 | incumbent | 16 | 0 | 128 | 22762.54 | 10 | 2 | 0 | 0 |
| 2024 | single | 16 | 12 | 133 | 22559.14 | 12 | 2 | 1 | 1 |
| 2024 | candidate | 16 | 12 | 129 | 22745.96 | 11 | 2 | 1 | 1 |
| 2024 | chosen | 16 | 2 | 129 | 22787.74 | 11 | 2 | 0 | 0 |
| 2025 | incumbent | 16 | 0 | 126 | 22701.16 | 11 | 2 | 0 | 0 |
| 2025 | single | 16 | 12 | 122 | 22271.10 | 12 | 2 | 0 | 0 |
| 2025 | candidate | 16 | 13 | 124 | 22539.06 | 12 | 2 | 0 | 0 |
| 2025 | chosen | 16 | 3 | 124 | 22685.96 | 11 | 2 | 0 | 0 |
| Total | incumbent | 64 | 0 | 484 | 89169.60 | 41 | 8 | 0 | 0 |
| Total | single | 64 | 44 | 475 | 88602.28 | 44 | 4 | 1 | 5 |
| Total | candidate | 64 | 46 | 476 | 89197.54 | 43 | 4 | 1 | 5 |
| Total | chosen | 64 | 10 | 479 | 89204.86 | 41 | 8 | 0 | 0 |

| Policy | Lists | Requests | First missed | Landed | Backups | Backup landed | Priced lists | Expected any | Actual any |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| incumbent | 55 | 151 | 21 | 106 | 0 | 0 | 37 | 59.9% | 94.6% |
| single | 64 | 100 | 21 | 63 | 0 | 0 | 46 | 50.5% | 78.3% |
| candidate | 64 | 192 | 24 | 130 | 20 | 5 | 46 | 73.6% | 100.0% |
| chosen | 58 | 168 | 23 | 118 | 4 | 1 | 40 | 65.5% | 100.0% |

**Yahoo**

| Season | Policy | Drafts | Changed | Wins | Points | Playoffs | Titles | Titles gained | Titles lost |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2022 | incumbent | 16 | 0 | 137 | 23923.62 | 13 | 3 | 0 | 0 |
| 2022 | single | 16 | 7 | 127 | 23339.54 | 11 | 3 | 1 | 1 |
| 2022 | candidate | 16 | 8 | 134 | 23780.92 | 12 | 4 | 2 | 1 |
| 2022 | chosen | 16 | 1 | 137 | 23860.52 | 13 | 3 | 0 | 0 |
| 2023 | incumbent | 16 | 0 | 99 | 22236.56 | 3 | 0 | 0 | 0 |
| 2023 | single | 16 | 10 | 95 | 21727.22 | 2 | 0 | 0 | 0 |
| 2023 | candidate | 16 | 10 | 96 | 22301.50 | 1 | 0 | 0 | 0 |
| 2023 | chosen | 16 | 1 | 99 | 22239.46 | 3 | 0 | 0 | 0 |
| 2024 | incumbent | 16 | 0 | 132 | 25355.06 | 9 | 4 | 0 | 0 |
| 2024 | single | 16 | 11 | 130 | 24952.76 | 9 | 4 | 1 | 1 |
| 2024 | candidate | 16 | 11 | 129 | 25228.18 | 9 | 5 | 2 | 1 |
| 2024 | chosen | 16 | 5 | 132 | 25466.98 | 10 | 5 | 1 | 0 |
| 2025 | incumbent | 16 | 0 | 123 | 23515.48 | 9 | 1 | 0 | 0 |
| 2025 | single | 16 | 8 | 123 | 23398.26 | 9 | 3 | 2 | 0 |
| 2025 | candidate | 16 | 8 | 120 | 23435.88 | 8 | 1 | 0 | 0 |
| 2025 | chosen | 16 | 1 | 124 | 23601.28 | 9 | 1 | 0 | 0 |
| Total | incumbent | 64 | 0 | 491 | 95030.72 | 34 | 8 | 0 | 0 |
| Total | single | 64 | 36 | 475 | 93417.78 | 31 | 10 | 4 | 2 |
| Total | candidate | 64 | 37 | 479 | 94746.48 | 30 | 10 | 4 | 2 |
| Total | chosen | 64 | 8 | 492 | 95168.24 | 35 | 9 | 1 | 0 |

| Policy | Lists | Requests | First missed | Landed | Backups | Backup landed | Priced lists | Expected any | Actual any |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| incumbent | 62 | 178 | 11 | 142 | 0 | 0 | 37 | 49.5% | 97.3% |
| single | 63 | 113 | 11 | 88 | 0 | 0 | 38 | 30.7% | 84.2% |
| candidate | 63 | 188 | 13 | 139 | 20 | 4 | 38 | 56.0% | 100.0% |
| chosen | 63 | 183 | 12 | 143 | 4 | 0 | 38 | 51.0% | 97.4% |

Lists count drafts submitting a request. Landed counts pickups. Backups count requests reusing an earlier cut. Backup landed counts drafts acquiring one of those backups. The last two columns compare the mean chance of at least one pickup with the replayed frequency for supported, nonempty lists.

**Interpretation.** The screened queues changed 10 ESPN decisions, tying on titles in all four years and losing five wins overall. They changed eight Yahoo decisions, adding a win and a title overall, with the only extra title in 2024. They fell one title short of the Yahoo single policy. All 18 changes were three-request lists. Only one of their eight backup requests landed. The unscreened optimizer lost four ESPN titles and eight wins. It added two Yahoo titles but lost three wins in every season. Neither the single nor either queue policy clears the rule against the incumbent.

On changed lists priced for titles, the mean fresh priority-adjusted edge of candidate over incumbent was +0.374 percentage points ESPN (46) and +0.140 Yahoo (35). Two additional supported Yahoo drafts used the engine's remaining-wins objective. A common interest draw produced negative edges for 14 ESPN and nine Yahoo title lists, including four of 36 and six of 29 respectively with positive independent edges. Expected pickup chances fell well below realized chances against these rivals. Before another test, collect timestamped requests, outcomes and priority where available, and validate demand and joint pickup chances. Avoid fitting to these four seasons.

**Reproduction.** Use the linked experiment commit with Python 3.11 and the same public history and weekly cache generation as “Reconsidering starters at kickoff” above. Use only trusted local caches. The original run reused the ESPN and Yahoo caches named there. With the generated kickoff caches run

```bash
export STREAMER_CREDIT_FREE=1 OPENBLAS_NUM_THREADS=1
for profile in espn yahoo; do
    for season in 2022 2023 2024 2025; do
        .venv/bin/python scripts/grade_claims.py "$profile" "/workspace/kickoff-$profile.pkl" "$season" \
            "/workspace/claims-$profile-$season.csv" --leagues 16 --sims 1200
    done
    .venv/bin/python scripts/score_claims.py /workspace/claims-"$profile"-202[2-5].csv
done
```

### Situational usage and weekly projections

**Protocol fixed before grading.** Replay ESPN and Yahoo separately. Use the current public weekly skill projections with historical implied totals. Hold out each season from 2022 through 2025, fit on the other three and never use 2026. Consider scheduled RB, WR and TE player-weeks in Weeks 5–17 with no injury designation and an incumbent projection of at least three. Grade player performance on the league scoring sheet, using stat lines and also unambiguous positive offensive snap counts with no stat line as zeroes. Keep missing outcomes out of fitting and projection scores. Keep predictions for those players in lineup decisions. Apply all comparisons to the same rows.

The current model already adjusts for the next man up, returning teammates, receiver volume, snap trends and the spread. Test three additions separately and together.

* Vacancy. Allocate the last four team games' carries and targets of explicitly ruled-out teammates separately, in proportion to the remaining player's share of the remaining position group's work in each channel. Use one pseudo-opportunity per remaining contributor. Check injury report modification times against kickoff where available. Use the weekly Out designation as a pregame proxy where the archive lacks timestamps.
* Depth. Compare the last two team games with the previous two. Measure the change in the player's lead or deficit against the busiest other player at the position in carries and in targets. This is an observed usage hierarchy. No current depth charts are applied to the past.
* Script. Over the last eight team games compare player carries and targets per team opportunity when leading by at least seven in the second half with the corresponding trailing rate. Shrink each rate toward his overall rate with 50 team opportunities. Multiply the difference by the pregame spread in touchdowns, capped at two either way. Use pre-snap scores only from prior games.

Fit corrections to the incumbent residual by position, separately for each family and jointly. Scale by training root mean square without centering, ridge penalty one quarter of training count. Bound each correction to two points. Zero input gives no adjustment. As a control also fit an intercept and projection slope to residuals and test the identical procedure on errors remaining after this recalibration. The control itself is diagnostic. Require lower pooled RMSE, improvement in at least three seasons and no increase in pooled MAE against both corresponding baselines. Require the joint proposal to beat passing simpler effects too. Check lineup consequences separately on eight seeded drafts per season per format, comparing each team's best projected lineup against its fixed opponent in Weeks 5–14. Keep the incumbent draft, transactions, standings and opponents fixed. Treat ties as half wins. Do not use these diagnostic games to tune the fit.

**Decision.** Keep the current projections for both leagues. [Experiment and tests](https://github.com/devz0r/Streamers/tree/2fddc1eea6842bbe2a3e84d867390358d54c8269) are on the situational-usage branch. The vacancy adjustment was the only one to reduce pooled RMSE, doing so in three seasons, but it increased MAE in both formats, including after recalibration. Among the 1,274 affected observations in each format, the squared-error improvement came from WR and TE. RB error increased. These position findings are exploratory. Do not select a new position subset on this evidence.

Removing the undated 2025 archive from both training and testing left 924 exposed cases. The resulting RMSE reductions were just 0.00069 ESPN and 0.00062 Yahoo. MAE still increased. The depth adjustment increased RMSE every year. Script helped MAE slightly but raised RMSE. Combining the three increased both errors and lost six net lineup wins on ESPN and one on Yahoo. Vacancy alone was flat on ESPN wins and added two on Yahoo. Those small differences are insufficient to change the rule.

**Inputs and limits.** The existing public projection replay uses nflverse weekly rosters, injury reports, snap counts, prior games, opportunity data and closing lines. The skill baseline has no archived platform projection or live consensus blend. Its existing settings reflect earlier studies of these seasons. Only the new fits and their preprocessing are held out. The same NFL games underlie both scoring sheets. Weekly status feeds can be revised, so use the results as a pregame proxy. They cannot establish what was known at a waiver deadline.

Use the most recent four scheduled games this season for the same franchise, with no signal before four games. Gaps in play data disable the affected window. Count recorded ball carriers and intended receivers on rushes and passes, excluding deleted plays, kneels and two-point attempts. Use the current replay roster at each position to define teammates. The opportunity channels use separate shares among players with work in that channel. Only the reported Out status supplies vacant work. For script, both leading and trailing opportunities must exist. A missing spread disables script. Shrink to the player's channel rate among all team carries and targets. No player with unknown future participation is dropped from the lineup replay based on a missing outcome. As in the existing replay, no points in the box score yields zero lineup points. Projection grading excluded 136 ESPN and 137 Yahoo unverified outcomes. It included 281 snap-only zeroes in each format.

**Reading the tables.** The first table gives graded counts by position and exposure to any nonzero feature in each model. The next two give RMSE / MAE, first against incumbent projections and then against the training-fold control. Deltas are candidate minus reference. Years better counts decreases in RMSE. The next two tables give exposed-case RMSE, exposed position deltas and counts, and a 95% interval for the *overall* RMSE change. This descriptive interval resamples whole NFL weeks within each year 5,000 times, holding forecasts fixed. It omits refitting uncertainty. The dated-only sensitivity refits vacancy without 2025. The lineup table gives baseline wins and points, then changed lineups / net wins / net points against the same opponents. Each side is evaluated separately, so the incumbent wins exactly half the team-weeks. Repeated players and overlapping drafts are dependent. This tests weekly skill lineup choices only. It does not estimate championship odds.

#### ESPN situational usage

| Season | Eligible | Graded | Snap zeros | RB | WR | TE | vacancy | depth | script | joint |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2022 | 2328 | 2283 | 81 | 697 | 1097 | 489 | 369 | 2198 | 2040 | 2250 |
| 2023 | 2281 | 2250 | 73 | 669 | 1113 | 468 | 283 | 2162 | 2016 | 2235 |
| 2024 | 2276 | 2246 | 55 | 656 | 1103 | 487 | 272 | 2175 | 2037 | 2232 |
| 2025 | 2341 | 2311 | 72 | 687 | 1067 | 557 | 350 | 2228 | 2088 | 2289 |
| All | 9226 | 9090 | 281 | 2709 | 4380 | 2001 | 1274 | 8763 | 8181 | 9006 |

| Season | base | vacancy | depth | script | joint |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2022 | 6.74743 / 5.10068 | 6.75832 / 5.12041 | 6.75362 / 5.10233 | 6.74836 / 5.09881 | 6.76764 / 5.12208 |
| 2023 | 6.54899 / 4.95353 | 6.54061 / 4.95360 | 6.55675 / 4.95759 | 6.55363 / 4.95407 | 6.55488 / 4.95818 |
| 2024 | 6.79505 / 5.18337 | 6.78353 / 5.17883 | 6.79946 / 5.18831 | 6.79700 / 5.18044 | 6.78835 / 5.17813 |
| 2025 | 6.65442 / 5.04854 | 6.64089 / 5.05070 | 6.66336 / 5.05505 | 6.65314 / 5.04958 | 6.64865 / 5.05712 |
| All | 6.68709 / 5.07144 | 6.68151 / 5.07583 | 6.69391 / 5.07573 | 6.68862 / 5.07064 | 6.69051 / 5.07884 |

| Season | control | vacancy | depth | script | joint |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2022 | 6.74090 / 5.15859 | 6.75437 / 5.17977 | 6.74822 / 5.16177 | 6.74176 / 5.15737 | 6.76433 / 5.18314 |
| 2023 | 6.54131 / 4.99904 | 6.53607 / 4.99981 | 6.55014 / 5.00256 | 6.54602 / 4.99964 | 6.55112 / 5.00459 |
| 2024 | 6.78245 / 5.21084 | 6.77459 / 5.20984 | 6.78549 / 5.21377 | 6.78430 / 5.20849 | 6.77781 / 5.20755 |
| 2025 | 6.65934 / 5.11867 | 6.65078 / 5.12298 | 6.66791 / 5.12423 | 6.65702 / 5.11955 | 6.65728 / 5.12811 |
| All | 6.68166 / 5.12186 | 6.67967 / 5.12822 | 6.68859 / 5.12567 | 6.68289 / 5.12134 | 6.68829 / 5.13098 |

| Model | Δ RMSE | Δ MAE | Years better | Gate | Control Δ RMSE | Control Δ MAE | Years better | Gate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| vacancy | -0.00558 | +0.00440 | 3 | defer | -0.00199 | +0.00636 | 3 | defer |
| depth | +0.00682 | +0.00429 | 0 | defer | +0.00693 | +0.00381 | 0 | defer |
| script | +0.00153 | -0.00080 | 1 | defer | +0.00123 | -0.00052 | 1 | defer |
| joint | +0.00342 | +0.00741 | 2 | defer | +0.00664 | +0.00913 | 2 | defer |

| Input | Exposed | Base RMSE | New RMSE | RB Δ | WR Δ | TE Δ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| vacancy | 1274 | 7.00660 | 6.96852 | +0.03163 | -0.05374 | -0.05506 |
| depth | 8763 | 6.71129 | 6.71834 | +0.00717 | +0.00930 | +0.00102 |
| script | 8181 | 6.70093 | 6.70262 | +0.00102 | +0.00050 | +0.00593 |
| joint | 9006 | 6.69347 | 6.69692 | +0.01075 | -0.00103 | +0.00341 |

| Input | RB | WR | TE | Δ RMSE 2.5% | 97.5% |
| --- | ---: | ---: | ---: | ---: | ---: |
| vacancy | 218 | 883 | 173 | -0.01109 | -0.00012 |
| depth | 2672 | 4200 | 1891 | +0.00360 | +0.01031 |
| script | 2429 | 3951 | 1801 | -0.00165 | +0.00445 |
| joint | 2686 | 4338 | 1982 | -0.00356 | +0.01051 |

| Dated only | Graded | Exposed | Base | Vacancy |
| --- | ---: | ---: | ---: | ---: |
| 2022 | 2283 | 369 | 6.74743 / 5.10068 | 6.75764 / 5.12050 |
| 2023 | 2250 | 283 | 6.54899 / 4.95353 | 6.54783 / 4.95147 |
| 2024 | 2246 | 272 | 6.79505 / 5.18337 | 6.78379 / 5.17561 |
| All | 6779 | 924 | 6.69819 / 5.07924 | 6.69750 / 5.08266 |

| Season | Team-weeks | Wins | Points | vacancy | depth | script | joint |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2022 | 800 | 400 | 78570.68 | 37 / -1 / -59.00 | 34 / -4 / -18.00 | 24 / -2 / -15.24 | 69 / -4 / -60.76 |
| 2023 | 800 | 400 | 80211.40 | 18 / -1 / -55.90 | 35 / -3 / -51.70 | 32 / +0 / +78.54 | 60 / -4 / -71.26 |
| 2024 | 800 | 400 | 80176.22 | 25 / +2 / +51.42 | 24 / +1 / -53.50 | 20 / +0 / -31.50 | 51 / +5 / -9.58 |
| 2025 | 800 | 400 | 78352.74 | 22 / +0 / +12.30 | 26 / -3 / -17.10 | 18 / +0 / +14.80 | 50 / -3 / -11.90 |
| All | 3200 | 1600 | 317311.04 | 102 / +0 / -51.18 | 119 / -9 / -140.30 | 94 / -2 / +46.60 | 230 / -6 / -153.50 |


#### Yahoo situational usage

| Season | Eligible | Graded | Snap zeros | RB | WR | TE | vacancy | depth | script | joint |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2022 | 2329 | 2284 | 81 | 697 | 1098 | 489 | 369 | 2199 | 2041 | 2251 |
| 2023 | 2282 | 2251 | 73 | 669 | 1114 | 468 | 283 | 2163 | 2017 | 2236 |
| 2024 | 2276 | 2246 | 55 | 656 | 1103 | 487 | 272 | 2175 | 2037 | 2232 |
| 2025 | 2342 | 2311 | 72 | 687 | 1067 | 557 | 350 | 2228 | 2088 | 2289 |
| All | 9229 | 9092 | 281 | 2709 | 4382 | 2001 | 1274 | 8765 | 8183 | 9008 |

| Season | base | vacancy | depth | script | joint |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2022 | 6.75478 / 5.10312 | 6.76573 / 5.12288 | 6.76106 / 5.10477 | 6.75548 / 5.10116 | 6.77489 / 5.12436 |
| 2023 | 6.55189 / 4.95639 | 6.54354 / 4.95648 | 6.55968 / 4.96032 | 6.55651 / 4.95681 | 6.55772 / 4.96089 |
| 2024 | 6.79857 / 5.18551 | 6.78711 / 5.18102 | 6.80309 / 5.19041 | 6.80054 / 5.18250 | 6.79204 / 5.18019 |
| 2025 | 6.65883 / 5.05307 | 6.64532 / 5.05522 | 6.66785 / 5.05946 | 6.65683 / 5.05333 | 6.65243 / 5.06069 |
| All | 6.69165 / 5.07442 | 6.68611 / 5.07885 | 6.69854 / 5.07865 | 6.69293 / 5.07336 | 6.69491 / 5.08150 |

| Season | control | vacancy | depth | script | joint |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2022 | 6.74832 / 5.16135 | 6.76183 / 5.18256 | 6.75574 / 5.16469 | 6.74889 / 5.16031 | 6.77159 / 5.18612 |
| 2023 | 6.54415 / 5.00156 | 6.53895 / 5.00235 | 6.55307 / 5.00494 | 6.54884 / 5.00222 | 6.55393 / 5.00719 |
| 2024 | 6.78600 / 5.21314 | 6.77818 / 5.21219 | 6.78913 / 5.21604 | 6.78786 / 5.21067 | 6.78150 / 5.20971 |
| 2025 | 6.66362 / 5.12317 | 6.65509 / 5.12748 | 6.67228 / 5.12857 | 6.66054 / 5.12328 | 6.66088 / 5.13165 |
| All | 6.68619 / 5.12488 | 6.68424 / 5.13126 | 6.69321 / 5.12864 | 6.68716 / 5.12420 | 6.69264 / 5.13380 |

| Model | Δ RMSE | Δ MAE | Years better | Gate | Control Δ RMSE | Control Δ MAE | Years better | Gate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| vacancy | -0.00553 | +0.00442 | 3 | defer | -0.00195 | +0.00638 | 3 | defer |
| depth | +0.00690 | +0.00422 | 0 | defer | +0.00702 | +0.00377 | 0 | defer |
| script | +0.00129 | -0.00107 | 1 | defer | +0.00097 | -0.00068 | 1 | defer |
| joint | +0.00326 | +0.00707 | 2 | defer | +0.00646 | +0.00893 | 2 | defer |

| Input | Exposed | Base RMSE | New RMSE | RB Δ | WR Δ | TE Δ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| vacancy | 1274 | 7.00960 | 6.97183 | +0.03173 | -0.05349 | -0.05398 |
| depth | 8765 | 6.71596 | 6.72309 | +0.00720 | +0.00936 | +0.00124 |
| script | 8183 | 6.70543 | 6.70686 | +0.00099 | +0.00046 | +0.00470 |
| joint | 9008 | 6.69803 | 6.70133 | +0.01075 | -0.00095 | +0.00239 |

| Input | RB | WR | TE | Δ RMSE 2.5% | 97.5% |
| --- | ---: | ---: | ---: | ---: | ---: |
| vacancy | 218 | 883 | 173 | -0.01103 | -0.00008 |
| depth | 2672 | 4202 | 1891 | +0.00363 | +0.01040 |
| script | 2429 | 3953 | 1801 | -0.00196 | +0.00427 |
| joint | 2686 | 4340 | 1982 | -0.00376 | +0.01034 |

| Dated only | Graded | Exposed | Base | Vacancy |
| --- | ---: | ---: | ---: | ---: |
| 2022 | 2284 | 369 | 6.75478 / 5.10312 | 6.76506 / 5.12298 |
| 2023 | 2251 | 283 | 6.55189 / 4.95639 | 6.55080 / 4.95433 |
| 2024 | 2246 | 272 | 6.79857 / 5.18551 | 6.78736 / 5.17778 |
| All | 6781 | 924 | 6.70279 / 5.08170 | 6.70217 / 5.08515 |

| Season | Team-weeks | Wins | Points | vacancy | depth | script | joint |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2022 | 1120 | 560 | 111233.90 | 20 / +2 / +16.04 | 33 / -2 / -28.16 | 21 / +1 / +21.20 | 42 / +0 / -15.90 |
| 2023 | 1120 | 560 | 116079.50 | 18 / +0 / -3.10 | 31 / -1 / -23.00 | 20 / -2 / -8.10 | 45 / -1 / -23.70 |
| 2024 | 1120 | 560 | 118019.74 | 7 / -1 / +6.80 | 30 / -2 / +34.62 | 24 / +0 / +6.20 | 36 / -1 / +91.70 |
| 2025 | 1120 | 560 | 114025.72 | 20 / +1 / +17.34 | 23 / +0 / -47.30 | 7 / +0 / +22.00 | 34 / +1 / +10.24 |
| All | 4480 | 2240 | 459358.86 | 65 / +2 / +37.08 | 117 / -5 / -63.84 | 72 / -1 / +41.30 | 157 / -1 / +62.34 |

#### Reproducing the situational usage test

Use Python 3.11 on the linked experiment commit. Supply the public historical inputs used by the league replay plus 2022–2025 nflverse play-by-play, player stats, snap counts and injury reports in the configured raw cache, and schedules. The weekly file is a trusted local pickle made by grade_league_odds.weekly_projections. The commands create it if absent. The original runs reused /workspace/replacement-weekly.pkl for ESPN and /workspace/wire-yahoo-weekly.pkl for Yahoo.

```bash
export STREAMER_CREDIT_FREE=1 OPENBLAS_NUM_THREADS=1
for profile in espn yahoo; do
    .venv/bin/python scripts/grade_usage.py "$profile" "/workspace/usage-$profile.pkl" "/workspace/usage-$profile"
    .venv/bin/python scripts/score_usage.py "/workspace/usage-$profile"
done
.venv/bin/python -m pytest -q -p no:warnings tests/test_situational_usage.py
```

### Projection weights by decision time

**Protocol fixed before scoring.** Use the 2026 first-parent history through 3ba0fb85, separately for each league. The three checkpoints are Wednesday 3:30 a.m. ET (before waivers), Thursday noon ET and each team's scheduled kickoff. Use the latest changed skill log committed strictly before each cutoff. Take only that file's latest forecast batch, logged strictly before the cutoff and at most 24 hours old. Exclude games already started. Never carry an older row into a new batch. Omit duplicate NFL identities within a checkpoint and player-week. Commit time approximates availability. It does not prove Pages had deployed.

Use untagged QB/RB/WR/TE projections of at least three points in the archived final blend. Leave Yahoo quarterbacks out through Week 8 due to the historical scoring change. Use completed games and the league's scoring sheet. Count a player on the weekly roster without a stat line as zero only with team stat and snap coverage. Distinguish snap-confirmed zeroes from other roster zeroes. Do not impute unresolved outcomes. Include absences in the primary grade since a pregame choice bears that risk.

Use Weeks 3–5 for initial training, then test Weeks 6–14 one week at a time using only earlier weeks. Keep all forecasts of the same NFL week together. Compare the archived final number, the incumbent, a pooled adjustment and a decision-time adjustment. To avoid relearning Yahoo's existing final step, before that step was logged emulate it from earlier weeks' kickoff observations with stat lines, using the production minimum 150 and shrinkage of 300. Keep the recorded final where the step was logged. ESPN uses the recorded final throughout.

Fit additional weights toward the platform, market (version 2), Sleeper and the internal model. Missing or invalid source forecasts leave their weight on the incumbent. Use nonnegative weights in steps of 0.1 totaling at most 0.5. Minimize squared error with a penalty per source of 300 times its mean squared available gap times squared departure from the prior weight. Pool with a prior of zero, then fit each checkpoint with the pooled weights as prior. Give each player-week total weight one when pooling or reporting across checkpoints. Score identical cases. Require lower overall RMSE and no worse overall MAE, lower RMSE in multiple weeks and deterioration in at most one evaluable week versus both incumbent and pooled for a timing effect. Test pooled versus incumbent under the same rule. Check each deadline separately. A shared gain cannot justify timing. Keep the incumbent on sparse or inconsistent evidence.

**Decision.** Retain existing weights on both platforms. The [experiment and tests](https://github.com/devz0r/Streamers/tree/41137c762b84728db3a563ce1196c4d44e609e3e) recover 86 distinct snapshots from 596 revisions per league. All nine evaluation weeks have observations at all three checkpoints. Week 3 contributes kickoff training observations only. There are 10,729 scored checkpoint forecasts covering 2,101 ESPN and 1,970 Yahoo player-weeks. Players can occur in both leagues. None of the checkpoint-specific or shared adjustments passed.

On ESPN the timed adjustment increased RMSE by 0.01054 overall and lost to the incumbent in six weeks. On Yahoo it increased RMSE by 0.00063 and lost in four. At Yahoo waiver time the shared weights lowered RMSE by 0.00249 and MAE by 0.00463 but increased RMSE in two weeks. The timed weights lost in three weeks there. Yahoo's recorded blend and reconstructed incumbent differ because its final platform step arrived during this sample. The reconstructed control approximates the earlier weeks using only eligible cases at the last pregame snapshot. It cannot replay every past projection with today's code.

**Timing versus weighting.** On the same player-weeks observed at all three times, incumbent RMSE fell from 6.75918 at waivers to 6.65859 at kickoff on ESPN (7 of 9 weeks better), and 7.04868 to 6.88620 on Yahoo (8 of 9). Median age of the kickoff forecast was 78 minutes ESPN and 76 Yahoo. Market coverage rose from about 10% at waiver time to 98% at kickoff. Injury news, roster changes, new inputs and selection also vary. These comparisons cannot identify which update caused the improvement.

**Exploratory start/sit check.** After scoring, compare pairs observed at all three times, in the same position, week and kickoff slot. Require each incumbent waiver forecast to be at least six, with a nonzero gap no larger than two points. Keep the original pick on ties. On ESPN, 304 of 1,763 close pairs flipped by kickoff. The new pick scored more 166 times, less 137 times, tied once and averaged 0.861 additional points per flip. On Yahoo 290 of 1,572 flipped, with 159 better, 129 worse and two ties, averaging 1.332 additional points. Both had net gains in six of nine weeks. Midweek was mixed. Recheck close choices near lock when possible. These hypothetical pairs share players. They cannot establish realized lineup changes or wins.

**Table key.** Accuracy cells give RMSE / MAE in league points. N counts distinct player-weeks. Snap and roster count records with no stat line, respectively with and without a linked positive offensive snap count. Age is the median time from logging to cutoff in minutes. Source coverage counts usable records. Exclude source values at or below 0.5 or above the existing position limits. The weights table gives additional percentages toward platform / market / Sleeper / internal in that order. Missing inputs retain the corresponding share on the incumbent. Deltas are candidate minus reference. Better and worse count weeks by RMSE. The last three tables restrict to matched players, then close pairs and matched weekly RMSE. Week signs in the close-pair table refer to net points on switches.

#### ESPN decision time

596 revisions, 86 snapshots, 14309 records, 6689 eligible, 1161 warm-up, 0 unresolved in test.

| Time | Player-weeks | Records | Snap | Roster | Age, min | Platform | Market | Sleeper | Internal |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| waiver | 1845 | 1845 | 50 | 75 | 348 | 1826 | 181 | 1653 | 1844 |
| midweek | 1722 | 1722 | 50 | 42 | 186 | 1704 | 1222 | 1534 | 1722 |
| kickoff | 1961 | 1961 | 55 | 14 | 78 | 1949 | 1922 | 1925 | 1961 |
| all | 2101 | 5528 | 155 | 131 | 186 | 5479 | 3325 | 5112 | 5527 |

| Time | Week | N | Archived | Incumbent | Pooled | Timed |
|---|---:|---:|---:|---:|---:|---:|
| waiver | 6 | 212 | 6.38237 / 5.13991 | 6.38237 / 5.13991 | 6.38237 / 5.13991 | 6.37867 / 5.12813 |
| waiver | 7 | 199 | 6.40160 / 5.02513 | 6.40160 / 5.02513 | 6.40947 / 5.02629 | 6.43377 / 5.05974 |
| waiver | 8 | 196 | 7.37556 / 5.60071 | 7.37556 / 5.60071 | 7.37138 / 5.59870 | 7.38287 / 5.60452 |
| waiver | 9 | 205 | 6.71236 / 5.20527 | 6.71236 / 5.20527 | 6.70298 / 5.18038 | 6.72643 / 5.20603 |
| waiver | 10 | 198 | 7.17511 / 5.60606 | 7.17511 / 5.60606 | 7.20775 / 5.63901 | 7.19238 / 5.62545 |
| waiver | 11 | 192 | 5.96093 / 4.79302 | 5.96093 / 4.79302 | 5.96868 / 4.79646 | 5.96662 / 4.80316 |
| waiver | 12 | 239 | 7.38657 / 5.44573 | 7.38657 / 5.44573 | 7.37614 / 5.42890 | 7.38947 / 5.45649 |
| waiver | 13 | 190 | 6.60748 / 5.05732 | 6.60748 / 5.05732 | 6.60685 / 5.05597 | 6.59924 / 5.04743 |
| waiver | 14 | 214 | 7.04070 / 5.39187 | 7.04070 / 5.39187 | 7.04005 / 5.37986 | 7.04921 / 5.37640 |
| waiver | All | 1845 | 6.81338 / 5.25801 | 6.81338 / 5.25801 | 6.81547 / 5.25533 | 6.82171 / 5.26259 |
| midweek | 6 | 202 | 6.33228 / 5.07485 | 6.33228 / 5.07485 | 6.33228 / 5.07485 | 6.31030 / 5.05140 |
| midweek | 7 | 184 | 6.45201 / 5.06674 | 6.45201 / 5.06674 | 6.44221 / 5.05484 | 6.48090 / 5.09790 |
| midweek | 8 | 181 | 6.88921 / 5.27409 | 6.88921 / 5.27409 | 6.88509 / 5.25853 | 6.89490 / 5.27240 |
| midweek | 9 | 195 | 6.46639 / 5.01856 | 6.46639 / 5.01856 | 6.46776 / 5.00252 | 6.44816 / 5.00227 |
| midweek | 10 | 179 | 7.29865 / 5.65514 | 7.29865 / 5.65514 | 7.32086 / 5.66228 | 7.30737 / 5.63906 |
| midweek | 11 | 187 | 5.96059 / 4.76048 | 5.96059 / 4.76048 | 5.95656 / 4.75912 | 5.94375 / 4.76264 |
| midweek | 12 | 210 | 7.29592 / 5.27767 | 7.29592 / 5.27767 | 7.30224 / 5.28017 | 7.33794 / 5.31892 |
| midweek | 13 | 184 | 6.60622 / 4.99348 | 6.60622 / 4.99348 | 6.60493 / 4.98561 | 6.60926 / 4.97854 |
| midweek | 14 | 200 | 6.80016 / 5.17210 | 6.80016 / 5.17210 | 6.79783 / 5.16040 | 6.81039 / 5.14186 |
| midweek | All | 1722 | 6.69303 / 5.14207 | 6.69303 / 5.14207 | 6.69429 / 5.13604 | 6.69869 / 5.13911 |
| kickoff | 6 | 228 | 6.25244 / 5.00289 | 6.25244 / 5.00289 | 6.25244 / 5.00289 | 6.23476 / 4.98780 |
| kickoff | 7 | 218 | 6.23266 / 4.95624 | 6.23266 / 4.95624 | 6.22313 / 4.94136 | 6.22388 / 4.93505 |
| kickoff | 8 | 215 | 7.08153 / 5.35726 | 7.08153 / 5.35726 | 7.07129 / 5.34742 | 7.09035 / 5.37313 |
| kickoff | 9 | 218 | 6.52596 / 5.04977 | 6.52596 / 5.04977 | 6.52555 / 5.02941 | 6.50372 / 5.01840 |
| kickoff | 10 | 202 | 7.24191 / 5.66624 | 7.24191 / 5.66624 | 7.30155 / 5.68881 | 7.29184 / 5.67099 |
| kickoff | 11 | 191 | 5.85274 / 4.68555 | 5.85274 / 4.68555 | 5.88594 / 4.70541 | 5.89028 / 4.72352 |
| kickoff | 12 | 247 | 6.92079 / 5.05923 | 6.92079 / 5.05923 | 6.93105 / 5.07289 | 6.94312 / 5.09529 |
| kickoff | 13 | 213 | 6.60980 / 5.03141 | 6.60980 / 5.03141 | 6.61375 / 5.01911 | 6.59980 / 5.00557 |
| kickoff | 14 | 229 | 6.71515 / 5.07865 | 6.71515 / 5.07865 | 6.71158 / 5.06582 | 6.71346 / 5.06062 |
| kickoff | All | 1961 | 6.62414 / 5.09823 | 6.62414 / 5.09823 | 6.63286 / 5.09638 | 6.63043 / 5.09619 |
| all | 6 | 246 | 6.30745 / 5.03118 | 6.30745 / 5.03118 | 6.30745 / 5.03118 | 6.29665 / 5.01591 |
| all | 7 | 226 | 6.32428 / 5.00668 | 6.32428 / 5.00668 | 6.32276 / 5.00152 | 6.34790 / 5.02630 |
| all | 8 | 222 | 7.20613 / 5.47092 | 7.20613 / 5.47092 | 7.19136 / 5.46116 | 7.21179 / 5.48484 |
| all | 9 | 233 | 6.70346 / 5.17405 | 6.70346 / 5.17405 | 6.69525 / 5.14675 | 6.69185 / 5.15242 |
| all | 10 | 219 | 7.44035 / 5.74790 | 7.44035 / 5.74790 | 7.50009 / 5.78501 | 7.49261 / 5.76742 |
| all | 11 | 218 | 5.84742 / 4.68059 | 5.84742 / 4.68059 | 5.86244 / 4.69320 | 5.86459 / 4.70568 |
| all | 12 | 262 | 7.13607 / 5.21935 | 7.13607 / 5.21935 | 7.13549 / 5.21747 | 7.15337 / 5.24704 |
| all | 13 | 228 | 6.53973 / 4.96758 | 6.53973 / 4.96758 | 6.54308 / 4.95739 | 6.53751 / 4.94898 |
| all | 14 | 247 | 6.81066 / 5.18947 | 6.81066 / 5.18947 | 6.80930 / 5.18079 | 6.81336 / 5.16989 |
| all | All | 2101 | 6.72263 / 5.16436 | 6.72263 / 5.16436 | 6.72828 / 5.16256 | 6.73317 / 5.16752 |

| Time | Comparison | Δ RMSE | Δ MAE | Better | Worse | Gate |
|---|---:|---:|---:|---:|---:|---:|
| waiver | pooled vs base | +0.00209 | -0.00267 | 5 | 3 | defer |
| waiver | timed vs base | +0.00832 | +0.00459 | 2 | 7 | defer |
| waiver | timed vs pooled | +0.00623 | +0.00726 | 4 | 5 | defer |
| midweek | pooled vs base | +0.00126 | -0.00602 | 5 | 3 | defer |
| midweek | timed vs base | +0.00566 | -0.00296 | 3 | 6 | defer |
| midweek | timed vs pooled | +0.00441 | +0.00307 | 4 | 5 | defer |
| kickoff | pooled vs base | +0.00872 | -0.00185 | 4 | 4 | defer |
| kickoff | timed vs base | +0.00629 | -0.00204 | 5 | 4 | defer |
| kickoff | timed vs pooled | -0.00243 | -0.00019 | 4 | 5 | defer |
| all | pooled vs base | +0.00566 | -0.00180 | 5 | 3 | defer |
| all | timed vs base | +0.01054 | +0.00317 | 3 | 6 | defer |
| all | timed vs pooled | +0.00489 | +0.00497 | 4 | 5 | defer |

| Week | Pooled | waiver | midweek | kickoff |
|---|---:|---:|---:|---:|
| 6 | 0 / 0 / 0 / 0 | 20 / 0 / 0 / 0 | 20 / 0 / 0 / 0 | 10 / 0 / 0 / 10 |
| 7 | 10 / 0 / 0 / 10 | 30 / 0 / 10 / 0 | 40 / 0 / 10 / 0 | 20 / 10 / 0 / 20 |
| 8 | 10 / 0 / 20 / 20 | 10 / 0 / 30 / 10 | 20 / 0 / 20 / 10 | 20 / 10 / 0 / 20 |
| 9 | 0 / 0 / 20 / 20 | 0 / 10 / 30 / 10 | 20 / 0 / 20 / 10 | 10 / 0 / 10 / 20 |
| 10 | 10 / 0 / 10 / 30 | 10 / 10 / 10 / 20 | 20 / 0 / 10 / 20 | 20 / 0 / 0 / 30 |
| 11 | 10 / 10 / 10 / 20 | 10 / 30 / 0 / 10 | 30 / 0 / 10 / 10 | 20 / 10 / 0 / 20 |
| 12 | 10 / 10 / 10 / 20 | 10 / 30 / 0 / 10 | 30 / 0 / 0 / 20 | 20 / 20 / 0 / 10 |
| 13 | 0 / 10 / 10 / 10 | 10 / 20 / 10 / 10 | 20 / 0 / 10 / 10 | 10 / 10 / 0 / 10 |
| 14 | 0 / 10 / 0 / 10 | 10 / 10 / 10 / 20 | 20 / 0 / 10 / 20 | 10 / 10 / 0 / 10 |

| Same players | N | Incumbent | Pooled | Timed |
|---|---:|---:|---:|---:|
| waiver | 1584 | 6.75918 / 5.19009 | 6.76650 / 5.18981 | 6.76701 / 5.19244 |
| midweek | 1584 | 6.74234 / 5.20052 | 6.74589 / 5.19455 | 6.74546 / 5.19397 |
| kickoff | 1584 | 6.65859 / 5.16015 | 6.66200 / 5.15489 | 6.65845 / 5.15369 |

| Time | Close pairs | Flips | Better | Worse | Ties | Points per flip | Weeks + | Weeks − |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| midweek | 1763 | 208 | 92 | 116 | 0 | -1.418 | 3 | 6 |
| kickoff | 1763 | 304 | 166 | 137 | 1 | +0.861 | 6 | 3 |

| Matched week | N | Waiver | Midweek | Kickoff |
|---|---:|---:|---:|---:|
| 6 | 182 | 6.27776 | 6.36304 | 6.25467 |
| 7 | 173 | 6.35574 | 6.41447 | 6.36949 |
| 8 | 174 | 6.94829 | 6.94693 | 6.88848 |
| 9 | 183 | 6.55361 | 6.55123 | 6.58883 |
| 10 | 168 | 7.26067 | 7.25244 | 6.95691 |
| 11 | 163 | 6.08276 | 6.05146 | 5.99931 |
| 12 | 194 | 7.42765 | 7.28549 | 7.22350 |
| 13 | 162 | 6.67115 | 6.62243 | 6.56015 |
| 14 | 185 | 7.03114 | 6.99865 | 6.89606 |


#### Yahoo decision time

596 revisions, 86 snapshots, 9510 records, 6120 eligible, 919 warm-up, 0 unresolved in test.

| Time | Player-weeks | Records | Snap | Roster | Age, min | Platform | Market | Sleeper | Internal |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| waiver | 1722 | 1722 | 48 | 61 | 342 | 1134 | 178 | 1586 | 1721 |
| midweek | 1632 | 1632 | 51 | 34 | 185 | 1070 | 1159 | 1499 | 1630 |
| kickoff | 1847 | 1847 | 56 | 11 | 76 | 1222 | 1813 | 1823 | 1836 |
| all | 1970 | 5201 | 155 | 106 | 185 | 3426 | 3150 | 4908 | 5187 |

| Time | Week | N | Archived | Incumbent | Pooled | Timed |
|---|---:|---:|---:|---:|---:|---:|
| waiver | 6 | 150 | 6.65643 / 5.46967 | 6.65055 / 5.46680 | 6.64994 / 5.46852 | 6.65012 / 5.46909 |
| waiver | 7 | 175 | 6.37504 / 4.98720 | 6.41251 / 5.02252 | 6.42597 / 5.03514 | 6.43594 / 5.04254 |
| waiver | 8 | 170 | 7.13102 / 5.35553 | 7.10978 / 5.33925 | 7.10880 / 5.33313 | 7.13630 / 5.35185 |
| waiver | 9 | 205 | 7.07141 / 5.37224 | 7.06955 / 5.38487 | 7.05275 / 5.36461 | 7.05275 / 5.36461 |
| waiver | 10 | 197 | 7.62413 / 5.95711 | 7.65424 / 5.98177 | 7.65785 / 5.98312 | 7.64919 / 5.97579 |
| waiver | 11 | 192 | 6.26150 / 4.97318 | 6.26150 / 4.97318 | 6.25685 / 4.96956 | 6.25718 / 4.97187 |
| waiver | 12 | 233 | 7.83886 / 5.73069 | 7.83886 / 5.73069 | 7.83019 / 5.72666 | 7.81310 / 5.70848 |
| waiver | 13 | 185 | 6.87512 / 5.25173 | 6.87512 / 5.25173 | 6.87476 / 5.25018 | 6.86731 / 5.23730 |
| waiver | 14 | 215 | 7.50303 / 5.63367 | 7.50303 / 5.63367 | 7.50113 / 5.61698 | 7.50829 / 5.61460 |
| waiver | All | 1722 | 7.09968 / 5.43056 | 7.10401 / 5.43662 | 7.10152 / 5.43199 | 7.10176 / 5.42992 |
| midweek | 6 | 144 | 6.63344 / 5.36965 | 6.60083 / 5.35179 | 6.58660 / 5.34479 | 6.58231 / 5.34246 |
| midweek | 7 | 162 | 6.38793 / 4.95093 | 6.39962 / 4.96642 | 6.41006 / 4.97618 | 6.41158 / 4.98295 |
| midweek | 8 | 155 | 6.53131 / 4.96677 | 6.50718 / 4.94194 | 6.50203 / 4.92693 | 6.51218 / 4.93710 |
| midweek | 9 | 198 | 6.87417 / 5.27237 | 6.85570 / 5.26330 | 6.84798 / 5.24855 | 6.84798 / 5.24855 |
| midweek | 10 | 183 | 7.88804 / 6.07175 | 7.92768 / 6.09330 | 7.93620 / 6.08899 | 7.93620 / 6.08899 |
| midweek | 11 | 184 | 6.21825 / 4.91832 | 6.21825 / 4.91832 | 6.21254 / 4.91752 | 6.21254 / 4.91752 |
| midweek | 12 | 208 | 7.53833 / 5.47913 | 7.53833 / 5.47913 | 7.54331 / 5.48668 | 7.54529 / 5.48418 |
| midweek | 13 | 180 | 6.98159 / 5.21933 | 6.98159 / 5.21933 | 6.98875 / 5.22695 | 6.98044 / 5.21587 |
| midweek | 14 | 218 | 7.36559 / 5.52477 | 7.36559 / 5.52477 | 7.36365 / 5.50609 | 7.36365 / 5.50609 |
| midweek | All | 1632 | 6.99426 / 5.32396 | 6.99329 / 5.32288 | 6.99339 / 5.31875 | 6.99343 / 5.31864 |
| kickoff | 6 | 193 | 6.26576 / 5.01233 | 6.25090 / 5.01187 | 6.24604 / 5.01233 | 6.24395 / 5.01264 |
| kickoff | 7 | 190 | 6.26031 / 4.95274 | 6.24210 / 4.96136 | 6.24358 / 4.96822 | 6.25136 / 4.96992 |
| kickoff | 8 | 186 | 6.69539 / 5.02151 | 6.67904 / 5.00906 | 6.67821 / 5.00424 | 6.67254 / 5.00250 |
| kickoff | 9 | 205 | 6.86194 / 5.29995 | 6.86008 / 5.30515 | 6.85694 / 5.28884 | 6.85694 / 5.28884 |
| kickoff | 10 | 201 | 7.67506 / 5.98234 | 7.68399 / 5.98680 | 7.69579 / 5.98684 | 7.69579 / 5.98684 |
| kickoff | 11 | 186 | 6.15443 / 4.90172 | 6.15443 / 4.90172 | 6.16695 / 4.90818 | 6.16695 / 4.90818 |
| kickoff | 12 | 247 | 7.07158 / 5.17927 | 7.07158 / 5.17927 | 7.08145 / 5.19455 | 7.07390 / 5.20076 |
| kickoff | 13 | 207 | 6.96052 / 5.29116 | 6.96052 / 5.29116 | 6.97590 / 5.29296 | 6.95818 / 5.29359 |
| kickoff | 14 | 232 | 7.11935 / 5.27302 | 7.11935 / 5.27302 | 7.11016 / 5.24403 | 7.11144 / 5.26763 |
| kickoff | All | 1847 | 6.82519 / 5.21979 | 6.82132 / 5.22044 | 6.82508 / 5.21815 | 6.82214 / 5.22205 |
| all | 6 | 198 | 6.38283 / 5.09399 | 6.36618 / 5.08733 | 6.36022 / 5.08545 | 6.35791 / 5.08440 |
| all | 7 | 200 | 6.31142 / 4.96590 | 6.32239 / 4.98522 | 6.32978 / 4.99374 | 6.33483 / 4.99791 |
| all | 8 | 196 | 6.85359 / 5.17553 | 6.83347 / 5.15684 | 6.83187 / 5.15173 | 6.84485 / 5.16233 |
| all | 9 | 221 | 7.11263 / 5.46768 | 7.11828 / 5.47496 | 7.11037 / 5.45806 | 7.11037 / 5.45806 |
| all | 10 | 216 | 7.84836 / 6.04540 | 7.86179 / 6.05394 | 7.87303 / 6.05701 | 7.87055 / 6.05635 |
| all | 11 | 212 | 6.13931 / 4.88513 | 6.13931 / 4.88513 | 6.14313 / 4.88664 | 6.14203 / 4.88715 |
| all | 12 | 261 | 7.42588 / 5.42256 | 7.42588 / 5.42256 | 7.42869 / 5.43272 | 7.41933 / 5.42661 |
| all | 13 | 221 | 6.92486 / 5.25579 | 6.92486 / 5.25579 | 6.93748 / 5.25915 | 6.92295 / 5.25136 |
| all | 14 | 245 | 7.23349 / 5.40629 | 7.23349 / 5.40629 | 7.22787 / 5.38307 | 7.23217 / 5.39473 |
| all | All | 1970 | 6.96347 / 5.31338 | 6.96329 / 5.31457 | 6.96519 / 5.31217 | 6.96392 / 5.31329 |

| Time | Comparison | Δ RMSE | Δ MAE | Better | Worse | Gate |
|---|---:|---:|---:|---:|---:|---:|
| waiver | pooled vs base | -0.00249 | -0.00463 | 7 | 2 | defer |
| waiver | timed vs base | -0.00225 | -0.00670 | 6 | 3 | defer |
| waiver | timed vs pooled | +0.00024 | -0.00207 | 3 | 5 | defer |
| midweek | pooled vs base | +0.00010 | -0.00413 | 5 | 4 | defer |
| midweek | timed vs base | +0.00014 | -0.00424 | 5 | 4 | defer |
| midweek | timed vs pooled | +0.00004 | -0.00011 | 2 | 3 | defer |
| kickoff | pooled vs base | +0.00375 | -0.00228 | 4 | 5 | defer |
| kickoff | timed vs base | +0.00082 | +0.00161 | 5 | 4 | defer |
| kickoff | timed vs pooled | -0.00293 | +0.00390 | 4 | 2 | defer |
| all | pooled vs base | +0.00191 | -0.00240 | 4 | 5 | defer |
| all | timed vs base | +0.00063 | -0.00128 | 5 | 4 | defer |
| all | timed vs pooled | -0.00128 | +0.00112 | 5 | 3 | defer |

| Week | Pooled | waiver | midweek | kickoff |
|---|---:|---:|---:|---:|
| 6 | 30 / 0 / 0 / 0 | 40 / 0 / 0 / 0 | 40 / 0 / 0 / 0 | 50 / 0 / 0 / 0 |
| 7 | 30 / 10 / 0 / 0 | 40 / 0 / 0 / 0 | 50 / 0 / 0 / 0 | 30 / 20 / 0 / 0 |
| 8 | 30 / 0 / 10 / 10 | 20 / 0 / 30 / 0 | 40 / 0 / 10 / 0 | 40 / 0 / 0 / 10 |
| 9 | 40 / 0 / 0 / 10 | 40 / 0 / 0 / 10 | 40 / 0 / 0 / 10 | 40 / 0 / 0 / 10 |
| 10 | 40 / 0 / 0 / 10 | 30 / 0 / 0 / 20 | 40 / 0 / 0 / 10 | 40 / 0 / 0 / 10 |
| 11 | 30 / 10 / 0 / 10 | 20 / 10 / 0 / 20 | 30 / 10 / 0 / 10 | 30 / 10 / 0 / 10 |
| 12 | 30 / 10 / 0 / 10 | 20 / 10 / 0 / 20 | 40 / 0 / 0 / 10 | 30 / 20 / 0 / 0 |
| 13 | 20 / 10 / 10 / 10 | 0 / 20 / 10 / 20 | 40 / 0 / 0 / 10 | 40 / 10 / 0 / 0 |
| 14 | 30 / 10 / 0 / 10 | 0 / 20 / 10 / 20 | 30 / 10 / 0 / 10 | 40 / 10 / 0 / 0 |

| Same players | N | Incumbent | Pooled | Timed |
|---|---:|---:|---:|---:|
| waiver | 1494 | 7.04868 / 5.36013 | 7.04733 / 5.35416 | 7.04896 / 5.35145 |
| midweek | 1494 | 6.98587 / 5.32818 | 6.98364 / 5.32129 | 6.98430 / 5.32181 |
| kickoff | 1494 | 6.88620 / 5.28621 | 6.88449 / 5.28021 | 6.88237 / 5.28343 |

| Time | Close pairs | Flips | Better | Worse | Ties | Points per flip | Weeks + | Weeks − |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| midweek | 1572 | 167 | 92 | 75 | 0 | +0.606 | 6 | 3 |
| kickoff | 1572 | 290 | 159 | 129 | 2 | +1.332 | 6 | 3 |

| Matched week | N | Waiver | Midweek | Kickoff |
|---|---:|---:|---:|---:|
| 6 | 131 | 6.70210 | 6.70313 | 6.58463 |
| 7 | 150 | 6.36834 | 6.41468 | 6.33810 |
| 8 | 146 | 6.51135 | 6.51227 | 6.47574 |
| 9 | 188 | 6.80071 | 6.78229 | 6.80263 |
| 10 | 170 | 7.79114 | 7.74952 | 7.45463 |
| 11 | 162 | 6.35740 | 6.26684 | 6.24893 |
| 12 | 188 | 7.83537 | 7.58188 | 7.46128 |
| 13 | 158 | 6.99653 | 6.93281 | 6.81682 |
| 14 | 201 | 7.47536 | 7.41114 | 7.30838 |

#### Reproducing the decision-time replay

Use Python 3.11 on the experiment commit with full Git history through 3ba0fb85. The script reads selected public skill log columns with Git, the league scoring settings, and public nflverse data in the local raw cache. It does not read any private consensus files. The public schedules, player stats and offensive snaps had completed games through Week 14. Weekly rosters included Week 15. Only Weeks 3–14 entered the replay. Archived predictions have their original inputs and model versions. Outcomes use retrospective public stats including corrections. This assumes preceding weeks' scores were available by the next waiver deadline. Later data revisions can change exact metrics.

```bash
.venv/bin/python scripts/grade_decision_time.py espn
.venv/bin/python scripts/grade_decision_time.py yahoo
.venv/bin/python -m pytest -q -p no:warnings tests/test_decision_time.py
```

Public cache SHA-256 values for this replay

```text
5352bee998978d4ab399de1c068e6414ac7e94af3fb4fbe0ad11479f281beb15  data/raw/schedules.parquet
f2497dd2ae929e793e04ba2ce82a0d1b0b3fe3a0828445c8d001506cbac85e5c  data/raw/player_stats_2026.parquet
69ae8ca65b2ad643ad27a24cf0af23282f131c9245dace4bf4c153e5ee97ccf0  data/raw/rosters_weekly_2026.parquet
f559e10c90f6b133d3119f1627dddf6d88cb70b7ccc401bf514001908d7a78d9  data/raw/snap_counts_2026.parquet
```

### Forecast disagreement and weekly uncertainty

**Protocol fixed before scoring.** Keep the archived blended forecast fixed. Use the Session 6 public forecast reconstruction and inclusion rules, including the early Yahoo QB exclusion, against completed team games on each league's scoring sheet. One last pregame forecast per player-week for player grading, Weeks 3–5 for warm-up and Weeks 6–14 held out forward one week at a time. No outcomes from the current week enter any fit. Work separately by league. Primary metric is continuous ranked probability score (CRPS), lower is better. Check the 15th–85th percentile interval score, coverage and width, plus Brier score for at least 20 points. Require lower overall CRPS, gains in multiple weeks and at most one worse week versus both the reconstructed incumbent and control. Require no overall degradation in interval score or matchup Brier. Test the control separately against the incumbent. No deployment on sparse or inconsistent evidence.

**Forecasts.** Reconstruct the incumbent spread from the production position and pre-market projection buckets on 2021–2025, the recent player style features through the prior week and the production quantile shape. The exact historic standard deviations and live team totals are absent from the log. Use a neutral environment for both leagues and all arms. Use 512 equally weighted midpoint quantiles with the simulator's zero floor. Adjust width around the incumbent distribution's mean, floor again and rescale to preserve that mean. This preserves even the effect of the incumbent floor on the simulated mean.

The control estimates residual scale using position, point projection, baseline spread and four source availability indicators. The candidate adds one feature, the population standard deviation of available platform, market, Sleeper and internal projections divided by baseline spread. Use the same source validity rules as the decision-time replay. Both use the incumbent with fewer than two sources. Ridge regression predicts the fractional excess of absolute error over the incumbent's expected absolute error, with the ratio capped at four. Center and scale features on training rows only, cap standardized inputs at three in magnitude, use 300 units of ridge penalty including the intercept, and bound multipliers to 0.75–1.25. Report high and low disagreement groups by training quartiles as a diagnostic.

**Matchups.** Use a separate synchronized forecast before Sunday 12:45 p.m. ET for games still to come, Weeks 9–14 in both leagues for comparable quarterback data. Create 128 seeded synthetic skill-only matchups per week with the league's starting slots. Draw distinct starters from the top one QB, two RB, two WR and one TE per league team at each position, then fill FLEX from the best remaining eligible pool. Give the first side a same-position alternative within two projected points of its last FLEX and use the higher forecast as its default. Grade calibrated win chances for the fixed lineups with Brier and log loss. Use 16,384 common correlated draws, preserving teammate and opponent correlations. Check which FLEX choice maximizes simulated win probability for favorites and underdogs, breaking ties toward the higher mean. Keep roster generation and all choices blind to realized points. Treat these repeated matchups as diagnostics.

**Decision.** Keep the current ranges and win probabilities for both leagues. [Experiment and tests](https://github.com/devz0r/Streamers/tree/a87bde18d56521458a93f4d86dea3c67a5bc5528) are on disagreement-spread. The experiment scored 1,961 ESPN and 1,847 Yahoo player-weeks. There were at least two valid forecasts in 1,953 and 1,845 respectively. In both leagues, the extra coefficient was positive in all nine forward folds. Its effect after accounting for projection, position, existing spread and source availability was small.

* ESPN's combined correction improved CRPS in seven weeks and worsened it in two. Compared with the control, disagreement alone raised overall CRPS by 0.000035 and lost in three weeks. Matchup Brier improved by just 0.000020 against the control.
* Yahoo's combined correction improved CRPS in eight weeks. Compared with the control, disagreement lowered CRPS by 0.000029 but lost in four weeks. Both corrections increased matchup Brier relative to the incumbent. The standalone control also misses the rule in both formats.
* In the high-disagreement group, the nominal 70% interval covered 60.1% of ESPN and 59.4% of Yahoo outcomes. Scores fell below the 15th percentile 23.1% and 21.8% of the time. The candidate reduced those lower misses to 18.2% and 19.0% but still undercovered. Low-disagreement groups had 15.2% and 15.8% lower misses before adjustment. This breakdown is descriptive. The groups differ in forecast level, position mix and source coverage. Do not refit to the subgroup tables.

**Reading the tables.** Triples always give incumbent / control / candidate. CRPS equals mean absolute error of a draw minus half the expected distance between two draws. The central interval score charges the interval width plus the distance outside it divided by 0.15. Lower scores are better. Bias and residual SD describe actual minus projected points divided by the incumbent spread. Slope is the fitted fractional spread change per training standard deviation of disagreement. Low and high use the prior training sample's 25th and 75th percentiles, so the observed group sizes need not be equal. Better and worse count test weeks by CRPS. Deltas subtract the named reference.

**Matchup limits.** There are 768 hypothetical matchups per format, with repeated players and NFL games. Neither league's own managers or transactions were reconstructed. The Sunday forecasts are restricted to the same synchronized pregame batch, including Sunday afternoon, Sunday night and Monday games still available. Depth roles use projected point order among eligible players. The correlation matrix, outcome shapes and win probability calibration are the production functions. Default wins use the higher projected FLEX. FLEX wins use the higher simulated win probability for each arm. Favorite means the default lineup has incumbent win probability of at least 50%. Changed counts decisions differing from the incumbent FLEX policy. These small changes are sensitive to simulation noise.

**Sensitivity.** With 16,384 draws the combined correction added two net FLEX wins relative to the incumbent FLEX policy in each league. With 65,536 draws and a new draw seed it added zero in both. The larger run kept the same contests and marginal distributions. Matchup Brier still improved on ESPN and worsened on Yahoo. Neither result establishes an improvement in live lineup decisions. The sensitivity run was added after scoring and did not select any parameters.

#### ESPN player uncertainty

| Week | N | 2+ sources | Slope | CRPS | Interval score | 20+ Brier |
|---|---:|---:|---:|---:|---:|---:|
| 6 | 228 | 227 | +0.0014 | 3.436074 / 3.428324 / 3.428318 | 18.453070 / 18.278406 / 18.278533 | 0.090176 / 0.090184 / 0.090199 |
| 7 | 218 | 218 | +0.0107 | 3.388968 / 3.377271 / 3.376473 | 18.279466 / 18.157429 / 18.141996 | 0.103760 / 0.104224 / 0.104275 |
| 8 | 215 | 214 | +0.0153 | 3.776710 / 3.779681 / 3.779634 | 21.158026 / 21.143593 / 21.141271 | 0.093929 / 0.093527 / 0.093488 |
| 9 | 218 | 218 | +0.0160 | 3.463225 / 3.468168 / 3.468560 | 19.299526 / 19.334236 / 19.334115 | 0.076803 / 0.076525 / 0.076564 |
| 10 | 202 | 199 | +0.0216 | 3.881453 / 3.880100 / 3.879342 | 20.992343 / 21.086439 / 21.073023 | 0.082964 / 0.082669 / 0.082555 |
| 11 | 191 | 190 | +0.0246 | 3.195199 / 3.179454 / 3.181000 | 17.763113 / 17.556838 / 17.551800 | 0.083904 / 0.083706 / 0.083475 |
| 12 | 247 | 247 | +0.0231 | 3.528429 / 3.515343 / 3.518326 | 20.114252 / 19.978419 / 20.016117 | 0.076876 / 0.076376 / 0.076514 |
| 13 | 213 | 212 | +0.0130 | 3.515700 / 3.506763 / 3.505728 | 19.156653 / 19.086928 / 19.079728 | 0.101578 / 0.101731 / 0.101717 |
| 14 | 229 | 228 | +0.0115 | 3.647710 / 3.640482 / 3.638342 | 20.295742 / 20.172463 / 20.153920 | 0.101074 / 0.101237 / 0.101285 |
| All | 1961 | 1953 | — | 3.538615 / 3.532153 / 3.532188 | 19.519641 / 19.438566 / 19.436525 | 0.090093 / 0.089993 / 0.089988 |

| Arm | Coverage | Below floor | Above ceiling | Width |
|---|---:|---:|---:|---:|
| base | 66.75% | 18.56% | 14.69% | 12.7826 |
| control | 68.13% | 16.93% | 14.94% | 12.6492 |
| candidate | 68.18% | 16.88% | 14.94% | 12.6538 |

| Gap | N | Mean gap | Bias | Residual SD | CRPS | Coverage |
|---|---:|---:|---:|---:|---:|---:|
| high | 581 | 0.286 | -0.0601 | 1.0332 | 3.146558 / 3.128446 / 3.128471 | 0.600688 / 0.638554 / 0.650602 |
| low | 230 | 0.053 | +0.0367 | 0.9225 | 3.710116 / 3.705258 / 3.704311 | 0.686957 / 0.695652 / 0.678261 |
| middle | 1142 | 0.124 | -0.0274 | 1.0523 | 3.704306 / 3.703403 / 3.703641 | 0.697023 / 0.699650 / 0.697898 |
| missing | 8 | — | -0.9152 | 0.1875 | 3.428665 / 3.428665 / 3.428665 | 0.750000 / 0.750000 / 0.750000 |

| Gap | Below floor | Above ceiling |
|---|---:|---:|
| high | 23.06% / 19.28% / 18.24% | 16.87% / 16.87% / 16.70% |
| low | 15.22% / 13.91% / 15.65% | 16.09% / 16.52% / 16.52% |
| middle | 16.90% / 16.29% / 16.37% | 13.40% / 13.75% / 13.84% |
| missing | 25.00% / 25.00% / 25.00% | 0.00% / 0.00% / 0.00% |

| Week | N | Win Brier | Log loss | Default wins | FLEX wins |
|---|---:|---:|---:|---:|---:|
| 9 | 128 | 0.208097 / 0.206177 / 0.206117 | 0.605976 / 0.601497 / 0.601352 | 65 | 66 / 66 / 66 |
| 10 | 128 | 0.235582 / 0.235089 / 0.235131 | 0.663670 / 0.662593 / 0.662679 | 69 | 69 / 70 / 70 |
| 11 | 128 | 0.246866 / 0.247232 / 0.247145 | 0.687071 / 0.687898 / 0.687719 | 70 | 70 / 70 / 70 |
| 12 | 128 | 0.239875 / 0.240253 / 0.240258 | 0.671306 / 0.671990 / 0.671995 | 74 | 70 / 71 / 70 |
| 13 | 128 | 0.233357 / 0.233036 / 0.233021 | 0.659239 / 0.658586 / 0.658541 | 58 | 56 / 55 / 55 |
| 14 | 128 | 0.228770 / 0.228230 / 0.228225 | 0.649722 / 0.648555 / 0.648544 | 73 | 71 / 73 / 73 |
| All | 768 | 0.232091 / 0.231670 / 0.231650 | 0.656164 / 0.655186 / 0.655138 | 409 | 402 / 405 / 404 |

| Side | N | Default wins | FLEX wins | Changed | Net wins vs base |
|---|---:|---:|---:|---:|---:|
| Favorite | 401 | 252 | 248 / 250 / 249 | 9 | +1 |
| Underdog | 367 | 157 | 154 / 155 / 155 | 10 | +1 |
| All | 768 | 409 | 402 / 405 / 404 | 19 | +2 |

| Comparison | Δ CRPS | Better | Worse | Δ interval | Δ win Brier | Rule |
|---|---:|---:|---:|---:|---:|---:|
| control vs base | -0.006462 | 7 | 2 | -0.081075 | -0.000422 | defer |
| candidate vs base | -0.006427 | 7 | 2 | -0.083116 | -0.000442 | defer |
| candidate vs control | +0.000035 | 6 | 3 | -0.002041 | -0.000020 | defer |

**Sensitivity with 65,536 draws**

| Week | N | Win Brier | Log loss | Default wins | FLEX wins |
|---|---:|---:|---:|---:|---:|
| 9 | 128 | 0.208220 / 0.206217 / 0.206204 | 0.606257 / 0.601578 / 0.601542 | 65 | 65 / 65 / 65 |
| 10 | 128 | 0.235308 / 0.234928 / 0.234955 | 0.663104 / 0.662266 / 0.662323 | 69 | 69 / 69 / 69 |
| 11 | 128 | 0.246575 / 0.246793 / 0.246776 | 0.686453 / 0.686962 / 0.686926 | 70 | 70 / 70 / 70 |
| 12 | 128 | 0.239834 / 0.240219 / 0.240202 | 0.671278 / 0.671969 / 0.671929 | 74 | 73 / 73 / 71 |
| 13 | 128 | 0.233697 / 0.233362 / 0.233355 | 0.659920 / 0.659235 / 0.659201 | 58 | 57 / 58 / 58 |
| 14 | 128 | 0.228598 / 0.228007 / 0.228017 | 0.649436 / 0.648186 / 0.648207 | 73 | 73 / 74 / 74 |
| All | 768 | 0.232039 / 0.231588 / 0.231585 | 0.656075 / 0.655033 / 0.655021 | 409 | 407 / 409 / 407 |

| Side | N | Default wins | FLEX wins | Changed | Net wins vs base |
|---|---:|---:|---:|---:|---:|
| Favorite | 399 | 251 | 249 / 250 / 249 | 7 | +0 |
| Underdog | 369 | 158 | 158 / 159 / 158 | 6 | +0 |
| All | 768 | 409 | 407 / 409 / 407 | 13 | +0 |

| Comparison | Δ CRPS | Better | Worse | Δ interval | Δ win Brier | Rule |
|---|---:|---:|---:|---:|---:|---:|
| control vs base | -0.006462 | 7 | 2 | -0.081075 | -0.000451 | defer |
| candidate vs base | -0.006427 | 7 | 2 | -0.083116 | -0.000454 | defer |
| candidate vs control | +0.000035 | 6 | 3 | -0.002041 | -0.000003 | defer |


#### Yahoo player uncertainty

| Week | N | 2+ sources | Slope | CRPS | Interval score | 20+ Brier |
|---|---:|---:|---:|---:|---:|---:|
| 6 | 193 | 193 | +0.0106 | 3.414458 / 3.410714 / 3.411429 | 18.433911 / 18.359247 / 18.351602 | 0.078989 / 0.079239 / 0.079205 |
| 7 | 190 | 190 | +0.0030 | 3.369369 / 3.360970 / 3.360584 | 18.084830 / 17.970440 / 17.961247 | 0.091245 / 0.091354 / 0.091359 |
| 8 | 186 | 186 | +0.0129 | 3.539045 / 3.532960 / 3.533114 | 19.736985 / 19.647933 / 19.647333 | 0.077369 / 0.077255 / 0.077226 |
| 9 | 205 | 204 | +0.0154 | 3.620774 / 3.618281 / 3.617734 | 20.082377 / 19.980411 / 19.977169 | 0.080726 / 0.080612 / 0.080593 |
| 10 | 201 | 201 | +0.0264 | 4.078932 / 4.082600 / 4.080888 | 22.148369 / 22.220993 / 22.179762 | 0.090723 / 0.090645 / 0.090406 |
| 11 | 186 | 186 | +0.0365 | 3.354197 / 3.347681 / 3.350933 | 18.775166 / 18.695267 / 18.669526 | 0.086272 / 0.086128 / 0.085843 |
| 12 | 247 | 247 | +0.0309 | 3.609691 / 3.592550 / 3.596047 | 20.488885 / 20.335258 / 20.373630 | 0.084457 / 0.084488 / 0.084416 |
| 13 | 207 | 207 | +0.0224 | 3.691203 / 3.679237 / 3.676491 | 20.184113 / 20.004255 / 19.992511 | 0.105008 / 0.104935 / 0.104892 |
| 14 | 232 | 231 | +0.0248 | 3.793714 / 3.774671 / 3.772125 | 21.294552 / 20.984287 / 20.967099 | 0.104717 / 0.104797 / 0.104910 |
| All | 1847 | 1845 | — | 3.616270 / 3.607844 / 3.607815 | 19.981069 / 19.861398 / 19.853810 | 0.089169 / 0.089165 / 0.089102 |

| Arm | Coverage | Below floor | Above ceiling | Width |
|---|---:|---:|---:|---:|
| base | 66.16% | 18.73% | 15.11% | 12.8700 |
| control | 67.68% | 17.27% | 15.05% | 12.9139 |
| candidate | 68.00% | 16.89% | 15.11% | 12.9213 |

| Gap | N | Mean gap | Bias | Residual SD | CRPS | Coverage |
|---|---:|---:|---:|---:|---:|---:|
| high | 537 | 0.280 | +0.0154 | 1.1062 | 3.337900 / 3.319245 / 3.318667 | 0.594041 / 0.610801 / 0.625698 |
| low | 285 | 0.045 | -0.0049 | 0.9449 | 3.621668 / 3.613478 / 3.611849 | 0.712281 / 0.729825 / 0.719298 |
| middle | 1023 | 0.114 | -0.0486 | 1.0397 | 3.760694 / 3.757554 / 3.758259 | 0.683284 / 0.696970 / 0.697947 |
| missing | 2 | — | -0.4635 | 0.9952 | 3.716714 / 3.716714 / 3.716714 | 0.500000 / 0.500000 / 0.500000 |

| Gap | Below floor | Above ceiling |
|---|---:|---:|
| high | 21.79% / 20.48% / 18.99% | 18.81% / 18.44% / 18.44% |
| low | 15.79% / 14.04% / 14.74% | 12.98% / 12.98% / 13.33% |
| middle | 17.89% / 16.42% / 16.32% | 13.78% / 13.88% / 13.88% |
| missing | 50.00% / 50.00% / 50.00% | 0.00% / 0.00% / 0.00% |

| Week | N | Win Brier | Log loss | Default wins | FLEX wins |
|---|---:|---:|---:|---:|---:|
| 9 | 128 | 0.219976 / 0.219529 / 0.219520 | 0.634663 / 0.634234 / 0.634182 | 54 | 54 / 55 / 55 |
| 10 | 128 | 0.244507 / 0.244950 / 0.244960 | 0.683033 / 0.684102 / 0.684127 | 58 | 58 / 58 / 58 |
| 11 | 128 | 0.218659 / 0.218499 / 0.218522 | 0.627569 / 0.627224 / 0.627269 | 67 | 67 / 67 / 67 |
| 12 | 128 | 0.242125 / 0.242350 / 0.242513 | 0.678796 / 0.679401 / 0.679813 | 72 | 73 / 72 / 74 |
| 13 | 128 | 0.239850 / 0.240246 / 0.240240 | 0.671626 / 0.672525 / 0.672493 | 70 | 70 / 70 / 70 |
| 14 | 128 | 0.223999 / 0.223810 / 0.223755 | 0.640269 / 0.639892 / 0.639787 | 57 | 58 / 58 / 58 |
| All | 768 | 0.231519 / 0.231564 / 0.231585 | 0.655993 / 0.656230 / 0.656279 | 378 | 380 / 380 / 382 |

| Side | N | Default wins | FLEX wins | Changed | Net wins vs base |
|---|---:|---:|---:|---:|---:|
| Favorite | 419 | 252 | 253 / 254 / 255 | 7 | +2 |
| Underdog | 349 | 126 | 127 / 126 / 127 | 6 | +0 |
| All | 768 | 378 | 380 / 380 / 382 | 13 | +2 |

| Comparison | Δ CRPS | Better | Worse | Δ interval | Δ win Brier | Rule |
|---|---:|---:|---:|---:|---:|---:|
| control vs base | -0.008427 | 8 | 1 | -0.119671 | +0.000045 | defer |
| candidate vs base | -0.008456 | 8 | 1 | -0.127259 | +0.000066 | defer |
| candidate vs control | -0.000029 | 5 | 4 | -0.007588 | +0.000021 | defer |

**Sensitivity with 65,536 draws**

| Week | N | Win Brier | Log loss | Default wins | FLEX wins |
|---|---:|---:|---:|---:|---:|
| 9 | 128 | 0.221061 / 0.220769 / 0.220756 | 0.637028 / 0.636969 / 0.636918 | 54 | 55 / 55 / 55 |
| 10 | 128 | 0.243752 / 0.244196 / 0.244238 | 0.681392 / 0.682457 / 0.682541 | 58 | 58 / 58 / 58 |
| 11 | 128 | 0.218078 / 0.217995 / 0.218023 | 0.626400 / 0.626199 / 0.626249 | 67 | 67 / 67 / 67 |
| 12 | 128 | 0.242832 / 0.243089 / 0.243203 | 0.680311 / 0.681004 / 0.681305 | 72 | 72 / 72 / 72 |
| 13 | 128 | 0.240075 / 0.240383 / 0.240343 | 0.672175 / 0.672840 / 0.672759 | 70 | 70 / 70 / 70 |
| 14 | 128 | 0.224521 / 0.224315 / 0.224287 | 0.641267 / 0.640860 / 0.640788 | 57 | 57 / 57 / 57 |
| All | 768 | 0.231720 / 0.231791 / 0.231808 | 0.656429 / 0.656721 / 0.656760 | 378 | 379 / 379 / 379 |

| Side | N | Default wins | FLEX wins | Changed | Net wins vs base |
|---|---:|---:|---:|---:|---:|
| Favorite | 416 | 253 | 254 / 254 / 254 | 3 | +0 |
| Underdog | 352 | 125 | 125 / 125 / 125 | 6 | +0 |
| All | 768 | 378 | 379 / 379 / 379 | 9 | +0 |

| Comparison | Δ CRPS | Better | Worse | Δ interval | Δ win Brier | Rule |
|---|---:|---:|---:|---:|---:|---:|
| control vs base | -0.008427 | 8 | 1 | -0.119671 | +0.000071 | defer |
| candidate vs base | -0.008456 | 8 | 1 | -0.127259 | +0.000089 | defer |
| candidate vs control | -0.000029 | 5 | 4 | -0.007588 | +0.000017 | defer |

#### Reproducing the disagreement experiment

Use Python 3.11 with the experiment commit, full Git history through 3ba0fb85 and the public cache from “Projection weights by decision time”. Also supply nflverse player_stats and ff_opportunity parquet files for 2021–2026 in data/raw. The scripts are offline and read selected columns of the public projection log. They use no raw consensus files. Use untagged players projected for at least three points with weekly team coverage, and Yahoo QBs starting in Week 9. Weekly rosters without a stat row score zero on completed games with team snap and stat feeds. Retroactive stat corrections can affect the results. The pooled season shapes predate the test, and style inputs use only earlier games. Nine overlapping forward fits within one season and six matchup weeks leave limited evidence for a new spread effect.

```bash
export OPENBLAS_NUM_THREADS=1 STREAMER_CREDIT_FREE=1
for p in espn yahoo; do
    .venv/bin/python scripts/grade_disagreement.py "$p" "/workspace/spread-$p"
    .venv/bin/python scripts/score_disagreement.py "/workspace/spread-$p"
    .venv/bin/python scripts/grade_disagreement.py "$p" "/workspace/spread-large-$p" --draws 65536 --seed 9000
    .venv/bin/python scripts/score_disagreement.py "/workspace/spread-large-$p"
done
.venv/bin/python -m pytest -q -p no:warnings tests/test_decision_time.py tests/test_disagreement.py
```

### Asymmetric downside and upside risk

**Protocol fixed before grading.** The simulator already has different residual shapes by position and projection level. Compare that skewed distribution (base), one multiplier on both sides of its mean (shared) and separate multipliers below and above its mean (split). Hold each player's forecast, simulated mean, role, availability and opponents fixed across the comparison. Work separately by scoring profile. Use public weekly skill projections for untagged QBs, RBs, WRs and TEs projected for at least three points in scheduled Weeks 5–17. Count no score on a rostered player's completed team game as zero after checking team box-score coverage. Fit first on 2021, then forecast the entire next season before incorporating its results. Primary evaluation covers 2022–2025. With the final coefficients held fixed, check the 2026 archive used in the disagreement study separately. Those weeks motivated this test and cannot select a new model.

**Fits.** Refit the base residual quantiles on earlier seasons using the existing fit procedure and level cutoffs, including the position fallback below 300 games. Apply the stored pregame standard deviations from the public replay. Use 512 equally weighted midpoint quantiles and the production zero floor. Stretch deviations from the simulated mean, then translate the ordered scores together, clamping at zero until the original mean is restored. By position, choose the lowest training CRPS on a fixed grid of 0.8 through 1.2 by 0.1, once on the diagonal and once on the full grid. Prefer the closest to identity on ties. Shrink each chosen multiplier toward 1 with 300 player-weeks. Use the original distribution when there is no training support.

**Adoption.** Require lower pooled continuous ranked probability score (CRPS), improvement in multiple years and deterioration in at most one year against both base and shared. Also require no worse overall 70% interval score or win Brier score against either reference. Test shared against base by the same rule. Check the 15th and 85th percentile losses separately, plus coverage and Brier scores for at most five and at least twenty points. Use fixed pairs of simulated lineups and the same FLEX choices as the disagreement study, 128 contests each week and 16,384 common draws. Inspect the six archived Sunday batches again at 65,536 draws with a different seed. A historical pass needs corroboration on archived player and win scores. No tuning on test outcomes.

**Decision.** Keep production unchanged for both leagues. The [experiment and offline tests](https://github.com/devz0r/Streamers/tree/16d995ec02176d7705a8a736c663579e69fef588) are on asymmetric-risk. Historical split CRPS beat both references in all four years in both formats. Against base it fell by 0.012843 ESPN and 0.016429 Yahoo. The additional gain over shared was only 0.002462 and 0.002262. Coverage of the nominal 70% interval rose from 65.93% to 69.87% ESPN and 65.99% to 69.63% Yahoo. The interval score, which penalizes width as well as misses, was worse than shared in both. Split helped the lower quantile and hurt the upper quantile relative to base. It improved the probability of five or fewer points and worsened the probability of 20 or more.

**Why this did not carry over.** An exploratory breakdown after grading found 511 ESPN and 549 Yahoo historical quarterback projections with no stat line, about a quarter of the eligible quarterback rows. On those cases alone, split reduced summed CRPS by 159.0 and 201.7 respectively. Among quarterbacks with a stat line it increased summed CRPS by 40.4 and 42.0. On the 2026 archive there were just seven ESPN and one Yahoo quarterback observations with no stat line. The historical replay lacks contemporaneous depth charts, news, platform forecasts and prop coverage that help screen out backups in production. No stat line does not establish why someone had no score. Avoid selecting positions or changing thresholds on this breakdown.

Across 3,808 archived player-weeks, split increased CRPS against base by 0.004211 ESPN and 0.001837 Yahoo. Both lower and upper quantile losses worsened. The historical gain in coverage therefore provides little basis for changing a live player's range. Matchup Brier worsened historically for both shared and split. Relative to the base FLEX choice, split changed 133 of 6,656 ESPN lineups for two fewer wins, and 161 of 6,656 Yahoo lineups for four fewer wins. In the archive, it cost one win per league at 16,384 draws. With more draws it gained two on ESPN and lost one on Yahoo. These are repeated simulated comparisons with overlapping players.

**Reading the tables.** Triples show base / shared / split. The fit table instead gives earlier player-week count followed by shared multiplier / split lower multiplier / split upper multiplier. The 15th and 85th losses are pinball losses. Interval score is width plus the distance outside the range divided by 0.15. Lower is better for all losses and scores. Coverage is the share inside the range, including boundaries. No stat counts observations without a player stat line. Split Δ total sums paired CRPS differences from base. The favorite is the default side with at least 50% base win probability. Default wins use the higher forecast. FLEX wins choose by simulated win probability. Changed and net wins compare split to the base FLEX choices. Ties earn half a win. The historical rule table counts years by CRPS. The 2026 weeks are shown separately.

**Limits.** Public season projections use pre-week player history and weekly rosters with closing lines. They differ from the archived published forecasts. The distribution shapes for 2021–2025 use only prior seasons starting in 2019. Earlier model development used some evaluation seasons, including for the shared player-style and game correlation settings. The new multipliers are season-forward conditional on that common pipeline. The 2026 baseline is the reconstruction in “Forecast disagreement and weekly uncertainty”, including neutral team environment because the exact live inputs were unavailable. Only complete team games enter grading. The public replay uses full-week player pools. The archive matchup test instead uses common Sunday snapshots before 12:45 p.m. ET. Both use skill slots only, with the FLEX alternatives and fixed opponents described in that earlier entry. These controlled FLEX choices omit the production optimizer's minimum edge and confirmation checks.

#### ESPN asymmetric risk

| Period | Player-weeks | No stat | CRPS | Interval score | 70% coverage |
|---|---:|---:|---:|---:|---:|
| 2022 | 2805 | 226 | 3.648437 / 3.643340 / 3.641647 | 20.203616 / 20.206911 / 20.212969 | 0.649198 / 0.676292 / 0.683066 |
| 2023 | 2808 | 229 | 3.597233 / 3.590276 / 3.583984 | 19.643857 / 19.684989 / 19.652441 | 0.670228 / 0.700142 / 0.707265 |
| 2024 | 2822 | 227 | 3.759528 / 3.746807 / 3.745103 | 20.534986 / 20.540630 / 20.555561 | 0.663359 / 0.682140 / 0.705528 |
| 2025 | 2886 | 246 | 3.694186 / 3.677626 / 3.677403 | 20.199559 / 20.158956 / 20.171142 | 0.654539 / 0.672211 / 0.698891 |
| 2022–25 | 11321 | 928 | 3.675091 / 3.664710 / 3.662248 | 20.146343 / 20.148418 / 20.148674 | 0.659306 / 0.682625 / 0.698702 |
| W6 | 228 | 7 | 3.436074 / 3.448299 / 3.444528 | 18.453070 / 18.650329 / 18.616942 | 0.666667 / 0.675439 / 0.728070 |
| W7 | 218 | 6 | 3.388968 / 3.401518 / 3.393433 | 18.279466 / 18.440171 / 18.434293 | 0.669725 / 0.683486 / 0.720183 |
| W8 | 215 | 12 | 3.776710 / 3.770545 / 3.767267 | 21.158026 / 21.117869 / 21.130433 | 0.655814 / 0.660465 / 0.693023 |
| W9 | 218 | 6 | 3.463225 / 3.465719 / 3.481935 | 19.299526 / 19.420211 / 19.517115 | 0.724771 / 0.724771 / 0.761468 |
| W10 | 202 | 10 | 3.881453 / 3.880399 / 3.875898 | 20.992343 / 21.039012 / 20.931408 | 0.599010 / 0.613861 / 0.653465 |
| W11 | 191 | 6 | 3.195199 / 3.209330 / 3.213303 | 17.763113 / 17.981044 / 18.006787 | 0.712042 / 0.712042 / 0.738220 |
| W12 | 247 | 11 | 3.528429 / 3.535354 / 3.531506 | 20.114252 / 20.175343 / 20.155853 | 0.672065 / 0.676113 / 0.720648 |
| W13 | 213 | 4 | 3.515700 / 3.519826 / 3.523820 | 19.156653 / 19.227437 / 19.183045 | 0.657277 / 0.690141 / 0.723005 |
| W14 | 229 | 7 | 3.647710 / 3.640379 / 3.641084 | 20.295742 / 20.156171 / 20.217026 | 0.650655 / 0.659389 / 0.681223 |
| 2026 | 1961 | 69 | 3.538615 / 3.542765 / 3.542826 | 19.519641 / 19.594573 / 19.593440 | 0.667517 / 0.677206 / 0.713412 |

| Period | 15th loss | 85th loss | ≤5 Brier | ≥20 Brier |
|---|---:|---:|---:|---:|
| 2022 | 1.217158 / 1.210946 / 1.211211 | 1.813385 / 1.820090 / 1.820734 | 0.175910 / 0.175365 / 0.175098 | 0.089448 / 0.089838 / 0.089813 |
| 2023 | 1.203226 / 1.198689 / 1.198205 | 1.743352 / 1.754059 / 1.749661 | 0.173369 / 0.172583 / 0.172114 | 0.092823 / 0.093033 / 0.093025 |
| 2024 | 1.242288 / 1.237987 / 1.242758 | 1.837960 / 1.843107 / 1.840576 | 0.174245 / 0.172824 / 0.172693 | 0.099313 / 0.099515 / 0.099499 |
| 2025 | 1.224746 / 1.211330 / 1.213064 | 1.805188 / 1.812513 / 1.812607 | 0.182610 / 0.180898 / 0.180748 | 0.093177 / 0.093285 / 0.093316 |
| 2022–25 | 1.221901 / 1.214745 / 1.216321 | 1.800051 / 1.807518 / 1.805980 | 0.176573 / 0.175452 / 0.175199 | 0.093695 / 0.093921 / 0.093917 |
| W6 | 1.110847 / 1.128336 / 1.121988 | 1.657113 / 1.669214 / 1.670553 | 0.163181 / 0.163711 / 0.163793 | 0.090176 / 0.090433 / 0.090514 |
| W7 | 1.179629 / 1.194154 / 1.191463 | 1.562291 / 1.571872 / 1.573681 | 0.160218 / 0.160964 / 0.159767 | 0.103760 / 0.103734 / 0.103922 |
| W8 | 1.354128 / 1.346186 / 1.344043 | 1.819576 / 1.821494 / 1.825522 | 0.184659 / 0.183904 / 0.183951 | 0.093929 / 0.094467 / 0.094512 |
| W9 | 1.122393 / 1.130008 / 1.145448 | 1.772536 / 1.783024 / 1.782119 | 0.162099 / 0.162369 / 0.161614 | 0.076803 / 0.077333 / 0.077287 |
| W10 | 1.318886 / 1.324528 / 1.313021 | 1.829966 / 1.831324 / 1.826691 | 0.173458 / 0.173626 / 0.174210 | 0.082964 / 0.083392 / 0.082724 |
| W11 | 1.075662 / 1.096029 / 1.096453 | 1.588805 / 1.601127 / 1.604565 | 0.173961 / 0.174208 / 0.174232 | 0.083904 / 0.083687 / 0.083773 |
| W12 | 1.240181 / 1.232609 / 1.226650 | 1.776956 / 1.793692 / 1.796728 | 0.168359 / 0.168143 / 0.169430 | 0.076876 / 0.077293 / 0.076986 |
| W13 | 1.234550 / 1.235636 / 1.229714 | 1.638948 / 1.648480 / 1.647743 | 0.178491 / 0.178719 / 0.178581 | 0.101578 / 0.101099 / 0.100955 |
| W14 | 1.263310 / 1.264374 / 1.277297 | 1.781052 / 1.759052 / 1.755257 | 0.157924 / 0.158040 / 0.158602 | 0.101074 / 0.100628 / 0.100650 |
| 2026 | 1.211984 / 1.217461 / 1.216876 | 1.715963 / 1.721725 / 1.722140 | 0.168896 / 0.169040 / 0.169113 | 0.090093 / 0.090209 / 0.090127 |

| Period | Position | N | CRPS | Below floor | Above ceiling |
|---|---:|---:|---:|---:|---:|
| 2022–25 | QB | 2095 | 4.234921 / 4.175878 / 4.178324 | 0.190453 / 0.118377 / 0.124105 | 0.113604 / 0.095465 / 0.096897 |
| 2022–25 | RB | 2776 | 3.658789 / 3.661013 / 3.656760 | 0.174712 / 0.154179 / 0.144092 | 0.166066 / 0.159582 / 0.162824 |
| 2022–25 | TE | 2022 | 3.162511 / 3.162511 / 3.153362 | 0.189911 / 0.189911 / 0.176063 | 0.199802 / 0.199802 / 0.197824 |
| 2022–25 | WR | 4428 | 3.654505 / 3.654505 / 3.653898 | 0.178410 / 0.178410 / 0.149955 | 0.157182 / 0.157182 / 0.152665 |
| 2026 | QB | 265 | 4.324426 / 4.355136 / 4.355136 | 0.147170 / 0.105660 / 0.105660 | 0.132075 / 0.101887 / 0.101887 |
| 2026 | RB | 498 | 3.596379 / 3.596379 / 3.599774 | 0.154618 / 0.154618 / 0.124498 | 0.142570 / 0.142570 / 0.140562 |
| 2026 | TE | 382 | 2.912929 / 2.912929 / 2.918186 | 0.219895 / 0.219895 / 0.178010 | 0.143979 / 0.143979 / 0.143979 |
| 2026 | WR | 816 | 3.541072 / 3.541072 / 3.536686 | 0.200980 / 0.200980 / 0.159314 | 0.155637 / 0.155637 / 0.149510 |

| Period | Position | No stat | N | CRPS | Split Δ total |
|---|---:|---:|---:|---:|---:|
| 2022–25 | RB/WR/TE | no | 8809 | 3.599673 / 3.601383 / 3.598226 | -12.749 |
| 2022–25 | RB/WR/TE | yes | 417 | 2.455684 / 2.434384 / 2.421939 | -14.072 |
| 2022–25 | QB | no | 1584 | 4.199245 / 4.229959 / 4.224781 | +40.449 |
| 2022–25 | QB | yes | 511 | 4.345510 / 4.008239 / 4.034313 | -159.022 |
| 2026 | RB/WR/TE | no | 1634 | 3.442509 / 3.442509 / 3.444346 | +3.001 |
| 2026 | RB/WR/TE | yes | 62 | 2.712752 / 2.712752 / 2.666267 | -2.882 |
| 2026 | QB | no | 258 | 4.342473 / 4.383630 / 4.383630 | +10.618 |
| 2026 | QB | yes | 7 | 3.659260 / 3.304942 / 3.304942 | -2.480 |

| Season | QB | RB | TE | WR |
|---|---:|---:|---:|---:|
| 2022 | 523 · 1.127 / 1.127 / 1.127 | 708 · 1.070 / 1.140 / 0.930 | 538 · 1.000 / 1.128 / 0.936 | 1194 · 1.000 / 1.080 / 1.000 |
| 2023 | 1000 · 1.154 / 1.077 / 1.154 | 1433 · 1.083 / 1.165 / 0.917 | 1038 · 1.000 / 1.155 / 0.922 | 2297 · 1.000 / 1.088 / 1.000 |
| 2024 | 1527 · 1.167 / 1.084 / 1.167 | 2116 · 1.000 / 1.175 / 0.912 | 1509 · 1.000 / 1.167 / 0.917 | 3424 · 1.000 / 1.092 / 1.000 |
| 2025 | 2073 · 1.175 / 1.175 / 1.175 | 2786 · 1.000 / 1.181 / 0.910 | 2001 · 1.000 / 1.174 / 0.913 | 4538 · 1.000 / 1.094 / 1.000 |
| 2026 | 2618 · 1.179 / 1.179 / 1.179 | 3484 · 1.000 / 1.184 / 0.908 | 2560 · 1.000 / 1.179 / 0.910 | 5622 · 1.000 / 1.095 / 1.000 |

| Period | N | Win Brier | Log loss | Default wins | FLEX wins | Changed |
|---|---:|---:|---:|---:|---:|---:|
| 2022 | 1664 | 0.240497 / 0.240559 / 0.240551 | 0.673931 / 0.674048 / 0.674028 | 836 | 833 / 831 / 832 | 29 |
| 2023 | 1664 | 0.242082 / 0.242133 / 0.242150 | 0.677034 / 0.677150 / 0.677181 | 824 | 827 / 825 / 826 | 22 |
| 2024 | 1664 | 0.242457 / 0.242503 / 0.242546 | 0.678181 / 0.678277 / 0.678367 | 846.5 | 849.5 / 849.5 / 850.5 | 42 |
| 2025 | 1664 | 0.235439 / 0.235583 / 0.235703 | 0.663448 / 0.663757 / 0.664012 | 830 | 834 / 831 / 833 | 40 |
| 2022–25 | 6656 | 0.240119 / 0.240195 / 0.240238 | 0.673148 / 0.673308 / 0.673397 | 3336.5 | 3343.5 / 3336.5 / 3341.5 | 133 |
| W9 | 128 | 0.208097 / 0.208647 / 0.209096 | 0.605976 / 0.607281 / 0.608286 | 65 | 66 / 66 / 66 | 4 |
| W10 | 128 | 0.235582 / 0.235595 / 0.235727 | 0.663670 / 0.663685 / 0.663958 | 69 | 69 / 70 / 68 | 4 |
| W11 | 128 | 0.246866 / 0.246718 / 0.246502 | 0.687071 / 0.686738 / 0.686260 | 70 | 70 / 70 / 70 | 5 |
| W12 | 128 | 0.239875 / 0.239854 / 0.239794 | 0.671306 / 0.671332 / 0.671263 | 74 | 70 / 70 / 70 | 5 |
| W13 | 128 | 0.233357 / 0.233290 / 0.233365 | 0.659239 / 0.659103 / 0.659209 | 58 | 56 / 55 / 55 | 6 |
| W14 | 128 | 0.228770 / 0.229031 / 0.229157 | 0.649722 / 0.650275 / 0.650564 | 73 | 71 / 71 / 72 | 1 |
| 2026 | 768 | 0.232091 / 0.232189 / 0.232274 | 0.656164 / 0.656402 / 0.656590 | 409 | 402 / 402 / 401 | 25 |

**Archived matchup sensitivity, 65,536 draws**

| Period | N | Win Brier | Log loss | Default wins | FLEX wins | Changed |
|---|---:|---:|---:|---:|---:|---:|
| W9 | 128 | 0.208220 / 0.208856 / 0.209407 | 0.606257 / 0.607720 / 0.608948 | 65 | 65 / 65 / 66 | 2 |
| W10 | 128 | 0.235308 / 0.235372 / 0.235506 | 0.663104 / 0.663247 / 0.663541 | 69 | 69 / 69 / 69 | 0 |
| W11 | 128 | 0.246575 / 0.246442 / 0.246281 | 0.686453 / 0.686149 / 0.685801 | 70 | 70 / 70 / 70 | 0 |
| W12 | 128 | 0.239834 / 0.239765 / 0.239760 | 0.671278 / 0.671197 / 0.671241 | 74 | 73 / 73 / 73 | 0 |
| W13 | 128 | 0.233697 / 0.233711 / 0.233755 | 0.659920 / 0.659939 / 0.659998 | 58 | 57 / 58 / 58 | 3 |
| W14 | 128 | 0.228598 / 0.228840 / 0.228974 | 0.649436 / 0.649959 / 0.650258 | 73 | 73 / 73 / 73 | 1 |
| 2026 | 768 | 0.232039 / 0.232164 / 0.232280 | 0.656075 / 0.656368 / 0.656631 | 409 | 407 / 408 / 409 | 6 |

| Period | Side | N | FLEX wins | Changed | Net wins |
|---|---:|---:|---:|---:|---:|
| 2022–25 | Favorite | 3527 | 2059.5 / 2054.5 / 2057.5 | 72 | -2 |
| 2022–25 | Underdog | 3129 | 1284 / 1282 / 1284 | 61 | +0 |
| 2026 | Favorite | 401 | 248 / 248 / 247 | 14 | -1 |
| 2026 | Underdog | 367 | 154 / 154 / 154 | 11 | +0 |

| 2022–25 | Δ CRPS | Better | Worse | Δ interval | Δ win Brier | Rule |
|---|---:|---:|---:|---:|---:|---:|
| shared vs base | -0.010381 | 4 | 0 | +0.002075 | +0.000076 | defer |
| split vs base | -0.012843 | 4 | 0 | +0.002331 | +0.000119 | defer |
| split vs shared | -0.002462 | 4 | 0 | +0.000256 | +0.000043 | defer |


#### Yahoo asymmetric risk

| Period | Player-weeks | No stat | CRPS | Interval score | 70% coverage |
|---|---:|---:|---:|---:|---:|
| 2022 | 2815 | 235 | 3.790175 / 3.783493 / 3.781634 | 20.956526 / 20.983903 / 20.978707 | 0.653996 / 0.677442 / 0.682060 |
| 2023 | 2818 | 238 | 3.762122 / 3.751468 / 3.745371 | 20.528783 / 20.537334 / 20.515928 | 0.671043 / 0.698013 / 0.702981 |
| 2024 | 2833 | 236 | 3.938920 / 3.921107 / 3.920142 | 21.504590 / 21.463719 / 21.490588 | 0.660431 / 0.680551 / 0.700318 |
| 2025 | 2899 | 258 | 3.863025 / 3.841739 / 3.841545 | 21.121370 / 21.066905 / 21.078732 | 0.654364 / 0.671611 / 0.699897 |
| 2022–25 | 11365 | 967 | 3.838880 / 3.824713 / 3.822451 | 21.029132 / 21.013952 / 21.017072 | 0.659921 / 0.681830 / 0.696348 |
| W6 | 193 | 5 | 3.414458 / 3.414458 / 3.411135 | 18.433911 / 18.433911 / 18.410937 | 0.683938 / 0.683938 / 0.694301 |
| W7 | 190 | 7 | 3.369369 / 3.369369 / 3.356979 | 18.084830 / 18.084830 / 18.107935 | 0.668421 / 0.668421 / 0.700000 |
| W8 | 186 | 9 | 3.539045 / 3.539045 / 3.536371 | 19.736985 / 19.736985 / 19.773772 | 0.655914 / 0.655914 / 0.709677 |
| W9 | 205 | 10 | 3.620774 / 3.619159 / 3.631750 | 20.082377 / 20.217500 / 20.256364 | 0.702439 / 0.712195 / 0.741463 |
| W10 | 201 | 9 | 4.078932 / 4.079517 / 4.074946 | 22.148369 / 22.221092 / 22.072361 | 0.592040 / 0.597015 / 0.631841 |
| W11 | 186 | 5 | 3.354197 / 3.369046 / 3.373572 | 18.775166 / 19.066398 / 19.073728 | 0.698925 / 0.709677 / 0.758065 |
| W12 | 247 | 11 | 3.609691 / 3.620620 / 3.616163 | 20.488885 / 20.622534 / 20.560097 | 0.668016 / 0.672065 / 0.688259 |
| W13 | 207 | 4 | 3.691203 / 3.696698 / 3.698985 | 20.184113 / 20.264444 / 20.203698 | 0.661836 / 0.676329 / 0.700483 |
| W14 | 232 | 7 | 3.793714 / 3.785318 / 3.787782 | 21.294552 / 21.161111 / 21.218491 | 0.629310 / 0.650862 / 0.676724 |
| 2026 | 1847 | 67 | 3.616270 / 3.618673 / 3.618108 | 19.981069 / 20.043423 / 20.028019 | 0.661613 / 0.669193 / 0.698971 |

| Period | 15th loss | 85th loss | ≤5 Brier | ≥20 Brier |
|---|---:|---:|---:|---:|
| 2022 | 1.264895 / 1.259847 / 1.260247 | 1.878584 / 1.887739 / 1.886559 | 0.177270 / 0.176213 / 0.176103 | 0.095735 / 0.096076 / 0.095963 |
| 2023 | 1.248395 / 1.238151 / 1.239511 | 1.830923 / 1.842449 / 1.837878 | 0.172970 / 0.171470 / 0.171154 | 0.098539 / 0.099010 / 0.098940 |
| 2024 | 1.297015 / 1.283791 / 1.290428 | 1.928673 / 1.935767 / 1.933160 | 0.174368 / 0.172292 / 0.172307 | 0.104668 / 0.105027 / 0.105005 |
| 2025 | 1.274639 / 1.253537 / 1.255217 | 1.893566 / 1.906499 / 1.906592 | 0.181137 / 0.179263 / 0.179101 | 0.098736 / 0.098916 / 0.098926 |
| 2022–25 | 1.271296 / 1.258826 / 1.261346 | 1.883074 / 1.893267 / 1.891215 | 0.176467 / 0.174838 / 0.174694 | 0.099422 / 0.099759 / 0.099711 |
| W6 | 1.123057 / 1.123057 / 1.117739 | 1.642029 / 1.642029 / 1.643901 | 0.179269 / 0.179269 / 0.179480 | 0.078989 / 0.078989 / 0.079168 |
| W7 | 1.137104 / 1.137104 / 1.138410 | 1.575621 / 1.575621 / 1.577780 | 0.181655 / 0.181655 / 0.180091 | 0.091245 / 0.091245 / 0.091449 |
| W8 | 1.213806 / 1.213806 / 1.215729 | 1.746742 / 1.746742 / 1.750337 | 0.185516 / 0.185516 / 0.185964 | 0.077369 / 0.077369 / 0.077331 |
| W9 | 1.168282 / 1.176672 / 1.182864 | 1.844075 / 1.855953 / 1.855591 | 0.170912 / 0.170708 / 0.169465 | 0.080726 / 0.080957 / 0.080979 |
| W10 | 1.405421 / 1.414117 / 1.398337 | 1.916834 / 1.919046 / 1.912517 | 0.174091 / 0.174743 / 0.175228 | 0.090723 / 0.090732 / 0.090085 |
| W11 | 1.118404 / 1.147687 / 1.145962 | 1.697871 / 1.712272 / 1.715097 | 0.177435 / 0.178028 / 0.177775 | 0.086272 / 0.086154 / 0.086249 |
| W12 | 1.267579 / 1.262036 / 1.250308 | 1.805754 / 1.831344 / 1.833707 | 0.165981 / 0.165950 / 0.167287 | 0.084457 / 0.084187 / 0.083858 |
| W13 | 1.344456 / 1.349560 / 1.338915 | 1.683161 / 1.690107 / 1.691640 | 0.172443 / 0.172851 / 0.172648 | 0.105008 / 0.104548 / 0.104313 |
| W14 | 1.294223 / 1.304365 / 1.317589 | 1.899960 / 1.869801 / 1.865185 | 0.151445 / 0.151822 / 0.152456 | 0.104717 / 0.104302 / 0.104450 |
| 2026 | 1.234560 / 1.240491 / 1.237959 | 1.762600 / 1.766022 / 1.766243 | 0.172431 / 0.172628 / 0.172659 | 0.089169 / 0.089044 / 0.088969 |

| Period | Position | N | CRPS | Below floor | Above ceiling |
|---|---:|---:|---:|---:|---:|
| 2022–25 | QB | 2136 | 5.087940 / 5.009754 / 5.013207 | 0.191479 / 0.125468 / 0.139045 | 0.109082 / 0.093633 / 0.095506 |
| 2022–25 | RB | 2776 | 3.661966 / 3.664127 / 3.659835 | 0.175432 / 0.154899 / 0.144092 | 0.166427 / 0.159942 / 0.163905 |
| 2022–25 | TE | 2022 | 3.167271 / 3.167271 / 3.158048 | 0.190406 / 0.190406 / 0.176063 | 0.199308 / 0.199308 / 0.196835 |
| 2022–25 | WR | 4431 | 3.654073 / 3.654073 / 3.653503 | 0.177612 / 0.177612 / 0.149853 | 0.157752 / 0.157752 / 0.152787 |
| 2026 | QB | 170 | 5.535480 / 5.561583 / 5.561583 | 0.152941 / 0.094118 / 0.094118 | 0.141176 / 0.117647 / 0.117647 |
| 2026 | RB | 492 | 3.629769 / 3.629769 / 3.630274 | 0.154472 / 0.154472 / 0.130081 | 0.148374 / 0.148374 / 0.146341 |
| 2026 | TE | 378 | 2.914371 / 2.914371 / 2.921210 | 0.211640 / 0.211640 / 0.169312 | 0.140212 / 0.140212 / 0.140212 |
| 2026 | WR | 807 | 3.532517 / 3.532517 / 3.527712 | 0.203222 / 0.203222 / 0.175960 | 0.159851 / 0.159851 / 0.154895 |

| Period | Position | No stat | N | CRPS | Split Δ total |
|---|---:|---:|---:|---:|---:|
| 2022–25 | RB/WR/TE | no | 8811 | 3.601845 / 3.603534 / 3.600370 | -12.995 |
| 2022–25 | RB/WR/TE | yes | 418 | 2.452583 / 2.431327 / 2.418869 | -14.092 |
| 2022–25 | QB | no | 1587 | 5.112435 / 5.149119 / 5.138919 | +42.030 |
| 2022–25 | QB | yes | 549 | 5.017133 / 4.606892 / 4.649811 | -201.660 |
| 2026 | RB/WR/TE | no | 1611 | 3.451557 / 3.451557 / 3.452653 | +1.767 |
| 2026 | RB/WR/TE | yes | 66 | 2.693361 / 2.693361 / 2.650777 | -2.811 |
| 2026 | QB | no | 169 | 5.532146 / 5.561635 / 5.561635 | +4.984 |
| 2026 | QB | yes | 1 | 6.099020 / 5.552843 / 5.552843 | -0.546 |

| Season | QB | RB | TE | WR |
|---|---:|---:|---:|---:|
| 2022 | 532 · 1.128 / 1.064 / 1.128 | 708 · 1.070 / 1.140 / 0.930 | 538 · 1.000 / 1.128 / 0.936 | 1194 · 1.000 / 1.080 / 1.000 |
| 2023 | 1018 · 1.154 / 1.077 / 1.154 | 1433 · 1.083 / 1.165 / 0.917 | 1038 · 1.000 / 1.155 / 0.922 | 2298 · 1.000 / 1.088 / 1.000 |
| 2024 | 1554 · 1.168 / 1.084 / 1.168 | 2116 · 1.000 / 1.175 / 0.912 | 1509 · 1.000 / 1.167 / 0.917 | 3426 · 1.000 / 1.092 / 1.000 |
| 2025 | 2111 · 1.175 / 1.175 / 1.175 | 2786 · 1.000 / 1.181 / 0.910 | 2001 · 1.000 / 1.174 / 0.913 | 4540 · 1.000 / 1.094 / 1.000 |
| 2026 | 2668 · 1.180 / 1.180 / 1.180 | 3484 · 1.000 / 1.184 / 0.908 | 2560 · 1.000 / 1.179 / 0.910 | 5625 · 1.000 / 1.095 / 1.000 |

| Period | N | Win Brier | Log loss | Default wins | FLEX wins | Changed |
|---|---:|---:|---:|---:|---:|---:|
| 2022 | 1664 | 0.229815 / 0.230128 / 0.230056 | 0.651916 / 0.652602 / 0.652446 | 848.5 | 847.5 / 847.5 / 847.5 | 33 |
| 2023 | 1664 | 0.242236 / 0.242059 / 0.242131 | 0.677404 / 0.677015 / 0.677167 | 842 | 843 / 845 / 844 | 44 |
| 2024 | 1664 | 0.238795 / 0.238812 / 0.238828 | 0.670058 / 0.670110 / 0.670152 | 839 | 841 / 838 / 838 | 39 |
| 2025 | 1664 | 0.228712 / 0.228945 / 0.229077 | 0.649804 / 0.650309 / 0.650597 | 828.5 | 830.5 / 831.5 / 828.5 | 45 |
| 2022–25 | 6656 | 0.234890 / 0.234986 / 0.235023 | 0.662296 / 0.662509 / 0.662590 | 3358 | 3362 / 3362 / 3358 | 161 |
| W9 | 128 | 0.219976 / 0.220281 / 0.220400 | 0.634663 / 0.634947 / 0.635049 | 54 | 54 / 54 / 54 | 3 |
| W10 | 128 | 0.244507 / 0.244080 / 0.244051 | 0.683033 / 0.682005 / 0.681871 | 58 | 58 / 58 / 58 | 4 |
| W11 | 128 | 0.218659 / 0.218981 / 0.219179 | 0.627569 / 0.628372 / 0.628821 | 67 | 67 / 67 / 67 | 2 |
| W12 | 128 | 0.242125 / 0.241761 / 0.241490 | 0.678796 / 0.677695 / 0.677054 | 72 | 73 / 71 / 72 | 2 |
| W13 | 128 | 0.239850 / 0.239606 / 0.239516 | 0.671626 / 0.671055 / 0.670836 | 70 | 70 / 70 / 70 | 4 |
| W14 | 128 | 0.223999 / 0.224316 / 0.224490 | 0.640269 / 0.640887 / 0.641249 | 57 | 58 / 58 / 58 | 5 |
| 2026 | 768 | 0.231519 / 0.231504 / 0.231521 | 0.655993 / 0.655827 / 0.655813 | 378 | 380 / 378 / 379 | 20 |

**Archived matchup sensitivity, 65,536 draws**

| Period | N | Win Brier | Log loss | Default wins | FLEX wins | Changed |
|---|---:|---:|---:|---:|---:|---:|
| W9 | 128 | 0.221061 / 0.221442 / 0.221526 | 0.637028 / 0.637498 / 0.637580 | 54 | 55 / 54 / 54 | 2 |
| W10 | 128 | 0.243752 / 0.243419 / 0.243317 | 0.681392 / 0.680552 / 0.680285 | 58 | 58 / 58 / 58 | 1 |
| W11 | 128 | 0.218078 / 0.218498 / 0.218649 | 0.626400 / 0.627375 / 0.627747 | 67 | 67 / 67 / 67 | 3 |
| W12 | 128 | 0.242832 / 0.242374 / 0.242169 | 0.680311 / 0.679055 / 0.678518 | 72 | 72 / 72 / 72 | 1 |
| W13 | 128 | 0.240075 / 0.239814 / 0.239602 | 0.672175 / 0.671572 / 0.671119 | 70 | 70 / 70 / 70 | 4 |
| W14 | 128 | 0.224521 / 0.224825 / 0.225058 | 0.641267 / 0.641890 / 0.642371 | 57 | 57 / 57 / 57 | 1 |
| 2026 | 768 | 0.231720 / 0.231729 / 0.231720 | 0.656429 / 0.656324 / 0.656270 | 378 | 379 / 378 / 378 | 12 |

| Period | Side | N | FLEX wins | Changed | Net wins |
|---|---:|---:|---:|---:|---:|
| 2022–25 | Favorite | 3552 | 2151 / 2149 / 2150 | 88 | -1 |
| 2022–25 | Underdog | 3104 | 1211 / 1213 / 1208 | 73 | -3 |
| 2026 | Favorite | 419 | 253 / 252 / 252 | 7 | -1 |
| 2026 | Underdog | 349 | 127 / 126 / 127 | 13 | +0 |

| 2022–25 | Δ CRPS | Better | Worse | Δ interval | Δ win Brier | Rule |
|---|---:|---:|---:|---:|---:|---:|
| shared vs base | -0.014167 | 4 | 0 | -0.015180 | +0.000096 | defer |
| split vs base | -0.016429 | 4 | 0 | -0.012060 | +0.000133 | defer |
| split vs shared | -0.002262 | 4 | 0 | +0.003120 | +0.000037 | defer |

#### Reproducing the asymmetric risk replay

Use Python 3.11 and full history on the experiment commit. Supply the public inputs from the prior disagreement replay, 2019–2020 player stats and opportunity files, plus weekly NFL rosters, injury reports and snap counts for 2021–2025 and the schedules covering those years. Use trusted local caches. The commands build the weekly caches when absent. The original 2022–25 caches were /workspace/replacement-weekly.pkl for ESPN and /workspace/wire-yahoo-weekly.pkl for Yahoo. The 2021 seed uses 2019–21 history and the same public replay procedure. Each run also computes the archived sensitivity results.

```bash
export OPENBLAS_NUM_THREADS=1 STREAMER_CREDIT_FREE=1
for p in espn yahoo; do
    .venv/bin/python scripts/grade_tails.py "$p" "/workspace/tails-$p" "/workspace/tails-weekly-$p.pkl" "/workspace/seed-$p.pkl"
    .venv/bin/python scripts/score_tails.py "/workspace/tails-$p"
done
.venv/bin/python -m pytest -q -p no:warnings tests/test_tails.py tests/test_decision_time.py tests/test_disagreement.py
```

## Quarterback starting probability (17 December 2026)

**Keep weekly prices unchanged.** The experiment improves the public replay's ability to distinguish quarterback roles. It misses the archived weekly point forecasts in both leagues. Keep the existing 35% backup rule and leave receiver prices, season simulations and transaction decisions alone. The replay model estimates each quarterback separately. Its start probabilities need not sum to one across a team, so they cannot yet drive shared team scenarios.

**Population and evidence.** Reuse the asymmetric-risk replay caches. For each profile take untagged quarterbacks projected for at least three points in scheduled regular-season games in weeks 5–17. The historical forecast comes from ros_backtest with closing implied totals and earlier game history. It requires a previous statistical record. Weekly rosters and injury designations lack precise as-of timestamps. Seed on 2021, then fit anew on earlier seasons for each of 2022–25. Count each player-week once within its league. The leagues share games.

Use the completed nflverse schedule's team QB ID as the starting label and require positive offensive snaps for that player when graded. Other positive offensive snaps include both relief and package work. A missing box score alone cannot decide playing time. Match weekly rosters by team, week and GSIS ID and snaps by PFR ID. Require team snap and stat coverage, a roster crosswalk and schedule starter. Interpret an absent snap row as zero offensive snaps under that coverage and a missing stat line as zero points. Exclude contradictory starter or nonzero scoring evidence without snaps. Individual feed omissions remain possible. Of 2,095 ESPN and 2,136 Yahoo replay rows, 20 per league failed these checks. Rescore actuals on each league sheet.

**Comparison.** Rank eligible quarterbacks by projection within team. The role baseline uses training frequencies for first versus lower rank with one added count per class. Fit multinomial logistic regression with unit inverse regularization and training-only standardization. Inputs are first rank, forecast, gap to best eligible rival (zero rival forecast if alone), whether he started the last team game, starts in the previous four team games and total previous starts this season across teams. Byes consume no starts. Score three-way natural log loss (floor 1e-9) and summed Brier. Weight the forecast by start probability and add the training mean for other appearances times their probability. Zero offensive snaps contribute zero. Grade RMSE primarily and MAE secondarily. The replay discount gives lower ranks 35% and first rank 100%. Historical props, depth and news exemptions are unavailable.

**Archive sensitivity.** Use weeks 9–14 of 2026, trained through 2025. Filter on the pre-market projection, require an identified player and a logged final forecast before scheduled kickoff, and permit only rival reports logged by that observation. This cohort differs from the wider asymmetric-risk check. Use the same pre-market forecast for the candidate and discount. Here the discount applies to a QB missing props with evidence of a priced teammate by that timestamp. The last row isolates those cases. Earlier snapshots can be overwritten. Depth and news exemptions cannot be recovered. Logged is the actual blended forecast retained at the time, spanning earlier versions of pricing. The discount itself was informed by overlapping weeks. Treat this as a diagnostic. Neither proxy identifies the exact production effect.

**Reproduce** from experiment commit d6efd4aa on qb-start-probability with the public raw caches (schedules, weekly rosters, snap counts and player stats for 2021–26, plus the usual replay history, injuries and opportunity data) and the skill logs at that revision. Supply fresh paths to generate projection caches or reuse trusted matching files only.

```sh
export OPENBLAS_NUM_THREADS=1 STREAMER_CREDIT_FREE=1
.venv/bin/python scripts/grade_qb_roles.py espn /tmp/espn-weekly.pkl /tmp/espn-seed.pkl
.venv/bin/python scripts/grade_qb_roles.py yahoo /tmp/yahoo-weekly.pkl /tmp/yahoo-seed.pkl
.venv/bin/python -m pytest -q tests/test_qb_roles.py
```

#### ESPN

Year | Excluded | Starts / other / zero | Loss rank / model | Brier rank / model | RMSE raw / discount / model | MAE raw / discount / model | Logged RMSE / MAE
---|---|---|---|---|---|---|---
2022 | 1 | 347 / 33 / 96 | 0.4631 / 0.4567 | 0.2279 / 0.2268 | 7.2082 / 6.7203 / 6.7069 | 5.9160 / 5.2048 / 4.9519 | —
2023 | 0 | 361 / 44 / 122 | 0.4926 / 0.4156 | 0.2560 / 0.2309 | 7.4766 / 6.8073 / 6.7685 | 6.2198 / 5.2504 / 4.9740 | —
2024 | 16 | 341 / 71 / 118 | 0.5817 / 0.4517 | 0.3034 / 0.2584 | 7.6711 / 7.0623 / 7.1149 | 6.2508 / 5.2738 / 5.0711 | —
2025 | 3 | 360 / 45 / 137 | 0.4759 / 0.3603 | 0.2467 / 0.2042 | 7.9874 / 7.5079 / 7.3328 | 6.6704 / 5.6992 / 5.4442 | —
Pooled | 20 | 1409 / 193 / 473 | 0.5042 / 0.4198 | 0.2592 / 0.2300 | 7.6034 / 7.0422 / 6.9949 | 6.2757 / 5.3632 / 5.1165 | —
First | — | 1355 / 61 / 78 | 0.3793 / 0.2899 | 0.1736 / 0.1415 | 7.7883 / 7.7883 / 7.7636 | 6.2248 / 6.2248 / 6.1670 | —
Lower | — | 54 / 132 / 395 | 0.8253 / 0.7537 | 0.4794 / 0.4576 | 7.1057 / 4.5976 / 4.4450 | 6.4067 / 3.1475 / 2.4154 | —
Archive | 0 | 166 / 9 / 5 | 0.2110 / 0.1798 | 0.0845 / 0.0956 | 7.9249 / 7.8630 / 8.1148 | 6.3741 / 6.2658 / 6.5194 | 7.8155 / 6.2919
Archive without prop | — | 0 / 4 / 5 | 1.0733 / 0.8993 | 0.6426 / 0.5800 | 5.5011 / 3.2754 / 3.4889 | 5.1367 / 2.9707 / 2.8788 | 4.8832 / 4.6422

#### YAHOO

Year | Excluded | Starts / other / zero | Loss rank / model | Brier rank / model | RMSE raw / discount / model | MAE raw / discount / model | Logged RMSE / MAE
---|---|---|---|---|---|---|---
2022 | 1 | 347 / 33 / 105 | 0.4732 / 0.4639 | 0.2329 / 0.2285 | 8.6817 / 8.0895 / 8.0365 | 7.1763 / 6.2752 / 5.9175 | —
2023 | 0 | 361 / 44 / 131 | 0.4853 / 0.4091 | 0.2512 / 0.2267 | 9.0324 / 8.1681 / 8.1461 | 7.4904 / 6.2314 / 5.8926 | —
2024 | 16 | 341 / 74 / 126 | 0.5667 / 0.4483 | 0.2966 / 0.2579 | 9.3133 / 8.6109 / 8.6585 | 7.6079 / 6.4301 / 6.1460 | —
2025 | 3 | 360 / 46 / 148 | 0.4679 / 0.3611 | 0.2426 / 0.2049 | 9.6307 / 8.9757 / 8.8154 | 8.0615 / 6.7960 / 6.5088 | —
Pooled | 20 | 1409 / 197 / 510 | 0.4987 / 0.4191 | 0.2564 / 0.2294 | 9.1870 / 8.4823 / 8.4336 | 7.5980 / 6.4400 / 6.1244 | —
First | — | 1358 / 59 / 78 | 0.3746 / 0.2886 | 0.1711 / 0.1405 | 9.4795 / 9.4795 / 9.4667 | 7.6090 / 7.6090 / 7.5364 | —
Lower | — | 51 / 138 / 432 | 0.7975 / 0.7334 | 0.4615 / 0.4434 | 8.4414 / 5.3692 / 5.1582 | 7.5715 / 3.6259 / 2.7251 | —
Archive | 0 | 162 / 6 / 8 | 0.3460 / 0.2824 | 0.1563 / 0.1517 | 10.2190 / 10.1792 / 10.5771 | 8.3456 / 8.2984 / 8.5280 | 9.8287 / 8.0322
Archive without prop | — | 0 / 0 / 1 | 0.3581 / 0.4406 | 0.1469 / 0.2103 | 12.7700 / 4.4695 / 2.3957 | 12.7700 / 4.4695 / 2.3957 | 11.0300 / 11.0300

**Interpretation.** All four seasons improved both role scores and point MAE for both leagues. Against the discount, pooled RMSE fell by 0.0473 ESPN and 0.0487 Yahoo. Only 2024 worsened (+0.0526 and +0.0476). Most of the practical improvement was among lower ranks. Zero offensive snaps accounted for 473/2,075 and 510/2,116 in replay versus 5/180 and 8/176 in the archive. Archived role log loss improved in both, but ESPN Brier worsened and candidate RMSE exceeded logged by 0.2993 and 0.7484 respectively. The missing-prop comparison has nine and one observations, with no starters. Collect synchronized pre-discount forecasts, teammate pricing, depth, named-starter evidence and applied discount before testing a replacement prospectively. No win, title or waiver gain was measured.

## Prospective quarterback discount evidence (17 December 2026)

Keep the backup rule and every projection weight unchanged. Collect evidence at the
decision in backup_quarterbacks, after platform catch-up and before applying the
discount. Joining a teammate's last log row later can miss a prop or introduce
information from a different refresh.

Each unlocked QB retained by the normal skill_log.parquet policy carries the
following fields under the same logged_at as his final blended_projection.

- qb_pre_discount includes all weekly blends. The existing projection is earlier.
- qb_has_prop and qb_teammate_priced identify the QB's own line and at least one
  distinct teammate with a market estimate, including players outside the log.
  qb_team_priced is the rule's flag for any line on the normalized team.
  Team pricing is unknown without a team. A zero-valued line counts.
- qb_depth_order is nullable. qb_starter_call preserves start, benched or an
  empty string for no call. A missing input cannot establish a bench role.
- qb_discount_applied records the decision. qb_multiplier is the configured
  retained share on cuts and 1 otherwise. Only cuts round to two decimals.

The log keeps the latest unlocked row per player-week. Legacy rows and forecasts
without a decision have unknown evidence. Never impute them from subsequent news.
Check both profiles with `.venv/bin/python scripts/audit_qb_discounts.py 2026 15`
(substitute the relevant season and week). The audit reports coverage and checks
the exemptions and arithmetic. A missing historical schema returned no evidence in
both profiles before deployment. The focused tests cover both profiles, legacy rows,
overwrites, locked rows, omitted teammates and detection of a changed final number.

For future grading, require a pre-kickoff timestamp, matching identity and recorded
decision. Compare the final number with qb_pre_discount on identical cases and
report the applied subset separately. Use the role study's outcome checks and
report sparse groups before considering a change. This collection step provides
no new estimate of accuracy or effect on wins.

## One week to reconsider a waiver claim (17 December 2026)

**Decision. Keep the existing recommendations.** Of 192 replay drafts, 128 produced a confirmed single. The proposed rule delayed eight of 49 ESPN claims and 18 of 79 Yahoo claims. It gained no titles in any season. ESPN stayed at 14 titles and gained one regular-season win. Yahoo dropped from seven titles to five and lost seven regular-season wins. In both leagues the total number of wins in the intervention week stayed unchanged. Among the 26 deferrals only seven resulted in a successful optional pickup one week later. Simply declining those same moves produced one more ESPN title and one more Yahoo regular-season win than revisiting. Only four deferred cuts had status tags, so the injury-specific evidence is sparse. Keep the [experiment and tests](https://github.com/devz0r/Streamers/tree/372bc372d02a466e07176631b250bc2b43c52254) separate from production.

### Question and selection rule

The current engine already compares a move with passing and claiming after a breakout. It values priority, rival claims on breakouts and dropped players, and the postseason. A different option is to keep the potential drop through this week's uncertainty and review that specific swap at the next waiver window. This can help even without a breakout. For example, the original player may regain his role or his backup may become the better start.

Test one ordinary confirmed claim at a time. The proposed policy must win more titles overall than making the claim now, gain titles in at least two seasons, lose ground in at most one, and avoid losing total regular-season wins. Require evidence beyond simply declining the same claims and beyond ignoring competition to credit the review and rival components. Apply separately to ESPN and Yahoo. Report title flips both ways. Small numbers of flips, selections with little exposure and gains concentrated in one year warrant deferral. The calibration and decision tests share player outcomes and the earlier experiments used these years. No coefficients fit in this comparison.

### Design

- Each format gets 24 new seeded drafts in each season 2022–25. Seed is 1,000 times season plus i, for i from 101 through 124. Use manager i modulo league size and week 4, 8, 12 or 14 indexed by i modulo four. Draft and replay through that waiver window before choosing. Use the same weekly caches as the rolling queue study. No manager sees historical future scores or later forecasts when making the initial decision.
- Use the existing title engine, including independent confirmation, with 1,200 simulations per pass, candidate setting 8, two drops and five shortlisted moves. Choose the legal ordinary confirmed claim with largest gain over passing. Keep drafts without one in coverage and incumbent totals. All policies agree in those drafts. This is the single-pair decision, excluding bundles, trades and IR plans.
- On confirmation simulations, compare winning the claim now with waiting one round. Use only next week's simulated visible projections to decide whether to exercise. Fill QB, RB, WR and TE slots and then FLEX. Only swap for a strictly higher projected starting total. Reprice the title or, for teams out of contention, remaining wins. Count the original roster this week when waiting. Charge the incumbent priority cost once on a successful claim, using today's cost as a proxy next week. Model the cut's possible rival arrival one week after either release.
- A better-priority claim today defeats both policies. A lower-priority rival can take the target today only if we pass. On survival, use the same demand probabilities for a second independent round, holding rank fixed for pricing. A rival ahead still beats our request and a rival behind can win if we decline. Use the engine's current interest estimates, with a seeded uniform recipient within each priority group. Integrate the branch probabilities on common simulated futures. Keep the immediate claim if its advantage meets the usual bar of at least 0.002 and two paired simulation standard errors. Otherwise wait.
- In realized replay, use the updated public forecast only when the second window arrives. Recheck ownership, legality and lineup gain. All policies face the same competing managers. Start with rolling reverse draft priority, cover lineup holes first without spending priority, then process one optional request per team. Rivals try the highest season value available, protecting starters and requiring a 1.5 point upgrade. Successful claims go to the back. Drops return the next week. Allow the selected manager only the tested decision across the two windows, with mandatory coverage still active. Resume normal upgrades thereafter. Play through Week 17 with the actual player results, regular season, six-team playoff field, byes and each format's bracket rules.
- **Now** submits immediately. **Hold** makes neither optional claim. **Review** always defers to the second window. **Assured** uses the same review threshold assuming no competition for the target when pricing, then faces real replay competition. **Skip** passes both rounds on the proposed policy's deferrals, isolating the value of a second look. **Proposal** uses the two-round pricing rule. Regular wins cover the full regular season. Points cover the intervention through Week 14. The weekly win column counts the intervention game only. Ties count half.

**Reading the replay tables.** Each forecast cell gives mean probability over confirmed claims, in order of immediate acquisition, rival acquisition in the first round if passed, and successful discretionary review next week. Reached review means a legal pair survived until review. Tagged cuts have a nonempty status. The weekly outcomes, regular wins, playoff berths and titles count all 24 drafts per year. Changed counts the initial decisions that differ from Now. The claims-only groups overlap. Taken on pass is measured in the first round and can also be counted under rival by review. The other status columns partition the review outcomes. A coverage add fills our own starter hole before the optional decision. The last table in each format gives paired title flips and win differences from the proposal's perspective. Different requests includes losing submissions.

### ESPN

Year | Drafts | Claims | Tagged cuts | Immediate won | Taken if passed | Reached review | Later won | Forecast immediate / taken / later
---|---|---|---|---|---|---|---|---
2022 | 24 | 12 | 0 | 9 | 6 | 3 | 2 | 50.0% / 85.6% / 6.1%
2023 | 24 | 15 | 3 | 11 | 8 | 4 | 2 | 35.8% / 85.7% / 2.6%
2024 | 24 | 12 | 1 | 9 | 5 | 5 | 4 | 28.7% / 89.2% / 2.8%
2025 | 24 | 10 | 0 | 9 | 3 | 6 | 5 | 37.5% / 84.4% / 5.5%
All | 96 | 49 | 4 | 38 | 22 | 18 | 13 | 37.9% / 86.3% / 4.1%

Year | Policy | Changed | Weekly wins | Regular wins | Points | Playoffs | Titles | Titles gained / lost
---|---|---|---|---|---|---|---|---
2022 | Now | 0 | 12 | 162 | 12527.46 | 12 | 4 | 0 / 0
2022 | Hold | 12 | 10 | 159 | 12330.52 | 11 | 3 | 0 / 1
2022 | Review | 12 | 10 | 158 | 12371.76 | 11 | 3 | 0 / 1
2022 | Assured | 8 | 11 | 158 | 12382.06 | 11 | 3 | 0 / 1
2022 | Skip | 4 | 12 | 162 | 12441.62 | 11 | 4 | 0 / 0
2022 | Proposal | 4 | 12 | 161 | 12482.86 | 11 | 4 | 0 / 0
2023 | Now | 0 | 10 | 149 | 13514.90 | 12 | 3 | 0 / 0
2023 | Hold | 15 | 9 | 148 | 13417.78 | 11 | 2 | 0 / 1
2023 | Review | 15 | 9 | 149 | 13492.40 | 11 | 2 | 0 / 1
2023 | Assured | 9 | 10 | 149 | 13439.28 | 11 | 2 | 0 / 1
2023 | Skip | 0 | 10 | 149 | 13514.90 | 12 | 3 | 0 / 0
2023 | Proposal | 0 | 10 | 149 | 13514.90 | 12 | 3 | 0 / 0
2024 | Now | 0 | 12 | 159 | 13606.46 | 12 | 3 | 0 / 0
2024 | Hold | 12 | 12 | 160 | 13569.44 | 12 | 3 | 0 / 0
2024 | Review | 12 | 12 | 162 | 13739.12 | 13 | 3 | 0 / 0
2024 | Assured | 6 | 12 | 160 | 13714.94 | 12 | 3 | 0 / 0
2024 | Skip | 3 | 12 | 160 | 13587.54 | 12 | 3 | 0 / 0
2024 | Proposal | 3 | 12 | 161 | 13648.94 | 13 | 3 | 0 / 0
2025 | Now | 0 | 12 | 165 | 12421.84 | 15 | 4 | 0 / 0
2025 | Hold | 10 | 12 | 165 | 12449.70 | 14 | 4 | 1 / 1
2025 | Review | 10 | 12 | 164 | 12453.72 | 14 | 3 | 0 / 1
2025 | Assured | 6 | 12 | 165 | 12432.44 | 15 | 4 | 0 / 0
2025 | Skip | 1 | 12 | 165 | 12421.84 | 15 | 5 | 1 / 0
2025 | Proposal | 1 | 12 | 165 | 12421.84 | 15 | 4 | 0 / 0
All | Now | 0 | 46 | 635 | 52070.66 | 51 | 14 | 0 / 0
All | Hold | 49 | 43 | 632 | 51767.44 | 48 | 12 | 1 / 3
All | Review | 49 | 43 | 633 | 52057.00 | 49 | 11 | 0 / 3
All | Assured | 29 | 45 | 632 | 51968.72 | 49 | 12 | 0 / 2
All | Skip | 8 | 46 | 636 | 51965.90 | 50 | 15 | 1 / 0
All | Proposal | 8 | 46 | 636 | 52068.54 | 51 | 14 | 0 / 0

Scope | Cases | Taken on pass | Won later | Declined | Rival by review | Lost request | Coverage add | Missing | Illegal
---|---|---|---|---|---|---|---|---|---
All claims | 49 | 22 | 13 | 4 | 26 | 1 | 1 | 1 | 3
Proposed deferrals | 8 | 3 | 3 | 1 | 4 | 0 | 0 | 0 | 0
Different from assured | 25 | 13 | 6 | 1 | 15 | 1 | 1 | 0 | 1

Group | Confirmed | Deferred | Now / proposal titles | Now / proposal regular wins
---|---|---|---|---
Objective title | 39 | 8 | 9 / 9 | 284 / 285
Objective wins | 10 | 0 | 0 / 0 | 31 / 31
Tagged cut False | 45 | 7 | 7 / 7 | 280 / 281
Tagged cut True | 4 | 1 | 2 / 2 | 35 / 35
Week 4 | 6 | 3 | 1 / 1 | 40 / 39
Week 8 | 10 | 2 | 2 / 2 | 70 / 72
Week 12 | 13 | 2 | 3 / 3 | 72 / 72
Week 14 | 20 | 1 | 3 / 3 | 133 / 133

Comparison with proposal | Different requests | More / fewer titles | Seasons better / worse | Win difference
---|---|---|---|---
Now | 8 | 0 / 0 | 0 / 0 | +1
Hold | 44 | 3 / 1 | 2 / 0 | +4
Review | 41 | 3 / 0 | 3 / 0 | +3
Assured | 25 | 2 / 0 | 2 / 0 | +4
Skip | 3 | 0 / 1 | 0 / 1 | +0

### YAHOO

Year | Drafts | Claims | Tagged cuts | Immediate won | Taken if passed | Reached review | Later won | Forecast immediate / taken / later
---|---|---|---|---|---|---|---|---
2022 | 24 | 21 | 5 | 15 | 8 | 8 | 6 | 31.8% / 94.0% / 2.2%
2023 | 24 | 21 | 4 | 12 | 15 | 3 | 2 | 27.8% / 95.3% / 1.1%
2024 | 24 | 20 | 2 | 11 | 12 | 5 | 5 | 28.2% / 94.7% / 1.8%
2025 | 24 | 17 | 4 | 14 | 4 | 9 | 7 | 26.7% / 93.3% / 1.9%
All | 96 | 79 | 15 | 52 | 39 | 25 | 20 | 28.7% / 94.4% / 1.7%

Year | Policy | Changed | Weekly wins | Regular wins | Points | Playoffs | Titles | Titles gained / lost
---|---|---|---|---|---|---|---|---
2022 | Now | 0 | 13 | 157 | 12689.12 | 10 | 3 | 0 / 0
2022 | Hold | 21 | 13 | 154 | 12162.08 | 9 | 2 | 0 / 1
2022 | Review | 21 | 13 | 155 | 12365.50 | 9 | 2 | 0 / 1
2022 | Assured | 12 | 13 | 156 | 12429.40 | 9 | 2 | 0 / 1
2022 | Skip | 4 | 13 | 155 | 12457.30 | 9 | 2 | 0 / 1
2022 | Proposal | 4 | 13 | 155 | 12476.16 | 9 | 2 | 0 / 1
2023 | Now | 0 | 10 | 185 | 13970.74 | 14 | 3 | 0 / 0
2023 | Hold | 21 | 10 | 185 | 13475.32 | 14 | 3 | 0 / 0
2023 | Review | 21 | 10 | 184 | 13501.72 | 14 | 3 | 0 / 0
2023 | Assured | 13 | 10 | 185 | 13657.86 | 14 | 3 | 0 / 0
2023 | Skip | 5 | 10 | 184 | 13755.52 | 14 | 3 | 0 / 0
2023 | Proposal | 5 | 10 | 183 | 13781.92 | 14 | 3 | 0 / 0
2024 | Now | 0 | 13 | 164 | 13834.64 | 10 | 0 | 0 / 0
2024 | Hold | 20 | 11 | 159 | 13584.04 | 9 | 0 | 0 / 0
2024 | Review | 20 | 11 | 159 | 13565.00 | 9 | 0 | 0 / 0
2024 | Assured | 10 | 12 | 161 | 13722.16 | 10 | 0 | 0 / 0
2024 | Skip | 4 | 13 | 163 | 13795.24 | 10 | 0 | 0 / 0
2024 | Proposal | 4 | 13 | 163 | 13806.34 | 10 | 0 | 0 / 0
2025 | Now | 0 | 11 | 151 | 12999.66 | 9 | 1 | 0 / 0
2025 | Hold | 17 | 11 | 147 | 12731.36 | 10 | 0 | 0 / 1
2025 | Review | 17 | 11 | 147 | 12743.88 | 9 | 0 | 0 / 1
2025 | Assured | 10 | 11 | 147 | 12808.38 | 9 | 0 | 0 / 1
2025 | Skip | 5 | 11 | 149 | 12881.28 | 9 | 0 | 0 / 1
2025 | Proposal | 5 | 11 | 149 | 12887.08 | 9 | 0 | 0 / 1
All | Now | 0 | 47 | 657 | 53494.16 | 43 | 7 | 0 / 0
All | Hold | 79 | 45 | 645 | 51952.80 | 42 | 5 | 0 / 2
All | Review | 79 | 45 | 645 | 52176.10 | 41 | 5 | 0 / 2
All | Assured | 45 | 46 | 649 | 52617.80 | 42 | 5 | 0 / 2
All | Skip | 18 | 47 | 651 | 52889.34 | 42 | 5 | 0 / 2
All | Proposal | 18 | 47 | 650 | 52951.50 | 42 | 5 | 0 / 2

Scope | Cases | Taken on pass | Won later | Declined | Rival by review | Lost request | Coverage add | Missing | Illegal
---|---|---|---|---|---|---|---|---|---
All claims | 79 | 39 | 20 | 4 | 49 | 1 | 1 | 0 | 4
Proposed deferrals | 18 | 6 | 4 | 1 | 11 | 1 | 1 | 0 | 0
Different from assured | 35 | 17 | 12 | 0 | 22 | 0 | 0 | 0 | 1

Group | Confirmed | Deferred | Now / proposal titles | Now / proposal regular wins
---|---|---|---|---
Objective title | 66 | 18 | 6 / 4 | 514 / 507
Objective wins | 13 | 0 | 0 / 0 | 60 / 60
Tagged cut False | 64 | 15 | 5 / 3 | 486 / 480
Tagged cut True | 15 | 3 | 1 / 1 | 88 / 87
Week 4 | 18 | 8 | 2 / 0 | 120 / 116
Week 8 | 18 | 6 | 2 / 2 | 135 / 132
Week 12 | 19 | 4 | 1 / 1 | 147 / 147
Week 14 | 24 | 0 | 1 / 1 | 172 / 172

Comparison with proposal | Different requests | More / fewer titles | Seasons better / worse | Win difference
---|---|---|---|---
Now | 18 | 0 / 2 | 0 / 2 | -7
Hold | 66 | 0 / 0 | 0 / 0 | +5
Review | 61 | 0 / 0 | 0 / 0 | +5
Assured | 35 | 0 / 0 | 0 / 0 | +1
Skip | 5 | 0 / 0 | 0 / 0 | -1

### How much does the order of waiver processing matter?

Both lost Yahoo titles came from passing in Week 4, one RB in 2022 and one WR in 2025. In each case the immediate claim succeeded in the paired replay. In the delayed replay the target survived the first batch but was rostered by a rival during next week's mandatory coverage. All six instances across the two formats where an immediate win became a rival holding by review among proposed deferrals followed this path. This is a consequence of the replay rules. Those rules may give coverage pickups too much precedence.

In an exploratory check after seeing the losses, rerun all 26 deferrals. At our turn in the second window, preserve a valid intended request against lower-priority coverage fills. Leave higher-priority claims and the original selection rule unchanged. Figures show original / modified replay. No receipt changed, so this sensitivity check gives no evidence of the effect when priority does change possession.

**ESPN**

Season | Deferrals | Changed request outcomes | Successful deferred claims | Regular wins | Titles
---|---|---|---|---|---
2022 | 4 | 0 | 1 / 1 | 161 / 161 | 4 / 4
2023 | 0 | 0 | 0 / 0 | 149 / 149 | 3 / 3
2024 | 3 | 0 | 1 / 1 | 161 / 161 | 3 / 3
2025 | 1 | 0 | 1 / 1 | 165 / 165 | 4 / 4
All | 8 | 0 | 3 / 3 | 636 / 636 | 14 / 14

**YAHOO**

Season | Deferrals | Changed request outcomes | Successful deferred claims | Regular wins | Titles
---|---|---|---|---|---
2022 | 4 | 0 | 1 / 1 | 155 / 155 | 2 / 2
2023 | 5 | 0 | 1 / 1 | 183 / 183 | 3 / 3
2024 | 4 | 0 | 1 / 1 | 163 / 163 | 0 / 0
2025 | 5 | 0 | 1 / 1 | 149 / 149 | 0 / 0
All | 18 | 0 | 4 / 4 | 650 / 650 | 5 / 5

### Observed availability around the 2026 waiver window

After seeing demand differ in the simulation, check actual snapshots independently. Use the repository history through 32e74653 for Weeks 8–14 with waiver flags and a subsequent window. Restrict to skill players listed on waivers with an NFL team and no long-term out tag. Use the last snapshot synced and committed from midnight Tuesday through just before 2 a.m. Wednesday ET, the first sync from 4 a.m. to before 5 p.m. Wednesday, and the following week's pre-waiver snapshot. A 5 a.m. start for the Wednesday check would miss Yahoo Week 8, whose available morning snapshot was at 4:28 a.m. ET. Apply the same 4 a.m. start across both profiles. Exact processing times are unknown. A snapshot can precede clearance or include later pickups.

Report counts in the order **rival roster / own roster / listed free / absent from both lists**. The last category is unresolved. Valued counts targets with a derived season value in the same pre-waiver commit. Rank by this value for the top five per week. These are descriptive examples of high-value wire players. Their selection differs from the single confirmed claim in replay. Expected rival holdings sums the existing league-specific ownership logistic probabilities over the pool as a reference for the next window, before activity and playoff adjustments. Its training history can overlap these data. A successful pickup by us can conceal rival interest. Empty roster evidence and missing free agents cannot reveal losing requests, claims followed by drops or the counterfactual outcome of passing.

**ESPN**

Week | Before ET | Wednesday ET | Valued / N | Wednesday check | Next window | Expected rival holdings
---|---|---|---|---|---|---
8 | Tue 21:40 | 04:27 | 206 / 206 | 2 / 0 / 204 / 0 | 5 / 3 / 198 / 0 | 7.3
9 | Tue 22:56 | 04:49 | 207 / 207 | 5 / 0 / 202 / 0 | 8 / 1 / 198 / 0 | 8.4
10 | Tue 21:14 | 04:49 | 198 / 198 | 1 / 1 / 196 / 0 | 6 / 3 / 188 / 1 | 7.2
11 | Tue 22:51 | 07:47 | 200 / 200 | 1 / 2 / 197 / 0 | 7 / 3 / 190 / 0 | 5.7
12 | Tue 17:44 | 04:06 | 198 / 198 | 4 / 1 / 193 / 0 | 6 / 1 / 191 / 0 | 7.5
13 | Wed 00:56 | 05:53 | 198 / 198 | 1 / 2 / 195 / 0 | 5 / 4 / 189 / 0 | 6.6
14 | Tue 18:46 | 06:14 | 202 / 202 | 2 / 0 / 200 / 0 | 5 / 0 / 197 / 0 | 7.1
All | — | — | 1409 / 1409 | 16 / 6 / 1387 / 0 | 42 / 15 / 1351 / 1 | 49.8
Top five | — | — | 35 / 35 | 2 / 2 / 31 / 0 | 4 / 3 / 28 / 0 | 5.0

**YAHOO**

Week | Before ET | Wednesday ET | Valued / N | Wednesday check | Next window | Expected rival holdings
---|---|---|---|---|---|---
8 | Tue 21:41 | 04:28 | 100 / 100 | 0 / 0 / 100 / 0 | 6 / 2 / 78 / 14 | 9.6
9 | Tue 22:57 | 04:50 | 100 / 100 | 4 / 2 / 94 / 0 | 9 / 3 / 70 / 18 | 10.3
10 | Tue 21:15 | 04:50 | 100 / 100 | 0 / 0 / 100 / 0 | 12 / 2 / 65 / 21 | 9.9
11 | Tue 22:52 | 07:48 | 100 / 100 | 5 / 1 / 93 / 1 | 9 / 1 / 83 / 7 | 9.8
12 | Tue 05:25 | 04:28 | 100 / 100 | 3 / 0 / 96 / 1 | 7 / 1 / 74 / 18 | 9.8
13 | Wed 00:57 | 14:15 | 100 / 100 | 11 / 1 / 87 / 1 | 19 / 1 / 70 / 10 | 10.8
14 | Tue 18:47 | 06:14 | 100 / 100 | 3 / 0 / 97 / 0 | 6 / 1 / 90 / 3 | 10.6
All | — | — | 700 / 700 | 26 / 4 / 667 / 3 | 68 / 11 / 530 / 91 | 70.7
Top five | — | — | 35 / 35 | 2 / 2 / 31 / 0 | 5 / 2 / 22 / 6 | 5.5

### Limits and next measurement

The replay's fallback interest formula expected 86.3% and 94.4% of selected targets to go to a rival in the first batch if we passed. The simulated managers took 22/49 (44.9%) and 39/79 (49.4%). Neither number measures live league demand. Replay lacks ownership percentages and uses the generic interest formula. Actual league snapshots start with a much broader pool and the live engine has league-specific fits. Among the 35 highest-value observations per league, four ESPN and five Yahoo targets were on rivals' rosters at the next window. Six Yahoo targets in that group had unknown availability. Across the whole Yahoo pool, 91/700 disappeared without an observed owner. Keep those separate from pickups. A useful next measurement would pair the actual recommended player, rank, waiver status and demand forecast at the deadline with immediate and next-window roster observations. Do not infer failed requests or priority from disappearance.

The title model uses existing fitted components from overlapping years. The replay uses walk-forward weekly projections, weekly injury designations and closing implied totals, which can contain information revealed after waivers. Visible simulated levels include availability that may still be uncertain on Tuesday. Future waiver priority and interest in pricing are approximations. Omitted factors include platform projections, actual competing requests, kicker and defense slots, trades and multiple claims. Drafts share NFL outcomes. Results describe sensitivity of this policy in replay, with no validated improvement in live title or win probability.

### Reproduction

Use the experiment at 372bc372 with a full history containing 32e74653, Python 3.11 and the public replay input caches. Use trusted local projection files only. The run reused the ESPN replacement-weekly and Yahoo wire-yahoo-weekly caches from earlier studies. The commands generate the same kind of forecasts on cache miss.

```sh
export OPENBLAS_NUM_THREADS=1 STREAMER_CREDIT_FREE=1
out=$(mktemp -d)
for profile in espn yahoo
do
    .venv/bin/python - "$profile" "$out/$profile.pkl" <<'PY'
import sys
from scripts.grade_league_odds import weekly_projections
from streamer.config import get_config
from streamer.roster import lineup
cfg = get_config(sys.argv[1])
lineup.use_profile(cfg)
weekly_projections(cfg, sys.argv[2])
PY
    for year in 2022 2023 2024 2025
    do
        base="$out/wait-$profile-$year.csv"
        .venv/bin/python scripts/grade_wait.py "$profile" "$out/$profile.pkl" "$year" "$base"
        .venv/bin/python scripts/grade_wait.py "$profile" "$out/$profile.pkl" "$year" "$out/priority-$profile-$year.csv" --sensitivity "$base"
    done
done
.venv/bin/python scripts/score_wait.py "$out"
.venv/bin/python scripts/score_wait.py "$out" --sensitivity
.venv/bin/python scripts/check_wire_survival.py
.venv/bin/python -m pytest -q tests/test_waiver_wait.py
```

## Rival acquisition probabilities and waiver order (17 December 2026)

**Decision. Keep the existing model and claim order.** The [tested experiment](https://github.com/devz0r/Streamers/tree/235c39339fe27bba4bd665a24fd75b8640eeffe6) improved average log loss in both leagues. The additional signals beyond player demand were inconsistent. In 128 paired replay drafts, changing 77 of the 102 multi-claim orders produced no title flips. ESPN gained five regular wins and Yahoo lost two. ESPN's pooled ownership-only control also gained five wins. These results fail the title rule.

| League | Next-window player-weeks | Rival holdings | Current → full log loss | Current → full Brier | Plans reordered | Regular wins | Playoff berths | Titles |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| ESPN | 984 | 29 | 0.1261 → 0.1053 | 0.0277 → 0.0255 | 38/47 | 434 → 439 | 37 → 37 | 6 → 6 |
| Yahoo | 435 | 53 | 0.3560 → 0.3347 | 0.1035 → 0.0982 | 39/55 | 467 → 465 | 34 → 33 | 4 → 4 |

The probability columns above use observed league ownership in 2026. The plan and competition results use synthetic managers playing the 2022–25 seasons. They answer separate questions. No 2026 record enters a historical fit or policy choice.

### Design

Test whether better estimates of rival interest improve the order of the same rolling waiver requests. The current engine already uses platform ownership, phase and playoff chances in leagues with a fitted pickup curve. The public replay has no platform ownership history, so it uses the engine's generic interest formula. Hold the selected adds, paired cuts and plan verdict fixed. The change can reorder a multi-player plan. A single claim keeps its original verdict.

**Outcomes.** Score two probabilities for each eligible player. Any measures whether a rival holds him. Ahead measures whether that rival held a higher priority before processing. These are observable proxies for competition. A later owner cannot identify every bid, and a losing request is not observable. Require lower pooled natural log loss on both outcomes versus Current and simpler controls, deterioration in at most one held-out season, and no pooled Brier regression. Clip log probabilities to [0.000001, 0.999999]. The full model is the proposed change. Score the components separately as diagnostics. For ordering, require more titles overall with gains in multiple seasons, at most one worse season and no reduction in total regular-season wins. Judge ESPN and Yahoo separately. Replay cannot establish live accuracy. Weak or conflicting real-league evidence precludes adoption.

**Alternatives.** A single multinomial logistic model puts mass on each rival and on no rival, which has score zero. Sum over the relevant rivals for each outcome. Refit separately by format and outcome window. Use a fixed quadratic penalty of 4 per slope and 0.01 for the shared intercept in the summed negative log likelihood, with the usual factor of one half. No test-period scaling or tuning.

- Current uses the engine's existing claim_odds.
- Own uses just the intercept and percent rostered divided by 25. In replay ownership is unavailable so this is a pooled rate.
- Priority, Activity and Need each add one input to Own. Use reverse normalized waiver rank, new players since the previous roster capped at four and divided by two, or the existing would_start indicator. The latter checks an open spot or an upgrade by the engine's margin using weekly or season values.
- Demand adds season value centered at eight and divided by five, weekly projection divided by five, ownership change in ten-point units clipped to ±2 and log wire rank by season value centered at three. Rank is one plus the number strictly better. Use zero for an absent forecast or ownership percentage and zero change when prior evidence is unavailable. Full uses all inputs.

### Live evidence and timing

Use the Week 8–15 pre-waiver snapshots from the preceding ownership study at 32e74653. For each league take the latest sync also committed between midnight Tuesday and 2 a.m. Wednesday ET. Read the derived weekly forecast, season value, team playoff probability and any recommendation evidence at that same revision. Use team rank before processing. Measure activity by roster additions since the last pre-waiver snapshot. Set activity to zero without a previous observation. Restrict each pool to listed skill players on waivers with an NFL team and no long-term out designation. The current formula uses the saved league pickup fit from 2187b71f and the archived team playoff probabilities to reconstruct the mean phase adjustment. These are estimates of today's rule on the old inputs. The original point-in-time claim probabilities were not logged.

- Next grades holdings at the next pre-waiver snapshot. Wednesday grades the first available Wednesday sync from 4 a.m. to before 5 p.m. ET. A sync can precede processing or include later free-agent adds. Both outcomes are holdings at observation, irrespective of acquisition channel. Each has its own expanding training set. Start with Weeks 8–9, then score Weeks 10–14 for Next and 10–15 for Wednesday. A previous next-window label becomes available as the new pre-waiver roster arrives. Week 15's next window is unresolved.
- A target still listed on the wire is a negative. Exclude a target acquired by us because this can mask rival interest. Exclude disappearances without an observed owner. Yahoo lists a limited pool, so missing labels may be selective. Retain observations with missing weekly inputs at the declared fallback. No inferred waiver requests.
- Recommended in the archive means an eligible target in the latest own move log at or after the pre-waiver sync in the same build, available for Weeks 14–15. The next-window comparison contains only one ESPN and two Yahoo such observations. Use these as coverage checks. Earlier weeks have no comparable pre-waiver log. This is a small retrospective check on previously examined windows in one season.

**Reading the tables.** Paired metrics are any rival / higher-priority rival. N counts player observations, including repeated players across decision windows. Top ten uses the highest eligible season values including ties. Each change is the named model minus Current except in the Full versus tables, which subtract the named control from Full. Worse-period counts use unrounded log loss. Reliability cells show count / mean probability / observed frequency. The mean absolute bin gap weights each bin by its count. Sparse high-probability bins are unstable. These descriptive calibration summaries do not determine model selection.

### ESPN archive

**Next**

Week | Pool | Own pickups | Missing | Missing weekly forecast | Paired
---|---|---|---|---|---
10 | 198 | 3 | 1 | 0 | 194
11 | 200 | 3 | 0 | 0 | 197
12 | 198 | 1 | 0 | 0 | 197
13 | 198 | 4 | 0 | 0 | 194
14 | 202 | 0 | 0 | 0 | 202
All | 996 | 11 | 1 | 0 | 984

Period | N | Events | Model | Mean odds | Log loss | Brier | Log loss change | Worse periods
---|---|---|---|---|---|---|---|---
10 | 194 | 6 / 0 | Current | 0.0319 / 0.0039 | 0.1075 / 0.0040 | 0.0255 / 0.0001 | 0.0000 / 0.0000 | —
10 | 194 | 6 / 0 | Own | 0.0294 / 0.0033 | 0.1122 / 0.0033 | 0.0268 / 0.0000 | 0.0047 / -0.0007 | —
10 | 194 | 6 / 0 | Priority | 0.0295 / 0.0028 | 0.1122 / 0.0028 | 0.0268 / 0.0000 | 0.0047 / -0.0011 | —
10 | 194 | 6 / 0 | Activity | 0.0319 / 0.0033 | 0.1122 / 0.0033 | 0.0266 / 0.0000 | 0.0047 / -0.0006 | —
10 | 194 | 6 / 0 | Need | 0.0288 / 0.0029 | 0.1099 / 0.0029 | 0.0263 / 0.0000 | 0.0024 / -0.0011 | —
10 | 194 | 6 / 0 | Demand | 0.0275 / 0.0031 | 0.1002 / 0.0031 | 0.0252 / 0.0000 | -0.0073 / -0.0009 | —
10 | 194 | 6 / 0 | Full | 0.0292 / 0.0023 | 0.0987 / 0.0023 | 0.0248 / 0.0000 | -0.0088 / -0.0016 | —
11 | 197 | 7 / 4 | Current | 0.0282 / 0.0222 | 0.1536 / 0.1126 | 0.0322 / 0.0226 | 0.0000 / 0.0000 | —
11 | 197 | 7 / 4 | Own | 0.0275 / 0.0214 | 0.1490 / 0.1058 | 0.0323 / 0.0208 | -0.0046 / -0.0068 | —
11 | 197 | 7 / 4 | Priority | 0.0269 / 0.0198 | 0.1492 / 0.1057 | 0.0323 / 0.0207 | -0.0044 / -0.0069 | —
11 | 197 | 7 / 4 | Activity | 0.0282 / 0.0212 | 0.1488 / 0.1057 | 0.0323 / 0.0208 | -0.0048 / -0.0069 | —
11 | 197 | 7 / 4 | Need | 0.0276 / 0.0216 | 0.1492 / 0.1042 | 0.0328 / 0.0208 | -0.0045 / -0.0084 | —
11 | 197 | 7 / 4 | Demand | 0.0260 / 0.0202 | 0.1299 / 0.0912 | 0.0305 / 0.0196 | -0.0237 / -0.0214 | —
11 | 197 | 7 / 4 | Full | 0.0257 / 0.0188 | 0.1305 / 0.0899 | 0.0310 / 0.0195 | -0.0231 / -0.0228 | —
12 | 197 | 6 / 4 | Current | 0.0275 / 0.0245 | 0.1250 / 0.0893 | 0.0297 / 0.0198 | 0.0000 / 0.0000 | —
12 | 197 | 6 / 4 | Own | 0.0336 / 0.0299 | 0.1223 / 0.0894 | 0.0287 / 0.0192 | -0.0026 / 0.0002 | —
12 | 197 | 6 / 4 | Priority | 0.0327 / 0.0281 | 0.1223 / 0.0889 | 0.0286 / 0.0191 | -0.0027 / -0.0004 | —
12 | 197 | 6 / 4 | Activity | 0.0383 / 0.0341 | 0.1231 / 0.0911 | 0.0289 / 0.0194 | -0.0018 / 0.0019 | —
12 | 197 | 6 / 4 | Need | 0.0337 / 0.0295 | 0.1211 / 0.0879 | 0.0281 / 0.0188 | -0.0039 / -0.0014 | —
12 | 197 | 6 / 4 | Demand | 0.0360 / 0.0320 | 0.1061 / 0.0806 | 0.0271 / 0.0188 | -0.0188 / -0.0087 | —
12 | 197 | 6 / 4 | Full | 0.0381 / 0.0320 | 0.1064 / 0.0796 | 0.0271 / 0.0185 | -0.0186 / -0.0097 | —
13 | 194 | 5 / 5 | Current | 0.0244 / 0.0218 | 0.1288 / 0.1290 | 0.0270 / 0.0266 | 0.0000 / 0.0000 | —
13 | 194 | 5 / 5 | Own | 0.0310 / 0.0276 | 0.1228 / 0.1222 | 0.0261 / 0.0258 | -0.0060 / -0.0068 | —
13 | 194 | 5 / 5 | Priority | 0.0301 / 0.0255 | 0.1226 / 0.1221 | 0.0260 / 0.0257 | -0.0062 / -0.0069 | —
13 | 194 | 5 / 5 | Activity | 0.0308 / 0.0265 | 0.1227 / 0.1221 | 0.0261 / 0.0258 | -0.0061 / -0.0069 | —
13 | 194 | 5 / 5 | Need | 0.0324 / 0.0295 | 0.1212 / 0.1206 | 0.0260 / 0.0259 | -0.0076 / -0.0084 | —
13 | 194 | 5 / 5 | Demand | 0.0268 / 0.0238 | 0.1035 / 0.1035 | 0.0247 / 0.0246 | -0.0252 / -0.0255 | —
13 | 194 | 5 / 5 | Full | 0.0277 / 0.0241 | 0.1023 / 0.1021 | 0.0245 / 0.0244 | -0.0265 / -0.0269 | —
14 | 202 | 5 / 5 | Current | 0.0274 / 0.0246 | 0.1158 / 0.1155 | 0.0243 / 0.0240 | 0.0000 / 0.0000 | —
14 | 202 | 5 / 5 | Own | 0.0324 / 0.0288 | 0.1121 / 0.1113 | 0.0237 / 0.0236 | -0.0037 / -0.0042 | —
14 | 202 | 5 / 5 | Priority | 0.0318 / 0.0274 | 0.1119 / 0.1111 | 0.0237 / 0.0236 | -0.0038 / -0.0044 | —
14 | 202 | 5 / 5 | Activity | 0.0330 / 0.0289 | 0.1122 / 0.1113 | 0.0238 / 0.0236 | -0.0035 / -0.0042 | —
14 | 202 | 5 / 5 | Need | 0.0308 / 0.0278 | 0.1089 / 0.1082 | 0.0233 / 0.0232 | -0.0069 / -0.0073 | —
14 | 202 | 5 / 5 | Demand | 0.0337 / 0.0300 | 0.0897 / 0.0889 | 0.0204 / 0.0204 | -0.0261 / -0.0266 | —
14 | 202 | 5 / 5 | Full | 0.0334 / 0.0294 | 0.0887 / 0.0879 | 0.0201 / 0.0200 | -0.0271 / -0.0276 | —
All | 984 | 29 / 18 | Current | 0.0279 / 0.0195 | 0.1261 / 0.0903 | 0.0277 / 0.0187 | 0.0000 / 0.0000 | —
All | 984 | 29 / 18 | Own | 0.0308 / 0.0223 | 0.1237 / 0.0867 | 0.0275 / 0.0180 | -0.0025 / -0.0037 | 1 / 1
All | 984 | 29 / 18 | Priority | 0.0302 / 0.0208 | 0.1236 / 0.0864 | 0.0275 / 0.0179 | -0.0025 / -0.0039 | 1 / 0
All | 984 | 29 / 18 | Activity | 0.0324 / 0.0229 | 0.1238 / 0.0870 | 0.0275 / 0.0180 | -0.0023 / -0.0033 | 1 / 1
All | 984 | 29 / 18 | Need | 0.0306 / 0.0223 | 0.1220 / 0.0850 | 0.0273 / 0.0178 | -0.0041 / -0.0053 | 1 / 0
All | 984 | 29 / 18 | Demand | 0.0300 / 0.0219 | 0.1058 / 0.0737 | 0.0256 / 0.0167 | -0.0203 / -0.0167 | 0 / 0
All | 984 | 29 / 18 | Full | 0.0309 / 0.0214 | 0.1053 / 0.0726 | 0.0255 / 0.0165 | -0.0209 / -0.0178 | 0 / 0
Top ten | 47 | 3 / 3 | Current | 0.0810 / 0.0615 | 0.2920 / 0.2771 | 0.0679 / 0.0648 | 0.0000 / 0.0000 | —
Top ten | 47 | 3 / 3 | Own | 0.0679 / 0.0511 | 0.2592 / 0.2490 | 0.0621 / 0.0607 | -0.0328 / -0.0281 | —
Top ten | 47 | 3 / 3 | Priority | 0.0667 / 0.0480 | 0.2593 / 0.2495 | 0.0620 / 0.0604 | -0.0327 / -0.0276 | —
Top ten | 47 | 3 / 3 | Activity | 0.0712 / 0.0524 | 0.2625 / 0.2514 | 0.0629 / 0.0612 | -0.0295 / -0.0257 | —
Top ten | 47 | 3 / 3 | Need | 0.0619 / 0.0473 | 0.2465 / 0.2369 | 0.0595 / 0.0585 | -0.0455 / -0.0402 | —
Top ten | 47 | 3 / 3 | Demand | 0.1271 / 0.0955 | 0.2102 / 0.1838 | 0.0552 / 0.0507 | -0.0818 / -0.0933 | —
Top ten | 47 | 3 / 3 | Full | 0.1317 / 0.0962 | 0.2075 / 0.1770 | 0.0544 / 0.0489 | -0.0845 / -0.1001 | —
Recommended | 1 | 1 / 1 | Current | 0.0103 / 0.0091 | 4.5790 / 4.6954 | 0.9796 / 0.9818 | 0.0000 / 0.0000 | —
Recommended | 1 | 1 / 1 | Own | 0.0197 / 0.0175 | 3.9262 / 4.0440 | 0.9610 / 0.9653 | -0.6528 / -0.6514 | —
Recommended | 1 | 1 / 1 | Priority | 0.0194 / 0.0167 | 3.9441 / 4.0942 | 0.9616 / 0.9669 | -0.6349 / -0.6012 | —
Recommended | 1 | 1 / 1 | Activity | 0.0201 / 0.0176 | 3.9060 / 4.0379 | 0.9602 / 0.9650 | -0.6730 / -0.6575 | —
Recommended | 1 | 1 / 1 | Need | 0.0169 / 0.0150 | 4.0817 / 4.1995 | 0.9665 / 0.9702 | -0.4973 / -0.4959 | —
Recommended | 1 | 1 / 1 | Demand | 0.0167 / 0.0149 | 4.0902 / 4.2080 | 0.9668 / 0.9705 | -0.4888 / -0.4874 | —
Recommended | 1 | 1 / 1 | Full | 0.0134 / 0.0115 | 4.3102 / 4.4678 | 0.9733 / 0.9772 | -0.2688 / -0.2276 | —

Target | Model | Below 5% | 5 to <20% | 20 to <50% | 50% or higher | Mean absolute bin gap
---|---|---|---|---|---|---
any | Current | 882 / 1.4% / 2.5% | 81 / 9.6% / 2.5% | 18 / 32.5% / 16.7% | 3 / 55.1% / 66.7% | 1.91%
any | Full | 848 / 1.6% / 1.4% | 119 / 9.9% / 9.2% | 16 / 29.4% / 31.2% | 1 / 61.1% / 100.0% | 0.28%
ahead | Current | 908 / 1.0% / 1.7% | 63 / 9.1% / 1.6% | 12 / 31.7% / 16.7% | 1 / 53.9% / 0.0% | 1.32%
ahead | Full | 885 / 1.1% / 0.9% | 89 / 9.6% / 7.9% | 9 / 27.8% / 22.2% | 1 / 54.5% / 100.0% | 0.40%

Full versus | Log loss change | Brier change | Worse periods by log loss
---|---|---|---
Current | -0.0209 / -0.0178 | -0.0023 / -0.0021 | 0 / 0
Own | -0.0184 / -0.0141 | -0.0020 / -0.0014 | 0 / 0
Priority | -0.0184 / -0.0138 | -0.0020 / -0.0014 | 0 / 0
Activity | -0.0185 / -0.0145 | -0.0020 / -0.0015 | 0 / 0
Need | -0.0168 / -0.0124 | -0.0018 / -0.0013 | 0 / 0
Demand | -0.0006 / -0.0011 | -0.0001 / -0.0002 | 2 / 0

**Wednesday**

Week | Pool | Own pickups | Missing | Missing weekly forecast | Paired
---|---|---|---|---|---
10 | 198 | 1 | 0 | 0 | 197
11 | 200 | 2 | 0 | 0 | 198
12 | 198 | 1 | 0 | 0 | 197
13 | 198 | 2 | 0 | 0 | 196
14 | 202 | 0 | 0 | 0 | 202
15 | 199 | 0 | 0 | 0 | 199
All | 1195 | 6 | 0 | 0 | 1189

Period | N | Events | Model | Mean odds | Log loss | Brier | Log loss change | Worse periods
---|---|---|---|---|---|---|---|---
10 | 197 | 1 / 1 | Current | 0.0330 / 0.0040 | 0.0574 / 0.0361 | 0.0104 / 0.0052 | 0.0000 / 0.0000 | —
10 | 197 | 1 / 1 | Own | 0.0158 / 0.0018 | 0.0387 / 0.0355 | 0.0055 / 0.0051 | -0.0188 / -0.0005 | —
10 | 197 | 1 / 1 | Priority | 0.0158 / 0.0018 | 0.0387 / 0.0355 | 0.0055 / 0.0051 | -0.0188 / -0.0005 | —
10 | 197 | 1 / 1 | Activity | 0.0162 / 0.0018 | 0.0389 / 0.0355 | 0.0055 / 0.0051 | -0.0185 / -0.0006 | —
10 | 197 | 1 / 1 | Need | 0.0157 / 0.0016 | 0.0383 / 0.0357 | 0.0055 / 0.0051 | -0.0192 / -0.0003 | —
10 | 197 | 1 / 1 | Demand | 0.0146 / 0.0016 | 0.0356 / 0.0335 | 0.0056 / 0.0051 | -0.0218 / -0.0026 | —
10 | 197 | 1 / 1 | Full | 0.0148 / 0.0015 | 0.0355 / 0.0337 | 0.0057 / 0.0051 | -0.0219 / -0.0023 | —
11 | 198 | 1 / 0 | Current | 0.0286 / 0.0225 | 0.0514 / 0.0244 | 0.0091 / 0.0028 | 0.0000 / 0.0000 | —
11 | 198 | 1 / 0 | Own | 0.0118 / 0.0092 | 0.0349 / 0.0093 | 0.0052 / 0.0002 | -0.0166 / -0.0151 | —
11 | 198 | 1 / 0 | Priority | 0.0119 / 0.0094 | 0.0349 / 0.0095 | 0.0052 / 0.0002 | -0.0165 / -0.0149 | —
11 | 198 | 1 / 0 | Activity | 0.0117 / 0.0092 | 0.0348 / 0.0093 | 0.0052 / 0.0002 | -0.0167 / -0.0151 | —
11 | 198 | 1 / 0 | Need | 0.0118 / 0.0092 | 0.0348 / 0.0093 | 0.0052 / 0.0002 | -0.0166 / -0.0151 | —
11 | 198 | 1 / 0 | Demand | 0.0110 / 0.0086 | 0.0314 / 0.0087 | 0.0053 / 0.0003 | -0.0201 / -0.0157 | —
11 | 198 | 1 / 0 | Full | 0.0110 / 0.0088 | 0.0313 / 0.0089 | 0.0053 / 0.0003 | -0.0201 / -0.0155 | —
12 | 197 | 4 / 4 | Current | 0.0298 / 0.0265 | 0.1017 / 0.1003 | 0.0242 / 0.0234 | 0.0000 / 0.0000 | —
12 | 197 | 4 / 4 | Own | 0.0119 / 0.0106 | 0.0967 / 0.0978 | 0.0200 / 0.0200 | -0.0050 / -0.0025 | —
12 | 197 | 4 / 4 | Priority | 0.0119 / 0.0106 | 0.0967 / 0.0978 | 0.0200 / 0.0200 | -0.0050 / -0.0025 | —
12 | 197 | 4 / 4 | Activity | 0.0120 / 0.0106 | 0.0967 / 0.0977 | 0.0200 / 0.0200 | -0.0050 / -0.0026 | —
12 | 197 | 4 / 4 | Need | 0.0119 / 0.0105 | 0.0961 / 0.0972 | 0.0199 / 0.0199 | -0.0056 / -0.0031 | —
12 | 197 | 4 / 4 | Demand | 0.0118 / 0.0105 | 0.0884 / 0.0895 | 0.0197 / 0.0198 | -0.0133 / -0.0107 | —
12 | 197 | 4 / 4 | Full | 0.0118 / 0.0105 | 0.0878 / 0.0889 | 0.0197 / 0.0197 | -0.0139 / -0.0114 | —
13 | 196 | 1 / 1 | Current | 0.0243 / 0.0218 | 0.0448 / 0.0426 | 0.0073 / 0.0069 | 0.0000 / 0.0000 | —
13 | 196 | 1 / 1 | Own | 0.0124 / 0.0111 | 0.0343 / 0.0335 | 0.0052 / 0.0052 | -0.0105 / -0.0091 | —
13 | 196 | 1 / 1 | Priority | 0.0124 / 0.0110 | 0.0343 / 0.0335 | 0.0052 / 0.0052 | -0.0105 / -0.0091 | —
13 | 196 | 1 / 1 | Activity | 0.0125 / 0.0113 | 0.0344 / 0.0337 | 0.0052 / 0.0052 | -0.0105 / -0.0089 | —
13 | 196 | 1 / 1 | Need | 0.0128 / 0.0116 | 0.0353 / 0.0347 | 0.0053 / 0.0052 | -0.0095 / -0.0079 | —
13 | 196 | 1 / 1 | Demand | 0.0108 / 0.0096 | 0.0383 / 0.0377 | 0.0054 / 0.0053 | -0.0065 / -0.0049 | —
13 | 196 | 1 / 1 | Full | 0.0114 / 0.0104 | 0.0396 / 0.0392 | 0.0054 / 0.0054 | -0.0052 / -0.0034 | —
14 | 202 | 2 / 2 | Current | 0.0274 / 0.0246 | 0.0511 / 0.0491 | 0.0098 / 0.0095 | 0.0000 / 0.0000 | —
14 | 202 | 2 / 2 | Own | 0.0120 / 0.0106 | 0.0459 / 0.0458 | 0.0093 / 0.0093 | -0.0052 / -0.0033 | —
14 | 202 | 2 / 2 | Priority | 0.0120 / 0.0106 | 0.0459 / 0.0458 | 0.0093 / 0.0093 | -0.0052 / -0.0033 | —
14 | 202 | 2 / 2 | Activity | 0.0117 / 0.0106 | 0.0459 / 0.0458 | 0.0093 / 0.0093 | -0.0052 / -0.0033 | —
14 | 202 | 2 / 2 | Need | 0.0116 / 0.0104 | 0.0439 / 0.0436 | 0.0092 / 0.0092 | -0.0072 / -0.0055 | —
14 | 202 | 2 / 2 | Demand | 0.0127 / 0.0113 | 0.0379 / 0.0378 | 0.0079 / 0.0081 | -0.0132 / -0.0113 | —
14 | 202 | 2 / 2 | Full | 0.0124 / 0.0113 | 0.0362 / 0.0360 | 0.0077 / 0.0079 | -0.0149 / -0.0132 | —
15 | 199 | 2 / 2 | Current | 0.0156 / 0.0077 | 0.0590 / 0.0579 | 0.0108 / 0.0102 | 0.0000 / 0.0000 | —
15 | 199 | 2 / 2 | Own | 0.0112 / 0.0050 | 0.0556 / 0.0575 | 0.0100 / 0.0100 | -0.0033 / -0.0004 | —
15 | 199 | 2 / 2 | Priority | 0.0112 / 0.0049 | 0.0556 / 0.0576 | 0.0100 / 0.0100 | -0.0033 / -0.0003 | —
15 | 199 | 2 / 2 | Activity | 0.0112 / 0.0052 | 0.0556 / 0.0573 | 0.0100 / 0.0100 | -0.0033 / -0.0006 | —
15 | 199 | 2 / 2 | Need | 0.0111 / 0.0052 | 0.0564 / 0.0577 | 0.0101 / 0.0100 | -0.0026 / -0.0002 | —
15 | 199 | 2 / 2 | Demand | 0.0134 / 0.0060 | 0.0446 / 0.0453 | 0.0095 / 0.0096 | -0.0143 / -0.0126 | —
15 | 199 | 2 / 2 | Full | 0.0133 / 0.0063 | 0.0451 / 0.0455 | 0.0095 / 0.0095 | -0.0139 / -0.0124 | —
All | 1189 | 11 / 10 | Current | 0.0264 / 0.0179 | 0.0609 / 0.0517 | 0.0119 / 0.0096 | 0.0000 / 0.0000 | —
All | 1189 | 11 / 10 | Own | 0.0125 / 0.0080 | 0.0510 / 0.0466 | 0.0092 / 0.0083 | -0.0099 / -0.0051 | 0 / 0
All | 1189 | 11 / 10 | Priority | 0.0125 / 0.0080 | 0.0510 / 0.0466 | 0.0092 / 0.0083 | -0.0099 / -0.0051 | 0 / 0
All | 1189 | 11 / 10 | Activity | 0.0125 / 0.0081 | 0.0510 / 0.0465 | 0.0092 / 0.0083 | -0.0098 / -0.0052 | 0 / 0
All | 1189 | 11 / 10 | Need | 0.0125 / 0.0081 | 0.0508 / 0.0463 | 0.0092 / 0.0083 | -0.0101 / -0.0054 | 0 / 0
All | 1189 | 11 / 10 | Demand | 0.0124 / 0.0079 | 0.0460 / 0.0421 | 0.0089 / 0.0080 | -0.0149 / -0.0097 | 0 / 0
All | 1189 | 11 / 10 | Full | 0.0125 / 0.0082 | 0.0459 / 0.0420 | 0.0089 / 0.0080 | -0.0150 / -0.0097 | 0 / 0
Top ten | 57 | 2 / 2 | Current | 0.0783 / 0.0570 | 0.1625 / 0.1529 | 0.0404 / 0.0367 | 0.0000 / 0.0000 | —
Top ten | 57 | 2 / 2 | Own | 0.0262 / 0.0173 | 0.1390 / 0.1464 | 0.0330 / 0.0331 | -0.0235 / -0.0065 | —
Top ten | 57 | 2 / 2 | Priority | 0.0262 / 0.0172 | 0.1391 / 0.1468 | 0.0330 / 0.0331 | -0.0235 / -0.0061 | —
Top ten | 57 | 2 / 2 | Activity | 0.0262 / 0.0174 | 0.1394 / 0.1460 | 0.0330 / 0.0331 | -0.0231 / -0.0069 | —
Top ten | 57 | 2 / 2 | Need | 0.0247 / 0.0167 | 0.1367 / 0.1415 | 0.0327 / 0.0328 | -0.0259 / -0.0114 | —
Top ten | 57 | 2 / 2 | Demand | 0.0636 / 0.0398 | 0.1190 / 0.1112 | 0.0288 / 0.0283 | -0.0436 / -0.0417 | —
Top ten | 57 | 2 / 2 | Full | 0.0636 / 0.0419 | 0.1173 / 0.1082 | 0.0282 / 0.0276 | -0.0452 / -0.0447 | —
Recommended | 1 | 0 / 0 | Current | 0.0103 / 0.0091 | 0.0103 / 0.0092 | 0.0001 / 0.0001 | 0.0000 / 0.0000 | —
Recommended | 1 | 0 / 0 | Own | 0.0078 / 0.0069 | 0.0078 / 0.0070 | 0.0001 / 0.0000 | -0.0025 / -0.0022 | —
Recommended | 1 | 0 / 0 | Priority | 0.0078 / 0.0069 | 0.0078 / 0.0069 | 0.0001 / 0.0000 | -0.0025 / -0.0023 | —
Recommended | 1 | 0 / 0 | Activity | 0.0076 / 0.0069 | 0.0076 / 0.0069 | 0.0001 / 0.0000 | -0.0027 / -0.0023 | —
Recommended | 1 | 0 / 0 | Need | 0.0070 / 0.0062 | 0.0071 / 0.0063 | 0.0000 / 0.0000 | -0.0033 / -0.0029 | —
Recommended | 1 | 0 / 0 | Demand | 0.0066 / 0.0059 | 0.0067 / 0.0059 | 0.0000 / 0.0000 | -0.0037 / -0.0033 | —
Recommended | 1 | 0 / 0 | Full | 0.0056 / 0.0051 | 0.0056 / 0.0051 | 0.0000 / 0.0000 | -0.0047 / -0.0041 | —

Target | Model | Below 5% | 5 to <20% | 20 to <50% | 50% or higher | Mean absolute bin gap
---|---|---|---|---|---|---
any | Current | 1067 / 1.3% / 0.8% | 98 / 9.4% / 1.0% | 21 / 32.5% / 4.8% | 3 / 55.1% / 0.0% | 1.72%
any | Full | 1142 / 0.9% / 0.8% | 45 / 8.8% / 2.2% | 2 / 27.8% / 50.0% | — | 0.40%
ahead | Current | 1107 / 0.9% / 0.7% | 68 / 9.1% / 1.5% | 13 / 32.5% / 7.7% | 1 / 53.9% / 0.0% | 0.94%
ahead | Full | 1160 / 0.6% / 0.7% | 28 / 7.6% / 3.6% | 1 / 24.7% / 100.0% | — | 0.21%

Full versus | Log loss change | Brier change | Worse periods by log loss
---|---|---|---
Current | -0.0150 / -0.0097 | -0.0030 / -0.0017 | 0 / 0
Own | -0.0051 / -0.0046 | -0.0003 / -0.0003 | 1 / 1
Priority | -0.0051 / -0.0046 | -0.0003 / -0.0003 | 1 / 1
Activity | -0.0051 / -0.0046 | -0.0003 / -0.0003 | 1 / 1
Need | -0.0049 / -0.0044 | -0.0003 / -0.0003 | 1 / 1
Demand | -0.0001 / -0.0001 | -0.0000 / -0.0000 | 2 / 4

### YAHOO archive

**Next**

Week | Pool | Own pickups | Missing | Missing weekly forecast | Paired
---|---|---|---|---|---
10 | 100 | 2 | 21 | 2 | 77
11 | 100 | 1 | 7 | 5 | 92
12 | 100 | 1 | 18 | 2 | 81
13 | 100 | 1 | 10 | 2 | 89
14 | 100 | 1 | 3 | 1 | 96
All | 500 | 6 | 59 | 12 | 435

Period | N | Events | Model | Mean odds | Log loss | Brier | Log loss change | Worse periods
---|---|---|---|---|---|---|---|---
10 | 77 | 12 / 9 | Current | 0.0993 / 0.0842 | 0.4269 / 0.3624 | 0.1294 / 0.1039 | 0.0000 / 0.0000 | —
10 | 77 | 12 / 9 | Own | 0.0941 / 0.0797 | 0.4287 / 0.3645 | 0.1296 / 0.1043 | 0.0019 / 0.0021 | —
10 | 77 | 12 / 9 | Priority | 0.0928 / 0.0764 | 0.4297 / 0.3662 | 0.1298 / 0.1045 | 0.0029 / 0.0038 | —
10 | 77 | 12 / 9 | Activity | 0.0958 / 0.0804 | 0.4276 / 0.3641 | 0.1293 / 0.1043 | 0.0007 / 0.0017 | —
10 | 77 | 12 / 9 | Need | 0.0953 / 0.0809 | 0.4274 / 0.3650 | 0.1291 / 0.1044 | 0.0005 / 0.0027 | —
10 | 77 | 12 / 9 | Demand | 0.0949 / 0.0803 | 0.4263 / 0.3630 | 0.1292 / 0.1036 | -0.0005 / 0.0006 | —
10 | 77 | 12 / 9 | Full | 0.0969 / 0.0794 | 0.4247 / 0.3647 | 0.1287 / 0.1038 | -0.0022 / 0.0023 | —
11 | 92 | 9 / 8 | Current | 0.0978 / 0.0842 | 0.2876 / 0.2618 | 0.0805 / 0.0723 | 0.0000 / 0.0000 | —
11 | 92 | 9 / 8 | Own | 0.1123 / 0.0951 | 0.2770 / 0.2508 | 0.0758 / 0.0681 | -0.0106 / -0.0111 | —
11 | 92 | 9 / 8 | Priority | 0.1113 / 0.0916 | 0.2768 / 0.2507 | 0.0759 / 0.0684 | -0.0108 / -0.0112 | —
11 | 92 | 9 / 8 | Activity | 0.1117 / 0.0947 | 0.2768 / 0.2507 | 0.0758 / 0.0681 | -0.0107 / -0.0112 | —
11 | 92 | 9 / 8 | Need | 0.1188 / 0.1011 | 0.2780 / 0.2531 | 0.0758 / 0.0684 | -0.0095 / -0.0087 | —
11 | 92 | 9 / 8 | Demand | 0.1100 / 0.0931 | 0.2661 / 0.2388 | 0.0744 / 0.0666 | -0.0214 / -0.0230 | —
11 | 92 | 9 / 8 | Full | 0.1139 / 0.0948 | 0.2650 / 0.2393 | 0.0739 / 0.0666 | -0.0226 / -0.0226 | —
12 | 81 | 7 / 2 | Current | 0.0704 / 0.0254 | 0.2917 / 0.1119 | 0.0785 / 0.0239 | 0.0000 / 0.0000 | —
12 | 81 | 7 / 2 | Own | 0.1071 / 0.0412 | 0.2925 / 0.1136 | 0.0793 / 0.0240 | 0.0008 / 0.0017 | —
12 | 81 | 7 / 2 | Priority | 0.1074 / 0.0368 | 0.2925 / 0.1119 | 0.0793 / 0.0238 | 0.0008 / 0.0000 | —
12 | 81 | 7 / 2 | Activity | 0.1066 / 0.0416 | 0.2924 / 0.1138 | 0.0793 / 0.0240 | 0.0007 / 0.0019 | —
12 | 81 | 7 / 2 | Need | 0.1011 / 0.0387 | 0.2907 / 0.1116 | 0.0784 / 0.0236 | -0.0010 / -0.0003 | —
12 | 81 | 7 / 2 | Demand | 0.1030 / 0.0396 | 0.3016 / 0.1105 | 0.0823 / 0.0238 | 0.0099 / -0.0013 | —
12 | 81 | 7 / 2 | Full | 0.0967 / 0.0338 | 0.3004 / 0.1082 | 0.0814 / 0.0235 | 0.0087 / -0.0037 | —
13 | 89 | 19 / 4 | Current | 0.0778 / 0.0162 | 0.5792 / 0.1947 | 0.1810 / 0.0435 | 0.0000 / 0.0000 | —
13 | 89 | 19 / 4 | Own | 0.1280 / 0.0295 | 0.5118 / 0.1793 | 0.1675 / 0.0427 | -0.0674 / -0.0154 | —
13 | 89 | 19 / 4 | Priority | 0.1287 / 0.0253 | 0.5112 / 0.1821 | 0.1673 / 0.0429 | -0.0679 / -0.0126 | —
13 | 89 | 19 / 4 | Activity | 0.1284 / 0.0302 | 0.5115 / 0.1790 | 0.1674 / 0.0427 | -0.0677 / -0.0157 | —
13 | 89 | 19 / 4 | Need | 0.1418 / 0.0328 | 0.5019 / 0.1705 | 0.1647 / 0.0423 | -0.0772 / -0.0241 | —
13 | 89 | 19 / 4 | Demand | 0.1141 / 0.0263 | 0.4922 / 0.1798 | 0.1598 / 0.0428 | -0.0870 / -0.0149 | —
13 | 89 | 19 / 4 | Full | 0.1291 / 0.0259 | 0.4781 / 0.1728 | 0.1554 / 0.0425 | -0.1011 / -0.0219 | —
14 | 96 | 6 / 3 | Current | 0.0765 / 0.0476 | 0.2120 / 0.1333 | 0.0540 / 0.0294 | 0.0000 / 0.0000 | —
14 | 96 | 6 / 3 | Own | 0.1407 / 0.0866 | 0.2332 / 0.1538 | 0.0580 / 0.0332 | 0.0212 / 0.0205 | —
14 | 96 | 6 / 3 | Priority | 0.1400 / 0.0769 | 0.2327 / 0.1469 | 0.0579 / 0.0318 | 0.0207 / 0.0136 | —
14 | 96 | 6 / 3 | Activity | 0.1303 / 0.0832 | 0.2259 / 0.1513 | 0.0561 / 0.0328 | 0.0139 / 0.0180 | —
14 | 96 | 6 / 3 | Need | 0.1335 / 0.0839 | 0.2281 / 0.1474 | 0.0562 / 0.0318 | 0.0161 / 0.0140 | —
14 | 96 | 6 / 3 | Demand | 0.1386 / 0.0853 | 0.2418 / 0.1564 | 0.0642 / 0.0352 | 0.0298 / 0.0231 | —
14 | 96 | 6 / 3 | Full | 0.1149 / 0.0682 | 0.2252 / 0.1402 | 0.0582 / 0.0316 | 0.0132 / 0.0069 | —
All | 435 | 53 / 26 | Current | 0.0842 / 0.0513 | 0.3560 / 0.2096 | 0.1035 / 0.0535 | 0.0000 / 0.0000 | —
All | 435 | 53 / 26 | Own | 0.1176 / 0.0670 | 0.3451 / 0.2093 | 0.1008 / 0.0534 | -0.0109 / -0.0003 | 3 / 3
All | 435 | 53 / 26 | Priority | 0.1172 / 0.0619 | 0.3450 / 0.2083 | 0.1008 / 0.0532 | -0.0109 / -0.0013 | 3 / 3
All | 435 | 53 / 26 | Activity | 0.1154 / 0.0665 | 0.3432 / 0.2087 | 0.1003 / 0.0533 | -0.0128 / -0.0009 | 3 / 3
All | 435 | 53 / 26 | Need | 0.1193 / 0.0681 | 0.3416 / 0.2063 | 0.0996 / 0.0530 | -0.0144 / -0.0033 | 2 / 2
All | 435 | 53 / 26 | Demand | 0.1132 / 0.0655 | 0.3420 / 0.2066 | 0.1008 / 0.0534 | -0.0140 / -0.0030 | 2 / 2
All | 435 | 53 / 26 | Full | 0.1110 / 0.0608 | 0.3347 / 0.2016 | 0.0982 / 0.0525 | -0.0213 / -0.0080 | 2 / 2
Top ten | 38 | 7 / 5 | Current | 0.1127 / 0.0742 | 0.4531 / 0.3251 | 0.1450 / 0.1034 | 0.0000 / 0.0000 | —
Top ten | 38 | 7 / 5 | Own | 0.1721 / 0.1049 | 0.4530 / 0.3331 | 0.1459 / 0.1025 | -0.0001 / 0.0080 | —
Top ten | 38 | 7 / 5 | Priority | 0.1713 / 0.0975 | 0.4534 / 0.3303 | 0.1460 / 0.1020 | 0.0002 / 0.0052 | —
Top ten | 38 | 7 / 5 | Activity | 0.1692 / 0.1043 | 0.4481 / 0.3322 | 0.1442 / 0.1023 | -0.0050 / 0.0070 | —
Top ten | 38 | 7 / 5 | Need | 0.1629 / 0.1018 | 0.4423 / 0.3304 | 0.1420 / 0.1019 | -0.0108 / 0.0052 | —
Top ten | 38 | 7 / 5 | Demand | 0.2537 / 0.1531 | 0.4837 / 0.3389 | 0.1584 / 0.1039 | 0.0306 / 0.0138 | —
Top ten | 38 | 7 / 5 | Full | 0.2403 / 0.1413 | 0.4574 / 0.3273 | 0.1467 / 0.1004 | 0.0042 / 0.0022 | —
Recommended | 2 | 0 / 0 | Current | 0.1385 / 0.0874 | 0.1507 / 0.0921 | 0.0217 / 0.0087 | 0.0000 / 0.0000 | —
Recommended | 2 | 0 / 0 | Own | 0.3596 / 0.2213 | 0.4887 / 0.2608 | 0.1632 / 0.0618 | 0.3380 / 0.1687 | —
Recommended | 2 | 0 / 0 | Priority | 0.3582 / 0.1967 | 0.4862 / 0.2269 | 0.1620 / 0.0488 | 0.3354 / 0.1348 | —
Recommended | 2 | 0 / 0 | Activity | 0.3406 / 0.2175 | 0.4546 / 0.2560 | 0.1480 / 0.0604 | 0.3039 / 0.1639 | —
Recommended | 2 | 0 / 0 | Need | 0.3222 / 0.2121 | 0.4227 / 0.2490 | 0.1338 / 0.0580 | 0.2720 / 0.1569 | —
Recommended | 2 | 0 / 0 | Demand | 0.5655 / 0.3480 | 0.8489 / 0.4303 | 0.3255 / 0.1233 | 0.6982 / 0.3382 | —
Recommended | 2 | 0 / 0 | Full | 0.4834 / 0.3006 | 0.6698 / 0.3595 | 0.2386 / 0.0923 | 0.5191 / 0.2674 | —

Target | Model | Below 5% | 5 to <20% | 20 to <50% | 50% or higher | Mean absolute bin gap
---|---|---|---|---|---|---
any | Current | — | 428 / 8.2% / 11.2% | 7 / 23.9% / 71.4% | — | 3.77%
any | Full | 27 / 4.4% / 0.0% | 363 / 9.0% / 9.6% | 41 / 29.9% / 39.0% | 4 / 55.2% / 50.0% | 1.73%
ahead | Current | 246 / 2.6% / 3.3% | 187 / 8.2% / 9.1% | 2 / 23.5% / 50.0% | — | 0.85%
ahead | Full | 226 / 2.8% / 3.1% | 193 / 8.2% / 8.3% | 16 / 27.0% / 18.8% | — | 0.51%

Full versus | Log loss change | Brier change | Worse periods by log loss
---|---|---|---
Current | -0.0213 / -0.0080 | -0.0053 / -0.0010 | 2 / 2
Own | -0.0104 / -0.0077 | -0.0026 / -0.0009 | 1 / 1
Priority | -0.0104 / -0.0067 | -0.0026 / -0.0007 | 1 / 0
Activity | -0.0085 / -0.0071 | -0.0021 / -0.0008 | 1 / 1
Need | -0.0069 / -0.0047 | -0.0014 / -0.0005 | 1 / 1
Demand | -0.0073 / -0.0051 | -0.0026 / -0.0009 | 0 / 2

**Wednesday**

Week | Pool | Own pickups | Missing | Missing weekly forecast | Paired
---|---|---|---|---|---
10 | 100 | 0 | 0 | 2 | 100
11 | 100 | 1 | 1 | 5 | 98
12 | 100 | 0 | 1 | 2 | 99
13 | 100 | 1 | 1 | 2 | 98
14 | 100 | 0 | 0 | 1 | 100
15 | 100 | 0 | 0 | 1 | 100
All | 600 | 2 | 3 | 13 | 595

Period | N | Events | Model | Mean odds | Log loss | Brier | Log loss change | Worse periods
---|---|---|---|---|---|---|---|---
10 | 100 | 0 / 0 | Current | 0.0988 / 0.0838 | 0.1047 / 0.0880 | 0.0107 / 0.0077 | 0.0000 / 0.0000 | —
10 | 100 | 0 / 0 | Own | 0.0207 / 0.0175 | 0.0209 / 0.0176 | 0.0004 / 0.0003 | -0.0838 / -0.0703 | —
10 | 100 | 0 / 0 | Priority | 0.0205 / 0.0170 | 0.0207 / 0.0172 | 0.0004 / 0.0003 | -0.0840 / -0.0708 | —
10 | 100 | 0 / 0 | Activity | 0.0258 / 0.0199 | 0.0262 / 0.0201 | 0.0007 / 0.0004 | -0.0785 / -0.0678 | —
10 | 100 | 0 / 0 | Need | 0.0210 / 0.0178 | 0.0213 / 0.0180 | 0.0005 / 0.0003 | -0.0834 / -0.0700 | —
10 | 100 | 0 / 0 | Demand | 0.0210 / 0.0178 | 0.0213 / 0.0180 | 0.0006 / 0.0004 | -0.0834 / -0.0700 | —
10 | 100 | 0 / 0 | Full | 0.0264 / 0.0200 | 0.0269 / 0.0203 | 0.0009 / 0.0005 | -0.0778 / -0.0677 | —
11 | 98 | 5 / 5 | Current | 0.0972 / 0.0837 | 0.2056 / 0.1991 | 0.0483 / 0.0474 | 0.0000 / 0.0000 | —
11 | 98 | 5 / 5 | Own | 0.0136 / 0.0115 | 0.2249 / 0.2315 | 0.0495 / 0.0497 | 0.0193 / 0.0323 | —
11 | 98 | 5 / 5 | Priority | 0.0135 / 0.0112 | 0.2252 / 0.2325 | 0.0495 / 0.0498 | 0.0196 / 0.0333 | —
11 | 98 | 5 / 5 | Activity | 0.0156 / 0.0122 | 0.2197 / 0.2291 | 0.0493 / 0.0497 | 0.0142 / 0.0299 | —
11 | 98 | 5 / 5 | Need | 0.0143 / 0.0121 | 0.2216 / 0.2293 | 0.0494 / 0.0497 | 0.0160 / 0.0301 | —
11 | 98 | 5 / 5 | Demand | 0.0135 / 0.0114 | 0.2171 / 0.2237 | 0.0492 / 0.0495 | 0.0115 / 0.0245 | —
11 | 98 | 5 / 5 | Full | 0.0164 / 0.0127 | 0.2081 / 0.2200 | 0.0488 / 0.0494 | 0.0025 / 0.0209 | —
12 | 99 | 3 / 0 | Current | 0.0702 / 0.0253 | 0.1509 / 0.0257 | 0.0311 / 0.0007 | 0.0000 / 0.0000 | —
12 | 99 | 3 / 0 | Own | 0.0227 / 0.0087 | 0.1368 / 0.0088 | 0.0295 / 0.0001 | -0.0141 / -0.0169 | —
12 | 99 | 3 / 0 | Priority | 0.0227 / 0.0083 | 0.1368 / 0.0083 | 0.0295 / 0.0001 | -0.0141 / -0.0173 | —
12 | 99 | 3 / 0 | Activity | 0.0232 / 0.0079 | 0.1367 / 0.0079 | 0.0294 / 0.0001 | -0.0143 / -0.0177 | —
12 | 99 | 3 / 0 | Need | 0.0219 / 0.0084 | 0.1371 / 0.0085 | 0.0295 / 0.0001 | -0.0138 / -0.0172 | —
12 | 99 | 3 / 0 | Demand | 0.0232 / 0.0089 | 0.1413 / 0.0090 | 0.0298 / 0.0001 | -0.0096 / -0.0167 | —
12 | 99 | 3 / 0 | Full | 0.0230 / 0.0078 | 0.1410 / 0.0079 | 0.0298 / 0.0001 | -0.0099 / -0.0178 | —
13 | 98 | 11 / 0 | Current | 0.0772 / 0.0161 | 0.3597 / 0.0163 | 0.1017 / 0.0003 | 0.0000 / 0.0000 | —
13 | 98 | 11 / 0 | Own | 0.0272 / 0.0063 | 0.4312 / 0.0063 | 0.1071 / 0.0000 | 0.0715 / -0.0100 | —
13 | 98 | 11 / 0 | Priority | 0.0273 / 0.0056 | 0.4308 / 0.0056 | 0.1070 / 0.0000 | 0.0711 / -0.0106 | —
13 | 98 | 11 / 0 | Activity | 0.0264 / 0.0044 | 0.4337 / 0.0045 | 0.1072 / 0.0000 | 0.0740 / -0.0118 | —
13 | 98 | 11 / 0 | Need | 0.0287 / 0.0066 | 0.4281 / 0.0067 | 0.1069 / 0.0001 | 0.0684 / -0.0096 | —
13 | 98 | 11 / 0 | Demand | 0.0255 / 0.0059 | 0.4051 / 0.0059 | 0.1044 / 0.0000 | 0.0454 / -0.0104 | —
13 | 98 | 11 / 0 | Full | 0.0260 / 0.0041 | 0.4056 / 0.0041 | 0.1045 / 0.0000 | 0.0459 / -0.0121 | —
14 | 100 | 3 / 1 | Current | 0.0760 / 0.0473 | 0.1326 / 0.0677 | 0.0269 / 0.0101 | 0.0000 / 0.0000 | —
14 | 100 | 3 / 1 | Own | 0.0417 / 0.0256 | 0.1146 / 0.0513 | 0.0262 / 0.0093 | -0.0180 / -0.0164 | —
14 | 100 | 3 / 1 | Priority | 0.0414 / 0.0225 | 0.1145 / 0.0495 | 0.0263 / 0.0093 | -0.0181 / -0.0182 | —
14 | 100 | 3 / 1 | Activity | 0.0495 / 0.0283 | 0.1174 / 0.0531 | 0.0261 / 0.0094 | -0.0151 / -0.0146 | —
14 | 100 | 3 / 1 | Need | 0.0401 / 0.0251 | 0.1122 / 0.0487 | 0.0256 / 0.0090 | -0.0204 / -0.0190 | —
14 | 100 | 3 / 1 | Demand | 0.0453 / 0.0279 | 0.1247 / 0.0511 | 0.0300 / 0.0100 | -0.0079 / -0.0167 | —
14 | 100 | 3 / 1 | Full | 0.0484 / 0.0262 | 0.1231 / 0.0477 | 0.0291 / 0.0094 | -0.0095 / -0.0201 | —
15 | 100 | 1 / 1 | Current | 0.0372 / 0.0372 | 0.0727 / 0.0727 | 0.0110 / 0.0110 | 0.0000 / 0.0000 | —
15 | 100 | 1 / 1 | Own | 0.0402 / 0.0402 | 0.0763 / 0.0763 | 0.0115 / 0.0115 | 0.0036 / 0.0036 | —
15 | 100 | 1 / 1 | Priority | 0.0392 / 0.0392 | 0.0756 / 0.0756 | 0.0115 / 0.0115 | 0.0029 / 0.0029 | —
15 | 100 | 1 / 1 | Activity | 0.0376 / 0.0376 | 0.0742 / 0.0742 | 0.0113 / 0.0113 | 0.0015 / 0.0015 | —
15 | 100 | 1 / 1 | Need | 0.0363 / 0.0363 | 0.0748 / 0.0748 | 0.0113 / 0.0113 | 0.0021 / 0.0021 | —
15 | 100 | 1 / 1 | Demand | 0.0396 / 0.0396 | 0.0789 / 0.0789 | 0.0124 / 0.0124 | 0.0062 / 0.0062 | —
15 | 100 | 1 / 1 | Full | 0.0332 / 0.0332 | 0.0759 / 0.0759 | 0.0116 / 0.0116 | 0.0032 / 0.0032 | —
All | 595 | 23 / 7 | Current | 0.0760 / 0.0489 | 0.1703 / 0.0781 | 0.0381 / 0.0128 | 0.0000 / 0.0000 | —
All | 595 | 23 / 7 | Own | 0.0277 / 0.0184 | 0.1664 / 0.0650 | 0.0371 / 0.0118 | -0.0039 / -0.0131 | 3 / 2
All | 595 | 23 / 7 | Priority | 0.0275 / 0.0174 | 0.1662 / 0.0645 | 0.0371 / 0.0118 | -0.0041 / -0.0136 | 3 / 2
All | 595 | 23 / 7 | Activity | 0.0297 / 0.0185 | 0.1670 / 0.0646 | 0.0371 / 0.0117 | -0.0033 / -0.0136 | 3 / 2
All | 595 | 23 / 7 | Need | 0.0271 / 0.0178 | 0.1648 / 0.0641 | 0.0369 / 0.0117 | -0.0055 / -0.0141 | 3 / 2
All | 595 | 23 / 7 | Demand | 0.0281 / 0.0187 | 0.1638 / 0.0642 | 0.0375 / 0.0120 | -0.0065 / -0.0140 | 3 / 2
All | 595 | 23 / 7 | Full | 0.0290 / 0.0174 | 0.1625 / 0.0624 | 0.0372 / 0.0118 | -0.0078 / -0.0157 | 3 / 2
Top ten | 59 | 3 / 1 | Current | 0.1001 / 0.0676 | 0.2192 / 0.1095 | 0.0528 / 0.0205 | 0.0000 / 0.0000 | —
Top ten | 59 | 3 / 1 | Own | 0.0376 / 0.0264 | 0.2242 / 0.1010 | 0.0501 / 0.0179 | 0.0049 / -0.0085 | —
Top ten | 59 | 3 / 1 | Priority | 0.0372 / 0.0251 | 0.2237 / 0.1001 | 0.0501 / 0.0178 | 0.0045 / -0.0094 | —
Top ten | 59 | 3 / 1 | Activity | 0.0399 / 0.0263 | 0.2252 / 0.0998 | 0.0503 / 0.0178 | 0.0060 / -0.0097 | —
Top ten | 59 | 3 / 1 | Need | 0.0335 / 0.0232 | 0.2196 / 0.0976 | 0.0496 / 0.0175 | 0.0004 / -0.0119 | —
Top ten | 59 | 3 / 1 | Demand | 0.0781 / 0.0520 | 0.2262 / 0.1172 | 0.0558 / 0.0222 | 0.0069 / 0.0077 | —
Top ten | 59 | 3 / 1 | Full | 0.0755 / 0.0458 | 0.2222 / 0.1091 | 0.0547 / 0.0204 | 0.0029 / -0.0004 | —
Recommended | 5 | 0 / 0 | Current | 0.0803 / 0.0599 | 0.0858 / 0.0623 | 0.0097 / 0.0046 | 0.0000 / 0.0000 | —
Recommended | 5 | 0 / 0 | Own | 0.0593 / 0.0471 | 0.0616 / 0.0484 | 0.0043 / 0.0025 | -0.0242 / -0.0140 | —
Recommended | 5 | 0 / 0 | Priority | 0.0584 / 0.0440 | 0.0606 / 0.0452 | 0.0042 / 0.0022 | -0.0252 / -0.0172 | —
Recommended | 5 | 0 / 0 | Activity | 0.0630 / 0.0470 | 0.0658 / 0.0483 | 0.0052 / 0.0025 | -0.0200 / -0.0140 | —
Recommended | 5 | 0 / 0 | Need | 0.0531 / 0.0433 | 0.0548 / 0.0444 | 0.0033 / 0.0020 | -0.0310 / -0.0179 | —
Recommended | 5 | 0 / 0 | Demand | 0.1560 / 0.1058 | 0.2012 / 0.1202 | 0.0586 / 0.0229 | 0.1154 / 0.0579 | —
Recommended | 5 | 0 / 0 | Full | 0.1515 / 0.0935 | 0.1940 / 0.1041 | 0.0560 / 0.0176 | 0.1082 / 0.0418 | —

Target | Model | Below 5% | 5 to <20% | 20 to <50% | 50% or higher | Mean absolute bin gap
---|---|---|---|---|---|---
any | Current | 87 / 3.2% / 1.1% | 500 / 8.1% / 3.8% | 8 / 23.7% / 37.5% | — | 4.11%
any | Full | 536 / 2.2% / 3.4% | 56 / 7.9% / 7.1% | 2 / 21.2% / 50.0% | 1 / 50.6% / 0.0% | 1.28%
ahead | Current | 364 / 2.8% / 0.3% | 229 / 8.1% / 2.2% | 2 / 23.5% / 50.0% | — | 3.89%
ahead | Full | 570 / 1.4% / 1.1% | 23 / 7.6% / 4.3% | 2 / 24.8% / 0.0% | — | 0.56%

Full versus | Log loss change | Brier change | Worse periods by log loss
---|---|---|---
Current | -0.0078 / -0.0157 | -0.0008 / -0.0010 | 3 / 2
Own | -0.0039 / -0.0026 | 0.0001 / 0.0000 | 3 / 1
Priority | -0.0037 / -0.0021 | 0.0001 / 0.0000 | 4 / 2
Activity | -0.0045 / -0.0022 | 0.0001 / 0.0000 | 4 / 2
Need | -0.0023 / -0.0017 | 0.0003 / 0.0001 | 4 / 2
Demand | -0.0013 / -0.0018 | -0.0003 / -0.0002 | 2 / 1

### Replay protocol

Use four training drafts per format and year from 2021–24. For each test season 2022–25, train on all earlier seasons only. The training sample includes every eligible waiver player in Weeks 3, 6, 9 and 12 after mandatory lineup coverage. Clear a separate copy with our optional claims withheld to label demand. Continue those training drafts under the standard upgrade rule. Test in 16 distinct drafts per format and year with one intervention per draft. Seed equals year times 1,000 plus i. Training i runs from 301–304 and test i from 201–216. Use manager i modulo league size, with the test window indexed by i modulo four. Recent activity counts additions last week. Missing market ownership and its movement both contribute zero in replay.

Use the same rolling priority and rival process as the conditional queue study. Start in reverse draft order. Fill holes without spending priority. Each rival seeks at most one discretionary upgrade with the most valuable free agent remaining, requiring an improvement of 1.5 season points per game over a legal nonstarting cut. Successful claims move to the back. Newly released players return next week. The earlier public replay's actual scoring and playoff brackets apply, omitting kickers and defenses. Weekly designations and closing totals may contain evidence revealed after the waiver deadline.

The current title engine screens and independently confirms with 1,200 draws per pass, candidate setting 8, two drops and five shortlisted moves. Choose the highest-gain confirmed plan among three, otherwise the strongest legal ordinary claim, otherwise pass. Compare the original request order to the same ordering function with Own, Demand or Full probabilities. Preserve the add/drop pairings and recheck limits and minimums after each partial success. Play through Week 17. First won counts a successful first request. Plans counts lists with at least two requests. Gained and lost count paired title flips versus Current.

For each test opportunity, predict before observing any discretionary claims. As in training, measure rival acquisitions on an independent copy under a pass. Score the union of recommended players and the top ten by season value, reporting each subset separately. All 318 requests were covered. The baseline uses the generic interest rule on these replay profiles. The simulated rivals deliberately favor the top season values. Learning that behavior makes large gains possible in this environment and limits how much the gains say about live managers.

### ESPN replay

**Plan outcomes**

Season | Arm | Drafts | Plans | Changed | Requests | Landed | First won | Wins | Playoffs | Titles | Gained / lost
---|---|---|---|---|---|---|---|---|---|---|---
2022 | Current | 16 | 10 | 0 | 34 | 27 | 11 | 105 | 9 | 1 | 0 / 0
2022 | Own | 16 | 10 | 6 | 34 | 27 | 8 | 108 | 9 | 1 | 0 / 0
2022 | Demand | 16 | 10 | 7 | 34 | 28 | 8 | 108 | 9 | 1 | 0 / 0
2022 | Full | 16 | 10 | 7 | 34 | 28 | 8 | 108 | 9 | 1 | 0 / 0
2023 | Current | 16 | 11 | 0 | 36 | 20 | 6 | 105 | 10 | 3 | 0 / 0
2023 | Own | 16 | 11 | 5 | 36 | 20 | 5 | 105 | 10 | 3 | 0 / 0
2023 | Demand | 16 | 11 | 7 | 36 | 20 | 3 | 105 | 10 | 3 | 0 / 0
2023 | Full | 16 | 11 | 8 | 36 | 20 | 3 | 105 | 10 | 3 | 0 / 0
2024 | Current | 16 | 14 | 0 | 43 | 28 | 9 | 113 | 9 | 0 | 0 / 0
2024 | Own | 16 | 14 | 9 | 43 | 28 | 9 | 113 | 9 | 0 | 0 / 0
2024 | Demand | 16 | 14 | 12 | 43 | 30 | 8 | 114 | 9 | 0 | 0 / 0
2024 | Full | 16 | 14 | 12 | 43 | 30 | 7 | 114 | 9 | 0 | 0 / 0
2025 | Current | 16 | 12 | 0 | 36 | 30 | 10 | 111 | 9 | 2 | 0 / 0
2025 | Own | 16 | 12 | 9 | 36 | 30 | 9 | 113 | 10 | 2 | 0 / 0
2025 | Demand | 16 | 12 | 11 | 36 | 31 | 8 | 112 | 9 | 2 | 0 / 0
2025 | Full | 16 | 12 | 11 | 36 | 31 | 8 | 112 | 9 | 2 | 0 / 0
All | Current | 64 | 47 | 0 | 149 | 105 | 36 | 434 | 37 | 6 | 0 / 0
All | Own | 64 | 47 | 29 | 149 | 105 | 31 | 439 | 38 | 6 | 0 / 0
All | Demand | 64 | 47 | 37 | 149 | 109 | 27 | 439 | 37 | 6 | 0 / 0
All | Full | 64 | 47 | 38 | 149 | 109 | 26 | 439 | 37 | 6 | 0 / 0

**Replay forecasts**

Period | N | Events | Model | Mean odds | Log loss | Brier | Log loss change | Worse periods
---|---|---|---|---|---|---|---|---
2022 | 178 | 53 / 28 | Current | 0.4944 / 0.3007 | 0.8485 / 0.5199 | 0.2891 / 0.1731 | 0.0000 / 0.0000 | —
2022 | 178 | 53 / 28 | Own | 0.0073 / 0.0038 | 1.4718 / 0.8334 | 0.2935 / 0.1556 | 0.6232 / 0.3135 | —
2022 | 178 | 53 / 28 | Priority | 0.0073 / 0.0041 | 1.4712 / 0.8231 | 0.2935 / 0.1555 | 0.6227 / 0.3031 | —
2022 | 178 | 53 / 28 | Activity | 0.0072 / 0.0038 | 1.4780 / 0.8352 | 0.2936 / 0.1556 | 0.6294 / 0.3152 | —
2022 | 178 | 53 / 28 | Need | 0.0072 / 0.0038 | 1.4702 / 0.8324 | 0.2935 / 0.1556 | 0.6216 / 0.3125 | —
2022 | 178 | 53 / 28 | Demand | 0.1687 / 0.0892 | 0.3597 / 0.2391 | 0.1217 / 0.0801 | -0.4888 / -0.2808 | —
2022 | 178 | 53 / 28 | Full | 0.1736 / 0.0987 | 0.3540 / 0.2322 | 0.1191 / 0.0762 | -0.4946 / -0.2877 | —
2023 | 174 | 58 / 34 | Current | 0.5185 / 0.3449 | 0.7647 / 0.4989 | 0.2625 / 0.1698 | 0.0000 / 0.0000 | —
2023 | 174 | 58 / 34 | Own | 0.0091 / 0.0050 | 1.5716 / 1.0136 | 0.3273 / 0.1931 | 0.8069 / 0.5147 | —
2023 | 174 | 58 / 34 | Priority | 0.0092 / 0.0054 | 1.5705 / 0.9990 | 0.3273 / 0.1929 | 0.8057 / 0.5001 | —
2023 | 174 | 58 / 34 | Activity | 0.0092 / 0.0051 | 1.5708 / 1.0110 | 0.3273 / 0.1931 | 0.8061 / 0.5121 | —
2023 | 174 | 58 / 34 | Need | 0.0092 / 0.0051 | 1.5486 / 0.9898 | 0.3268 / 0.1928 | 0.7838 / 0.4909 | —
2023 | 174 | 58 / 34 | Demand | 0.2503 / 0.1405 | 0.2878 / 0.2319 | 0.0916 / 0.0743 | -0.4770 / -0.2670 | —
2023 | 174 | 58 / 34 | Full | 0.2543 / 0.1533 | 0.2789 / 0.2164 | 0.0878 / 0.0677 | -0.4859 / -0.2825 | —
2024 | 175 | 51 / 30 | Current | 0.4987 / 0.3091 | 1.0356 / 0.6685 | 0.3481 / 0.2176 | 0.0000 / 0.0000 | —
2024 | 175 | 51 / 30 | Own | 0.0093 / 0.0049 | 1.3693 / 0.9189 | 0.2861 / 0.1694 | 0.3337 / 0.2505 | —
2024 | 175 | 51 / 30 | Priority | 0.0093 / 0.0052 | 1.3696 / 0.9059 | 0.2861 / 0.1693 | 0.3341 / 0.2374 | —
2024 | 175 | 51 / 30 | Activity | 0.0093 / 0.0050 | 1.3687 / 0.9168 | 0.2861 / 0.1694 | 0.3332 / 0.2484 | —
2024 | 175 | 51 / 30 | Need | 0.0096 / 0.0051 | 1.3651 / 0.9124 | 0.2859 / 0.1693 | 0.3295 / 0.2440 | —
2024 | 175 | 51 / 30 | Demand | 0.2664 / 0.1385 | 0.2487 / 0.2254 | 0.0768 / 0.0729 | -0.7869 / -0.4431 | —
2024 | 175 | 51 / 30 | Full | 0.2659 / 0.1456 | 0.2473 / 0.2169 | 0.0762 / 0.0691 | -0.7883 / -0.4516 | —
2025 | 182 | 44 / 29 | Current | 0.5008 / 0.3643 | 0.9448 / 0.6762 | 0.3197 / 0.2356 | 0.0000 / 0.0000 | —
2025 | 182 | 44 / 29 | Own | 0.0100 / 0.0057 | 1.1208 / 0.8131 | 0.2370 / 0.1573 | 0.1760 / 0.1369 | —
2025 | 182 | 44 / 29 | Priority | 0.0101 / 0.0063 | 1.1193 / 0.7967 | 0.2370 / 0.1571 | 0.1745 / 0.1205 | —
2025 | 182 | 44 / 29 | Activity | 0.0100 / 0.0058 | 1.1215 / 0.8115 | 0.2370 / 0.1573 | 0.1767 / 0.1352 | —
2025 | 182 | 44 / 29 | Need | 0.0101 / 0.0058 | 1.1242 / 0.8098 | 0.2370 / 0.1572 | 0.1794 / 0.1336 | —
2025 | 182 | 44 / 29 | Demand | 0.2748 / 0.1537 | 0.2501 / 0.2118 | 0.0772 / 0.0654 | -0.6947 / -0.4645 | —
2025 | 182 | 44 / 29 | Full | 0.2734 / 0.1691 | 0.2471 / 0.2076 | 0.0760 / 0.0624 | -0.6977 / -0.4686 | —
All | 709 | 206 / 121 | Current | 0.5030 / 0.3300 | 0.8989 / 0.5915 | 0.3050 / 0.1993 | 0.0000 / 0.0000 | —
All | 709 | 206 / 121 | Own | 0.0089 / 0.0049 | 1.3809 / 0.8935 | 0.2855 / 0.1686 | 0.4820 / 0.3020 | 4 / 4
All | 709 | 206 / 121 | Priority | 0.0090 / 0.0053 | 1.3802 / 0.8799 | 0.2855 / 0.1685 | 0.4813 / 0.2884 | 4 / 4
All | 709 | 206 / 121 | Activity | 0.0089 / 0.0049 | 1.3823 / 0.8924 | 0.2855 / 0.1686 | 0.4834 / 0.3008 | 4 / 4
All | 709 | 206 / 121 | Need | 0.0090 / 0.0049 | 1.3747 / 0.8850 | 0.2853 / 0.1685 | 0.4758 / 0.2934 | 4 / 4
All | 709 | 206 / 121 | Demand | 0.2401 / 0.1305 | 0.2865 / 0.2269 | 0.0918 / 0.0731 | -0.6123 / -0.3646 | 0 / 0
All | 709 | 206 / 121 | Full | 0.2418 / 0.1418 | 0.2818 / 0.2182 | 0.0898 / 0.0688 | -0.6171 / -0.3733 | 0 / 0
Top ten | 640 | 206 / 121 | Current | 0.4690 / 0.3044 | 0.7804 / 0.5357 | 0.2634 / 0.1769 | 0.0000 / 0.0000 | —
Top ten | 640 | 206 / 121 | Own | 0.0089 / 0.0048 | 1.5288 / 0.9893 | 0.3162 / 0.1868 | 0.7484 / 0.4537 | —
Top ten | 640 | 206 / 121 | Priority | 0.0089 / 0.0052 | 1.5280 / 0.9742 | 0.3162 / 0.1867 | 0.7476 / 0.4385 | —
Top ten | 640 | 206 / 121 | Activity | 0.0089 / 0.0049 | 1.5303 / 0.9880 | 0.3163 / 0.1868 | 0.7500 / 0.4524 | —
Top ten | 640 | 206 / 121 | Need | 0.0089 / 0.0048 | 1.5217 / 0.9797 | 0.3160 / 0.1867 | 0.7414 / 0.4441 | —
Top ten | 640 | 206 / 121 | Demand | 0.2654 / 0.1443 | 0.3168 / 0.2511 | 0.1017 / 0.0810 | -0.4635 / -0.2845 | —
Top ten | 640 | 206 / 121 | Full | 0.2672 / 0.1567 | 0.3115 / 0.2414 | 0.0994 / 0.0763 | -0.4689 / -0.2943 | —
Recommended | 149 | 45 / 33 | Current | 0.8583 / 0.6224 | 1.5460 / 1.0057 | 0.5183 / 0.3590 | 0.0000 / 0.0000 | —
Recommended | 149 | 45 / 33 | Own | 0.0090 / 0.0051 | 1.4320 / 1.1681 | 0.2967 / 0.2189 | -0.1140 / 0.1624 | —
Recommended | 149 | 45 / 33 | Priority | 0.0090 / 0.0055 | 1.4308 / 1.1501 | 0.2967 / 0.2188 | -0.1152 / 0.1444 | —
Recommended | 149 | 45 / 33 | Activity | 0.0090 / 0.0051 | 1.4330 / 1.1661 | 0.2967 / 0.2189 | -0.1130 / 0.1604 | —
Recommended | 149 | 45 / 33 | Need | 0.0110 / 0.0063 | 1.3645 / 1.1180 | 0.2953 / 0.2183 | -0.1815 / 0.1123 | —
Recommended | 149 | 45 / 33 | Demand | 0.2369 / 0.1393 | 0.1758 / 0.2021 | 0.0556 / 0.0685 | -1.3702 / -0.8035 | —
Recommended | 149 | 45 / 33 | Full | 0.2522 / 0.1577 | 0.1550 / 0.1813 | 0.0472 / 0.0597 | -1.3910 / -0.8244 | —

Target | Model | Below 5% | 5 to <20% | 20 to <50% | 50% or higher | Mean absolute bin gap
---|---|---|---|---|---|---
any | Current | — | 74 / 18.4% / 23.0% | 353 / 31.2% / 25.5% | 282 / 82.6% / 35.1% | 22.20%
any | Full | 274 / 2.3% / 0.4% | 201 / 10.6% / 14.9% | 92 / 33.6% / 52.2% | 142 / 79.6% / 89.4% | 6.37%
ahead | Current | 85 / 1.9% / 3.5% | 247 / 11.8% / 12.1% | 200 / 34.7% / 17.5% | 177 / 75.6% / 29.9% | 16.54%
ahead | Full | 376 / 1.6% / 0.3% | 178 / 10.4% / 8.4% | 87 / 33.1% / 54.0% | 68 / 69.4% / 85.3% | 5.31%

Full versus | Log loss change | Brier change | Worse periods by log loss
---|---|---|---
Current | -0.6171 / -0.3733 | -0.2152 / -0.1304 | 0 / 0
Own | -1.0991 / -0.6753 | -0.1957 / -0.0998 | 0 / 0
Priority | -1.0984 / -0.6617 | -0.1957 / -0.0997 | 0 / 0
Activity | -1.1005 / -0.6741 | -0.1957 / -0.0998 | 0 / 0
Need | -1.0929 / -0.6667 | -0.1955 / -0.0997 | 0 / 0
Demand | -0.0047 / -0.0087 | -0.0020 / -0.0043 | 0 / 0

### YAHOO replay

**Plan outcomes**

Season | Arm | Drafts | Plans | Changed | Requests | Landed | First won | Wins | Playoffs | Titles | Gained / lost
---|---|---|---|---|---|---|---|---|---|---|---
2022 | Current | 16 | 14 | 0 | 43 | 33 | 11 | 115 | 7 | 2 | 0 / 0
2022 | Own | 16 | 14 | 10 | 43 | 33 | 12 | 115 | 7 | 2 | 0 / 0
2022 | Demand | 16 | 14 | 11 | 43 | 33 | 10 | 115 | 7 | 2 | 0 / 0
2022 | Full | 16 | 14 | 11 | 43 | 33 | 10 | 115 | 7 | 2 | 0 / 0
2023 | Current | 16 | 13 | 0 | 39 | 27 | 6 | 116 | 8 | 1 | 0 / 0
2023 | Own | 16 | 13 | 9 | 39 | 28 | 6 | 117 | 8 | 1 | 0 / 0
2023 | Demand | 16 | 13 | 9 | 39 | 27 | 4 | 113 | 7 | 1 | 0 / 0
2023 | Full | 16 | 13 | 8 | 39 | 26 | 4 | 112 | 7 | 1 | 0 / 0
2024 | Current | 16 | 14 | 0 | 43 | 28 | 9 | 130 | 12 | 1 | 0 / 0
2024 | Own | 16 | 14 | 9 | 43 | 31 | 8 | 131 | 12 | 1 | 0 / 0
2024 | Demand | 16 | 14 | 8 | 43 | 30 | 5 | 131 | 12 | 1 | 0 / 0
2024 | Full | 16 | 14 | 8 | 43 | 30 | 5 | 131 | 12 | 1 | 0 / 0
2025 | Current | 16 | 14 | 0 | 44 | 41 | 14 | 106 | 7 | 0 | 0 / 0
2025 | Own | 16 | 14 | 10 | 44 | 39 | 13 | 106 | 7 | 0 | 0 / 0
2025 | Demand | 16 | 14 | 11 | 44 | 40 | 14 | 107 | 7 | 0 | 0 / 0
2025 | Full | 16 | 14 | 12 | 44 | 39 | 14 | 107 | 7 | 0 | 0 / 0
All | Current | 64 | 55 | 0 | 169 | 129 | 40 | 467 | 34 | 4 | 0 / 0
All | Own | 64 | 55 | 38 | 169 | 131 | 39 | 469 | 34 | 4 | 0 / 0
All | Demand | 64 | 55 | 39 | 169 | 130 | 33 | 466 | 33 | 4 | 0 / 0
All | Full | 64 | 55 | 39 | 169 | 128 | 33 | 465 | 33 | 4 | 0 / 0

**Replay forecasts**

Period | N | Events | Model | Mean odds | Log loss | Brier | Log loss change | Worse periods
---|---|---|---|---|---|---|---|---
2022 | 174 | 73 / 41 | Current | 0.6869 / 0.4948 | 1.3112 / 0.8850 | 0.3780 / 0.2924 | 0.0000 / 0.0000 | —
2022 | 174 | 73 / 41 | Own | 0.0133 / 0.0074 | 1.8195 / 1.1426 | 0.4085 / 0.2316 | 0.5084 / 0.2576 | —
2022 | 174 | 73 / 41 | Priority | 0.0133 / 0.0077 | 1.8194 / 1.1334 | 0.4085 / 0.2315 | 0.5082 / 0.2483 | —
2022 | 174 | 73 / 41 | Activity | 0.0133 / 0.0074 | 1.8226 / 1.1425 | 0.4086 / 0.2316 | 0.5115 / 0.2574 | —
2022 | 174 | 73 / 41 | Need | 0.0137 / 0.0076 | 1.8085 / 1.1350 | 0.4082 / 0.2315 | 0.4973 / 0.2500 | —
2022 | 174 | 73 / 41 | Demand | 0.2645 / 0.1489 | 0.6427 / 0.3466 | 0.1805 / 0.1065 | -0.6685 / -0.5384 | —
2022 | 174 | 73 / 41 | Full | 0.2666 / 0.1560 | 0.6422 / 0.3387 | 0.1806 / 0.1029 | -0.6689 / -0.5464 | —
2023 | 181 | 61 / 33 | Current | 0.5606 / 0.3465 | 1.1976 / 0.6631 | 0.3452 / 0.2131 | 0.0000 / 0.0000 | —
2023 | 181 | 61 / 33 | Own | 0.0147 / 0.0074 | 1.4312 / 0.8693 | 0.3273 / 0.1788 | 0.2336 / 0.2062 | —
2023 | 181 | 61 / 33 | Priority | 0.0147 / 0.0079 | 1.4312 / 0.8571 | 0.3273 / 0.1786 | 0.2336 / 0.1940 | —
2023 | 181 | 61 / 33 | Activity | 0.0150 / 0.0073 | 1.4261 / 0.8731 | 0.3271 / 0.1788 | 0.2285 / 0.2099 | —
2023 | 181 | 61 / 33 | Need | 0.0147 / 0.0074 | 1.4474 / 0.8686 | 0.3277 / 0.1788 | 0.2498 / 0.2055 | —
2023 | 181 | 61 / 33 | Demand | 0.3088 / 0.1537 | 0.2345 / 0.2009 | 0.0670 / 0.0602 | -0.9630 / -0.4622 | —
2023 | 181 | 61 / 33 | Full | 0.3083 / 0.1582 | 0.2365 / 0.1956 | 0.0678 / 0.0581 | -0.9611 / -0.4675 | —
2024 | 182 | 75 / 33 | Current | 0.5989 / 0.3719 | 1.2045 / 0.8431 | 0.3644 / 0.2678 | 0.0000 / 0.0000 | —
2024 | 182 | 75 / 33 | Own | 0.0144 / 0.0075 | 1.7553 / 0.8652 | 0.4004 / 0.1778 | 0.5508 / 0.0221 | —
2024 | 182 | 75 / 33 | Priority | 0.0144 / 0.0079 | 1.7554 / 0.8553 | 0.4004 / 0.1777 | 0.5509 / 0.0122 | —
2024 | 182 | 75 / 33 | Activity | 0.0145 / 0.0074 | 1.7535 / 0.8674 | 0.4004 / 0.1779 | 0.5490 / 0.0243 | —
2024 | 182 | 75 / 33 | Need | 0.0151 / 0.0077 | 1.7480 / 0.8722 | 0.3999 / 0.1780 | 0.5435 / 0.0291 | —
2024 | 182 | 75 / 33 | Demand | 0.3047 / 0.1557 | 0.4469 / 0.2129 | 0.1391 / 0.0659 | -0.7575 / -0.6302 | —
2024 | 182 | 75 / 33 | Full | 0.3063 / 0.1572 | 0.4280 / 0.2147 | 0.1360 / 0.0667 | -0.7765 / -0.6284 | —
2025 | 194 | 66 / 42 | Current | 0.6612 / 0.4861 | 1.1740 / 0.8347 | 0.3611 / 0.2880 | 0.0000 / 0.0000 | —
2025 | 194 | 66 / 42 | Own | 0.0150 / 0.0090 | 1.4394 / 1.0122 | 0.3302 / 0.2122 | 0.2654 / 0.1775 | —
2025 | 194 | 66 / 42 | Priority | 0.0150 / 0.0097 | 1.4377 / 0.9965 | 0.3302 / 0.2119 | 0.2637 / 0.1618 | —
2025 | 194 | 66 / 42 | Activity | 0.0150 / 0.0090 | 1.4374 / 1.0121 | 0.3302 / 0.2122 | 0.2634 / 0.1774 | —
2025 | 194 | 66 / 42 | Need | 0.0153 / 0.0091 | 1.4369 / 1.0110 | 0.3301 / 0.2121 | 0.2629 / 0.1764 | —
2025 | 194 | 66 / 42 | Demand | 0.3621 / 0.2182 | 0.2585 / 0.2333 | 0.0793 / 0.0687 | -0.9155 / -0.6014 | —
2025 | 194 | 66 / 42 | Full | 0.3625 / 0.2292 | 0.2432 / 0.2346 | 0.0732 / 0.0686 | -0.9308 / -0.6001 | —
All | 731 | 275 / 149 | Current | 0.6269 / 0.4252 | 1.2201 / 0.8063 | 0.3620 / 0.2655 | 0.0000 / 0.0000 | —
All | 731 | 275 / 149 | Own | 0.0144 / 0.0079 | 1.6065 / 0.9713 | 0.3656 / 0.2000 | 0.3864 / 0.1650 | 4 / 4
All | 731 | 275 / 149 | Priority | 0.0144 / 0.0083 | 1.6061 / 0.9594 | 0.3656 / 0.1998 | 0.3860 / 0.1531 | 4 / 4
All | 731 | 275 / 149 | Activity | 0.0144 / 0.0078 | 1.6050 / 0.9727 | 0.3656 / 0.2000 | 0.3849 / 0.1664 | 4 / 4
All | 731 | 275 / 149 | Need | 0.0147 / 0.0080 | 1.6054 / 0.9707 | 0.3655 / 0.2000 | 0.3853 / 0.1644 | 4 / 4
All | 731 | 275 / 149 | Demand | 0.3114 / 0.1702 | 0.3909 / 0.2472 | 0.1152 / 0.0749 | -0.8291 / -0.5591 | 0 / 0
All | 731 | 275 / 149 | Full | 0.3123 / 0.1762 | 0.3825 / 0.2448 | 0.1131 / 0.0737 | -0.8376 / -0.5615 | 0 / 0
Top ten | 641 | 275 / 149 | Current | 0.5819 / 0.3815 | 0.9259 / 0.6681 | 0.2864 / 0.2185 | 0.0000 / 0.0000 | —
Top ten | 641 | 275 / 149 | Own | 0.0144 / 0.0079 | 1.8300 / 1.1065 | 0.4169 / 0.2281 | 0.9040 / 0.4384 | —
Top ten | 641 | 275 / 149 | Priority | 0.0144 / 0.0083 | 1.8295 / 1.0929 | 0.4169 / 0.2278 | 0.9036 / 0.4248 | —
Top ten | 641 | 275 / 149 | Activity | 0.0144 / 0.0078 | 1.8283 / 1.1081 | 0.4169 / 0.2281 | 0.9024 / 0.4400 | —
Top ten | 641 | 275 / 149 | Need | 0.0142 / 0.0077 | 1.8282 / 1.1056 | 0.4168 / 0.2280 | 0.9023 / 0.4375 | —
Top ten | 641 | 275 / 149 | Demand | 0.3533 / 0.1931 | 0.4440 / 0.2809 | 0.1314 / 0.0854 | -0.4819 / -0.3872 | —
Top ten | 641 | 275 / 149 | Full | 0.3538 / 0.1997 | 0.4339 / 0.2778 | 0.1289 / 0.0840 | -0.4920 / -0.3903 | —
Recommended | 169 | 34 / 23 | Current | 0.9492 / 0.7388 | 2.7472 / 1.5842 | 0.7287 / 0.5232 | 0.0000 / 0.0000 | —
Recommended | 169 | 34 / 23 | Own | 0.0144 / 0.0079 | 0.8671 / 0.6501 | 0.1957 / 0.1335 | -1.8801 / -0.9341 | —
Recommended | 169 | 34 / 23 | Priority | 0.0144 / 0.0084 | 0.8667 / 0.6431 | 0.1956 / 0.1334 | -1.8805 / -0.9411 | —
Recommended | 169 | 34 / 23 | Activity | 0.0144 / 0.0079 | 0.8661 / 0.6515 | 0.1956 / 0.1335 | -1.8811 / -0.9327 | —
Recommended | 169 | 34 / 23 | Need | 0.0180 / 0.0099 | 0.8233 / 0.6269 | 0.1942 / 0.1330 | -1.9239 / -0.9573 | —
Recommended | 169 | 34 / 23 | Demand | 0.1620 / 0.1016 | 0.2229 / 0.1650 | 0.0603 / 0.0463 | -2.5243 / -1.4192 | —
Recommended | 169 | 34 / 23 | Full | 0.1784 / 0.1135 | 0.2099 / 0.1656 | 0.0568 / 0.0462 | -2.5373 / -1.4186 | —

Target | Model | Below 5% | 5 to <20% | 20 to <50% | 50% or higher | Mean absolute bin gap
---|---|---|---|---|---|---
any | Current | — | — | 249 / 31.1% / 28.9% | 482 / 79.0% / 42.1% | 25.07%
any | Full | 204 / 2.2% / 7.4% | 214 / 10.1% / 14.5% | 121 / 34.2% / 42.1% | 192 / 83.8% / 92.7% | 6.39%
ahead | Current | 54 / 1.7% / 1.9% | 159 / 13.8% / 11.9% | 255 / 32.9% / 21.6% | 263 / 77.6% / 28.1% | 22.15%
ahead | Full | 333 / 1.8% / 1.2% | 178 / 10.3% / 3.9% | 137 / 33.3% / 45.3% | 83 / 71.0% / 91.6% | 6.41%

Full versus | Log loss change | Brier change | Worse periods by log loss
---|---|---|---
Current | -0.8376 / -0.5615 | -0.2490 / -0.1918 | 0 / 0
Own | -1.2240 / -0.7265 | -0.2526 / -0.1263 | 0 / 0
Priority | -1.2235 / -0.7146 | -0.2526 / -0.1261 | 0 / 0
Activity | -1.2225 / -0.7279 | -0.2525 / -0.1263 | 0 / 0
Need | -1.2229 / -0.7259 | -0.2524 / -0.1263 | 0 / 0
Demand | -0.0084 / -0.0024 | -0.0022 / -0.0012 | 1 / 2

### Interpretation

Full improved both next-window scores over Current for each ESPN week. Demand alone accounted for most of this gain. Full lost to Demand in two of five weeks on the any-rival target. On Yahoo, Full lost to Current in two of five weeks on each target. For the 38 observed high-value Yahoo targets, Full slightly worsened both next-window log losses. The snapshot outcomes do not establish who would win a contested request.

In replay, Full improved both log losses over Current in all four seasons in each format. It beat Demand less consistently on Yahoo higher-priority acquisitions, with two worse years. In ESPN it secured four more total requests but won ten fewer first requests. In Yahoo it secured one fewer total and seven fewer first requests. Shares of first requests won depend on which players the policy puts first. No model changed a single champion. The primary order test failed. Keep the league fit, generic fallback and existing priority order unchanged.

A future test should preserve the actual pre-waiver recommendations, both displayed probabilities, waiver rank, whether the player was subject to waivers, and the opportunity set at a single timestamp. Link with confirmed transaction types and post-clearance roster evidence where available. Keep this separate from estimates of whether the player survives a full week. Verify on fresh data. Do not treat synthetic managers' exact season-value ranking as a measured law of demand.

### Reproduction

Use experiment commit 235c3933, full Git history through 32e74653, Python 3.11 and the public nflverse caches for the prior-history projections, rosters, injuries and schedules. The original run used the prior ESPN replacement-weekly and Yahoo wire-yahoo-weekly projection files and generated 2021 separately from 2019–21 history. A missing cache is generated below. Only read trusted local pickle files. The archived predictions reproduced byte for byte. Replaying the first draft of 2022 for each format reproduced the probability rows and all outcome values.

```sh
set -e
export STREAMER_CREDIT_FREE=1 OPENBLAS_NUM_THREADS=1
out=$(mktemp -d)
.venv/bin/python scripts/competition_archive.py "$out"
.venv/bin/python scripts/score_competition.py "$out" archive
for profile in espn yahoo
do
    for y in 2021 2022 2023 2024
    do
        cache="$out/$profile-weekly.pkl"
        if [ "$y" = 2021 ]; then cache="$out/$profile-seed.pkl"; fi
        .venv/bin/python scripts/grade_competition.py "$profile" "$y" "$cache" "$out" --train
    done
    for y in 2022 2023 2024 2025
    do
        .venv/bin/python scripts/grade_competition.py "$profile" "$y" "$out/$profile-weekly.pkl" "$out"
    done
done
.venv/bin/python scripts/score_competition.py "$out" replay
.venv/bin/python -m pytest -q tests/test_competition.py
```

## Partial waiver wins and observed competition (17 December 2026)

A manager submits each claim with a particular cut. The final roster can be fine even though winning just the second claim would leave no tight end, or winning two out of three would exceed a position cap. The old display separated the two lists. Now each request shows its own cut. Try the original assignment first, then the other permutations of the priced drops. Keep the first one that passes the single-move safeguards and the roster checks after every possible subset of wins in submission order. Withhold a plan that cannot pass. Retain an alternative only if it works with every other offered choice. The first cut at each step is the default. An alternative's title estimate changes one cut with all pickups successful.

### Replay check

Use the rolling replay from 235c3933 with the same projection caches and four drafts per format and season. Index i runs from 201 through 204, seed 1000 × year + i, manager i modulo league size, week (3,6,9,12) indexed by i modulo 4. Use the usual pre-claim fill and rival clear until that week. At the checkpoint run TitleEngine with 1,200 screening simulations, eight candidates, two drops, same seed, five singles and PlanFinder with confirmation. Count each plan entering the pairing check, including close calls and unsuccessful confirmations before final page checks. Enumerate the product of offered cuts and all nonempty subsets of successful requests. A bad choice violates a position minimum or cap in at least one subset. The single-move checks can exclude further choices.

| Year | Profile | Plans | Default bad | Any bad | Bad choices / total | Kept plans | Bad choices / total after |
|---|---|---:|---:|---:|---:|---:|---:|
|2022|ESPN|9|5|6|56 / 70|9|0 / 57|
|2022|Yahoo|10|3|6|23 / 52|9|0 / 44|
|2023|ESPN|8|4|6|30 / 58|8|0 / 47|
|2023|Yahoo|9|8|9|58 / 59|9|0 / 48|
|2024|ESPN|9|6|8|45 / 69|9|0 / 56|
|2024|Yahoo|7|6|6|41 / 46|6|0 / 37|
|2025|ESPN|7|1|2|10 / 40|7|0 / 33|
|2025|Yahoo|8|4|5|30 / 62|8|0 / 44|
|Total|Both|67|37|48|293 / 456|65|0 / 366|

For the retained plans the ordered targets, default drop set, full-plan title odds and verdict stayed fixed. This tests feasibility in simulated drafts. It gives no estimate of titles gained or how often a manager encountered this problem. No change to the interest fit, title pricing or order rule.

### Actual waiver observations

Run from the repository root in Python 3.11.

```sh
.venv/bin/python scripts/archive_waiver_wire.py
.venv/bin/python scripts/grade_waiver_competition.py
.venv/bin/python -m pytest -q tests/test_waiver_log.py tests/test_waiver_plans.py tests/test_waivers_tonight.py tests/test_hub.py tests/test_yahoo_web.py
```

The first command seeds the wire log once from first-parent history at 57e8300b. The second works offline on results alone. For each of Weeks 8–15, take the latest sync from Tuesday midnight to before 2 a.m. Wednesday ET and first Wednesday sync from 4 a.m. to before 5 p.m. ET. The archive also requires a commit within the window. Next uses the following week's pre-clear observation. Count all positively listed waiver players, including repeated players across weeks. The old lists reached exactly 300 per week on ESPN and 100 on Yahoo, where the waiver query covered offense only. Compare neither raw volume nor rates across these different samples as a measure of league competitiveness. Live lookups now paginate and include separate Yahoo kicker and defense queries. Incomplete or repeating lists leave unconfirmed statuses unknown.

| Profile | Observation | Player-weeks | Rival held | Of those originally ahead | Ours | Listed unowned | Missing |
|---|---|---:|---:|---:|---:|---:|---:|
|ESPN|Wednesday 8–15|2400|39|24|9|2352|0|
|Yahoo|Wednesday 8–15|800|27|7|4|766|3|
|ESPN|Next 8–14|2100|87|49|21|1991|1|
|Yahoo|Next 8–14|700|68|26|11|530|91|

Week 15 next is pending. These are holdings at observation. A pickup may have occurred after clearance, a claim may have been followed by a drop, and an acquisition by us can hide rival interest. No historical odds were invented. A missing listing, absent feed, later priority or our own win cannot establish that nobody competed.

Live sync writes waiver_wire.parquet per profile with player IDs, anonymous team slots, status, priority order and sync time. The ESPN mTransactions2 feed supplies waiver_events.parquet for executed WAIVER and FREEAGENT additions with process dates. Retain only positive evidence, deduplicated across refreshes. Feed coverage may be partial. Yahoo has roster observations only. Neither source establishes losing requests, the number of bidders or order at execution. The order comparison uses priority at the pre-clear observation.

The first live primary pricing within one hour of sync writes waiver_forecasts.parquet for every listed waiver player and additional single or plan targets. It preserves probabilities, verdict, sequence and drops. Skip cached game-day advice and offline builds. Unknown or duplicate ranks preclude the ahead comparison. Grade only positively listed waiver players at the selected pre-clear sync with odds logged before cutoff. The script separates advised targets and compares summed weekly forecasts to next-window rival holdings only where a rival owner or unowned listing is observed. Morning holdings and executed adds are separate diagnostics. No predictive change follows from these counts.

### Playoff-week opponents for every ESPN view (week 15)
The team schedules ESPN returns stop at the regular season, and the sync took only your own box score as a matchup, so in the playoffs every other team's view (`publish.view_as`, which finds the opponent from the schedule) had none: an ESPN league-mate's page showed no week-15 matchup. `espn.build_snapshot` now adds every box-score pairing of the current week to the schedule. The season model reads only regular-season weeks from it, and the scoreboard settle (`settle_lagging_week`) only runs while records still count, so nothing else moves.

## Prospective waiver calibration (17 December 2026)

### Protocol fixed before scoring the recalibration

Check one adjustment to the probabilities the primary team sees. Keep production pricing and claim order fixed. Forecasts for this week target an acquisition over the week. Use rival ownership at the **next pre-waiver observation** as the primary observable proxy. Separately count Wednesday morning holdings and positively identified executed waiver additions. Neither target measures hidden requests. A later free-agent pickup can appear in the primary outcome. An intervening pickup and drop can disappear from it.

- Use one pre-clear batch per league and week from the logged wire, all positions. Select the latest sync with a matching forecast batch from Tuesday midnight to before 2 a.m. Wednesday ET, logged within an hour of sync and before cutoff. Include only positively listed waiver players from that batch. Do not backfill missing players from earlier refreshes. Report advised targets separately. Earlier morning windows, midweek refreshes, free agents and unlogged odds cannot train the adjustment.
- Use the last sync of the following week's Tuesday to Wednesday window. Close the label only after its 2 a.m. ET cutoff. This costs a week of training history but prevents a later Tuesday refresh from changing an earlier fit. Require same league, season and adjacent week. Score a rival holder as one and an explicit free or waiver listing as zero. Exclude our own pickups, ambiguous status, disappearances and unresolved windows. Ahead uses the holder's original priority and requires a valid pre-clear order. No inference from an absent transaction.
- Within each league, fit one intercept shift to the log odds of any rival holding the player. Minimize summed Bernoulli log loss plus twice the squared shift, equivalent to a zero-centered normal prior with standard deviation 0.5. Apply that same shift to both probabilities to preserve ordering and structural zeroes. Refit on expanding, fully closed weeks strictly before each forecast. Require two earlier labeled weeks, ten positives and ten negatives. Use the original probabilities otherwise. The thresholds and shrinkage are design choices.
- Compare on identical player-weeks. Report natural log loss clipped to [0.000001, 0.999999], Brier, observed and expected counts, and calibration by original risk band (0, 1, 5, 10, 25, 50, 100 percent boundaries). Show all cases including fallback and changed predictions alone. A week with no changed predictions cannot supply a win. Require lower pooled loss and no Brier increase for both targets, improvements in multiple weeks, at most one worse exposed week and at most one worse season. Require at least four exposed weeks and twenty positive outcomes across at least three exposed weeks per target. These are minimum evidence checks for review. There is no automatic promotion to the live engine.
- Run a separate, retrospective check on the capped Week 8–15 archive using the same all-position pool, the existing October ownership fit and the December phase rule evaluated with archived playoff odds. These are reconstructions on previously examined data. They never enter the prospective training set, determine a coefficient or authorize deployment. Week 15 has no next-window observation in this archive.

### Decision and scope

**Keep the published probabilities and ordering.** The historical candidate failed in both leagues. ESPN improved both pooled log losses, but both Brier scores worsened and the ahead loss rose in two of four weeks with a change. Yahoo improved pooled any-rival loss and Brier but lost in two weeks. For priority it lost in three weeks and had only 17 positive outcomes on changed predictions. Week 13 accounted for most of the gain in any-rival log loss for both profiles. An across-the-board adjustment can move the expected count closer while worsening individual probabilities.

**Live evidence is pending.** At 026b39f1 the ESPN log had 21 rows for seven distinct players across three Thursday refreshes. The five executed rival waiver acquisitions were earlier, on Wednesday. No forecasts pair with those outcomes. Yahoo's sync failed and there are no logged Yahoo forecasts. Neither league has an eligible prospective week yet. Each live primary build now writes [ESPN](results/espn/waiver_calibration.md) and [Yahoo](results/yahoo/waiver_calibration.md) reports. The existing competition report keeps transaction counts and morning observations separate. A later sync with missing or late prices cannot overwrite the last timely decision. A missing next-week sync is unresolved.

For the historical diagnostic, use the two committed wire logs seeded at 57e8300b. Reconstruct the current rule from the public ownership percentage, league order and team playoff probabilities in each corresponding pre-clear commit. Substitute the expected phase rates for simulation means as in the previous competition experiment. This estimates the December formula on older inputs including weeks before the December phase rule existed. The unlogged historical advice subset is unavailable. Do not pool these observations with the prior skill-only study. The old caps and missing Yahoo listings limit generalization. A player can appear in multiple weeks. Observations across weeks can be correlated.

Run these commands at this revision from the repository root with Python 3.11. The first uses logged files alone. The second needs full Git history. Its reconstruction stays in memory.

```sh
.venv/bin/python scripts/grade_waiver_competition.py
.venv/bin/python scripts/replay_waiver_calibration.py
.venv/bin/python -m pytest -q tests/test_waiver_calibration.py tests/test_waiver_log.py
```

The tables use unrounded values for comparisons. Changes are adjusted minus original. The first adjusted column is an expected count, the next two are scores. Changed counts only cases where probabilities differed. Weeks 8–10 use the fallback because fewer than two earlier outcome windows were closed. Week 15 is pending and excluded from both scores. Risk bands group predictions by the original probability, including the lower endpoint and excluding the upper except at 100%.

### ESPN historical estimates

#### Coverage

| Cycle | Forecasts | Rival | Unowned | Ours | Missing or uncertain | Pending | Shift |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2026 W8 | 300 | 12 | 285 | 3 | 0 | 0 | +0.0000 |
| 2026 W9 | 300 | 14 | 284 | 2 | 0 | 0 | +0.0000 |
| 2026 W10 | 300 | 12 | 283 | 4 | 1 | 0 | +0.0000 |
| 2026 W11 | 300 | 17 | 279 | 4 | 0 | 0 | +0.0077 |
| 2026 W12 | 300 | 10 | 288 | 2 | 0 | 0 | +0.0225 |
| 2026 W13 | 300 | 13 | 282 | 5 | 0 | 0 | +0.1598 |
| 2026 W14 | 300 | 9 | 290 | 1 | 0 | 0 | +0.1462 |
| 2026 W15 | 300 | 0 | 0 | 0 | 0 | 300 | +0.1947 |

#### Any rival

Fails comparison. 4 weeks with changes, 49 positives in 4 weeks. Weekly improvements 3, regressions 1. Season regressions 0.

| Cycle or group | N | Observed | Expected | Adjusted | Log loss | Adjusted | Change | Brier | Adjusted | Change |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2026 W8 | 297 | 12 | 13.08 | 13.08 | 0.117920 | 0.117920 | +0.000000 | 0.030930 | 0.030930 | +0.000000 |
| 2026 W9 | 298 | 14 | 12.74 | 12.74 | 0.153347 | 0.153347 | +0.000000 | 0.038816 | 0.038816 | +0.000000 |
| 2026 W10 | 295 | 12 | 11.43 | 11.43 | 0.134492 | 0.134492 | +0.000000 | 0.033580 | 0.033580 | +0.000000 |
| 2026 W11 | 296 | 17 | 10.67 | 10.73 | 0.194865 | 0.194702 | -0.000163 | 0.046914 | 0.046900 | -0.000014 |
| 2026 W12 | 298 | 10 | 9.43 | 9.60 | 0.148015 | 0.147979 | -0.000037 | 0.034727 | 0.034818 | +0.000092 |
| 2026 W13 | 295 | 13 | 8.71 | 10.00 | 0.168328 | 0.166345 | -0.001983 | 0.040468 | 0.040483 | +0.000015 |
| 2026 W14 | 299 | 9 | 8.67 | 9.84 | 0.140673 | 0.140792 | +0.000119 | 0.030239 | 0.030706 | +0.000467 |
| 2026 W15 | 0 | — | — | — | — | — | — | — | — | — |
| Overall | 2078 | 87 | 74.72 | 77.42 | 0.151059 | 0.150766 | -0.000293 | 0.036513 | 0.036594 | +0.000081 |
| Changed | 1188 | 49 | 37.47 | 40.17 | 0.162884 | 0.162372 | -0.000512 | 0.038060 | 0.038200 | +0.000141 |

| Original probability | N | Mean | Adjusted mean | Observed rate |
|---|---:|---:|---:|---:|
| 0%–1% | 442 | 0.92% | 1.02% | 0.23% |
| 1%–5% | 1337 | 1.64% | 1.70% | 3.29% |
| 5%–10% | 140 | 6.97% | 7.33% | 7.86% |
| 10%–25% | 96 | 15.38% | 16.04% | 8.33% |
| 25%–50% | 53 | 34.72% | 35.40% | 33.96% |
| 50%–100% | 10 | 57.93% | 58.08% | 50.00% |

#### Rival originally ahead

Fails comparison. 4 weeks with changes, 42 positives in 4 weeks. Weekly improvements 2, regressions 2. Season regressions 0.

| Cycle or group | N | Observed | Expected | Adjusted | Log loss | Adjusted | Change | Brier | Adjusted | Change |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2026 W8 | 297 | 2 | 3.23 | 3.23 | 0.047231 | 0.047231 | +0.000000 | 0.007394 | 0.007394 | +0.000000 |
| 2026 W9 | 298 | 4 | 3.07 | 3.07 | 0.060844 | 0.060844 | +0.000000 | 0.013009 | 0.013009 | +0.000000 |
| 2026 W10 | 295 | 1 | 1.43 | 1.43 | 0.020628 | 0.020628 | +0.000000 | 0.003479 | 0.003479 | +0.000000 |
| 2026 W11 | 296 | 13 | 8.41 | 8.46 | 0.159111 | 0.158993 | -0.000118 | 0.038215 | 0.038206 | -0.000009 |
| 2026 W12 | 298 | 8 | 8.37 | 8.53 | 0.124344 | 0.124379 | +0.000034 | 0.027811 | 0.027891 | +0.000081 |
| 2026 W13 | 295 | 13 | 7.81 | 8.99 | 0.170190 | 0.167692 | -0.002498 | 0.040506 | 0.040440 | -0.000066 |
| 2026 W14 | 299 | 8 | 7.78 | 8.84 | 0.132308 | 0.132454 | +0.000146 | 0.027044 | 0.027475 | +0.000431 |
| 2026 W15 | 0 | — | — | — | — | — | — | — | — | — |
| Overall | 2078 | 49 | 40.11 | 42.55 | 0.102099 | 0.101753 | -0.000346 | 0.022490 | 0.022553 | +0.000063 |
| Changed | 1188 | 42 | 32.37 | 34.82 | 0.146395 | 0.145791 | -0.000604 | 0.033363 | 0.033473 | +0.000110 |

| Original probability | N | Mean | Adjusted mean | Observed rate |
|---|---:|---:|---:|---:|
| 0%–1% | 1439 | 0.56% | 0.59% | 0.69% |
| 1%–5% | 462 | 2.01% | 2.14% | 4.98% |
| 5%–10% | 94 | 6.91% | 7.38% | 7.45% |
| 10%–25% | 62 | 14.49% | 15.40% | 6.45% |
| 25%–50% | 18 | 32.17% | 33.92% | 22.22% |
| 50%–100% | 3 | 51.63% | 51.95% | 33.33% |

### Yahoo historical estimates

#### Coverage

| Cycle | Forecasts | Rival | Unowned | Ours | Missing or uncertain | Pending | Shift |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2026 W8 | 100 | 6 | 78 | 2 | 14 | 0 | +0.0000 |
| 2026 W9 | 100 | 9 | 70 | 3 | 18 | 0 | +0.0000 |
| 2026 W10 | 100 | 12 | 65 | 2 | 21 | 0 | +0.0000 |
| 2026 W11 | 100 | 9 | 83 | 1 | 7 | 0 | -0.0511 |
| 2026 W12 | 100 | 7 | 74 | 1 | 18 | 0 | +0.1312 |
| 2026 W13 | 100 | 19 | 70 | 1 | 10 | 0 | +0.1002 |
| 2026 W14 | 100 | 6 | 90 | 1 | 3 | 0 | +0.1182 |
| 2026 W15 | 100 | 0 | 0 | 0 | 0 | 100 | +0.3328 |

#### Any rival

Fails comparison. 4 weeks with changes, 41 positives in 4 weeks. Weekly improvements 2, regressions 2. Season regressions 0.

| Cycle or group | N | Observed | Expected | Adjusted | Log loss | Adjusted | Change | Brier | Adjusted | Change |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2026 W8 | 84 | 6 | 8.02 | 8.02 | 0.254569 | 0.254569 | +0.000000 | 0.066073 | 0.066073 | +0.000000 |
| 2026 W9 | 79 | 9 | 7.90 | 7.90 | 0.334676 | 0.334676 | +0.000000 | 0.096731 | 0.096731 | +0.000000 |
| 2026 W10 | 77 | 12 | 7.64 | 7.64 | 0.426880 | 0.426880 | +0.000000 | 0.129403 | 0.129403 | +0.000000 |
| 2026 W11 | 92 | 9 | 9.00 | 8.60 | 0.287555 | 0.287667 | +0.000112 | 0.080456 | 0.080722 | +0.000266 |
| 2026 W12 | 81 | 7 | 5.70 | 6.43 | 0.291701 | 0.290178 | -0.001522 | 0.078545 | 0.078292 | -0.000253 |
| 2026 W13 | 89 | 19 | 6.93 | 7.58 | 0.579190 | 0.565968 | -0.013222 | 0.181045 | 0.178725 | -0.002319 |
| 2026 W14 | 96 | 6 | 7.34 | 8.17 | 0.211990 | 0.214142 | +0.002152 | 0.054039 | 0.054050 | +0.000011 |
| 2026 W15 | 0 | — | — | — | — | — | — | — | — | — |
| Overall | 598 | 68 | 52.53 | 54.35 | 0.338921 | 0.337109 | -0.001811 | 0.097359 | 0.097022 | -0.000337 |
| Changed | 358 | 41 | 28.97 | 30.79 | 0.340731 | 0.337705 | -0.003026 | 0.097947 | 0.097384 | -0.000563 |

| Original probability | N | Mean | Adjusted mean | Observed rate |
|---|---:|---:|---:|---:|
| 5%–10% | 512 | 7.83% | 8.12% | 7.42% |
| 10%–25% | 84 | 14.16% | 14.50% | 34.52% |
| 25%–50% | 2 | 27.90% | 28.89% | 50.00% |

#### Rival originally ahead

Insufficient evidence. 4 weeks with changes, 17 positives in 4 weeks. Weekly improvements 1, regressions 3. Season regressions 1.

| Cycle or group | N | Observed | Expected | Adjusted | Log loss | Adjusted | Change | Brier | Adjusted | Change |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2026 W8 | 84 | 0 | 1.29 | 1.29 | 0.015444 | 0.015444 | +0.000000 | 0.000246 | 0.000246 | +0.000000 |
| 2026 W9 | 79 | 0 | 0.62 | 0.62 | 0.007877 | 0.007877 | +0.000000 | 0.000067 | 0.000067 | +0.000000 |
| 2026 W10 | 77 | 9 | 6.48 | 6.48 | 0.362383 | 0.362383 | +0.000000 | 0.103907 | 0.103907 | +0.000000 |
| 2026 W11 | 92 | 8 | 7.75 | 7.39 | 0.261824 | 0.262063 | +0.000239 | 0.072305 | 0.072583 | +0.000278 |
| 2026 W12 | 81 | 2 | 2.06 | 2.34 | 0.111876 | 0.112190 | +0.000314 | 0.023869 | 0.023863 | -0.000006 |
| 2026 W13 | 89 | 4 | 1.45 | 1.60 | 0.194672 | 0.191880 | -0.002791 | 0.043495 | 0.043383 | -0.000113 |
| 2026 W14 | 96 | 3 | 4.57 | 5.10 | 0.133324 | 0.135577 | +0.002253 | 0.029445 | 0.029598 | +0.000153 |
| 2026 W15 | 0 | — | — | — | — | — | — | — | — | — |
| Overall | 598 | 26 | 24.20 | 24.82 | 0.155682 | 0.155707 | +0.000026 | 0.038980 | 0.039030 | +0.000050 |
| Changed | 358 | 17 | 15.82 | 16.43 | 0.176745 | 0.176787 | +0.000043 | 0.042691 | 0.042774 | +0.000083 |

| Original probability | N | Mean | Adjusted mean | Observed rate |
|---|---:|---:|---:|---:|
| 0%–1% | 69 | 0.71% | 0.71% | 0.00% |
| 1%–5% | 340 | 2.32% | 2.55% | 2.35% |
| 5%–10% | 165 | 7.57% | 7.47% | 6.06% |
| 10%–25% | 23 | 13.43% | 13.40% | 34.78% |
| 25%–50% | 1 | 25.50% | 25.50% | 0.00% |

### D/ST and kicker: top-12 odds by week, and the starting kicker (week 15)
Two bugs found in review, both fixed:
- **P(top-12) ranked two weeks together.** The ranking slate holds this week and next (for the two-week hold flag), and `top_n_probability` ranked all 64 units in one pool, so each week's probabilities summed to about half the cutoff (2026 week 15: ESPN D/ST 6.25 against 12, Yahoo 7.25 against 14). It now ranks within each week (`weeks=`); projections, floors and ceilings are unchanged.
- **The starting kicker took the latest season and the latest week separately** (`pipeline.resolve_starting_kickers`), so a kicker last seen in 2025 week 18 outranked this season's week-14 kicker. Week 15 had four wrong: Baltimore (Loop, now Patterson), Kansas City (Butker, now Tucker), the Rams (Mevis, now McManus), Miami (Patterson, now Carlson). It now uses one season-and-week key.
Not changed: kicker training drops team-games with no field goal or extra point attempt (35 of 2,718 in 2021-2025, 1.3%), which lifts every kicker's mean by about 0.1 a game and thins the zero tail. Including them is a model change and needs the walk-forward test first.

### Kicker zero attempts and conditional bust odds

#### Protocol fixed before scoring

Replay every regular-season week of 2021–25 on both scoring profiles.
Hold 2026 out. Use the public schedule and play-by-play since 2015.
Require final scores, game-end evidence and attributable kicks. Exclude
aborted snaps. Predict once per team before the week using its most recent
kicker, then score total team kicking points including splits, changes,
misses and no attempts. This answers the team-slot question. It cannot tell
us who would have kicked in a shutout. Show a sensitivity check retaining
no-attempt games and single kickers matching the proxy.

Compare the anchored ridge plus similar-matchup blend trained on actual
kicker lines with the same procedure adding one zero per verified team-game
without attempts to both fits. Refit before each week with up to five
previous seasons plus the season to date and a neighbor pool since 2015.
Use earlier weeks only for priors, weights and fitting. Use closing lines
and roof as kickoff proxies and omit realized wind. Also test the incumbent
mean times the probability of any attempt, estimated from pooled history
or logistic regression on implied team total. Never apply this adjustment
to the inclusive fit. Require improved MAE and mean weekly Spearman overall
and at most one worse year each against the incumbent, also against pooled
for the conditional adjustment. Report RMSE, signed error and weekly top-five
points as diagnostics.

A bust means at most five fantasy points, including negatives. Separately
score the rarer event of no attempt. Compare the bust CDF implied by the
incumbent residual bands with inclusive bands and with the two zero mixtures.
For direct bust estimation compare a constant rate, logistic regression on
the incumbent projection alone, and that regression adding implied team
total, team spread and indoor flag. Fit direct rates on earlier walk-forward
predictions starting in 2019. Fit no-attempt rates on earlier team-games
since 2015. Use fixed logistic L2 (C=1), training-only standardization,
no tuning. Compare each probability to its simpler alternatives, including
the incumbent CDF for busts. Require lower Brier and log loss overall with
at most one worse season each, clipping only for logs at 1e-6. Weight team
games equally. Report calibration. The below-20 implied scoring split is
exploratory because its no-attempt counts were already known. No ranking
change follows from better probability estimates alone.

#### Decision, 18 December 2026

Keep live points and rankings unchanged. Including the 35 no-attempt
games in the 2,718 evaluation cases reduced MAE every year, by just 0.0061
ESPN and 0.0083 Yahoo overall. Weekly rank correlation declined in two ESPN
years and three Yahoo years. The conditional points adjustment also missed
the ranking rule. A flat adjustment leaves ranks tied. All three adjustments
worsened overall signed bias toward underprediction.

Correction to the preceding entry. The roughly 0.1 points is a difference
of sample averages when conditioning on any kick. It does not measure
each forecast's bias. The base replay actually underpredicted by 0.0485
ESPN and 0.0202 Yahoo points. No attempts occurred in 21/756 team-games
below 20 implied points and 14/1,962 at 20 or more. The continuous implied
total model beat a pooled no-attempt rate on both scores in four of five
seasons. Only 35 events support that finding, with just three in 2024.
Most busts still had a kick.

**Direct bust odds are the stronger result.** Both profiles improved on
the constant rate and the residual bands every year with just a logistic
mapping of expected points. The matchup version also beat both of those
references every year. Against projection alone, ESPN passed on both scores
with 2022 the only loss. Yahoo Brier improved in four years but log loss
worsened in 2022 and narrowly in 2024 (0.574100 vs 0.573933).
For any follow-up display test, use matchup on ESPN and projection alone
on Yahoo. The simpler common choice is projection alone on both.
The ESPN matchup model still overstates risk above 40% (46.6% forecast
against 43.0% observed). Treat the improvements as historical evidence,
with no live calibration, page change or claim about wins. There was no
published bust field to benchmark directly. A residual CDF at exactly five
also approximates a discrete outcome with a continuous distribution.

#### Reproduction and table key

Use Python 3.11 with the editable install. The cache seed below needs
network access only for public nflverse files. The grader itself reads
only schedules and 2015–25 play-by-play from data/raw and writes tables
to standard output. Scored on pandas 2.3.3, NumPy 2.3.5, PyArrow 22.0.0
and scikit-learn 1.9.0.

```sh
.venv/bin/python -c 'from streamer.data.nflverse import load_schedules, load_pbp; load_schedules(); [load_pbp([s]) for s in range(2015, 2026)]'
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python scripts/grade_kicker_zero.py
.venv/bin/python -m pytest -q tests/test_grade_kicker_zero.py
```

The replay requires all 2,895 completed regular-season games in the
eleven-year input, matching end scores and an END GAME record. The
cancelled 2022 game is absent. These checks cannot rule out an isolated
missing play in an otherwise complete feed. Use league scoring from
kicker_game_lines and the production KickerModel, ledger and 50% blend
with 100 neighbors. Freeze league rates and denominator strengths before
the week and carry decayed history from 2015. Warm up the bust regressions
on 2019–20 walk-forward forecasts. Set wind to zero throughout. This is a
kickoff replay using closing lines and recorded roof status, with historical
model settings chosen on some overlapping years. It cannot recover the
exact inputs of a Tuesday forecast. The sensitivity check excludes 194
changes or split duties after prediction. The primary sample retains all
of them. Both profiles share the same games.

* Point rows use base, include, pooled and conditional in protocol order.
  The first two columns of the paired comparisons are changes in MAE and
  weekly rank correlation, respectively, each followed by its count of
  worse seasons. Higher rank correlation is better. Bias is predicted
  minus actual. Top five is the mean outcome of the five highest projections
  per week.
* All remaining comparisons use Brier then natural-log loss, lower is
  better. Changes are candidate minus reference. The constant and market
  rows predict no attempts. All other probability rows predict a bust.
  Bands use the base residual CDF, incl_cdf refits with zeroes. The two
  mixture CDFs add the zero probability to the chance of a bust with a
  kick, weighted by the probability of a kick. Rate, mean_only and matchup
  are the three direct estimates. Calibration bins include the lower
  endpoint. Counts above each table apply to every model in that profile.

#### ESPN

| Season | N | No attempts | Points ≤ 0 | Busts | Matched or no attempts |
|---|---:|---:|---:|---:|---:|
| 2021 | 544 | 10 | 30 | 190 | 496 |
| 2022 | 542 | 4 | 14 | 181 | 506 |
| 2023 | 544 | 9 | 24 | 179 | 518 |
| 2024 | 544 | 3 | 19 | 172 | 501 |
| 2025 | 544 | 9 | 22 | 176 | 503 |
| All | 2718 | 35 | 109 | 898 | 2524 |
| Below 20 | 756 | 21 | 48 | 332 | 699 |
| 20+ | 1962 | 14 | 61 | 566 | 1825 |

| Candidate | Reference | Δ first | Worse years | Δ second | Worse years | Both pass |
|---|---|---:|---:|---:|---:|---|
| include | base | -0.006140 | 0 | +0.000371 | 2 | no |
| pooled | base | -0.004230 | 0 | +0.000000 | 0 | no |
| conditional | base | -0.008360 | 0 | +0.002204 | 2 | no |
| conditional | pooled | -0.004130 | 0 | +0.002204 | 2 | no |
| market | constant | -0.000217 | 1 | -0.005104 | 1 | yes |
| incl_cdf | bands | -0.000951 | 1 | -0.002202 | 1 | yes |
| pooled_cdf | bands | -0.000614 | 0 | -0.001537 | 0 | yes |
| conditional_cdf | bands | -0.001061 | 0 | -0.002447 | 0 | yes |
| conditional_cdf | pooled_cdf | -0.000447 | 0 | -0.000910 | 1 | yes |
| mean_only | rate | -0.006474 | 0 | -0.014462 | 0 | yes |
| mean_only | bands | -0.001672 | 0 | -0.003841 | 0 | yes |
| matchup | rate | -0.007820 | 0 | -0.017520 | 0 | yes |
| matchup | bands | -0.003018 | 0 | -0.006899 | 0 | yes |
| matchup | mean_only | -0.001346 | 1 | -0.003058 | 1 | yes |

| Season | Model | MAE | Rank | RMSE | Bias | Top five |
|---|---|---:|---:|---:|---:|---:|
| 2021 | base | 3.641686 | 0.204432 | 4.454872 | 0.090175 | 8.644444 |
| 2021 | include | 3.635967 | 0.205031 | 4.454491 | 0.003284 | 8.688889 |
| 2021 | pooled | 3.636252 | 0.204432 | 4.454158 | -0.001842 | 8.644444 |
| 2021 | conditional | 3.632001 | 0.207390 | 4.451276 | 0.004663 | 8.755556 |
| 2022 | base | 3.526638 | 0.072192 | 4.399720 | -0.103460 | 7.983333 |
| 2022 | include | 3.525991 | 0.066016 | 4.406736 | -0.194986 | 8.044444 |
| 2022 | pooled | 3.524136 | 0.072192 | 4.402660 | -0.198226 | 7.983333 |
| 2022 | conditional | 3.523810 | 0.071451 | 4.406328 | -0.207017 | 8.133333 |
| 2023 | base | 3.652095 | 0.133638 | 4.624379 | 0.060212 | 8.711111 |
| 2023 | include | 3.642520 | 0.130624 | 4.621362 | -0.030387 | 8.622222 |
| 2023 | pooled | 3.643256 | 0.133638 | 4.623963 | -0.032548 | 8.711111 |
| 2023 | conditional | 3.638955 | 0.133435 | 4.620758 | -0.052097 | 8.600000 |
| 2024 | base | 3.809596 | 0.211529 | 4.824437 | -0.132623 | 8.811111 |
| 2024 | include | 3.800607 | 0.218556 | 4.822647 | -0.202093 | 8.888889 |
| 2024 | pooled | 3.805450 | 0.211529 | 4.828670 | -0.226574 | 8.811111 |
| 2024 | conditional | 3.799782 | 0.216541 | 4.825116 | -0.227325 | 8.811111 |
| 2025 | base | 3.782112 | 0.173177 | 4.728810 | -0.156903 | 9.433333 |
| 2025 | include | 3.776364 | 0.176594 | 4.726374 | -0.237022 | 9.444444 |
| 2025 | pooled | 3.781890 | 0.173177 | 4.733408 | -0.250040 | 9.433333 |
| 2025 | conditional | 3.775802 | 0.177172 | 4.726948 | -0.250585 | 9.411111 |
| All | base | 3.682540 | 0.158994 | 4.609384 | -0.048479 | 8.716667 |
| All | include | 3.676400 | 0.159364 | 4.609166 | -0.132195 | 8.737778 |
| All | pooled | 3.678310 | 0.158994 | 4.611553 | -0.141804 | 8.716667 |
| All | conditional | 3.674181 | 0.161198 | 4.608980 | -0.146428 | 8.742222 |

| Season | Model | Brier | Log loss | Predicted | Observed |
|---|---|---:|---:|---:|---:|
| 2021 | constant | 0.018089 | 0.093307 | 0.012120 | 0.018382 |
| 2021 | market | 0.017767 | 0.086346 | 0.012192 | 0.018382 |
| 2021 | bands | 0.217345 | 0.623957 | 0.307258 | 0.349265 |
| 2021 | incl_cdf | 0.216877 | 0.623219 | 0.314458 | 0.349265 |
| 2021 | pooled_cdf | 0.216779 | 0.622768 | 0.315654 | 0.349265 |
| 2021 | conditional_cdf | 0.216211 | 0.621587 | 0.314997 | 0.349265 |
| 2021 | rate | 0.227399 | 0.647254 | 0.351118 | 0.349265 |
| 2021 | mean_only | 0.215396 | 0.620189 | 0.358102 | 0.349265 |
| 2021 | matchup | 0.214071 | 0.616986 | 0.354688 | 0.349265 |
| 2022 | constant | 0.007350 | 0.044730 | 0.012393 | 0.007380 |
| 2022 | market | 0.007527 | 0.048122 | 0.014165 | 0.007380 |
| 2022 | bands | 0.222036 | 0.636909 | 0.302618 | 0.333948 |
| 2022 | incl_cdf | 0.222344 | 0.637571 | 0.311468 | 0.333948 |
| 2022 | pooled_cdf | 0.221514 | 0.635451 | 0.311260 | 0.333948 |
| 2022 | conditional_cdf | 0.221498 | 0.635569 | 0.311936 | 0.333948 |
| 2022 | rate | 0.222684 | 0.637508 | 0.347358 | 0.333948 |
| 2022 | mean_only | 0.220909 | 0.633461 | 0.343052 | 0.333948 |
| 2022 | matchup | 0.221732 | 0.635890 | 0.350727 | 0.333948 |
| 2023 | constant | 0.016293 | 0.085146 | 0.011865 | 0.016544 |
| 2023 | market | 0.015904 | 0.074258 | 0.014970 | 0.016544 |
| 2023 | bands | 0.217421 | 0.625883 | 0.286033 | 0.329044 |
| 2023 | incl_cdf | 0.216632 | 0.624257 | 0.294834 | 0.329044 |
| 2023 | pooled_cdf | 0.216761 | 0.624259 | 0.294503 | 0.329044 |
| 2023 | conditional_cdf | 0.216241 | 0.623095 | 0.296191 | 0.329044 |
| 2023 | rate | 0.221076 | 0.634172 | 0.341402 | 0.329044 |
| 2023 | mean_only | 0.215452 | 0.621324 | 0.320115 | 0.329044 |
| 2023 | matchup | 0.213020 | 0.615548 | 0.336857 | 0.329044 |
| 2024 | constant | 0.005528 | 0.036461 | 0.011753 | 0.005515 |
| 2024 | market | 0.005473 | 0.032997 | 0.012419 | 0.005515 |
| 2024 | bands | 0.209377 | 0.608288 | 0.275138 | 0.316176 |
| 2024 | incl_cdf | 0.207724 | 0.604399 | 0.281734 | 0.316176 |
| 2024 | pooled_cdf | 0.208803 | 0.606927 | 0.283658 | 0.316176 |
| 2024 | conditional_cdf | 0.208183 | 0.605621 | 0.283688 | 0.316176 |
| 2024 | rate | 0.216873 | 0.625449 | 0.339431 | 0.316176 |
| 2024 | mean_only | 0.206933 | 0.603045 | 0.304022 | 0.316176 |
| 2024 | matchup | 0.206539 | 0.602568 | 0.329418 | 0.316176 |
| 2025 | constant | 0.016296 | 0.085250 | 0.011576 | 0.016544 |
| 2025 | market | 0.015802 | 0.077683 | 0.012301 | 0.016544 |
| 2025 | bands | 0.216927 | 0.626251 | 0.275024 | 0.323529 |
| 2025 | incl_cdf | 0.214776 | 0.620842 | 0.282107 | 0.323529 |
| 2025 | pooled_cdf | 0.216179 | 0.624199 | 0.283417 | 0.323529 |
| 2025 | conditional_cdf | 0.215666 | 0.623185 | 0.283414 | 0.323529 |
| 2025 | rate | 0.219067 | 0.629972 | 0.335982 | 0.323529 |
| 2025 | mean_only | 0.216055 | 0.624062 | 0.302188 | 0.323529 |
| 2025 | matchup | 0.212664 | 0.615821 | 0.327342 | 0.323529 |
| All | constant | 0.012715 | 0.068997 | 0.011941 | 0.012877 |
| All | market | 0.012498 | 0.063893 | 0.013209 | 0.012877 |
| All | bands | 0.216617 | 0.624248 | 0.289204 | 0.330390 |
| All | incl_cdf | 0.215666 | 0.622046 | 0.296910 | 0.330390 |
| All | pooled_cdf | 0.216003 | 0.622711 | 0.297688 | 0.330390 |
| All | conditional_cdf | 0.215556 | 0.621801 | 0.298035 | 0.330390 |
| All | rate | 0.221419 | 0.634869 | 0.343055 | 0.330390 |
| All | mean_only | 0.214945 | 0.620407 | 0.325483 | 0.330390 |
| All | matchup | 0.213599 | 0.617349 | 0.339798 | 0.330390 |

| Subset | N | Model | MAE or Brier | Rank or log loss |
|---|---:|---|---:|---:|
| Matched or zero | 2524 | base | 3.705482 | 0.157160 |
| Matched or zero | 2524 | include | 3.700179 | 0.157389 |
| Matched or zero | 2524 | pooled | 3.701845 | 0.157160 |
| Matched or zero | 2524 | conditional | 3.697774 | 0.159602 |
| Matched or zero | 2524 | constant | 0.013681 | 0.073376 |
| Matched or zero | 2524 | market | 0.013434 | 0.067741 |
| Matched or zero | 2524 | bands | 0.215876 | 0.622683 |
| Matched or zero | 2524 | incl_cdf | 0.214977 | 0.620628 |
| Matched or zero | 2524 | pooled_cdf | 0.215286 | 0.621197 |
| Matched or zero | 2524 | conditional_cdf | 0.214841 | 0.620297 |
| Matched or zero | 2524 | rate | 0.220602 | 0.633184 |
| Matched or zero | 2524 | mean_only | 0.214464 | 0.619389 |
| Matched or zero | 2524 | matchup | 0.213110 | 0.616364 |
| Implied below 20 | 756 | constant | 0.027265 | 0.135005 |
| Implied below 20 | 756 | market | 0.026556 | 0.119820 |
| Implied below 20 | 756 | bands | 0.249064 | 0.692356 |
| Implied below 20 | 756 | incl_cdf | 0.246066 | 0.685649 |
| Implied below 20 | 756 | pooled_cdf | 0.247892 | 0.689709 |
| Implied below 20 | 756 | conditional_cdf | 0.245975 | 0.685593 |
| Implied below 20 | 756 | rate | 0.255552 | 0.705533 |
| Implied below 20 | 756 | mean_only | 0.244419 | 0.682456 |
| Implied below 20 | 756 | matchup | 0.240783 | 0.674495 |
| Implied 20+ | 1962 | constant | 0.007109 | 0.043562 |
| Implied 20+ | 1962 | market | 0.007081 | 0.042342 |
| Implied 20+ | 1962 | bands | 0.204115 | 0.598005 |
| Implied 20+ | 1962 | incl_cdf | 0.203952 | 0.597539 |
| Implied 20+ | 1962 | pooled_cdf | 0.203716 | 0.596896 |
| Implied 20+ | 1962 | conditional_cdf | 0.203835 | 0.597221 |
| Implied 20+ | 1962 | rate | 0.208266 | 0.607641 |
| Implied 20+ | 1962 | mean_only | 0.203588 | 0.596498 |
| Implied 20+ | 1962 | matchup | 0.203124 | 0.595330 |

| Forecast | Bust range | N | Predicted | Observed |
|---|---|---:|---:|---:|
| bands | 0%–20% | 257 | 18.477% | 21.790% |
| bands | 20%–30% | 1321 | 24.419% | 28.690% |
| bands | 30%–40% | 924 | 34.874% | 38.312% |
| bands | 40%–100% | 216 | 43.412% | 50.463% |
| mean_only | 0%–20% | 115 | 17.937% | 18.261% |
| mean_only | 20%–30% | 1091 | 25.582% | 26.123% |
| mean_only | 30%–40% | 1000 | 34.752% | 36.600% |
| mean_only | 40%–100% | 512 | 46.369% | 44.141% |
| matchup | 0%–20% | 153 | 17.568% | 18.954% |
| matchup | 20%–30% | 874 | 25.515% | 25.286% |
| matchup | 30%–40% | 954 | 34.609% | 34.696% |
| matchup | 40%–100% | 737 | 46.611% | 43.012% |

#### YAHOO

| Season | N | No attempts | Points ≤ 0 | Busts | Matched or no attempts |
|---|---:|---:|---:|---:|---:|
| 2021 | 544 | 10 | 16 | 176 | 496 |
| 2022 | 542 | 4 | 8 | 169 | 506 |
| 2023 | 544 | 9 | 17 | 167 | 518 |
| 2024 | 544 | 3 | 8 | 156 | 501 |
| 2025 | 544 | 9 | 14 | 160 | 503 |
| All | 2718 | 35 | 63 | 828 | 2524 |
| Below 20 | 756 | 21 | 30 | 315 | 699 |
| 20+ | 1962 | 14 | 33 | 513 | 1825 |

| Candidate | Reference | Δ first | Worse years | Δ second | Worse years | Both pass |
|---|---|---:|---:|---:|---:|---|
| include | base | -0.008301 | 0 | -0.000282 | 3 | no |
| pooled | base | -0.005943 | 0 | +0.000000 | 0 | no |
| conditional | base | -0.010945 | 0 | +0.000025 | 3 | no |
| conditional | pooled | -0.005002 | 0 | +0.000025 | 3 | no |
| market | constant | -0.000217 | 1 | -0.005104 | 1 | yes |
| incl_cdf | bands | -0.001344 | 0 | -0.003300 | 0 | yes |
| pooled_cdf | bands | -0.000857 | 0 | -0.002358 | 0 | yes |
| conditional_cdf | bands | -0.001370 | 0 | -0.003371 | 0 | yes |
| conditional_cdf | pooled_cdf | -0.000513 | 0 | -0.001013 | 0 | yes |
| mean_only | rate | -0.006941 | 0 | -0.016102 | 0 | yes |
| mean_only | bands | -0.003067 | 0 | -0.007702 | 0 | yes |
| matchup | rate | -0.007949 | 0 | -0.018263 | 0 | yes |
| matchup | bands | -0.004076 | 0 | -0.009862 | 0 | yes |
| matchup | mean_only | -0.001008 | 1 | -0.002161 | 2 | no |

| Season | Model | MAE | Rank | RMSE | Bias | Top five |
|---|---|---:|---:|---:|---:|---:|
| 2021 | base | 3.569792 | 0.210233 | 4.352528 | 0.123950 | 8.911111 |
| 2021 | include | 3.558690 | 0.208416 | 4.351611 | 0.032467 | 8.855556 |
| 2021 | pooled | 3.562110 | 0.210233 | 4.351081 | 0.027281 | 8.911111 |
| 2021 | conditional | 3.554717 | 0.208291 | 4.347618 | 0.033701 | 8.911111 |
| 2022 | base | 3.422671 | 0.068379 | 4.259277 | -0.071963 | 8.488889 |
| 2022 | include | 3.421179 | 0.064763 | 4.266222 | -0.169555 | 8.266667 |
| 2022 | pooled | 3.419051 | 0.068379 | 4.261809 | -0.171373 | 8.488889 |
| 2022 | conditional | 3.418576 | 0.065885 | 4.265479 | -0.180797 | 8.422222 |
| 2023 | base | 3.589655 | 0.139795 | 4.520531 | 0.108173 | 8.988889 |
| 2023 | include | 3.575962 | 0.138155 | 4.516304 | 0.014410 | 9.066667 |
| 2023 | pooled | 3.577677 | 0.139795 | 4.519159 | 0.011180 | 8.988889 |
| 2023 | conditional | 3.571985 | 0.137751 | 4.515611 | -0.009437 | 9.022222 |
| 2024 | base | 3.681226 | 0.225879 | 4.678055 | -0.145719 | 9.200000 |
| 2024 | include | 3.672846 | 0.230862 | 4.676147 | -0.218847 | 9.233333 |
| 2024 | pooled | 3.676385 | 0.225879 | 4.682909 | -0.243835 | 9.200000 |
| 2024 | conditional | 3.671147 | 0.226450 | 4.678615 | -0.244828 | 9.155556 |
| 2025 | base | 3.683209 | 0.192194 | 4.601357 | -0.115672 | 9.888889 |
| 2025 | include | 3.676397 | 0.192875 | 4.597727 | -0.199781 | 10.155556 |
| 2025 | pooled | 3.681622 | 0.192194 | 4.605556 | -0.212923 | 9.888889 |
| 2025 | conditional | 3.675428 | 0.198230 | 4.597747 | -0.213667 | 9.888889 |
| All | base | 3.589433 | 0.167296 | 4.485200 | -0.020208 | 9.095556 |
| All | include | 3.581132 | 0.167014 | 4.484342 | -0.108216 | 9.115556 |
| All | pooled | 3.583490 | 0.167296 | 4.486998 | -0.117894 | 9.095556 |
| All | conditional | 3.578488 | 0.167321 | 4.483806 | -0.122963 | 9.080000 |

| Season | Model | Brier | Log loss | Predicted | Observed |
|---|---|---:|---:|---:|---:|
| 2021 | constant | 0.018089 | 0.093307 | 0.012120 | 0.018382 |
| 2021 | market | 0.017767 | 0.086346 | 0.012192 | 0.018382 |
| 2021 | bands | 0.211749 | 0.612606 | 0.263976 | 0.323529 |
| 2021 | incl_cdf | 0.210201 | 0.609316 | 0.271223 | 0.323529 |
| 2021 | pooled_cdf | 0.210818 | 0.610259 | 0.272895 | 0.323529 |
| 2021 | conditional_cdf | 0.210242 | 0.609202 | 0.272220 | 0.323529 |
| 2021 | rate | 0.218977 | 0.629773 | 0.323350 | 0.323529 |
| 2021 | mean_only | 0.207527 | 0.603071 | 0.331238 | 0.323529 |
| 2021 | matchup | 0.206080 | 0.599900 | 0.326810 | 0.323529 |
| 2022 | constant | 0.007350 | 0.044730 | 0.012393 | 0.007380 |
| 2022 | market | 0.007527 | 0.048122 | 0.014165 | 0.007380 |
| 2022 | bands | 0.214117 | 0.621497 | 0.260687 | 0.311808 |
| 2022 | incl_cdf | 0.213229 | 0.619164 | 0.271024 | 0.311808 |
| 2022 | pooled_cdf | 0.213230 | 0.618837 | 0.269849 | 0.311808 |
| 2022 | conditional_cdf | 0.213081 | 0.618765 | 0.270565 | 0.311808 |
| 2022 | rate | 0.214761 | 0.620948 | 0.320473 | 0.311808 |
| 2022 | mean_only | 0.211306 | 0.613117 | 0.317300 | 0.311808 |
| 2022 | matchup | 0.211967 | 0.615395 | 0.326866 | 0.311808 |
| 2023 | constant | 0.016293 | 0.085146 | 0.011865 | 0.016544 |
| 2023 | market | 0.015904 | 0.074258 | 0.014970 | 0.016544 |
| 2023 | bands | 0.212489 | 0.617189 | 0.248335 | 0.306985 |
| 2023 | incl_cdf | 0.211417 | 0.614511 | 0.257207 | 0.306985 |
| 2023 | pooled_cdf | 0.211501 | 0.614394 | 0.257252 | 0.306985 |
| 2023 | conditional_cdf | 0.211009 | 0.613323 | 0.259039 | 0.306985 |
| 2023 | rate | 0.212978 | 0.617205 | 0.315962 | 0.306985 |
| 2023 | mean_only | 0.208747 | 0.607143 | 0.297018 | 0.306985 |
| 2023 | matchup | 0.207043 | 0.602971 | 0.315486 | 0.306985 |
| 2024 | constant | 0.005528 | 0.036461 | 0.011753 | 0.005515 |
| 2024 | market | 0.005473 | 0.032997 | 0.012419 | 0.005515 |
| 2024 | bands | 0.197009 | 0.581166 | 0.241051 | 0.286765 |
| 2024 | incl_cdf | 0.195653 | 0.577985 | 0.248360 | 0.286765 |
| 2024 | pooled_cdf | 0.196340 | 0.579492 | 0.249972 | 0.286765 |
| 2024 | conditional_cdf | 0.195597 | 0.577888 | 0.250025 | 0.286765 |
| 2024 | rate | 0.205380 | 0.601230 | 0.314318 | 0.286765 |
| 2024 | mean_only | 0.193711 | 0.573933 | 0.281126 | 0.286765 |
| 2024 | matchup | 0.193590 | 0.574100 | 0.305209 | 0.286765 |
| 2025 | constant | 0.016296 | 0.085250 | 0.011576 | 0.016544 |
| 2025 | market | 0.015802 | 0.077683 | 0.012301 | 0.016544 |
| 2025 | bands | 0.205305 | 0.601274 | 0.242890 | 0.294118 |
| 2025 | incl_cdf | 0.203450 | 0.596260 | 0.249756 | 0.294118 |
| 2025 | pooled_cdf | 0.204496 | 0.598959 | 0.251654 | 0.294118 |
| 2025 | conditional_cdf | 0.203890 | 0.597700 | 0.251692 | 0.294118 |
| 2025 | rate | 0.207930 | 0.606546 | 0.309862 | 0.294118 |
| 2025 | mean_only | 0.204043 | 0.597959 | 0.277459 | 0.294118 |
| 2025 | matchup | 0.201618 | 0.592069 | 0.300388 | 0.294118 |
| All | constant | 0.012715 | 0.068997 | 0.011941 | 0.012877 |
| All | market | 0.012498 | 0.063893 | 0.013209 | 0.012877 |
| All | bands | 0.208129 | 0.606736 | 0.251381 | 0.304636 |
| All | incl_cdf | 0.206785 | 0.603436 | 0.259506 | 0.304636 |
| All | pooled_cdf | 0.207273 | 0.604378 | 0.260317 | 0.304636 |
| All | conditional_cdf | 0.206759 | 0.603364 | 0.260701 | 0.304636 |
| All | rate | 0.212003 | 0.615136 | 0.316790 | 0.304636 |
| All | mean_only | 0.205062 | 0.599034 | 0.300816 | 0.304636 |
| All | matchup | 0.204054 | 0.596874 | 0.314943 | 0.304636 |

| Subset | N | Model | MAE or Brier | Rank or log loss |
|---|---:|---|---:|---:|
| Matched or zero | 2524 | base | 3.611369 | 0.164607 |
| Matched or zero | 2524 | include | 3.603363 | 0.165894 |
| Matched or zero | 2524 | pooled | 3.605754 | 0.164607 |
| Matched or zero | 2524 | conditional | 3.600828 | 0.165524 |
| Matched or zero | 2524 | constant | 0.013681 | 0.073376 |
| Matched or zero | 2524 | market | 0.013434 | 0.067741 |
| Matched or zero | 2524 | bands | 0.207457 | 0.605404 |
| Matched or zero | 2524 | incl_cdf | 0.206169 | 0.602261 |
| Matched or zero | 2524 | pooled_cdf | 0.206617 | 0.603068 |
| Matched or zero | 2524 | conditional_cdf | 0.206113 | 0.602091 |
| Matched or zero | 2524 | rate | 0.211181 | 0.613418 |
| Matched or zero | 2524 | mean_only | 0.204667 | 0.598282 |
| Matched or zero | 2524 | matchup | 0.203701 | 0.596260 |
| Implied below 20 | 756 | constant | 0.027265 | 0.135005 |
| Implied below 20 | 756 | market | 0.026556 | 0.119820 |
| Implied below 20 | 756 | bands | 0.247945 | 0.690983 |
| Implied below 20 | 756 | incl_cdf | 0.244837 | 0.684059 |
| Implied below 20 | 756 | pooled_cdf | 0.246487 | 0.687517 |
| Implied below 20 | 756 | conditional_cdf | 0.244162 | 0.682321 |
| Implied below 20 | 756 | rate | 0.253034 | 0.701207 |
| Implied below 20 | 756 | mean_only | 0.241207 | 0.676079 |
| Implied below 20 | 756 | matchup | 0.237211 | 0.667256 |
| Implied 20+ | 1962 | constant | 0.007109 | 0.043562 |
| Implied 20+ | 1962 | market | 0.007081 | 0.042342 |
| Implied 20+ | 1962 | bands | 0.192788 | 0.574273 |
| Implied 20+ | 1962 | incl_cdf | 0.192123 | 0.572370 |
| Implied 20+ | 1962 | pooled_cdf | 0.192162 | 0.572342 |
| Implied 20+ | 1962 | conditional_cdf | 0.192347 | 0.572941 |
| Implied 20+ | 1962 | rate | 0.196193 | 0.581971 |
| Implied 20+ | 1962 | mean_only | 0.191135 | 0.569347 |
| Implied 20+ | 1962 | matchup | 0.191278 | 0.569754 |

| Forecast | Bust range | N | Predicted | Observed |
|---|---|---:|---:|---:|
| bands | 0%–20% | 883 | 17.726% | 22.650% |
| bands | 20%–30% | 1048 | 24.266% | 29.198% |
| bands | 30%–40% | 689 | 33.463% | 38.752% |
| bands | 40%–100% | 98 | 42.717% | 56.122% |
| mean_only | 0%–20% | 290 | 17.836% | 20.690% |
| mean_only | 20%–30% | 1219 | 25.164% | 25.185% |
| mean_only | 30%–40% | 841 | 34.502% | 34.839% |
| mean_only | 40%–100% | 368 | 45.921% | 45.652% |
| matchup | 0%–20% | 288 | 17.154% | 18.403% |
| matchup | 20%–30% | 1060 | 25.314% | 24.151% |
| matchup | 30%–40% | 858 | 35.019% | 33.100% |
| matchup | 40%–100% | 512 | 46.449% | 45.898% |

### Pregame bust odds on kicker cards, 18 December 2026

Apply the preceding results to the display only. Refit the passing logistic
regressions on 3,742 earlier-week predictions for 2019–25, including the
two warmup seasons. No 2026 outcomes enter these fits. Rebuild after
seeding the public cache as above.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python scripts/fit_kicker_bust.py > /tmp/kicker_bust.json
diff -u src/streamer/kicker_bust.json /tmp/kicker_bust.json
.venv/bin/python -m pytest -q tests/test_kicker_bust.py tests/test_grade_kicker_zero.py tests/test_roster_projections.py
```

The coefficient file uses original units and an intercept. The fitter checks
agreement with the standardized regressions. Both profiles use the unrounded
streaming points forecast. ESPN adds the team's implied points, spread
(positive for favorites) and indoor flag when available. Without complete
matchup inputs it falls back to the validated mean-only fit. Yahoo always
uses the mean-only fit. The event is at most five combined kicking points,
including no attempts and negative scores. The pregame card reflects team
opportunity, even if duties change. No adjustment to projections, ranks,
lineup simulations, win or title estimates. The new figures do not use
the live season's labels for fitting.

The rank command stores timestamped forecasts in each profile's
results directory unless storage is disabled. Keep public game, kicker
and market fields, the card probability, the mean-only comparison and the
contemporaneous residual-band comparison in kicker_bust.parquet.
Skip games already started, missing kickoff times and completed games.
The grade uses one forecast per team-game, the latest strictly before both
the logged and current scheduled kickoffs. Scheduled time is a proxy for
actual kickoff. Refreshed lines can differ from historical closing inputs.

Rank and update recalculate kicker_bust.md and, with verified outcomes,
kicker_bust_scored.parquet from cached public schedules and play-by-play.
Wait for both final scores, possession by both teams, an end record, score
agreement and attributable attempts. Include changed or split kickers and
verified zero attempts. Report Brier and log loss (clipped at 1e-6) against
both references on identical cases. Historical gains still need prospective
confirmation. The two profiles share games, and forecasts for already
started games cannot be reconstructed retrospectively.

### Freezing D/ST and kicker forecasts before kickoff

December 18, 2026. A refresh used to replace a whole week, including
games that had already started. In each profile 676 of the 821 graded
rows for Weeks 1–14 differed from the last projection committed before
the scheduled kickoff. Git time shows when a copy existed. It cannot
establish precisely when a forecast was calculated or displayed.

**What gets graded.** Each stored rank run appends upcoming team-games
to the profile's `unit_forecasts.parquet`. The key contains the season,
week, game ID, teams, position and recording time. A kicker change does
not create a second team-game. The forecast must precede both the
scheduled kickoff at capture and the latest known scheduled kickoff.
Missing deadlines are ineligible. The schedule uses Eastern time and
the archive stores timezone-aware instants. Recording happens during
the ranking run, before page deployment.

`predictions.parquet` holds the latest eligible selection. Update and
benchmark read the archive and check deadlines again. No current model
is rerun to fill gaps. `history.parquet` stores the last pregame point
forecast and baseline for MAE. Rank metrics and top-five results use the
last complete, simultaneous position ranking before the first kickoff
of the week, stored in the slate columns. If that ranking is missing,
report only the point grades available. Live rankings can still update
during the week. The weekly grade waits for complete results.

**Recovery.** Start from fc43edd0, before the new writer. Read only
historical public predictions on the first-parent chain. Pair them with
the cached public nflverse 2026 regular-season schedule. The available
schedule is a proxy for the deadlines because archived schedules were
unavailable. Use the commit time and SHA as evidence and retain the
original numbers, including historical top-N probabilities from before
the separate top-N fix. Source and slate_source distinguish Git recovery
from new time-stamped rows. Do not use those older top-N probabilities
for a fresh calibration test.

| Profile | Eligible archived rows | Distinct revisions | Selected W1–15 | Graded W1–14 |
|---|---:|---:|---:|---:|
| ESPN | 19,904 | 414 | 896 | 832 |
| Yahoo | 19,780 | 412 | 896 | 832 |

All 896 point estimates per profile matched the independent audit.
Every position and week had a complete pre-week ranking. Checked its
ranks and points against the original commit. The SF–LAC selections
are from 026b39f1 at 7:55 p.m. ET on December 17, before the 8:15 p.m.
kickoff. Week 15 remains open. Later live forecasts can replace only
eligible games in the point comparison.

**Outcomes.** Regrade from public play-by-play using each profile's
scoring. Check game completion, possessions, play IDs, final scores
and one- and three-point scoring changes. A missing play that did not
change the score may still escape detection. Charge the kicking slot
the team's combined score. Of 416 team-games, 380 matched the projected
kicker, 34 had a different kicker, one split duties and one had no
attempts. Retain those labels and the predicted identity. Previously
12 team-games were absent and the Rams appeared twice in Week 6.
All 405 previously graded individual lines matched their own scores.
The public replay changed the Week 5 Jets D/ST from 16 to 18 on Yahoo.
The reason for that historical discrepancy is unresolved. The corrected
actuals also feed existing uses of season history, including unit season
levels. No projection formula, training sample or coefficient changed.

| Profile and position | Old N | New N | MAE old → new | Mean weekly Spearman old → new | Top five startable old → new |
|---|---:|---:|---:|---:|---:|
| ESPN D/ST | 416 | 416 | 5.3621 → 5.4019 | .3736 → .3501 | 62.9% → 62.9% |
| ESPN K | 405 | 416 | 3.7555 → 3.7302 | .0562 → .0603 | 47.1% → 45.7% |
| Yahoo D/ST | 416 | 416 | 4.2489 → 4.2767 | .3501 → .3270 | 72.9% → 72.9% |
| Yahoo K | 405 | 416 | 3.6605 → 3.6414 | .0602 → .0551 | 51.4% → 50.0% |

These changes combine timing and outcome corrections. On the 380
same-kicker pairs alone, pregame MAE increased from 3.7955 to 3.8057
on ESPN and 3.6891 to 3.7001 on Yahoo. No predictive gain is claimed.
Weekly tables and season-to-date results are in the 28 reports under
`reports/{espn,yahoo}/week_N_review.md`. The contemporaneous factor
ledger and adjustment sections are preserved.

Run with Python 3.11 in a full checkout with the public schedule and
2026 play-by-play through Week 14 in data/raw. The recovery writes a
separate historical snapshot. Keep subsequent live forecasts intact.

```sh
.venv/bin/python scripts/recover_unit_forecasts.py --output /tmp/unit-recovery
.venv/bin/python -m pytest -q tests/test_unit_forecasts.py tests/test_pipeline.py tests/test_season_grade.py tests/test_dstk_consensus.py tests/test_page_design.py
```

Two independent runs agreed on all records except the grading timestamp.
Replaying a Week 15 refresh and a Week 14 update against temporary copies
preserved Thursday's selections and reproduced the completed grades.

### Kicker coverage and incomplete feeds

December 18, 2026. Count scheduled team-games for weeks with at least one
logged bust forecast. Show missing teams, upcoming picks, started but
unverified picks and verified outcomes. The denominator depends on the
available regular-season schedule. A wholly unlogged week or missing
schedule game needs a separate schedule audit. Week 15 began with 30/32
per profile. SF and LAC kicked off before bust tracking began. Neither
has prospective odds to recover.

Use the latest real kick by season, week and play ID for starter estimates.
Ignore aborted kicks and suppress stale assignments after a kicker moves.
A recent attempt is a proxy, especially after an injury or emergency kick.
All 32 Week 15 estimates matched the existing archived identities in the
local replay. Keep the predicted ID and all distinct actual IDs in scored
rows. Grade combined points once, including verified zero attempts.
Report all three probability comparisons overall and by identity status.

Recheck schedule, teams, deadlines and public play evidence on every
review. Require four regulation quarters, unique plays, both possessions,
terminal scores and end marker, identifiable attempts with usable results
and FG distances, and scoring changes consistent with kicks. A disappearing
feed withdraws affected grades until verified again. Remove the scored file
when none remain. A missing nonscoring play can still escape detection.
Weekly grading waits for the slate. Bust review can grade independent games.

Run `.venv/bin/python -m pytest -q tests/test_kicker_bust.py tests/test_unit_forecasts.py tests/test_pipeline.py`.
For the outcome check, use Weeks 1–14 of the recovered K predictions with
kickoff renamed to bust_kickoff, the public schedule and 2026 play-by-play
with KICK_EVIDENCE columns. Compare kicker_bust.grade to history on game ID
and team. All 416 points and classifications matched per league, including
380 matched, 34 changed, one split and one without attempts. This checks
labels only. No historical bust probabilities were created. The probability
fits and projection training rules are unchanged.

### Kickoff deadlines for the remaining forecast logs

December 18, 2026. Require a timezone-aware recording strictly before
scheduled kickoff in Eastern time. Resolve team aliases, require a unique
regular-season matchup and check both the stored and current deadline.
A score (including zero), a player lock or actual points can block a write
even earlier. A missing or ambiguous deadline cannot establish eligibility.
Keep later games open after Thursday. Unit lines also check the opponent.
Only the same pregame projection run may add its final season value, with
its own timestamp. The latest eligible rows feed skill fits and grades.
Consensus, chance-to-play and prop presence check deadlines as well.
Older auxiliary logs without teams must predate the first game of the week.
Private sources stay on the runner. Recommendations retain same-day runs
and use the earlier player deadline, falling back to the first game for an
unmatched side. Unit movement displays stop updating at game time.

Season checkpoints close at the first kickoff of the snapshot week.
Team-week and head-to-head odds close independently at the first kickoff
of each target week. Any missing time in a supplied week blocks that weekly
deadline. Earlier runs can still qualify after a revision. The weekly logs
retain the original archive, including ineligible rows. Of 6,150 ESPN and
8,568 Yahoo team-week observations, exclude 710 and 994 respectively.
Of 990 and 1,386 matchup observations, exclude 315 and 441. These counts
include repeated forecasts. Existing grading selects one per target and key.
Compact public skill, unit and season logs keep superseded versions in
sibling _prior files for later deadline checks.

Recovery uses first-parent public Git history through 2009758f. For each
existing key look up the latest copy committed before scheduled kickoff.
Retain a later eligible timestamped forecast if available. Legacy season
values could change independently, so keep those only with pregame Git
evidence. Git timestamps show when a copy existed, not when it was displayed.
The current schedule is a proxy for old deadlines. An entirely absent game
cannot be detected from a partial schedule. Do not infer a forecast on a bye.
The original logs remain in Git.

| Profile and log | Original | No matchup | Late | Recovered late | Eligible |
|---|---:|---:|---:|---:|---:|
| ESPN skill | 6,852 | 604 | 39 | 39 | 6,248 |
| Yahoo skill | 4,321 | 198 | 24 | 24 | 4,123 |
| ESPN unit props | 285 | 0 | 2 | 2 | 285 |
| Yahoo unit props | 284 | 0 | 3 | 2 | 283 |
| ESPN season | 110 | 0 | 110 | 100 | 100 |
| Yahoo season | 154 | 0 | 154 | 140 | 140 |

Week 5 season forecasts and one Yahoo unit prop lack pregame evidence.
Season checkpoints cover Weeks 6–15. Across Weeks 6–14, playoff Brier
was .206 ESPN and .062 Yahoo versus .202 and .059 for standings alone.
The weekly matchup grader has 15 ESPN games (.6591 log loss, .2327 Brier)
and 21 Yahoo games (.5755, .1938). Each unit grader has 254 completed
D/ST props and no graded kicker lines. No new effect or weight was selected.
Automatic fits can change as their eligible samples change.

Two independent recoveries agreed. Reproduce in a full checkout with
the public schedule cached and a new staging directory. Preserve live logs.

```sh
.venv/bin/python scripts/recover_forecast_logs.py --output /tmp/forecast-recovery
.venv/bin/python scripts/grade_forecasts.py
.venv/bin/python scripts/grade_my_odds.py
.venv/bin/python scripts/grade_unit_props.py
.venv/bin/python -m pytest -q tests/test_forecast_deadlines.py tests/test_odds_log.py tests/test_rec_log.py
```

### Playoff advancement and completed games (18 December 2026)

A frozen 14-game record was interpreted as one uncounted game in Week 16 and two in Week 17. That let the simulator replay Week 15 with today's rosters. In a synthetic six-team bracket the old code still gave six teams title odds in both weeks. In 1,129 of 4,000 Week 16 simulations one of two designated first-round losers won the championship.

Regular-season catch-up now stops at the regular-season boundary. The championship field and first-round bye probabilities describe original qualification. The title calculation advances known winners first, then simulates only unresolved matchups, retaining the original seeds for ties and reseeding. Roster overrides, independent confirmation, per-week point values and the ordinary odds share this bracket. League replays pass only previously observed playoff games to decision callbacks. No projection coefficients changed.

ESPN supplies playoffSeed through team.standing and decided winners through mMatchupScore for WINNERS_BRACKET. A complete seed list takes precedence over record, points and configured division winners. Yahoo web uses week-specific matchup links and unshaded team scores with regular-season seeding and its reseeding rule. No other game involving an eliminated team counts toward the title. A completed leg of a longer round carries forward. Current Yahoo scores require a full 32-team slate with final scores. An ESPN official winner can settle a game directly. Missing required results, mismatched pairings and prior-week snapshots on a later playoff page withhold championship pricing. A bye skips the matchup and carries no weekly win percentage on the main cards.

Offline check using the two Week 15 league structures at 1f18f33d, equal synthetic player projections and synthetic results, 4,000 draws per checkpoint per league. Each finalist faced the right opponent in both team views. The fast champion calculation and full odds agreed draw by draw.

| Checkpoint | Weeks simulated | Championship matchups | ESPN teams with title odds | Yahoo teams with title odds | Total probability per league |
|---|---|---:|---:|---:|---:|
| Week 15 | 15, 16, 17 | 2 plus 2 byes | 6 | 6 | 100% |
| Week 16 | 16, 17 | 2 | 4 | 4 | 100% |
| Week 17 | 17 | 1 | 2 | 2 | 100% |
| After the final | none | 0 | 1 | 1 | 100% |

The regression suite also forces different semifinal outcomes for fixed and reseeded brackets, ties under both rules, a completed final, a live score, an incomplete feed, a stale opponent and an extreme roster boost to an eliminated team. These are correctness tests. Actual Week 15 playoff results were still pending. Check the first Week 16 sync against each platform, especially Yahoo's playoff scoreboard markup. An unresolved result needs a new sync. Never reconstruct a winner from projections.

```
.venv/bin/python -m pytest -p no:warnings tests/test_playoff_advancement.py tests/test_league_replay.py tests/test_settle_week.py tests/test_yahoo_web.py tests/test_league_model.py -n 4
timeout 900 .venv/bin/python -m pytest -q -p no:warnings -n 4
```

### Championship Hub during the playoffs (18 December 2026)

The Hub looked only at regular-season game stakes, so a lineup change, D/ST or kicker could improve an active playoff matchup and still disappear from the list. Game-day team views also rebuilt weekly recommendations without the championship stakes.

For an open one-week championship matchup, advance the team on **every** draw of the season simulation. Keep the other results and future scores fixed and apply normal reseeding. A loss ends the title run. The estimated gain for a weekly move is therefore the change in calibrated weekly win probability times the share of championships won with advancement forced. This is the existing Hub approximation applied to knockout games. Selecting only draws where a team originally won would bias the estimate and could leave no draws. The calculation preserves the baseline champion array and introduces no fitted parameters. In the final the multiplier is exactly one.

The primary, full, light and game-day views use the same playoff draws. Weekly prices require the matching week, team and opponent, a usable opponent lineup and an unsettled game. Byes and decided rounds can still have future roster moves. A team out of contention or already champion gets no title actions. Multiweek rounds retain aggregate season scoring but weekly P(win) alone cannot price advancing on combined points. No weekly title gain is shown for them.

A stream compares units in the recommended lineup on matched draws and must clear the same swap bar as the D/ST and K table. It assumes the unit can be started and excludes drop and waiver costs. A whole pickup keeps its season price. The separate actions are alternatives and the estimates do not add together.

Controlled checks in tests/test_playoff_hub.py, in percentage points. The team lost every baseline semifinal in the four-draw example and won three finals when advanced.

| Move | Weekly win gain | Semifinal title gain | Final title gain |
|---|---:|---:|---:|
| Lineup | 5 | 3.75 | 5 |
| D/ST | 4 | 3 | 4 |
| K | 2 | 1.5 | 2 |

Both fixed and reseeded six-team brackets matched independent forced-score win and loss checks for every team in Weeks 15–17, 300 draws per configuration. A separate test runs the lineup and streaming optimizers on a synthetic final. These checks verify pricing, without estimating actual championship lift.

```
.venv/bin/python -m pytest -p no:warnings -n 4 tests/test_hub.py tests/test_playoff_hub.py tests/test_playoff_advancement.py tests/test_season.py tests/test_unit_drift.py tests/test_team_views.py tests/test_pickups.py tests/test_streams.py tests/test_title_moves.py
timeout 900 .venv/bin/python -m pytest -q -p no:warnings -n 4
```

## League freshness and recommendation safety (18 December 2026)

A fresh page could conceal a failed same-week sync. At the Week 15 checkpoint
ESPN had synced December 18 at 6:16 PM ET. Yahoo's attempt that minute failed
after a successful sync December 17 at 1:03 PM ET. Offline checks on the
saved data covered 932 ESPN players and 410 Yahoo players. Both snapshots
passed roster and projection checks. Only ESPN passed the sync gate.

Adopt six hours as the maximum roster age, matching the site's existing stale
warning. This is an operational guardrail. It can intentionally interrupt
overnight advice. A failed attempt pauses advice immediately. Require the
correct profile, platform, season and week, a verified timestamp, a successful
attempt and a matching snapshot. Legacy success records have second precision.
New ones also identify the exact snapshot timestamp. Keep the last good
snapshot for history and show a fixed public reason for a failure.

Before saving or observing waivers, check league size, team and player identity,
roster depth, required wire positions, regular-season matchup and the NFL
schedule. Require each club's full scheduled game count before inferring byes.
A missing playoff opponent can be a bye. Check kickoff times, coverage of
pending D/ST and kicker projections and starter results for completed games.
A verified zero counts. Optional market feeds retain their existing fallbacks.
These checks cannot identify every silent omission in a populated feed.

Skip unsafe leagues before running personalized projections and recommendations,
and verify the sync again before publication. Public rankings still work.
The page displays each roster's own deadline. With JavaScript, open pages
warn on kickoff and remove expired team advice. The archive is labeled as
historical. Team views must match the selected team and roster timestamp.
Recompute pickups on game day and leave out older trades and secondary tabs
instead of mixing snapshots. This can increase game-day compute time.
The scoring models and championship objective are unchanged.

Reproduce with `.venv/bin/python -m pytest -q tests/test_freshness.py tests/test_team_views.py tests/test_roster_engine.py tests/test_streams.py`.
Check `results/<profile>/advice_status.json` and `docs/latest.json` after
publication. At 390 and 1280 pixels a synthetic browser check covered league
switching, rejected stale team views, restored owner advice, kickoff warning,
expiry and continued access to general rankings.

## Championship strategy replay (18 December 2026)

### Protocol fixed before scoring

Run eight paired drafts for each of 2022–25 and both profiles. Use seed
1000 × season + i for i from 601 through 608 and manage seat i modulo
league size. Rotate the circle schedule by a seeded permutation independent
of projections. Every strategy faces the same draft, schedule, rules and
rival behavior within a pair. Let records, priority, player availability,
playoff opponents and elimination evolve on each path. ESPN uses two equal
divisions with division winners first and a fixed bracket. Yahoo uses two
flex spots, no divisions and reseeding. Both have six qualifiers, two byes,
and single games in Weeks 15–17. Regular ties count half, playoff ties go
to the higher seed.

Compare (1) coverage only, (2) coverage plus the usual 1.5-point season
value upgrade rule, (3) the rule with the matchup lineup optimizer and
matchup streaming, (4) the same weekly optimization with confirmed title
claims and multi-claim plans, and (5) that combined strategy with one
Week 9 trade opportunity. The primary comparison is 4 versus 2. Compare
4 versus 3 to isolate the claim policy. Treat 5 as sensitivity only. Use
the top feasible offer and its modeled acceptance probability against a
seeded uniform draw. With no offer or a refusal the path stays identical.
There is no observed acceptance counterfactual.

Start skill waivers in Week 2. Fill coverage first for all active teams
in rolling order. Let opponents take at most one qualifying upgrade. Our
title requests are fixed before rival clearance. Clear each add with its
own legal cut, releasing drops next week. Successful optional claims move
to the back. Use 600 simulations and an independent 600 for confirmation,
8 for the candidate scale and 2 drop candidates. Use 4,000 weekly draws.
Allocate one defense and one kicker per team weekly in reverse standings
order. Permit matchup switches from remaining units. Carry skill players,
including trades, across weeks. Simulate no IR, FAAB or live substitutions.

Use public historical weekly projections and realized scores on each sheet.
Use closing lines and the week's reported statuses equally across arms.
These proxies may include information unavailable at waiver time. Freeze
all existing fits. Exclude 2026 outcomes. Include verified no-attempt team
games. Use pre-week kicker identity or cold-start accuracy if unresolved.
These are synthetic leagues on historical games, with shared outcomes and
possible overlap with earlier model development. Report titles, paired
title gains and losses, playoff berths, regular wins and points by season
and format. Require a positive overall title change, deterioration in at
most one season and gains in multiple seasons per profile. Show sensitivity
to removing any year. Treat sparse evidence as inconclusive. No tuning or
production changes from this replay.

### Reproduction and input audit

The protocol is frozen at `e2f3ef0e`. The replay implementation is at
`4a0ad4ab`. Read [the paired draft outcomes](reports/championship_replay.csv)
or reproduce the tables from a checkout containing that file, without a raw
cache or network.

```bash
.venv/bin/python scripts/score_championship.py reports/championship_replay.csv
```

For the full rebuild use Python 3.11, public nflverse schedules, play-by-play
for 2015–25, and the cached weekly inputs for `grade_league_odds.py` (player
stats, opportunity, roster status, snap and injury history). Build in a new
directory. The serialized weekly player projections are local working files.
Only load caches made by this run. The full panel can take tens of minutes.
For an interrupted simulation reuse the same folder with `--resume` only if
the inputs, configuration and code are identical.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 STREAMER_CREDIT_FREE=1 PYTHONHASHSEED=0
work=$(mktemp -d)
for part in units espn yahoo
do
    .venv/bin/python scripts/championship_inputs.py "$work" "$part"
done
.venv/bin/python scripts/grade_championship.py "$work" --coverage
.venv/bin/python scripts/grade_championship.py "$work" --workers 4
.venv/bin/python scripts/score_championship.py "$work" --csv "$work/panel.csv"
```

Count each projected QB, RB, WR or TE once per week, including bench and
reserve players. Matched counts are actual player-weeks present in the
projection pool divided by all player-weeks with a scoring line. The last
column uses total realized points, including negative scores. The 15-point
check is descriptive only.

| Profile | Season | Projected | Matched | Matched with 15+ points | Points covered |
|---|---|---:|---:|---:|---:|
| ESPN | 2022 | 8,428 | 5,331/5,461 | 955/959 | 98.93% |
| ESPN | 2023 | 8,513 | 5,343/5,472 | 954/961 | 98.97% |
| ESPN | 2024 | 8,386 | 5,417/5,532 | 1,022/1,024 | 99.20% |
| ESPN | 2025 | 8,821 | 5,561/5,691 | 978/981 | 99.09% |
| Yahoo | 2022 | 8,428 | 5,331/5,461 | 1,031/1,036 | 98.95% |
| Yahoo | 2023 | 8,513 | 5,343/5,472 | 1,022/1,029 | 98.97% |
| Yahoo | 2024 | 8,386 | 5,417/5,532 | 1,093/1,096 | 99.21% |
| Yahoo | 2025 | 8,821 | 5,561/5,691 | 1,039/1,042 | 99.10% |

Each scoring profile has 2,046 D/ST and 2,046 kicker team-games in Weeks
1–17. Require both positions and skill results for every scheduled team.
The public schedule omits the canceled Buffalo–Cincinnati game in the
2022 final. This treats the teams as unavailable in advance, an advantage
unavailable to real managers. The season omission table includes the
comparison without that year. The kicker replay scores split games once
and includes 23 verified no-attempt zeroes in each profile. The latest
kicker had moved elsewhere for one team-game. It uses league-prior accuracy
with no look ahead. Projected skill starters without a stat line score zero
on covered team-games. A partial individual feed could still cause a miss.

### Scope of the comparison

Skill projections come from `ros_backtest.project` with prior games, the
week's roster and injury tags and closing lines. The approach excludes players
without an NFL stat history. The simulator and its existing calibration,
candidate selection and claim models can overlap these years. The inputs lack
historical platform projections, ownership percentages, depth and news as
seen at each decision. Actual outcomes enter standings only after choices.
The 64 drafts reuse four NFL seasons. One title changes a profile's rate by
3.125 percentage points. A table entry based on eight drafts can move 12.5
points on a single flip.

Use the replay's roster sizes, position caps and snake drafts. Hold each
manager's policy fixed but allow their roster and priority to change. The
rule can select the best remaining player at its turn. Title claims have to
commit beforehand. Coverage pickups do not spend priority. Everyone out of
the championship bracket stops moving. The title search and trades price
skill players. D/ST and K use a separate weekly pool. The weekly optimizer
faces the opponent's projected starters. The playoff streaming threshold
uses the Hub's noise check. Streams are evaluated separately against the
original lineup. A thin lineup falls back to projected starters. These
simplifications omit multiweek unit holds, live swaps, discretionary same-day
pickups and negotiation. The trade scenario uses the best feasible positive,
confirmed offer by expected gain on the three trade lists before Week 9
claims. Player perception sees only earlier games. A simulated yes is a
sensitivity assumption. None of these drafts is an observed manager decision.

### Exploratory claim volume control

After the primary run the combined manager had won 300 ESPN and 474 Yahoo
optional claims, versus 183 and 162 under the rule. Before scoring another
strategy, specify a diagnostic allowing up to three precommitted requests
per week with the matchup lineup and streaming policy. Use the same frozen
board and opponents as the title strategy. Traverse free agents by descending
season value. For each use the lowest season-value remaining legal bench cut
that clears the same 1.5-point bar. Protect the projected starters and use
distinct cuts. Keep ordinary clearing, rolling priority and per-pair legality.
This comparison relaxes the original one-upgrade ceiling and searches past
unusable candidates. It does not match the number of completed moves exactly.
Require exact reproduction of coverage, rule and matchup results before using
the comparison. This diagnostic cannot replace the prespecified test.

Rebuild with the same environment and input folder, or use the
[64 saved control rows](reports/championship_volume.csv) offline.

```bash
.venv/bin/python scripts/grade_claim_volume.py "$work" --csv "$work/multiple.csv"
.venv/bin/python scripts/grade_claim_volume.py reports/championship_volume.csv
```

All 192 unchanged coverage, rule and matchup rows reproduced exactly. The
first four outcome columns after N refer to the multiple-request control.
Gained and lost are title flips favoring and opposing the combined strategy.
The last column is combined minus control regular wins per draft.

| Profile | Year | N | Claims won | Wins | Playoffs | Titles | Combined titles | Gained | Lost | Δ wins |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| espn | 2022 | 8 | 141 | 8.000 | 7 | 3 | 4 | 1 | 0 | +0.875 |
| espn | 2023 | 8 | 157 | 9.125 | 8 | 3 | 2 | 2 | 3 | -1.000 |
| espn | 2024 | 8 | 149 | 8.000 | 7 | 1 | 1 | 1 | 1 | -0.500 |
| espn | 2025 | 8 | 157 | 7.000 | 5 | 0 | 1 | 1 | 0 | -0.250 |
| espn | All | 32 | 604 | 8.031 | 27 | 7 | 8 | 5 | 4 | -0.219 |
| yahoo | 2022 | 8 | 173 | 9.375 | 7 | 3 | 4 | 2 | 1 | +0.750 |
| yahoo | 2023 | 8 | 166 | 9.375 | 8 | 0 | 4 | 4 | 0 | +0.250 |
| yahoo | 2024 | 8 | 132 | 8.875 | 7 | 1 | 3 | 3 | 1 | +1.125 |
| yahoo | 2025 | 8 | 144 | 7.250 | 3 | 1 | 2 | 2 | 1 | +0.875 |
| yahoo | All | 32 | 615 | 8.719 | 25 | 5 | 13 | 11 | 3 | +0.750 |

### Decision

**Keep the live engine unchanged.** In the 64 synthetic drafts the combined
strategy won 21 championships versus 9 for the simple rule. It gained 17
and lost 5. It reached the playoffs 52 times versus 42, reached the final 31
times versus 17 and averaged 1.219 additional regular wins. Those are
outcomes of this simulation design. They do not measure the gain a subscriber
would see. Independent reruns of the first 2023 draft in each profile
reproduced every saved value.

- ESPN gained three titles overall (8 versus 5) but lost one each in 2024
  and 2025. Removing 2022 removes the net advantage. The primary comparison
  fails the season rule. Against the multiple-request control it gained
  one title (five gains and four losses) and lost 0.219 regular wins per
  draft. The extra title is too little evidence to rely on.
- Yahoo gained nine titles (13 versus 4), improved in all four seasons
  and remained ahead without any one year. Against the multiple-request
  control it gained eight titles (11 gains and three losses) and 0.750
  wins per draft. The latter control won more requests than the combined
  manager in both leagues, so this result survives a more active alternative.
  A stronger rival field may substantially reduce it. Each opponent still
  takes at most one optional upgrade, simulated coverage precedes competition
  and observed platform rosters were unavailable for these seasons.
- Changing only lineup and streaming choices produced one gain and one
  loss on ESPN, and zero title flips on Yahoo. Regular wins fell in both
  formats. This comparison includes very few changes to skill starters.
  The largest difference appeared after changing waiver strategy.
- The modeled trade scenario gained two titles on ESPN and none on Yahoo.
  It assumes 32 acceptances on 57 proposals. Without observed acceptance
  data this is unsuitable as evidence of live trade performance.

For a stronger test, freeze the policies again before applying them to
new drafts where rival managers also submit several competing requests.
Use actual pre-waiver snapshots to check clearance and coverage as they
accumulate. Do not interpret the multiple-request comparison as a test
of a new fitted policy.

### Realized outcomes

Each row counts the managed team once per draft. Wins and points are regular-season averages. The last four columns are counts of drafts.

| Profile | Season | Strategy | N | Wins | Points | Playoffs | Byes | Finals | Titles |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| espn | 2022 | coverage | 8 | 7.500 | 1641.80 | 7 | 1 | 4 | 3 |
| espn | 2022 | rule | 8 | 8.250 | 1700.43 | 7 | 3 | 3 | 1 |
| espn | 2022 | matchup | 8 | 8.000 | 1705.55 | 7 | 3 | 3 | 2 |
| espn | 2022 | combined | 8 | 8.875 | 1721.97 | 8 | 4 | 5 | 4 |
| espn | 2022 | trade | 8 | 9.000 | 1740.24 | 8 | 4 | 6 | 5 |
| espn | 2023 | coverage | 8 | 7.375 | 1720.73 | 7 | 3 | 2 | 1 |
| espn | 2023 | rule | 8 | 8.625 | 1724.49 | 8 | 4 | 0 | 0 |
| espn | 2023 | matchup | 8 | 8.375 | 1720.18 | 7 | 4 | 0 | 0 |
| espn | 2023 | combined | 8 | 8.125 | 1755.14 | 7 | 2 | 3 | 2 |
| espn | 2023 | trade | 8 | 8.125 | 1756.18 | 7 | 3 | 2 | 2 |
| espn | 2024 | coverage | 8 | 7.000 | 1659.90 | 5 | 1 | 0 | 0 |
| espn | 2024 | rule | 8 | 7.375 | 1724.88 | 7 | 0 | 4 | 2 |
| espn | 2024 | matchup | 8 | 7.312 | 1731.18 | 7 | 1 | 3 | 1 |
| espn | 2024 | combined | 8 | 7.500 | 1730.21 | 5 | 3 | 3 | 1 |
| espn | 2024 | trade | 8 | 8.000 | 1758.69 | 6 | 3 | 4 | 2 |
| espn | 2025 | coverage | 8 | 5.875 | 1575.45 | 2 | 0 | 1 | 0 |
| espn | 2025 | rule | 8 | 5.875 | 1578.09 | 4 | 1 | 2 | 2 |
| espn | 2025 | matchup | 8 | 6.250 | 1577.65 | 4 | 1 | 2 | 2 |
| espn | 2025 | combined | 8 | 6.750 | 1645.89 | 5 | 1 | 2 | 1 |
| espn | 2025 | trade | 8 | 6.750 | 1665.57 | 5 | 1 | 2 | 1 |
| espn | All | coverage | 32 | 6.938 | 1649.47 | 21 | 5 | 7 | 4 |
| espn | All | rule | 32 | 7.531 | 1681.97 | 26 | 8 | 9 | 5 |
| espn | All | matchup | 32 | 7.484 | 1683.64 | 25 | 9 | 8 | 5 |
| espn | All | combined | 32 | 7.812 | 1713.30 | 25 | 10 | 13 | 8 |
| espn | All | trade | 32 | 7.969 | 1730.17 | 26 | 11 | 14 | 10 |
| yahoo | 2022 | coverage | 8 | 6.875 | 1703.85 | 5 | 1 | 2 | 0 |
| yahoo | 2022 | rule | 8 | 7.375 | 1700.34 | 3 | 3 | 2 | 0 |
| yahoo | 2022 | matchup | 8 | 6.875 | 1697.59 | 3 | 1 | 2 | 0 |
| yahoo | 2022 | combined | 8 | 10.125 | 1873.69 | 7 | 5 | 5 | 4 |
| yahoo | 2022 | trade | 8 | 10.000 | 1907.67 | 7 | 5 | 5 | 4 |
| yahoo | 2023 | coverage | 8 | 8.250 | 1786.50 | 5 | 3 | 2 | 1 |
| yahoo | 2023 | rule | 8 | 8.000 | 1795.68 | 6 | 3 | 2 | 2 |
| yahoo | 2023 | matchup | 8 | 7.875 | 1782.26 | 6 | 3 | 2 | 2 |
| yahoo | 2023 | combined | 8 | 9.625 | 1864.39 | 7 | 5 | 5 | 4 |
| yahoo | 2023 | trade | 8 | 9.875 | 1877.20 | 8 | 5 | 8 | 6 |
| yahoo | 2024 | coverage | 8 | 8.000 | 1731.84 | 5 | 2 | 2 | 1 |
| yahoo | 2024 | rule | 8 | 7.750 | 1734.44 | 4 | 1 | 2 | 1 |
| yahoo | 2024 | matchup | 8 | 7.875 | 1721.72 | 5 | 1 | 3 | 1 |
| yahoo | 2024 | combined | 8 | 10.000 | 1867.01 | 7 | 5 | 5 | 3 |
| yahoo | 2024 | trade | 8 | 10.000 | 1881.05 | 7 | 5 | 4 | 2 |
| yahoo | 2025 | coverage | 8 | 6.375 | 1686.80 | 4 | 0 | 2 | 0 |
| yahoo | 2025 | rule | 8 | 6.125 | 1616.60 | 3 | 2 | 2 | 1 |
| yahoo | 2025 | matchup | 8 | 5.750 | 1609.72 | 2 | 2 | 2 | 1 |
| yahoo | 2025 | combined | 8 | 8.125 | 1790.02 | 6 | 3 | 3 | 2 |
| yahoo | 2025 | trade | 8 | 8.125 | 1821.97 | 7 | 2 | 3 | 1 |
| yahoo | All | coverage | 32 | 7.375 | 1727.24 | 19 | 6 | 8 | 2 |
| yahoo | All | rule | 32 | 7.312 | 1711.76 | 16 | 9 | 8 | 4 |
| yahoo | All | matchup | 32 | 7.094 | 1702.82 | 16 | 7 | 9 | 4 |
| yahoo | All | combined | 32 | 9.469 | 1848.78 | 27 | 18 | 18 | 13 |
| yahoo | All | trade | 32 | 9.500 | 1871.98 | 29 | 17 | 20 | 13 |
| Both | All | coverage | 64 | 7.156 | 1688.36 | 40 | 11 | 15 | 6 |
| Both | All | rule | 64 | 7.422 | 1696.87 | 42 | 17 | 17 | 9 |
| Both | All | matchup | 64 | 7.289 | 1693.23 | 41 | 16 | 17 | 9 |
| Both | All | combined | 64 | 8.641 | 1781.04 | 52 | 28 | 31 | 21 |
| Both | All | trade | 64 | 8.734 | 1801.07 | 55 | 28 | 34 | 23 |

### Paired changes

Positive favors the first strategy. Gained and lost count title flips in matched drafts. Title rate changes are percentage points. Playoffs and finals are net counts. Wins and points are differences per draft.

| Profile | Season | Comparison | N | Gained | Lost | Δ title rate | Δ playoffs | Δ finals | Δ wins | Δ points |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| espn | 2022 | combined vs rule | 8 | 3 | 0 | +37.50 | +1 | +2 | +0.625 | +21.54 |
| espn | 2022 | combined vs matchup | 8 | 2 | 0 | +25.00 | +1 | +2 | +0.875 | +16.42 |
| espn | 2022 | combined vs coverage | 8 | 1 | 0 | +12.50 | +1 | +1 | +1.375 | +80.16 |
| espn | 2022 | matchup vs rule | 8 | 1 | 0 | +12.50 | +0 | +0 | -0.250 | +5.12 |
| espn | 2022 | trade vs combined | 8 | 2 | 1 | +12.50 | +0 | +1 | +0.125 | +18.27 |
| espn | 2022 | trade vs rule | 8 | 4 | 0 | +50.00 | +1 | +3 | +0.750 | +39.81 |
| espn | 2023 | combined vs rule | 8 | 2 | 0 | +25.00 | -1 | +3 | -0.500 | +30.65 |
| espn | 2023 | combined vs matchup | 8 | 2 | 0 | +25.00 | +0 | +3 | -0.250 | +34.96 |
| espn | 2023 | combined vs coverage | 8 | 2 | 1 | +12.50 | +0 | +1 | +0.750 | +34.41 |
| espn | 2023 | matchup vs rule | 8 | 0 | 0 | +0.00 | -1 | +0 | -0.250 | -4.31 |
| espn | 2023 | trade vs combined | 8 | 0 | 0 | +0.00 | +0 | -1 | +0.000 | +1.04 |
| espn | 2023 | trade vs rule | 8 | 2 | 0 | +25.00 | -1 | +2 | -0.500 | +31.68 |
| espn | 2024 | combined vs rule | 8 | 0 | 1 | -12.50 | -2 | -1 | +0.125 | +5.33 |
| espn | 2024 | combined vs matchup | 8 | 0 | 0 | +0.00 | -2 | +0 | +0.188 | -0.97 |
| espn | 2024 | combined vs coverage | 8 | 1 | 0 | +12.50 | +0 | +3 | +0.500 | +70.31 |
| espn | 2024 | matchup vs rule | 8 | 0 | 1 | -12.50 | +0 | -1 | -0.062 | +6.30 |
| espn | 2024 | trade vs combined | 8 | 1 | 0 | +12.50 | +1 | +1 | +0.500 | +28.49 |
| espn | 2024 | trade vs rule | 8 | 1 | 1 | +0.00 | -1 | +0 | +0.625 | +33.82 |
| espn | 2025 | combined vs rule | 8 | 0 | 1 | -12.50 | +1 | +0 | +0.875 | +67.80 |
| espn | 2025 | combined vs matchup | 8 | 0 | 1 | -12.50 | +1 | +0 | +0.500 | +68.24 |
| espn | 2025 | combined vs coverage | 8 | 1 | 0 | +12.50 | +3 | +1 | +0.875 | +70.45 |
| espn | 2025 | matchup vs rule | 8 | 0 | 0 | +0.00 | +0 | +0 | +0.375 | -0.44 |
| espn | 2025 | trade vs combined | 8 | 0 | 0 | +0.00 | +0 | +0 | +0.000 | +19.67 |
| espn | 2025 | trade vs rule | 8 | 0 | 1 | -12.50 | +1 | +0 | +0.875 | +87.48 |
| espn | All | combined vs rule | 32 | 5 | 2 | +9.38 | -1 | +4 | +0.281 | +31.33 |
| espn | All | combined vs matchup | 32 | 4 | 1 | +9.38 | +0 | +5 | +0.328 | +29.66 |
| espn | All | combined vs coverage | 32 | 5 | 1 | +12.50 | +4 | +6 | +0.875 | +63.83 |
| espn | All | matchup vs rule | 32 | 1 | 1 | +0.00 | -1 | -1 | -0.047 | +1.67 |
| espn | All | trade vs combined | 32 | 3 | 1 | +6.25 | +1 | +1 | +0.156 | +16.87 |
| espn | All | trade vs rule | 32 | 7 | 2 | +15.62 | +0 | +5 | +0.438 | +48.20 |
| yahoo | 2022 | combined vs rule | 8 | 4 | 0 | +50.00 | +4 | +3 | +2.750 | +173.35 |
| yahoo | 2022 | combined vs matchup | 8 | 4 | 0 | +50.00 | +4 | +3 | +3.250 | +176.10 |
| yahoo | 2022 | combined vs coverage | 8 | 4 | 0 | +50.00 | +2 | +3 | +3.250 | +169.84 |
| yahoo | 2022 | matchup vs rule | 8 | 0 | 0 | +0.00 | +0 | +0 | -0.500 | -2.75 |
| yahoo | 2022 | trade vs combined | 8 | 1 | 1 | +0.00 | +0 | +0 | -0.125 | +33.98 |
| yahoo | 2022 | trade vs rule | 8 | 4 | 0 | +50.00 | +4 | +3 | +2.625 | +207.34 |
| yahoo | 2023 | combined vs rule | 8 | 3 | 1 | +25.00 | +1 | +3 | +1.625 | +68.72 |
| yahoo | 2023 | combined vs matchup | 8 | 3 | 1 | +25.00 | +1 | +3 | +1.750 | +82.13 |
| yahoo | 2023 | combined vs coverage | 8 | 3 | 0 | +37.50 | +2 | +3 | +1.375 | +77.89 |
| yahoo | 2023 | matchup vs rule | 8 | 0 | 0 | +0.00 | +0 | +0 | -0.125 | -13.42 |
| yahoo | 2023 | trade vs combined | 8 | 2 | 0 | +25.00 | +1 | +3 | +0.250 | +12.81 |
| yahoo | 2023 | trade vs rule | 8 | 5 | 1 | +50.00 | +2 | +6 | +1.875 | +81.52 |
| yahoo | 2024 | combined vs rule | 8 | 3 | 1 | +25.00 | +3 | +3 | +2.250 | +132.56 |
| yahoo | 2024 | combined vs matchup | 8 | 3 | 1 | +25.00 | +2 | +2 | +2.125 | +145.29 |
| yahoo | 2024 | combined vs coverage | 8 | 3 | 1 | +25.00 | +2 | +3 | +2.000 | +135.17 |
| yahoo | 2024 | matchup vs rule | 8 | 0 | 0 | +0.00 | +1 | +1 | +0.125 | -12.73 |
| yahoo | 2024 | trade vs combined | 8 | 0 | 1 | -12.50 | +0 | -1 | +0.000 | +14.05 |
| yahoo | 2024 | trade vs rule | 8 | 2 | 1 | +12.50 | +3 | +2 | +2.250 | +146.61 |
| yahoo | 2025 | combined vs rule | 8 | 2 | 1 | +12.50 | +3 | +1 | +2.000 | +173.42 |
| yahoo | 2025 | combined vs matchup | 8 | 2 | 1 | +12.50 | +4 | +1 | +2.375 | +180.29 |
| yahoo | 2025 | combined vs coverage | 8 | 2 | 0 | +25.00 | +2 | +1 | +1.750 | +103.22 |
| yahoo | 2025 | matchup vs rule | 8 | 0 | 0 | +0.00 | -1 | +0 | -0.375 | -6.88 |
| yahoo | 2025 | trade vs combined | 8 | 1 | 2 | -12.50 | +1 | +0 | +0.000 | +31.96 |
| yahoo | 2025 | trade vs rule | 8 | 1 | 1 | +0.00 | +4 | +1 | +2.000 | +205.37 |
| yahoo | All | combined vs rule | 32 | 12 | 3 | +28.12 | +11 | +10 | +2.156 | +137.01 |
| yahoo | All | combined vs matchup | 32 | 12 | 3 | +28.12 | +11 | +9 | +2.375 | +145.95 |
| yahoo | All | combined vs coverage | 32 | 12 | 1 | +34.38 | +8 | +10 | +2.094 | +121.53 |
| yahoo | All | matchup vs rule | 32 | 0 | 0 | +0.00 | +0 | +1 | -0.219 | -8.94 |
| yahoo | All | trade vs combined | 32 | 4 | 4 | +0.00 | +2 | +2 | +0.031 | +23.20 |
| yahoo | All | trade vs rule | 32 | 12 | 3 | +28.12 | +13 | +12 | +2.188 | +160.21 |
| Both | All | combined vs rule | 64 | 17 | 5 | +18.75 | +10 | +14 | +1.219 | +84.17 |
| Both | All | combined vs matchup | 64 | 16 | 4 | +18.75 | +11 | +14 | +1.352 | +87.81 |
| Both | All | combined vs coverage | 64 | 17 | 2 | +23.44 | +12 | +16 | +1.484 | +92.68 |
| Both | All | matchup vs rule | 64 | 1 | 1 | +0.00 | -1 | +0 | -0.133 | -3.64 |
| Both | All | trade vs combined | 64 | 7 | 5 | +3.12 | +3 | +3 | +0.094 | +20.03 |
| Both | All | trade vs rule | 64 | 19 | 5 | +21.88 | +13 | +17 | +1.312 | +104.20 |

### Season sensitivity

Each omission column shows the title rate difference in percentage points on the other three seasons. Flat years include unchanged championships and offsetting flips.

| Profile | Comparison | Better / flat / worse | Omit 2022 | Omit 2023 | Omit 2024 | Omit 2025 |
|---|---|---|---:|---:|---:|---:|
| espn | combined vs rule | 2 / 0 / 2 | +0.00 | +4.17 | +16.67 | +16.67 |
| espn | combined vs matchup | 2 / 1 / 1 | +4.17 | +4.17 | +12.50 | +16.67 |
| espn | combined vs coverage | 4 / 0 / 0 | +12.50 | +12.50 | +12.50 | +12.50 |
| espn | matchup vs rule | 1 / 2 / 1 | -4.17 | +0.00 | +4.17 | +0.00 |
| espn | trade vs combined | 2 / 2 / 0 | +4.17 | +8.33 | +4.17 | +8.33 |
| espn | trade vs rule | 2 / 1 / 1 | +4.17 | +12.50 | +20.83 | +25.00 |
| yahoo | combined vs rule | 4 / 0 / 0 | +20.83 | +29.17 | +29.17 | +33.33 |
| yahoo | combined vs matchup | 4 / 0 / 0 | +20.83 | +29.17 | +29.17 | +33.33 |
| yahoo | combined vs coverage | 4 / 0 / 0 | +29.17 | +33.33 | +37.50 | +37.50 |
| yahoo | matchup vs rule | 0 / 4 / 0 | +0.00 | +0.00 | +0.00 | +0.00 |
| yahoo | trade vs combined | 1 / 1 / 2 | +0.00 | -8.33 | +4.17 | +4.17 |
| yahoo | trade vs rule | 3 / 1 / 0 | +20.83 | +20.83 | +33.33 | +37.50 |
| Both | combined vs rule | 3 / 1 / 0 | +10.42 | +16.67 | +22.92 | +25.00 |
| Both | combined vs matchup | 3 / 1 / 0 | +12.50 | +16.67 | +20.83 | +25.00 |
| Both | combined vs coverage | 4 / 0 / 0 | +20.83 | +22.92 | +25.00 | +25.00 |
| Both | matchup vs rule | 1 / 2 / 1 | -2.08 | +0.00 | +2.08 | +0.00 |
| Both | trade vs combined | 2 / 1 / 1 | +2.08 | +0.00 | +4.17 | +6.25 |
| Both | trade vs rule | 3 / 0 / 1 | +12.50 | +16.67 | +27.08 | +31.25 |

### Decisions exercised

Counts across all years. Fills are mandatory acquisitions. Requests count individual title-engine claims. Wins on the wire include rule upgrades for rule and matchup. Partial means some but not all requests cleared. Short means the projected starters were used because either side lacked a full lineup.

| Profile | Arm | Fills | Title windows | Requests | Wins on wire | Plans | Partial | Lineup changes | Unit switches | Short | Offers | Accepted |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| espn | combined | 67 | 471 | 488 | 300 | 136 | 97 | 5 | 246 | 1 | 0 | 0 |
| espn | coverage | 85 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| espn | matchup | 80 | 0 | 0 | 180 | 0 | 0 | 1 | 218 | 0 | 0 | 0 |
| espn | rule | 80 | 0 | 0 | 183 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| espn | trade | 65 | 477 | 484 | 300 | 134 | 98 | 6 | 261 | 2 | 27 | 13 |
| yahoo | combined | 96 | 485 | 644 | 474 | 173 | 104 | 2 | 328 | 2 | 0 | 0 |
| yahoo | coverage | 98 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| yahoo | matchup | 95 | 0 | 0 | 161 | 0 | 0 | 2 | 192 | 1 | 0 | 0 |
| yahoo | rule | 95 | 0 | 0 | 162 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| yahoo | trade | 82 | 492 | 621 | 474 | 165 | 89 | 2 | 336 | 2 | 30 | 19 |

## Multiple competing waiver requests (19 December 2026)

### Protocol frozen before replay

Use fresh i = 701–708 in each profile and 2022–25 season with the previous
championship replay's seed, seat, draft, scoring, mandatory coverage, weekly
unit pool, playoff advancement, and simulation settings. No trades. Replay
each draft four ways. Our manager uses confirmed title singles and plans or
the three-request volume control. Both use matchup lineups and streaming.
Rivals submit either one request or up to three, fixed before clearance.
Each rival ranks healthy candidates by season value times independent
lognormal noise (15% log SD as in the draft, shared by player and rival
across paths that week). Require a real projected season-value improvement
of 1.5 or more over a legal unprotected bench cut, using distinct cuts.
The one-request list is the first entry of the longer list. Losing or illegal
requests preserve priority. A win moves that team to the back immediately.
Use the same rolling process for all teams until queues are exhausted.

Primary outcome is title count versus the volume control under three rival
requests. Also measure the change in this paired advantage from one to three
rival requests, playoffs, regular wins and points, and actual requests won,
contested and lost in simulation. Report all seasons, paired flips and
leave-one-year-out sensitivity. Require overall gains, gains in multiple
years and deterioration in at most one year per format. Small counts warrant
deferral. No tuning. These rivals stress the competition assumption. Check
the observed archive separately before generalizing to live leagues.

### Reproducing the competition test

Protocol `effa9986`, implementation `0053ff14`. Read the
[draft outcomes](reports/rival_queues.csv) or regenerate the tables offline.
The optional archive check reads local league files and prints aggregates.

```bash
.venv/bin/python scripts/score_rival_queues.py reports/rival_queues.csv --observed
.venv/bin/python -m pytest -q tests/test_rival_queues.py tests/test_championship_replay.py
```

For a full rerun use the Python 3.11 public inputs and coverage check from
“Championship strategy replay” above. Use a fresh output folder. A rerun
skips existing pairs, so reuse a folder only with identical code and inputs.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 STREAMER_CREDIT_FREE=1 PYTHONHASHSEED=0
work=$(mktemp -d)
for part in units espn yahoo
do
    .venv/bin/python scripts/championship_inputs.py "$work" "$part"
done
.venv/bin/python scripts/grade_championship.py "$work" --coverage
.venv/bin/python scripts/grade_rival_queues.py "$work" "$work/pairs"
.venv/bin/python scripts/score_rival_queues.py "$work/pairs" --save "$work/results.csv"
```

The same historical input limitations apply, including weekly status and
closing lines that may arrive after waivers, the cancelled game treated as a
bye, shared NFL outcomes across seeds, and possible overlap with model
development. Protection covers the best lineup. The rival injury filter
excludes long-term outs, so temporarily unavailable players can be stashes.
Coverage precedes optional claims. Each successful optional add rolls
priority. Rosters are rechecked at execution, with cuts available next week.

### Observed competition

Archive at `74ee45c9`, 2026 Weeks 8–15. Compare the last pre-clearance
waiver pool with the first Wednesday observation from 4 am to before 5 pm ET.
Count each rival holding at least one of those players once per week.

|Format|Weeks|Player-weeks|Rival|Ours|Free|Waiver|Missing|Rival team-weeks with ≥1 / ≥2 pickups|Confirmed rival waiver adds in pool|
|---|---:|---:|---:|---:|---:|---:|---:|---|---:|
|ESPN|8|2400|39|9|2337|15|0|26 / 8|5|
|Yahoo|8|800|27|4|732|34|3|20 / 6|0|

Repeated pickups occur in both leagues. The capped pools include other
positions, coverage needs and pickups after clearance. Transaction coverage
is incomplete. Zero confirmations on Yahoo leaves the count unknown.
Neither feed identifies losing requests. These snapshots cannot estimate
how often rivals request the same player or calibrate the simulated cap.

### Matched outcomes

E is the title engine and V is the three-request volume rule. Gain and loss
count drafts where only one policy won the title. Wins and points are
regular-season means. Net is the difference in titles.

|Format|Rival cap|Year|Drafts|Titles E/V|Gain/loss|Net|Playoffs E/V|Wins E/V|Points E/V|
|---|---:|---|---:|---|---|---:|---|---|---|
|espn|1|2022|8|3/2|2/1|+1|7/6|7.75/7.38|1733.7/1729.6|
|espn|1|2023|8|0/1|0/1|-1|2/3|6.50/6.38|1615.6/1619.4|
|espn|1|2024|8|0/1|0/1|-1|4/5|6.50/6.62|1723.7/1742.0|
|espn|1|2025|8|1/0|1/0|+1|5/7|8.88/9.00|1845.3/1806.3|
|espn|1|all|32|4/4|3/3|+0|18/21|7.41/7.34|1729.6/1724.3|
|espn|3|2022|8|2/2|2/2|+0|7/7|7.62/7.69|1741.7/1728.1|
|espn|3|2023|8|0/0|0/0|+0|4/4|6.50/6.75|1652.0/1617.7|
|espn|3|2024|8|2/0|2/0|+2|6/5|7.50/6.88|1760.6/1723.3|
|espn|3|2025|8|1/1|0/0|+0|7/5|9.12/8.38|1890.6/1800.0|
|espn|3|all|32|5/3|4/2|+2|24/21|7.69/7.42|1761.2/1717.3|
|yahoo|1|2022|8|1/0|1/0|+1|7/7|9.88/8.88|1908.7/1807.8|
|yahoo|1|2023|8|2/3|2/3|-1|6/6|8.12/8.25|1826.0/1775.3|
|yahoo|1|2024|8|1/0|1/0|+1|4/5|7.62/7.88|1803.4/1726.3|
|yahoo|1|2025|8|0/1|0/1|-1|6/5|9.50/8.50|1861.0/1786.4|
|yahoo|1|all|32|4/4|4/4|+0|23/23|8.78/8.38|1849.8/1774.0|
|yahoo|3|2022|8|1/1|1/1|+0|4/4|7.38/7.38|1745.8/1702.1|
|yahoo|3|2023|8|0/0|0/0|+0|6/4|8.25/7.25|1808.2/1773.5|
|yahoo|3|2024|8|0/0|0/0|+0|4/2|7.38/6.62|1772.1/1720.3|
|yahoo|3|2025|8|2/1|2/1|+1|6/5|8.62/8.00|1885.2/1790.3|
|yahoo|3|all|32|3/2|3/2|+1|20/15|7.91/7.31|1802.8/1746.5|
|both|1|2022|16|4/2|3/1|+2|14/13|8.81/8.12|1821.2/1768.7|
|both|1|2023|16|2/4|2/4|-2|8/9|7.31/7.31|1720.8/1697.4|
|both|1|2024|16|1/1|1/1|+0|8/10|7.06/7.25|1763.6/1734.1|
|both|1|2025|16|1/1|1/1|+0|11/12|9.19/8.75|1853.2/1796.4|
|both|1|all|64|8/8|7/7|+0|41/44|8.09/7.86|1789.7/1749.1|
|both|3|2022|16|3/3|3/3|+0|11/11|7.50/7.53|1743.7/1715.1|
|both|3|2023|16|0/0|0/0|+0|10/8|7.38/7.00|1730.1/1695.6|
|both|3|2024|16|2/0|2/0|+2|10/7|7.44/6.75|1766.3/1721.8|
|both|3|2025|16|3/2|2/1|+1|13/10|8.88/8.19|1887.9/1795.2|
|both|3|all|64|8/5|7/4|+3|44/36|7.80/7.37|1782.0/1731.9|

|Format|Net at 1|Net at 3|Change|Net at 3 omitting 2022 / 23 / 24 / 25|
|---|---:|---:|---:|---|
|espn|+0|+2|+2|+2 / +2 / +0 / +2|
|yahoo|+0|+1|+1|+1 / +1 / +1 / +0|
|both|+0|+3|+3|+3 / +3 / +1 / +2|

|Format|Cap|Policy|Weeks|Filed|Contested|Won|Lost|Invalid|Rival weeks|Multi|Filed|Won|Repeat|
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|espn|1|engine|455|491|287|264|227|0|4089|0|4066|1969|0|
|espn|1|volume|458|1129|773|430|694|5|4086|0|4056|1955|0|
|espn|3|engine|471|457|389|207|250|0|4073|3673|10589|3544|569|
|espn|3|volume|462|1163|1117|333|828|2|4082|3693|10657|3459|544|
|yahoo|1|engine|471|680|404|338|342|0|5737|0|5715|2303|0|
|yahoo|1|volume|466|1203|843|410|783|10|5742|0|5705|2280|0|
|yahoo|3|engine|455|669|609|219|450|0|5753|5323|15259|4080|473|
|yahoo|3|volume|446|1170|1137|254|908|8|5762|5362|15292|4011|484|

Weeks are active team-weeks after Week 1. Contested means another team
queued that player, even if the request later became invalid. Lost means
the player was taken first. Invalid means an available add could no longer
be completed legally. The last five columns describe rivals, with Multi
and Repeat counting team-weeks with multiple submissions and multiple
wins respectively. Totals include only optional claims.

### Decision

Defer a championship advantage claim in both formats. Under heavier
competition the engine won 8/64 versus 5/64, with seven paired gains and
four losses. All of ESPN's net gain came in 2024 and all of Yahoo's in
2025. Neither clears the multiple-year requirement. At one rival request
both formats tied overall. The wider combined margin at three came from
fewer control titles. The engine itself won eight at either cap. The
previous 21 versus 12 comparison used different seeds and rival behavior.
It cannot measure the effect of increasing competition.

The engine reached the playoffs 44 versus 36 times with the higher cap,
averaging 0.43 more wins and 50.1 more regular-season points. Points
improved in all eight format-years. Rivals queued 998/1126 engine targets
versus 691/1171 with the lower cap. The engine won 426/1126 requests versus
587/2333 for the volume rule. Heavy competition is a stress scenario,
with multiple submissions in over 90% of rival team-weeks across the two
formats combined. Keep live policy unchanged. Collect more pre-clearance
forecasts paired with confirmed transactions before estimating how often
a real claim succeeds. Continue to distinguish missing observations from
uncontested claims.

## Rival pickup volume and championship replication (19 December 2026)

### Protocol fixed before scoring

Use 24 new drafts per format and year, 2022–25, i = 801–824 with the
same seed, seat and engine settings as “Multiple competing waiver
requests”. Pair the engine and volume rule on each draft, including the
same lineup and streaming optimizer. No trades. Keep mandatory coverage,
rolling priority and active playoff teams. Do not tune on these results.

Use 2026 Weeks 8–15 per format at `18e8763c`. Measure the distribution
of Wednesday pickups across rival teams from the last pre-clear waiver
pool. Use observed holdings and count confirmed waiver executions in that
window even if subsequently dropped, deduplicating by team and player.
Require all rival slots observed. Check missing listings and forecast
eligibility separately. Keep zero-pickup weeks. Sample one whole observed
week uniformly with replacement per simulated week, randomly assign its
pickup counts to all rival seats and ignore eliminated seats. Treat counts
as desired optional skill additions. Retain the prior noisy rival ranking
and legal bench upgrade threshold. Allow up to two same-position backup
options per cut after primary choices, skipping remaining alternatives on
success. This approximates replacement requests when targets collide.
Check achieved pickup and repeat rates against the observed targets.
Hidden claims, positions and precise waiver versus free pickup mix remain
unidentified. This is a retrospective scenario using later behavior and
historical scores, not a prospective forecast test.

Primary metric is paired title difference per format. Require positive
overall change, gains in at least two seasons, losses in at most one,
positive net after omitting any year and a two-sided exact paired sign
test below .025 per format (two comparisons). Report all seasons, title
flips, playoffs, regular wins and points. Drafts share NFL outcomes, so
even a pass establishes only simulation evidence. No live change.

### What the transaction archive supports

Protocol `cce1d04f`, implementation `7c222557`. The
[weekly aggregate file](reports/pickup_history.csv) stores sorted counts
with no manager linkage. Rival slots were present in every Wednesday
snapshot. In the table below, active means at least one pickup and repeat
means two or more. Counts use the union of observed rival holdings and
matching executed waiver adds from the pre-clear pool.

|League|Weeks|Rival team-weeks|Player-weeks|Missing listings|Pickups|Active|Repeat|Matched waiver executions|Eligible forecasts|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|ESPN|8|72|2400|0|39|26|8|5|0|
|Yahoo|8|104|800|3|27|20|6|0|0|

The last pre-clear sync before 2 am Wednesday ET defines the pool. The
first Wednesday sync from 4 am to before 5 pm ET defines holdings. None
of those morning snapshots had a successful execution feed read at sync.
Subsequent ESPN history confirmed five Week 15 pickups, all already in
the holdings. The sixth recorded rival waiver add was on Friday. Yahoo
had no execution history. ESPN's 641 forecast rows were too late for
these windows and Yahoo had none. No forecast accuracy score is available.

These counts describe visible pickups from a capped listing. An empty week
means no pickups observed in that pool. Missing listings remain unknown.
The sample mixes waiver and free adds, all positions and potential coverage
needs. The replay assigns that volume to optional skill upgrades after
coverage, which can overstate pressure. Conversely omitted players,
eliminated teams and unfilled requests can lower simulated volume. Weekly
resampling preserves bursts but discards persistent manager tendencies.
The conditional alternatives are assumptions. Rival request counts include
unused backups and contested counts include listed alternatives. Use
realized wins for the pickup comparison.

### Reproduction

From a checkout with [the paired panel](reports/pickup_replay.csv), the
first command reproduces all scores offline. The second regenerates the
volume input given the league archives at `18e8763c`.

```bash
.venv/bin/python scripts/score_pickup_replay.py reports/pickup_replay.csv reports/pickup_history.csv
.venv/bin/python scripts/pickup_history.py /tmp/pickup-history.csv
.venv/bin/python -m pytest -q tests/test_pickup_replay.py tests/test_rival_queues.py tests/test_championship_replay.py
```

For the full simulation, use the same Python 3.11 public inputs and
coverage audit as “Championship strategy replay”. Use a new output
directory unless resuming the identical code, settings and files.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 STREAMER_CREDIT_FREE=1 PYTHONHASHSEED=0
work=$(mktemp -d)
for part in units espn yahoo
do
    .venv/bin/python scripts/championship_inputs.py "$work" "$part"
done
.venv/bin/python scripts/grade_championship.py "$work" --coverage
.venv/bin/python scripts/grade_pickup_replay.py "$work" reports/pickup_history.csv "$work/pairs"
.venv/bin/python scripts/score_pickup_replay.py "$work/pairs" reports/pickup_history.csv --save "$work/results.csv"
```

### Matched draft results

E denotes the engine, V the three-request rule. Gains and losses count
drafts won by only one of the policies. Wins and points are regular-season
means. Paired tests use discordant titles only, with ties omitted. The
combined totals are descriptive. The previous historical input limitations
apply, including closing lines, weekly status timing and the cancelled game
treated as a bye. Earlier draft panels use other rival rules and seeds and
are excluded from the tests.

|Format|Year|Drafts|Titles E/V|Gains/losses|Net|Playoffs E/V|Wins E/V|Points E/V|
|---|---|---:|---|---|---:|---|---|---|
|espn|2022|24|6/5|4/3|+1|19/18|7.96/7.67|1738.2/1721.3|
|espn|2023|24|1/4|1/4|-3|17/18|7.71/7.92|1726.3/1775.9|
|espn|2024|24|7/4|5/2|+3|18/15|7.92/8.04|1757.9/1744.0|
|espn|2025|24|3/6|2/5|-3|17/17|7.29/7.29|1731.4/1711.6|
|espn|all|96|17/19|12/14|-2|71/68|7.72/7.73|1738.4/1738.2|
|yahoo|2022|24|10/5|9/4|+5|21/20|10.00/9.29|1902.0/1850.9|
|yahoo|2023|24|7/6|3/2|+1|19/17|8.69/8.44|1882.6/1858.1|
|yahoo|2024|24|7/7|3/3|+0|20/20|8.29/8.38|1820.5/1811.5|
|yahoo|2025|24|9/6|5/2|+3|19/19|8.88/8.60|1858.6/1833.9|
|yahoo|all|96|33/24|20/11|+9|79/76|8.96/8.68|1865.9/1838.6|
|both|2022|48|16/10|13/7|+6|40/38|8.98/8.48|1820.1/1786.1|
|both|2023|48|8/10|4/6|-2|36/35|8.20/8.18|1804.4/1817.0|
|both|2024|48|14/11|8/5|+3|38/35|8.10/8.21|1789.2/1777.8|
|both|2025|48|12/12|7/7|+0|36/36|8.08/7.95|1795.0/1772.8|
|both|all|192|50/43|32/25|+7|150/144|8.34/8.20|1802.2/1788.4|

|Format|Net omitting 2022 / 23 / 24 / 25|Paired p|Decision|
|---|---|---:|---|
|espn|-3 / +1 / -5 / +1|0.84502|defer|
|yahoo|+4 / +8 / +9 / +6|0.14961|defer|

|Format|Source|Team-weeks|Pickups|Per week|Any|Two or more|
|---|---|---:|---:|---:|---:|---:|
|espn|observed|72|39|0.542|36.1%|11.1%|
|espn|engine target|12227|6605|0.540|36.0%|10.9%|
|espn|engine realized|12227|5666|0.463|33.9%|8.6%|
|espn|volume target|12243|6617|0.540|36.0%|10.9%|
|espn|volume realized|12243|5580|0.456|33.7%|8.4%|
|yahoo|observed|104|27|0.260|19.2%|5.8%|
|yahoo|engine target|17183|4609|0.268|19.7%|6.0%|
|yahoo|engine realized|17183|3894|0.227|18.1%|4.1%|
|yahoo|volume target|17208|4616|0.268|19.8%|6.0%|
|yahoo|volume realized|17208|3869|0.225|18.0%|4.1%|

|Format|Policy|Filed|Won|Lost|Invalid|Won share|
|---|---|---:|---:|---:|---:|---:|
|espn|engine|1483|893|590|0|60.2%|
|espn|volume|3222|1646|1546|30|51.1%|
|yahoo|engine|1807|1316|491|0|72.8%|
|yahoo|volume|3158|2081|1024|53|65.9%|

### Decision

Defer both formats. The engine won 50/192 versus 43/192 and reached the
playoffs 150 versus 144 times. ESPN lost two net titles, slipped in two
years and was essentially flat on points. Yahoo gained nine, finished
level or ahead in all four years and stayed positive on every year
omission. Its 20 gains versus 11 losses still fell short of the paired
evidence threshold. These results do not establish a live championship
advantage or justify changing the live policy.

Rivals achieved 84–86% of sampled pickup targets after competition and
roster restrictions. Against the engine, ESPN rivals averaged 0.463
pickups per team-week versus 0.542 observed and Yahoo 0.227 versus 0.260.
Both also fell short on multiple pickups. The engine won a higher share
of its requests but made fewer successful adds. A selective policy can
raise hit rate without improving title outcomes. Prioritize investigating
ESPN's missed upgrades on the paired loss paths, retaining all winning
paths as controls. Use fresh data for any subsequent adoption decision.

## ESPN waiver decision audit (19 December 2026)

### Diagnostic and frozen fresh test

Trace all 96 ESPN engine drafts at `472ff4e3` (i = 801–824). At each
active clearance, run both the actual engine queue and the three-request
rule independently from the same post-coverage engine board. Keep rival
targets, alternatives and order unchanged. Restore the board after each
comparison. Reconcile the actual season against every archived engine
field. Compare engine-only title winners, rule-only winners and ties
using the original full-season paths. These are descriptive groups.

For each optional claim record execution and the add and cut's realized
points over that week and the next two, capped at Week 17. As in the
replay, no player score contributes zero points. These overlapping raw
player totals can favor higher scoring positions and ignore bench use.
They diagnose opportunities, not changes in lineup score or title odds.
Count visible lean/wait singles whose net would meet the claim threshold
if the priority charge were removed, holding the rest fixed. That check
cannot reconstruct omitted candidates, changes in plans or future costs.

The first traces suggested both unclaimed upgrades and swaps for lower
projected value. Before running any new seeds, fix two separate tests.

* Idle fallback. Only if the engine submits nothing, use the first safe
  upgrade in the volume queue, retaining its 1.5 edge and starter protection.
* Drop guard. Omit requests with strictly negative projected season value
  change, preserving the order of the rest. The replay checks legality at
  execution. This deliberately tests a blunt filter across positions.

Use 12 fresh ESPN drafts (i = 901–912) per year for 2022–25. Compare each
against the unchanged engine and show the volume control on those drafts.
Use the measured pickup replay settings throughout. No trades. Require
positive paired title difference, gains in multiple seasons, at most one
losing season, positive after excluding any one year and a two-sided exact
paired sign test below .025 against the engine per candidate. Shared NFL
results and repeated use of these four years limit inference. No tuning or
live change from this test.

### Same-board findings

[All requests and idle windows](reports/espn_claim_trace.csv) use public
NFL player keys. Request zero marks an empty queue. Each engine window
appears in both policies. Shared window counts repeat across requests.
Priority crossings count visible singles once per window. Priority overlap
counts rule-only wins for those targets. A rule-only win is a player the
rule acquired on the copied board who was absent from the engine's
post-clear roster. The title outcome labels refer to the engine versus the
original full-season control, not the one-week comparisons.

|Engine title outcome|Drafts|Weeks|No request|Priority crossings|Rule-only wins|While idle|Priority overlap|
|---|---:|---:|---:|---:|---:|---:|---:|
|gain|12|192|100|11|216|141|2|
|loss|14|202|98|37|227|139|4|
|same|70|1011|539|115|1170|764|17|
|all|96|1405|737|163|1613|1044|23|

The rule won at least one add in 686 idle windows. Of those adds, 756 outscored the cut and 10 tied.

|Group|Won|Mean add|Mean cut|Net|Cut outscored add|
|---|---:|---:|---:|---:|---:|
|engine all|893|37.52|19.70|+17.82|195|
|engine exclusive|496|32.02|19.17|+12.85|131|
|engine same position|556|38.54|19.64|+18.90|113|
|engine different position|337|35.84|19.80|+16.04|82|
|engine title gains|120|37.45|18.17|+19.28|27|
|engine title losses|128|36.20|18.06|+18.13|22|
|engine negative projected upgrade|80|29.86|15.24|+14.62|21|
|engine nonnegative projected upgrade|813|38.28|20.14|+18.14|174|
|volume all|2010|39.32|21.28|+18.04|510|
|volume exclusive|1613|38.07|21.28|+16.79|428|
|volume idle|1044|37.35|21.19|+16.15|278|
|volume active|569|39.41|21.43|+17.97|150|
|volume same position|1045|40.17|22.11|+18.06|267|
|volume different position|965|38.40|20.38|+18.02|243|
|volume title gains|274|37.39|21.16|+16.23|69|
|volume title losses|285|38.40|21.51|+16.89|78|

All 96 original engine paths matched every archived season field. The rule
won 2,010 pickups on engine boards, compared with 1,646 on its own evolving
boards. Repeatedly passing on a player can expose the same opportunity
again. Across engine boards, passing was common even in title gains
(100/192 weeks versus 98/202 in losses). Only 23/1,613 extra rule wins
overlapped a visible priority crossing. Priority crossings were more
frequent in title losses, but only four of 227 rule-only wins in those
drafts matched one. No basis here for broadly discounting priority.

Dropped players beat engine additions in 195/893 swaps, including 21/80
projected downgrades. Even those downgrades gained raw points on average.
Cuts were no more frequently costly on title-loss paths than on gain paths.
The volume rule often found productive players, but those raw points
might have stayed on the bench. Full-season policy tests below allow
priority, availability, lineups and playoff opponents to evolve.

### Reproduction

Frozen protocol and tracer `8769ccfb`, fresh policies `c34244a3`. For the
offline tables use the committed files and current scoring scripts.

```bash
.venv/bin/python scripts/score_espn_trace.py reports/espn_claim_trace.csv
.venv/bin/python scripts/grade_espn_policies.py reports/espn_policies.csv
.venv/bin/python -m pytest -q tests/test_espn_claim_audit.py tests/test_rival_queues.py tests/test_pickup_replay.py tests/test_championship_replay.py
```

For a full simulation use Python 3.11 and the audited public inputs from
“Championship strategy replay”. Use fresh output directories. Keep the
committed pickup history fixed. The same limitations apply, including
incomplete transaction evidence, simulated pickup shortfalls, weekly
status timing, closing lines and the cancelled game treated as a bye.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 STREAMER_CREDIT_FREE=1 PYTHONHASHSEED=0
work=$(mktemp -d)
for part in units espn yahoo
do
    .venv/bin/python scripts/championship_inputs.py "$work" "$part"
done
.venv/bin/python scripts/grade_championship.py "$work" --coverage
.venv/bin/python scripts/trace_espn.py "$work" "$work/traces"
.venv/bin/python scripts/score_espn_trace.py "$work/traces" --save "$work/trace.csv"
.venv/bin/python scripts/grade_espn_policies.py "$work/fresh" --inputs "$work" --save "$work/policies.csv"
```

### Fresh ESPN drafts

[All paths](reports/espn_policies.csv). Net and paired flips are relative
to the engine. Wins and points are regular-season means. Volume is the
three-request control. Tests exclude tied title outcomes.

|Year|Policy|Drafts|Titles|Gain/loss vs engine|Net|Playoffs|Wins|Points|Filed|Won|
|---|---|---:|---:|---|---:|---:|---:|---:|---:|---:|
|2022|engine|12|1|0/0|+0|10|8.83|1722.8|215|125|
|2022|volume|12|1|1/1|+0|10|8.17|1772.1|426|202|
|2022|idle|12|1|1/1|+0|7|7.42|1711.1|302|162|
|2022|guard|12|0|0/1|-1|10|8.50|1735.8|209|121|
|2023|engine|12|3|0/0|+0|10|8.08|1748.0|218|132|
|2023|volume|12|3|2/2|+0|9|8.17|1742.9|409|214|
|2023|idle|12|2|1/2|-1|8|7.92|1743.0|275|152|
|2023|guard|12|0|0/3|-3|10|7.75|1746.2|202|117|
|2024|engine|12|3|0/0|+0|6|7.50|1734.4|151|84|
|2024|volume|12|4|2/1|+1|10|8.08|1726.0|420|232|
|2024|idle|12|1|0/2|-2|8|7.75|1735.0|248|132|
|2024|guard|12|2|0/1|-1|6|7.25|1727.3|155|84|
|2025|engine|12|1|0/0|+0|7|7.33|1719.8|169|101|
|2025|volume|12|1|1/1|+0|10|7.92|1740.0|388|198|
|2025|idle|12|1|0/0|+0|6|6.58|1685.7|250|136|
|2025|guard|12|1|0/0|+0|8|7.17|1693.2|164|94|
|all|engine|48|8|0/0|+0|33|7.94|1731.3|753|442|
|all|volume|48|9|6/5|+1|39|8.08|1745.3|1643|846|
|all|idle|48|5|2/5|-3|29|7.42|1718.7|1075|582|
|all|guard|48|3|0/5|-5|34|7.67|1725.6|730|416|

|Policy|Net omitting 2022 / 23 / 24 / 25|Paired p|Decision|
|---|---|---:|---|
|idle|-3 / -2 / -1 / -3|0.45312|defer|
|guard|-4 / -2 / -4 / -5|0.06250|defer|

### Decision

Reject both changes for deployment. The idle fallback landed 140 more
claims but lost three net championships and four playoff berths. The
drop guard gained one playoff berth but lost five titles without a
paired title gain. Neither showed a net title gain in any year. The
shortfall persisted when any one season was removed. The small number
of title flips limits evidence about the true size or direction of harm.

The three-request control reached 39 playoffs versus 33 and won 9 titles
versus 8. Its single net title gain came in 2024. This does not establish
a durable advantage or isolate the cause of the prior ESPN deficit.
Next distinguish player selection from queue depth by testing conditional
backups after a contested first choice, holding the engine's initial
target and drop fixed. Use fresh seeds. No production or page change.

## Conditional ESPN waiver backups (19 December 2026)

### Protocol frozen before simulation

Compare the unchanged title engine with the same engine plus conditional
backups on 48 fresh ESPN drafts, i = 951–962 in each season 2022–25.
Use the measured pickup replay's draft, rolling priority, rival behavior,
weekly optimizer, scoring and playoffs. No trades. Same seeds, rotating
seats and observed pickup history in each pair. Keep every original
request in order. Never add a request to an idle week.

Before clearance reserve all original targets. For each distinct cut
used once, preselect up to two unused same-position alternatives to
the target in descending season value. Require at least 1.5 over the
original cut, legal roster and clean sanity checks. Activate only when
a rival takes the original target. Append behind all original requests
in loss order. Keep the exact cut. Try the second backup only if the
first is also taken. A win rolls priority and cancels further options
for that cut. Illegal requests never activate alternatives.

Count planned options separately from attempted ones. Report primary
and backup wins, playoff berths, regular wins and points. Primary outcome
is paired championship difference. Retain the previous conservative gate
of positive total, multiple winning years, at most one losing year,
positive after omitting any one year and two-sided exact paired sign
test below .025. No tuning. This tests simulated policy behavior only.

### Reproduction and scope

Protocol `b4014416`, implementation `140f543f`. The
[draft panel](reports/espn_backups.csv) reproduces the tables offline.

```bash
.venv/bin/python scripts/score_espn_backups.py reports/espn_backups.csv
.venv/bin/python -m pytest -q tests/test_espn_backups.py tests/test_espn_claim_audit.py tests/test_rival_queues.py tests/test_pickup_replay.py tests/test_championship_replay.py
```

For a full run, use Python 3.11 and the public inputs described in
“Championship strategy replay”. Use the frozen 2026 pickup history
in the repository and fresh output directories.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 STREAMER_CREDIT_FREE=1 PYTHONHASHSEED=0
work=$(mktemp -d)
for part in units espn yahoo
do
    .venv/bin/python scripts/championship_inputs.py "$work" "$part"
done
.venv/bin/python scripts/grade_championship.py "$work" --coverage
.venv/bin/python scripts/grade_espn_backups.py "$work" "$work/pairs"
.venv/bin/python scripts/score_espn_backups.py "$work/pairs" --save "$work/results.csv"
```

Seeds are 1000 × year + i. The managed seat is i modulo ten. The same
historical limitations apply, including shared NFL outcomes, weekly
statuses and closing lines that may arrive after clearance, and the
cancelled game treated as a bye. The sampled rival budgets reflect
eight Wednesday snapshots with incomplete transaction coverage. Losing
rival claims are unobserved. The simulation assumes a queue can use
the same conditional drop and preserve priority after failure. It
does not verify platform execution or submit claims.

### Fresh draft results

Primary attempts exclude backups. The original queue stays first on a
given board. A successful backup can change later weeks' rosters, priority,
opponents and subsequent primary requests. Covered counts original targets
with at least one alternative. Planned counts all alternatives. Activated
counts covered targets lost to a rival. Lost, invalid and won refer to
backup attempts. Second wins are included in won. Gains and losses count
drafts where only the backup policy or only the engine won the championship.

|Season|Policy|Drafts|Titles|Playoffs|Mean wins|Mean points|Primary attempts|Primary wins|Total wins on wire|
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
|2022|engine|12|2|8|8.67|1742.5|156|97|97|
|2022|backups|12|1|7|8.17|1739.5|166|95|142|
|2023|engine|12|0|9|8.08|1736.9|215|133|133|
|2023|backups|12|3|11|8.50|1739.1|193|116|167|
|2024|engine|12|2|9|7.58|1762.1|188|109|109|
|2024|backups|12|2|9|7.92|1772.5|187|100|147|
|2025|engine|12|3|10|7.17|1714.3|152|93|93|
|2025|backups|12|1|9|7.08|1708.2|169|100|151|
|all|engine|48|7|36|7.88|1738.9|711|432|432|
|all|backups|48|7|36|7.92|1739.8|715|411|607|

|Season|Gains/losses|Net titles|Covered|Planned|Activated|Attempts|Lost|Invalid|Won|Second wins|Drafts with wins|
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|2022|0/1|-1|125|239|55|75|28|0|47|14|12|
|2023|3/0|+3|144|266|62|86|35|0|51|17|12|
|2024|2/2|+0|132|233|61|87|40|0|47|20|12|
|2025|1/3|-2|119|227|54|69|18|0|51|13|12|
|all|6/6|+0|520|965|232|317|121|0|196|64|48|

Net titles omitting 2022 / 23 / 24 / 25 were +1 / -3 / +0 / +2. Paired p = 1.00000. Decision was defer.

### Decision

Keep the existing engine. Backups filled 196/232 activated slots (84.5%),
including 64 on the second option. All 48 candidate paths used at least
one successful backup. They won 21 fewer primary claims and 175 more
total claims. The primary difference can reflect changing boards as
well as priority expenditure. Average points rose by less than one
over the regular season. Both arms made 36 playoffs and won seven
titles. Six title gains were offset by six losses. Only 2023 improved,
and two seasons deteriorated. The result fails the adoption rule and
leaves the true effect uncertain. No live policy or page change.

## ESPN waiver starts and priority audit (19 December 2026)

### Diagnostic fixed before replay

Reproduce all 96 paths of the conditional backup comparison at `92f05ac1`.
Track every optional primary and backup win as a separate stint. End at
a drop, elimination or season end. Count starts only in actual fantasy
matchups, including playoffs. Omit playoff byes. For each start hold all
other starters fixed and allow legal flex reassignment. Choose the highest
projected available bench replacement before reading realized points.
Report unfillable starts separately. Individual differences can reuse the
same bench player. Do not interpret their sum as a team score change.

Replay each active optional clearance with identical post-coverage board,
queues and rivals, restoring priority spent at the most recent winning
clearance while honoring subsequent rival rotations. Separately waive
only backup rotations since the last successful primary. Retain actual
rival rotations and reset after a primary. Report primary targets gained
and displaced in each shadow clearance. These local counterfactuals
cannot be accumulated into one attainable alternative season. No tuning
or live changes.

### Reproduction

Protocol `90a688d1`, tracing code `c017c086`. Reproduce the tables offline
from [stints](reports/espn_stints.csv), [priority](reports/espn_priority.csv)
and [archived outcomes](reports/espn_backups.csv).

```bash
.venv/bin/python scripts/score_waiver_usage.py reports
.venv/bin/python -m pytest -q tests/test_waiver_usage.py tests/test_espn_backups.py tests/test_rival_queues.py
```

For the full replay use the Python 3.11 public inputs and coverage audit
from “Championship strategy replay” and the frozen pickup history. The
same limitations apply, including week-level status and closing lines,
the cancelled game treated as a bye, shared NFL outcomes, incomplete
transaction evidence and simulated rival participation.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 STREAMER_CREDIT_FREE=1 PYTHONHASHSEED=0
work=$(mktemp -d)
for part in units espn yahoo
do
    .venv/bin/python scripts/championship_inputs.py "$work" "$part"
done
.venv/bin/python scripts/grade_championship.py "$work" --coverage
.venv/bin/python scripts/trace_waiver_usage.py "$work" "$work/traces"
.venv/bin/python scripts/score_waiver_usage.py "$work/traces" --save "$work"
```

### Reading the traces

The unit is a won optional claim. Depth zero marks a primary, one and two
the alternatives. A reacquisition starts a new stint. Dropped zero means
the player remained held at the last active week. Games count team matchups
while held, including weeks when the player was unavailable. Starts stores
arrays of week, realized player points, bench alternative key and its
realized points. The last two entries are null if no replacement could
maintain the lineup size. Scores use the replay's original player-week
lookup, including zero for absent scores. Unfilled means no eligible bench
alternative. Above bench counts strictly positive paired differences.
Mean edge is per paired start. Other points include draft picks still held,
mandatory coverage and streamed units. Only the team scoring breakdown
adds up to actual regular-season scores across drafts.

Each priority row identifies a primary request on the actual board.
Filter `actual == 0` and `saved == 1` for opportunities recovered by
preserving priority at the last winning clearance, or `free == 1` for
restoring only backup priority. The corresponding week fields identify
the latest charge, with zero for none. The free order rolls on every
primary win. Both scenarios honor actual rival rotations before the
window and rerun the full conditional queues inside it. Better rank
counts requests, including several in the same window. Displaced wins
are actual primary wins lost under the changed order. Distinct
player-weeks deduplicate the same NFL opportunity across drafts.
Neither scenario reprices claims, reverses roster moves, redoes mandatory
coverage or changes later windows. Overlapping scenarios must not be added.

### Results

|Year|Policy and claim|Wins|Ever started|Starts|Team games held|Unfilled|Paired|Above bench|Mean edge|
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
|2022|engine primary|97|84|463|769|45|418|250|+3.07|
|2022|backups primary|95|84|418|673|43|375|232|+3.53|
|2022|backups alternate|47|39|110|292|9|101|55|+2.44|
|2023|engine primary|133|115|537|979|53|484|290|+3.05|
|2023|backups primary|116|97|435|760|45|390|245|+3.41|
|2023|backups alternate|51|40|138|290|8|130|91|+4.35|
|2024|engine primary|109|100|472|780|68|404|266|+4.33|
|2024|backups primary|100|88|417|685|63|354|216|+3.86|
|2024|backups alternate|47|36|130|288|5|125|75|+2.76|
|2025|engine primary|93|88|373|659|41|332|210|+3.58|
|2025|backups primary|100|89|346|618|40|306|184|+2.92|
|2025|backups alternate|51|35|117|280|9|108|64|+2.50|
|all|engine primary|432|387|1845|3187|207|1638|1016|+3.48|
|all|backups primary|411|358|1616|2736|191|1425|877|+3.45|
|all|backups alternate|196|150|495|1150|31|464|285|+3.07|
|all|first alternate|132|107|337|746|20|317|190|+2.70|
|all|second alternate|64|43|158|404|11|147|95|+3.87|

|Claim|Period|Starts|Paired|Bench points|Starter points|Difference|
|---|---|---:|---:|---:|---:|---:|
|engine primary|regular|1602|1407|16313.06|20821.64|+4508.58|
|engine primary|playoffs|243|231|2663.08|3850.32|+1187.24|
|backups primary|regular|1402|1229|14325.94|18125.40|+3799.46|
|backups primary|playoffs|214|196|2222.42|3337.38|+1114.96|
|backups alternate|regular|434|405|4554.14|5747.44|+1193.30|
|backups alternate|playoffs|61|59|663.38|896.72|+233.34|

|Policy|Regular starts|Playoff starts|Regular primary points|Regular backup points|Other points|Total points|
|---|---:|---:|---:|---:|---:|---:|
|backups|1836|275|20681.54|6093.18|56737.44|83512.16|
|engine|1602|243|23603.14|0.00|59865.76|83468.90|

|Year|Policy|Priority restored|Requests|Better rank|New wins|Displaced wins|Net|Drafts with new wins|
|---|---|---|---:|---:|---:|---:|---:|---:|
|2022|engine|last clearance|156|100|21|3|+18|10|
|2022|backups|last clearance|166|108|18|2|+16|9|
|2022|backups|backup only|166|37|4|0|+4|4|
|2023|engine|last clearance|215|161|20|1|+19|10|
|2023|backups|last clearance|193|143|28|1|+27|12|
|2023|backups|backup only|193|40|6|0|+6|4|
|2024|engine|last clearance|188|141|24|1|+23|10|
|2024|backups|last clearance|187|142|24|3|+21|10|
|2024|backups|backup only|187|39|5|1|+4|3|
|2025|engine|last clearance|152|105|11|3|+8|8|
|2025|backups|last clearance|169|128|14|2|+12|10|
|2025|backups|backup only|169|52|5|1|+4|4|
|all|engine|last clearance|711|507|76|8|+68|38|
|all|backups|last clearance|715|521|84|8|+76|41|
|all|backups|backup only|715|168|20|2|+18|15|

|Policy|Priority restored|QB|RB|WR|TE|Distinct player-weeks|Mean projection|
|---|---|---:|---:|---:|---:|---:|---:|
|engine|last clearance|15|21|40|0|58|16.33|
|backups|last clearance|15|26|43|0|63|16.76|
|backups|backup only|2|4|14|0|20|15.72|

|Seed|Backup week|Claim week|Player key|Position|Projected|Rank before/after|Effect|
|---|---:|---:|---|---|---:|---|---|
|2022952|9|10|00-0035719|WR|13.71|10/5|recovered|
|2022953|7|8|00-0036322|WR|17.31|9/5|recovered|
|2022954|2|3|00-0037740|WR|16.19|10/8|recovered|
|2022962|10|13|00-0031408|WR|13.70|5/2|recovered|
|2023951|4|9|00-0036358|WR|16.89|3/1|recovered|
|2023951|14|15|00-0036322|WR|13.39|8/4|recovered|
|2023956|6|8|00-0035261|RB|16.77|6/1|recovered|
|2023958|10|11|00-0033040|WR|19.00|9/2|recovered|
|2023958|13|14|00-0034857|QB|20.35|9/3|recovered|
|2023959|7|8|00-0036900|WR|18.58|10/3|recovered|
|2024951|7|12|00-0036555|RB|16.70|5/2|recovered|
|2024951|12|13|00-0036900|WR|19.62|8/2|recovered|
|2024954|4|7|00-0035676|WR|14.75|6/4|recovered|
|2024959|5|6|00-0036963|WR|17.55|10/5|recovered|
|2024959|6|7|00-0033040|WR|15.55|9/5|displaced|
|2024959|6|7|00-0036322|WR|18.60|9/5|recovered|
|2025955|8|9|00-0031381|WR|17.25|10/8|recovered|
|2025956|9|10|00-0034844|RB|14.36|10/7|recovered|
|2025956|9|10|00-0037256|RB|14.71|10/7|displaced|
|2025960|5|6|00-0037228|RB|8.71|10/5|recovered|
|2025960|6|8|00-0034796|QB|0.00|6/2|recovered|
|2025961|10|11|00-0036900|WR|21.04|10/5|recovered|

### Interpretation

All 96 replay paths matched the archived season fields. Of 196 successful
alternates, 150 started at least once (76.5%). The comparable engine figure
was 387/432 (89.6%). Alternates beat the eligible bench option on 285/464
paired starts (61.4%) and averaged +3.07 points. Another 31 starts had no
eligible substitute. The individual comparisons show useful starts, but
the actual team could have held different players without those claims.

Across 48 regular seasons, backup starters scored 6,093.18 points.
Primary starters scored 2,921.60 fewer points and all remaining lineup
sources scored 3,128.32 fewer. The residual was +43.26 points, or +0.90
per draft. These are accounting differences between evolving teams.
They cannot assign a causal loss to a particular cut or start.

Waiving backup priority charges improved rank for 168/715 later primary
requests. On the same boards that recovered 20 primary targets across
15 drafts, including 14 receivers, and displaced two successful targets.
The net of 18 is not an explanation of exactly 18 of the 21 fewer primary
wins across the two strategies. The actual strategies also differed in
rosters, coverage, add targets and matchups. The broader last-clearance
comparison overlaps the backup-only comparison. No championship gain
was demonstrated. Keep the current policy and live presentation unchanged.

## Lineup-aware ESPN waiver backups (19 December 2026)

### Protocol frozen before scoring

Use 48 new ESPN drafts, i = 971–982 in 2022–25. Run each with the current
engine, the original conditional backups and one lineup-aware policy.
Retain the measured pickup replay's drafts, matchups, coverage, rival
budgets, priority, lineups and scoring. No trades. Preserve all primary
requests and cuts. Screen only the original two conditional alternatives
per eligible request. No new claims in idle windows.

Compare the best projected skill lineup with and without the exact swap
on the post-coverage roster, including flex and bench depth. Score the
current week and next two through Week 17, weighting gains and losses
1, 0.75 and 0.5. Use this week's projections now and current rest-of-season
values later, excluding NFL byes, known return restrictions and season-ending
absences. Ignore a known current fantasy bye. Do not anticipate the 2022
cancellation in future lineup estimates. Assume future fantasy games occur.
Reject swaps that reduce filled slots in any evaluated week. Require at
least 1.5 weighted lineup points plus up to 1.5 more for priority, linear
from last to first in the queue, scaled by remaining weeks capped at two.
Rank qualifying backups by net lineup gain. These weights and thresholds
are fixed heuristics. Score each swap independently before other requests
clear. The rank premium approximates future claim cost.

Primary comparison is paired titles against the unchanged engine. Also
compare against the earlier backups. Require positive totals, gains in
multiple years, at most one declining year, positive net omitting any one
year and two-sided exact paired p below .025 for both comparisons. Report
playoffs, regular wins and points, activation and start rates, and paired
bench differences. No tuning on the results.

### Reproduction

Frozen protocol `a814f3d3`, implementation `80e02342`. Regenerate the
tables from the [paired draft outcomes](reports/lineup_backups.csv)
without raw inputs.

```bash
.venv/bin/python scripts/score_lineup_backups.py reports/lineup_backups.csv
.venv/bin/python -m pytest -q tests/test_lineup_backups.py tests/test_espn_backups.py tests/test_waiver_usage.py
```

For the historical rebuild use Python 3.11 and the public data described
under “Championship strategy replay”, with the committed pickup history.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 STREAMER_CREDIT_FREE=1 PYTHONHASHSEED=0
work=$(mktemp -d)
for part in units espn yahoo
do
    .venv/bin/python scripts/championship_inputs.py "$work" "$part"
done
.venv/bin/python scripts/grade_championship.py "$work" --coverage
.venv/bin/python scripts/grade_lineup_backups.py "$work" "$work/pairs"
.venv/bin/python scripts/score_lineup_backups.py "$work/pairs" --save "$work/results.csv"
```

The future estimates use only current season values, schedule and status.
Temporary absences without a known return date are assumed resolved next
week. Vacant slots contribute zero projected points. The screen uses the
opening rank before knowing other wins, so it can overcharge a fallback
when another primary clears. The common replay retains its historical
limitations, including shared NFL outcomes, statuses and closing lines
that may arrive after clearance, the cancelled game treated as a bye on
the underlying board, and eight weeks of incomplete rival activity data.
The fresh seeds change the synthetic drafts within previously studied
seasons. Results cannot establish a live title advantage.

### Matched outcomes

Engine uses primary claims only. Backups uses the original conditional
alternatives. Screen filters and reorders those alternatives on its own
evolving roster. Planned counts all options. Activated counts lost
primary targets with a backup. Attempts include second options. Wins
in the usage table count acquisitions. Paired starts have an eligible
bench replacement selected by projection before comparing realized
points. Mean edge is points over that bench option per paired start.
The rejection table counts the first failed condition for each option.

|Year|Policy|Drafts|Titles|Playoffs|Mean wins|Mean points|Primary wins|Backup wins|
|---|---|---:|---:|---:|---:|---:|---:|---:|
|2022|engine|12|1|8|7.58|1732.20|117|0|
|2022|backups|12|2|9|7.17|1727.81|118|57|
|2022|screen|12|2|8|7.42|1732.69|121|20|
|2023|engine|12|1|8|7.25|1757.77|119|0|
|2023|backups|12|2|8|7.17|1744.54|103|49|
|2023|screen|12|1|9|7.50|1752.49|114|22|
|2024|engine|12|1|10|8.17|1793.33|91|0|
|2024|backups|12|1|11|7.75|1775.01|87|52|
|2024|screen|12|2|11|8.08|1791.55|102|17|
|2025|engine|12|1|10|8.58|1764.40|108|0|
|2025|backups|12|3|8|8.17|1730.31|104|35|
|2025|screen|12|2|9|8.08|1734.55|111|19|
|all|engine|48|4|36|7.90|1761.93|435|0|
|all|backups|48|8|36|7.56|1744.41|412|193|
|all|screen|48|7|37|7.77|1752.82|448|78|

|Screen vs|2022|2023|2024|2025|Net|Gains/losses|Net omitting 2022 / 23 / 24 / 25|Paired p|Decision|
|---|---:|---:|---:|---:|---:|---|---|---:|---|
|engine|+1|+0|+1|+1|+3|4/1|+2 / +3 / +2 / +2|0.37500|defer|
|backups|+0|-1|+1|-1|-1|4/5|-1 / +0 / -2 / +0|1.00000|defer|

|Year|Policy|Planned|Activated|Attempts|Won|Ever started|Starts|Paired|Mean edge|
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
|2022|backups|283|68|91|57|38|109|100|-0.20|
|2022|screen|116|30|37|20|17|50|46|+4.17|
|2023|backups|254|59|78|49|32|110|96|+4.91|
|2023|screen|124|32|41|22|20|67|62|+2.92|
|2024|backups|224|66|85|52|37|143|130|+1.32|
|2024|screen|93|28|34|17|17|78|71|+4.21|
|2025|backups|212|41|50|35|25|99|94|+2.33|
|2025|screen|93|28|34|19|19|81|71|+1.36|
|all|backups|973|234|304|193|132|461|420|+2.00|
|all|screen|426|118|146|78|73|276|250|+3.07|

|Year|Considered|Depth rejection|Gain rejection|Priority rejection|Kept|
|---|---:|---:|---:|---:|---:|
|2022|286|5|149|16|116|
|2023|261|2|121|14|124|
|2024|242|2|134|13|93|
|2025|249|2|131|23|93|
|all|1038|11|535|66|426|

### Decision

Defer the lineup-aware policy. It gained three net titles against the
engine across three years, with four paired gains and one loss. The
paired test missed the threshold (p = .375). Against the prior backups
it lost one net title and fell behind in two seasons. The engine won
only four of these 48 drafts, so a small number of flips matters greatly.

The screen improved selection among successful backups. 73/78 started
at least once (93.6%) versus 132/193 (68.4%) with the previous rule.
On paired starts its mean edge over the bench was +3.07 versus +2.00.
Those comparisons are conditional on actually starting. The screen
produced 185 fewer backup starts. It made one more playoff appearance
than either control, but regular-season scoring averaged about nine
points below the engine and eight above the previous rule. No production
or page change. The contribution of each individual screen remains
unidentified because the checks were tested together.

## ESPN backup component validation (19 December 2026)

### Frozen protocol

Use 120 fresh ESPN drafts from 2022–25, 30 per year, seed 1000 × year
+ i for i = 851–880. Each seat appears three times per year. Run all six
policies on every draft. Keep the measured rival budgets, primary queues,
rolling order, lineup decisions, schedules, scoring and bracket rules of
the lineup-aware replay. No trades. No retuning after scoring.

Use the engine without backups and the original conditional backups as
external controls. In four additional policies hold the candidate pool,
same cut, protection against losing a filled slot, three-week lineup
score, byes and ranking by that score constant. Vary only two switches.

* Neither keeps all depth-safe options, even negative lineup changes.
* Lineup requires at least 1.5 weighted projected lineup points.
* Priority alone requires the previous rank premium in projected lineup
  points, with no floor when the premium is zero.
* Both requires the sum, exactly the previous lineup-aware screen.

Compare lineup against neither and both against priority for the lineup
effect. Compare priority against neither and both against lineup for the
priority effect. Require each component to pass in both settings. Require
positive paired title difference, two or more winning years, at most one
losing year, positive net after removing each year and a two-sided exact
paired sign test below .0125 (four contrasts). Count all drafts for the
totals and only title flips for the test. Also show each policy against
both external controls descriptively. A component must also improve on
the engine and prior backups before deployment consideration. Report
regular points, wins, playoff berths, backup wins and starts. Separate
drafts with changed acquisitions from tied outcomes. No claims about
live effects from synthetic leagues sharing four NFL seasons.

### Reproduction and interpretation

Frozen protocol `ceaacd46`, implementation `fd85627b`. Regenerate the
tables offline from the [720 season paths](reports/backup_components.csv).

```bash
.venv/bin/python scripts/score_backup_components.py reports/backup_components.csv
.venv/bin/python -m pytest -q tests/test_backup_components.py tests/test_lineup_backups.py tests/test_espn_backups.py
```

To run the seasons again use Python 3.11 and the public inputs under
“Championship strategy replay”. Use a fresh output directory. Existing
draft files are skipped for restart, so only resume with identical inputs
and code. Within a draft, repeat primary decisions can reuse add and cut
keys when the seeded board has identical serialized content and the
decision left that content unchanged. Each path uses its own roster objects.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 STREAMER_CREDIT_FREE=1 PYTHONHASHSEED=0
work=$(mktemp -d)
for part in units espn yahoo
do
    .venv/bin/python scripts/championship_inputs.py "$work" "$part"
done
.venv/bin/python scripts/grade_championship.py "$work" --coverage
.venv/bin/python scripts/grade_backup_components.py "$work" "$work/pairs"
.venv/bin/python scripts/score_backup_components.py "$work/pairs" --save "$work/results.csv"
```

Each comparison uses the same 120 drafts. The six policies share the
same underlying NFL results. The candidate main effects are evaluated
at both levels of the other switch. No pooling of dependent contrasts.
The rank premium is a heuristic in projected lineup points. Opening
priority can overstate the cost if another primary already won. Neither
retains the common depth guard and lineup ordering, whereas backups
uses the original season-value ordering. No proposed switch changes
how priority actually rolls.

Wins and points are regular-season means. Primary and backup wins are
successful optional acquisitions. Ever started counts backup stints
used at least once. The mean edge compares realized starter points with
the highest-projected legal bench replacement on paired starts. Changed
drafts have different ordered weekly acquisition and cut histories.
Acquisition path numbers are local to each seed. Year columns show net
titles. Gains and losses count drafts won by just one policy. All ties
remain in the season totals. Only discordant outcomes enter the exact
paired tests. The original limitations on closing lines, weekly status
timing, cancelled game treatment, simulated rolling claims and partial
pickup observations still apply. New draft seeds do not create new
independent NFL seasons.

### Matched results

|Year|Policy|Drafts|Titles|Playoffs|Wins|Points|Primary wins|Backup wins|Ever started|Starts|Paired|Mean edge|
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|2022|engine|30|3|24|8.17|1726.50|262|0|0|0|0|N/A|
|2022|backups|30|3|23|8.07|1715.70|288|137|95|323|288|+2.37|
|2022|neither|30|6|25|8.17|1714.50|287|129|97|319|287|+2.22|
|2022|lineup|30|4|25|8.23|1737.02|274|73|69|200|179|+1.67|
|2022|priority|30|3|25|8.10|1727.15|276|96|89|288|257|+2.32|
|2022|both|30|4|25|8.23|1736.79|273|67|63|187|168|+1.97|
|2023|engine|30|3|23|7.43|1740.47|298|0|0|0|0|N/A|
|2023|backups|30|8|20|7.43|1750.00|267|94|75|257|229|+2.90|
|2023|neither|30|9|20|7.47|1750.08|270|93|74|245|217|+3.27|
|2023|lineup|30|6|20|7.37|1737.08|279|50|48|176|148|+3.35|
|2023|priority|30|6|24|7.53|1747.66|285|88|76|262|232|+4.12|
|2023|both|30|4|18|7.33|1737.33|278|41|38|137|114|+3.83|
|2024|engine|30|7|23|7.47|1749.88|300|0|0|0|0|N/A|
|2024|backups|30|5|23|7.53|1748.27|289|108|85|299|271|+2.71|
|2024|neither|30|4|23|7.40|1743.65|294|108|83|299|268|+2.51|
|2024|lineup|30|6|21|7.47|1747.13|287|64|55|219|198|+4.07|
|2024|priority|30|7|23|7.40|1738.69|289|81|65|246|221|+4.06|
|2024|both|30|7|21|7.57|1750.98|288|57|48|191|174|+3.96|
|2025|engine|30|5|19|7.05|1725.93|273|0|0|0|0|N/A|
|2025|backups|30|2|18|7.08|1725.27|265|102|68|198|175|+3.87|
|2025|neither|30|2|20|7.18|1726.17|257|104|71|222|196|+4.40|
|2025|lineup|30|2|19|7.22|1726.76|248|54|46|177|157|+4.34|
|2025|priority|30|1|20|7.22|1725.48|247|80|63|222|197|+4.02|
|2025|both|30|2|19|7.25|1724.25|249|48|42|169|148|+4.08|
|all|engine|120|18|89|7.53|1735.69|1133|0|0|0|0|N/A|
|all|backups|120|18|84|7.53|1734.81|1109|441|323|1077|963|+2.86|
|all|neither|120|21|88|7.55|1733.60|1108|434|325|1085|968|+2.98|
|all|lineup|120|18|85|7.57|1737.00|1088|241|218|772|682|+3.34|
|all|priority|120|17|92|7.56|1734.74|1097|345|293|1018|907|+3.58|
|all|both|120|17|83|7.60|1737.34|1088|213|191|684|604|+3.41|

|Policy|Considered|Depth veto|Gain veto|Priority veto|Planned|Activated|Attempts|Backup wins|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|neither|2430|24|0|0|2406|517|693|434|
|lineup|2443|35|1195|0|1213|321|392|241|
|priority|2482|31|0|769|1682|425|539|345|
|both|2444|33|1208|128|1075|284|345|213|

#### Component tests

|Candidate vs reference|Changed drafts|2022|2023|2024|2025|Net|Gains/losses|Net omitting 22 / 23 / 24 / 25|Paired p|Decision|
|---|---:|---:|---:|---:|---:|---:|---|---|---:|---|
|lineup vs neither|100|-2|-3|+2|+0|-3|11/14|-1 / +0 / -5 / -3|0.69004|defer|
|both vs priority|67|+1|-2|+0|+1|+0|5/5|-1 / +2 / +0 / -1|1.00000|defer|
|priority vs neither|81|-3|-3|+3|-1|-4|7/11|-1 / -1 / -7 / -3|0.48068|defer|
|both vs lineup|18|+0|-2|+1|+0|-1|1/2|-1 / +1 / -2 / -1|1.00000|defer|

#### Descriptive controls

|Candidate vs reference|Changed drafts|2022|2023|2024|2025|Net|Gains/losses|Net omitting 22 / 23 / 24 / 25|Paired p|Decision|
|---|---:|---:|---:|---:|---:|---:|---|---|---:|---|
|neither vs engine|118|+3|+6|-3|-3|+3|17/14|+0 / -3 / +6 / +6|0.72010|descriptive|
|neither vs backups|33|+3|+1|-1|+0|+3|4/1|+0 / +2 / +4 / +3|0.37500|descriptive|
|lineup vs engine|101|+1|+3|-1|-3|+0|10/10|-1 / -3 / +1 / +3|1.00000|descriptive|
|lineup vs backups|104|+1|-2|+1|+0|+0|11/11|-1 / +2 / -1 / +0|1.00000|descriptive|
|priority vs engine|108|+0|+3|+0|-4|-1|9/10|-1 / -4 / -1 / +3|1.00000|descriptive|
|priority vs backups|95|+0|-2|+2|-1|-1|7/8|-1 / +1 / -3 / +0|1.00000|descriptive|
|both vs engine|94|+1|+1|+0|-3|-1|8/9|-2 / -2 / -1 / +2|1.00000|descriptive|
|both vs backups|106|+1|-4|+2|+0|-1|11/12|-2 / +3 / -3 / -1|1.00000|descriptive|

### Decision

Defer both components. The lineup threshold cost three net titles without
the priority charge and tied with it. The charge cost four net titles
without the threshold and one with it. None of the four comparisons
cleared the gate. Adding priority to lineup changed only 18 acquisition
paths, with just three title flips. These estimates leave considerable
uncertainty about small effects.

The combined policy's earlier three-title advantage over the engine did
not replicate. It won 17 versus 18 and made 83 playoffs versus 89.
Lineup alone produced 218 starters from 241 successful backups (90.5%)
versus 325 from 434 (74.9%) under neither. This improvement in selectivity
coincided with 313 fewer backup starts. Priority alone reached 92 playoffs
but won 17 titles. The highest title count, 21 under neither, is descriptive.
That arm trailed the engine in 2024 and 2025 and lost its overall lead
when 2023 was omitted. Do not select it from these outcomes.

All 720 paths reconciled, including identical outcomes where the acquisition
histories matched within a draft. A separate rerun of seed 2022971 matched
all archived fields for engine, backups and both. Keep production unchanged.

## Weekly projection error audit (19 December 2026)

### Protocol fixed before scoring

Audit ESPN and Yahoo separately. Use the public weekly championship
replay forecasts from 2022–25 Weeks 1–17 and a separate check of the
last eligible pre-kickoff live blend from 2026 Weeks 3–14. No 2026
fitting. Use each league's scoring. Include scheduled, completed games
with a forecast of at least five points for RB/WR/TE or twelve for QB.
Require an observed skill stat line, a matched snap row on a complete
team feed (zero without a stat line), or a verified inactive listing
(zero). Leave other missing outcomes ungraded. Check offensive participants
separately. Exclude Mixon from estimates. Never label a breakout using
the target game's outcome.

Define workload as carries plus targets, or pass attempts plus carries
for QB. Compare the last offensive appearance to the three before it,
same team, position and season. Require the last appearance in the
team's immediately preceding game. A breakout scored at least 20 after
averaging under eight. Rising or falling workload changes by at least
four chances (eight for QB). Late opportunities are rising workloads
in Weeks 13–17. Also report earlier rises and the full late slate.
For injury opportunities take the highest projected available player at
the same position as an explicitly out or injured-reserve teammate who
had at least eight chances per team game (four WR/TE, twenty QB) in the
prior three team games. Require three prior team games. This identifies
plausible beneficiaries, without assuming they inherited the role.

Report count, signed bias (actual minus projection), MAE and RMSE for
each group. Compare bias with other players in the same season, position
and two-point forecast band. Require at least ten other cases per band.
A repeated directional concern requires at least 20 matched cases in each
of three years with the same sign and an overall absolute matched gap
of at least one point. Show sparse cells. As a diagnostic test a simple
additive group bias offset, estimated only from earlier seasons with 50
zero-bias pseudo-observations, clipped at zero projected points. Compare
paired MAE and RMSE in 2023–25. Evaluate each group independently.
No tuning or live changes. This is a retrospective audit.

### Sources and reproduction

Protocol `09441104`, implementation `fc400726`, base `2c73e136`.
The [anonymous panel](reports/weekly_audit.csv.gz) preserves forecasts,
outcomes, snap counts, evidence type and group flags. Full tables include
[season, position and sensitivity results](reports/weekly_errors.csv) and
[each forward test](reports/weekly_offsets.csv). To reproduce without
network or raw caches use Python 3.11.

```bash
.venv/bin/python scripts/score_weekly_projections.py reports/weekly_audit.csv.gz
.venv/bin/python -m pytest -q tests/test_weekly_projection_audit.py
```

For a full rebuild use the 2026 skill forecast logs and schedules at the
audit cutoff, and the same local public nflverse caches as “Championship
strategy replay” above. Include weekly rosters, snap counts and player
stats through 2026 Week 14. Use only locally generated projection caches.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 STREAMER_CREDIT_FREE=1 PYTHONHASHSEED=0
work=$(mktemp -d)
for part in espn yahoo
do
    .venv/bin/python scripts/championship_inputs.py "$work" "$part"
done
.venv/bin/python scripts/audit_weekly_projections.py "$work" "$work/weekly.parquet"
.venv/bin/python scripts/score_weekly_projections.py "$work/weekly.parquet" --save "$work"
```

The historical panel uses weekly player projections with prior stat
history, that week's roster and injury tags, and closing implied totals.
No platform projections substitute for players without prior NFL history.
The replay uses an ESPN-shaped snapshot with each profile's scoring
configuration. Coefficients can overlap the historical years. The forward
test isolates learning of the offset only. No cancelled game is scored.
The 2026 check uses the latest eligible blended projection per mapped NFL
player via the deadline reader, including prior log versions. This is a
different population and projection blend. The two leagues share games
and many players. Do not pool them as independent evidence.

At 19 December 2026, 10:45 am ET, Weeks 3–14 had both completed results
and snap coverage for the live comparison. Exclude Week 15 in full.
Require scores, player workload and offensive snaps for both teams in
every included game. Match snap keys to unique weekly roster identifiers
within franchise. A recorded snap row can include special teams only.
A zero from an inactive listing requires INA and no stat line. Omitted
unknown cases include many backup QBs. The offense scope conditions on
at least one offensive snap. The zero sensitivity deliberately assigns
zero to every unknown, only to measure sensitivity. Neither is the
primary target. Rosters and statuses can be revised retrospectively.
Feed checks cannot guarantee every individual row was recorded.

### Reading the tables

N counts player-weeks. Groups overlap. Positive bias means underprojection.
Matched gap is average error less the mean error of other players outside
the group in the same league, position, season and two-point forecast
interval. Each eligible group case gets equal weight. The all-player row
has no outside group. The season cells show matched count / gap, with
an asterisk below 20. The repeated-gap flag is descriptive. Live late
groups cover only Weeks 13 and 14. The injury proxy includes OUT, O, IR,
IR-R and INJURY_RESERVE, using the highest forecast among other eligible
teammates. An absence can be unrelated to injury and a logged pool can
omit a teammate.

The forward offset is the sum of previous errors in the group divided
by the prior count plus 50. Lower MAE and RMSE are better. Deltas are
adjusted minus original. The final exploratory transfer table applies
the historical offset to the two flagged groups in the live blend.
That check was added after inspecting the gaps and uses no live outcomes
to estimate the offset.

### Results

|Profile|Year|Stat lines|Snap zero|Inactive|Unknown|
|---|---|---:|---:|---:|---:|
|espn|2022|2837|48|70|32|
|espn|2023|2877|41|70|31|
|espn|2024|2869|34|44|41|
|espn|2025|2931|39|46|34|
|espn|2026|2101|29|7|1|
|yahoo|2022|2877|48|78|48|
|yahoo|2023|2959|42|73|46|
|yahoo|2024|2923|35|46|62|
|yahoo|2025|2985|39|46|59|
|yahoo|2026|2017|27|7|7|

|Profile|Group|History N|Bias|MAE|RMSE|Matched N|Gap|Offense bias|2026 N|Bias|MAE|RMSE|Gap|
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|espn|all|11906|+0.03|5.69|7.27|0|N/A|+0.20|2137|-0.12|5.53|7.04|N/A|
|espn|breakout|152|+1.58|6.34|8.26|152|+1.58|+1.58|30|-2.06|6.46|7.90|-1.93|
|espn|rise|1439|+0.17|5.82|7.40|1416|+0.19|+0.23|266|-1.14|5.74|7.15|-1.23|
|espn|fall|1169|+0.39|5.79|7.30|1150|+0.32|+0.63|217|-0.17|6.07|7.64|-0.06|
|espn|injury|318|+1.54|6.58|8.50|318|+1.60|+1.66|92|+0.11|5.38|7.03|+0.28|
|espn|early_rise|853|+0.18|5.98|7.56|843|+0.17|+0.23|220|-0.98|5.85|7.35|-1.06|
|espn|late_rise|586|+0.15|5.58|7.17|576|+0.20|+0.22|46|-1.89|5.20|6.08|-1.60|
|espn|late|3404|+0.37|5.73|7.43|3343|+0.50|+0.49|352|+0.32|5.56|7.16|+0.66|
|yahoo|all|12151|+0.02|5.92|7.59|0|N/A|+0.21|2051|+0.21|5.76|7.40|N/A|
|yahoo|breakout|157|+1.22|6.45|8.36|157|+1.24|+1.33|28|-2.48|5.84|6.96|-2.71|
|yahoo|rise|1470|+0.21|6.07|7.78|1450|+0.23|+0.26|270|-0.86|5.96|7.48|-1.48|
|yahoo|fall|1192|+0.37|6.08|7.67|1175|+0.36|+0.62|215|+0.12|6.43|8.16|-0.20|
|yahoo|injury|328|+1.66|6.69|8.61|328|+1.74|+1.77|89|+1.06|6.01|7.49|+0.97|
|yahoo|early_rise|872|+0.19|6.20|7.88|863|+0.17|+0.24|222|-0.64|6.11|7.74|-1.11|
|yahoo|late_rise|598|+0.24|5.87|7.63|590|+0.26|+0.30|48|-1.87|5.25|6.17|-2.40|
|yahoo|late|3494|+0.38|5.97|7.75|3433|+0.52|+0.51|353|+0.34|5.82|7.58|+0.24|

|Profile|Group|2022|2023|2024|2025|Repeated gap|
|---|---|---|---|---|---|---|
|espn|breakout|37 / +1.26|36 / +2.21|32 / +1.56|47 / +1.36|yes|
|espn|rise|352 / +0.54|361 / +0.35|363 / +0.74|340 / -0.92|no|
|espn|fall|296 / -0.03|298 / -0.43|281 / +0.98|275 / +0.85|no|
|espn|injury|81 / +0.73|69 / +2.40|82 / +0.58|86 / +2.76|yes|
|espn|early_rise|207 / +0.17|208 / +0.70|209 / +0.98|219 / -1.12|no|
|espn|late_rise|145 / +0.91|156 / -0.19|154 / +0.33|121 / -0.32|no|
|espn|late|822 / +0.43|790 / +0.45|861 / +0.70|870 / +0.41|no|
|yahoo|breakout|37 / +1.27|38 / +1.55|33 / +1.40|49 / +0.87|yes|
|yahoo|rise|356 / +0.47|372 / +0.33|373 / +1.01|349 / -0.96|no|
|yahoo|fall|303 / +0.01|306 / -0.51|284 / +1.06|282 / +0.98|no|
|yahoo|injury|81 / +0.68|73 / +2.88|84 / +0.58|90 / +2.86|yes|
|yahoo|early_rise|210 / +0.01|214 / +0.78|215 / +1.17|224 / -1.21|no|
|yahoo|late_rise|146 / +0.97|161 / -0.33|158 / +0.63|125 / -0.30|no|
|yahoo|late|844 / +0.46|822 / +0.48|872 / +0.86|895 / +0.27|no|

|Profile|Group|N|MAE raw / offset|Δ|RMSE raw / offset|Δ|2023 ΔMAE|2024 ΔMAE|2025 ΔMAE|
|---|---|---:|---|---:|---|---:|---:|---:|---:|
|espn|all|8951|5.680 / 5.679|-0.000|7.278 / 7.280|+0.002|-0.01|-0.00|+0.01|
|espn|breakout|115|6.408 / 6.428|+0.020|8.303 / 8.186|-0.117|-0.02|-0.02|+0.08|
|espn|rise|1081|5.901 / 5.948|+0.047|7.447 / 7.457|+0.010|+0.03|+0.01|+0.11|
|espn|fall|868|5.893 / 5.895|+0.002|7.437 / 7.437|-0.000|-0.00|+0.00|+0.01|
|espn|injury|237|6.920 / 6.860|-0.060|8.882 / 8.764|-0.119|-0.03|-0.09|-0.06|
|espn|early_rise|643|6.031 / 6.088|+0.057|7.566 / 7.587|+0.021|+0.00|+0.02|+0.15|
|espn|late_rise|438|5.711 / 5.767|+0.056|7.269 / 7.281|+0.012|+0.11|+0.01|+0.05|
|espn|late|2566|5.760 / 5.786|+0.026|7.451 / 7.443|-0.008|+0.01|+0.01|+0.06|
|yahoo|all|9148|5.914 / 5.909|-0.005|7.600 / 7.602|+0.003|-0.02|-0.00|+0.01|
|yahoo|breakout|120|6.550 / 6.586|+0.036|8.435 / 8.368|-0.068|+0.00|-0.01|+0.09|
|yahoo|rise|1108|6.173 / 6.220|+0.047|7.868 / 7.879|+0.011|+0.02|+0.00|+0.12|
|yahoo|fall|884|6.165 / 6.164|-0.000|7.787 / 7.792|+0.005|-0.01|+0.00|+0.01|
|yahoo|injury|247|7.038 / 6.969|-0.070|8.976 / 8.849|-0.127|-0.04|-0.09|-0.07|
|yahoo|early_rise|659|6.262 / 6.315|+0.053|7.916 / 7.942|+0.026|-0.00|+0.00|+0.16|
|yahoo|late_rise|449|6.043 / 6.104|+0.061|7.797 / 7.809|+0.012|+0.11|+0.00|+0.08|
|yahoo|late|2634|6.006 / 6.031|+0.025|7.791 / 7.783|-0.008|+0.01|+0.01|+0.06|

|Profile|Injury position|History N|Bias|2026 N|Bias|
|---|---|---:|---:|---:|---:|
|espn|QB|11|+2.37|12|+2.10|
|espn|RB|101|+1.28|30|+1.48|
|espn|TE|28|+1.99|4|-1.86|
|espn|WR|178|+1.57|46|-1.12|
|yahoo|QB|21|+3.77|11|+7.29|
|yahoo|RB|101|+1.30|27|+2.44|
|yahoo|TE|28|+1.97|4|-0.67|
|yahoo|WR|178|+1.57|47|-1.05|

#### Exploratory transfer to 2026 live forecasts

|Profile|Group|N|Historical offset|Live MAE|Adjusted MAE|Live RMSE|Adjusted RMSE|
|---|---|---:|---:|---:|---:|---:|---:|
|espn|breakout|30|+1.189|6.459|7.038|7.900|8.290|
|espn|injury|92|+1.335|5.385|5.549|7.026|7.130|
|yahoo|breakout|28|+0.926|5.840|6.286|6.957|7.338|
|yahoo|injury|89|+1.441|6.008|5.899|7.492|7.427|

### Decision

No live change. The 24,057 historical and 4,188 live graded forecasts
are league-specific observations. The repeated historical gaps occurred
for breakout and injury groups in both profiles. The simple breakout
adjustment reduced historical RMSE but worsened MAE. The direction of
the live breakout error reversed in both profiles, with only 30 and 28
cases. Avoid an automatic boost after a big week.

The historical injury offset improved MAE in all three forward years in
both leagues. Pooled gains were only 0.060 and 0.070 points per affected
forecast. The exploratory transfer worsened live ESPN MAE by 0.164 and
improved Yahoo by 0.109. Running backs in this group were underprojected
in history and in both live profiles, whereas receivers were overprojected
in both live profiles. Only 30 ESPN and 27 Yahoo live RB cases were
available. A position-specific prospective test is warranted before
changing the current redistribution calculation.

Neither workload direction nor late rises met the repeated-gap rule.
Live forecasts after a workload increase ran high in both leagues,
especially in the two observed late weeks. Do not extrapolate this
short live interval to the full playoffs. Counting unknown historical
outcomes as zero would shift overall bias to −0.12 ESPN and −0.25 Yahoo.
Both historical breakout and injury matched gaps remain above one point
in that sensitivity. No production coefficients, workflows or page changed.

## Injury replacement roles (19 December 2026)

### Frozen before role scoring

Retain the weekly projection audit's injury cases for RB, WR and TE.
QB succession needs a different opportunity model. Compare the current
forecast, a position mean residual shrunk with 50 zero cases, and a
position-specific ridge residual with that same intercept. Use the prior
three completed team games. Measure absent high-volume teammates' carries,
targets, chances inside the five (inclusive), and third/fourth-down targets.
Estimate beneficiary shares from his own fraction of remaining positional
work, adding one success and one failure. Include remaining competition
and prior points relative to forecast in earlier qualifying replacement
games for that player on that team this season, shrunk with three zeros.
Test removing each feature family separately. Missing play detail or
prior evidence contributes no incremental signal. Fit standardization on
training years only, ridge penalty 100, cap corrections at three points
and floor forecasts at zero. No tuning or combining winning ablations.

Train through the preceding season for each of 2023–25. Refit on
2022–25 only for a descriptive check on the already examined 2026
Weeks 3–14 and for frozen prospective shadow predictions starting Week 16.
Primary metric MAE, also report RMSE, bias and sample sizes. Require both
errors to improve versus current and position-only forecasts overall,
MAE gains in multiple years and at most one losing year per position and
league. Require independent prospective confirmation on at least 50
cases per position and league with gains in two seasons before adoption.
No ranking changes. Do not count missing logs as negative evidence.

### Reproduction and evidence

Protocol `744b0600`, implementation `27dd9ddb`. The
[anonymous observations](reports/injury_cases.csv) and
[full scores including every feature removal](reports/injury_scores.csv)
are sufficient to rerun all comparisons without caches. The frozen
[shadow coefficients](src/streamer/roster/injury_roles.json) are used
only for logging. Run with Python 3.11.

```bash
.venv/bin/python scripts/grade_injury_roles.py reports/injury_cases.csv
.venv/bin/python -m pytest -q tests/test_injury_roles.py tests/test_weekly_projection_audit.py tests/test_forecast_deadlines.py
.venv/bin/python scripts/grade_role_shadow.py
```

For a rebuild use the inputs from the preceding audit at `33415c86` plus
public play-by-play for 2022–26. Write to a new directory. The rebuild
checks every selected player-week against the original group definition.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 STREAMER_CREDIT_FREE=1 PYTHONHASHSEED=0
work=$(mktemp -d)
for part in espn yahoo
do
    .venv/bin/python scripts/championship_inputs.py "$work" "$part"
done
.venv/bin/python scripts/grade_injury_roles.py "$work" --save "$work"
```

The original model already awards some missing workload based on volume
and available teammates' snaps. This test predicts its remaining error.
For each category multiply high-volume absent players' previous three-game
total divided by three by (beneficiary count + 1) / (non-absent positional
count + 2). Competition is the other remaining players' carries and targets
per game. Goal-line chances are runs and targets at or inside the five.
Passing is a third/fourth-down target proxy. It misses blocking, routes
without targets and early-down passing work. These overlap with total
carries and targets. The test measures forecast value, not observed
causal transfers. Previous is the running sum of earlier replacement
errors with stat lines divided by their count plus three. Without a prior
case the feature is zero. Unavailable play detail uses training means.

There were 307 historical cases per profile including 78 training-only
cases in 2022. All had complete labels. The scoring profiles largely
share player-weeks. Current is a reconstructed weekly forecast through
2025 and the last eligible live blend for Weeks 3–14 of 2026. Historical
models can overlap evaluation years. Current-week statuses and closing
lines are historical proxies for what was available. No 2026 outcome
enters coefficient fitting. The 2026 check is descriptive and excluded
from pooled results. The two leagues are not independent replications.

### Forward results

Bias is actual minus predicted for the current and full role forecasts.
Position is the shrunk position-only intercept. Lower MAE and RMSE are
better. The second table gives pooled MAE after removing a feature minus
full MAE. Positive values favor including it.

|League|Pos|Year|N|Current MAE|Position MAE|Roles MAE|Current RMSE|Position RMSE|Roles RMSE|Current bias|Roles bias|
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|espn|RB|2023|31|7.687|7.673|7.946|9.747|9.715|10.001|2.115|2.056|
|espn|RB|2024|24|6.477|6.414|6.388|7.136|7.177|7.117|-0.017|-0.722|
|espn|RB|2025|25|5.782|5.710|5.794|7.267|7.112|7.123|2.146|1.485|
|espn|RB|2026|30|5.411|5.409|5.378|7.107|6.979|7.039|1.481|0.653|
|espn|RB|pooled|80|6.729|6.682|6.806|8.282|8.236|8.355|1.485|1.044|
|espn|TE|2023|4|8.750|8.654|8.781|10.878|10.757|10.741|6.870|6.812|
|espn|TE|2024|12|4.813|4.621|4.669|5.660|5.511|5.512|1.617|0.897|
|espn|TE|2025|6|3.967|4.501|4.806|5.220|5.331|5.481|-0.330|-1.755|
|espn|TE|2026|4|5.062|5.420|5.445|5.720|5.991|6.105|-1.863|-2.994|
|espn|TE|pooled|22|5.298|5.322|5.454|6.813|6.735|6.763|2.041|1.250|
|espn|WR|2023|31|6.824|6.837|6.977|9.978|9.912|10.084|1.922|1.549|
|espn|WR|2024|46|6.823|6.785|6.884|8.851|8.780|8.799|1.203|0.273|
|espn|WR|2025|50|8.282|8.191|8.242|9.945|9.762|9.751|2.523|1.689|
|espn|WR|2026|46|5.347|5.588|5.894|6.716|7.026|7.466|-1.124|-2.485|
|espn|WR|pooled|127|7.398|7.351|7.441|9.572|9.456|9.502|1.898|1.142|
|yahoo|RB|2023|31|7.753|7.739|8.013|9.778|9.746|10.026|2.170|2.116|
|yahoo|RB|2024|24|6.475|6.412|6.382|7.134|7.177|7.114|-0.019|-0.740|
|yahoo|RB|2025|25|5.785|5.711|5.796|7.271|7.113|7.126|2.150|1.480|
|yahoo|RB|2026|27|5.519|5.358|5.402|7.252|7.007|7.098|2.444|1.542|
|yahoo|RB|pooled|80|6.755|6.707|6.831|8.297|8.251|8.367|1.507|1.060|
|yahoo|TE|2023|4|8.747|8.655|8.771|10.874|10.758|10.730|6.867|6.808|
|yahoo|TE|2024|12|4.813|4.625|4.666|5.661|5.515|5.512|1.607|0.895|
|yahoo|TE|2025|6|3.968|4.497|4.800|5.220|5.329|5.475|-0.332|-1.746|
|yahoo|TE|2026|4|6.005|6.005|5.984|6.280|6.393|6.467|-0.665|-1.829|
|yahoo|TE|pooled|22|5.298|5.323|5.449|6.812|6.736|6.759|2.035|1.250|
|yahoo|WR|2023|31|6.826|6.838|6.979|9.981|9.914|10.088|1.913|1.539|
|yahoo|WR|2024|46|6.825|6.788|6.886|8.851|8.781|8.800|1.199|0.271|
|yahoo|WR|2025|50|8.283|8.193|8.242|9.945|9.763|9.751|2.517|1.685|
|yahoo|WR|2026|47|5.987|6.222|6.516|7.196|7.474|7.892|-1.052|-2.361|
|yahoo|WR|pooled|127|7.399|7.353|7.443|9.572|9.458|9.504|1.892|1.137|

|League|Pos|carries|targets|goal|passing|competition|previous|
|---|---|---:|---:|---:|---:|---:|---:|
|espn|RB|-0.027|-0.019|-0.008|-0.029|-0.015|-0.011|
|espn|TE|-0.011|-0.071|+0.035|-0.014|-0.046|-0.027|
|espn|WR|+0.005|+0.015|-0.068|-0.019|+0.001|-0.064|
|yahoo|RB|-0.027|-0.019|-0.008|-0.029|-0.015|-0.011|
|yahoo|TE|-0.011|-0.070|+0.036|-0.013|-0.043|-0.027|
|yahoo|WR|+0.004|+0.015|-0.068|-0.019|+0.001|-0.064|

### Decision and prospective log

Keep the current forecast. Full roles increased pooled MAE in all six
position/profile comparisons. No RB feature removal worsened pooled MAE.
For WR, targets helped modestly but removing goal-line or prior performance
features reduced error more. The 22 TE cases per profile are sparse.
Do not select a new combination from these removals.

The position-only RB correction lowered MAE in each forward season and
improved pooled RMSE in both profiles. The improvement was under 0.05
points per affected forecast. In 2026 it reduced RB MAE by about 0.16
on Yahoo but only 0.002 on ESPN. Both alternatives increased live WR MAE.
This evidence warrants prospective checks only.

Starting 2026 Week 16, the existing pregame skill log can store
`roles_v1`, `roles_v1_position` and the computation timestamp
`roles_v1_at`. No change to rankings, values or published projections.
The log requires prior team stat coverage and uses only visible absences
and currently mapped players. Feed gaps can reduce coverage. The grader
requires a timely baseline and timely shadow calculation before both
saved and current kickoff. It grades completed games with usable outcome
feeds and leaves unobserved results pending. At 11:11 am ET on
19 December 2026 neither league had eligible records. First verify
collection during Week 16 and rerun after final scores and snaps arrive.
The historical gate failed for full roles, so prospective tracking of that
alternative is diagnostic only.

## Skill scoring distributions, 19 December 2026

### Protocol before scoring

Audit the weekly lineup marginal for QB, RB, WR and TE separately in
each scoring profile. Use the weekly audit population (QB 12+, others
5+, same exclusions and independent outcome checks). Reconstruct
2022–25 from the existing replay, including the sit mixture. Separately
recover the latest committed editor draws before each kickoff for
rostered players in 2026 Weeks 3–14. Use the same thresholds on the
archived editor value. Keep that selected sample descriptive. Never
backfill a missing archive with today's model.

Check inclusive coverage of the 15th–85th percentile range, strict
misses and boundary ties. Score endpoints with quantile loss. Check
20+ (existing big week) and 5 or less (new diagnostic) with Brier
and observed frequencies in fixed ten percentage point bins. Include
position, projection level, uncertain availability where observable,
workload changes, breakouts, replacement roles and late weeks. Omit
unresolved scores, check sensitivity to treating them as zero and
restricting to offensive snaps.

Test one diagnostic correction per target on 2023, 2024 and 2025
using only earlier seasons starting in 2022. Group by profile, position
and the existing projection bands (5, 8, 12, 16, 20). Add the mean
event residual or corresponding quantile of endpoint residuals,
shrunk by n/(n+100). Clip probabilities, floor endpoints at zero,
preserve ordering and use identity for unseen cells. Compare paired
scores by year and position. Require pooled improvement and at least
two improving seasons with at most one worse in each profile. These
are diagnostics only. The underlying shape was fit on overlapping
history. A change to simulations requires independent confirmation
and a coherent joint distribution, including a check on decision quality.

### Findings and decision

Keep the scoring distribution unchanged. The 70% range is close in the
aggregate. The tails differ for specific players. The only pooled
correction to meet both profiles' historical screen was for scores of
five or less. The Brier gain was small, 0.000193 ESPN and 0.000387
Yahoo. Track it against future scores. Changing a single event
probability would leave the lineup draws inconsistent. This audit
establishes no gain in P(win), P(title), lineup choices or same-game
correlations.

| Source | Profile | Scored | Below floor | Above ceiling | Inside | 20+ forecast / observed | ≤5 forecast / observed |
|---|---|---:|---:|---:|---:|---:|---:|
| Replay 2022–25 | ESPN | 11,906 | 14.1% | 14.7% | 71.1% | 15.6 / 15.3% | 27.4 / 26.9% |
| Replay 2022–25 | Yahoo | 12,151 | 14.3% | 14.8% | 70.9% | 18.1 / 17.9% | 27.0 / 26.6% |
| Editor 2026 | ESPN | 144 | 18.1% | 11.1% | 70.8% | 19.5 / 17.4% | 21.3 / 24.3% |
| Editor 2026 | Yahoo | 137 | 11.7% | 10.2% | 78.1% | 21.1 / 19.7% | 21.0 / 27.0% |

- The replay used 12,044 ESPN and 12,366 Yahoo forecasts. Leave 138
  and 215 unknown scores unresolved. Counting every unknown as a zero
  changes coverage to 70.4% and 69.7%. Offensive snaps only give 71.5%
  and 71.3%. Count verified inactive and snap-only zeros in the primary
  analysis. The profiles share many players and games.
- TE exceeded the ceiling 17.2% and 16.9% of the time (1,888 and 1,890).
  QB busted 8.7% and 9.1% versus 7.8% expected in each (1,657 and 1,896).
  Projected lead replacements for high-workload absences beat their
  ceilings 21.4% and 21.0% (318 and 328). Recent breakout players did so
  21.7% and 21.0% (152 and 157). See weekly audit for the exact flags.
  The earlier live mean check found different breakout behavior, so
  applying a historical upside bonus would be premature.
- When the simulator used a play/sit mixture (643 and 650), about 24%
  landed exactly on the floor. A 15th percentile at zero can have far
  fewer than 15% strictly below it. Report ties separately. These
  players reached 20+ less often than forecast (8.2 vs 11.5% ESPN,
  8.8 vs 11.7% Yahoo).
- The 281 archived cases include only two managed rosters over twelve
  weeks. Both had more busts than forecast. Yahoo TE had 12 in 26
  against 27.8% predicted. Small groups and repeated players limit the
  inference. No historical subgroup or correction was selected on 2026.

[All baseline scores by season, position, band and situation](reports/tail_summary.csv)
include interval width, boundary mass, coverage, Brier and quantile
losses. [Event reliability](reports/tail_reliability.csv) uses occupied
bins by lower bound, including 1 in the last bin.
[Paired forward results](reports/tail_forward.csv) include every
position and year with baseline, candidate, changes and fold totals.
Negative deltas improve. The first year supplies training only.

| Profile | Target | N | Baseline | Candidate | Δ 2023 | Δ 2024 | Δ 2025 |
|---|---|---:|---:|---:|---:|---:|---:|
| ESPN | 20+ | 8951 | .115707 | .115846 | +.000019 | +.000243 | +.000156 |
| ESPN | ≤5 | 8951 | .164670 | .164477 | +.000022 | −.000558 | −.000049 |
| ESPN | Floor | 8951 | 1.360300 | 1.360965 | +.002834 | −.000786 | −.000065 |
| ESPN | Ceiling | 8951 | 1.900559 | 1.904721 | +.002002 | +.004537 | +.005934 |
| Yahoo | 20+ | 9148 | .121671 | .121713 | −.000067 | +.000392 | −.000193 |
| Yahoo | ≤5 | 9148 | .162687 | .162300 | −.000177 | −.000803 | −.000189 |
| Yahoo | Floor | 9148 | 1.422195 | 1.420421 | −.002561 | −.002445 | −.000327 |
| Yahoo | Ceiling | 9148 | 1.972974 | 1.976189 | +.002622 | +.004274 | +.002775 |

The 2023/24/25 samples were 2,988/2,947/3,016 ESPN and
3,074/3,004/3,070 Yahoo. Both profiles also passed the screen for WR
floor, WR boom, WR bust and TE bust in position slices. These are
exploratory splits. The ceiling correction hurt every season.

### Provenance and reproduction

The historical panel matches the weekly audit before scoring. Integrate
the lineup sampler's piecewise linear inverse CDF, including endpoint
atoms, zero clipping and sits, without drawing random numbers. This is a
reconstruction with model overlap (2021–25 shape), independent only in
how offsets were trained. The original skill forecast logs omitted
distribution inputs.

For the separate 2026 check use Git history through 35952b68 and full
regular-season kickoff timestamps. For each team in Weeks 3–14 take
the last commit touching that week's page strictly before kickoff.
[Snapshot manifest in ET](reports/tail_archive.csv) records all 33
selected revisions. Week 3 ATL–GB had no editor. The other 32 stored
5,000 confirmation draws in tenths per player. Use the ordinary
editor, omit locked and final players and match unique normalized
name, team, position and week to public weekly roster IDs for labels.
All eligible rows matched. These are rounded draws from the committed
pages, so threshold estimates may differ slightly from the full
simulation. Git commit time cannot establish the exact time someone
viewed the page. Archived play flags and workload cohorts are unavailable.

Reproduce the tables offline from the [anonymous panel](reports/skill_tails.csv.gz).

```bash
.venv/bin/python scripts/score_skill_tails.py reports/skill_tails.csv.gz --save /tmp/tail-check
.venv/bin/python -m pytest -q tests/test_skill_tails.py tests/test_forecast_deadlines.py
```

To rebuild, use the full Git checkout and the public inputs and commands
in the weekly projection audit above through generation of weekly.parquet.
Then run the following in the same shell.

```bash
.venv/bin/python scripts/build_skill_tails.py "$work" "$work/weekly.parquet" "$work/tails"
.venv/bin/python scripts/score_skill_tails.py "$work/tails/skill_tails.csv.gz" --save "$work/tails"
```

Future refreshes write tail_v1 fields at the existing pre-kickoff skill
log checkpoint, including eligible free agents. Grade from Week 16 of
2026 through Week 17 each season using
`.venv/bin/python scripts/grade_skill_tails.py`. Compare ≤5 Brier
against the frozen 2022–25 residual offsets, with the same shrinkage,
bands, eligibility and scoring. Keep missing feeds pending. No eligible
frozen rows at this cutoff. No changes to rankings or recommendations.

## Same-game player correlations, 19 December 2026

### Protocol before scoring

Use the 2022–25 weekly skill audit population, adding walk-forward
team defenses. Pair all distinct eligible players in each game within
each profile. Exclude unknown outcomes from grading only. Check QB
stacks, same-team receivers, opponents and defenses by position pair
and closing total bands below 42, 42 to under 48, and 48+. Separately
check archived 2026 skill players from the same pregame editor draws.
No tuning on those outcomes.

Compare lineup draws with independent columns and a fixed 50% mixture
of the two at game level. Keep player distributions fixed. Primary
score is mean CRPS across pair sums and differences, equal weight per
pair. Report both components, seasons and profiles. Check predicted
score correlations against correlations of standardized forecast errors.
Compare the futures game factor to the lineup factor on the same
roles. Require lower pooled loss and at most one worse season in each
profile versus both alternatives for a new mixture. Replay overlaps the
fit of the base correlation table. Require independent evidence and a
decision test before altering production.

### Results and decision

Keep the current dependence model. The half mixture lost to the
incumbent in four of four seasons per profile, despite beating
independence in all four. The current model also beat independence
on sums and differences separately in aggregate and on the primary
score in all three game environments. The average gain was small,
about 0.1% of CRPS. No change to the optimizer, season simulation or
rankings. No measured change to actual win or championship odds.

[Full scores, components, deltas and game-clustered standard errors](reports/correlation_scores.csv)
and [anonymous pair results](reports/correlations.csv.gz). Lower CRPS
is better. Losses are in fantasy points.

| Profile | Period | Pairs | Current | Independent | Half |
|---|---|---:|---:|---:|---:|
| ESPN | 2022 | 22,317 | 5.69937 | 5.70471 | 5.70101 |
| ESPN | 2023 | 22,654 | 5.70797 | 5.71335 | 5.70928 |
| ESPN | 2024 | 22,006 | 5.71261 | 5.71849 | 5.71383 |
| ESPN | 2025 | 23,001 | 5.65564 | 5.66328 | 5.65844 |
| ESPN | Replay | 89,978 | 5.69359 | 5.69967 | 5.69535 |
| Yahoo | 2022 | 22,921 | 5.75408 | 5.75850 | 5.75515 |
| Yahoo | 2023 | 23,767 | 5.76932 | 5.77441 | 5.77087 |
| Yahoo | 2024 | 22,740 | 5.77433 | 5.77892 | 5.77602 |
| Yahoo | 2025 | 23,688 | 5.73400 | 5.74038 | 5.73600 |
| Yahoo | Replay | 93,116 | 5.75781 | 5.76293 | 5.75939 |
| ESPN | 2026 editor | 35 | 5.49892 | 5.52912 | 5.50606 |
| Yahoo | 2026 editor | 61 | 5.09240 | 5.10113 | 5.09360 |

| Relationship | ESPN predicted / observed | Yahoo predicted / observed |
|---|---:|---:|
| QB and own WR | .259 / .291 | .258 / .301 |
| QB and own TE | .243 / .266 | .242 / .282 |
| Two own WR | .000 / −.008 | .000 / −.008 |
| Opposing QB | .179 / .225 | .178 / .184 |
| QB vs opposing D/ST | −.434 / −.457 | −.434 / −.349 |

The model captures QB stacks and opposition to defenses. A blanket
penalty for starting two receivers from one team has little support.
Yahoo's QB versus defense relationship looks weaker than modeled,
though the current distribution still beat independence by .046
CRPS there. Same-team WR differences are small enough that shuffling
noise matters. These position averages combine several depth roles.
Predicted is the average simulated Pearson correlation, observed is
the correlation of actual errors standardized by each draw column's
mean and SD. Heterogeneous player variances and marginal forecast
errors can also drive differences.

### Method and limitations

The weekly skill replay and walk-forward defense projections cover
1,023 NFL games in Weeks 1–17 per profile. Use defense range divided
by 2.07 with a one-point SD minimum as in weekly projections. Use
all eligible players including unresolved outcomes for the game
matrix, then score complete pairs only. The futures and lineup
correlation matrices agreed on every tested game with matched roles.
Actual fantasy rosters can contain a different subset of players,
which can change the matrix repair. The test does not cover future
injury, role or level changes.

Use 2,048 lineup draws per game with seed 1977 per profile. Shuffle
each column independently over all rows or the first half only,
preserving every player's empirical distribution. Score each sum
and difference by mean absolute error to the observation less half
the mean distance between draws. Small simulation differences remain.
Cluster paired errors within NFL games. Repeated players across games,
overlap of scoring profiles and the base table's 2021–25 fit limit
inference. The 2026 check uses the same 5,000 rounded draws and
cutoffs as the previous audit. Both sides of each same-game pair
share a commit and editor. Only skill players on the two managed
rosters qualify, covering 26 ESPN and 38 Yahoo games. The advantage
over independence was .0302 (SE .0200) and .0087 (SE .0100).
This selected sample cannot confirm a particular role adjustment.

### Reproduction

```bash
.venv/bin/python scripts/score_correlations.py reports/correlations.csv.gz --save /tmp/correlation_scores.csv
.venv/bin/python -m pytest -q tests/test_correlations.py tests/test_skill_tails.py
```

For a full rebuild use the previous audit's checkout, public caches,
weekly projection files and weekly.parquet. Include the 2021–25
public play-by-play and kicking inputs from the championship replay.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 STREAMER_CREDIT_FREE=1 PYTHONHASHSEED=0
.venv/bin/python scripts/championship_inputs.py "$work" units
.venv/bin/python scripts/build_correlations.py "$work" "$work/weekly.parquet" "$work/pairs"
.venv/bin/python scripts/score_correlations.py "$work/pairs/correlations.csv.gz" --save "$work/pairs/scores.csv"
```

## Does optimizing weekly win probability win more games? 19 December 2026

### Before scoring

Extend the earlier ESPN skill-only head-to-head test. Use both profiles,
2022–25, draft offsets 1301–1308, every seat in regular-season Weeks
1–14. Freeze rosters and opponent starters on the championship replay's
baseline path. Include D/ST and K, holding the two assignments fixed.
Compare the optimizer's best_win and best_ev on identical inputs with
4,000 draws per stage. Recheck every disagreement at 20,000 draws with
another seed. No outcome-dependent selection.

Primary measure is paired wins (half for ties) on complete starting
scores. Show missing-as-zero sensitivity, points, flips, repeatability,
and the predicted versus realized edge. Group by points-lineup P(win)
below 40%, 40 to below 50%, 50 to below 60% and 60% or higher.
Use standard deviation of the matchup margin to check risk direction.
Cluster paired differences by NFL season-week. Require a positive pooled
gain beyond two clustered standard errors and at most one worse season
per profile to claim an advantage. This is a fixed-starter comparison.
Do not assume managers execute contingency swaps. Keep separate any
actual archived preset checks.

### Supplemental check after the historical screen

Only 10 of 47 fully scored changes repeated at 20,000 draws. Run
the full 20,000-draw budget from scratch on the first two offsets
1301 and 1302 in every profile-season, including all agreements,
with the original seed. Keep every other rule and the separate
20,000-draw recheck. This nested diagnostic is exploratory.

### Decision and interpretation

Keep production unchanged. No demonstrated win advantage. The
two rules picked identical starters in 9,908 of 9,955 scored team-weeks.
Of the 47 changes, just three flipped the outcome. Two gained a win
on Yahoo and one lost a win on ESPN. ESPN had a net −1 win (clustered
SE 1.00), Yahoo +2 (SE 1.40). Neither cleared the screen. Assigning
zero to missing scores adds five changed decisions, including two
Yahoo losses. Net wins then become −1 ESPN and zero Yahoo. With so
few flips the uncertainty estimates are descriptive. Zero observed
flips cannot establish zero uncertainty.

[Scores and subgroup tables](reports/lineup_choice_scores.csv) and
[anonymous decisions](reports/lineup_choices.csv.gz). Each row compares
one side of a matchup with its own counterfactual. The other side's
lineup stays fixed. Both sides can be evaluated, so these are team-weeks,
not independent games. Wins include half a win for a tie.

| Profile | Year | Scored | Changed | Points lineup wins | P(win) wins | Point difference | Repeated |
|---|---|---:|---:|---:|---:|---:|---:|
| ESPN | 2022 | 1054 | 7 | 527 | 526 | −51.00 | 2 |
| ESPN | 2023 | 1098 | 7 | 549 | 549 | +54.40 | 1 |
| ESPN | 2024 | 1030 | 5 | 515 | 515 | −28.44 | 1 |
| ESPN | 2025 | 1056 | 2 | 528 | 528 | −13.30 | 0 |
| Yahoo | 2022 | 1447 | 10 | 723 | 724 | +30.32 | 2 |
| Yahoo | 2023 | 1470 | 6 | 735 | 735 | −4.38 | 1 |
| Yahoo | 2024 | 1372 | 3 | 686 | 687 | +15.30 | 0 |
| Yahoo | 2025 | 1428 | 7 | 714 | 714 | +1.00 | 3 |

| Points lineup win chance | Scored | Changed | Wider margin distribution | Narrower | Wins gained | Lost |
|---|---:|---:|---:|---:|---:|---:|
| Below 40% | 2366 | 7 | 7 | 0 | 0 | 0 |
| 40 to below 50% | 2596 | 16 | 7 | 9 | 2 | 0 |
| 50 to below 60% | 2618 | 11 | 5 | 6 | 0 | 1 |
| 60% or more | 2375 | 13 | 2 | 11 | 0 | 0 |

The optimizer took more risk for clear underdogs and usually less
for strong favorites. None of those decisions flipped the result.
Closer games accounted for all three flips. Among changes, the
reported probability differences summed to +0.153 expected wins ESPN
and +0.192 Yahoo. On independent 20,000-draw fixed-starter samples,
the same picks gave −0.007 and +0.015 raw expected wins. Those raw
draws omit display calibration. No changed case had a modeled bench
swap. Only four ESPN and six Yahoo choices repeated with a fresh
20,000-draw optimization. Confirmation is still used to choose the
winner among finalists, so the selected probability gap can be
optimistic. This does not justify a new threshold based on three flips.

### Archived recommendations

[2026 preset checks](reports/lineup_presets.csv) use the last committed
ordinary editor before the week's first kickoff, from the skill audit
manifest. Compare starter sets regardless of slot order. Week 3 had
no editor and Yahoo Week 7 was incomplete. Among 21 complete comparisons
17 agreed. Differing players scored −15.30 (ESPN Week 6), −7.48 (Yahoo
Week 9), +6.60 (Yahoo Week 13) and −5.70 (ESPN Week 14) relative to
the points choice. These are fixed pregame alternatives. Managers
could change rosters later.

For a conditional outcome estimate require consecutive snapshot
points-for differences to agree with both teams' record changes and
reconstructed actual starters to match the managed team's total.
Hold the opponent's score fixed, using weekly public skill scores and
team D/ST and kicking results. Both alternatives won the two Yahoo
matchups and lost ESPN Week 14 under these assumptions. ESPN Week 6
failed starter reconciliation and remains unresolved. These estimates
are separate from the replay and cannot establish a live win gain.

### Full-budget results

[Full-budget scores](reports/lineup_full_scores.csv) and
[paired decisions](reports/lineup_full.csv.gz). Of 2,688 team-weeks,
10 lacked a complete starting lineup and 212 had unresolved scores.
The 2,678 comparable lineups had identical points-baseline scores
and opposing scores across budgets. Six disagreements at 20,000 draws
were agreements at 4,000. This check overlaps the main replay.

| Profile | Scored | Changed | Points lineup wins | P(win) wins | Points difference | Repeated |
|---|---:|---:|---:|---:|---:|---:|
| ESPN | 1054 | 4 | 527 | 527 | +3.28 | 2 |
| Yahoo | 1412 | 10 | 706 | 705 | −39.38 | 2 |

No gain at the full budget. The one loss is too little evidence to
conclude that the points lineup wins more either.

### Method and reproduction

Use 64 synthetic drafts (10 ESPN seats, 14 Yahoo) with the same
public inputs as the championship strategy replay, including its
walk-forward defense and team kicker projections. Weekly baseline
coverage, upgrades, standings and streaming order are shared. The
baseline path uses the championship replay's zero convention for
missing past scores. No candidate decisions feed future weeks.
Each side independently faces the other team's fixed projected
starters. Skip 6 ESPN and 28 Yahoo short sides out of 4,480 and 6,272.
Require a public result, verified inactive or snap-only zero for every
skill starter in both choices and the opposing lineup. Exclude another
236 and 527 sides respectively from primary scoring. Standard errors
are for total win differences, clustered over 56 NFL weeks. Players
recur across weeks and both profiles share NFL results. Probability
bands use the points lineup's calibrated probability. Risk compares
the standard deviation of each fixed lineup minus opponent points
using common confirmation samples.

This is a decision replay using historical projections, including
fitted components that overlap the test years. It does not reconstruct
live wire substitutions, actual kickoff-time advice or the impact of
a lineup on subsequent standings, waivers or championship odds.
The full-budget check matches the normal draw count. The light page
uses 5,000 draws and the main replay uses the championship benchmark's
4,000 draws. No model fitting or player-specific tuning.

Offline reproduction from the committed anonymous panels follows.

```bash
.venv/bin/python scripts/score_lineup_choices.py reports/lineup_choices.csv.gz --save /tmp/choices.csv
.venv/bin/python scripts/score_lineup_choices.py reports/lineup_full.csv.gz --save /tmp/full.csv
.venv/bin/python -m pytest -q tests/test_lineup_choices.py
```

For a full rebuild, use a complete checkout including 7dbfa653 and the
weekly audit public caches (player stats, weekly rosters, snaps,
schedules, play-by-play and kicking inputs). Only load locally generated
championship caches. Use the unit histories from that revision for
the archived check.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONHASHSEED=0 STREAMER_CREDIT_FREE=1
work=$(mktemp -d)
for part in espn yahoo units
do
    .venv/bin/python scripts/championship_inputs.py "$work" "$part"
done
.venv/bin/python scripts/replay_lineup_choices.py "$work" "$work/lineup_choices.csv.gz"
.venv/bin/python scripts/replay_lineup_choices.py "$work" "$work/lineup_full.csv.gz" --draws 20000
.venv/bin/python scripts/archived_lineup_choices.py > "$work/lineup_presets.csv"
```

## Independent lineup verification, 19 December 2026

### Protocol before scoring

Use new draft offsets 1501–1504 for the 5,000-draw light optimizer
and 1501–1502 at the normal 20,000 draws. Keep budgets separate.
Follow the previous paired replay, same profiles, seasons, seats,
baseline rosters, locked-in weekly unit assignments and score checks.
These drafts share historical NFL outcomes with the earlier study.

Test one gate. For different starters that sacrifice projected points,
run a fresh 20,000 paired draws against the same opponent. Retain the
choice only if its calibrated edge reaches both 0.5 percentage points
and two paired standard errors. Leave equal projections alone.
Use an independent 80,000-draw sample to grade the original choice
and check the verification interval. Also check a fresh optimization
at 20,000 draws. Show full and light results by profile and season.
Report changes, reversals, repeated selections, predicted and audit
edges, wins and points versus both current and points lineups. Track
favorites and underdogs separately.

Primary is actual paired wins. Require improvement over both baselines
beyond two season-week clustered SEs, at most one worse season and
gains in multiple seasons per profile before changing policy. For
display, compare the original gap to the fresh estimate by absolute
error against the audit sample and report how often a two-SE interval
spans zero. An interval addresses simulation noise only. Do not infer
user behavior or model accuracy from simulated draws.

### Reproduction and interpretation

[Anonymous decisions](reports/lineup_verification.csv.gz) include
both budgets. [Matchup scores](reports/verification_scores.csv) show
both baselines, season-week clustered errors on total win differences,
wins gained and lost, and points deltas. Main excludes unknown player
outcomes and zero counts them as zero for sensitivity. Both skip
incomplete starting lineups. Favorites start at a points-lineup
probability of 50%. [Simulation diagnostics](reports/verification_uncertainty.csv)
use all decisions with different starters regardless of subsequent
score availability. Diagnostic edges and errors are in probability
units. Empty groups have no estimates.

[Display examples](reports/verification_examples.md) reproduce the
page's whole-percent formatting for both starter sets and show what
a separate check could communicate. They use reconstructed forecasts.
The original numbers are selected on the confirmation draws, so
their apparent gap can reflect which finalist got lucky. The fresh
comparison holds both finalists fixed, uses one shared opponent score
per draw, credits half a win for ties, and applies each profile's
calibration. Estimate paired standard error by differentiating the
calibration curve at each win rate and taking the sample SD of the
difference of the weighted win indicators divided by the square root
of draws. The audit sample has its own sampling error. The consistency
count compares the two estimates within two combined standard errors.
Intervals near zero and one can be unreliable.

This replay does not simulate all live features. Both alternatives
have the same unit assignments and opponent starters. There are no
in-progress games, opponent bench moves or emergency waiver adds.
The independent samples include modeled bench replacements if
eligible. Real scores grade fixed starters. A projection difference
within 0.000001 points counts as a tie. The original 20,000-draw
reselection and raw fixed-starter check from the prior replay remain
in the panel for comparison. Neither participates in the gate.
Budgets overlap and share the same verification streams for the
same decision. Do not add their samples together.

Run offline from the repository root.

```bash
.venv/bin/python scripts/score_lineup_verification.py reports/lineup_verification.csv.gz --save /tmp/lineup-check
.venv/bin/python -m pytest -q tests/test_lineup_verification.py tests/test_lineup_choices.py
```

To rebuild from the public inputs described in the previous section,
use the same championship caches generated locally.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONHASHSEED=0 STREAMER_CREDIT_FREE=1
work=$(mktemp -d)
for part in espn yahoo units
do
    .venv/bin/python scripts/championship_inputs.py "$work" "$part"
done
.venv/bin/python scripts/verify_lineup_choices.py "$work" "$work/verify"
.venv/bin/python scripts/score_lineup_verification.py "$work/verify/lineup_verification.csv.gz" --save "$work/check"
```

### Results and decision

Reject the verification rule for live recommendations. It removed
most departures from the points lineup but produced no extra wins
against the current optimizer at either budget. With light draws
it lost three games that the current optimizer won. The small number
of flips also prevents a strong conclusion that the current rule is
better. Leave the lineup, odds, rankings and page unchanged.

| Draws | Profile | Scored | Changed | Kept | Points wins | Current wins | Verified wins | Points vs current |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 20,000 | ESPN | 1,052 | 6 | 3 | 526 | 527 | 527 | −1.80 |
| 20,000 | Yahoo | 1,422 | 4 | 1 | 711 | 711 | 711 | +6.94 |
| 5,000 | ESPN | 2,104 | 12 | 4 | 1,052 | 1,054 | 1,052 | +8.52 |
| 5,000 | Yahoo | 2,854 | 8 | 4 | 1,427 | 1,428 | 1,427 | −44.88 |

Of 2,688 full-budget team-weeks, 10 were short and 204 had
unresolved scores. Of 5,376 light team-weeks, 18 were short and 400
had unresolved scores. Zero sensitivity gave the same win deltas.
In the full run all four retained changes tied on projected points.
Only the 2023 ESPN favorite picked up a win versus points, also won
by the incumbent. In the light run the verification rule cost ESPN a
win in 2022 and another in 2024 (one favorite, one underdog, pooled
SE 1.40 wins). Yahoo lost one underdog win in 2024 (SE 1.00).
Other seasons were unchanged. A zero observed SE with no flips is
uninformative. See the linked tables for all strata.

### How much confidence to show

The separate estimate tracked the simulator's own advantage more
closely in all four comparisons. Below, errors are mean absolute
differences from the 80,000-draw audit in **percentage points**.
Visible means rounding showed a higher win percentage for the
optimized lineup. Unclear counts visible cases where the fresh
interval included zero. Simulation checks include a light Yahoo
disagreement with incomplete real scores.

| Draws | Profile | Different | Repeated | Original error | Fresh error | Visible | Unclear |
|---:|---|---:|---:|---:|---:|---:|---:|
| 20,000 | ESPN | 6 | 2 | 0.224 | 0.087 | 2 | 2 |
| 20,000 | Yahoo | 4 | 1 | 0.372 | 0.086 | 1 | 1 |
| 5,000 | ESPN | 12 | 2 | 0.893 | 0.215 | 9 | 5 |
| 5,000 | Yahoo | 9 | 1 | 0.729 | 0.279 | 8 | 4 |

No change that sacrificed projected points was selected again in
the independent optimization. Of six such changes at full budget,
none passed the fresh rule. Of 16 at light budget, three passed.
None of the audit point estimates reached a half percentage point.
No disagreements had simulated injury replacements. Nine of ten
full and twelve of 21 light intervals included zero. Even some
apparently decisive fresh estimates reversed sign on audit.
For example a light Yahoo comparison showing 47% versus 48%
rechecked at +0.56 points but audited at −0.04.

The examples support testing a plain “too close to call” cue where
the apparent gap is within simulation noise. They cannot establish
how managers will respond. An interval around the selected gap from
the original draws would ignore selection. A separate estimate still
has uncertainty, and the audit measures model agreement only.
Do not claim improved real-world win odds from these diagnostics.

## Injury contingencies and kickoff order, 19 December 2026

### Protocol before scoring

Use draft offsets 1701–1708 in the previous championship baseline
path, every seat and regular-season week 1–14 of 2022–25 in both
profiles. Restore scheduled kickoffs before deciding. Freeze
opponent starters, team defenses, kickers and acquisition decisions.
Compare starting the highest projected lineup unchanged with executing
its bench plans, then moving later starters to FLEX, then selecting
starters using expected points with coverage. Also evaluate the
light 5,000-draw P(win) choice with coverage where a possible sit
exists. Compare it to its own fixed starters and to the covered
points lineup. For a late questionable starter with an earlier
healthy same-position reserve who would lock before inactive news,
compare committing to that reserve with waiting. Use the highest
projected such reserve per starter, without reuse.

Only a weekly inactive listing without game participation triggers
the simulated action. Use strict kickoff locks, no free agents, and
no credit for an unknown result. Use a 90-minute news window and
60-minute sensitivity. Check earlier injury-report timestamps where
available. These are scenarios, not timestamped announcement logs.
Report paired wins (ties worth half), points, exposures and changes,
cluster by NFL season-week, and count distinct inactive events.
Require overall improvement beyond two clustered SEs and gains in
multiple seasons with at most one worse per profile before changing
policy. Test mechanics separately from outcome evidence.

### What was observable

The previous championship inputs carry Q and D tags and estimated
play probabilities but no player kickoff clocks. Without clocks the
optimizer cannot price a fallback. Attach the public regular-season
schedule in UTC to the weekly roster copies. The historical roster
adapter treats ACT and INA alike for forecasting. Use weekly status
INA with no stat or snap line as an outcome only. Verify stats and
snaps at team-game level with the weekly audit reader. A zero alone
never triggers a replacement. The feeds do not give the publication
time of the inactive announcement. Injury report modification times
are different evidence. They are available through 2024 only.

The dated sensitivity requires each uncertain starter and planned
uncertain backup in both arms to have a Q or D report timestamp
earlier than the first kickoff among the original projected starters.
It cannot verify when all other inputs became available. Closing
lines, reconstructed weekly rosters, injury tags and overlapping
fitted years make this a scenario study. Each team-week is one side
of a matchup, using the same opponent's projected starters even
when those starters sit. Keep the underlying baseline standings and
roster moves fixed. Do not interpret this as a playoff replay.

[2026 editor coverage](reports/contingency_archive.csv) checks the
ordinary P(win) preset saved before the week's first NFL kickoff.
Week 3 lacked an editor and Weeks 4–13 lacked direct coverage fields.
Week 14 showed one direct ESPN backup, whose starter did not have
an inactive label, and none on Yahoo. These archives supply no
executed late swap to grade. They cannot reconstruct the full
recommendation, FLEX reshuffles, wire options or manager behavior.

### Comparisons and reproduction

[Anonymous replay](reports/contingencies.csv.gz),
[paired scores](reports/contingency_scores.csv) and
[coverage counts](reports/contingency_coverage.csv). The exposed
comparison requires a potential sit among the two starting groups.
For FLEX versus bench it also requires a slot change. For waiting
versus early it requires a viable earlier reserve. The all-risk
scope includes every roster with any possible sit. Report complete
pairs only, including known inactive zeroes. The two time scenarios
share games and drafts. Each inactive player-week is counted once
per comparison across drafts. A plan can fail to execute, including
when a backup is also announced inactive. Negative scores count.

- Fixed uses the highest point projection in the optimizer's
  enumerated lineups. Bench executes its existing one-use replacement
  plans. FLEX keeps those starters and moves later games to FLEX
  before planning. The execution check enforces slot eligibility,
  locks and chronological order, including moving an unlocked FLEX
  player to free a spot.
- Early starts the best earlier same-position reserve modeled certain
  to play in place of a risky later starter. It still plans cover
  for the remaining starters. This is a forced alternative regardless
  of projection gap. It does not test all possible risk thresholds.
- Covered selects starters by expected points including estimated
  replacement value, then arranges FLEX. Win uses the light optimizer
  and its final slot arrangement. Win fixed keeps its starters with
  no intervention. No free agent, IR move or subsequent reoptimization
  is assumed. The bench plan is fixed before grading.
- The replay requires a reserve's kickoff strictly after the assumed
  announcement. The existing live comparison allows equality. No two
  distinct kickoffs were exactly 90 minutes apart in these slates.
  A simultaneous announcement cannot establish time to act.

Run offline from the repository root.

```bash
.venv/bin/python scripts/score_contingencies.py reports/contingencies.csv.gz --save /tmp/contingency-check
.venv/bin/python -m pytest -q tests/test_contingencies.py
```

For a rebuild use the previous section's public inputs, including
weekly injury reports, rosters, stats, snap counts and schedules.
Generate the trusted local championship inputs as above. Use the
complete Git checkout and public 2026 files for the editor check.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONHASHSEED=0 STREAMER_CREDIT_FREE=1
.venv/bin/python scripts/replay_contingencies.py "$work" "$work/contingencies.csv.gz"
.venv/bin/python scripts/score_contingencies.py "$work/contingencies.csv.gz" --save "$work/check"
.venv/bin/python scripts/archive_contingencies.py > "$work/contingency_archive.csv"
```

### Findings and decision

The most useful intervention was actually replacing a starter
confirmed inactive. Keep the existing contingency advice. These
results do not establish a benefit from changing how the optimizer
selects a risky starter. No change to production or to page values.

Across 64 synthetic drafts, ESPN supplied 4,480 team-weeks and
Yahoo 6,272. Skip 8 and 18 with short lineups and 1,734 and 2,643
without a potential sit anywhere on the roster. Comparisons below
use the exposed subset and 90-minute assumption. Each yearly column
is net wins versus the stated baseline. SE refers to the pooled
difference in wins clustered by NFL season-week.

| Profile | Candidate vs baseline | Scored | 2022 | 2023 | 2024 | 2025 | Net | SE | Points |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| ESPN | Bench vs fixed | 1114 | 1 | 3 | 0 | 1 | +5 | 2.14 | +423.30 |
| Yahoo | Bench vs fixed | 2187 | 6 | 6 | 4 | 2 | +18 | 6.08 | +1456.44 |
| ESPN | FLEX vs bench | 597 | 0 | 0 | 0 | 0 | 0 | 0 | +21.00 |
| Yahoo | FLEX vs bench | 1584 | 0 | 0 | 0 | 0 | 0 | 0 | −12.28 |
| ESPN | FLEX vs fixed | 1114 | 1 | 3 | 0 | 1 | +5 | 2.14 | +444.30 |
| Yahoo | FLEX vs fixed | 2187 | 6 | 6 | 4 | 2 | +18 | 6.08 | +1444.16 |
| ESPN | Wait vs early | 220 | 6 | 4 | 1 | 0 | +11 | 4.47 | +816.44 |
| Yahoo | Wait vs early | 414 | 12 | 7 | 6 | 7 | +32 | 6.19 | +1658.84 |
| ESPN | Covered vs FLEX | 1702 | −4 | −5 | −1 | 1 | −9 | 7.04 | −111.96 |
| Yahoo | Covered vs FLEX | 2626 | 1 | 0 | −2 | 1 | 0 | 5.71 | +297.30 |
| ESPN | Win vs win fixed | 1478 | 8 | 9 | 4 | 3 | +24 | 4.86 | +1772.66 |
| Yahoo | Win vs win fixed | 2433 | 9 | 11 | 9 | 3 | +32 | 7.70 | +2599.74 |
| ESPN | Win vs FLEX | 1477 | −3 | −5 | 1 | 1 | −6 | 6.58 | −183.26 |
| Yahoo | Win vs FLEX | 2427 | −2 | −1 | −1 | 0 | −4 | 5.49 | +416.30 |

- Executing the P(win) lineup's fallback flipped 24 ESPN losses
  and 32 Yahoo losses into wins without losing a win in this sample.
  The starting group changed in 187 and 369 scored cases spanning
  76 and 105 distinct inactive player-weeks. The ESPN comparison
  went from 670 to 694 wins and Yahoo from 1,143 to 1,175. Missing
  outcomes excluded 82 and 204 cases. These are gains against
  inaction. Against the points lineup with its own FLEX and bench
  coverage the optimizer did not show an advantage.
- Pre-positioning FLEX alone changed the final player set only twice
  on ESPN and ten times on Yahoo. No flips is sparse evidence. The
  lack of a measured edge does not establish zero uncertainty.
- Waiting rather than forcing a lower-projected earlier player gained
  15 and lost 4 ESPN matchups, gained 36 and lost 4 Yahoo matchups.
  This comparison combines projection differences and timing. It
  does not support waiting whenever injury news is pending.
- The direction and pooled win differences held at 60 minutes. In
  the dated sensitivity the P(win) fallback gained 11 wins in 689
  ESPN cases and 14 in 1,014 Yahoo cases. Waiting gained 6 in 100
  and 13 in 164 respectively. Shared NFL outcomes and incomplete
  evidence of actual announcement timing limit generalization.
- The priority for a prospective test is recording recommendation
  time, actual inactive news time, starter and backup locks, and
  whether the manager acted. These scenarios cannot measure alert
  delivery or user execution. No evidence here estimates title gains.

## Game-day injury actions, 19 December 2026

The Hub and Lineup now put the next injury decision ahead of the
full lineup. The clock uses scheduled kickoff in ET. Inactive news
is expected approximately 90 minutes earlier. An earlier bench
alternative can lock before then. A replacement or FLEX mover must
still be unlocked at the expected announcement, including at an
exact tie. A watch is conditional. Act now reflects a change from
the current starters. Team refreshes rerun the existing optimizer
and update instructions from newly available statuses. An open
page updates countdowns only. Reload for new data. No automated
transactions, notifications or new probabilities.

Live primary builds record the latest pre-lock plan for each mapped
NFL starter in the user's set lineup in results per profile under
injury_actions.json. Freeze against both player and schedule locks.
Record the first out sighting if observed with an actionable
replacement. Observe the latest synced roster after both scheduled
kickoffs. A match requires the backup starting and the original
starter present but benched. Missing or dropped players can leave
an action unresolved. A match does not prove that the manager saw
or followed the advice. Unmapped, no-cover and alternate-team views
are outside the tracked sample.

Run `.venv/bin/python scripts/grade_injury_actions.py` after weekly
stats, snaps, roster listings and next-week snapshots arrive. A
conditional saved win requires a matched substitution, verified
weekly inactive with no participation, scored backup and a winning
margin strictly smaller than the sum of unique such replacements'
scores. Hold all other results fixed. Count each matchup once.
Regular-season margins use consecutive points-for totals and record
changes. Single-week playoffs require the recorded winner and
available matchup scores. Incomplete or unsupported results remain
ungraded. Platform scoring differences, unrelated roster moves
and the timing of score corrections limit attribution. These are
estimates versus leaving inactive starters in place. No measured
saved wins were available at implementation.

## Opt-in game-day injury notifications, 19 December 2026

Publish a separate RSS feed and subscribed calendar for the primary
ESPN and Yahoo teams. Both follow the existing injury card, including
the recommended bench, wire and FLEX steps. An earlier usable reserve
gets a separate decision time. Each replacement deadline uses the
earliest relevant kickoff. Exact locks and completed decisions are
omitted on rebuild. Playoff byes, failed syncs and missing advice
produce no actionable items. Alternate team views cannot create alerts.

RSS uses a stable per-decision identifier until a material change,
including entering the final hour on a refresh. A probability-only
change does not resend the watch. Persist active state per profile in
results under injury_notifications.json. Expired items disappear on
refresh. Reappearing advice after a pause is a new decision. The
calendar keeps stable event IDs across changes. It requests reminders
at the estimated inactive check and 30 minutes before each deadline.
Use existing page deployment and opt-in clients. No subscription
database, external messages, credentials or workflow changes.

These are public feeds of football decisions. No manager identity,
league identifiers or browser sessions are included. Delivery depends
on the refresh cadence and the subscriber's app. Neither reading an
alert nor acting on it is inferred. The execution grader is unchanged.
Tests cover simulated alerts, publication suppression after a failed
sync, escaping, exact deadlines, changes and deduplication.

```bash
.venv/bin/python -m pytest -q tests/test_injury_alerts.py tests/test_injury_actions.py tests/test_freshness.py
```

# HANDOFF: streamer

## Keeping the code healthy

The owner asked for this to be done regularly, for good. A scheduled task follows this list; anyone may.
On Tuesdays and Saturdays it does only steps 1, 3 and 5; on Thursdays, all of them.

1. `git fetch`, fast-forward to `origin/main`, and see who pushed what lately. Leave files another agent is
   working on alone.
2. Run the full suite, and `.venv/bin/python scripts/health_check.py` (unused code, stray or oversized files).
3. Read the last week of workflow runs: failures, how long the refresh takes against the week before, and the
   warnings in the latest log. A warning that is always there hides the next one: fix its cause or, when it is
   expected, say so in the message.
4. Check that each `results/` log still grows, that both leagues' `sync_status.json` are ok, and that this file's
   open work is still true.
5. Run `.venv/bin/python scripts/check_advice.py` (the last 7 days; add a number for more): recommendations that
   contradict each other, on one page or from one refresh to the next. News in between can make a reversal right, so
   find the cause of each one on the owner's teams. When the code is at fault, the fix goes in a pull request with a
   test, for the owner to merge, because it changes a recommendation. Read DECISIONS.md and the open pull requests
   first: it may be decided or in hand already.
6. Fix what is small and certain, each fix with a test. Report the rest in a few lines instead of starting it.

**Writing DECISIONS.md:** an entry holds the question, the result in a short table, the decision and why. A score
table over about 25 lines goes in `DECISIONS_TABLES.md` under a heading of its own with an `<a id>`, linked from the
entry. A test that checks a script's output word for word reads whichever file holds that table. Tables tests
already check in DECISIONS.md stay there.

Out of bounds without the owner's say (a pull request asks for it): anything that changes a projection, a recommendation or the page; deleting
logs, data, branches or DECISIONS entries; rewriting history; dependency upgrades; changes to workflow schedules or
secrets. Section 2's rules hold. If nothing needs doing, change nothing and say so in one line.

## Thirteen-season draft replay, 29 December 2026

[Design](DRAFT.md#longer-season-replay-design-29-december-2026) ·
[Results](DECISIONS.md#thirteen-season-draft-replay-29-december-2026).
ADP holds on 2013–2025 and is stronger against leaguemates as loose as the
owner's. Neither injury history nor
[five groups of box-score signals](DECISIONS.md#points-per-game-forecasts-before-the-draft-29-december-2026)
improve forecasts enough to matter. Leaguemates repeat only
their quarterback timing (Yahoo), and
[drafting around it adds nothing](DECISIONS.md#drafting-around-quarterback-habits-29-december-2026).
Keep their recaps outside Git.
[August risers and fallers](DECISIONS.md#august-price-moves-29-december-2026) carry nothing the final price misses.
Next: test on 2027 whether late-round players whom experts rank above ADP beat it. From July 1 the
refreshes save [FantasyPros' rankings and ADP daily](DECISIONS.md#daily-draft-prices-29-december-2026).
Run `fantasypros-probe` before then to confirm the `DRAFT` and `ADP` lists, and
check in the first week of July that "Save today's draft prices" counts up.

Rosters before 2016 list each player's final status all year. Use
`early_seasons.dated`. Also open: `projections` gives a blank projection to a
player whose recent game had no opportunities (three backups in 13 seasons).
No live change.

## Full-PPR market and the exact draft, 29 December 2026

[Design and commands](DRAFT.md#full-ppr-market-and-exact-draft-design-29-december-2026) ·
[Results](DECISIONS.md#full-ppr-market-and-the-exact-draft-29-december-2026).
ADP holds on full-PPR prices and the exact in-model draft does not beat it.
The next steps are in the entry above. `scripts/dated_market.py` reads
timestamped 2022–25 drafts. No live change.

## News readings, 22 December 2026

[Every reading is now kept](DECISIONS.md#keeping-every-news-reading-22-december-2026).
Grade week 16 on with `scripts/grade_news_llm.py` (runner-script `grade_news_llm`)
once snap counts are in; `audit_news_readings.py` is for weeks up to the change.

## Running scorecard and news audit, 21 December 2026

The [crowd scorecard](DECISIONS.md#running-crowd-scorecard-21-december-2026)
now runs during publication. Check both `results/<profile>/start_scorecard.json`
files after the first completed slate. Inspect matched pairs, unresolved
players and pending feeds separately. The CSV script remains available.
The [participation audit](DECISIONS.md#pregame-participation-audit-21-december-2026)
is offline. Recheck Week 15 with `.venv/bin/python scripts/audit_news_readings.py 2026 15`
when snap counts are complete. The earlier three-way ranking was sensitive
to timing and participation definitions. No new paid integration was made.

## Start percentage benchmark, 21 December 2026

[Rules, external audit and commands](DECISIONS.md#start-percentage-benchmark-21-december-2026).
No pregame backfill qualified. The first 53 matched forecasts were
pending. After Week 15 results and feeds settle, run
`.venv/bin/python scripts/benchmark_starts.py /tmp/starts --refresh-public`.
Review coverage, then the two-point comparison by week and position.
The script is standalone. Do not add together overlapping thresholds.
Keep advice unchanged until there is evidence from multiple slates.

## Weekly start percentages, 21 December 2026

[Source audit and archive rules](DECISIONS.md#weekly-start-percentage-archive-21-december-2026).
Sync now collects pregame observations in each profile's
`results/<profile>/start_rates.parquet`. Check the weekly sync step's
“start rates” counts and missingness across several slates. No historical
backfill from the 1,180 old snapshots. Confirm platform denominators and
refresh behavior before testing raw rates against rankings and projections.
Use common decision cutoffs and paired outcomes. Advice is unchanged.

## Market anchor, 21 December 2026

[Reproduce the study](DRAFT.md#reproduce-market-anchor-study) ·
[Decision and tables](DECISIONS.md#market-anchor-21-december-2026).
The guarded policy tied the earlier leader at 74 titles in 576 replays,
lost to ADP on additional ESPN seats and still overstated pick gains.
No adoption or page changes. Preserve the frozen comparison. Next,
collect time-stamped draft prices, projections, availability and news
at the same cutoffs. Use a fresh season to test whether discrepancies
reflect stale information or upside. The earlier undated data cannot
establish which source moved first.

## Draft forecast diagnostics, 21 December 2026

[Method and reproduction](DRAFT.md#projection-selection-diagnostic) ·
[Results](DECISIONS.md#draft-forecast-diagnostics-21-december-2026).
Wider same-position search raises selected forecast bias. Early
disagreements lost in all four seasons. The overall gap changes sign
when each selected player-season gets equal weight. Keep the current
draft benchmark. No new signal, ranking or page changes. Next study
market anchoring with training-only calibration, testing both selected
errors and championships. Track time-stamped news, availability and
market inputs separately. Existing data cannot establish news timing.

## Draft ranking comparison, 21 December 2026

[Design](DRAFT.md#draft-ranking-experiment) ·
[Results](DECISIONS.md#draft-ranking-comparison-21-december-2026).
Completed all 576 scenarios including replication of all eight title
searches. Optimal two-pick lineup value beat pure starter VBD but lost
to ADP. Keep the ranking offline. Position errors plus confirmation led
overall but lost to ADP in one additional seed set and one format. All
three led the repeat but trailed ADP on primary. Confirmation's average
effect replicated. Next test the title search on independent timestamped
markets and seasons. Preserve the price-only controls. The uploaded
assistant was used to check the VBD definition only. Its full engine
is separate. No page changes.

## Title factors, 21 December 2026

[Reproduce](DRAFT.md#reproduce-title-factors) ·
[Results](DECISIONS.md#title-factors-21-december-2026).
All eight combinations ran on the 192 primary scenarios. Only independent
confirmation met the criterion for replication. Its ESPN gain depended
on the position-error arm with price forecasts. Forecast MAE rose on
actual shortlists despite better whole-market scores. No live changes.
Next freeze and repeat all contrasts on reps 1 and 2 against the archived
additional controls. Treat the position plus confirmation result as
exploratory. Use timestamped drafts for prospective evaluation.

## Player title search, 20 December 2026

[Reproduce](DRAFT.md#reproduce-player-title-search) ·
[Results](DECISIONS.md#player-title-search-20-december-2026).
Player forecasts beat price on all three errors every season in both
formats. The confirmed policy lost to ADP, 4–7 ESPN and 8–10 Yahoo.
No live changes. Next isolate forecast substitution, position shocks
and confirmation with common scenarios, then grade forecast gains at
actual decision margins by draft round. Keep ADP as control. Avoid
tuning on the same four seasons and collect timestamped market data.

## Title search diagnostics, 20 December 2026

[Commands](DRAFT.md#reproduce-the-title-diagnostics) ·
[Findings](DECISIONS.md#title-search-diagnostics-20-december-2026).
Triple search tied ADP across the primary scenarios. Independent
searches retained 25.6% of deviations. Hindsight scoring rates explained
more of the roster ranking gap than stat weeks. Next test player-specific
rates against the price-only kernel with held-out seasons and check
departures on independent draws. Do not feed retrospective labels to the
draft. No live change. The public market is still undated.

## Title search, 20 December 2026

[Commands](DRAFT.md#reproduce-title-search) ·
[Evidence](DECISIONS.md#title-search-20-december-2026).
The pick-by-pick title search tied ADP on ESPN and lost on Yahoo after
the extra seeds. All 576 ADP controls reconciled. No live integration.
Next check repeated independent search draws on identical prefixes to
separate decision noise from model error. Preserve the dated-market
limitations. Use only trusted locally generated weekly caches.

## Full draft market replay, 20 December 2026

[Reproduce](DRAFT.md#reproduce-the-full-draft) ·
[Results](DECISIONS.md#full-draft-market-replay-20-december-2026).
Ran 576 paired scenarios from the full snake through the championship
in both formats. No alternative consistently beat ADP. Keep the research
offline. The Yahoo blend result changed direction with opponent weights.
Prioritize dated platform boards, room timestamps and prospective testing.
Weekly inputs require trusted local pickle caches. No production change.

## Market replay, 20 December 2026

[Run](DRAFT.md#run-the-market-experiment) ·
[Results](DECISIONS.md#market-replay-20-december-2026).
Reference-room ADP improved retrospective projection and survival
scores. ADP alone led the selected logged decisions. No production
change. Next obtain dated room starts, pre-room ADP and platform ranks.
The optional ranks loader has no verified historical input yet. Keep
raw data local and test full opponent reactions and league sizes before
any title inference.

## Preseason roles and availability, 20 December 2026

[Commands](DRAFT.md#reproduce-the-role-study) ·
[Findings](DECISIONS.md#preseason-roles-and-availability-20-december-2026).
July team listings and workload rank improved season scoring forecasts.
The paired replay lost in three seasons. No production change. Prior SUS
coverage was absent in the test cohort. August depth was dated only for
2025. Next obtain archived preseason injury and suspension reports,
platform rankings and room timestamps. Check repeated-player dependence
before transferring to either league. Keep all raw sources outside Git.

## Preseason projections, 20 December 2026

[Reproduce](DRAFT.md#reproduce-preseason-projections-and-replay) ·
[Results](DECISIONS.md#preseason-projections-20-december-2026).
The August 1 RB/WR model improved points MAE in all four seasons.
Age, usage and rookie pick capital passed the research screen. The
two-pick replay gain reversed without 2024. No live change. Next secure
dated health and eligibility, platform boards and actual draft times.
Test player concentration and transfer to both league sizes before
using any draft rule. Keep source data and private boards outside Git.

## Two-pick draft replay, 20 December 2026

[Commands](DRAFT.md#run-the-two-pick-replay) ·
[Findings](DECISIONS.md#two-pick-draft-replay-20-december-2026).
The timing policy lost in all four years on 6,850 eligible R4 turns.
No production change. The public files lack verified draft times.
Next obtain timestamped preseason boards and draft start times. Replace
the prior-year-only ranking and rerun survival calibration before expanding
to TE or championship simulations. Keep private boards outside Git.

## Draft construction, 20 December 2026

[Reproduce](DRAFT.md#reproduce-the-construction-study) ·
[Results and tables](DECISIONS.md#draft-construction-20-december-2026).
Completed the public 12-team study and 48 forward allocation checks.
No production changes. Next compare taking a second RB, waiting on TE
and saving K for the end against available alternatives using dated
preseason rankings, actual lineup rules and held-out boards. Model who
might still be there next turn. Do not assume a D/ST skip is legal.
Test transfer to other league sizes separately. Championship effects
remain unknown. Keep raw research inputs and private recaps outside Git.

## Public draft expansion, 20 December 2026

[Commands](DRAFT.md#public-draft-research) and
[findings](DECISIONS.md#public-sleeper-drafts-20-december-2026).
The 1,358 retained rooms are all 12-team Sleeper. Private boards remain
separate. Next test dated preseason ranks and actual format settings,
especially 10- and 14-team data. No live or simulation policy change.
Do not redistribute the public study's inputs.

## Opponent research, 20 December 2026

[Grade the two private boards](DRAFT.md#opponent-behavior-and-availability).
Needs improves position loss in both rooms. Next obtain dated rankings
and more drafts and test legal roster constraints. Do not feed the
experimental probabilities into live decisions or title simulations yet.

## Historical draft replay, 20 December 2026

[Runbook](DRAFT.md#paired-historical-replay) and
[proxy results](DECISIONS.md#paired-draft-replay-20-december-2026).
The baseline overselects second quarterbacks. Next audit dated preseason
inputs and opponent availability before drawing strategy conclusions.
No live changes.

## Draft retention update, 20 December 2026

Both private 2026 draft boards are now available from user recaps.
Keep espn.csv and yahoo.csv privately backed up. See the
[results and commands](DECISIONS.md#draft-retention-and-replacement-value-20-december-2026).
Next test depth versus later RB/WR in matched draft replays using
dated preseason boards. No draft policy adopted.

## Draft evidence, 20 December 2026

See [draft audit](DECISIONS.md#draft-preservation-audit-20-december-2026)
and [private export instructions](DRAFT.md). Rebuild roster archives from
full Git history. No real pick sequences acquired. Preserve both official
draft recaps before rollover, then verify the private exporters against them
and inspect dated inputs from the old assistant. The public 2026 ADP window
is too late and the two requested room sizes returned identical values.
No live changes.

## Phone monitor, 19 December 2026

[Activation](README.md#phone-injury-alerts) is pending on a persistent host.
Delivery and workflow dispatch were simulated. Check the first receipt on
the subscribed device and confirm the optional refresh in Actions if enabled.
Disabled profiles need a healthy league sync first. No workflow or page changes.

## Injury subscriptions, 19 December 2026

[Design and checks](DECISIONS.md#opt-in-game-day-injury-notifications-19-december-2026).
[Subscription URLs](README.md#game-day-injury-alerts). Primary team
only. Existing refreshes publish RSS and calendar files, with active
state under each results directory. Delivery and alarms depend on
client subscription and polling. No delivery telemetry.

## Game-day injury actions, 19 December 2026

[Tracking scope and grading](DECISIONS.md#game-day-injury-actions-19-december-2026).
Primary live refreshes log actionable recommendations and later
roster evidence. Run `.venv/bin/python scripts/grade_injury_actions.py`
after the week settles. A missing grade is pending. Monitor coverage
of NFL IDs, post-lock snapshots and confirmed playoff margins.

## Injury contingencies and kickoff order, 19 December 2026

[Study, tables and commands](DECISIONS.md#injury-contingencies-and-kickoff-order-19-december-2026).
Executing P(win) bench plans versus leaving inactive starters in
recovered 24 ESPN and 32 Yahoo replay wins. No incremental win from
FLEX placement alone. Scheduled kickoffs were restored in the study.
Inactive listing times were assumed, and the archived editors yielded
no gradeable live swaps. Keep live policy unchanged. Next measure
timestamped advice, news and execution before estimating real-world
benefit. Offline reproduction uses
`.venv/bin/python scripts/score_contingencies.py reports/contingencies.csv.gz`.

## Independent lineup verification, 19 December 2026

[Decision, tables and commands](DECISIONS.md#independent-lineup-verification-19-december-2026).
Fresh paired estimates better matched an 80,000-draw check. Requiring
verification gained no wins at full budget and lost three at light
budget. Keep the live optimizer and page unchanged. Review the
[display examples](reports/verification_examples.md) before testing
how a “too close to call” cue affects manager choices. A simulation
interval cannot establish real matchup accuracy. No changed lineups
had contingency swaps, which remain a separate question.

## Weekly lineup decision replay, 19 December 2026

[Protocol, results and reproduction](DECISIONS.md#does-optimizing-weekly-win-probability-win-more-games-19-december-2026).
No demonstrated P(win) advantage over maximizing points. Only 47 of
9,955 scored team-weeks changed, with two gains and one loss. The
nested 20,000-draw test had one loss and no gains. Keep production
unchanged. ESPN Week 6 archived starter totals remain unresolved.
A useful next test would reserve independent draws for grading the
selected advantage and check late swaps against actual inactive
announcements before making any new recommendation rule.

## Same-game correlations, 19 December 2026

[Results and reproduction](DECISIONS.md#same-game-player-correlations-19-december-2026).
Current draws beat independent and half-shuffled scores in both
profiles every replay season. Keep the live model. Only 96 archived
skill pairs were available. Prospectively check role-specific
calibration and lineup decision quality before adjusting coefficients.
Offline command is
`.venv/bin/python scripts/score_correlations.py reports/correlations.csv.gz`.

## Weekly skill distributions, 19 December 2026

[Protocol, results, linked tables and rebuild](DECISIONS.md#skill-scoring-distributions-19-december-2026).
24,057 historical and 281 archived editor forecasts. Range coverage
was close to 70% in history. Replacement and breakout ceilings were
exceeded about 21% of the time. Keep the live sampler unchanged.
Only the pooled bust correction cleared both historical screens.
After the next refresh check tail_v1 fields in the existing skill
logs. Run `.venv/bin/python scripts/grade_skill_tails.py` when Week 16
scores and snaps arrive. No frozen records yet. Require independent
confirmation and test the whole distribution and lineup choices before
adoption. The offline audit runs with
`.venv/bin/python scripts/score_skill_tails.py reports/skill_tails.csv.gz`.

## Injury role validation, 19 December 2026

[Protocol, scores and commands](DECISIONS.md#injury-replacement-roles-19-december-2026).
The detailed model raised pooled MAE for every tested position in both
leagues. The simpler position correction showed a small consistent RB
gain. No changes to player values. Both shadow numbers are instrumented
in the existing skill log beginning Week 16. Check collection and run
`.venv/bin/python scripts/grade_role_shadow.py` after scores and snaps land.
No eligible records at the audit cutoff. Require independent evidence
before adoption. Reproduce history with
`.venv/bin/python scripts/grade_injury_roles.py reports/injury_cases.csv`.

## Weekly projection audit, 19 December 2026

[Definitions, results and reproduction](DECISIONS.md#weekly-projection-error-audit-19-december-2026).
24,057 reconstructed 2022–25 forecasts and 4,188 pre-kickoff live
forecasts in 2026 Weeks 3–14. Run
`.venv/bin/python scripts/score_weekly_projections.py reports/weekly_audit.csv.gz`.
No live change. Recent breakout gaps reversed in the live blend. A pooled
injury offset improved historical MAE but hurt live ESPN. Both live
profiles underprojected replacement RBs and overprojected WRs. Next test
vacated carries and targets separately by position with known pregame
status, a predeclared prospective evaluation and the current projection
as control. Weeks through 14 have already been examined.

## ESPN backup components, 19 December 2026

[Full comparisons and commands](DECISIONS.md#espn-backup-component-validation-19-december-2026).
120 fresh drafts, i = 851–880, 2022–25. Engine / prior backups / neither /
lineup / priority / both won 18 / 18 / 21 / 18 / 17 / 17 titles. Neither
component improved title counts in either setting. The highest observed
count came from a descriptive control with two losing years. No live change.
Run `.venv/bin/python scripts/score_backup_components.py reports/backup_components.csv`.
Treat these seeds as evaluated. Prefer new prospective waiver evidence
before revisiting the rank penalty.

## Lineup-aware ESPN backups, 19 December 2026

[Full comparisons and commands](DECISIONS.md#lineup-aware-espn-waiver-backups-19-december-2026).
48 matched fresh drafts, 2022–25, i = 971–982. Engine / prior backups /
lineup screen won 4 / 8 / 7 titles. The screen improved backup starter
usage to 73/78 but failed both adoption comparisons. No live change.
Reproduce with `.venv/bin/python scripts/score_lineup_backups.py reports/lineup_backups.csv`.

## ESPN waiver usage, 19 December 2026

[Full tables and 22 changed priority outcomes](DECISIONS.md#espn-waiver-starts-and-priority-audit-19-december-2026).
All 96 paths matched. 150/196 backup wins started. Their 464 paired starts
averaged +3.07 over an eligible bench substitute. Team scoring improved
only 0.90 points per regular season. Restoring backup priority in isolated
clearances recovered 20 primary targets and displaced two. No live change.
Run `.venv/bin/python scripts/score_waiver_usage.py reports`.

## Conditional ESPN backups, 19 December 2026

[Method, results and commands](DECISIONS.md#conditional-espn-waiver-backups-19-december-2026).
On 48 fresh paired drafts, backup claims recovered 196 of 232 eligible
misses. Both strategies won seven championships and made 36 playoffs.
Six title gains, six losses. No adoption. Run
`.venv/bin/python scripts/score_espn_backups.py reports/espn_backups.csv`.
The tested rule uses same-position season value after all primary requests.
Continue collecting timely forecasts and execution history.

## ESPN claim audit, 19 December 2026

[Decision traces, fresh results and reproduction](DECISIONS.md#espn-waiver-decision-audit-19-december-2026).
All 96 previous ESPN engine drafts reproduced. Of 1,613 extra pickups
the simple rule won on identical boards, only 23 matched a visible
priority crossing. On 48 fresh drafts engine / volume / idle fallback /
drop guard won 8 / 9 / 5 / 3 titles. Both changes rejected. No live change.
Run `.venv/bin/python scripts/score_espn_trace.py reports/espn_claim_trace.csv`
and `.venv/bin/python scripts/grade_espn_policies.py reports/espn_policies.csv`.

## Measured pickup replay, 19 December 2026

[Full results](DECISIONS.md#rival-pickup-volume-and-championship-replication-19-december-2026).
Across 192 new paired drafts the title engine won 17–19 on ESPN and
33–24 on Yahoo against a three-request rule. Neither passed. No live
change. Eight weeks per league support a pickup-volume scenario. Only five
ESPN executions matched, with none confirmed on Yahoo and no eligible
pre-clear forecasts. Simulated volume fell short in both formats.
Run `.venv/bin/python scripts/score_pickup_replay.py reports/pickup_replay.csv reports/pickup_history.csv`.

## Rival waiver competition, 19 December 2026

See [the matched replay](DECISIONS.md#multiple-competing-waiver-requests-19-december-2026)
and [all 256 paths](reports/rival_queues.csv). On 64 fresh drafts with up to
three requests per rival, the engine made 44 playoffs versus 36 and won
8 titles versus 5. Each format gained titles in only one year. At one
request it tied 8–8. No live change. Avoid promising a title lift.
Reproduce with `.venv/bin/python scripts/score_rival_queues.py reports/rival_queues.csv --observed`.
Next check prospective forecasts against confirmed executions and audit
coverage by league. Wednesday holdings include free pickups. Failed rival
requests remain unobserved. Keep trades separate pending observed acceptance.

## Championship strategy validation, 18 December 2026

See “Championship strategy replay” in DECISIONS.md for the frozen protocol,
input audit, full results and limitations. No live model or page change.
Across the 64 paired 2022–25 synthetic drafts, combined advice won 21 titles
versus 9 under a one-upgrade rule. ESPN lost ground in two seasons. Yahoo
improved in four. Giving the control three requests reduced the ESPN lead
to one championship. Yahoo remained ahead by eight. Do not extrapolate
the gains to paying users. Rivals still had one optional upgrade each.

Reproduce from the two committed draft tables without raw caches.

```bash
.venv/bin/python scripts/score_championship.py reports/championship_replay.csv
.venv/bin/python scripts/grade_claim_volume.py reports/championship_volume.csv
.venv/bin/python -m pytest -q tests/test_championship_replay.py
```

## League freshness, 18 December 2026

Check `results/{espn,yahoo}/advice_status.json` after each refresh. A successful
deployment can contain a paused league. Compare the week, roster sync, enabled
flag and view count with that league's sync_status.json. The last Yahoo attempt
before this change failed because its saved session had expired. Renew the
connection in Actions secrets and run weekly.yml with job refresh. Confirm
the new Yahoo snapshot time, enabled advice and rebuilt views. Never copy
session data into logs or the repository.

The gates live in league/freshness.py, league/store.py and publish.py. Run
`.venv/bin/python -m pytest -q tests/test_freshness.py tests/test_team_views.py`.
Historical analysis reads saved snapshots directly. For a golden comparison
check that both builds actually rendered the intended team panels. A paused
league has no recommendations to compare. See “League freshness and recommendation safety”
in DECISIONS.md.

## Playoff Hub, 18 December 2026

Weekly lineup and streaming gains now use the verified knockout bracket,
including game-day team views. See “Championship Hub during the playoffs”
in DECISIONS.md and tests/test_playoff_hub.py. In each six-team league
expect four open games' participants in Week 15, four in Week 16 and two
in Week 17 before results settle. The first-round byes remain contenders.
Check the playoff Hub counts and opponent pairings on rollover. A final
prices the weekly win gain one for one. Multiweek legs have no standalone
weekly title price. Keep regular-season stakes separate.

## Playoff advancement, 18 December 2026

See “Playoff advancement and completed games” in DECISIONS.md. The season
engine now locks completed winners. On the first Week 16 refresh check
the championship simulation log for four survivors per league, total 1,
and verify both semifinal pairings against the platforms. Expect two
survivors in Week 17 and one after the final. The bye count in the log
is the original first-round count. Results come from each fresh sync in
rules.playoff_results. If unavailable, check the scoreboard feed and sync
status, then rerun refresh. Keep any missing game unresolved. Reproduce
offline with tests/test_playoff_advancement.py.

## D/ST and kicker forecast freeze, 18 December 2026

See “Freezing D/ST and kicker forecasts before kickoff” in DECISIONS.md.
Both profiles now have 832 recovered team-game grades through Week 14.
The first Week 15 ranking and the last pregame SF–LAC picks come from
026b39f1. Check the Week 15 update for 32 grades per position and league
once all outcomes arrive. Expect Git evidence on Thursday, live records
on later games and one Git ranking before the first kickoff. Verify both
recorded and revised deadlines. Keep unit_forecasts.parquet append-only.
The recovery script stages the historical baseline separately. Do not
replace later live forecasts with that baseline.

## Forecast log deadlines, 18 December 2026

See “Kickoff deadlines for the remaining forecast logs” in DECISIONS.md.
Keep the compact skill, unit prop and season odds views together with
their _prior files. Weekly odds are filtered by target week before grading.
Week 15 season checkpoints are frozen. Later refreshes may still write
future weeks. Do not backfill Week 5 odds or the missing Yahoo prop.
The recovery script stages the historical baseline only. Recheck the
first Week 16 refresh for a fresh season checkpoint in each league.

## Kicker coverage and incomplete feeds, 18 December 2026

The bust tracker now shares play checks with weekly grading. Inspect the
coverage table and starter groups after each refresh. Week 15 starts with
30 eligible sides per profile. SF and LAC predate bust tracking. Do not
backfill them. Incomplete games wait for refreshed public data. When none
can be verified, expect no scored parquet. A later review rebuilds it from
the retained forecasts. See DECISIONS.md for the replay and limits.

## Pregame kicker bust odds, 18 December 2026

The display and prospective tracker now implement the follow-up below.
See “Pregame bust odds on kicker cards” in DECISIONS.md for the frozen fits.
ESPN uses matchup inputs when available. Yahoo uses the projected mean.
The chance of five or fewer combined kicking points is display-only.
Check results/{espn,yahoo}/kicker_bust.md after rank or update. Forecasts
are in kicker_bust.parquet and verified outcomes in kicker_bust_scored.parquet
once available. The first eligible games are Week 15 after Thursday.
Compare the last pregame forecast against both references and check for
starter changes, splits and missing feeds before drawing conclusions.
Keep the historical fits fixed during prospective grading.

## Kicker no-attempt games and bust probability, 18 December 2026

Research only. See “Kicker zero attempts and conditional bust odds” in
DECISIONS.md for the frozen rules, cache seed and full results. Rerun with
`OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python scripts/grade_kicker_zero.py`.
The 2021–25 replay covered 2,718 regular-season team-games including 35
with no attempt. Adding zeroes improved MAE but missed the rank rule on
both profiles. Keep the current projections, ranks and simulation.

A separate probability of at most five points passed using the projected
mean alone on both profiles. Adding implied total, spread and indoor flag
passed on ESPN only. A next step is to freeze the historical fits, log
pregame probabilities alongside actual starter identity and available
lines, and grade on new weeks before using them in decisions. The replay
used closing lines and team kicking totals. Keep zero-attempt games even
when no kicker stat line exists. No live code or fitted artifacts changed.

## Prospective waiver calibration, 17 December 2026

The live build now grades frozen pre-clear forecasts on next-week ownership.
Check results/{espn,yahoo}/waiver_calibration.md and run
`.venv/bin/python scripts/grade_waiver_competition.py` offline. Neither
league had an eligible pre-clear forecast at 026b39f1. The ESPN pickups
predate the first Thursday forecasts. Yahoo needs a fresh sign-in (issue 12).
The first potential pair is Week 16, closing 2 a.m. ET on 30 December
if the Week 16 decision and Week 17 outcome both arrive. Days with no
sync and our own acquisitions stay ungraded.

The historical replay in “Prospective waiver calibration” in DECISIONS.md
failed the comparison. Keep the engine fixed. Continue collecting real
decisions, including future seasons, before considering either profile.
The weekly reports never apply the shadow adjustment to a recommendation.

## Partial waiver wins and observed competition, 17 December 2026

The page now pairs each target with a cut safe even if other claims miss.
See the replay and archive tables in “Partial waiver wins and observed
competition” in DECISIONS.md. No new fit. Both profiles log the observed
wire at sync and freeze primary waiver odds and decisions on fresh builds.
ESPN also checks executed additions. Yahoo only establishes roster status.
Run `.venv/bin/python scripts/grade_waiver_competition.py` offline after
Wednesday's refresh. Check forecast counts for Week 16 and coverage of
actual events. Week 15 has archived observations only. Keep morning,
next-window and transaction evidence separate. Avoid inferring lost claims
or bidder counts from an absent record. The archive seed is already included.

## Waiver competition, 17 December 2026

Keep the current interest probabilities and rolling claim order. See “Rival
acquisition probabilities and waiver order” in DECISIONS.md and the experiment
on waiver-competition at 235c3933. The full forecast improved average log loss
in both profiles, but changing the order of 77 plans across 128 drafts yielded
no title flips. ESPN gained five regular wins and Yahoo lost two.
Only three own pre-waiver move targets had a paired next-window observation.
For a prospective check, log the displayed probabilities, rank and decision
time alongside the recommended pairs before clearance. Separate transaction
outcomes from later holdings and preserve unknown requests as unknown.

## One-week waiver review, 17 December 2026

Keep current waiver advice. See “One week to reconsider a waiver claim” in
DECISIONS.md. Experiment branch waiver-wait at 372bc372 includes the paired
replay, coverage priority check, archived ownership audit and tests.
Of 128 confirmed single claims, the proposal deferred 26, gained no titles and
lost two on Yahoo. Both targets survived the first round and were gone before
review. Giving the manager precedence over lower-priority coverage pickups
changed no request outcomes. The simulated and observed target pools differ.
For a future test, pair pre-waiver recommendations and forecast claim odds
with actual post-waiver and next-window ownership. Preserve missing listings
as unknown and keep failed claims separate from unobserved requests.

## Quarterback discount evidence, 17 December 2026

The skill log now records synchronized inputs and the actual discount for both
profiles. See “Prospective quarterback discount evidence” in DECISIONS.md.
Run `.venv/bin/python scripts/audit_qb_discounts.py 2026 15` after refresh.
Wait for completed games and sufficient exposed cases before regrading.

## Quarterback starting probability, 17 December 2026

Keep the current backup discount. See the quarterback starting probability tables
in DECISIONS.md and the tested qb-start-probability branch at d6efd4aa.
The replay improved role log loss in all four years but point RMSE exceeded
both leagues' logged forecasts in weeks 9–14 of 2026. Only nine ESPN and one
Yahoo eligible cases had no prop with confirmed teammate pricing by log time.
Grade future weeks against
the actual rule before using role probabilities for transactions or receivers.

## Asymmetric risk, 17 December 2026

Keep production ranges unchanged. See “Asymmetric downside and upside risk” in DECISIONS.md
and the asymmetric-risk experiment at 16d995ec. Fitting separate scales improved distribution
scores in 2022–25, but matchup Brier worsened and the 2026 archive did not confirm the gains.
Quarterbacks without a stat line were far more common in the public replay than in the archive.
Check the projected quarterback pool and starting evidence before interpreting future replay
results. The 2026 weeks were already examined in the disagreement study.

## Forecast disagreement, 17 December 2026

Keep the current player ranges. See “Forecast disagreement and weekly uncertainty” in
DECISIONS.md and experiment branch disagreement-spread at a87bde18. The 70% ranges
covered about 60% of outcomes where sources disagreed most. Most gains came from
recalibration alone. Disagreement did not reliably improve the distribution or matchup
scores beyond that control. The FLEX advantage disappeared with more simulation draws.
The public history lacks the exact standard deviations used at forecast time. For a future
test record pregame spreads and lower and upper quantiles, then check low scores separately
from large positive surprises on fresh weeks.

## Decision-time projections, 16 December 2026

Keep the existing source weights. See “Projection weights by decision time” in DECISIONS.md
for weekly tables and reproduction commands on branch decision-time, commit 41137c76.
A total of 10,729 eligible pregame forecasts were scored on Weeks 6–14. Neither the shared
weights nor the deadline-specific ones cleared the rule. On matched player-weeks the
incumbent forecast generally improved between waivers and kickoff. The same-kickoff
close-pair analysis was exploratory. A future check should use fresh weeks and preserve
the original scoring sheets, publication times and pregame cutoffs.

## Situational usage, 16 December 2026

See “Situational usage and weekly projections” in DECISIONS.md. Code and tests are on
situational-usage at 2fddc1ee. No live change. Neither format passed the projection criteria.
Redistributing explicitly vacated carries and targets separately helped squared error but
hurt absolute error. With only timestamped injury seasons the RMSE benefit nearly disappeared.
Depth and game script added no consistent improvement. The receiver and tight-end splits
are exploratory. Reserve a fresh sample with timestamped absences for any follow-up.

## Waiver replay, 16 December 2026

See “Conditional waiver queues under rolling priority” in DECISIONS.md for the 128 paired drafts,
tables and commands. Keep the existing policy. The independent confirmation fix is on main.
The queue experiment is on conditional-waivers at 0ed2863d. Neither format cleared the title
and regular-season win requirements. The replay's simulated rivals surrendered too many pickups
relative to the estimated probabilities. Check real request outcomes and priority before revisiting.

The signing note below predates the current weekly landing model. See “Practice-squad signings
priced from the practice-squad history” in DECISIONS.md. The 8/12 and 1/6 figures below are
legacy fallback values. Use the latest derived signing values and treat missing rows as unknown.

## Signing update, 16 December 2026, before refresh

This update supersedes sections 1 and 4 below. Do not redo the old fit or use its illustrative card numbers.
The corrected builder (9a190341) succeeded on runner-script run 49785375529, job 153378932057.
The storage redirect was blocked here. The committed CSV is the verified equivalent local run with
fresh public data through Dec 14 finals. To compare runner bytes when storage access is available:

```bash
set -o pipefail
gh api repos/devz0r/Streamers/actions/jobs/153378932057/logs 2>/dev/null |
  sed -E 's/^[0-9TZ:.-]+ //' | sed -n '/^=== CSV ===$/,/^=== END ===$/p' | sed '1d;$d' > /tmp/signings.csv
cmp /tmp/signings.csv data/signing_history.csv
.venv/bin/python scripts/validate_signings.py
```

See DECISIONS under “Veteran signing rebuild” for all ten folds. 460 retained, 422 complete, 38 partial.
No new coefficients. Weekly landing predicted debut and wait but may reflect the game itself. For
a future fit collect timestamped pregame landing records and comparable live per-game forecasts.
Do not tune on these folds. The signing clock, log, fantasy availability and card note are corrected.
Mixon was on Houston reserve in 2025. His Seattle sighting was Wednesday Dec 9 at 10:14 a.m. ET,
the archived report refers to Tuesday, and nflverse has SEA DEV/P07 weeks 14 and 15. One completed
Seattle game without a debut gives 8/12 season play odds and 1/6 expected fantasy share at week 15.
Check both leagues' refresh news lines and derived results/<profile>/signing_values.json at the
workflow commit. Missing news is unknown. Never estimate odds from the page. Before **every** push
fetch and rebase onto origin/main, then run the full suite with four workers and require exit 0.
No force pushes to main, no PRs.

---


For an AI coding agent picking this repository up mid-season. Written Wednesday 16 December 2026 (NFL week 15) at
the end of a long working session with the owner. It holds what the code and DECISIONS.md do not: the working
rules agreed in conversation, the state of the work in progress, what failed, and what is known to be wrong.

Read this file first, then README.md (what the page does). After that, read the DECISIONS.md entries named here.
DECISIONS.md is about 6,600 lines with the newest entries at the end: search its headings rather than reading it
through.

---

## 1. The task

The work in progress is **pricing veterans who sign with an NFL team mid-season**. Joe Mixon is the case that
started it (section 4.1). A six-step plan was agreed with the owner; four steps are done:

| # | Step | State |
|---|---|---|
| 1 | Signed veterans who have not played yet stay priced as signings until they play; each week without a debut counts against them | Done (commit `a11bd97`). Has a bug: section 4.6 |
| 2 | More weight on outside projections (the FantasyPros consensus) for players with few games this season | Tested; failed the held-out test; no change |
| 3 | Build a history of every in-season veteran signing, 2016-2026 | Done: `data/signing_history.csv`. Needs cleaning: section 4.4 |
| 4 | News reader logs why a signed veteran was available and his role (shadow mode) | Done (commit `4b5c89f`) |
| **5** | **Fit what holds up from the history, held out by season, and wire it into the pricing** | **To do: section 4.5** |
| **6** | **The player-card note for a signing** | **To do, after 5: section 4.7** |

Steps 5 and 6 are what this handoff was written for. The owner's main worry for step 5 is overfitting: there are
about 100 usable cases and many tempting splits. A wrong fit changes every recommendation that involves these
players, so ship only what passes the validation rule (section 2). If the owner hands you something else,
section 5 lists the other open work.

---

## 2. Rules that are not negotiable

These were set by the owner over many sessions. Most are not written anywhere else.

1. **Secrets.** Never ask for, accept, paste, echo or log an API key, token or cookie. They live in GitHub
   Actions secrets or a gitignored `.env`. The names:
   - `ODDS_API_KEY`
   - `ESPN_LEAGUE_ID`, `ESPN_S2`, `ESPN_SWID`, `ESPN_TEAM_ID`
   - `YAHOO_COOKIE`, `YAHOO_LEAGUE_ID`, `YAHOO_TEAM_ID`, and `YAHOO_CLIENT_ID`/`_SECRET`/`REFRESH_TOKEN`
   - `FANTASYPROS_API_KEY`, `SPORTSGAMEODDS_API_KEY`, `ANTHROPIC_API_KEY`, `SLEEPER_SEED`

   If one is needed, tell the owner which secret to set.
2. **The repository and the workflow logs are public.** Scripts and probes print no secrets, and only aggregates
   or public data. Issues and commits contain no secret values. Nothing about the owner personally goes in any
   file.
3. **FantasyPros.** Their data stays on the runner (`data/raw/fantasypros/`, gitignored). It is never displayed
   raw: only analysis derived from it appears, credited. It is never committed, and its text is never sent to the
   language model. The news reader reads ESPN's player feed only.
4. **Validation.** A model change ships only if, held out, it is better overall and worse in at most one season.
   "Held out" means by season; by week when only this season's logs exist. Otherwise there are three options:
   - no change;
   - shadow mode (log it and grade it as results come in);
   - a judgment parameter in `config.yaml`, clearly labelled as judgment, that learns from logged outcomes (like
     the signing stage odds).

   Every decision, adopted or not, gets a DECISIONS.md entry with the numbers.
5. **Betting.** Recommend only +EV bets. "Strong leans" are recommendations since 24 December, the owner's call.
6. **Before every push**, run the full suite and confirm exit 0:
   `timeout 900 .venv/bin/python -m pytest -q -p no:warnings -n 4` (`-n 2` when the machine is busy).
7. **Pushing.** The owner wants verified work on `main`, because GitHub Pages builds from main. The session branch
   is updated too:

   ```
   git fetch -q origin main && git rebase -q origin/main && git push -q origin HEAD:main \
     && git push -q --force-with-lease origin HEAD:<your session branch>
   ```

   - Stash and pop if unstaged changes block the rebase.
   - Unverified or risky code goes to the session branch only.
   - After a change that affects the page, dispatch a refresh (section 3).
   - This permission to push to main was given in conversation. If your environment's branch instructions say
     otherwise, ask the owner.
8. **No pull requests** unless the owner asks.
9. **No model names or model identifiers** in commits (other than any required trailer), code, comments, docs or
   PRs.
10. **Times in ET** when talking to the owner.
11. **Subagents** only when they would do the job well and cost less overall. Say when you use one.

### Working with the owner

- Answer the question asked, directly and briefly. When asked a question, answer it; do not act instead.
- "Do X" means: implement it, test it, push it, refresh the page, then report in a few lines what changed and
  what it means for their team.
- The owner pastes tables from the live page. Trust those over anything in the container (section 3).
- They notice when the same player-week shows two different numbers on two tabs. Keep one number per
  player-week across the page.
- Before giving lineup or waiver advice, think through the real-world timing:
  - a lineup slot locks at that player's kickoff;
  - official inactives come out about 90 minutes before kickoff;
  - waivers process Wednesday around 4 AM ET;
  - Yahoo lets you drop a bench player after his game starts.
- If something cannot be done well, say so plainly rather than half-doing it.
- Model and effort recommendations: only when asked. Then give one table with the order of the steps and a model
  and effort for each, and no commentary about saving usage (the owner rejected that).
- They read in the Claude app, sometimes on a phone. Put any file they should read inside the repository.

---

## 3. Environment and tooling

### The cloud container

- **Python:** `.venv/bin/python` (3.11). In a fresh container:
  `python3.11 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt && .venv/bin/pip install -e .`
- **Reachable:** the GitHub REST API through `gh api`, and PyPI.
  - GitHub GraphQL is refused, so `gh pr`, `gh issue`, `gh run` and `gh release` fail. Use `gh api` REST only.
- **Not reachable:** Sleeper's API, Open-Meteo, ESPN, Yahoo, the live page, and GitHub's artifact storage. The
  Pages artifact cannot be downloaded here.
- **nflverse downloads are unreliable** from here. The contracts table loaded in a local test; `ff_playerids`
  did not. Run anything that needs nflverse data on the runner.
- **Gitignored data:** `data/raw/*.parquet` (the nflverse caches), so a fresh clone has none of it. The signing
  history is committed as `data/signing_history.csv`. Tests are offline: autouse fixtures in `tests/conftest.py`
  block nflverse and schedule fetches. Use the `cfg` and `tmp_cfg` fixtures.
- **Stale local page files:** `docs/index.html`, `docs/latest.json` and `docs/views/` are not committed; Actions
  builds and deploys them. Any copy in a container is a stale local build, so never read the live page from it.
  To see live numbers, use one of these instead:
  - the `results/` logs the workflow commits;
  - `data/leagues/<profile>/week_N.json`: league snapshots, with no projections in them;
  - the run logs, e.g. `espn news: Joe Mixon: signed with SEA, 76% to play this season, ...`;
  - or ask the owner.
- **Offline builds** write into the real `results/`, `docs/` and `data/`. Afterwards run
  `git checkout -- results docs data && git clean -fdq results docs data`.

### Workflows (`.github/workflows/`)

| Workflow | What it does | Notes |
|---|---|---|
| `weekly.yml` | Builds the page | Schedules (UTC): Tue/Wed 07:17 (score the week and publish); Sun 08:17; a refresh every 2 hours at :41 and hourly on Sundays 13-21 at :11; waivers Wed 07:47 and 09:47; night-game inactives 22:55/23:55 Sun/Mon/Thu. Manual input `job`: `refresh` (spends no Odds API credits; the one to use), `both`/`update`/`publish` (spend credits), probes, fits (`consensus-fit`, `sleeper-fit`, `wind-fit`, `weather-skill`, `dstk-*`), `golden` (compares the page between two refs). Concurrency group `weekly` (queued, never cancelled). It commits results to main as "weekly: refresh rankings (...)", so **main moves every couple of hours**; always rebase before pushing. |
| `runner-script.yml` | Runs `scripts/<script>.py` on the runner | Read-only token, so outputs must be printed. 90-minute timeout. Its own concurrency group. |
| `sleeper-analysis.yml` | Runs `scripts/<script>.py archive/sleeper` against the Sleeper archive release | Default tag `sleeper-archive-20261205-47459039297`. 120-minute timeout. |
| `sleeper-archive.yml` | The crawl | Uses the `SLEEPER_SEED` secret. |
| `odds-check.yml` | | Not touched recently. |

### Commands

```bash
# refresh the page (no credits)
gh api repos/devz0r/Streamers/actions/workflows/weekly.yml/dispatches -X POST -f ref=main -f 'inputs[job]=refresh'
# run a script on the runner
gh api repos/devz0r/Streamers/actions/workflows/runner-script.yml/dispatches -X POST -f ref=main -f 'inputs[script]=build_signing_history'
# latest run id of a workflow
gh api "repos/devz0r/Streamers/actions/workflows/runner-script.yml/runs?per_page=1" --jq '.workflow_runs[0].id'
# wait (run in the background; background commands stop at 2 hours, so re-arm; foreground sleep is blocked)
until s=$(gh api repos/devz0r/Streamers/actions/runs/$RUN --jq .status) && [ "$s" = completed ]; do sleep 60; done
# the log, timestamps stripped
J=$(gh api repos/devz0r/Streamers/actions/runs/$RUN/jobs --jq '.jobs[0].id')
gh api repos/devz0r/Streamers/actions/jobs/$J/logs | sed -E 's/^[0-9TZ:.-]+ //' > run.log
# a table printed between markers (how data/signing_history.csv was made)
sed -n '/=== CSV ===/,/=== END ===/p' run.log | sed '1d;$d' > data/signing_history.csv
# a release asset (the Sleeper archive zip)
gh api -H "Accept: application/octet-stream" repos/devz0r/Streamers/releases/assets/835232259 > sleeper.zip
```

Artifacts cannot be fetched from here. Getting data back from the runner works only by printing it to the log;
only public data, and aggregates for anything licensed.

---

## 4. The signing work in detail

### 4.1 Why

**Mixon's situation:**
- He last played in 2024, averaging 17.2 PPR a game for Houston.
- He was unsigned through 2025 and most of 2026, and signed with Seattle on Tuesday 9 December 2026.
- Seattle already has Zach Charbonnet (15, 23 and 18 carries in weeks 12-14) and Emanuel Wilson (14 and 10).
- Yahoo lists Mixon "NA" (not active) on SEA; ESPN lists no team. Probably practice squad; not verified.

**What the page showed:** about 12.3 a game for him. That is his value *when he plays*, and the owner read it as
far too high.

**The owner's point:** the reason a player went unsigned matters, and it varies:
- a has-been joining a desperate team or one that needs depth;
- a return from retirement that works, or one that does not;
- an injury (fans say his foot was badly damaged);
- he no longer has it;
- personality;
- the contract.

**The agreed approach:**
1. Measure the league's verdict, which shows up in data: time unsigned, how he left, practice squad or active
   roster, contract, team need.
2. Fit only what holds up.
3. Have the news reader collect the stated reason and role, in shadow mode.
4. Say it on the player card.

### 4.2 How a signing is priced today

The fields, in `league/model.py` on `PlayerRow`:

| Field | Meaning |
|---|---|
| `unsigned` | No team, or a not-on-roster status (Yahoo "NA") |
| `signing_team` | The team he signed with |
| `signing_odds` | His chance of playing this season |
| `signing_wait` | Weeks before he could sign |
| `signing_weeks` | New: weeks since he signed without a game |
| `signing_share` | Expected share of the remaining weeks he plays |
| `news` | The news line behind it |

The pipeline order is in `publish.py` around lines 960-1030:
`news.attach` → `news_llm.shadow` → `projections.project_snapshot` → blends → season simulation → title engine.

1. **`data/news.py` `attach`** resets every signing field, then:
   - watches unsigned QB/RB/WR/TE who are on a fantasy roster, 2%+ owned, or trending on Sleeper;
   - reads ESPN's news for the furthest stage reached (signed / close / talks), and Sleeper's database (a team plus
     status "Active" counts as signed);
   - sets `odds = stage_odds[stage]` (config `roster.free_agent_news`; learned from `results/signing_log.parquet`
     once 5 sightings per stage resolve) `× after_signing(weeks since the first "signed" sighting)[0]`;
   - sets `share = expected_share(odds, lag, weeks_left, since)`;
   - logs each sighting (first per name and stage) to `results/signing_log.parquet`.
2. **`roster/projections.py` `project_snapshot`:**
   - A player whose last game was more than `long_gone_weeks` (18) ago gets 0, unless he is a signing.
   - A signing gets the model's history-based value as `ros_value` ("when he plays") and 0 this week.
   - His first signal is rewritten to "news ...; priced at X a game for TEAM when he plays, Y% to play this season,
     about Z% of the rest of it" (the "Not on a roster yet" block, about line 1916).
   - **New:** a player the platform lists on a *new* team gets the same signing price when all of these hold (the
     block right after `signing = ...`, about line 1700):
     - more than 18 weeks since his last game;
     - no platform projection;
     - no injury tag;
     - a "signed" sighting in the log within 150 days.

     If the platform projects him, the ordinary path applies: the platform's number becomes his season value, or
     the model's when the platform is near his history.
3. **`roster/futures.py` `_initial_absence`:** a signing plays only with probability `signing_odds`. His debut comes
   after `signing_wait` plus a draw from the conditional debut wait (`after_signing(signing_weeks)[1]`), and never
   this week.
4. **`roster/waivers.py` `_ros`:** the ranking value is `ros_value × signing_share`.
5. **`roster/consensus.py` `_clean`:** signings are left out of the consensus blend and log (no team or not
   active), so FantasyPros never moves them.

**The constants** (`futures.py`):
- `PLAYS_AFTER_SIGNING = 13/17`
- `DEBUT_WAIT = (5,3,0,0,1,0,1,2,0,1)`: weeks after signing to the first game, as counts
- `NEVER_AFTER_SIGNING = 4`

They come from 17 fantasy-relevant veterans signed in season, 2022-2025 (DECISIONS: "Free agents the news has
close to signing"). `after_signing(k)` keeps only those still waiting k weeks on: 13/17, 8/12, 5/9, 5/9, 5/9, 4/8,
4/8, 3/7, 1/5, 1/5, then 0.

**Mixon right now** (07:46 UTC 16 Dec run, both leagues): "signed with SEA, 76% to play this season, 41% of the
rest of it", with a value of 12.33 when he plays. It is 76% rather than the intended 67% because of bug 1 in
section 4.6.

### 4.3 The news reader's new fields (shadow)

`data/news_llm.py` reads the ESPN player feed with a language model and logs a structured answer. It now:
- also reads players with `signing_team` set;
- adds three fields:
  - `why_available`: injury, released, retired, suspension, contract, personal, not_stated, or not_applicable;
  - `team_role`: starter, rotation, depth, practice_squad, or not_stated;
  - `role_evidence`: the sentence the answer rests on.

These go to `results/<profile>/news_llm_log.parquet` with a `signing` flag. `scripts/grade_news_llm.py` prints,
for signed veterans, how many played afterwards, by reason and by role. It runs on the runner:
`runner-script`, `script=grade_news_llm`.

Nothing reads these fields. Use them in the model only if they add to the landing spot and contract on graded
cases; none are graded yet.

Caveat: `shadow` runs **before** `project_snapshot`, so the on-team returners priced in projections are never
read. Only players the platform still shows as unsigned are.

### 4.4 The signing history (`data/signing_history.csv`)

**How it was built:** `scripts/build_signing_history.py`, on the runner via `runner-script`, from nflverse's weekly
rosters, player stats, snap counts, schedules and OverTheCap contracts. It has 611 rows.

**A signing**, as defined there: a QB/RB/WR/TE on a roster (statuses ACT, RES, INA, DEV) in a regular-season week
of 2016-2026, week 2 or later, after 3+ regular-season weeks on none, who had a 4+-game season before.

**Columns:**
- At the signing:
  - `gap_weeks`, `seasons_since_game`, `age`;
  - `left_as`: the status/description on the last roster week before the gap;
  - `landed_as`: ACT, DEV (practice squad), RES or INA;
  - `apy_pct`, `value`, `minimum`: the contract;
  - `need`: teammates at his position just moved to IR;
  - `lead_share`, `n_regulars`: teammates' snap shares in the two games before;
  - `prior_season`, `prior_ppg`: his last 4+-game season.
- After, through that regular season:
  - `played`: an offensive snap or a stat;
  - `debut_wait`: the signing team's games before his first;
  - `games`;
  - `snap_pct`;
  - `ppg`: PPR a game played;
  - `ptg`: PPR per team game from the signing on;
  - `ratio`: `ppg / prior_ppg`.

**It must be cleaned before fitting.** Found while writing this handoff; recorded as a correction in DECISIONS
"Signing history: every in-season veteran signing, 2016-2026 (week 15)":

1. **Returns that are not signings.** Players coming back from the suspended (SUS), PUP, exempt (EXE) or
   "not with team" (NWT) lists. Those statuses are not in the on-roster list, so the return looks like a signing.
   Among the 143 with `prior_ppg >= 6`: SUS 14, PUP 6, EXE 5, NWT 5. Older seasons use status codes the recent
   ones do not; check `left_as` value counts per season.
2. **Same-team returns.** The weekly rosters sometimes just have a gap: Tom Brady, 2016 week 5, during his
   suspension, shows as ACT/A01. The builder does not record the team he left. Add `left_team` (his team on the
   last on-roster week before the gap) and drop same-team rows. In 2022-2025, 35 of 219 signings were to the team
   he left.
3. **`minimum` is wrong for missing contracts.** It is `apy_pct < 0.0065`, so NaN counts as "more than minimum".
   The contract match is also loose: OverTheCap row by `gsis_id`, with `year_signed` in {season, season-1}, so it
   can pick up an offseason contract (Marcus Mariota 2020, Tom Brady 2016). Require the team to match. Treat
   "no contract found" as unknown.
4. **Smaller points:**
   - `ppg` is PPR, not league scoring.
   - `debut_wait` counts the signing team's games.
   - A later move to another team still counts his games.
   - `prior` ignores games earlier in the same season (a player cut in week 5 and re-signed in week 9).

**Numbers after dropping SUS/PUP/EXE/NWT, for players with `prior_ppg >= 6`** (113 rows; same-team rows are still
in):

| Landed | n | Played | PPR a game when he played | Of old level (median) | Per team game | Debut wait (team games: count) |
|---|---|---|---|---|---|---|
| Active roster | 51 | 75% | 6.7 | 0.57 | 2.9 | 0: 27, 1: 6, 2: 3, 3: 1, 8: 1 |
| Practice squad | 52 | 35% | 4.7 | 0.41 | 0.8 | spread from 1 to 10 |
| Other (RES/INA) | 10 | 50% | 10.8 | 0.86 | 2.1 | |

- **By position:** QBs played 39% (signed as depth), RBs 62%, WRs 57%.
- **Contract:** the minimum is 93 cases (played 55%, 5.3 a game); above it 10 (70%, 12.7, some not real in-season
  deals); none found 10. **The contract says nothing yet.**
- **Weak or no signal:** whether a teammate just went on IR, and whether a lead back takes 60%+ of the snaps.

### 4.5 Step 5: fit what holds up

**Goal:** replace the 17-case constants with quantities conditioned on the league's verdict, and decide the value
he scores when he plays. Do it only where a held-out-by-season test says so.

**a. Clean the history.** Make the fixes in 4.4, rerun on the runner and cut the CSV out of the log (section 3),
then commit it. Worth adding while there:
- `left_team`;
- elevation or promotion: the week a practice-squad signing first appears ACT, which comes before most
  practice-squad debuts;
- a cleaner contract match.

**b. Fit**, leaving out one season at a time (2016-2025; 2026 is partial, so use it only as an extra check). Shrink
small cells toward pooled rates and keep the splits few.
1. **P(plays this season)** given landing (ACT / DEV / other), position, and weeks since signing without a debut.
   Score by log loss or Brier against two baselines: today's `after_signing` constants, and landing alone.
   - Fit on all clean signings with a prior season, not only `prior_ppg >= 6`: the play rate matters for
     everyone priced.
2. **Debut wait by landing.**
3. **The level when he plays.** The live model's `ros_value` for these players is history-based, not
   `prior_ppg`: Mixon's 12.33 is 0.72 of his 17.2. The walk-forward backtest (`ros_backtest`) does not reproduce
   the live signing path, so evaluate in the file's own terms: predict `ppg` and `ptg` from `prior_ppg` and the
   signals, then decide whether to scale or cap `ros_value` for in-season signings. Say so in DECISIONS.
4. The quantity that matters to the season simulation is availability × level, so `ptg` is a useful check of the
   two together.

**c. Live inputs.** The landing (active or practice squad) has to be known for a current signing.

| Source | Notes |
|---|---|
| nflverse weekly rosters for the current season | `nflreadpy.load_rosters_weekly([season])`; status DEV is the practice squad. Runner only; check how fresh it is mid-week. `ros_backtest.rosters` and `live.py` already load it. |
| Sleeper's player database `status` | Verify the exact value strings for the practice squad before relying on them. |
| Yahoo "NA" and ESPN "no team" | Ambiguous: both also cover players who are simply unsigned. |

Set the landing where the signing fields are set: `news.attach`, and the on-team path in `project_snapshot`.

**d. Wire it in.**
- Extend `futures.after_signing` (e.g. `after_signing(weeks, landed=...)`), or replace it, and use it in
  `expected_share` and `_initial_absence`.
- Keep the fallback when the landing is unknown.
- Add tests in `tests/test_roster_projections.py` and `tests/test_futures.py`.
- Write a DECISIONS entry with the held-out table, whether or not it ships.

**e. Fix the known bugs** in 4.6 while you are in this code.

### 4.6 Known problems in what exists

1. **Weeks since signing are counted in whole days ÷ 7** from the first logged "signed" sighting
   (`news.weeks_since`). Mixon was logged 9 Dec at 15:14 UTC, missed Seattle's week-14 game, and still had
   `signing_weeks = 0` at the 16 Dec 07:46 UTC run. That is why he shows 76% rather than 67%. It turns to 1 seven
   days after the sighting.
   - **Fix:** count completed NFL weeks, or better the signing team's games, since the signing date, from the
     schedule. Byes then stop counting as missed debuts.
2. **The signing log keeps only the first sighting per (name, stage), ever** (`record_signings`). A player cut and
   re-signed keeps his old date, or none once it is over 150 days old.
   - **Fix:** key by team and season as well.
3. **`news_llm.shadow` runs before `project_snapshot`** (4.3).
4. **What the page shows:** ROS columns show `ros_value`, the value when he plays (Mixon 12.3), which reads as an
   expected value. The ranking itself uses `ros_value × signing_share`. Step 6 should make this plain.
5. **The on-team path depends on an earlier sighting.** It needs the log to have seen him "signed" while the
   platform still listed him unsigned. A player the platforms list on a new team before any sighting is priced the
   ordinary way.
6. **The `PlayerRow` fields persist.** The on-team path sets signing fields inside `project_snapshot`. Only
   `news.attach` resets them, so calling `project_snapshot` twice on one snapshot without `attach` keeps them.

### 4.7 Step 6: the card note

Cards show `p.signals[0]` (some lists show `[:2]`; `page.py` around lines 525 and 1704; trade views use
`signals[0]`). For a signing, the first signal should say what the owner asked for, along the lines of:

> signed 9 Dec after two seasons out; practice squad; behind Charbonnet and Wilson; signings like him played 35% of
> the time, 4.7 a game when they did

- **Where to build it:** where signals are set for signings: `projections.py`, the "Not on a roster yet" block,
  and the on-team block.
- **Incumbents:** available from the projection inputs: backfield and target shares, next-man-up, and Sleeper's
  depth charts (`attach_depth`).
- **What it may change:** display only; no numbers change.
- **Expected value:** make it visible next to the when-he-plays value.
- **Test it.**

---

## 5. Other open work

| When | What |
|---|---|
| After weeks 15-16 (around 22-29 Dec) | **News reader: which model.** Grade the two models in `roster.news_llm.models` on settled players (`runner-script`, `script=grade_news_llm`). The owner prefers the cheaper model if quality is not significantly lower. The switch is the order of that list: the first model is the one the model would use. Earlier standings were graded wrongly; see DECISIONS "News reader grading corrected (week 15)". Through week 15 the two readers are level, and on ESPN the free injury tag does as well as either. Add week 16 before choosing. |
| After week 16 | **Consensus weight:** rerun `weekly.yml` with `job=consensus-fit` for the rest-of-season target. Only one week had two later games before. |
| After week 17 | **Betting "strong leans":** [recommendations since 24 December](DECISIONS.md#strong-leans-are-recommendations-24-december-2026), on their record. Look at that record again. |
| After the season | Out-indefinitely probe (`job=indefinite-probe`). Manager skill and trade-acceptance grading on the Sleeper archive: the head-to-head trade arm assumed a yes at the finder's own estimate. Review the betting board's QB rushing distribution. An ESPN quirk with two quarterbacks (Maye and Cam Ward) only if the owner asks. |
| Minor | `scripts/grade_sleeper_odds.py` skipped one league on a TypeError; ignored. |

---

## 6. Recent results (context)

Details are in DECISIONS.md.

- **Season odds on 922 real Sleeper leagues** ("Grading the season odds on real leagues (Sleeper) and on ours
  (week 15)"): the model beats standings-only odds by about 1% Brier in all 4 seasons, for both P(playoffs) and
  P(title), and is well calibrated. On the owner's own two leagues: a tie, with too few teams to tell.
- **Head-to-head on 240 replayed leagues** ("Head-to-head: waivers and trades (after week 14)"):
  - title engine vs a simple rule: +0.32 wins a season;
  - drop bar: no effect, not adopted;
  - trade finder: +1.74 wins, but acceptance is untested.
- **Consensus weight:** no change; the few-games split failed held out.
- **QB rematch vs a division opponent** (answered in chat, not in DECISIONS): the second game carries only a
  little of the first. Correlation +0.09 above other pairs, standard error 0.05, about 1 point either way; rookies
  60 cases, not distinguishable. Not adopted.
- **Fixed this week:**
  - Power and Pts/wk ahead read the playoff weeks once the regular season is over (they showed #1 50% for
    everyone).
  - The playoff-week QB and D/ST & K tables price the current week at the week's own projection, as the lineup
    does (Goff showed 18.0 there and 15.4 in the lineup).
  - Those tables show only weeks you play, and bold your own unit when it is the best.

---

## 7. What failed, and lessons

- **Sleeper ids.** Sleeper's player database leaves the NFL id blank for many players. The first archive odds
  grade mapped 6 players a team and was void. Use nflverse `ff_playerids` too, and **print coverage before
  trusting a result**.
- **Parquet with int dict keys** fails. Key by str, or pickle.
- **`gh` porcelain and GraphQL** fail; use REST. Release assets go through the asset API. Artifacts are
  unreachable: print to the log.
- **An event definition taken on trust.** The signing history counted suspension and PUP returns as signings,
  and missing contracts as above the minimum. I reported the inflated numbers to the owner before checking, and
  they were corrected the same day. Check what an event really is, and how NaN flows through a comparison,
  before reporting.
- **End-of-season edge cases.** Power averaged over zero regular-season weeks and showed 50% for everyone. Check
  what every summary does when its window is empty.
- **Two bases for one number.** The QB table used season level × schedule; the lineup used the week's
  projection. One number per player-week.
- **Advice that ignored lineup locks.** I suggested waiting on Detroit's inactives (about 6:50 PM ET) to decide
  whether to start the 4:25 PM ET quarterback instead. Impossible: his slot locks at his kickoff. The owner
  called it nonsense.
- **"When he plays" values** shown without the chance he plays read as expected values.
- **Recurring background waits** stop at 2 hours: re-arm them.

---

## 8. League context (16 December 2026, week 15)

- **Yahoo (14 teams).** The owner finished 10-4, clinched the 2 seed, and has a week-15 bye. Yahoo reseeds: the
  highest seed left plays the lowest seed left, so the 2 seed meets the higher-seeded first-round winner in
  week 16. The final is week 17. Title odds about 34%.
- **ESPN (10 teams).** The owner is eliminated, and the page is in spoiler mode. The owner uses the page's team
  picker to advise league-mates, which is how the Goff/Mendoza and Mixon questions came up.
- **Week-15 timing:** Sunday is 20 December. In the games discussed: DEN at LV 4:25 PM ET, DET at MIN 8:20 PM ET.

---

## 9. Map of the code

The package is `src/streamer`; the entry point is `python -m streamer` (`cli.py`; `--profile espn|yahoo|all`,
`--offline`). There are two profiles, each with its own scoring and calibration, and one page with a league
switch.

| Stage of a refresh (`publish.publish_profiles` → `publish.publish`) | Modules |
|---|---|
| League sync → `LeagueSnapshot` / `TeamRow` / `PlayerRow`, saved to `data/leagues/<profile>/week_N.json` | `league/espn.py`, `league/yahoo_web.py` (cookie session), `league/model.py` |
| News: signings, return timelines, language-model shadow | `data/news.py` (`attach`, `timelines`), `data/news_llm.py` |
| Projections: nflverse history, volume × efficiency, Vegas scaling, next man up, team share, snaps, weather, future-week schedule factors, comps; D/ST & K from the streaming model | `roster/projections.py`, `roster/schedule.py`, `rankings.py`, `models/` |
| Blends: props, FantasyPros consensus, Sleeper, platform catch-up; the consensus season blend | `roster/vegas.py` (`blend_market`), `roster/consensus.py`, `roster/sleeper_proj.py` |
| Season simulation: per-player weekly scores with absences and signings; season and playoffs on the real schedule and bracket | `roster/futures.py`, `roster/season.py` (`SeasonModel` → `SeasonOdds`) |
| Decisions: moves in title odds (claim/lean/wait, unit tables), waivers, trades, P(win) lineup | `roster/title_moves.py` (`TitleEngine`), `roster/waivers.py`, `roster/trades.py`, `roster/lineup.py`, `roster/add_drop.py`, `roster/dropped.py` (a drop in your opponent's lineup), `roster/waiver_plans.py` |
| Betting boards | `data/betting.py`, `data/game_lines.py`, `data/props*.py` |
| Render | `roster/page.py`, `publish.py` → `docs/` (deployed by Actions) |

- **Logs the workflow commits:**
  - `results/<profile>/`: `odds_log`, `predictions`, `rec_log`, `value_history`, `news_llm_log`/`_cache`,
    `skill_log`, `timeline_log`, ...
  - `results/`: `bet_log`, `prop_lines`, `signing_log`, the game boards.
- **Research:**
  - `scripts/fit_*.py` (fits), `scripts/grade_*.py` (grading);
  - `scripts/h2h_*.py`, replays through `roster/league_replay.py`;
  - `roster/ros_backtest.py`, walk-forward rest-of-season;
  - the Sleeper archive release: 2,000 real leagues, 2022-2025.
- **Config:** `config.yaml`. Most model parameters live under `roster:`, with comments citing DECISIONS entries.
  `long_gone_weeks` is not in it (code default 18).
- **Conventions:**
  - Measured constants live in code with a comment citing the data.
  - Judgment is labelled as judgment.
  - Tests are named as sentences.
  - DECISIONS entries are plain prose with the numbers and a "(week N)" heading suffix.
  - Player signals are short lower-case phrases.

### Glossary

| Term | Meaning |
|---|---|
| season value / `ros_value` | Points a game when he plays, for the rest of the season |
| share | The part of the remaining weeks he is expected to play |
| title points | Percentage points of P(title) |
| claim / lean / wait | The title engine's verdicts on a move; claim is confirmed on a second simulation |
| shadow mode | Logged and graded, read by nothing |
| strong lean | Our chance at least 15 points above the books' |
| forward | Bets flagged from 25 November on, after the rule was found |

## Replacement scoring experiment

The independent replacement scoring candidate is deferred after a paired ESPN replay. See DECISIONS.md, “Independent replacement scoring experiment”, for per-season results and commands. The candidate passed the full suite, but playoff Brier worsened overall and in three of four seasons. The incumbent remains in place. The recovered candidate and regression test are on [archive/replacement-scoring](https://github.com/devz0r/Streamers/tree/c2fa2fc8f95d23bf392204bf554ad762d32a342a). Use DECISIONS.md to replay on the historical base. Future work should test a larger, independently sampled replay, both league formats, and a player-identity-aware treatment before adoption.

## Waiver wire availability experiment

The tested candidate reused the existing initial absence and signing models when building per-week replacement ladders. It missed the adoption rule in both formats. ESPN playoff Brier worsened overall and in three of four seasons. Yahoo title Brier worsened overall and in two seasons. See DECISIONS.md under “Availability on the simulated waiver wire” for the full paired results, commands and limits. The recovered candidate, grader and tests passed the full suite on [archive/wire-availability](https://github.com/devz0r/Streamers/tree/9d2271ddc5b06e708bc5861926ccc66cb070f555). Use DECISIONS.md to replay on the historical base. Production continues to use the incumbent. A future experiment would benefit from timestamped wire snapshots that retain platform NA and signing forecasts.

## Kickoff decisions experiment

See DECISIONS.md under “Reconsidering starters at kickoff” for all results and commands. The tested policy, replay, summary and regression tests are on the [kickoff-decisions branch](https://github.com/devz0r/Streamers/tree/da281073725445ab9304ebe8d8f518426606de6b). Across 2,688 team-weeks the dynamic policy lost one win on ESPN and tied on Yahoo versus refreshing the current optimizer. Retain the incumbent. The replay uses assumed announcement times, completed games and skill players only. An evaluation of decisions during games would need point-in-time fantasy scoring and verified injury updates.

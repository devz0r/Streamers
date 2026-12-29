# Week 16 review (2026)

_Generated 2026-12-29 10:50 ET._

MAE uses the last forecast before each scheduled kickoff. Ranks and top five use one complete slate before the first kickoff. Kicker outcomes combine all kicks by the team, including games without attempts.

## How the model did

| Position | n | MAE | Vegas-only MAE | Rank corr | Vegas-only rank corr | Top-5 hit rate | Vegas-only top-5 | Top-5 avg pts | Slate avg |
|---|---|---|---|---|---|---|---|---|---|
| DST | 32 | 3.73 | 3.77 | 0.383 | 0.368 | 80% | 80% | 10.8 | 7.6 |
| K | 32 | 3.51 | 3.45 | 0.277 | 0.145 | 60% | 60% | 9.6 | 8.7 |

## D/ST: what it got wrong

Rank correlation 0.383 against a Vegas-only 0.368 -- slightly ahead of ranking on the Vegas number alone. The five recommended units averaged 10.8 points against a slate average of 7.6, and 80% of them finished startable (Vegas-only: 80%).

**Biggest overshoots** (projected high, scored low):

| Unit | Opp | Projected | Actual | Miss |
|---|---|---|---|---|
| ARI | NO | 5.1 | -1.0 | -6.1 |
| PHI | HOU | 7.0 | 1.0 | -6.0 |
| ATL | TB | 7.0 | 1.0 | -6.0 |
| IND | CIN | 2.6 | -3.0 | -5.6 |
| LA | SEA | 7.6 | 3.0 | -4.6 |

**Biggest undershoots** (projected low, scored high):

| Unit | Opp | Projected | Actual | Miss |
|---|---|---|---|---|
| CLE | BAL | 6.6 | 17.0 | +10.4 |
| CAR | PIT | 8.1 | 18.0 | +9.9 |
| KC | SF | 5.5 | 14.0 | +8.5 |
| LV | TEN | 6.0 | 14.0 | +8.0 |
| NYJ | NE | 8.7 | 15.0 | +6.3 |

## Kicker: what it got wrong

Rank correlation 0.277 against a Vegas-only 0.145 -- clearly better than ranking on the Vegas number alone. The five recommended units averaged 9.6 points against a slate average of 8.7, and 60% of them finished startable (Vegas-only: 60%).

**Biggest overshoots** (projected high, scored low):

| Unit | Opp | Projected | Actual | Miss |
|---|---|---|---|---|
| NE | NYJ | 7.7 | 0.0 | -7.7 |
| PIT | CAR | 7.6 | 0.0 | -7.6 |
| CHI | GB | 7.8 | 3.0 | -4.8 |
| CAR | PIT | 8.3 | 4.0 | -4.3 |
| DET | NYG | 9.3 | 5.0 | -4.3 |

**Biggest undershoots** (projected low, scored high):

| Unit | Opp | Projected | Actual | Miss |
|---|---|---|---|---|
| JAX | DAL | 9.0 | 18.0 | +9.0 |
| TB | ATL | 9.1 | 16.0 | +6.9 |
| BAL | CLE | 8.1 | 14.0 | +5.9 |
| ARI | NO | 8.2 | 14.0 | +5.8 |
| DEN | BUF | 8.1 | 13.0 | +4.9 |

## Factor ledger: which weights moved and why

Each factor's correlation with actual fantasy points, over the full historical window, the current season to date, and the trailing four weeks. The model weight is derived from a shrinkage blend of the historical and current-season numbers -- the historical prior's pull decays automatically as the season's sample grows.

### D/ST

| Factor | Historical r | Season r | Last 4wk r | Blended r | Weight | Moved |
|---|---|---|---|---|---|---|
| Opponent implied total | -0.289 | -0.333 | -0.333 | -0.318 | -0.941 | -0.005 |
| Point spread | 0.265 | 0.273 | 0.298 | 0.270 | 0.901 | +0.025 |
| Opp points per drive | -0.185 | -0.193 | -0.165 | -0.190 | 0.100 | -0.001 |
| Opp sack rate allowed (O-line) | 0.161 | 0.145 | 0.072 | 0.150 | 0.089 | +0.002 |
| Sack opportunity (def x O-line x volume) | 0.160 | 0.110 | 0.075 | 0.127 | 0.028 | -0.003 |
| Opp pressure rate allowed | 0.152 | 0.040 | 0.024 | 0.078 | 0.082 | +0.005 |
| Game total | -0.124 | -0.192 | -0.165 | -0.168 | -0.354 | +0.026 |
| Takeaway opportunity | 0.119 | 0.086 | 0.056 | 0.097 | 0.055 | -0.008 |
| Defense points allowed per drive | -0.098 | -0.139 | -0.163 | -0.125 | -0.027 | -0.006 |
| Opp INT rate | 0.093 | 0.060 | 0.077 | 0.072 | 0.029 | -0.001 |
| Defense INT rate | 0.085 | 0.060 | 0.060 | 0.068 | 0.045 | +0.003 |
| Opp drives per game | 0.084 | 0.084 | -0.029 | 0.084 | 0.122 | -0.000 |

**Biggest divergences from the historical prior:**

- **Opp pressure rate allowed** is running weaker this season (0.040 vs 0.152 historically). Blended to 0.078, so its weight multiplier is 0.93x.
- **Opp pass rate** is running weaker this season (-0.056 vs 0.052 historically). Blended to -0.019, so its weight multiplier is 0.21x.
- **Opp pressure-to-sack rate** is running stronger this season (0.157 vs 0.053 historically). Blended to 0.121, so its weight multiplier is 2.05x.

### Kicker

| Factor | Historical r | Season r | Last 4wk r | Blended r | Weight | Moved |
|---|---|---|---|---|---|---|
| Point spread | 0.134 | 0.083 | 0.184 | 0.100 | 0.365 | +0.005 |
| Team implied total | 0.122 | 0.080 | 0.105 | 0.094 | 0.243 | +0.006 |
| Implied total x FG rate | 0.109 | 0.038 | 0.063 | 0.063 | -0.005 | -0.001 |
| Implied total x red-zone stall | 0.106 | 0.066 | 0.147 | 0.080 | 0.003 | +0.001 |
| Opponent implied total | -0.099 | -0.049 | -0.173 | -0.066 | 0.001 | +0.000 |
| Wind (mph) | -0.097 | -0.017 | -0.065 | -0.044 | -0.319 | -0.001 |
| Dome / indoors | 0.094 | -0.001 | 0.047 | 0.032 | 0.066 | +0.011 |
| Wind x 50+ attempt share | -0.080 | -0.012 | -0.111 | -0.035 | 0.010 | +0.002 |
| Kicker 50+ attempt share | 0.058 | 0.034 | -0.124 | 0.043 | 0.060 | -0.003 |
| Home field | 0.046 | -0.031 | 0.094 | -0.004 | -0.043 | -0.012 |
| TDs per drive | 0.038 | 0.022 | 0.009 | 0.027 | -0.008 | -0.001 |
| Red-zone trips per drive | 0.037 | 0.008 | 0.050 | 0.018 | -0.010 | -0.001 |

**Biggest divergences from the historical prior:**

- **Dome / indoors** is running weaker this season (-0.001 vs 0.094 historically). Blended to 0.032, so its weight multiplier is 0.68x.
- **FG attempts per drive** is running weaker this season (-0.065 vs 0.021 historically). Blended to -0.036, so its weight multiplier is 0.77x.
- **Wind (mph)** is running stronger this season (-0.017 vs -0.097 historically). Blended to -0.044, so its weight multiplier is 0.92x.

## Per-team in-season adjustments

Season-to-date form blended against each team's own multi-season prior. A team only earns a large adjustment once it has the games to back it up.

**Big Play Points**

| Team | Prior | Season | Posterior | Move | Games |
|---|---|---|---|---|---|
| DAL | 8.18 | 4.27 | 5.63 | -2.55 | 15 |
| MIA | 6.89 | 4.07 | 5.05 | -1.84 | 15 |
| PHI | 7.35 | 4.93 | 5.77 | -1.57 | 15 |
| BUF | 7.37 | 5.13 | 5.91 | -1.46 | 15 |
| HOU | 7.84 | 5.80 | 6.51 | -1.33 | 15 |

**Points Allowed**

| Team | Prior | Season | Posterior | Move | Games |
|---|---|---|---|---|---|
| DAL | 23.57 | 29.80 | 27.63 | +4.06 | 15 |
| JAX | 23.10 | 17.13 | 19.21 | -3.89 | 15 |
| MIN | 22.28 | 16.33 | 18.40 | -3.88 | 15 |
| ARI | 25.24 | 30.93 | 28.95 | +3.71 | 15 |
| NO | 21.04 | 26.47 | 24.58 | +3.54 | 15 |

**Sack Rate**

| Team | Prior | Season | Posterior | Move | Games |
|---|---|---|---|---|---|
| DET | 2.29 | 3.60 | 3.15 | +0.85 | 15 |
| MIA | 2.59 | 1.67 | 1.99 | -0.60 | 15 |
| LA | 2.63 | 1.80 | 2.09 | -0.54 | 15 |
| MIN | 2.70 | 3.47 | 3.20 | +0.50 | 15 |
| CHI | 2.06 | 2.80 | 2.54 | +0.48 | 15 |

## Season-to-date calibration

| Position | Weeks | MAE | Rank corr | Top-5 hit rate |
|---|---|---|---|---|
| DST | 16 | 4.20 | 0.333 | 73% |
| K | 16 | 3.61 | 0.073 | 50% |


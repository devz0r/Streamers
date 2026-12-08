# Week 13 review (2026)

_Generated 2026-12-08 19:36 UTC._

## How the model did

| Position | n | MAE | Vegas-only MAE | Rank corr | Vegas-only rank corr | Top-5 hit rate | Vegas-only top-5 | Top-5 avg pts | Slate avg |
|---|---|---|---|---|---|---|---|---|---|
| DST | 28 | 3.38 | 3.48 | 0.435 | 0.422 | 80% | 80% | 7.2 | 6.1 |
| K | 28 | 3.49 | 3.46 | 0.133 | 0.123 | 60% | 60% | 11.2 | 8.9 |

## D/ST: what it got wrong

Rank correlation 0.435 against a Vegas-only 0.422 -- slightly ahead of ranking on the Vegas number alone. The five recommended units averaged 7.2 points against a slate average of 6.1, and 80% of them finished startable (Vegas-only: 80%).

**Biggest overshoots** (projected high, scored low):

| Unit | Opp | Projected | Actual | Miss |
|---|---|---|---|---|
| DAL | SEA | 4.4 | -3.0 | -7.4 |
| WAS | TEN | 8.3 | 1.0 | -7.3 |
| CIN | CLE | 10.5 | 4.0 | -6.5 |
| JAX | CHI | 7.0 | 1.0 | -6.0 |
| MIA | DEN | 3.7 | -2.0 | -5.7 |

**Biggest undershoots** (projected low, scored high):

| Unit | Opp | Projected | Actual | Miss |
|---|---|---|---|---|
| CHI | JAX | 8.5 | 16.0 | +7.5 |
| CLE | CIN | 6.2 | 13.0 | +6.8 |
| SEA | DAL | 7.4 | 12.0 | +4.6 |
| DET | ATL | 6.3 | 10.0 | +3.7 |
| PHI | ARI | 9.1 | 12.0 | +2.9 |

## Kicker: what it got wrong

Rank correlation 0.133 against a Vegas-only 0.123 -- slightly ahead of ranking on the Vegas number alone. The five recommended units averaged 11.2 points against a slate average of 8.9, and 60% of them finished startable (Vegas-only: 60%).

**Biggest overshoots** (projected high, scored low):

| Unit | Opp | Projected | Actual | Miss |
|---|---|---|---|---|
| R.Fitzgerald | MIN | 8.6 | 3.0 | -5.6 |
| E.McPherson | CLE | 8.8 | 4.0 | -4.8 |
| C.Little | CHI | 7.7 | 3.0 | -4.7 |
| B.McManus | KC | 8.6 | 4.0 | -4.6 |
| K.Fairbairn | PIT | 8.2 | 4.0 | -4.2 |

**Biggest undershoots** (projected low, scored high):

| Unit | Opp | Projected | Actual | Miss |
|---|---|---|---|---|
| A.Borregales | BUF | 7.5 | 17.0 | +9.5 |
| T.Smack | NO | 9.4 | 18.0 | +8.6 |
| C.Ryland | PHI | 7.6 | 16.0 | +8.4 |
| C.Dicker | TB | 7.3 | 15.0 | +7.7 |
| W.Lutz | MIA | 9.0 | 14.0 | +5.0 |

## Factor ledger: which weights moved and why

Each factor's correlation with actual fantasy points, over the full historical window, the current season to date, and the trailing four weeks. The model weight is derived from a shrinkage blend of the historical and current-season numbers -- the historical prior's pull decays automatically as the season's sample grows.

### D/ST

| Factor | Historical r | Season r | Last 4wk r | Blended r | Weight | Moved |
|---|---|---|---|---|---|---|
| Opponent implied total | -0.289 | -0.336 | -0.461 | -0.317 | -0.947 | +0.008 |
| Point spread | 0.265 | 0.278 | 0.379 | 0.273 | 0.912 | +0.005 |
| Opp points per drive | -0.185 | -0.179 | -0.260 | -0.181 | 0.123 | +0.003 |
| Opp sack rate allowed (O-line) | 0.161 | 0.151 | 0.079 | 0.155 | 0.087 | -0.009 |
| Sack opportunity (def x O-line x volume) | 0.160 | 0.118 | 0.094 | 0.134 | 0.041 | +0.006 |
| Opp pressure rate allowed | 0.152 | 0.047 | -0.048 | 0.088 | 0.085 | +0.003 |
| Game total | -0.124 | -0.189 | -0.263 | -0.163 | -0.348 | +0.020 |
| Takeaway opportunity | 0.119 | 0.091 | 0.063 | 0.102 | 0.066 | -0.003 |
| Defense points allowed per drive | -0.098 | -0.145 | -0.222 | -0.126 | -0.031 | -0.017 |
| Opp INT rate | 0.093 | 0.051 | 0.206 | 0.068 | 0.021 | +0.006 |
| Defense INT rate | 0.085 | 0.058 | -0.057 | 0.068 | 0.040 | -0.005 |
| Opp drives per game | 0.084 | 0.087 | 0.025 | 0.086 | 0.123 | -0.009 |

**Biggest divergences from the historical prior:**

- **Opp pass rate** is running weaker this season (-0.061 vs 0.052 historically). Blended to -0.017, so its weight multiplier is 0.18x.
- **Opp pressure rate allowed** is running weaker this season (0.047 vs 0.152 historically). Blended to 0.088, so its weight multiplier is 1.07x.
- **Opp pressure-to-sack rate** is running stronger this season (0.156 vs 0.053 historically). Blended to 0.115, so its weight multiplier is 1.88x.

### Kicker

| Factor | Historical r | Season r | Last 4wk r | Blended r | Weight | Moved |
|---|---|---|---|---|---|---|
| Point spread | 0.134 | 0.066 | 0.148 | 0.092 | 0.352 | +0.007 |
| Team implied total | 0.122 | 0.078 | 0.183 | 0.095 | 0.246 | -0.002 |
| Implied total x FG rate | 0.109 | 0.034 | 0.113 | 0.064 | -0.005 | +0.001 |
| Implied total x red-zone stall | 0.106 | 0.067 | 0.159 | 0.082 | 0.005 | +0.005 |
| Opponent implied total | -0.099 | -0.025 | -0.057 | -0.054 | 0.000 | +0.001 |
| Wind (mph) | -0.097 | -0.010 | 0.043 | -0.044 | -0.335 | -0.024 |
| Dome / indoors | 0.094 | -0.016 | -0.061 | 0.027 | 0.051 | -0.021 |
| Wind x 50+ attempt share | -0.080 | -0.006 | 0.010 | -0.035 | 0.010 | +0.002 |
| Kicker 50+ attempt share | 0.058 | 0.038 | -0.022 | 0.046 | 0.064 | -0.014 |
| Home field | 0.046 | -0.045 | 0.191 | -0.010 | -0.050 | +0.027 |
| TDs per drive | 0.038 | -0.006 | -0.012 | 0.012 | -0.007 | +0.006 |
| Red-zone trips per drive | 0.037 | -0.033 | -0.066 | -0.005 | -0.007 | +0.001 |

**Biggest divergences from the historical prior:**

- **Dome / indoors** is running weaker this season (-0.016 vs 0.094 historically). Blended to 0.027, so its weight multiplier is 0.58x.
- **FG attempts per drive** is running weaker this season (-0.071 vs 0.021 historically). Blended to -0.035, so its weight multiplier is 0.81x.
- **Home field** is running weaker this season (-0.045 vs 0.046 historically). Blended to -0.010, so its weight multiplier is 0.25x.

## Per-team in-season adjustments

Season-to-date form blended against each team's own multi-season prior. A team only earns a large adjustment once it has the games to back it up.

**Big Play Points**

| Team | Prior | Season | Posterior | Move | Games |
|---|---|---|---|---|---|
| DAL | 8.18 | 4.54 | 5.93 | -2.25 | 13 |
| MIA | 6.89 | 4.33 | 5.35 | -1.53 | 12 |
| SEA | 7.60 | 5.50 | 6.34 | -1.26 | 12 |
| IND | 7.11 | 5.17 | 5.94 | -1.16 | 12 |
| CHI | 6.40 | 8.33 | 7.56 | +1.16 | 12 |

**Points Allowed**

| Team | Prior | Season | Posterior | Move | Games |
|---|---|---|---|---|---|
| DAL | 23.57 | 29.77 | 27.41 | +3.84 | 13 |
| MIN | 22.28 | 16.00 | 18.51 | -3.77 | 12 |
| BAL | 20.42 | 26.67 | 24.17 | +3.75 | 12 |
| JAX | 23.10 | 17.83 | 19.94 | -3.16 | 12 |
| TEN | 23.69 | 28.92 | 26.82 | +3.14 | 12 |

**Sack Rate**

| Team | Prior | Season | Posterior | Move | Games |
|---|---|---|---|---|---|
| DET | 2.29 | 3.42 | 2.97 | +0.67 | 12 |
| LAC | 2.55 | 1.50 | 1.92 | -0.63 | 12 |
| MIA | 2.59 | 1.58 | 1.98 | -0.60 | 12 |
| MIN | 2.70 | 3.67 | 3.28 | +0.58 | 12 |
| CHI | 2.06 | 2.92 | 2.57 | +0.52 | 12 |

## Season-to-date calibration

| Position | Weeks | MAE | Rank corr | Top-5 hit rate |
|---|---|---|---|---|
| DST | 13 | 4.20 | 0.350 | 71% |
| K | 13 | 3.67 | 0.060 | 52% |


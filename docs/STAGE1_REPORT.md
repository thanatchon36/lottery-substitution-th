# Stage 1 report (pre-2022 data only) — 2026-11-17

Data used: Google Trends D1a (national, daily, one group per request), draw 1 only, truncated at 2021-12-31 by `lotsub.data.load_trends`. No value dated 2022 or later was read. Script: `scripts/stage1.py`; outputs in `outputs/stage1/`.

## Data available vs. registered
| input | status |
|---|---|
| D1a draw 1 | 143 of 144 requests; L (digital lottery) is mostly zero before 2022, as expected |
| D1b weekly | 3 of 3, but holds only one Thai donor (P); the registered Thai donor pool also needs C series |
| D2a / D2b provinces | **none** (HTTP 400 from Google from TH-10 onward) |
| D3 donors, draw 2 | not run |
| Province covariates | only NSO 2021 household ICT table |

## Validation scorecard
| test | group | result | detail |
|---|---|---|---|
| V1 own-draw response | U | **pass** | +0.67 log points on k=-3..0, p<1e-17 |
| V1 own-draw response | R | **pass** | +0.69, p<1e-17 |
| V1 cross-draw (proxy) | F, G | U responds, F and G do not | F -0.04, G -0.03 on Thai draw days; proper V1 for F needs foreign schedules (V2 data) |
| V3 draw gap | U | **fail** | -24% (threshold -30%), p=0.055 |
| V3 draw gap | R | **pass** | -68% |
| V4 placebo | P | **fail** | -0.049 on k=-3..0 (draw day -0.15), p<1e-8 |
| V2, V5, V6 | — | not computable | foreign schedules, draw 2, province data missing |

## Findings that matter for Stage 2
1. **Denominator effect (cause of the V4 failure).** Trends values are shares of all searches. On draw days total Thai search jumps, so every other term's share falls: P -15% on the draw day, G -12%, F -3 to -6%. U is measured the same way, so a post-2022 change in draw-day total search (e.g., result checking moving into the app) would shift U's profile with no change in underground demand. Proposed addendum: report P1 also as theta_U - theta_P (stacked model, quarter clusters), the placebo-differenced profile change.
2. **The cycle profile drifts.** Before 2022 U's pre-draw spike falls by 5.5% a year (p<0.001) and R's by 7.6% (p<1e-11). This confirms the registered trend terms; without them P1 would be biased.
3. **Recalibrated power is far below the pre-data guess.** The U series is noisy (median value 18, day-level residual s.d. 0.52, little autocorrelation). With one download, power of P1 at a 15% fall is 0.39 (MDE about 25%). By the registered rule (power < 0.60), **P1 is exploratory** under current data. Upper-bound power if the noise is sampling noise averaged over repeated downloads: 2 downloads 0.65, 4 downloads 0.93 (`power_design_a_by_downloads.csv`).
4. **U did not collapse during the 2020 gap** (-24%), unlike R (-68%). Consistent with a large non-transactional component in U search, or with underground operators settling on other results while official draws were suspended. Either way it argues for reading P1 as a lower bound (Proposition 1).

## Status of the confirmatory family
- P1: exploratory with one download; restorable with 2-4 downloads of D1a (144 requests each).
- P2, P3: cannot be estimated (no province Trends data, no exposure measure).
- **No confirmatory test can be run with the data in hand.**

## Unresolved before Stage 2
- **Novelty.** RePEc lists PIER DP 218 as "Eliminating the Black Market: Evidence from a Lottery Gambling Policy in Thailand". This may study the same policy and outcome. The paper itself has not been read. Per CLAUDE.md this is a stop point.
- Events E01, E02 (Google data changes) not found; E16 not found; E03 and E17 conflict with config/events.csv (see facts/events_verified.csv).

# Pre-Analysis Plan — Legal Digital Lottery and Substitution toward Illegal Gambling in Thailand

Author: Thanatchon Chongmankhong · Version 1.0
Locked before any Google Trends outcome series was downloaded. The SHA-256 of this file is recorded in `docs/PAP_LOCK.txt`. Every departure is logged in `docs/deviations.md` with its date and reason, and the paper reports both the registered and the revised result.

Data on disk at lock time: the GLO draw calendar (dates only) and OxCGRT stringency for Thailand. No search, survey, police or province data.

## 1. Questions and hypotheses

Products: L legal digital lottery; O private resale platforms; U underground lottery on official results; F foreign and online numbers games; G non-lottery online gambling (football betting reported separately as G_fb); R attention to the draw; C digital-diffusion control; P placebo.

All tests are two-sided.

- **H1 (within-cycle substitution).** After digital sales begin, search for U in the four days up to and including the draw falls relative to the rest of the cycle.
- **H2 (dose).** The H1 effect grows with the digital quota offered for the draw.
- **H3 (exposure, lottery).** The ratio of U+F to G falls more after June 2022 in provinces with higher pre-2022 digital readiness.
- **H4 (exposure, gateway).** The ratio of G to C rises more after June 2022 in provinces with higher pre-2022 digital readiness.
- **H5 (closeness of substitutes).** During the 2020 draw gap U falls and F rises relative to G; if N3 launches with at least six months of data, its effect on U exceeds that of the six-digit digital lottery.

## 2. Primary tests (Holm-adjusted as a family of three)

- **P1 (Design A).** Average of the Post × k coefficients for k = −3,…,0 in the conditional Poisson regression of daily U on day-of-week dummies, k dummies (k = −7,…,2, reference k ≤ −8), k × linear time trend, and Post × k, with draw-cycle fixed effects. Each cycle is read from the one request window that contains it whole. Standard errors clustered by calendar quarter; t with G−1 degrees of freedom. A randomisation p-value over placebo start dates in the pre-period is reported alongside.
- **P2 (Design C, DDD).** Average of the exposure × event-bin coefficients for bins 0–3 (June 2022 – May 2024) in a binomial GLM of the share U+F / (U+F+G) with province and month fixed effects and trials equal to U+F+G (index units). Exposure is the first principal component of pre-2022 smartphone use, internet use and Half-half take-up, standardised. Bins are six months; bin −1 is the reference. Standard errors clustered by province, t with G−1 degrees of freedom; a wild score bootstrap p-value (Webb weights, 999 draws) is reported alongside.
- **P3 (Design C, gateway).** As P2 for the share G / (G + C).

The trend term in P1 is included because the pre-data simulation (Section 6) shows that a profile drifting by 4% a year makes the specification without it over-reject; the specification without the trend is reported as a secondary result.

## 3. Secondary analyses

Design A for F, G, L and R; dose specification (quota) for H2; Design B (synthetic DiD on national weekly series with the donor pool chosen by the rule in Section 6); Design D (2020 draw gap); Design E (N3, conditional); police statistics as a secondary outcome; heterogeneity by region and by terciles of exposure; football betting separately.

## 4. Measurement rules

- Seed terms and the expansion rule are in `config/keywords.yaml`; expansion uses related queries from 2015–2021 only and is frozen before Stage 2.
- Each group is a union query. Design A requests each group alone. Design C requests U+F, G and C together for each province.
- Every request is downloaded twice, at least 24 hours apart, with the window shifted by one day; the analysis averages the two draws. Repeat downloads that return identical values are flagged and counted as one draw.
- Provinces enter Design C if both series in a comparison are non-zero in at least 70% of pre-2022 months; all provinces are used in a robustness check.

## 5. Validation scorecard (Stage 1 data only)

| test | pass if |
|---|---|
| V1 calendar | each group peaks on its own draw days (p < 0.01) by at least twice its response to other products' draw days |
| V2 schedule change | the day-of-week pattern of F breaks at a documented schedule change (p < 0.01) |
| V3 draw gap | U and R fall by at least 30% relative to trend during 17 Mar – 15 May 2020 |
| V4 placebo | P shows no draw-day response and no break at the policy date (p > 0.10) |
| V5 reliability | ICC between the two draws ≥ 0.9 monthly, ≥ 0.7 daily |
| V6 external | province ranks correlate positively with survey and police data |

A group that fails V1 or V4 cannot serve as a primary outcome. If U fails, P1 and P2 are run on U+F and reported as such.

## 6. Decision rules fixed before data

- **Primary or exploratory.** A design whose simulated power at a 15% effect is below 0.60 under the Stage 1 recalibration becomes exploratory and leaves the Holm family.
- **Recalibration.** Stage 1 re-estimates the noise, profile and volume parameters marked (*) in `config/params.yaml` from pre-2022 data, re-runs the simulations, and records the result before Stage 2 opens.
- **Design B donor pool.** Thai placebo and digital-control series ("Thai donors"), the pool with the smallest simulated error under a heterogeneous 2022 measurement break (the draft had named all donors; the simulation changed this before lock). All-donor and foreign-donor pools are reported as robustness. If the Stage 1 pre-period fit of the Thai pool is poor (pre-period RMSE more than twice that of the all-donor pool), the comparison is re-run with the estimated factor structure and the pool with the smaller simulated error is used.
- **Interpretation.** "Substitution away from illegal lottery" is concluded only if (i) P1 and P2 are both negative and at least one survives Holm, (ii) the implied effect on illegal lottery products relative to the digital control, P2 + P3, is negative, so that a negative P2 is not produced by a rise in G alone, and (iii) no design that passed validation gives a significant estimate of the opposite sign. "Gateway" is concluded only if P3 is positive, survives Holm, and the event-study pre-period coefficients are jointly insignificant at 10%. Otherwise the paper reports the result as inconclusive with its minimum detectable effect.
- **Size of the Design A effect.** P1 measures a change in the shape of the draw cycle. It is reported as a lower bound on the proportional fall in buying-related search, not as the fall itself (paper, Proposition 1).
- **Robustness to parallel-trend violations.** P2 and P3 are reported with relative-magnitude bounds (Rambachan and Roth 2023) and the breakdown value of M̄.

## 7. Staging

Stage 1: download everything; the loader exposes only dates before 2022-01-01. Run V1–V6, recalibrate, re-run power, freeze keyword expansion, append the results to this plan as an addendum with its own hash.
Stage 2: open the full sample and run Sections 2–3 exactly as written.

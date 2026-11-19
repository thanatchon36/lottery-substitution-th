# Addendum to the Pre-Analysis Plan — Stage 1 results and decisions

Locked 2026-11-17, after Stage 1 and before any Google Trends value dated after 2021-12-31 was read. The original plan (`PAP.md`, hash in `docs/PAP_LOCK.txt`) is unchanged. This addendum records what Stage 1 found and how the registered rules apply to the data actually obtained. Full results: `docs/STAGE1_REPORT.md`, `outputs/stage1/`.

## A1. Data obtained
National daily series (D1a), one download; national weekly series (D1b), one download. No provincial series (D2a/D2b: Google returned HTTP 400), no donor categories (D3), no second download. Province covariates: one 2021 household ICT table.

## A2. Validation
V1 passes for U and R. V3 passes for R and fails for U (-24% against a -30% threshold). V4 fails: the placebo falls on draw days (draw day -15%), which Stage 1 traces to Google's normalisation by total searches. V2, V5, V6 could not be run.

## A3. Application of the registered rules
1. **P1 is exploratory.** Recalibrated power at a 15% fall is 0.39 with one download, below the 0.60 threshold (PAP §6). It is estimated and reported as written in PAP §2, but it is not a confirmatory test.
2. **P2 and P3 are not estimated.** The provincial search data could not be obtained. The paper reports this and does not substitute another design for them.
3. **The confirmatory family is empty.** No result in this version is presented as a confirmatory test of H1–H5, and the conclusions in PAP §6 ("substitution", "gateway") are not drawn. Estimates are reported with their minimum detectable effects.

## A4. Additions decided before Stage 2 (approved by the author on 2026-11-17)
1. **Placebo-differenced P1.** P1 is also reported as theta_U − theta_P, from a stacked conditional Poisson model of U and P with group-specific cycle effects, day-of-week effects, profiles and trends, clustered by quarter. Reason: the denominator effect found in V4.
2. **V4 break test first.** The second part of V4 (no break in P's profile at June 2022) is run first in Stage 2, with the P1 specification applied to P.
3. **Design B in exploratory form.** The registered Thai donor pool cannot be formed (one Thai donor). Design B is replaced, as exploratory, by before–after comparisons of within-request weekly ratios (U/P, F/P, G/P) over the 26 weeks either side of June 2022, excluding the four weeks after the start, with HAC standard errors.
4. **Design D on the data in hand.** The 2020 gap test of PAP §3 is run for U, F, G, R and P on daily data. The F-versus-G contrast of H5 is reported with an approximate standard error that ignores covariance.
5. **Specification curve for P1** over: trend terms (yes/no) × clustering (quarter/cycle) × primary window (k = -3..0 / -1..0) × sample start (2015/2017) × placebo differencing (no/yes).
6. **Dose analysis (H2) not run.** Per-draw digital quotas were not obtained.
7. **Novelty.** RePEc lists PIER DP 218 as "Eliminating the Black Market: Evidence from a Lottery Gambling Policy in Thailand". It has not been read. The author has decided to proceed, and the paper states the possible overlap.

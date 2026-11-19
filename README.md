# Where Does the Demand Go? Legal Digital Lottery and Substitution toward Underground and Online Gambling in Thailand

Code, registered design and paper for **Thanatchon Chongmankhong**, *Where Does the Demand Go? Legal Digital Lottery and Substitution toward Underground and Online Gambling in Thailand* (November 2026, design version).

In June 2022 Thailand began selling government lottery tickets at their 80-baht face value in the Pao Tang app. The project asks whether this drew demand away from the underground lottery, which settles on the same official draw, or moved players toward foreign numbers games and online gambling. Demand is measured with Thai-language Google searches for six product groups. Effects are identified with four designs:

- **Design A** compares the shape of search within each draw cycle before and after the policy.
- **Design B** applies synthetic difference-in-differences to national weekly series.
- **Design C** uses differences in provinces' pre-2022 digital readiness, with a within-province comparison across gambling products.
- **Design D** treats the 61 days without an official draw in 2020 as a stock-out.

## Status

This is version 2.0, a working paper with exploratory estimates.

- **Plan.** `PAP.md` was locked before any Google Trends outcome series was downloaded; its hash is in `docs/PAP_LOCK.txt`.
- **Stage 1.** Validation and recalibration were run on pre-2022 data only (`docs/STAGE1_REPORT.md`, `outputs/stage1/`). The decisions they forced were locked in `PAP_addendum_stage1.md` (hash in `docs/PAP_ADDENDUM_LOCK.txt`).
- **Stage 2.** Stage 2 was opened on 2026-11-17 (`docs/STAGE2_OPENED`); results are in `outputs/results/`.
- **No confirmatory tests.** The data obtained support none: P1 is below the registered power threshold with one download, and the provincial data needed for P2 and P3 could not be obtained. All estimates are exploratory.
- **Next round.** Three or more further downloads of the national daily series, and provincial requests split into shorter queries, would make the registered tests confirmatory without new choices.

## Layout

| path | content |
|---|---|
| `PAP.md` | pre-analysis plan (hash in `docs/PAP_LOCK.txt`) |
| `config/` | keyword protocol, event file with verification status, simulation parameters |
| `src/lotsub/` | library: draw calendar, Google Trends simulator, estimators, staged data loader, figure QA |
| `tests/` | unit tests (`pytest -q tests/`) |
| `scripts/` | Google Trends downloader, Monte Carlo studies, figures, tables |
| `data/raw/auto/` | draw dates (2006–2026) and OxCGRT stringency for Thailand |
| `data/raw/inbox/` | data collected in round 1: Google Trends downloads, facts, province table (see its README) |
| `docs/` | agent prompts for the data still to collect, deviations log, references to verify |
| `outputs/mc/` | simulation results |
| `paper/` | LaTeX source (XeLaTeX, arXiv style), figures, tables, `main.pdf` |

## Reproduce

```bash
pip install -r requirements.txt
python run_all.py all        # tests, simulations (about 30 minutes on one core), figures, tables, paper
python run_all.py            # everything except the simulations
python scripts/stage1.py      # Stage 1 (needs the Trends files in data/raw/inbox/gtrends)
python scripts/stage2.py      # Stage 2 (needs docs/STAGE2_OPENED and the locked addendum)
python scripts/fig_results.py && python scripts/make_tables.py
```

## Collect the outcome data

```bash
pip install pytrends
python scripts/gtrends_download.py --draw 1   # about 350 requests; re-run until nothing is missing
python scripts/gtrends_download.py --draw 2   # at least 24 hours later
```

The remaining inputs (event dates, province covariates, foreign draw schedules) are listed in `DATA_CHECKLIST.md`, with prompts for a web-search agent in `docs/agent_prompts/`.

Outcome data are read only through `lotsub.data.load_trends`. That loader exposes dates before 2022 (Stage 1) until `docs/STAGE2_OPENED` is created after the Stage 1 addendum to the plan has been locked.

## Data sources and licences

- **Search data:** Google Trends (https://www.google.com/trends), downloaded November 2026; normalised indices as published by Google.

- **Draw dates:** taken from the file names of the public `vicha-w/thai-lotto-archive` repository. That repository has no licence, so only the dates are used and redistributed. They should be confirmed against GLO notices before publication.
- **Pandemic stringency:** OxCGRT (Hale et al. 2021), CC BY 4.0.
- **Sarabun font:** SIL Open Font License 1.1.
- **arXiv style:** `kourgeorge/arxiv-style`, MIT.
- **This repository:** code under MIT, paper under CC BY 4.0 (see `LICENSE`).

## AI-use statement

Research design, code, data collection and drafting were carried out with the assistance of Claude (Anthropic). The author is responsible for all content. References were compiled without database access and must be checked before submission (`docs/refs_verify.md`).

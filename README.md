<p align="center"><a href="paper/main.pdf"><img src="docs/assets/banner.png" alt="lottery-substitution-th: daily Google searches for underground-lottery terms in Thailand around the June 2022 Pao Tang launch" width="100%"></a></p>

<p align="center">
<a href="requirements.txt"><img src="https://img.shields.io/badge/python-3-f5a623?style=flat-square&labelColor=0b1020" alt="Python 3"></a>
<a href="https://thanatchon36.github.io/lottery-substitution-th/paper/"><img src="https://img.shields.io/badge/paper-read%20online-f5a623?style=flat-square&labelColor=0b1020" alt="Paper: read online"></a>
<a href="paper/main.pdf"><img src="https://img.shields.io/badge/paper-PDF-f5a623?style=flat-square&labelColor=0b1020" alt="Paper PDF"></a>
<a href="PAP.md"><img src="https://img.shields.io/badge/pre--registered-PAP-f5a623?style=flat-square&labelColor=0b1020" alt="Pre-analysis plan"></a>
<a href="docs/sources.md"><img src="https://img.shields.io/badge/data-Google%20Trends-b0560f?style=flat-square&labelColor=0b1020" alt="Data: Google Trends"></a>
<a href="#status"><img src="https://img.shields.io/badge/estimates-exploratory-b0560f?style=flat-square&labelColor=0b1020" alt="Estimates: exploratory"></a>
<a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT%20%2B%20CC%20BY%204.0-ffe8a3?style=flat-square&labelColor=0b1020" alt="License MIT + CC BY 4.0"></a>
<a href="https://doi.org/10.5281/zenodo.25012057"><img src="https://zenodo.org/badge/DOI/10.5281/zenodo.25012057.svg" alt="DOI 10.5281/zenodo.25012057"></a>
<a href="https://huggingface.co/datasets/thanatchon36/lottery-substitution-th"><img src="https://img.shields.io/badge/%F0%9F%A4%97%20dataset-lottery--substitution--th-f5a623?style=flat-square&labelColor=0b1020" alt="Hugging Face dataset"></a>
</p>

<p align="center">
📖 <b><a href="https://thanatchon36.github.io/lottery-substitution-th/paper/">Read the paper online</a></b> ·
📄 <b><a href="paper/main.pdf">Download the PDF</a></b> ·
📝 <b><a href="PAP.md">Pre-analysis plan</a></b> ·
🧪 <b><a href="docs/STAGE1_REPORT.md">Stage 1 report</a></b> ·
📊 <b><a href="outputs/results/">Results</a></b> ·
🗂️ <b><a href="DATA_CHECKLIST.md">Data checklist</a></b> ·
🤗 <b><a href="https://huggingface.co/datasets/thanatchon36/lottery-substitution-th">Dataset</a></b>
</p>

**Where does the demand go? Legal digital lottery and substitution toward underground and online gambling in Thailand.**
In June 2022 Thailand began selling government lottery tickets at their 80-baht face value in the Pao Tang app. The project asks whether this drew demand away from the underground lottery, which settles on the same official draw, or moved players toward foreign numbers games and online gambling. Demand is measured with Thai-language Google searches for six product groups. Effects are identified with four designs:

- **Design A** compares the shape of search within each draw cycle before and after the policy.
- **Design B** applies synthetic difference-in-differences to national weekly series.
- **Design C** uses differences in provinces' pre-2022 digital readiness, with a within-province comparison across gambling products.
- **Design D** treats the 61 days without an official draw in 2020 as a stock-out.

![exploratory results](docs/assets/fig_results.png)

> **Exploratory estimates notice.** The data obtained in round 1 support no confirmatory test: P1 is below the
> registered power threshold with one Google Trends download, and the provincial data needed for P2 and P3 could
> not be obtained. Every number in `outputs/results/` and the paper is exploratory.

## Research: *Where Does the Demand Go?*

The working paper by Thanatchon Chongmankhong (December 2026, version 2.0) is in [`paper/`](paper/): a PDF in [`paper/main.pdf`](paper/main.pdf) and its LaTeX source in [`paper/main.tex`](paper/main.tex) (XeLaTeX, arXiv style). The web reader at <https://thanatchon36.github.io/lottery-substitution-th/paper/> is built from the same source by `python3 scripts/build_web.py` into `docs/paper/`.

- Dataset on Hugging Face: [`thanatchon36/lottery-substitution-th`](https://huggingface.co/datasets/thanatchon36/lottery-substitution-th), with the daily and weekly search series, Stage 1 and Stage 2 outputs, Monte Carlo results and the round-1 raw files. There is no model card: every estimator is re-run from the data
- Tables: [`paper/tables/`](paper/tables/) · Figures: [`paper/figures/`](paper/figures/)
- Deviations from the plan: [`docs/deviations.md`](docs/deviations.md) · References to verify: [`docs/refs_verify.md`](docs/refs_verify.md)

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

## Install and quickstart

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

## Citation
See [`CITATION.cff`](CITATION.cff); each release is archived on Zenodo, DOI [10.5281/zenodo.25012057](https://doi.org/10.5281/zenodo.25012057) (all versions). License: code MIT, paper CC BY 4.0.

# Data checklist

Status of every input the pre-analysis plan uses. "auto" files are already in the
repository; "inbox" files are supplied by the author (unzip into `data/raw/inbox/`).

| id | input | used in | how | status |
|---|---|---|---|---|
| D1 | Google Trends, national, daily (one group per request) and weekly | A, B | `scripts/gtrends_download.py --part D1a/D1b`, two draws one day apart | **to download** |
| D2 | Google Trends, 77 provinces, monthly, U+F / G / C in one request | C | `--part D2a/D2b`, two draws | **to download** |
| D3 | Google Trends categories (gambling, lottery) for 8 neighbouring countries | B | `--part D3`; confirm category ids first | **to download** |
| D4 | GLO draw calendar 2015-2026 | A, D | file names of a public result archive | **auto** (`draw_dates.csv`); confirm irregular dates with GLO notices (prompt 2) |
| D5 | Digital-lottery quota by draw; sell-out dates | A (dose), B | GLO announcements | **agent** (prompt 2) |
| D6 | Draw schedules of the Lao, Hanoi and Malaysian games, schedule changes, 2020 closures | V2, D | official or long-running result sites | **agent** (prompt 4) |
| D7 | Policy, enforcement and product events (N3, crackdowns, Half-half phases) | B, E | official announcements | **agent** (prompt 2); entries in `config/events.csv` marked `verify` |
| D8 | Province digital readiness before 2022: smartphone and internet use (NSO ICT survey), Half-half users per capita, licensed lottery retailers | C | NSO, MoF, GLO | **agent** (prompt 3) |
| D9 | Province GPP, population, poverty | C | NESDC, NSO | **agent** (prompt 3) |
| D10 | Police gambling cases by province and month, lottery offences separately if available | V6, secondary | Royal Thai Police | **agent** (prompt 3) |
| D11 | Gambling surveys (Center for Gambling Studies) by region; GLO annual reports | V6 | published reports | **agent** (prompt 3) |
| D12 | OxCGRT stringency (Thailand) | B, D | GitHub OxCGRT/covid-policy-dataset | **auto** (`oxcgrt_tha_stringency.csv`) |

Before any outcome file is read, `PAP.md` must be locked (hash in `docs/PAP_LOCK.txt`).
Stage 1 reads only months before 2022-01; Stage 2 opens the rest.

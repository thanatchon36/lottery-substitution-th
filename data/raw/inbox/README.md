# Collected data (round 1, November 2026)

- `gtrends/` — Google Trends downloads (draw 1). File names are request ids; `gtrends/manifest_draw1.csv` maps each id to its terms, region, category and time frame. Data source: Google Trends (https://www.google.com/trends). Values are Google's normalised indices, not search counts.
- `gtrends_related/`, `keywords_candidates.csv` — related queries for 2015–2021 (keyword expansion candidates; none accepted yet).
- `facts/` — verified events, digital quota notes, novelty check. Sources in `docs/sources.md`.
- `province/` — NSO 2021 household ICT table (clean CSV) and `MISSING.md`. The original NSO PDF is not redistributed; see `docs/sources.md` for its URL.
- `foreign_draws.csv`, `draw_dates_check.csv` — draw schedules and calendar checks.

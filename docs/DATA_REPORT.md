# Data report (2026-11-16)

Status: INCOMPLETE. Google Trends draw 1 is partial, draw 2 has not run, D3 has not run. Province data is mostly missing. This report lists what exists and what does not.

## 1. Files collected (with source)
- `data/raw/inbox/facts/novelty.md`: PIER DP 218 identity (title differs on RePEc), other notes. Source: https://ideas.repec.org/p/pui/dpaper/218.html. Paper itself not opened.
- `data/raw/inbox/facts/events_verified.csv`: E05 (official GLO news page, not opened), E06, E10 (news only).
- `data/raw/inbox/facts/digital_quota.csv`: 16 Jun 2022 quota NOT accepted (5.17m vs 5.27m conflict; GLO notice not found).
- `data/raw/inbox/draw_dates_check.csv`: 8 one-off draw dates. 2023-07-31 and 2026-01-02 confirmed by news; 6 not found.
- `data/raw/inbox/keywords_candidates.csv` (267 rows) and `data/raw/inbox/gtrends_related/`: related queries 2015-2021, Thailand. Raw; no terms accepted.
- `data/raw/inbox/gtrends/`: 147 files, D1a and D1b complete, D2a partly (7 provinces failed), D2b and D3 not run. Manifest in `manifest_draw1.csv`.
- `data/raw/inbox/foreign_draws.csv`: Lao only (news, plus KPL). Hanoi and Malaysia not found.
- `data/raw/inbox/province/MISSING.md`: lists every province item and its status.
- `docs/refs_check.md`: 4 entries checked (baker2024, hollenbeck2024, callaway2024, mcfadden1978). The other ~45 not checked.
- `docs/sources.md`: URLs and access dates for all of the above.

## 2. What is missing and why
- Google Trends D2a: 7 provinces returned HTTP 400 from Google. The run was stopped after repeated failures. Needs a retry after a pause, or a manual check of the query form.
- Google Trends D2b, D3: not run. D3 category IDs (71, 364) are marked [verify] in the script and were not confirmed.
- Google Trends draw 2: not run. Must be at least 24 hours after draw 1 completes.
- Province data (NSO ICT, Half-half, licensed retailers, population/GPP/poverty, police monthly offences, gambling surveys at province or region level): not extracted or not found. See MISSING.md.
- Events: E03, E04, E07-E09, E16, E17 not verified in this session. E05 official source not opened.
- Foreign draws: Hanoi and Malaysia schedules not found. Lao schedule changes not dated.
- Refs: ~45 entries unchecked.
- Digital quota per draw 2022-2026: not collected.

## 3. Facts that differ from the paper or the prompt
- PIER DP 218 title: prompt says "Disrupting Illegal Markets: Evidence from a Lottery Intervention". RePEc lists "Eliminating the Black Market: Evidence from a Lottery Gambling Policy in Thailand".
- First digital sales: news and GLO say 2 Jun 2022 sales, first draw 16 Jun 2022. Consistent with config/events.csv.
- Quota 16 Jun 2022: sources conflict (5.17m vs 5.27m). Not accepted.
- 2 Jan 2026 draw: moved from 1 Jan for the New Year holiday; start moved to 16:00.
- Lao draw schedule: sources conflict (twice weekly 2016 vs three times weekly). Not resolved.
- 2019 CGS gambling prevalence: headline sources disagree (57% vs 59.6%).

## 4. Google Trends integrity statistics (draw 1)
- D1a: complete, no gaps reported.
- D1b: complete, no gaps reported. Last request: 201 rows.
- D2a: 7 of 77 failed (TH-10 to TH-16, HTTP 400). Remaining 70 not attempted.
- D2b: not run.
- D3: not run.
- Empty files: not checked in this session.
- Draw1 vs draw2 identical-hash share: not computed (draw 2 not run).

No Google Trends outcome values after 2021 were opened. Integrity checks only.

## 5. Problems encountered
- pytrends 4.9 failed with urllib3 2.x (`method_whitelist` error). Fixed by pinning `urllib3<2` in the venv only. Project requirements unchanged.
- The background D2a run stalled for about 34 minutes with no output because Python buffered stdout. Restarted with `-u`. Then HTTP 400 errors began.
- `scripts/gtrends_download.py` header says it is meant to run outside this environment. Network to trends.google.com works from here.
- `scripts/keyword_expansion.py` was added as a new file. No existing file in src/, config/ or PAP.md was edited.
- Search results for N3 and Lao schedules conflict; no value accepted.
- Some search results had unreliable dates or contradictory figures; flagged in sources.md.

## 6. Licence check
- No file was excluded. No licence terms were checked against redistribution rules. The Google Trends raw files may be subject to Google's terms of service; check before publishing the bundle.

## 7. Update (2026-11-17)
- Province: only the NSO 2021 household ICT table is available (households, not persons; 2019-2020 missing). Other province variables are missing (see province/MISSING.md). ISO codes unverified against ISO 3166-2:TH. Access date recorded as 2026-11-16 but actual check date was 2026-11-17.
- Refs: 29 entries checked via search excerpts, none needing correction; publisher pages not opened.
- Events and foreign draws: partial (see facts/events_verified.csv and foreign_draws.csv). E05 downgraded to news only. E03 and E17 conflict with config/events.csv.
- Google Trends: D1a and D1b complete; D2a blocked (HTTP 400) since the 7 failed provinces; retry on 17 Nov still returned 400 at TH-10; D2b, D3 and draw 2 not run.

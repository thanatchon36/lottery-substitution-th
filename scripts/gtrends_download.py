"""Download the Google Trends series this project needs (D1-D3).

Run this on your own machine or in Google Colab; the analysis environment used
to write the paper cannot reach Google Trends. The script is resumable: every
request is cached as one CSV under data/raw/inbox/gtrends/, and requests that
are already on disk are skipped. Re-run it until the summary shows no gaps.

    pip install pytrends pandas pyyaml
    python scripts/gtrends_download.py --part all --draw 1
    # next day (Google serves a fresh sample after about 24 hours):
    python scripts/gtrends_download.py --part all --draw 2

Then zip data/raw/inbox/gtrends and upload it.

Notes
-----
* A group is requested as a union query ("a + b + c"), which Google treats as
  the sum of searches for the terms.
* Design A needs each group ALONE in its own daily request (full resolution).
* Design C needs, for each province, U+F, G and C together in one monthly request
  so that the three share one normalisation.
* Category ids for the donor pool (Gambling, Lottery & Sweepstakes) must be
  checked in the Trends interface before use [verify].
"""
from __future__ import annotations

import argparse
import hashlib
import random
import sys
import time
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/raw/inbox/gtrends"
KW = yaml.safe_load(open(ROOT / "config/keywords.yaml"))["groups"]
PAR = yaml.safe_load(open(ROOT / "config/params.yaml"))

PROVINCES = ([f"TH-{i}" for i in range(10, 28)] + [f"TH-{i}" for i in range(30, 50)]
             + [f"TH-{i}" for i in range(50, 59)] + [f"TH-{i}" for i in range(60, 68)]
             + [f"TH-{i}" for i in range(70, 78)] + [f"TH-{i}" for i in range(80, 87)]
             + [f"TH-{i}" for i in range(90, 97)])
assert len(PROVINCES) == 77
DONOR_GEOS = ["MY", "VN", "PH", "ID", "KH", "LA", "SG", "MM"]
DONOR_CATS = {"gambling": 71, "lottery": 364}  # [verify] in the Trends interface


def union(group: str) -> str:
    return " + ".join(t["th"] for t in KW[group]["seeds"])


def windows(start, end, length, step):
    s, e_all = pd.Timestamp(start), pd.Timestamp(end)
    while True:
        e = min(s + pd.Timedelta(days=length - 1), e_all)
        yield s, e
        if e >= e_all:
            break
        s += pd.Timedelta(days=step)


def plan(draw: int) -> list[dict]:
    shift = pd.Timedelta(days=draw - 1)  # a one-day shift between draws defeats Google's cache
    st, en = pd.Timestamp(PAR["sample"]["start"]), pd.Timestamp(PAR["sample"]["end"])
    reqs = []
    # D1a: national daily, one group per request (Design A)
    for g in ("U", "F", "G", "L", "R", "P"):
        for s, e in windows(st - shift, en, PAR["trends"]["window_length_days"], PAR["trends"]["window_step_days"]):
            reqs.append({"part": "D1a", "kw": [union(g)], "label": [g], "geo": "TH", "cat": 0,
                         "tf": f"{s:%Y-%m-%d} {e:%Y-%m-%d}"})
    # D1b: national weekly, groups with the placebo anchor (Design B), 5-year windows overlapping 1 year
    for s, e in windows(st - shift, en, 5 * 365, 4 * 365):
        reqs.append({"part": "D1b", "kw": [union(g) for g in ("U", "F", "G", "L")] + [KW["P"]["seeds"][0]["th"]],
                     "label": ["U", "F", "G", "L", "P"], "geo": "TH", "cat": 0, "tf": f"{s:%Y-%m-%d} {e:%Y-%m-%d}"})
    # D2: province monthly, full range (Design C)
    tf_full = f"{st - shift:%Y-%m-%d} {en:%Y-%m-%d}"
    uf = union("U") + " + " + union("F")
    for p in PROVINCES:
        reqs.append({"part": "D2a", "kw": [uf, union("G"), union("C")], "label": ["UF", "G", "C"],
                     "geo": p, "cat": 0, "tf": tf_full})
        reqs.append({"part": "D2b", "kw": [union("L"), uf, union("R")], "label": ["L", "UF", "R"],
                     "geo": p, "cat": 0, "tf": tf_full})
    # D3: donor categories, weekly in 5-year windows (Design B)
    for geo in DONOR_GEOS:
        for name, cat in DONOR_CATS.items():
            for s, e in windows(st - shift, en, 5 * 365, 4 * 365):
                reqs.append({"part": "D3", "kw": [""], "label": [f"{geo}_{name}"], "geo": geo, "cat": cat,
                             "tf": f"{s:%Y-%m-%d} {e:%Y-%m-%d}"})
    for r in reqs:
        r["draw"] = draw
        key = f"{r['part']}|{'|'.join(r['kw'])}|{r['geo']}|{r['cat']}|{r['tf']}|{draw}"
        r["id"] = hashlib.sha1(key.encode()).hexdigest()[:16]
    return reqs


def fetch(r, pytrends):
    pytrends.build_payload(r["kw"], cat=r["cat"], timeframe=r["tf"], geo=r["geo"])
    df = pytrends.interest_over_time()
    if df.empty:
        return pd.DataFrame()
    df = df.drop(columns=[c for c in df.columns if c == "isPartial"])
    df.columns = r["label"][: len(df.columns)]
    return df


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--part", default="all", choices=["all", "D1a", "D1b", "D2a", "D2b", "D3"])
    ap.add_argument("--draw", type=int, default=1)
    ap.add_argument("--sleep", type=float, default=8.0)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    reqs = [r for r in plan(a.draw) if a.part == "all" or r["part"] == a.part]
    OUT.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(reqs).assign(kw=lambda d: d.kw.map(" | ".join), label=lambda d: d.label.map(",".join)) \
        .to_csv(OUT / f"manifest_draw{a.draw}.csv", index=False)
    todo = [r for r in reqs if not (OUT / f"{r['id']}.csv").exists()]
    print(f"{len(reqs)} requests, {len(todo)} still to fetch")
    if a.dry_run or not todo:
        return
    from pytrends.request import TrendReq
    pt = TrendReq(hl="th-TH", tz=-420, retries=3, backoff_factor=1.0)
    fails = 0
    for i, r in enumerate(todo):
        try:
            df = fetch(r, pt)
            df.to_csv(OUT / f"{r['id']}.csv")
            fails = 0
            print(f"[{i+1}/{len(todo)}] {r['part']} {r['geo']} {r['tf']} ok ({len(df)} rows)")
        except Exception as e:  # rate limits are routine: back off and continue
            fails += 1
            print(f"[{i+1}/{len(todo)}] {r['part']} {r['geo']} failed: {e}")
            time.sleep(min(600, 60 * fails))
        time.sleep(a.sleep + random.uniform(0, 4))
    left = [r for r in reqs if not (OUT / f"{r['id']}.csv").exists()]
    print(f"done; {len(left)} requests still missing - re-run to continue")
    sys.exit(0 if not left else 1)


if __name__ == "__main__":
    main()

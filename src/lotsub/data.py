"""Staged access to outcome data.

Stage 1 exposes only dates before 2022-01-01. Stage 2 requires that PAP.md
matches the hash recorded in docs/PAP_LOCK.txt and that docs/STAGE2_OPENED
exists (created by hand, with a date, once the Stage 1 addendum is locked).
"""
from __future__ import annotations

import hashlib
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
STAGE1_END = pd.Timestamp("2021-12-31")


class StageError(RuntimeError):
    pass


def pap_locked() -> bool:
    lock = ROOT / "docs/PAP_LOCK.txt"
    if not lock.exists():
        return False
    recorded = lock.read_text().split("sha256:")[-1].strip().split()[0]
    return hashlib.sha256((ROOT / "PAP.md").read_bytes()).hexdigest() == recorded


def addendum_locked() -> bool:
    lock = ROOT / "docs/PAP_ADDENDUM_LOCK.txt"
    if not lock.exists():
        return False
    recorded = lock.read_text().split("sha256:")[-1].strip().split()[0]
    return hashlib.sha256((ROOT / "PAP_addendum_stage1.md").read_bytes()).hexdigest() == recorded


def stage() -> int:
    if not pap_locked():
        raise StageError("PAP.md is not locked or has changed since locking")
    if (ROOT / "docs/STAGE2_OPENED").exists():
        if not addendum_locked():
            raise StageError("Stage 2 requires the Stage 1 addendum to be locked and unchanged")
        return 2
    return 1


def load_trends(manifest: str = "manifest_draw1.csv") -> pd.DataFrame:
    """Long frame: request id, part, geo, label, date, value - truncated in Stage 1."""
    st = stage()
    d = ROOT / "data/raw/inbox/gtrends"
    man = pd.read_csv(d / manifest)
    frames = []
    for _, r in man.iterrows():
        f = d / f"{r['id']}.csv"
        if not f.exists():
            continue
        x = pd.read_csv(f)
        if "date" not in x.columns or x.empty:  # Google returned no data for this request
            continue
        x["date"] = pd.to_datetime(x["date"])
        x = x.melt(id_vars="date", var_name="label", value_name="value")
        x["request"], x["part"], x["geo"], x["draw"] = r["id"], r["part"], r["geo"], r["draw"]
        frames.append(x)
    out = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    if st == 1 and len(out):
        out = out[out["date"] <= STAGE1_END]
    return out

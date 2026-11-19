"""Government Lottery Office draw calendar and draw-cycle bookkeeping.

A *draw cycle* is the run of days attached to one draw. Day ``d`` belongs to the
cycle of draw ``D_i`` when ``D_{i-1} + post < d <= D_i + post`` with ``post = 2``
by default, and its event time is ``k = d - D_i``.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

REGULAR_DAYS = (1, 16)


def load_draw_dates(path) -> pd.DatetimeIndex:
    s = pd.read_csv(path)["draw_date"]
    return pd.DatetimeIndex(pd.to_datetime(s)).sort_values().unique()


def describe_calendar(dates: pd.DatetimeIndex, start=None, end=None) -> pd.DataFrame:
    d = pd.Series(dates)
    if start is not None:
        d = d[d >= pd.Timestamp(start)]
    if end is not None:
        d = d[d <= pd.Timestamp(end)]
    df = pd.DataFrame({"draw_date": d.values})
    df["gap_days"] = df["draw_date"].diff().dt.days
    df["irregular_day"] = ~df["draw_date"].dt.day.isin(REGULAR_DAYS)
    df["dow"] = df["draw_date"].dt.day_name()
    return df.reset_index(drop=True)


def cycle_frame(dates: pd.DatetimeIndex, start, end, post: int = 2, max_gap: int = 20) -> pd.DataFrame:
    """Daily frame with cycle id and event time.

    Cycles whose gap to the previous draw exceeds ``max_gap`` days (the 2020
    suspension) are flagged ``long_gap`` and excluded from Design A.
    """
    start, end = pd.Timestamp(start), pd.Timestamp(end)
    dates = pd.DatetimeIndex(dates)
    days = pd.date_range(start, end, freq="D")
    # index of the first draw date >= d - post  ->  the draw this day is attached to
    idx = np.searchsorted(dates.values, (days - pd.Timedelta(days=post)).values, side="left")
    ok = idx < len(dates)
    df = pd.DataFrame({"date": days[ok]})
    di = idx[ok]
    df["draw_date"] = dates.values[di]
    df["k"] = (df["date"] - df["draw_date"]).dt.days.astype(int)
    prev = np.where(di > 0, dates.values[np.maximum(di - 1, 0)], np.datetime64("NaT", "ns"))
    df["gap_days"] = (df["draw_date"] - pd.to_datetime(prev)).dt.days
    df["long_gap"] = df["gap_days"] > max_gap
    df["cycle"] = pd.factorize(df["draw_date"])[0]
    df["irregular_draw"] = ~df["draw_date"].dt.day.isin(REGULAR_DAYS)
    df["dow"] = df["date"].dt.dayofweek
    df["dom"] = df["date"].dt.day
    # drop partial cycles at both ends of the sample
    natural_start = pd.to_datetime(prev) + pd.Timedelta(days=post + 1)
    cyc_start = df.groupby("cycle")["date"].transform("min")
    partial_first = cyc_start > pd.Series(natural_start, index=df.index)
    partial_last = (df["draw_date"] + pd.Timedelta(days=post)) > end
    df = df[~(partial_first | partial_last)].copy()
    df["cycle"] = pd.factorize(df["draw_date"])[0]
    return df.reset_index(drop=True)


def windows(start, end, length: int = 240, step: int = 180) -> list[tuple[pd.Timestamp, pd.Timestamp]]:
    """Overlapping request windows for daily Google Trends data (length <= 269 days)."""
    start, end = pd.Timestamp(start), pd.Timestamp(end)
    out, s = [], start
    while True:
        e = min(s + pd.Timedelta(days=length - 1), end)
        out.append((s, e))
        if e >= end:
            break
        s = s + pd.Timedelta(days=step)
    return out


def assign_cycles_to_windows(cyc: pd.DataFrame, wins) -> pd.Series:
    """Map each cycle to the window that contains all its days with the most room at both edges.

    With an overlap of ``length - step`` days, every cycle shorter than the overlap
    lies wholly inside at least one window, so each window's normalisation constant
    is absorbed by the cycle fixed effect and no chaining is needed.
    """
    span = cyc.groupby("cycle")["date"].agg(["min", "max"])
    w0 = np.array([w[0].value for w in wins])
    w1 = np.array([w[1].value for w in wins])
    best = {}
    for c, (lo, hi) in span.iterrows():
        inside = (w0 <= lo.value) & (w1 >= hi.value)
        if not inside.any():
            best[c] = -1
            continue
        room = np.minimum(lo.value - w0, w1 - hi.value).astype(float)
        room[~inside] = -np.inf
        best[c] = int(np.argmax(room))
    return cyc["cycle"].map(best)

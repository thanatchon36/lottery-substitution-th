"""Dark README banner in the thainowcast style: real search data on the left, title on the right."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/assets/banner.png"
BG, ORANGE, FG, MUTED = "#04060d", "#f5a623", "#e8e6df", "#8f9bb3"

d = pd.read_csv(ROOT / "outputs/results/daily_U.csv", parse_dates=["date"])
d = d[(d.date >= "2021-07-01") & (d.date < "2023-07-01")]

fig = plt.figure(figsize=(16.8, 6.24), dpi=100, facecolor=BG)
ax = fig.add_axes([0.03, 0.14, 0.40, 0.72], facecolor=BG)
for lw, a in ((7, 0.06), (4, 0.12), (2, 0.25)):  # glow
    ax.plot(d.date, d.y, color=ORANGE, lw=lw, alpha=a, solid_capstyle="round")
ax.fill_between(d.date, 0, d.y, color=ORANGE, alpha=0.18, lw=0)
ax.plot(d.date, d.y, color="#ffd27a", lw=0.8)
cut = pd.Timestamp("2022-06-01")
ax.axvline(cut, color=MUTED, lw=0.8, ls=(0, (3, 3)))
ax.text(cut, 1.02, "  Pao Tang, June 2022", transform=ax.get_xaxis_transform(), color=MUTED, fontsize=11, va="bottom")
ax.set_axis_off()

fig.text(0.47, 0.60, "lottery-substitution-th", color=ORANGE, fontsize=42, fontweight="bold", family="DejaVu Sans")
fig.text(0.473, 0.38, "Where does the demand go? Legal digital lottery\nand substitution toward underground and online gambling",
         color=FG, fontsize=17, linespacing=1.6, family="DejaVu Sans")
fig.text(0.473, 0.24, "Google Trends · draw calendar · synthetic DiD · 2020 no-draw stock-out",
         color=MUTED, fontsize=13, family="DejaVu Sans")
fig.text(0.985, 0.04, "Daily Google searches for underground-lottery terms in Thailand, July 2021 – June 2023 · Google Trends (normalised index)",
         color=MUTED, fontsize=9, ha="right", family="DejaVu Sans")
fig.savefig(OUT, facecolor=BG)
print("banner:", OUT)

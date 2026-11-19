"""Dark-theme README banner from the Stage 2 results figure (paper figure unchanged)."""
import sys
from pathlib import Path

import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fig_results as fr  # noqa: E402

BG, FG = "#0b1020", "#e8e6df"
OUT = fr.ROOT / "docs/assets/fig_results.png"


def save(fig, _path):
    fig.savefig(OUT, dpi=200, facecolor=BG, bbox_inches="tight", pad_inches=0.15)
    plt.close(fig)


if __name__ == "__main__":
    fr.set_style()
    plt.rcParams.update({
        "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG,
        "text.color": FG, "axes.labelcolor": FG, "axes.edgecolor": FG, "axes.titlecolor": FG,
        "xtick.color": FG, "ytick.color": FG, "legend.facecolor": BG, "legend.edgecolor": BG,
        "legend.labelcolor": FG,
    })
    fr.PALETTE = {**fr.PALETTE, "grey": "#8a8f9c", "lightgrey": "#3a4152"}
    fr.GROUP_COLOURS = {**fr.GROUP_COLOURS, "P": "#b8bcc6"}
    fr.save = save
    fr.fig_results()
    print("banner:", OUT)

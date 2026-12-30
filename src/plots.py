"""Style commun des figures."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from common import FIGURES

INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
COLORS = {"positive": "#257de0", "negative": "#f47230", "ambiguous": "#00b894", "neutral": "#f2a600"}
BLUE = COLORS["positive"]
plt.rcParams.update({
    "font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 10, "text.color": INK,
    "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": INK,
    "axes.edgecolor": GRID, "axes.titlesize": 12, "axes.titleweight": "bold",
    "axes.titlelocation": "left", "figure.facecolor": "white",
})


def hbar(ax, labels, values, color, title, xlabel, fmt="{:,.0f}"):
    y = range(len(labels))
    bars = ax.barh(y, values, color=color, height=0.7)
    ax.set_yticks(y, labels)
    ax.invert_yaxis()
    ax.bar_label(bars, labels=[fmt.format(v).replace(",", " ") for v in values],
                 padding=3, fontsize=8, color=MUTED)
    ax.set_title(title)
    ax.set_xlabel(xlabel)
    ax.margins(x=0.15)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(length=0)
    ax.xaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def save(fig, name):
    FIGURES.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGURES / name, dpi=150, bbox_inches="tight")
    plt.close(fig)

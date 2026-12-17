"""One look for all charts of the project."""

import json

import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

BLUE, ORANGE = "#257de0", "#f47230"
INK, INK_SOFT, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
BLUES = LinearSegmentedColormap.from_list(
    "blues", ["#cce3fd", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"]
)


def use_style() -> None:
    plt.rcParams.update(
        {
            "font.family": ["Segoe UI", "DejaVu Sans"],
            "text.color": INK,
            "axes.titlesize": 13,
            "axes.titleweight": "bold",
            "axes.titlelocation": "left",
            "axes.labelcolor": INK_SOFT,
            "axes.edgecolor": AXIS,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.spines.left": False,
            "axes.grid": True,
            "axes.grid.axis": "y",
            "axes.axisbelow": True,
            "grid.color": GRID,
            "grid.linewidth": 0.8,
            "xtick.color": INK_SOFT,
            "ytick.color": INK_SOFT,
            "ytick.left": False,
            "lines.linewidth": 2,
            "legend.frameon": False,
            "savefig.dpi": 150,
            "savefig.bbox": "tight",
        }
    )


def draw_attacking_half(ax, color=INK_SOFT) -> None:
    """Penalty area, six-yard box, goal and spot. Goal at the top."""
    boxes = [(18, 102, 44), (30, 114, 20)]  # left edge, bottom edge, width
    for left, bottom, width in boxes:
        ax.plot(
            [left, left, left + width, left + width],
            [120, bottom, bottom, 120],
            color=color,
            lw=1.2,
        )
    ax.plot([0, 80], [120, 120], color=color, lw=1.2)
    ax.plot([36, 44], [120.5, 120.5], color=INK, lw=4, solid_capstyle="butt")
    ax.plot(40, 108, "o", color=color, ms=3)
    ax.set_aspect("equal")
    ax.axis("off")


def draw_shot(ax, shot) -> None:
    """One shot from above: cone to the goal, defenders, keeper, teammates."""
    draw_attacking_half(ax, color=AXIS)
    ax.fill([shot["y"], 36, 44], [shot["x"], 120, 120], color=BLUE, alpha=0.12, lw=0)
    groups = {"Teammate": [], "Defender": [], "Keeper": []}
    for p in json.loads(shot["freeze_frame"]):
        if p["teammate"]:
            groups["Teammate"].append(p["location"])
        elif p["position"]["name"] == "Goalkeeper":
            groups["Keeper"].append(p["location"])
        else:
            groups["Defender"].append(p["location"])
    looks = {"Teammate": (BLUE, "o"), "Defender": (ORANGE, "o"), "Keeper": (ORANGE, "s")}
    for name, places in groups.items():
        color, marker = looks[name]
        if places:
            xs, ys = zip(*places)
            ax.scatter(ys, xs, s=70, c=color, marker=marker, ec="white", lw=1.5, label=name, zorder=3)  # fmt: skip
    ax.scatter(shot["y"], shot["x"], s=170, c=INK, marker="*", ec="white", lw=1, label="Shot", zorder=4)  # fmt: skip

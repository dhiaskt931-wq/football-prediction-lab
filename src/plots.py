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


DRAW_GREY = "#a3a3a3"


def forecast_cards(table, path) -> None:
    """One card per match: expected goals, home/draw/away bar, scores, why."""
    import textwrap

    use_style()
    n = len(table)
    cols = 3
    rows = -(-n // cols)
    fig, axes = plt.subplots(rows, cols, figsize=(16.5, 4.1 * rows))
    first = table.iloc[0]
    fig.suptitle(f"Bundesliga matchday {first['matchday']}: forecasts (data until {first['data_until']}). "
                 "Forecasts, not betting advice.", x=0.01, ha="left", fontsize=15, fontweight="bold")  # fmt: skip
    for ax, (_, r) in zip(axes.flat, table.iterrows()):
        ax.set_axis_off()
        ax.set(xlim=(0, 1), ylim=(0, 1))
        ax.text(0, 0.97, f"{r.home_team} - {r.away_team}", fontsize=13.5, fontweight="bold", va="top")
        ax.text(0, 0.86, f"Expected goals  {r.home_xg:.1f} - {r.away_xg:.1f}", fontsize=11.5, va="top", color=INK)
        left = 0.0
        for p, color in [(r.p_home, BLUE), (r.p_draw, DRAW_GREY), (r.p_away, ORANGE)]:
            ax.barh(0.72, p - 0.006, left=left + 0.003, height=0.07, color=color)
            left += p
        # labels in one line under the bar, in the bar's order (blue, grey, orange)
        ax.text(0, 0.64, f"Home win {r.p_home:.0%}   \u00b7   Draw {r.p_draw:.0%}   \u00b7   Away win {r.p_away:.0%}",
                fontsize=10.5, va="top", color=INK)  # fmt: skip
        scores = "   ".join(f"{s} ({p:.0%})" for s, p in r.likely_scores)
        ax.text(0, 0.535, f"Most likely scores:  {scores}", fontsize=10, va="top", color=INK)
        ax.text(0, 0.455, f"Over 2.5 goals {r.p_over_2_5:.0%}   Both teams score {r.p_btts:.0%}",
                fontsize=10, va="top", color=INK)  # fmt: skip
        why = "\n".join(textwrap.fill("- " + w, 66, subsequent_indent="  ") for w in r.why)
        ax.text(0, 0.355, why, fontsize=9, va="top", color=INK_SOFT, linespacing=1.35)
    for ax in list(axes.flat)[n:]:
        ax.set_axis_off()
    fig.subplots_adjust(left=0.01, right=0.99, bottom=0.01, hspace=0.12, wspace=0.06, top=0.92)
    fig.savefig(path)
    plt.close(fig)


def accuracy_chart(days, bias, path, title="", fd_bias=None) -> None:
    """Left: model minus bookmakers per matchday (1X2 log loss) and the running total.
    Right: predicted vs real goals per match, per matchday."""
    use_style()
    fig, (left, right) = plt.subplots(1, 2, figsize=(14, 4.6))
    x = days.index.to_numpy()
    gap = days["gap_1x2"].to_numpy()
    left.bar(x, gap, color=[ORANGE if v > 0 else BLUE for v in gap], width=0.7)
    running = (days["gap_1x2"] * days["matches"]).cumsum() / days["matches"].cumsum()
    left.plot(x, running, color=INK, lw=2, marker="o", ms=4, label="Season so far")
    left.axhline(0, color=AXIS, lw=1)
    left.set(title="Home/draw/away: my log loss minus the bookmakers'", xlabel="Matchday",
             ylabel="above 0 = bookmakers better")  # fmt: skip
    left.legend(loc="upper right")
    right.plot(x, days["predicted_goals"], color=BLUE, marker="o", ms=5, label="Predicted")
    right.plot(x, days["real_goals"], color=ORANGE, marker="o", ms=5, label="Real")
    extra = f", football-data part x{fd_bias['ratio']:.2f}" if fd_bias else ""
    right.set(title=f"Goals per match (predicted / real: all x{bias['ratio']:.2f}{extra})", xlabel="Matchday",
              ylabel="Goals per match")  # fmt: skip
    right.legend(loc="upper right")
    for ax in (left, right):
        ax.set_xticks(x)
    fig.suptitle(f"Accuracy tracker {title}", x=0.01, ha="left", fontweight="bold")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)

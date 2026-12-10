"""Rebuild Figure 3B from the saved obstacle-by-maze mean ranks."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RANKS = ROOT / "navigation/output/hover_order_prototype/mean_ranks.csv"
FIGURES = ROOT / "figures/review"


def plot_hover_order(ranks, destination=FIGURES):
    with plt.style.context(ROOT / "plotStyle.mplstyle"):
        fig, axes = plt.subplots(1, 2, figsize=(10, 4.5), sharex=True, sharey=True)
        for ax, experiment, label in zip(axes, ["exp4a", "exp4b"], ["1B", "1C"]):
            points = ranks.loc[(ranks.experiment == experiment) & ranks.included]
            x = points.model_norm.to_numpy()
            y = points.human_norm.to_numpy()
            assert np.isfinite(x).all() and np.isfinite(y).all()
            correlation = np.corrcoef(x, y)[0, 1]
            slope, intercept = np.polyfit(x, y, deg=1)
            endpoints = np.array([x.min(), x.max()])

            ax.plot([0, 1], [0, 1], "--", color="tab:blue", lw=1.5, zorder=1)
            ax.plot(endpoints, intercept + slope * endpoints, "--", color="gray", lw=1.5, zorder=1)
            ax.scatter(x, y, s=40, color="tab:gray", edgecolors="black", alpha=.7, zorder=2)
            ax.set_title(f"Hover order (Exp {label})")
            ax.legend([], [], title=f"$r$={correlation:.2f}", loc="lower right", frameon=False,
                      title_fontproperties={"size": 18, "weight": "bold"})
            ax.set_xlim(-.03, 1.03)
            ax.set_ylim(-.03, 1.03)
            ax.set_aspect("equal", adjustable="box")
            ax.set_xlabel("JIT mean normalized rank", fontsize=14)
            ax.set_ylabel("Human mean normalized rank", fontsize=14)
            print(f"Exp {label}: n={len(x)}, r={correlation:.6f}, y={intercept:.6f} + {slope:.6f}x")

        fig.tight_layout(w_pad=2)
        destination.mkdir(parents=True, exist_ok=True)
        fig.savefig(destination / "hover_order_prototype.png", dpi=180, bbox_inches="tight")
        fig.savefig(destination / "hover_order_prototype.pdf", bbox_inches="tight")
        plt.close(fig)


if __name__ == "__main__":
    plot_hover_order(pd.read_csv(RANKS))

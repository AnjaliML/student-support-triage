"""Render the portfolio figure from aggregate files only."""
import json
import shutil
from pathlib import Path

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

root = Path(__file__).resolve().parent
report = json.loads((root / "results/summary.json").read_text())
modules = pd.DataFrame(report["modules"])
capacity = pd.read_csv(root / "results/capacity.csv")
budget = capacity[capacity.pct == 10].set_index("method")
ink, teal, amber, grey = "#142c3a", "#006962", "#ae4b16", "#d6e1e2"
tex = bool(shutil.which("latex") and shutil.which("dvipng"))
mpl.rcdefaults()
mpl.rcParams.update({
    "font.family": "serif", "font.serif": ["Computer Modern Roman" if tex else "DejaVu Serif"],
    "text.usetex": tex, "font.size": 12, "text.color": ink, "axes.labelcolor": ink,
    "xtick.color": ink, "ytick.color": ink, "axes.spines.top": False, "axes.spines.right": False,
    "axes.spines.left": False, "axes.spines.bottom": False, "pdf.fonttype": 42,
})
fig, (left, right) = plt.subplots(1, 2, figsize=(10, 4.15))
fig.subplots_adjust(left=.07, right=.97, bottom=.19, top=.78, wspace=.35)
for ax in (left, right):
    ax.set_axisbelow(True)
    ax.grid(True, axis="x", color=grey, linewidth=.7)
    ax.tick_params(length=0, pad=6)
    ax.set_ylim(-.55, 6.55)
    ax.invert_yaxis()

left.set_title("Where would the places go?", loc="left", pad=34, fontsize=16)
y = np.arange(len(modules))
left.hlines(y, modules.picked, modules.proportional, color="#8da4a8", lw=2)
left.scatter(modules.picked, y, color=teal, s=59, zorder=3)
left.scatter(modules.proportional, y, color=amber, marker="D", s=46, zorder=3)
left.set_yticks(y, modules.module)
left.set_xticks([0, 75, 150, 225, 300])
left.set_xlim(-8, 305)
left.set_xlabel("Places per module (logistic regression)", labelpad=10)
right.set_title("Who would be reached?", loc="left", pad=34, fontsize=16)
for i, (name, label) in enumerate([("recency", "Recency rule"), ("logistic", "Logistic regression"),
                                   ("boosting", "Boosted trees")]):
    right.text(0, 2.5*i-.28, label, va="center")
    for j, (key, colour) in enumerate([("hits", teal), ("proportional_hits", amber)]):
        value = int(budget.loc[name, key])
        h = 2.5*i + .46 + .60*j
        right.barh(h, value, height=.48, color=colour)
        right.text(value+1.3, h, str(value), va="center", color=colour)
right.set_yticks([])
right.set_xlim(0, 80)
right.set_xticks([0, 20, 40, 60, 80])
right.set_xlabel(f"Later withdrawals on the list (of {report['test']['events']})", labelpad=10)
for ax in (left, right):
    for x, label, colour, marker in [(0, "One list", teal, "o"), (.39, "By module size", amber, "D")]:
        ax.plot(x+.018, 1.082, marker=marker, color=colour, ms=7, transform=ax.transAxes, clip_on=False)
        ax.text(x+.06, 1.082, label, transform=ax.transAxes, va="center", color=colour)
fig.savefig(root / "docs/allocation.png", dpi=195, bbox_inches="tight", pad_inches=.16)

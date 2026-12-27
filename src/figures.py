"""Draws all figures. Result figures read results/runs.csv."""
import os
import pandas as pd, matplotlib; matplotlib.use("Agg")
os.makedirs("../figures", exist_ok=True)
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "Liberation Serif"], "font.size": 8,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": "#e4e4e4", "axes.axisbelow": True, "legend.frameon": False})
COLOR = {"Default": "#6b6b6b", "Hold-all": "#d08a1d", "Oldest-first": "#8a5fb0", "BAM": "#1f6fb2"}
MARK = {"Default": "o", "Hold-all": "s", "Oldest-first": "^", "BAM": "D"}
LINE = {"Default": ":", "Hold-all": "--", "Oldest-first": "-.", "BAM": "-"}
d = pd.read_csv("../results/runs.csv")
d["thousand"] = d.per_second / 1000
d["ratio"] = d.buckets / (d.meters * 24 * 60 / d.bucket_minutes)      # 1.0 is ideal
main = d[d.experiment == "main"]

def lines(data, x, label, name, ticks=None):
    fig, axes = plt.subplots(1, 2, figsize=(3.4, 1.95))
    for ax, y, title in zip(axes, ("thousand", "ratio"), ("Readings inserted\n(thousand/s)", "Buckets (1 = ideal)")):
        for m in COLOR:
            g = data[data.method == m].groupby(x)[y]
            ax.errorbar(g.mean().index, g.mean(), yerr=g.std(), color=COLOR[m], marker=MARK[m], ls=LINE[m], ms=3.5, lw=1.2, capsize=2, label=m)
        ax.set_xlabel(label); ax.set_ylabel(title); ax.set_ylim(0)
        if ticks: ax.set_xticks(ticks)
    fig.legend(*axes[0].get_legend_handles_labels(), ncol=4, loc="upper center", fontsize=6.8, columnspacing=.8, handlelength=2)
    fig.tight_layout(pad=.4, rect=(0, 0, 1, .92)); fig.savefig(f"../figures/{name}.png", dpi=300); plt.close(fig)

fig, axes = plt.subplots(1, 3, figsize=(3.4, 1.85)); ideal = d[d.experiment == "no-late"]
for ax, y, title, k in zip(axes, ("per_second", "buckets", "scan_ms"), ("Readings inserted\n(thousand/s)", "Buckets\n(thousand)", "Full scan\n(ms)"), (1000, 1000, 1)):
    g = main.groupby("method")[y]
    ax.bar(range(4), g.mean().reindex(COLOR) / k, yerr=g.std().reindex(COLOR) / k, color=list(COLOR.values()), width=.68, capsize=2)
    ax.axhline(ideal[y].mean() / k, color="k", lw=.8, ls="--"); ax.set_title(title, fontsize=8); ax.grid(axis="x", visible=False)
    ax.set_xticks(range(4)); ax.set_xticklabels(list(COLOR), rotation=55, ha="right", fontsize=7)
fig.tight_layout(pad=.4); fig.savefig("../figures/main.png", dpi=300); plt.close(fig)
lines(pd.concat([d[d.experiment == "size"], main]).assign(size=lambda t: t.readings / 1e6), "size", "Readings (million)", "size")
lines(pd.concat([d[d.experiment == "late"], main]).assign(pc=lambda t: t.late * 100), "pc", "Late readings (%)", "late", [5, 10, 20, 40])

def canvas(h):
    fig = plt.figure(figsize=(3.4, h)); ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 3.4); ax.set_ylim(0, h); ax.axis("off"); return fig, ax
def box(ax, x, y, w, h, text, color="#f2f5f9", size=7.5):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0,rounding_size=.07", fc=color, ec="#4a5a6a", lw=.8)); ax.text(x, y, text, ha="center", va="center", fontsize=size)
def arrow(ax, a, b): ax.annotate("", b, a, arrowprops=dict(arrowstyle="-|>", lw=.8, color="#333", shrinkA=0, shrinkB=0))

fig, ax = canvas(3.45); steps = ["Set objectives and measurements", "Review 20 papers and find the gap", "Generate readings in arrival order", "Insert with each of the four methods", "Check that no reading is lost", "Measure speed, latency, buckets,\nCPU time and scan time", "Compare averages across repeated runs"]
ys = [3.22 - i * .495 for i in range(7)]
for i, (y, t) in enumerate(zip(ys, steps)):
    box(ax, 1.7, y, 2.25, .34, f"{t}", "#dcebf8" if i in (3, 4, 5) else "#f2f5f9")
    if i: arrow(ax, (1.7, ys[i - 1] - .17), (1.7, y + .17))
fig.savefig("../figures/process.png", dpi=300); plt.close(fig)

fig, ax = canvas(2.5)
box(ax, 1.7, 2.3, 2.1, .28, "Readings in arrival order"); box(ax, 1.7, 1.76, 2.3, .36, "Does the reading belong to an older\nbucket than the meter's newest one?", "#dcebf8")
box(ax, .75, 1.0, 1.3, .36, "No: insert now", "#e6f2e6"); box(ax, 2.6, 1.0, 1.4, .36, "Yes: hold in memory\nfor up to 60 min", "#fbeedb")
box(ax, .75, .25, 1.3, .4, "MongoDB time-series\ncollection", "#e6f2e6"); box(ax, 2.6, .25, 1.4, .4, "Insert one hour at a time,\nnewest hour first", "#dcebf8", 7.2)
arrow(ax, (1.7, 2.16), (1.7, 1.94)); arrow(ax, (1.2, 1.58), (.75, 1.18)); arrow(ax, (2.2, 1.58), (2.6, 1.18)); arrow(ax, (.75, .82), (.75, .45)); arrow(ax, (2.6, .82), (2.6, .45)); arrow(ax, (1.9, .25), (1.4, .25))
fig.savefig("../figures/bam.png", dpi=300)

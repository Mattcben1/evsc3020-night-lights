"""Draw the LED timing check: yearly core vs suburb brightness per city, indexed to 2012.

Usage: python make_led_chart.py   (after process_blackmarble.py)
Writes outputs/LED_timing_check.png. Conversion windows are typed in below; edit them if
the group finds better dates (Charleston is still unknown).
"""
import pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import sys, config
src = config.OUT_DIR / "ring_summary.csv"
if not src.exists():
    sys.exit("Run process_blackmarble.py first: outputs/ring_summary.csv is missing.")
d = pd.read_csv(src)
p = d.pivot_table(index=["City", "Ring"], columns="Year", values="MeanRadiance")
idx = p.div(p[2012], axis=0) * 100
years = list(p.columns)

INK, INK2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
CORE, SUB = "#257de0", "#f47230"
BAND = "#efefef"
cities = [("BOS", "Boston", (2012, 2014), "LED retrofits, most done by Sep 2014"),
          ("RAL", "Raleigh", (2015, 2016), "LED conversion, Sep 2015 to 2016"),
          ("RIC", "Richmond", (2020, 2021), "LED conversion starts 2020"),
          ("CHS", "Charleston", None, "LED conversion date not found")]

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10})
fig, axes = plt.subplots(2, 2, figsize=(10, 6.6), sharex=True, sharey=True)
for ax, (code, name, win, note) in zip(axes.flat, cities):
    if win:
        ax.axvspan(win[0] - 0.5, win[1] + 0.5, color=BAND, zorder=0, lw=0)
    ax.text(0.02, 0.04, note, transform=ax.transAxes, fontsize=8.5, color=INK2)
    ax.axhline(100, color=AXIS, lw=1, zorder=1)
    core = idx.loc[(code, "Core")]
    sub = idx.loc[(code, "Suburb")]
    ax.plot(years, sub, color=SUB, lw=2, marker="o", ms=4, label="Suburb ring (5–20 km)", zorder=3)
    ax.plot(years, core, color=CORE, lw=2, marker="o", ms=4, label="Core ring (0–5 km)", zorder=4)
    ax.annotate(f"{core[2021]:.0f}", (2021, core[2021]), xytext=(6, 0), textcoords="offset points",
                va="center", fontsize=9, color=INK)
    ax.annotate(f"{sub[2021]:.0f}", (2021, sub[2021]), xytext=(6, 0), textcoords="offset points",
                va="center", fontsize=9, color=INK)
    ax.set_title(name, loc="left", fontsize=11, color=INK, fontweight="bold")
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(AXIS)
    ax.tick_params(colors=INK2, length=0)
    ax.set_xlim(2011.5, 2021.9)
    ax.set_xticks(years[::3] + [2021])
axes[0, 0].set_ylim(80, 112)
for ax in axes[:, 0]:
    ax.set_ylabel("Brightness index (2012 = 100)", color=INK2)
handles, labels = axes[0, 0].get_legend_handles_labels()
handles.append(plt.Rectangle((0, 0), 1, 1, color=BAND))
labels.append("Streetlight LED conversion")
fig.legend(handles[::-1][1:] + [handles[-1]], [labels[1], labels[0], labels[2]], loc="upper left",
           bbox_to_anchor=(0.06, 0.955), ncol=3, frameon=False, fontsize=9.5, labelcolor=INK2)
fig.suptitle("The 2015–16 dip shows up in suburbs as well as downtowns, so it isn't only streetlights",
             x=0.06, ha="left", y=0.985, fontsize=12.5, color=INK, fontweight="bold")
fig.text(0.06, 0.005, "Source: NASA Black Marble VNP46A4 v2.0, snow-free annual composite. Mean radiance within circles "
         "around city hall (not land-clipped); preliminary.", fontsize=8, color=INK2)
fig.tight_layout(rect=(0.03, 0.02, 1, 0.92))
out = config.OUT_DIR / "LED_timing_check.png"
fig.savefig(out, dpi=200, facecolor="white")
print(f"wrote {out}")

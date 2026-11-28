"""Draw the reference charts in charts/ from whatever data is present.

Usage (from the repo folder):  python scripts/make_charts.py

    01_metro_growth.png            needs data/population/metro_population.csv (build_population.py)
    02_ring_brightness_change.png  needs data/nightlights/ring_summary.csv
    03_led_timing_check.png        needs data/nightlights/ring_summary.csv
    04_study_area_maps.png         needs data/study_area/rings_land.shp (+ 2021 GeoTIFFs if present)
    05_brightness_change_maps.png  needs data/nightlights/geotiff/Rad_<CITY>_2012.tif and _2021.tif

Charts whose inputs are missing are skipped with a message.
Colors: the ring colors (core blue, suburb orange, outer aqua) are the same in every chart,
so use them for ring outlines in ArcGIS Pro too.
"""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap, LogNorm, TwoSlopeNorm

import config

INK, INK2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
RING_COLORS = {"Core": "#257de0", "Suburb": "#f47230", "Outer": "#00b894"}
RING_LABELS = {"Core": "Core (0–5 km)", "Suburb": "Suburb (5–20 km)", "Outer": "Outer (20–40 km)"}
CITY_ORDER = ["BOS", "RIC", "RAL", "CHS"]
LED_WINDOWS = {
    "BOS": ((2012, 2014), "LED retrofits, most done by Sep 2014"),
    "RAL": ((2015, 2016), "LED conversion, Sep 2015 to 2016"),
    "RIC": ((2020, 2021), "LED conversion starts 2020"),
    "CHS": (None, "LED conversion date not found"),
}
SEQUENTIAL = LinearSegmentedColormap.from_list(
    "blue_seq", ["#cce3fd", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"])
DIVERGING = LinearSegmentedColormap.from_list(
    "blue_red", ["#1757ac", "#84b9f3", "#efefef", "#f39696", "#c62a2b"])
SOURCE_LIGHTS = "Source: NASA Black Marble VNP46A4 v2.0 (snow-free annual composite)."

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10})


def name(code: str) -> str:
    return config.CITIES[code]["name"]


def style(ax, grid_axis="y"):
    if grid_axis:
        ax.grid(axis=grid_axis, color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(AXIS)
    ax.tick_params(colors=INK2, length=0)


def header(fig, title, subtitle=None):
    """Title and subtitle at fixed distances (in inches) from the top, whatever the figure height."""
    height = fig.get_figheight()
    fig.text(0.06, 1 - 0.22 / height, title, ha="left", va="top", fontsize=12.5, color=INK, fontweight="bold")
    if subtitle:
        fig.text(0.06, 1 - 0.52 / height, subtitle, ha="left", va="top", fontsize=9.5, color=INK2)


def top(fig, inches):
    """Figure fraction that sits `inches` below the top edge."""
    return 1 - inches / fig.get_figheight()


def footer(fig, text):
    fig.text(0.06, 0.008, text, fontsize=8, color=INK2)


def save(fig, filename):
    config.CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    path = config.CHARTS_DIR / filename
    fig.savefig(path, dpi=200, facecolor="white")
    plt.close(fig)
    print(f"wrote charts/{path.name}")


def ring_table():
    path = config.OUT_DIR / "ring_summary.csv"
    if not path.exists():
        return None
    data = pd.read_csv(path)
    return data.pivot_table(index=["City", "Ring"], columns="Year", values="MeanRadiance")


# ---------------------------------------------------------------------------
def metro_growth():
    path = config.POP_DIR / "metro_population.csv"
    if not path.exists():
        print("skip 01_metro_growth.png: run scripts/build_population.py first")
        return
    metro = pd.read_csv(path).sort_values("GrowthPct")
    fig, ax = plt.subplots(figsize=(9, 4.2))
    labels = [name(c) for c in metro.City]
    ax.barh(labels, metro.GrowthPct, color="#257de0", height=0.55)
    for y, (pct, p10, p20) in enumerate(zip(metro.GrowthPct, metro.Pop2010, metro.Pop2020)):
        ax.text(pct + 0.4, y, f"{pct:.1f}%   ({p10 / 1e6:.2f}M → {p20 / 1e6:.2f}M)", va="center",
                fontsize=9, color=INK)
    ax.set_xlim(0, metro.GrowthPct.max() * 1.6)
    ax.set_xlabel("Population growth, 2010–2020 (%)", color=INK2)
    style(ax, grid_axis="x")
    ax.tick_params(axis="y", labelsize=10.5, labelcolor=INK)
    header(fig, "Raleigh and Charleston grew about twice as fast as Boston and Richmond",
           "Metro-area population, 2010 metro definitions")
    footer(fig, "Source: IPUMS NHGIS, table CL8 (standardized to 2010 geography); U.S. Census 2010 and 2020.")
    fig.tight_layout(rect=(0.03, 0.04, 1, top(fig, 0.75)))
    save(fig, "01_metro_growth.png")


def ring_change(p):
    change = (p[2021] / p[2012] - 1) * 100
    fig, ax = plt.subplots(figsize=(9, 5.2))
    width = 0.26
    x = np.arange(len(CITY_ORDER))
    for i, ring in enumerate(["Core", "Suburb", "Outer"]):
        values = [change[(c, ring)] for c in CITY_ORDER]
        bars = ax.bar(x + (i - 1) * width, values, width - 0.03, color=RING_COLORS[ring], label=RING_LABELS[ring])
        for bar, v in zip(bars, values):
            ax.text(bar.get_x() + bar.get_width() / 2, v + (0.4 if v >= 0 else -0.4), f"{v:+.0f}%",
                    ha="center", va="bottom" if v >= 0 else "top", fontsize=8.5, color=INK)
    ax.axhline(0, color=INK2, lw=1)
    ax.set_xticks(x, [name(c) for c in CITY_ORDER], color=INK, fontsize=10.5)
    ax.set_ylabel("Change in mean brightness, 2012–2021 (%)", color=INK2)
    ax.set_ylim(-18, 10)
    style(ax)
    header(fig, "Downtowns dimmed in three of four cities; the fast growers brightened at the edges",
           "Change in mean night brightness by ring, 2012 to 2021")
    fig.legend(*ax.get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(0.06, top(fig, 0.8)),
               ncol=3, frameon=False, fontsize=9.5, labelcolor=INK2)
    footer(fig, SOURCE_LIGHTS + " Circles around city hall, not land-clipped; preliminary.")
    fig.tight_layout(rect=(0.03, 0.03, 1, top(fig, 1.15)))
    save(fig, "02_ring_brightness_change.png")


def led_timing(p):
    idx = p.div(p[2012], axis=0) * 100
    years = list(p.columns)
    band = "#efefef"
    fig, axes = plt.subplots(2, 2, figsize=(10, 6.6), sharex=True, sharey=True)
    order = ["BOS", "RAL", "RIC", "CHS"]
    for ax, code in zip(axes.flat, order):
        window, note = LED_WINDOWS[code]
        if window:
            ax.axvspan(window[0] - 0.5, window[1] + 0.5, color=band, zorder=0, lw=0)
        ax.text(0.02, 0.04, note, transform=ax.transAxes, fontsize=8.5, color=INK2)
        ax.axhline(100, color=AXIS, lw=1, zorder=1)
        for ring in ["Suburb", "Core"]:
            series = idx.loc[(code, ring)]
            ax.plot(years, series, color=RING_COLORS[ring], lw=2, marker="o", ms=4,
                    label=RING_LABELS[ring], zorder=4 if ring == "Core" else 3)
            ax.annotate(f"{series[years[-1]]:.0f}", (years[-1], series[years[-1]]), xytext=(6, 0),
                        textcoords="offset points", va="center", fontsize=9, color=INK)
        ax.set_title(name(code), loc="left", fontsize=11, color=INK, fontweight="bold")
        style(ax)
        ax.set_xlim(years[0] - 0.5, years[-1] + 0.9)
        ax.set_xticks(years[::3] + [years[-1]])
    axes[0, 0].set_ylim(80, 112)
    for ax in axes[:, 0]:
        ax.set_ylabel("Brightness index (2012 = 100)", color=INK2)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    handles = [handles[1], handles[0], plt.Rectangle((0, 0), 1, 1, color=band)]
    labels = [labels[1], labels[0], "Streetlight LED conversion"]
    fig.legend(handles, labels, loc="upper left", bbox_to_anchor=(0.06, top(fig, 0.5)), ncol=3, frameon=False,
               fontsize=9.5, labelcolor=INK2)
    header(fig, "The 2015–16 dip shows up in suburbs as well as downtowns, so it isn't only streetlights")
    footer(fig, SOURCE_LIGHTS + " Mean radiance within circles around city hall (not land-clipped); preliminary.")
    fig.tight_layout(rect=(0.03, 0.02, 1, top(fig, 0.85)))
    save(fig, "03_led_timing_check.png")


# ---------------------------------------------------------------------------
def load_layers():
    try:
        import geopandas as gpd
    except ImportError:
        print("skip maps: geopandas is not installed (pip install geopandas)")
        return None
    rings_path = config.STUDY_DIR / "rings_land.shp"
    if not rings_path.exists():
        print("skip maps: run scripts/make_study_area.py first")
        return None
    rings = gpd.read_file(rings_path)
    halls = gpd.read_file(config.STUDY_DIR / "city_halls.shp")
    states = gpd.read_file(f"zip://{config.BOUNDARY_ZIP}").to_crs(config.TARGET_EPSG)
    return rings, halls, states


def read_raster(code, year):
    import rasterio

    path = config.GEOTIFF_DIR / f"Rad_{code}_{year}.tif"
    if not path.exists():
        return None, None
    with rasterio.open(path) as src:
        data = src.read(1, masked=True).filled(np.nan)
        b = src.bounds
    return data, (b.left, b.right, b.bottom, b.top)


def draw_city_frame(ax, code, rings, halls, states, mono=False):
    hall = halls[halls.City == code].geometry.iloc[0]
    view = (hall.x - 45000, hall.x + 45000, hall.y - 45000, hall.y + 45000)
    states.boundary.plot(ax=ax, color=INK2, lw=0.6, zorder=2)
    import matplotlib.patheffects as pe
    for ring in ["Outer", "Suburb", "Core"]:
        # Over a colored raster, ring colors would clash with the data colors, so draw them dark.
        rings[(rings.City == code) & (rings.Zone == ring)].boundary.plot(
            ax=ax, color=INK if mono else RING_COLORS[ring], lw=1.2 if mono else 1.6, zorder=3,
            path_effects=[pe.withStroke(linewidth=3, foreground="white")] if mono else None)
    ax.plot(hall.x, hall.y, marker="o", ms=5, color=INK, mec="white", mew=1, zorder=4)
    ax.set_xlim(view[0], view[1])
    ax.set_ylim(view[2], view[3])
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_xlabel("")
    ax.set_ylabel("")
    for side in ax.spines.values():
        side.set_color(AXIS)
    ax.set_title(name(code), loc="left", fontsize=11, color=INK, fontweight="bold")
    # 20 km scale bar
    x0, y0 = view[0] + 4000, view[2] + 4000
    ax.plot([x0, x0 + 20000], [y0, y0], color=INK, lw=2.5, zorder=5, solid_capstyle="butt")
    ax.text(x0 + 10000, y0 + 1800, "20 km", ha="center", fontsize=8, color=INK, zorder=5,
            path_effects=[pe.withStroke(linewidth=3, foreground="white")])


def ring_legend(fig, mono=False):
    from matplotlib.lines import Line2D

    if mono:
        handles = [Line2D([], [], color=INK, lw=1.5)]
        labels = ["Ring edges at 5, 20 and 40 km"]
    else:
        handles = [Line2D([], [], color=RING_COLORS[r], lw=2) for r in ["Core", "Suburb", "Outer"]]
        labels = [RING_LABELS[r] for r in ["Core", "Suburb", "Outer"]]
    handles.append(Line2D([], [], marker="o", color=INK, lw=0, mec="white"))
    labels.append("City hall")
    fig.legend(handles, labels, loc="upper left", bbox_to_anchor=(0.06, top(fig, 0.8)), ncol=4, frameon=False,
               fontsize=9.5, labelcolor=INK2)


def study_area_maps(layers):
    rings, halls, states = layers
    fig, axes = plt.subplots(2, 2, figsize=(9, 9.6))
    image = None
    for ax, code in zip(axes.flat, CITY_ORDER):
        data, extent = read_raster(code, 2021)
        if data is not None:
            image = ax.imshow(np.clip(data, 0.5, None), extent=extent, cmap=SEQUENTIAL,
                              norm=LogNorm(vmin=0.5, vmax=200), zorder=1)
        draw_city_frame(ax, code, rings, halls, states, mono=data is not None)
    ring_legend(fig, mono=image is not None)
    if image is not None:
        bar = fig.colorbar(image, ax=axes, orientation="horizontal", fraction=0.035, pad=0.03, shrink=0.6)
        bar.set_ticks([1, 3, 10, 30, 100])
        bar.set_ticklabels(["1", "3", "10", "30", "100"])
        bar.set_label("2021 night brightness (nW/cm²/sr, log scale)", color=INK2)
        bar.ax.tick_params(colors=INK2)
        title = "Each city's rings over its 2021 night lights"
        foot = SOURCE_LIGHTS + " Rings clipped to land (Census 1:500k states)."
    else:
        title = "Study areas: three rings around each city hall, clipped to land"
        foot = "Rings: 0, 5, 20, 40 km from city hall, clipped to land (Census 1:500k state boundaries). EPSG 5070."
    header(fig, title, "Rings at 5, 20 and 40 km from city hall, water removed")
    footer(fig, foot)
    if image is None:
        fig.subplots_adjust(left=0.06, right=0.97, top=top(fig, 1.45), bottom=0.05, wspace=0.06, hspace=0.12)
    else:
        fig.subplots_adjust(left=0.06, right=0.97, top=top(fig, 1.45), bottom=0.14, wspace=0.06, hspace=0.12)
    save(fig, "04_study_area_maps.png")


def change_maps(layers):
    rings, halls, states = layers
    pairs = {c: (read_raster(c, 2012)[0], read_raster(c, 2021)) for c in CITY_ORDER}
    if any(first is None or later[0] is None for first, later in pairs.values()):
        print("skip 05_brightness_change_maps.png: needs Rad_<CITY>_2012.tif and _2021.tif in data/nightlights/geotiff")
        return
    fig, axes = plt.subplots(2, 2, figsize=(9, 9.6))
    norm = TwoSlopeNorm(vmin=-20, vcenter=0, vmax=20)
    image = None
    for ax, code in zip(axes.flat, CITY_ORDER):
        first, (later, extent) = pairs[code]
        image = ax.imshow(np.clip(later - first, -20, 20), extent=extent, cmap=DIVERGING, norm=norm, zorder=1)
        draw_city_frame(ax, code, rings, halls, states, mono=True)
    ring_legend(fig, mono=True)
    bar = fig.colorbar(image, ax=axes, orientation="horizontal", fraction=0.035, pad=0.03, shrink=0.6,
                       extend="both")
    bar.set_label("Change in brightness, 2012 to 2021 (nW/cm²/sr); blue = dimmer, red = brighter", color=INK2)
    bar.ax.tick_params(colors=INK2)
    header(fig, "Downtowns mostly dimmed; brightening clustered at the suburban edges",
           "Change in night brightness, 2012 to 2021")
    footer(fig, SOURCE_LIGHTS + " Changes beyond ±20 use the end colors.")
    fig.subplots_adjust(left=0.06, right=0.97, top=top(fig, 1.45), bottom=0.14, wspace=0.06, hspace=0.12)
    save(fig, "05_brightness_change_maps.png")


def main() -> None:
    metro_growth()
    p = ring_table()
    if p is None:
        print("skip 02 and 03: no data/nightlights/ring_summary.csv (run scripts/process_blackmarble.py)")
    else:
        ring_change(p)
        led_timing(p)
    layers = load_layers()
    if layers is not None:
        study_area_maps(layers)
        change_maps(layers)


if __name__ == "__main__":
    main()

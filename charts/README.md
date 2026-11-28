# Reference charts

Made by `python scripts/make_charts.py`. Use them in the write-up, and match the map styling to them
so every figure looks like one project.

| Chart | Shows | Use it for |
| --- | --- | --- |
| `01_metro_growth.png` | Metro population growth 2010–2020 | Introduction: why these four cities |
| `02_ring_brightness_change.png` | Change in brightness by ring, 2012→2021 | Results: the core-vs-edge pattern |
| `03_led_timing_check.png` | Core vs suburb brightness each year, with LED conversion windows | Results: LED timing check |
| `04_study_area_maps.png` | Each city's rings (over 2021 night lights once the GeoTIFFs are added) | Methods: study areas; template for map layouts |
| `05_brightness_change_maps.png` | Brightness change 2012→2021 (appears once the GeoTIFFs are added) | Results: where light rose and fell |

## Map styling for ArcGIS Pro (to match the charts)

**Rings (outline only, no fill), when drawn on a plain basemap**

| Ring | Color | Hex |
| --- | --- | --- |
| Core 0–5 km | blue | `#257de0` |
| Suburb 5–20 km | orange | `#f47230` |
| Outer 20–40 km | aqua | `#00b894` |

Over a colored raster or choropleth, draw all ring edges in near-black `#191919`, 1.2 pt, with a white
halo, so they don't clash with the data colors.

**Brightness change (2021 − 2012), diverging: blue = dimmer, red = brighter, gray = no change**

Manual class breaks (nW/cm²/sr): −20, −10, −5, −1, 1, 5, 10, 20. Use the **same breaks in all four
city frames** so the cities can be compared. Colors from dimmest to brightest:
`#1757ac`, `#84b9f3`, `#efefef` (−1 to 1), `#f39696`, `#c62a2b`.

**Brightness level (one year): sequential light-to-dark blue, log scale**
`#cce3fd` → `#84b9f3` → `#338ced` → `#1b64be` → `#0e3d7e`, range about 0.5 to 200.

**Population or developed-land change per tract:** use the same diverging scheme (blue = loss,
red = gain) with breaks symmetric around 0, again identical across the four cities.

**Layout:** one frame per city, each about 90 km across, centered on city hall; city name top left;
20 km scale bar; title states the finding (for example, "Raleigh's new light is on its edges"), not just the topic.

# People or Pavement? Night lights and growth in four East Coast metros

EVSC 3020 (GIS) final project · Eli Johnson, Matt Benson, Ryan Colavita, Isaac Lazo

## The question

As East Coast metros grow, does new night light follow **new residents** or **new development**?

Satellite night lights are often used as a stand-in for urban growth. If the light tracks
pavement more than people, lighting rules belong in land-development review, not only in
downtowns. That matters for migrating birds too: the Atlantic seaboard is a major flyway.

## How we answer it

| Step | What we do |
| --- | --- |
| **Cities** | Four metros on one coast that grew at very different rates (2010–2020): Boston 8.6%, Richmond 10.7%, Charleston 20.3%, Raleigh 25.1% |
| **Zones** | Three rings around each city hall, clipped to land: Core 0–5 km, Suburb 5–20 km, Outer 20–40 km |
| **Unit** | 2010 census tracts |
| **Measures** | For each tract: change in night brightness 2012→2021 (NASA Black Marble), change in developed land 2012→2021 (Annual NLCD classes 22–24), change in population density 2010→2020 (Census via NHGIS) |
| **Tests** | Correlate brightness change with each, by city and by ring; Emerging Hot Spot Analysis on the 10-year night-light series; an LED timing check |

## What we've found so far (preliminary, from the night-light data alone)

- **Downtowns dimmed in three of four cities** (Raleigh −15%, Richmond −9%, Boston −1%) while the fast-growing metros brightened at their edges (Raleigh and Charleston outer rings +5%).
- **A 2015–16 dip shows up in every ring of every city**, rural edges included, so it is regional or comes from the satellite record, not just streetlights.
- **No city shows a clear drop in the year its streetlights switched to LED.** The satellite misses some LED light, but that effect is smaller than the year-to-year swings.
- So: treat **suburb and outer rings as the main test**, and read downtown results with the LED limitation in mind.

See [`charts/`](charts/) for the figures.

## What's in this repo

```
charts/            reference figures for the write-up and for styling maps (see charts/README.md)
data/
  boundaries/      Census state boundaries (shoreline-clipped), used as the land mask
  study_area/      city_halls.shp and rings_land.shp (EPSG 5070), ready for ArcGIS Pro
  nightlights/     processed Black Marble: ring_summary.csv (+ GeoTIFFs / netCDF, see data/README.md)
  population/      your own NHGIS download goes here (not on GitHub; see data/population/README.md)
  landcover/       Annual NLCD downloads go here
scripts/           Python that downloads, processes and charts the data
tests/             offline self-test
```

Full details of every file: [`data/README.md`](data/README.md).

## Where to start, by role

| Role | Start with | Then |
| --- | --- | --- |
| **Study area & maps** | `data/study_area/rings_land.shp` and `city_halls.shp` (already built and land-clipped) | Assign 2010 tracts to rings by centroid; build layouts using the styles in `charts/README.md` |
| **Population** | Your NHGIS extract → `python scripts/build_population.py` | Join `pop_tracts_2010geo.csv` to the tracts on `GISJOIN`; compute density change |
| **Land cover** | Annual NLCD 2012 and 2021 from the MRLC Viewer | Share of land in classes 22–24 per tract |
| **Lights** | `data/nightlights/geotiff/Rad_<CITY>_<YEAR>.tif` | Zonal Statistics per tract; Emerging Hot Spot Analysis on `data/nightlights/netcdf/Rad_<CITY>.nc` |

The step-by-step ArcGIS Pro guide is in the group's project doc (ask Matt for the link).

## Rebuilding the data (only needed if something is missing)

```bash
python3 -m venv .venv && source .venv/bin/activate     # Windows: py -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python tests/smoke_test.py                  # offline check, should end with ALL CHECKS PASSED

cp .env.example .env                        # paste your Earthdata token into .env
python scripts/download_blackmarble.py      # 30 files, ~3.9 GB, into data/raw/ (not on GitHub)
python scripts/process_blackmarble.py       # -> data/nightlights/
python scripts/make_study_area.py           # -> data/study_area/
python scripts/build_population.py          # needs your NHGIS extract in data/population/
python scripts/make_charts.py               # -> charts/
```

On WSL, ArcGIS Pro can read the repo at `\\wsl$\Ubuntu\home\<you>\evsc3020-night-lights`, or copy
`data/` to `C:\GIS\FinalProject`.

## Sources

- NASA Black Marble VNP46A4, version 2.0 (yearly night lights), LAADS DAAC: <https://ladsweb.modaps.eosdis.nasa.gov/missions-and-measurements/products/VNP46A4>
- IPUMS NHGIS, University of Minnesota, www.nhgis.org (table CL8, total population standardized to 2010 geography)
- U.S. Census Bureau, 2020 cartographic boundary file, states, 1:500,000
- USGS Annual National Land Cover Database (NLCD), via the MRLC Viewer: <https://www.mrlc.gov/viewer/>

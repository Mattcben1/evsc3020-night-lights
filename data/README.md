# Data guide

Everything is in **NAD 1983 Conus Albers (EPSG 5070)** unless noted. Join key for tracts: `GISJOIN`
(or `GEOID`, the 11-digit 2010 tract code).

| Folder | File | What it is | Source | On GitHub? |
| --- | --- | --- | --- | --- |
| `boundaries/` | `cb_2020_us_state_500k.zip` | U.S. state boundaries that follow the shoreline; the land mask for rings and tracts (NAD83, unprojected) | U.S. Census Bureau | Yes |
| `study_area/` | `city_halls.shp` | 4 points. Fields: `City` (BOS/RIC/RAL/CHS), `CityName` | Built by `make_study_area.py` | Yes |
| `study_area/` | `rings_land.shp` | 12 rings, water removed. Fields: `City`, `CityName`, `Zone` (Core/Suburb/Outer), `InnerKm`, `OuterKm`, `LandKm2` | Built by `make_study_area.py` | Yes |
| `nightlights/` | `ring_summary.csv` | Mean brightness per city, year (2012–2021) and ring. Plain circles, not land-clipped: a first look, to be replaced by the ArcGIS ring numbers | `process_blackmarble.py` | Yes |
| `nightlights/geotiff/` | `Rad_<CITY>_<YEAR>.tif` | 40 rasters (4 cities × 10 years), 100 m cells, radiance in nW/cm²/sr, NoData −9999 | NASA Black Marble VNP46A4 v2.0 | Being added |
| `nightlights/netcdf/` | `Rad_<CITY>.nc` | All 10 years in one file per city, 500 m cells, variable `radiance`; for Make Multidimensional Raster Layer → space-time cube | NASA Black Marble VNP46A4 v2.0 | Being added |
| `population/` | `pop_tracts_2010geo.csv` | 6,683 tracts in MA, VA, NC, SC. Fields: `GISJOIN`, `GEOID`, `State`, `County`, `Pop2010`, `Pop2020` | Your NHGIS extract + `build_population.py` | **No** (see below) |
| `population/` | `metro_population.csv` | 2010 and 2020 population of the four metros | Same | **No** |
| `landcover/` | Annual NLCD 2012 and 2021 per city | Land cover, 30 m; developed = classes 22–24 | MRLC Viewer | No (large) |
| `raw/` | 30 `.h5` files | Original NASA downloads, ~3.9 GB | `download_blackmarble.py` | No (large) |

## Why the population data isn't on GitHub

This repo is public, and the IPUMS NHGIS terms of use say the data may not be redistributed
without permission. Each person downloads their own copy (free account, takes a few minutes):
see [`population/README.md`](population/README.md). Charts and summary numbers made from it are fine to share.

## Notes

- **Rings** are true distance rings around city hall (5, 20 and 40 km), with water removed using the
  Census shoreline. Inland rivers (the James in Richmond, for example) are not removed.
- **Night-light rasters** keep the satellite's own values (nearest-neighbour resampling); the 100 m
  cells just split each ~460 m satellite pixel so small downtown tracts still get a value.
- **Population** for 2020 is NHGIS's estimate for each 2010 tract, so 2010 and 2020 cover the same area.

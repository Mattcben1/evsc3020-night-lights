"""Shared settings for the EVSC 3020 night-lights project.

Edit this file (not the scripts) if the group changes cities, years or ring sizes.
"""

from pathlib import Path

# ---------------------------------------------------------------------------
# Folders (relative to this repo). Data folders are git-ignored.
# ---------------------------------------------------------------------------
REPO_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = REPO_DIR / "data"
RAW_DIR = DATA_DIR / "raw"                     # downloaded .h5 files (git-ignored, ~3.9 GB)
OUT_DIR = DATA_DIR / "nightlights"             # processed night lights for ArcGIS Pro
GEOTIFF_DIR = OUT_DIR / "geotiff"              # Rad_<CITY>_<YEAR>.tif (100 m)
NETCDF_DIR = OUT_DIR / "netcdf"                # Rad_<CITY>.nc (500 m, all years)
BOUNDARY_ZIP = DATA_DIR / "boundaries" / "cb_2020_us_state_500k.zip"
STUDY_DIR = DATA_DIR / "study_area"            # city halls + land-clipped rings
POP_DIR = DATA_DIR / "population"              # NHGIS extract (git-ignored; see README)
CHARTS_DIR = REPO_DIR / "charts"

# State FIPS codes for the four study states: MA, VA, NC, SC
STATE_FIPS = {"25": "MA", "51": "VA", "37": "NC", "45": "SC"}

# ---------------------------------------------------------------------------
# NASA Black Marble yearly night lights (VNP46A4, collection 5200 = v2.0)
# ---------------------------------------------------------------------------
LAADS_BASE = "https://ladsweb.modaps.eosdis.nasa.gov/archive/allData/5200/VNP46A4"
YEARS = list(range(2012, 2022))                # 2012-2021 inclusive (10 years)
TILES = ["h10v04", "h10v05", "h09v05"]          # Boston / Richmond+Raleigh+Charleston / Charleston west edge
LAYER = "AllAngle_Composite_Snow_Free"          # radiance, nW/cm^2/sr

# Black Marble tiles are 10 x 10 degrees on a plain lat/lon grid, 2400 x 2400 pixels
# (15 arc-seconds). Tile h00v00 starts at 180 W, 90 N.
TILE_DEG = 10.0
TILE_PIXELS = 2400

# ---------------------------------------------------------------------------
# Study area: city hall points (WGS84). Each city gets a square box of
# +/- BOX_HALF_KM around its city hall, which covers the 40 km outer ring
# with margin. ArcGIS Pro trims to the real rings later.
# ---------------------------------------------------------------------------
CITIES = {
    "BOS": {"name": "Boston",     "lon": -71.0580, "lat": 42.3603},   # 1 City Hall Square
    "RIC": {"name": "Richmond",   "lon": -77.4330, "lat": 37.5405},   # 900 E Broad St
    "RAL": {"name": "Raleigh",    "lon": -78.6420, "lat": 35.7780},   # 222 W Hargett St
    "CHS": {"name": "Charleston", "lon": -79.9310, "lat": 32.7766},   # 80 Broad St
}
BOX_HALF_KM = 50

# Ring edges in km, used only for the quick summary CSV (circles, not land-clipped).
RINGS_KM = {"Core": (0, 5), "Suburb": (5, 20), "Outer": (20, 40)}

# ---------------------------------------------------------------------------
# Output grids (all in NAD 1983 Conus Albers, the CRS the whole group uses)
# ---------------------------------------------------------------------------
TARGET_EPSG = 5070
TIF_CELL_M = 100     # fine cells so small downtown tracts still get a value
NC_CELL_M = 500      # close to the native ~460 m pixel, for the space-time cube
NODATA = -9999.0

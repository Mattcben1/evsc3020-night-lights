"""Offline self-test: builds fake Black Marble tiles and runs both scripts on them.

Run from the repo folder:  python tests/smoke_test.py
No network or token needed. It checks that
  * the downloader reads LAADS folder listings and picks the right tiles,
  * each city's GeoTIFF puts the brightest pixel on city hall (georeferencing is right),
  * the netCDF file has 10 time steps and the right projection.
"""

from __future__ import annotations

import shutil
import sys
import tempfile
from pathlib import Path

import h5py
import numpy as np
import rasterio
from netCDF4 import Dataset
from rasterio.warp import transform as warp_points

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

import config  # noqa: E402

failures = []


def check(condition: bool, message: str) -> None:
    print(("  ok    " if condition else "  FAIL  ") + message)
    if not condition:
        failures.append(message)


def make_fake_tile(path: Path, year: int, tile: str) -> None:
    """A 2400x2400 tile shaped like VNP46A4 v2.0, with a bright spot on each city hall."""
    h, v = int(tile[1:3]), int(tile[4:6])
    pixel = config.TILE_DEG / config.TILE_PIXELS
    west, north = -180 + h * config.TILE_DEG, 90 - v * config.TILE_DEG
    lon = west + pixel * (np.arange(config.TILE_PIXELS) + 0.5)
    lat = north - pixel * (np.arange(config.TILE_PIXELS) + 0.5)
    data = np.full((config.TILE_PIXELS, config.TILE_PIXELS), 1.0, dtype="float32")
    data[:50, :50] = -999.9  # some fill values
    for city in config.CITIES.values():
        col = int((city["lon"] - west) / pixel)
        row = int((north - city["lat"]) / pixel)
        if 0 <= row < config.TILE_PIXELS and 0 <= col < config.TILE_PIXELS:
            data[row, col] = 100.0 + (year - 2012)  # one bright pixel exactly under city hall
    path.parent.mkdir(parents=True, exist_ok=True)
    with h5py.File(path, "w") as h5:
        group = h5.create_group("HDFEOS/GRIDS/VIIRS_Grid_DNB_2d/Data Fields")
        ds = group.create_dataset(config.LAYER, data=data)
        ds.attrs["_FillValue"] = np.float32(-999.9)
        ds.attrs["units"] = "nW/(cm2 sr)"
        group.create_dataset("lat", data=lat)
        group.create_dataset("lon", data=lon)


def test_listing() -> None:
    print("\nDownloader: reading LAADS listings")
    import download_blackmarble as dl

    class FakeResponse:
        def __init__(self, payload):
            self._payload = payload
            self.status_code = 200
            self.headers = {"Content-Type": "application/json"}

        def json(self):
            return self._payload

        def raise_for_status(self):
            pass

    year_listing = {"content": [{"name": "001", "size": 0}]}
    day_listing = [  # bare-list style, the other format LAADS uses
        {"name": "VNP46A4.A2015001.h10v05.002.2023088074713.h5", "size": 123},
        {"name": "VNP46A4.A2015001.h10v04.002.2023088074713.h5", "size": 456},
        {"name": "VNP46A4.A2015001.h09v05.002.2023088074713.h5", "size": 789},
        {"name": "VNP46A4.A2015001.h11v05.002.2023088074713.h5", "size": 999},
    ]

    class FakeSession:
        def get(self, url, **kwargs):
            return FakeResponse(day_listing if url.endswith("/001.json") else year_listing)

    found = dl.find_year_files(FakeSession(), 2015)
    names = sorted(name for _, name, _ in found)
    check(len(found) == 3, f"picks 3 wanted tiles out of 4 listed (got {len(found)})")
    check(not any("h11v05" in n for n in names), "skips tiles outside the study area")
    check(all(url.startswith(config.LAADS_BASE + "/2015/001/") for url, _, _ in found), "builds year/day URLs")


def test_processing(tmp: Path) -> None:
    print("\nProcessing: fake tiles -> GeoTIFF + netCDF")
    config.RAW_DIR = tmp / "raw"
    config.OUT_DIR = tmp / "outputs"
    config.GEOTIFF_DIR = config.OUT_DIR / "geotiff"
    config.NETCDF_DIR = config.OUT_DIR / "netcdf"
    config.REPO_DIR = tmp
    for year in config.YEARS:
        for tile in config.TILES:
            make_fake_tile(config.RAW_DIR / str(year) / f"VNP46A4.A{year}001.{tile}.002.2023000000000.h5", year, tile)

    import process_blackmarble as pb

    pb.main()

    tifs = sorted(config.GEOTIFF_DIR.glob("*.tif"))
    check(len(tifs) == 40, f"40 GeoTIFFs written (got {len(tifs)})")
    for code, city in config.CITIES.items():
        with rasterio.open(config.GEOTIFF_DIR / f"Rad_{code}_2021.tif") as src:
            data = src.read(1, masked=True)
            row, col = np.unravel_index(np.argmax(data.filled(-1)), data.shape)
            bx, by = src.xy(row, col)
            hx, hy = warp_points("EPSG:4326", src.crs, [city["lon"]], [city["lat"]])
            offset_m = float(np.hypot(bx - hx[0], by - hy[0]))
            check(src.crs.to_epsg() == 5070 and src.res == (100.0, 100.0), f"{code}: EPSG 5070 at 100 m")
            check(offset_m < 700, f"{code}: brightest pixel {offset_m:.0f} m from city hall (< one native pixel)")
            check(abs(float(data.max()) - 109.0) < 1e-4, f"{code}: 2021 value carried through ({float(data.max())})")
    with Dataset(config.NETCDF_DIR / "Rad_CHS.nc") as nc:
        rad = nc.variables["radiance"]
        check(rad.shape[0] == 10, f"Charleston netCDF has 10 years (got {rad.shape[0]})")
        check(rad.grid_mapping == "spatial_ref" and "Albers" in nc.variables["spatial_ref"].esri_pe_string,
              "netCDF carries the Albers projection for ArcGIS")
        values = rad[:].max(axis=(1, 2))
        check(np.allclose(values, 100 + np.arange(10)), "netCDF yearly peaks rise 100 -> 109 as built")
    with rasterio.open(config.NETCDF_DIR / "Rad_CHS.nc") as src:  # GDAL reads it as a georeferenced raster
        check(src.crs is not None and src.count == 10, "GDAL opens the netCDF with CRS and 10 bands")
    summary = (config.OUT_DIR / "ring_summary.csv").read_text().splitlines()
    check(len(summary) == 1 + 10 * 4 * 3, f"ring_summary.csv has 120 rows (got {len(summary) - 1})")


if __name__ == "__main__":
    tmp_dir = Path(tempfile.mkdtemp(prefix="nightlights_test_"))
    try:
        test_listing()
        test_processing(tmp_dir)
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)
    print("\nALL CHECKS PASSED" if not failures else f"\n{len(failures)} CHECK(S) FAILED")
    sys.exit(1 if failures else 0)

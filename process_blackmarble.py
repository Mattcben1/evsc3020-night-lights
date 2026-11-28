"""Turn the downloaded Black Marble .h5 tiles into files ArcGIS Pro can use.

Usage (from the repo folder, after download_blackmarble.py):
    python process_blackmarble.py

For each city (BOS, RIC, RAL, CHS) it writes, in EPSG 5070:
    outputs/geotiff/Rad_<CITY>_<YEAR>.tif   one per year, 100 m cells (for Zonal Statistics)
    outputs/netcdf/Rad_<CITY>.nc            all 10 years in one file, 500 m cells,
                                            variable "radiance" with a time dimension
                                            (for Make Multidimensional Raster Layer ->
                                            Create Space Time Cube -> Emerging Hot Spots)
and one table for a first look at the LED timing check:
    outputs/ring_summary.csv                mean radiance per city, year and ring
                                            (simple circles around city hall)

Radiance units: nW / cm^2 / sr. NoData is -9999.
"""

from __future__ import annotations

import csv
import math
import re
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

import h5py
import numpy as np
import rasterio
from netCDF4 import Dataset
from rasterio.crs import CRS
from rasterio.enums import WktVersion
from rasterio.transform import from_origin
from rasterio.warp import Resampling, reproject, transform as warp_points

import config

WGS84 = CRS.from_epsg(4326)
TARGET = CRS.from_epsg(config.TARGET_EPSG)
FILE_PATTERN = re.compile(r"VNP46A4\.A(\d{4})(\d{3})\.(h(\d{2})v(\d{2}))\.")


# ---------------------------------------------------------------------------
# Reading one tile
# ---------------------------------------------------------------------------
def find_datasets(h5: h5py.File) -> dict[str, h5py.Dataset]:
    """Map dataset base names to datasets, wherever they sit in the file."""
    found: dict[str, h5py.Dataset] = {}

    def visit(name, obj):
        if isinstance(obj, h5py.Dataset):
            found.setdefault(name.split("/")[-1], obj)

    h5.visititems(visit)
    return found


def attr_number(ds: h5py.Dataset, *names: str):
    for name in names:
        if name in ds.attrs:
            value = np.asarray(ds.attrs[name]).ravel()
            if value.size:
                return float(value[0])
    return None


def read_tile(path: Path) -> tuple[np.ndarray, float, float, float]:
    """Return (radiance array with NaN for no data, west lon, north lat, pixel size in degrees)."""
    match = FILE_PATTERN.search(path.name)
    if not match:
        raise ValueError(f"Not a VNP46A4 file name: {path.name}")
    h, v = int(match.group(4)), int(match.group(5))

    with h5py.File(path, "r") as h5:
        datasets = find_datasets(h5)
        if config.LAYER not in datasets:
            raise KeyError(f"{path.name} has no layer named {config.LAYER}")
        ds = datasets[config.LAYER]
        raw = ds[()]
        fill = attr_number(ds, "_FillValue", "fill_value", "FillValue")
        scale = attr_number(ds, "scale_factor") or 1.0
        offset = attr_number(ds, "add_offset") or 0.0
        lat = datasets.get("lat", datasets.get("Lat"))
        lon = datasets.get("lon", datasets.get("Lon"))
        lat_values = lat[()] if lat is not None else None
        lon_values = lon[()] if lon is not None else None

    data = raw.astype("float64")
    bad = np.zeros(data.shape, dtype=bool)
    if fill is not None:
        bad |= np.isclose(data, fill)
    # v2.0 floats use -999.9 for no data; v1.0 integers used 65535.
    bad |= np.isclose(data, -999.9) | (data < 0)
    if raw.dtype.kind == "u":
        bad |= data == np.iinfo(raw.dtype).max
    data = data * scale + offset
    data[bad] = np.nan

    rows, cols = data.shape
    pixel = config.TILE_DEG / cols
    west = -180.0 + h * config.TILE_DEG
    north = 90.0 - v * config.TILE_DEG

    # Cross-check the tile-number position against the file's own lat/lon arrays.
    if lon_values is not None and lat_values is not None:
        lon_first = float(np.asarray(lon_values).ravel()[0])
        lat_first = float(np.asarray(lat_values).ravel()[0])
        if abs(lon_first - (west + pixel / 2)) > pixel or abs(lat_first - (north - pixel / 2)) > pixel:
            print(
                f"  WARNING: {path.name}: lat/lon arrays start at ({lat_first:.4f}, {lon_first:.4f}), "
                f"expected about ({north - pixel / 2:.4f}, {west + pixel / 2:.4f}). Using the arrays."
            )
            west = lon_first - pixel / 2
            north = lat_first + pixel / 2
    return data.astype("float32"), west, north, pixel


# ---------------------------------------------------------------------------
# Mosaicking one year
# ---------------------------------------------------------------------------
def mosaic(paths: list[Path]):
    tiles = [read_tile(p) for p in paths]
    pixel = tiles[0][3]
    west = min(t[1] for t in tiles)
    north = max(t[2] for t in tiles)
    east = max(t[1] + t[0].shape[1] * pixel for t in tiles)
    south = min(t[2] - t[0].shape[0] * pixel for t in tiles)
    width = int(round((east - west) / pixel))
    height = int(round((north - south) / pixel))
    out = np.full((height, width), np.nan, dtype="float32")
    for data, t_west, t_north, _ in tiles:
        col = int(round((t_west - west) / pixel))
        row = int(round((north - t_north) / pixel))
        out[row:row + data.shape[0], col:col + data.shape[1]] = data
    return out, from_origin(west, north, pixel, pixel)


# ---------------------------------------------------------------------------
# Cutting a city box in EPSG 5070
# ---------------------------------------------------------------------------
def city_center(code: str) -> tuple[float, float]:
    city = config.CITIES[code]
    xs, ys = warp_points(WGS84, TARGET, [city["lon"]], [city["lat"]])
    return xs[0], ys[0]


def city_grid(code: str, cell: float):
    cx, cy = city_center(code)
    half = config.BOX_HALF_KM * 1000
    x0 = math.floor((cx - half) / cell) * cell
    y1 = math.ceil((cy + half) / cell) * cell
    width = int(math.ceil((cx + half - x0) / cell))
    height = int(math.ceil((y1 - (cy - half)) / cell))
    return from_origin(x0, y1, cell, cell), width, height


def cut_city(mosaic_data, mosaic_transform, code: str, cell: float) -> tuple[np.ndarray, object]:
    dst_transform, width, height = city_grid(code, cell)
    dst = np.full((height, width), np.nan, dtype="float32")
    reproject(
        source=mosaic_data,
        destination=dst,
        src_transform=mosaic_transform,
        src_crs=WGS84,
        src_nodata=np.nan,
        dst_transform=dst_transform,
        dst_crs=TARGET,
        dst_nodata=np.nan,
        resampling=Resampling.nearest,  # keep the satellite's own values; no smoothing
    )
    return dst, dst_transform


# ---------------------------------------------------------------------------
# Writing outputs
# ---------------------------------------------------------------------------
def write_geotiff(path: Path, data: np.ndarray, transform) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    out = np.where(np.isnan(data), config.NODATA, data).astype("float32")
    profile = {
        "driver": "GTiff", "dtype": "float32", "count": 1,
        "height": out.shape[0], "width": out.shape[1],
        "crs": TARGET, "transform": transform, "nodata": config.NODATA,
        "compress": "deflate", "tiled": True, "blockxsize": 256, "blockysize": 256,
    }
    with rasterio.open(path, "w", **profile) as dst:
        dst.write(out, 1)
        dst.update_tags(1, units="nW cm-2 sr-1", source="NASA Black Marble VNP46A4 v2.0, " + config.LAYER)


def write_netcdf(path: Path, code: str, years: list[int], stack: list[np.ndarray], transform) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    height, width = stack[0].shape
    cell = transform.a
    x = transform.c + cell * (np.arange(width) + 0.5)
    y = transform.f - cell * (np.arange(height) + 0.5)
    epoch = date(1970, 1, 1)

    with Dataset(path, "w", format="NETCDF4") as nc:
        nc.title = f"Black Marble yearly night lights, {config.CITIES[code]['name']}, {years[0]}-{years[-1]}"
        nc.source = "NASA VNP46A4 v2.0 (LAADS collection 5200), layer " + config.LAYER
        nc.Conventions = "CF-1.8"
        nc.createDimension("time", len(years))
        nc.createDimension("y", height)
        nc.createDimension("x", width)

        t = nc.createVariable("time", "f8", ("time",))
        t.units = "days since 1970-01-01 00:00:00"
        t.calendar = "standard"
        t.standard_name = "time"
        t.axis = "T"
        t[:] = [(date(year, 1, 1) - epoch).days for year in years]

        xv = nc.createVariable("x", "f8", ("x",))
        xv.standard_name = "projection_x_coordinate"
        xv.units = "m"
        xv.axis = "X"
        xv[:] = x
        yv = nc.createVariable("y", "f8", ("y",))
        yv.standard_name = "projection_y_coordinate"
        yv.units = "m"
        yv.axis = "Y"
        yv[:] = y

        crs = nc.createVariable("spatial_ref", "i4")
        crs.grid_mapping_name = "albers_conical_equal_area"
        crs.crs_wkt = TARGET.to_wkt()
        crs.spatial_ref = TARGET.to_wkt()
        crs.esri_pe_string = TARGET.to_wkt(version=WktVersion.WKT1_ESRI)
        crs.epsg_code = f"EPSG:{config.TARGET_EPSG}"
        crs.GeoTransform = " ".join(str(v) for v in transform.to_gdal())

        rad = nc.createVariable(
            "radiance", "f4", ("time", "y", "x"), zlib=True, complevel=4, fill_value=np.float32(config.NODATA)
        )
        rad.units = "nW cm-2 sr-1"
        rad.long_name = "Annual snow-free night radiance (all angles)"
        rad.grid_mapping = "spatial_ref"
        for i, data in enumerate(stack):
            rad[i, :, :] = np.where(np.isnan(data), config.NODATA, data).astype("float32")


def ring_means(code: str, data: np.ndarray, transform) -> dict[str, tuple[float, int]]:
    cx, cy = city_center(code)
    rows, cols = np.indices(data.shape)
    xs = transform.c + transform.a * (cols + 0.5)
    ys = transform.f + transform.e * (rows + 0.5)
    dist_km = np.hypot(xs - cx, ys - cy) / 1000
    out = {}
    for ring, (inner, outer) in config.RINGS_KM.items():
        mask = (dist_km >= inner) & (dist_km < outer) & ~np.isnan(data)
        out[ring] = (float(data[mask].mean()) if mask.any() else float("nan"), int(mask.sum()))
    return out


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def collect_files() -> dict[int, list[Path]]:
    by_year: dict[int, list[Path]] = defaultdict(list)
    for path in sorted(config.RAW_DIR.rglob("VNP46A4.A*.h5")):
        match = FILE_PATTERN.search(path.name)
        if match and match.group(3) in config.TILES and int(match.group(1)) in config.YEARS:
            by_year[int(match.group(1))].append(path)
    return by_year


def main() -> None:
    by_year = collect_files()
    if not by_year:
        sys.exit(f"No VNP46A4 .h5 files found under {config.RAW_DIR}. Run download_blackmarble.py first.")
    years = [y for y in config.YEARS if y in by_year]
    for year in config.YEARS:
        tiles = sorted(FILE_PATTERN.search(p.name).group(3) for p in by_year.get(year, []))
        missing = [t for t in config.TILES if t not in tiles]
        if missing:
            print(f"WARNING: {year} is missing tiles {missing}; affected areas will be NoData.")

    nc_stacks: dict[str, list[np.ndarray]] = defaultdict(list)
    nc_transforms = {}
    summary_rows = []

    for year in years:
        print(f"{year}: mosaicking {len(by_year[year])} tiles")
        data, transform = mosaic(by_year[year])
        for code in config.CITIES:
            fine, fine_tf = cut_city(data, transform, code, config.TIF_CELL_M)
            empty = float(np.isnan(fine).mean())
            if empty > 0.01:
                print(f"  WARNING: {code} {year}: {empty:.0%} of the box is NoData (missing tile or ocean fill).")
            write_geotiff(config.GEOTIFF_DIR / f"Rad_{code}_{year}.tif", fine, fine_tf)

            coarse, coarse_tf = cut_city(data, transform, code, config.NC_CELL_M)
            nc_stacks[code].append(coarse)
            nc_transforms[code] = coarse_tf

            for ring, (mean, cells) in ring_means(code, fine, fine_tf).items():
                summary_rows.append([code, year, ring, round(mean, 3), cells])
            print(f"  {code}: core mean {summary_rows[-3][3]} nW/cm2/sr")

    for code, stack in nc_stacks.items():
        path = config.NETCDF_DIR / f"Rad_{code}.nc"
        write_netcdf(path, code, years, stack, nc_transforms[code])
        print(f"wrote {path.relative_to(config.REPO_DIR)}")

    summary_path = config.OUT_DIR / "ring_summary.csv"
    with open(summary_path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["City", "Year", "Ring", "MeanRadiance", "Cells100m"])
        writer.writerows(summary_rows)
    print(f"wrote {summary_path.relative_to(config.REPO_DIR)}")
    print(f"\nDone: {len(years)} years x {len(config.CITIES)} cities. Outputs are in {config.OUT_DIR}")


if __name__ == "__main__":
    main()

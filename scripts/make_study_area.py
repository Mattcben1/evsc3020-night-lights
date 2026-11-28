"""Build the study-area layers: city hall points and land-clipped distance rings.

Usage (from the repo folder):  python scripts/make_study_area.py

Writes to data/study_area/, in NAD 1983 Conus Albers (EPSG 5070):
    city_halls.shp   4 points: City (BOS/RIC/RAL/CHS), CityName
    rings_land.shp   12 polygons: City, CityName, Zone (Core/Suburb/Outer),
                     InnerKm, OuterKm, LandKm2. Water is removed using the Census
                     cartographic state boundaries, which follow the shoreline.

These match the rings the guide builds by hand with Multiple Ring Buffer and
Pairwise Clip, so the group can use them directly or check their own against them.
"""

from __future__ import annotations

import geopandas as gpd
from shapely.geometry import Point

import config


def main() -> None:
    config.STUDY_DIR.mkdir(parents=True, exist_ok=True)

    halls = gpd.GeoDataFrame(
        {"City": list(config.CITIES), "CityName": [c["name"] for c in config.CITIES.values()]},
        geometry=[Point(c["lon"], c["lat"]) for c in config.CITIES.values()],
        crs=4326,
    ).to_crs(config.TARGET_EPSG)

    states = gpd.read_file(f"zip://{config.BOUNDARY_ZIP}")
    land = states.to_crs(config.TARGET_EPSG).union_all()

    rows = []
    for _, hall in halls.iterrows():
        for zone, (inner, outer) in config.RINGS_KM.items():
            ring = hall.geometry.buffer(outer * 1000, 256)
            if inner > 0:
                ring = ring.difference(hall.geometry.buffer(inner * 1000, 256))
            ring_land = ring.intersection(land)
            rows.append({
                "City": hall.City, "CityName": hall.CityName, "Zone": zone,
                "InnerKm": inner, "OuterKm": outer,
                "LandKm2": round(ring_land.area / 1e6, 1),
                "geometry": ring_land,
            })
    rings = gpd.GeoDataFrame(rows, crs=config.TARGET_EPSG)

    halls.to_file(config.STUDY_DIR / "city_halls.shp")
    rings.to_file(config.STUDY_DIR / "rings_land.shp")
    print(rings.drop(columns="geometry").to_string(index=False))
    print(f"\nwrote {config.STUDY_DIR / 'city_halls.shp'} and rings_land.shp")


if __name__ == "__main__":
    main()

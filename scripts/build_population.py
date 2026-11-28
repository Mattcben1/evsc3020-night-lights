"""Make the tract population table from your own NHGIS extract.

NHGIS data can't be posted in this public repo, so each person downloads their own:
  NHGIS Data Finder -> Time Series Tables -> CL8 Total Population (Standardized to 2010),
  Census Tract level, years 2010 and 2020, layout "Time varies by column".
Unzip it into data/population/ (any subfolder), then run:

    python scripts/build_population.py

Writes (both git-ignored):
    data/population/pop_tracts_2010geo.csv   GISJOIN, GEOID, State, County, Pop2010, Pop2020
                                             for MA, VA, NC and SC tracts (2010 boundaries)
    data/population/metro_population.csv     2010 and 2020 population of the four metro areas,
                                             if the extract includes the CBSA file
"""

from __future__ import annotations

import sys

import pandas as pd

import config

METRO_CODES = {"BOS": "14460", "RIC": "40060", "RAL": "39580", "CHS": "16700"}


def find(pattern: str):
    matches = sorted(config.POP_DIR.rglob(pattern))
    return matches[0] if matches else None


def main() -> None:
    tract_csv = find("*_ts_geog2010_tract.csv")
    if tract_csv is None:
        sys.exit(f"No NHGIS tract file (*_ts_geog2010_tract.csv) under {config.POP_DIR}. See the docstring.")

    tracts = pd.read_csv(tract_csv, dtype=str, encoding="latin1")
    tracts = tracts[tracts["STATEA"].isin(config.STATE_FIPS)]
    out = pd.DataFrame({
        "GISJOIN": tracts["GISJOIN"],
        "GEOID": tracts["STATEA"] + tracts["COUNTYA"] + tracts["TRACTA"],
        "State": tracts["STATEA"].map(config.STATE_FIPS),
        "County": tracts["COUNTY"],
        "Pop2010": pd.to_numeric(tracts["CL8AA2010"]),
        "Pop2020": pd.to_numeric(tracts["CL8AA2020"]).round(1),
    })
    path = config.POP_DIR / "pop_tracts_2010geo.csv"
    out.to_csv(path, index=False)
    print(f"wrote {path}  ({len(out)} tracts)")
    print(out.groupby("State")[["Pop2010", "Pop2020"]].sum().round(0).to_string())

    cbsa_csv = find("*_ts_geog2010_cbsa.csv")
    if cbsa_csv is not None:
        cbsa = pd.read_csv(cbsa_csv, dtype={"CBSAA": str}, encoding="latin1")
        rows = []
        for code, cbsa_code in METRO_CODES.items():
            row = cbsa[cbsa["CBSAA"] == cbsa_code].iloc[0]
            rows.append({
                "City": code, "Metro": row["CBSA"],
                "Pop2010": int(row["CL8AA2010"]), "Pop2020": round(float(row["CL8AA2020"])),
                "GrowthPct": round((float(row["CL8AA2020"]) / float(row["CL8AA2010"]) - 1) * 100, 1),
            })
        metro = pd.DataFrame(rows)
        metro_path = config.POP_DIR / "metro_population.csv"
        metro.to_csv(metro_path, index=False)
        print(f"\nwrote {metro_path}")
        print(metro.to_string(index=False))


if __name__ == "__main__":
    main()

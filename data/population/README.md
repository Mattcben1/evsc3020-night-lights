# Population data (download your own copy)

NHGIS data can't be posted in this public repo, so each person downloads it (free):

1. Open the [NHGIS Data Finder](https://data2.nhgis.org/main) and make a free account.
2. Filters: Geographic Levels = **Census Tract**; Years = **2010, 2020**; Topics = **Total Population**.
3. **Time Series Tables** tab: add **CL8 · Total Population** (Geographic integration: *Standardized to 2010*).
   Not A00, which is not standardized.
4. Data Options: layout **Time varies by column**. Submit; NHGIS emails when it's ready.
5. Unzip the extract into this folder, then from the repo folder run:

```bash
python scripts/build_population.py
```

That writes `pop_tracts_2010geo.csv` (MA, VA, NC, SC tracts: `GISJOIN`, `GEOID`, `Pop2010`, `Pop2020`)
and, if your extract includes metro areas, `metro_population.csv`. Both stay on your computer.

Cite as: IPUMS NHGIS, University of Minnesota, www.nhgis.org

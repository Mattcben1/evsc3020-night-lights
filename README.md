# EVSC 3020 night lights: Black Marble download and processing

Downloads NASA Black Marble yearly night-light tiles (VNP46A4, version 2.0) for
2012–2021 and turns them into files ArcGIS Pro can use for the
"People or Pavement?" project: Boston, Richmond, Raleigh and Charleston.

| Script | What it does |
| --- | --- |
| `download_blackmarble.py` | Gets the 30 `.h5` files (3 tiles × 10 years) from NASA LAADS with your Earthdata token |
| `process_blackmarble.py` | Builds one GeoTIFF per city per year (100 m), one time-enabled netCDF per city (500 m), and `ring_summary.csv` |
| `make_led_chart.py` | Draws `outputs/LED_timing_check.png`: core vs suburb brightness per city with LED conversion windows |
| `tests/smoke_test.py` | Offline self-test on fake tiles; no token or internet needed |
| `config.py` | Cities, years, tiles, ring sizes and cell sizes, all in one place |

## 1. One-time setup (Windows PowerShell)

Keep the repo **outside OneDrive** (for example `C:\GIS`).

```powershell
cd C:\GIS
git clone https://github.com/<your-username>/evsc3020-night-lights.git
cd evsc3020-night-lights

py -m venv .venv
.\.venv\Scripts\Activate.ps1        # if blocked: Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
pip install -r requirements.txt

python tests\smoke_test.py           # should end with ALL CHECKS PASSED
```

### Linux, WSL or macOS (bash/zsh)

```bash
cd ~
git clone https://github.com/Mattcben1/evsc3020-night-lights.git
cd evsc3020-night-lights
python3 -m venv .venv               # if "ensurepip is not available": sudo apt install python3.12-venv
source .venv/bin/activate
pip install -r requirements.txt
python tests/smoke_test.py
cp .env.example .env && nano .env   # paste the token, Ctrl+O, Enter, Ctrl+X
```

On WSL, ArcGIS Pro (Windows) reads your C: drive at `/mnt/c`. After processing, copy the
results there: `mkdir -p /mnt/c/GIS/FinalProject && cp -r outputs /mnt/c/GIS/FinalProject/nightlights`.

## 2. Add your Earthdata token

1. Log in at <https://urs.earthdata.nasa.gov> and choose **Generate Token**.
2. Copy `.env.example` to `.env` (`copy .env.example .env` in PowerShell).
3. Open `.env` and paste the token after `EARTHDATA_TOKEN=`.

`.env` is listed in `.gitignore`, so the token never goes to GitHub. Tokens
expire after a couple of months; generate a new one if downloads start failing
with "Access denied".

## 3. Download

```powershell
python download_blackmarble.py --dry-run   # lists the 30 files and their sizes
python download_blackmarble.py             # downloads into data\raw\<year>\
python download_blackmarble.py --check     # reports anything still missing
```

The download can be stopped and rerun; files already complete are skipped.

## 4. Process

```powershell
python process_blackmarble.py
python make_led_chart.py          # optional: LED timing check chart
```

Outputs, all in NAD 1983 Conus Albers (EPSG 5070), radiance in nW/cm²/sr, NoData = -9999:

| File | Use in ArcGIS Pro |
| --- | --- |
| `outputs\geotiff\Rad_<CITY>_<YEAR>.tif` | Zonal Statistics as Table on `Study_Tracts` (2012 and 2021) |
| `outputs\netcdf\Rad_<CITY>.nc` | Make Multidimensional Raster Layer (variable `radiance`) → Create Space Time Cube From Multidimensional Raster Layer → Emerging Hot Spot Analysis; also Zonal Statistics with *Process as multidimensional* for the LED check |
| `outputs\ring_summary.csv` | Quick first look at yearly mean brightness by ring (simple circles around city hall, not land-clipped) |

Copy the `outputs` folder into the group's project folder; it is git-ignored, so
share it through the group drive rather than GitHub.

## Notes

- Layer used: `AllAngle_Composite_Snow_Free` (snow-free annual composite, all view angles).
- Cells are resampled with nearest neighbour, so values are the satellite's own; the 100 m
  GeoTIFFs simply split each ~460 m pixel into smaller cells.
- Each city box is ±50 km around city hall, wider than the 40 km outer ring. ArcGIS Pro
  trims to the real, land-clipped rings.
- To change cities, years or ring sizes, edit `config.py` and rerun both scripts.

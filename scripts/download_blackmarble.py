"""Download NASA Black Marble yearly night lights (VNP46A4) for the study tiles.

Usage (from the repo folder):
    python scripts/download_blackmarble.py            # download whatever is missing
    python scripts/download_blackmarble.py --dry-run  # only list what would be downloaded
    python scripts/download_blackmarble.py --check    # only report which files are present

Needs an Earthdata token in a .env file (see .env.example) or in the
EARTHDATA_TOKEN environment variable. The token is sent only to NASA's
LAADS server and is never printed.
"""

from __future__ import annotations

import argparse
import os
import re
import sys
import time
from pathlib import Path

import requests

import config

TIMEOUT = 120
RETRIES = 3


# ---------------------------------------------------------------------------
# Token handling
# ---------------------------------------------------------------------------
def load_token() -> str:
    """Read the Earthdata token from the environment or from .env in the repo."""
    token = os.environ.get("EARTHDATA_TOKEN", "").strip()
    env_file = config.REPO_DIR / ".env"
    if not token and env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line.startswith("EARTHDATA_TOKEN="):
                token = line.split("=", 1)[1].strip().strip('"').strip("'")
    if not token or token == "paste-your-token-here":
        sys.exit(
            "No Earthdata token found.\n"
            "  1. Log in at https://urs.earthdata.nasa.gov and choose 'Generate Token'.\n"
            "  2. Copy .env.example to .env and paste the token after EARTHDATA_TOKEN=\n"
        )
    return token


def make_session(token: str) -> requests.Session:
    session = requests.Session()
    session.headers.update({"Authorization": f"Bearer {token}"})
    return session


# ---------------------------------------------------------------------------
# Listing the LAADS archive
# ---------------------------------------------------------------------------
def parse_listing(payload) -> list[dict]:
    """LAADS returns either {"content": [...]} or a bare list; accept both."""
    if isinstance(payload, dict):
        payload = payload.get("content", [])
    entries = []
    for item in payload:
        if isinstance(item, dict) and "name" in item:
            entries.append(item)
    return entries


def is_directory(entry: dict) -> bool:
    # In LAADS listings, folders (like "001") have size 0 and no file extension.
    name = str(entry["name"])
    return int(entry.get("size", 0) or 0) == 0 and "." not in name


def list_dir(session: requests.Session, url: str) -> list[dict]:
    response = get_with_retries(session, url.rstrip("/") + ".json")
    content_type = response.headers.get("Content-Type", "")
    if "json" not in content_type:
        raise RuntimeError(
            f"Expected a JSON listing from {url} but got '{content_type}'. "
            "This usually means the token is missing, expired or mistyped."
        )
    return parse_listing(response.json())


def tile_of(filename: str) -> str | None:
    match = re.search(r"\.(h\d{2}v\d{2})\.", filename)
    return match.group(1) if match else None


def find_year_files(session: requests.Session, year: int) -> list[tuple[str, str, int]]:
    """Return (url, filename, size) for every wanted tile in one year's folder."""
    year_url = f"{config.LAADS_BASE}/{year}"
    found = []
    entries = list_dir(session, year_url)
    # Yearly products sit in a day-of-year subfolder (normally "001").
    folders = [e for e in entries if is_directory(e)]
    files = [(year_url, e) for e in entries if not is_directory(e)]
    for folder in folders:
        sub_url = f"{year_url}/{folder['name']}"
        files += [(sub_url, e) for e in list_dir(session, sub_url) if not is_directory(e)]
    for parent_url, entry in files:
        name = str(entry["name"])
        if name.endswith(".h5") and tile_of(name) in config.TILES:
            found.append((f"{parent_url}/{name}", name, int(entry.get("size", 0) or 0)))
    return found


# ---------------------------------------------------------------------------
# Downloading
# ---------------------------------------------------------------------------
def get_with_retries(session: requests.Session, url: str, stream: bool = False) -> requests.Response:
    last_error = None
    for attempt in range(1, RETRIES + 1):
        try:
            response = session.get(url, timeout=TIMEOUT, stream=stream, allow_redirects=True)
            if response.status_code in (401, 403):
                raise RuntimeError(
                    f"Access denied ({response.status_code}) for {url}. "
                    "Check that your Earthdata token is current (tokens expire after 60-90 days)."
                )
            response.raise_for_status()
            return response
        except RuntimeError:
            raise
        except requests.RequestException as error:
            last_error = error
            wait = 5 * attempt
            print(f"    network problem ({error.__class__.__name__}); retrying in {wait} s ...")
            time.sleep(wait)
    raise RuntimeError(f"Gave up on {url}: {last_error}")


def download(session: requests.Session, url: str, dest: Path, expected_size: int) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    partial = dest.with_suffix(dest.suffix + ".part")
    response = get_with_retries(session, url, stream=True)
    content_type = response.headers.get("Content-Type", "")
    if "html" in content_type:
        raise RuntimeError(
            f"Got a web page instead of a data file for {dest.name}. "
            "The token is probably not being accepted."
        )
    written = 0
    with open(partial, "wb") as handle:
        for chunk in response.iter_content(chunk_size=1 << 20):
            handle.write(chunk)
            written += len(chunk)
    if expected_size and written != expected_size:
        raise RuntimeError(f"{dest.name}: got {written} bytes, expected {expected_size}.")
    partial.replace(dest)


def local_files() -> dict[tuple[int, str], Path]:
    present = {}
    for path in config.RAW_DIR.glob("*/*.h5"):
        match = re.search(r"\.A(\d{4})\d{3}\.(h\d{2}v\d{2})\.", path.name)
        if match:
            present[(int(match.group(1)), match.group(2))] = path
    return present


def report() -> int:
    present = local_files()
    missing = [(y, t) for y in config.YEARS for t in config.TILES if (y, t) not in present]
    total = len(config.YEARS) * len(config.TILES)
    print(f"\n{total - len(missing)} of {total} files present in {config.RAW_DIR}")
    for year, tile in missing:
        print(f"  missing: {year} {tile}")
    return len(missing)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dry-run", action="store_true", help="list files without downloading")
    parser.add_argument("--check", action="store_true", help="only report what is already downloaded")
    args = parser.parse_args()

    if args.check:
        sys.exit(1 if report() else 0)

    session = make_session(load_token())
    for year in config.YEARS:
        print(f"{year}: listing {config.LAADS_BASE}/{year}/")
        files = find_year_files(session, year)
        tiles_found = sorted(tile_of(name) for _, name, _ in files)
        for tile in config.TILES:
            if tile not in tiles_found:
                print(f"    WARNING: no {tile} file listed for {year}")
        for url, name, size in files:
            dest = config.RAW_DIR / str(year) / name
            if dest.exists() and (not size or dest.stat().st_size == size):
                print(f"    have      {name}")
                continue
            if args.dry_run:
                print(f"    would get {name}  ({size / 1e6:.1f} MB)")
                continue
            print(f"    getting   {name}  ({size / 1e6:.1f} MB)")
            download(session, url, dest, size)

    if not args.dry_run:
        missing = report()
        if missing:
            sys.exit("Some files are missing; run the script again to retry.")
        print("All files downloaded. Next: python scripts/process_blackmarble.py")


if __name__ == "__main__":
    try:
        main()
    except RuntimeError as error:
        sys.exit(f"\nERROR: {error}")

#!/usr/bin/env python3
"""Put WWARA's repeater list in data/, from their nightly zip file.

    python src/fetch_wwara.py                     download the current zip
    python src/fetch_wwara.py DataBaseExtract.zip use a zip you already have
    python src/fetch_wwara.py WWARA-rptrlist-20261225.csv

WWARA's files are copyrighted. data/wwara/ and dist/ are ignored by git; keep them that way
unless WWARA gives written permission to republish.
"""
import io
import re
import sys
import urllib.request
import zipfile
from pathlib import Path

URL = "https://www.wwara.org/DataBaseExtract.zip"
OUT = Path(__file__).resolve().parent.parent / "data" / "wwara"
LIST = re.compile(r"WWARA-rptrlist-(\d{8})\.csv$")


def main():
    files = {}
    if len(sys.argv) > 1 and sys.argv[1].lower().endswith(".csv"):
        src = Path(sys.argv[1]).expanduser()
        files[src.name] = src.read_bytes()
    else:
        if len(sys.argv) > 1:
            blob = Path(sys.argv[1]).expanduser().read_bytes()
        else:
            req = urllib.request.Request(URL, headers={"User-Agent": "western-wa-repeater-map"})
            with urllib.request.urlopen(req, timeout=60) as resp:
                blob = resp.read()
        with zipfile.ZipFile(io.BytesIO(blob)) as z:
            for name in z.namelist():
                base = Path(name).name  # drop any folders inside the zip
                if LIST.match(base) or base == "copyright.txt":
                    files[base] = z.read(name)
    lists = [n for n in files if LIST.match(n)]
    if len(lists) != 1:
        sys.exit(f"Expected one WWARA-rptrlist-DATE.csv, found {len(lists)}. Nothing was written.")
    OUT.mkdir(parents=True, exist_ok=True)
    for name, body in files.items():
        (OUT / name).write_bytes(body)
    print("Saved", lists[0], "in data/wwara/")


if __name__ == "__main__":
    main()

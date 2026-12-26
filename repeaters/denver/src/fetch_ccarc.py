#!/usr/bin/env python3
"""Download CCARC's public repeater list into data/repeaters.csv.

    python src/fetch_ccarc.py              download the live list
    python src/fetch_ccarc.py saved.html   parse a page saved from a browser
"""
import csv
import datetime
import sys
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

URL = "https://coordination.ccarc.net/cgi-bin/ccarc/fcpub?OPT=LIST"
DATA = Path(__file__).resolve().parent.parent / "data"
COLUMNS = ["cid", "call", "output", "input", "location", "status", "type", "mode", "access", "updated"]
MIN_ROWS = 300  # a much shorter list means the page changed or was cut off


class Rows(HTMLParser):
    """Collect the text of every table row."""

    def __init__(self):
        super().__init__()
        self.rows, self.row, self.cell = [], None, None

    def end_cell(self):
        if self.cell is not None and self.row is not None:
            self.row.append(" ".join("".join(self.cell).split()))
        self.cell = None

    def end_row(self):
        self.end_cell()
        if self.row:
            self.rows.append(self.row)
        self.row = None

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.end_row()
            self.row = []
        elif tag in ("td", "th"):
            self.end_cell()
            self.cell = []

    def handle_endtag(self, tag):
        if tag in ("td", "th"):
            self.end_cell()
        elif tag in ("tr", "table"):
            self.end_row()

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)


def parse(html):
    p = Rows()
    p.feed(html)
    p.end_row()
    return [r for r in p.rows if len(r) == len(COLUMNS) and r[0].isdigit()]


def main():
    if len(sys.argv) > 1:
        html = Path(sys.argv[1]).read_text(encoding="utf-8", errors="replace")
    else:
        with urllib.request.urlopen(URL, timeout=60) as resp:
            html = resp.read().decode(resp.headers.get_content_charset() or "utf-8", errors="replace")
    rows = parse(html)
    if len(rows) < MIN_ROWS:
        sys.exit(f"Only {len(rows)} repeaters found; the page may have changed. Nothing was written.")
    rows.sort(key=lambda r: int(r[0]))
    with open(DATA / "repeaters.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(COLUMNS)
        w.writerows(rows)
    (DATA / "snapshot_date.txt").write_text(datetime.date.today().isoformat() + "\n")
    print(f"{len(rows)} repeaters written to data/repeaters.csv")


if __name__ == "__main__":
    main()

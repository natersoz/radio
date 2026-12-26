#!/usr/bin/env python3
"""Build dist/index.html and dist/western-wa-repeaters.kml from the newest list in data/wwara/."""
import csv
import datetime
import json
import math
import sys
from html import escape
from pathlib import Path

import geonamescache

ROOT = Path(__file__).resolve().parent.parent
DATA, DIST = ROOT / "data", ROOT / "dist"
DOUBT_MILES = 30
WEST, SOUTH, EAST, NORTH = -125.6, 45.0, -120.0, 49.8
MODES = [("FM_WIDE", "FM"), ("FM_NARROW", "FM narrow"), ("FUSION", "Fusion"), ("DMR", "DMR"),
         ("DSTAR_DV", "D-STAR"), ("DSTAR_DD", "D-STAR data"), ("P25_PHASE_1", "P25"),
         ("P25_PHASE_2", "P25 phase 2"), ("NXDN_DIGITAL", "NXDN"), ("NXDN_MIXED", "NXDN mixed"),
         ("ATV", "ATV"), ("DATV", "Digital ATV")]


def access(r):
    """Everything a radio needs besides the frequencies."""
    out, tone_in, tone_out = [], r["CTCSS_IN"], r["CTCSS_OUT"]
    if tone_in:
        out.append(f"CTCSS {tone_in}" + (f" (output {tone_out})" if tone_out and tone_out != tone_in else ""))
    elif tone_out:
        out.append(f"No input tone (output {tone_out})")
    if r["DCS_CDCSS"]:
        out.append(f"DCS {r['DCS_CDCSS']}")
    if r["DMR_COLOR_CODE"]:
        out.append("Color " + r["DMR_COLOR_CODE"].upper().removeprefix("CC"))
    if r["P25_NAC"]:
        out.append(f"NAC {r['P25_NAC']}")
    if r["FUSION_DSQ"]:
        out.append(f"DSQ {r['FUSION_DSQ']}")
    if r["NXDN_RAN"]:
        out.append(f"RAN {r['NXDN_RAN']}")
    return ", ".join(out)


def miles(a, b):
    """Close enough for flagging; flat-earth distance at this latitude."""
    return 69.0 * math.hypot(a[0] - b[0], (a[1] - b[1]) * math.cos(math.radians(47.5)))


def flag_doubtful(sites):
    """Mark sites listed far from the town they name, or from every other site of that name.

    These are blurred at the owner's request or are typing errors. They are never moved.
    """
    towns = {t["name"].lower(): (t["latitude"], t["longitude"])
             for t in geonamescache.GeonamesCache(min_city_population=500).get_cities().values()
             if t["countrycode"] == "US" and t["admin1code"] == "WA"}
    for s in sites:
        here = (s[1], s[2])
        if s[0].lower() in towns:
            s.append(int(miles(here, towns[s[0].lower()]) > DOUBT_MILES))
        else:
            others = [miles(here, (o[1], o[2])) for o in sites if o is not s and o[0] == s[0]]
            s.append(int(bool(others) and min(others) > DOUBT_MILES))


def load():
    lists = sorted((DATA / "wwara").glob("WWARA-rptrlist-*.csv"))
    if not lists:
        sys.exit("No list in data/wwara/. Run src/fetch_wwara.py first.")
    src = lists[-1]
    day = datetime.datetime.strptime(src.stem[-8:], "%Y%m%d").date()
    lines = src.read_text(encoding="utf-8-sig").splitlines()
    if lines[0].startswith("DATA_SPEC_VERSION"):
        lines = lines[1:]
    sites, index, reps, skipped = [], {}, [], []
    for r in csv.DictReader(lines):
        r = {k: (v or "").strip() for k, v in r.items() if k}
        try:
            lat, lon = float(r["LATITUDE"]), float(r["LONGITUDE"])
        except ValueError:
            lat = lon = 0.0
        if not (SOUTH < lat < NORTH and WEST < lon < EAST):
            skipped.append(r)
            continue
        key = (round(lat, 4), round(lon, 4), r["CITY"])
        if key not in index:
            index[key] = len(sites)
            sites.append([r["CITY"], key[0], key[1], r["LOCALE"].title().replace("- ", ", ")])
        expires = r["EXPIRATION_DATE"]
        reps.append([r["CALL"], float(r["OUTPUT_FREQ"]), float(r["INPUT_FREQ"]),
                     ", ".join(label for col, label in MODES if r[col] == "Y"), access(r), expires,
                     int(bool(expires) and expires < day.isoformat()), index[key], r["SPONSOR"]])
    flag_doubtful(sites)
    return day, sites, reps, skipped


def build_page(day, sites, reps):
    towns = geonamescache.GeonamesCache(min_city_population=500).get_cities().values()
    cities = sorted(([t["name"], round(t["latitude"], 3), round(t["longitude"], 3), t["population"]]
                     for t in towns if WEST < t["longitude"] < EAST and SOUTH < t["latitude"] < NORTH
                     and t["countrycode"] in ("US", "CA")), key=lambda c: -c[3])
    data = {"reps": reps, "sites": sites, "cities": cities,
            "geo": json.loads((DATA / "geo.json").read_text()),
            "roads": json.loads((DATA / "roads.json").read_text())}
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    page = (ROOT / "src" / "page.html").read_text(encoding="utf-8")
    page = page.replace("__SNAPSHOT__", f"{day:%B} {day.day}, {day.year}").replace("/*DATA*/", blob)
    (DIST / "index.html").write_text(page, encoding="utf-8")


def build_kml(day, sites, reps):
    out = ['<?xml version="1.0" encoding="UTF-8"?>\n<kml xmlns="http://www.opengis.net/kml/2.2"><Document>'
           f"<name>Western WA repeaters (WWARA, {day.isoformat()})</name>"
           "<description>Data copyright WWARA. Not for redistribution without written permission.</description>"]
    for i, (name, lat, lon, area, doubt) in enumerate(sites):
        here = sorted((r for r in reps if r[7] == i), key=lambda r: r[1])
        lines = [f"{r[1]:.4f} (in {r[2]:.4f}) | {r[4] or 'no tone listed'} | {r[3] or 'mode not listed'} | {r[0]}"
                 + (f" | coordination expired {r[5]}" if r[6] else "") for r in here]
        body = "<br>".join(escape(x) for x in lines) + f"<br><br>{escape(area)}. " + ("LISTED POSITION IS FAR FROM THIS PLACE."
                                                             if doubt else "Some positions are deliberately inexact.")
        title = escape(name) + (f" ({len(here)})" if len(here) > 1 else "")
        out.append(f"<Placemark><name>{title}</name><description><![CDATA[{body}]]></description>"
                   f"<Point><coordinates>{lon},{lat},0</coordinates></Point></Placemark>")
    out.append("</Document></kml>\n")
    (DIST / "western-wa-repeaters.kml").write_text("\n".join(out), encoding="utf-8")


def main():
    DIST.mkdir(exist_ok=True)
    day, sites, reps, skipped = load()
    build_page(day, sites, reps)
    build_kml(day, sites, reps)
    print(f"{len(reps)} repeaters at {len(sites)} sites, list dated {day}; "
          f"{sum(r[6] for r in reps)} past their expiration date")
    for s in sites:
        if s[4]:
            print(f"  FLAGGED, listed far from its place name: {s[0]} at {s[1]}, {s[2]}")
    for r in skipped:
        print(f"  SKIPPED, coordinates outside the map: {r['CALL']} {r['OUTPUT_FREQ']} {r['CITY']}")


if __name__ == "__main__":
    main()

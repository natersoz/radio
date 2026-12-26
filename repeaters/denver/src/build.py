#!/usr/bin/env python3
"""Build dist/index.html and dist/colorado-repeaters.kml from the files in data/."""
import csv
import datetime
import json
import re
from html import escape
from pathlib import Path

import geonamescache

ROOT = Path(__file__).resolve().parent.parent
DATA, DIST = ROOT / "data", ROOT / "dist"
KIND_NOTE = {
    "town": "Pin is at the town, not the tower.",
    "site": "Pin is at the named site, approximate.",
    "exact": "Coordinates published by CCARC.",
    "guess": "Best guess at this location.",
}


def colorado_towns():
    cities = geonamescache.GeonamesCache(min_city_population=500).get_cities().values()
    return {c["name"].lower(): c for c in cities if c["countrycode"] == "US" and c["admin1code"] == "CO"}


def location_key(text, aliases):
    """'Fairplay, CO 80440' and 'Fairplay CO' both become 'fairplay'."""
    k = re.sub(r"[, ]*\b(CO|Colorado|COLORADO)?( \d{5})?$", "", text).strip(" ,").lower()
    return aliases.get(k, k)


def load(towns):
    gaz = json.loads((DATA / "places.json").read_text(encoding="utf-8"))
    places, index, reps, unknown = [], {}, [], {}
    with open(DATA / "repeaters.csv", newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        k = location_key(r["location"], gaz["aliases"])
        if k in gaz["unmappable"]:
            place = None
        elif k in gaz["places"]:
            g = gaz["places"][k]
            place = (g["label"], g["lat"], g["lon"], g["kind"])
        elif k in towns:
            t = towns[k]
            place = (t["name"], round(t["latitude"], 4), round(t["longitude"], 4), "town")
        else:
            unknown.setdefault(r["location"], []).append(r["cid"])
            place = None
        p = -1
        if place:
            if place[0] not in index:
                index[place[0]] = len(places)
                places.append(place)
            p = index[place[0]]
        flags = ("C" if r["type"] == "Closed" else "") + ("X" if "Off Air" in r["status"] else "")
        clean = lambda s: "" if s == "—" else s.replace(",", ", ")
        reps.append([int(r["cid"]), r["call"], float(r["output"]), float(r["input"]),
                     clean(r["mode"]), clean(r["access"]), flags, r["updated"], p])
    for name, lat, lon, _ in places:
        assert 36.9 < lat < 41.01 and -109.06 < lon < -102.04, f"{name} is outside Colorado"
    return reps, places, unknown


def build_page(reps, places, towns, day):
    shown = {p[0] for p in places}
    cities = sorted(([t["name"], round(t["latitude"], 3), round(t["longitude"], 3), t["population"]]
                     for t in towns.values() if t["name"] not in shown), key=lambda c: -c[3])
    geo = json.loads((DATA / "geo.json").read_text())
    geo.pop("names", None)
    data = {"reps": reps, "places": places, "geo": geo,
            "roads": json.loads((DATA / "roads.json").read_text()), "cities": cities}
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    page = (ROOT / "src" / "page.html").read_text(encoding="utf-8")
    page = page.replace("__SNAPSHOT__", f"{day:%B} {day.day}, {day.year}").replace("/*DATA*/", blob)
    (DIST / "index.html").write_text(page, encoding="utf-8")


def build_kml(reps, places, day):
    out = ['<?xml version="1.0" encoding="UTF-8"?>\n<kml xmlns="http://www.opengis.net/kml/2.2"><Document>'
           f"<name>Colorado repeaters (CCARC, {day.isoformat()})</name>"]
    for i, (name, lat, lon, kind) in enumerate(places):
        here = sorted((r for r in reps if r[8] == i), key=lambda r: r[2])
        lines = [f"{r[2]:.4f} (in {r[3]:.4f}) | {r[5] or 'no tone listed'} | {r[4] or 'mode not listed'} | {r[1]}"
                 + (" | OFF AIR" if "X" in r[6] else "") + (" | closed" if "C" in r[6] else "") for r in here]
        body = "<br>".join(escape(x) for x in lines) + "<br><br>" + KIND_NOTE[kind]
        out.append(f"<Placemark><name>{escape(name)} ({len(here)})</name><description><![CDATA[{body}]]></description>"
                   f"<Point><coordinates>{lon},{lat},0</coordinates></Point></Placemark>")
    out.append("</Document></kml>\n")
    (DIST / "colorado-repeaters.kml").write_text("\n".join(out), encoding="utf-8")


def main():
    DIST.mkdir(exist_ok=True)
    day = datetime.date.fromisoformat((DATA / "snapshot_date.txt").read_text().strip())
    towns = colorado_towns()
    reps, places, unknown = load(towns)
    build_page(reps, places, towns, day)
    build_kml(reps, places, day)
    print(f"{len(reps)} repeaters, {len(places)} places, {sum(r[8] < 0 for r in reps)} not mapped")
    for loc, cids in unknown.items():
        print(f"  NEW LOCATION, add to data/places.json: {loc!r} (CID {', '.join(cids)})")


if __name__ == "__main__":
    main()

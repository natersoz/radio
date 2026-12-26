#!/usr/bin/env python3
"""Rebuild the base map: data/roads.json and data/geo.json. Rarely needed.

Roads come from Natural Earth. The shoreline, lakes and islands are GSHHG full resolution,
read from the basemap-data-hires package file on PyPI (the package itself is not installed).
Downloads about 170 MB into data/raw/ (not kept in git).
Needs shapely, pyshp, Node.js and `npm install`.
"""
import json
import struct
import subprocess
import urllib.request
import zipfile
from pathlib import Path

import shapefile
from shapely.geometry import Polygon, box, shape
from shapely.ops import linemerge, unary_union

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
SHORE = "basemap_data_hires-2.0.0-py3-none-any.whl"
SHORE_INFO = "https://pypi.org/pypi/basemap-data-hires/2.0.0/json"
ROADS = "ne_10m_roads_north_america"
SOURCE = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/"
AREA = box(-125.6, 45.0, -120.0, 49.8)
SKIP = ("Unpaved", "Winter", "Track")
CLASS = {"Interstate": 0, "Federal": 1, "State": 2}


def get(name, folder):
    target = RAW / name
    if not target.exists():
        print("Downloading", name)
        urllib.request.urlretrieve(f"{SOURCE}{folder}/{name}", target)
    return target


def latlon(coords, digits):
    return [[round(y, digits), round(x, digits)] for x, y in coords]


def polygons(geom, tolerance, digits=4):
    """Leaflet-ready [outer ring, hole, ...] lists."""
    geom = geom.simplify(tolerance)
    return [[latlon(r.coords, digits) for r in (p.exterior, *p.interiors)]
            for p in getattr(geom, "geoms", [geom]) if p.geom_type == "Polygon" and not p.is_empty]


def shoreline():
    """Land with lakes cut out, and islands in lakes put back."""
    target = RAW / SHORE
    if not target.exists():
        print("Downloading", SHORE)
        with urllib.request.urlopen(SHORE_INFO) as resp:
            url = next(u["url"] for u in json.load(resp)["urls"] if u["filename"] == SHORE)
        urllib.request.urlretrieve(url, target)
    west, south, east, north = AREA.bounds
    levels = {1: [], 2: [], 3: []}
    with zipfile.ZipFile(target) as z:
        meta = z.read("mpl_toolkits/basemap_data/gshhsmeta_f.dat").decode().splitlines()
        blob = z.read("mpl_toolkits/basemap_data/gshhs_f.dat")
    for line in meta:
        # level, area in km2, points, south, north, start byte, byte count, id
        f = line.split()
        level, area, lo, hi = int(f[0]), float(f[1]), float(f[3]), float(f[4])
        if level not in levels or area < 0.3 or hi < south or lo > north:
            continue
        start, size = int(f[5]), int(f[6])
        v = struct.unpack(f"<{size // 4}f", blob[start:start + size])
        lons = [x - 360 if x > 180 else x for x in v[0::2]]
        if max(lons) < west or min(lons) > east:
            continue
        g = Polygon(zip(lons, v[1::2])).buffer(0).intersection(AREA)
        if not g.is_empty:
            levels[level].append(g)
    return unary_union(levels[1]).difference(unary_union(levels[2])).union(unary_union(levels[3]))


def roads():
    for ext in ("shp", "dbf"):
        get(f"{ROADS}.{ext}", "10m_cultural")
    reader = shapefile.Reader(str(RAW / ROADS))
    west, south, east, north = AREA.bounds
    groups = {}
    for i, sh in enumerate(reader.iterShapes()):
        b = sh.bbox
        if b[2] < west or b[0] > east or b[3] < south or b[1] > north:
            continue
        r = reader.record(i).as_dict()
        ferry = r["type"].startswith("Ferry")
        k = 4 if ferry else CLASS.get(r["class"], 3)
        if k == 3 and r["type"] in SKIP:
            continue
        label = "" if ferry else f"{r['prefix'] or ''} {r['number'] or ''}".strip()
        groups.setdefault((k, label), []).append(shape(sh.__geo_interface__).intersection(AREA))
    out = []
    for (k, label), parts in groups.items():
        g = unary_union(parts)
        if g.geom_type == "MultiLineString":
            g = linemerge(g)
        g = g.simplify(0.0008 if k < 2 else 0.0015)
        lines = [ln for ln in getattr(g, "geoms", [g])
                 if ln.geom_type == "LineString" and ln.length > (0.02 if k in (2, 3) else 0)]
        if lines:
            out.append([k, label, [latlon(ln.coords, 4) for ln in lines]])
    return out


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    road_list = roads()
    (ROOT / "data" / "roads.json").write_text(json.dumps(road_list, separators=(",", ":")))
    raw = subprocess.run(["node", str(ROOT / "src" / "states.js")], check=True, cwd=ROOT,
                         capture_output=True, text=True).stdout
    us = json.loads(raw)
    canada = [[49.0021, -122.7585], [49.0, -120.0]]
    geo = {"land": polygons(shoreline(), 0.0004),
           "counties": [latlon(ln, 4) for ln in us["counties"]],
           "borders": [latlon(ln, 4) for ln in us["borders"]] + [canada]}
    (ROOT / "data" / "geo.json").write_text(json.dumps(geo, separators=(",", ":")))
    print(len(road_list), "roads,", len(geo["land"]), "land areas,", sum(len(p) - 1 for p in geo["land"]), "lakes")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Rebuild the base map: data/roads.json and data/geo.json. Rarely needed.

Downloads about 80 MB of Natural Earth roads into data/raw/ (not kept in git).
Needs shapely, pyshp, Node.js and `npm install`.
"""
import json
import subprocess
import urllib.request
from pathlib import Path

import shapefile
from shapely.geometry import box, shape
from shapely.ops import linemerge, unary_union

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
NAME = "ne_10m_roads_north_america"
SOURCE = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/10m_cultural/"
AREA = box(-110.2, 36.3, -101, 41.7)  # Colorado plus a margin
SKIP = ("Unpaved", "Winter", "Ferry, all seasons", "Ferry, seasonal", "Track")
CLASS = {"Interstate": 0, "Federal": 1, "State": 2}


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    for ext in ("shp", "dbf"):
        target = RAW / f"{NAME}.{ext}"
        if not target.exists():
            print("Downloading", target.name)
            urllib.request.urlretrieve(SOURCE + target.name, target)
    reader = shapefile.Reader(str(RAW / NAME))
    west, south, east, north = AREA.bounds
    groups = {}
    for i, sh in enumerate(reader.iterShapes()):
        b = sh.bbox
        if b[2] < west or b[0] > east or b[3] < south or b[1] > north:
            continue
        r = reader.record(i).as_dict()
        k = CLASS.get(r["class"], 3)
        if k == 3 and r["type"] in SKIP:
            continue
        label = f"{r['prefix'] or ''} {r['number'] or ''}".strip()
        groups.setdefault((k, label), []).append(shape(sh.__geo_interface__).intersection(AREA))
    roads = []
    for (k, label), parts in groups.items():
        g = unary_union(parts)
        if g.geom_type == "MultiLineString":
            g = linemerge(g)
        g = g.simplify(0.0012 if k < 2 else 0.0025)
        lines = [ln for ln in getattr(g, "geoms", [g])
                 if ln.geom_type == "LineString" and ln.length > (0 if k < 2 else 0.03)]
        if lines:
            roads.append([k, label, [[[round(y, 4), round(x, 4)] for x, y in ln.coords] for ln in lines]])
    (ROOT / "data" / "roads.json").write_text(json.dumps(roads, separators=(",", ":")))
    subprocess.run(["node", str(ROOT / "src" / "counties.js")], check=True, cwd=ROOT)
    print(len(roads), "roads written")


if __name__ == "__main__":
    main()

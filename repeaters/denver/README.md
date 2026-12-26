# Colorado repeater map

**[Open the map](https://natersoz.github.io/radio/repeaters/denver/dist/)**

A map of the amateur radio repeaters coordinated by the
[Colorado Council of Amateur Radio Clubs](https://www.ccarc.net/) (CCARC).
It opens on Denver and covers the whole state.

CCARC publishes its [repeater list](https://coordination.ccarc.net/cgi-bin/ccarc/fcpub?OPT=LIST)
as a table with town names and no coordinates. This project places each entry on a map.

## Use it

- **[Web map](https://natersoz.github.io/radio/repeaters/denver/dist/)**: filter by band or mode, search by town, callsign or frequency, and
  click a pin for details.
- **[KML file](https://natersoz.github.io/radio/repeaters/denver/dist/colorado-repeaters.kml)**: download it, then import it into
  [Google My Maps](https://www.google.com/mymaps) or Google Earth.

Both are in `dist/`. You can also open `dist/index.html` from a local copy; it needs a
network connection to load Leaflet. GitHub Pages serves `main`, so the web map updates
when a new `dist/` is pushed.

## Limits

- **Most pins mark a town, not a tower.** Don't use them for coverage or line of sight.
- Named mountain sites are approximate. Black Ridge, Gardner Rock and San Miguel County
  are best guesses.
- Entries with a blank, withheld or vague location are not pinned: 41 of 476 in the
  December 26, 2026 list. The web map lists them at the end of the panel; the KML omits them.
- The list is a snapshot. Check the CCARC record before programming a radio.

## Update the list

The Python packages are listed in `../../radio_requirements.txt`, shared by everything
under `~/src/radio`, and live in the uv-managed `hr` venv (`~/.venvs/hr`). Activate it by
sourcing `~/src/radio/bin/ham_radio.sh`, or like this to skip starting `rigctld`:

```sh
source ~/.venvs/hr/bin/activate
cd ~/src/radio/repeaters/denver

python src/fetch_ccarc.py    # CCARC list -> data/repeaters.csv
python src/build.py          # data/ -> dist/
```

`ham_radio.sh` installs requirements only when it first creates the venv. To add this
project's packages to an existing `hr`:

```sh
grep -E '^(geonamescache|playwright|pyshp|shapely)==' ~/src/radio/radio_requirements.txt \
    | uv pip install --python ~/.venvs/hr/bin/python -r -
```

If the download fails, save the list page from a browser and run
`python src/fetch_ccarc.py saved.html`.

`build.py` prints `NEW LOCATION` for any place it can't find. Add it to
`data/places.json` and build again.

## Check a build

```sh
npm install                  # optional: lets the check run offline
python src/check.py          # needs Chrome or Brave
```

## Files

| Path | Contents |
|---|---|
| `data/repeaters.csv` | CCARC's list, unchanged except for column names |
| `data/snapshot_date.txt` | Date the list was downloaded |
| `data/places.json` | Hand-entered coordinates, spelling aliases, unmappable locations |
| `data/roads.json`, `data/geo.json` | Base map, made by `src/basemap.py` |
| `src/fetch_ccarc.py` | Downloads the list |
| `src/build.py` | Builds both maps |
| `src/page.html` | Web map template |
| `src/basemap.py`, `src/counties.js` | Rebuild the base map; rarely needed |
| `src/check.py` | Tests the built map in Chrome or Brave |

## Sources

Repeaters: CCARC. Roads: [Natural Earth](https://www.naturalearthdata.com/).
County and state lines: [us-atlas](https://github.com/topojson/us-atlas).
Town coordinates: [GeoNames](https://www.geonames.org/).

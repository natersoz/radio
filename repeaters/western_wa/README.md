# Western Washington repeater map

Builds a map of the amateur radio repeaters coordinated by the
[Western Washington Amateur Relay Association](https://www.wwara.org/) (WWARA), from the
[data files](https://www.wwara.org/coordinations/coordination-data-files/) it generates nightly.

**This repository has the code only, not the data or a finished map.** WWARA's copyright notice
says its files, "or any portion thereof", may not be reproduced or distributed without its
written permission. Build the map for your own use with the steps below.

## Build it

Uses the `hr` venv and `../../radio_requirements.txt`, like the
[Denver map](../denver/README.md).

```sh
source ~/.venvs/hr/bin/activate
cd ~/src/radio/repeaters/western_wa

python src/fetch_wwara.py    # download the current list into data/wwara/
python src/build.py          # build dist/
open dist/index.html
```

If you already have the zip file or the unzipped list, name it instead of downloading:

```sh
python src/fetch_wwara.py ~/Downloads/DataBaseExtract.zip
```

To test a build in Chrome or Brave, run `python src/check.py`.

## Use it

- **`dist/index.html`**: filter by band or mode; search by town, mountain, callsign, sponsor
  or frequency; click a pin for details. Nearby sites share a pin until you zoom in. It needs a
  network connection to load Leaflet.
- **`dist/western-wa-repeaters.kml`**: import into
  [Google My Maps](https://www.google.com/mymaps) or Google Earth. Keep the map private.

## Limits

- **Some positions are deliberately inexact**, by up to 50 miles, at the repeater owner's
  request. WWARA's files don't say which.
- Dashed pins are listed more than 30 miles from the town they name, or from every other site
  of the same name. They may be blurred or typing errors. The map shows them where listed.
- The map uses WWARA's coordinated list, not its pending applications. A coordinated repeater
  isn't necessarily on the air. Expired coordinations are marked.
- Check with WWARA before programming a radio.

## Files

| Path | Contents | In git |
|---|---|---|
| `src/fetch_wwara.py` | Gets the list | yes |
| `src/build.py` | Builds both maps | yes |
| `src/page.html` | Web map template | yes |
| `src/check.py` | Tests the built map | yes |
| `src/basemap.py`, `src/states.js` | Rebuild the base map; rarely needed | yes |
| `data/roads.json`, `data/geo.json` | Base map | yes |
| `data/wwara/` | WWARA's list | **no** |
| `dist/` | Finished maps, containing WWARA's data | **no** |

## Sources

Repeaters: WWARA. Roads: [Natural Earth](https://www.naturalearthdata.com/).
Shoreline: [GSHHG](https://www.soest.hawaii.edu/pwessel/gshhg/).
County and state lines: [us-atlas](https://github.com/topojson/us-atlas).
Town names: [GeoNames](https://www.geonames.org/).

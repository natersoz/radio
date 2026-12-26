# Colorado repeater map

Turns CCARC's public repeater list into a web map and a KML file. See README.md for usage.

## Commands

```sh
python src/fetch_ccarc.py    # refresh data/repeaters.csv from CCARC
python src/build.py          # rebuild dist/
python src/check.py          # test the result (needs Chrome or Brave)
```

Use the uv-managed `hr` venv: `~/.venvs/hr/bin/python`, Python 3.12. Install packages with
`uv pip install --python ~/.venvs/hr/bin/python`, and pin them in
`~/src/radio/radio_requirements.txt`, which other radio tools share. Don't create a venv or a
requirements file here. Don't source `ham_radio.sh` just to run these scripts; it also starts
`rigctld`.

Run `build.py`, then `check.py`, after any change to `src/` or `data/`.

## Rules

- Never edit `dist/`; it is generated. Change `src/page.html` or `data/` instead.
- Never hand-edit `data/repeaters.csv`. It mirrors CCARC. Fix placement in `data/places.json`.
- Don't present a town pin as a tower location. Every place has a `kind`:
  `town`, `site` (named site, approximate), `exact` (coordinates from CCARC) or `guess`.
- Leave a location unmapped rather than inventing coordinates. Respect `withhold`.
- Fetch the list once per refresh. Don't crawl CCARC's per-repeater pages.

## How placement works

`location_key()` in `src/build.py` strips "CO", "Colorado" and ZIP codes and lowercases the
text, then applies `aliases`. The key is looked up in this order: `unmappable`, `places`,
then GeoNames towns of 500+ people. A miss is printed as `NEW LOCATION` and left unmapped.
Keys in `places.json` must be lowercase.

Repeaters at the same place share one pin with a count. Don't scatter them to separate the
pins; that would imply positions we don't have.

## Data details

- `mode` and `access` can be blank or `—`. Both mean "not listed"; don't default to FM.
- `access` mixes CTCSS, DCS, DMR color code, P25 NAC and NXDN RAN.
- Offsets are computed as input minus output. Don't assume standard splits.
- In the page data, flag `X` is off air and `C` is closed.

## Web map

GitHub Pages serves `main` at https://natersoz.github.io/radio/repeaters/denver/dist/, so pushing
a new `dist/` updates the public map. Keep the page to one self-contained file. The base map is
drawn from `data/roads.json` and `data/geo.json`, with no map tiles, so it needs no tile
service or API key.

An older private copy is hosted as a Claude artifact, whose sandbox blocks remote images and
map tiles: https://claude.ai/artifact/PbguJnqPPrJ94mJiMYjRQK. Pushing does not update it.

## Next step

Move Denver-area pins from the town to the actual sites. RepeaterBook names the mountain for
many entries. That needs a per-repeater override keyed by CID, which `build.py` doesn't have yet.

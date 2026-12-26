# Western Washington repeater map

Turns WWARA's repeater list into a local web map and KML file. See README.md for usage. It started
as a copy of `../denver`, but the data has real coordinates, so placement works differently.

## Copyright: read first

WWARA's `copyright.txt` forbids reproducing or distributing its files, "or any portion thereof",
without written permission. This repository is public and GitHub Pages serves it. So:

- Never commit or publish `data/wwara/` or `dist/`, and never weaken `.gitignore` or use
  `git add -f` to include them.
- Don't put entries from the list in docs, tests, commit messages or screenshots.
- This changes only if the user has WWARA's written permission. Record it here if so.

## Commands

```sh
python src/fetch_wwara.py [zip or csv]   # list -> data/wwara/
python src/build.py                      # -> dist/
python src/check.py                      # test (needs Chrome or Brave)
```

Use the `hr` venv: `~/.venvs/hr/bin/python`. Packages are pinned in
`~/src/radio/radio_requirements.txt`. Run `build.py`, then `check.py`, after any change.

## Data details

- The first line of the CSV is `DATA_SPEC_VERSION=...`, not the header.
- `build.py` uses the newest `WWARA-rptrlist-DATE.csv` in `data/wwara/`.
- `CTCSS_IN` is the tone the repeater listens for, so it's the one to transmit. `CTCSS_OUT` is
  shown only when it differs.
- Some coordinates are blurred by up to 50 miles and not marked. Never move, correct or
  "un-blur" a position. `flag_doubtful()` only marks sites over 30 miles from their place name.
- Past `EXPIRATION_DATE` means the coordination expired, not that the repeater is off the air.

## Web map

- One self-contained page. The base map is drawn from `data/geo.json` and `data/roads.json`.
- `cluster()` in `src/page.html` merges sites within 20 pixels and reruns at every zoom.

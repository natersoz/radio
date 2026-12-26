#!/usr/bin/env python3
"""Open the built map in Chrome or Brave, test it, and save screenshots to data/raw/.

Set BROWSER_PATH to use a different Chromium-based browser.
"""
import os
import shutil
import sys
import xml.dom.minidom
from collections import Counter
from pathlib import Path

from playwright.sync_api import sync_playwright

from build import load

ROOT = Path(__file__).resolve().parent.parent
SHOTS = ROOT / "data" / "raw"
LEAFLET = ROOT / "node_modules" / "leaflet" / "dist"
MAC_BROWSERS = ("Google Chrome", "Brave Browser", "Chromium")
LINUX_BROWSERS = ("google-chrome", "brave-browser", "chromium")


def find_browser():
    if os.environ.get("BROWSER_PATH"):
        return os.environ["BROWSER_PATH"]
    for name in MAC_BROWSERS:
        for apps in (Path("/Applications"), Path.home() / "Applications"):
            exe = apps / f"{name}.app" / "Contents" / "MacOS" / name
            if exe.exists():
                return str(exe)
    for name in LINUX_BROWSERS:
        if shutil.which(name):
            return shutil.which(name)
    sys.exit("No Chrome, Brave or Chromium found. Set BROWSER_PATH to the browser's executable.")


def main():
    exe = find_browser()
    print("Using", exe)
    SHOTS.mkdir(parents=True, exist_ok=True)
    _, sites, reps, _ = load()
    pins = xml.dom.minidom.parse(str(ROOT / "dist" / "western-wa-repeaters.kml")).getElementsByTagName("Placemark")
    assert len(pins) == len(sites), "KML pins do not match the list"
    call = Counter(r[0] for r in reps).most_common(1)[0][0]
    want = sum(call in (r[0] + " " + r[8]) for r in reps)
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=exe)
        for name, w, h, scheme in (("desktop", 1280, 800, "light"), ("phone", 390, 844, "dark")):
            page = browser.new_page(viewport={"width": w, "height": h}, color_scheme=scheme)
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            if LEAFLET.exists():  # use the local copy, so this also works offline
                page.route("**/leaflet.min.js", lambda r: r.fulfill(path=LEAFLET / "leaflet.js"))
                page.route("**/leaflet.min.css", lambda r: r.fulfill(path=LEAFLET / "leaflet.css"))
            page.goto((ROOT / "dist" / "index.html").as_uri(), wait_until="domcontentloaded")
            page.wait_for_selector(".pin")
            page.screenshot(path=SHOTS / f"{name}.png")
            assert page.evaluate("document.documentElement.scrollWidth") <= w, "page scrolls sideways"
            page.fill("#q", call)
            page.wait_for_timeout(700)
            got = page.locator(".r").count()
            assert got == want, f"search for {call}: {got} shown, {want} expected"
            assert not errors, errors
        browser.close()
    print(f"OK: {len(reps)} repeaters, {len(pins)} KML pins, {call} search shows {want}")


if __name__ == "__main__":
    main()

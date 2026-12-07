#!/usr/bin/env -S uv run python
"""Cut Plex Mono and Plex Symbols down to what the pages show.

Every page on the site — the presentation pages, whose <main> is a .dg-page, and
the documentation Material renders — draws its prose in Barlow, its titles in
Barlow Condensed and its code in IBM Plex Mono, all from docs/assets/fonts/
(tools/plex.py says which text is in which face). Barlow and Barlow Condensed
are Euretik's copies of Google's latin and latin-ext subsets and are never cut
here. This script writes the other two:

  * ibm-plex-mono-{400,500}.woff2: a fixed base — printable ASCII, – — ‘ ’ “ ” …
    · → − × •, ẞ (tools/plex.py, BASE) — fixed blocks (MONO_RANGES), the
    characters the code on the built pages shows, and every string in
    home.json;
  * plex-symbols-400.woff2: IBM Plex Sans 400 cut to exactly the characters
    the prose and the titles show that some weight of Barlow or Barlow
    Condensed cannot draw, and those of the fixed base it cannot draw (ẞ) —
    and nothing else. Its @font-face in fonts.css
    carries a unicode-range of those code points, which this script writes
    there too, so the face is asked for those characters and no other.

Before cutting, every counted character is looked up in the complete font it is
cut from. One that is not there stops the script, by name, unless it is in
NO_PLEX_GLYPH (code) or NO_BARLOW_GLYPH (prose and titles) in tools/plex.py —
and a character on either list that the complete font does have stops it too.

── when to run it ───────────────────────────────────────────────────────────
When `make build` stops at the glyph check: a page with a symbol Barlow does
not have, or a character in code outside the Mono subset; a new capture of
home.json; a rule that moves text into another face; a new weight.

── how ──────────────────────────────────────────────────────────────────────
    make docs                        # docs/product/ from ../digline: the build needs it
    uv run tools/subset-fonts.py     # builds to a temporary directory, counts,
                                     # downloads, checks, cuts docs/assets/fonts/
                                     # and rewrites Plex Symbols' unicode-range
    make build                       # the glyph check reads the new files

Then commit the woff2 files and docs/assets/fonts.css, with the sizes this
script prints.

The home.json strings are those of the synced docs/product/assets/home/home.json
and of the fixture, tools/testdata/home/home.json, counted in Mono: /start/
shows the comparisons home.py takes from them in code. To bring the fixture up
to digline's capture first:

    git -C ../digline show origin/main:docs/assets/home/home.json \\
        > tools/testdata/home/home.json

── what it reads ────────────────────────────────────────────────────────────
The sources are IBM's own releases on npm, pinned by version and by SHA-256
below, fetched from jsDelivr. They are the complete fonts, not a Latin subset,
so any character Plex has can be cut in. A checksum that does not match stops
the script before anything is written.

fonttools[woff] (pyproject.toml) does the cutting here, and reads the cmaps in
tools/check-glyphs.py.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import plex  # noqa: E402  the counting, shared with check-glyphs.py

SANS = "https://cdn.jsdelivr.net/npm/@ibm/plex-sans@1.1.0/fonts/complete/woff2/"
MONO = "https://cdn.jsdelivr.net/npm/@ibm/plex-mono@2.5.0/fonts/complete/woff2/"

# (face, weight) → (url, sha256)
SOURCES = {
    ("symbols", "400"): (SANS + "IBMPlexSans-Regular.woff2",
                         "ba711a3085ff9f27440b6b9c4550cfc47c97bf36591d5da958b975bb3add8c1a"),
    ("mono", "400"): (MONO + "IBMPlexMono-Regular.woff2",
                      "ba204497f16b6d334cee9d1e963a831b73e3a56e1d6300a8489d18df7214b350"),
    ("mono", "500"): (MONO + "IBMPlexMono-Medium.woff2",
                      "33faf307fa6031fb4062276d7320a6d632de890cbb347576fd80cfa01077bc25"),
}

FIXTURE = os.path.join(ROOT, "tools", "testdata", "home", "home.json")
SYNCED = os.path.join(ROOT, "docs", "product", "assets", "home", "home.json")
ASSETS = os.path.join(ROOT, "docs", "assets")
FONTS_CSS = os.path.join(ASSETS, "fonts.css")

# Always in the Mono subset besides BASE: the no-break space, which the counting skips.
SPACES = {0xA0}


def fetch(url: str, sha256: str, into: str) -> str:
    path = os.path.join(into, os.path.basename(url))
    with urllib.request.urlopen(url, timeout=60) as response:
        body = response.read()
    digest = hashlib.sha256(body).hexdigest()
    if digest != sha256:
        raise SystemExit(f"subset-fonts: {url}\n  sha256 {digest}, pinned {sha256}. Nothing written.")
    with open(path, "wb") as fh:
        fh.write(body)
    return path


def as_range(chars: set[str]) -> str:
    """A unicode-range descriptor for these characters, runs joined."""
    points = sorted(ord(ch) for ch in chars)
    parts, start = [], None
    for i, point in enumerate(points):
        if start is None:
            start = point
        if i + 1 == len(points) or points[i + 1] != point + 1:
            parts.append(f"U+{start:04X}" if start == point else f"U+{start:04X}-{point:04X}")
            start = None
    return ", ".join(parts)


def write_range(chars: set[str]) -> None:
    """Plex Symbols' unicode-range in fonts.css, set to these characters."""
    with open(FONTS_CSS, encoding="utf-8") as fh:
        css_text = fh.read()
    rule = re.compile(r'(@font-face\s*\{[^}]*font-family:\s*"' + plex.SYMBOLS
                      + r'"[^}]*unicode-range:\s*)[^;]*(;)', re.S)
    new, count = rule.subn(lambda m: m.group(1) + as_range(chars) + m.group(2), css_text)
    if count != 1:
        raise SystemExit(f"subset-fonts: fonts.css has {count} @font-face for {plex.SYMBOLS} "
                         "with a unicode-range, and one was expected.")
    with open(FONTS_CSS, "w", encoding="utf-8") as fh:
        fh.write(new)


def main() -> int:
    from fontTools import subset
    from fontTools.ttLib import TTFont

    if not os.path.isfile(SYNCED):
        raise SystemExit("subset-fonts: docs/product/ is not synced; run `make docs` first.")

    counted = {family: set() for family in plex.FAMILIES}
    pages = {kind: 0 for kind in plex.KINDS}
    with tempfile.TemporaryDirectory() as site:
        subprocess.run([sys.executable, "-m", "mkdocs", "build", "--quiet", "--site-dir", site],
                       cwd=ROOT, check=True)
        assets = os.path.join(site, "assets")
        sheets = {kind: plex.stylesheets(assets, kind) for kind in plex.KINDS}
        for page, kind in plex.site_pages(site):
            with open(page, encoding="utf-8") as fh:
                shown = plex.page_text(fh.read(), sheets[kind], kind)
            pages[kind] += 1
            for family in plex.FAMILIES:
                counted[family] |= shown[family]
    print(f"subset-fonts: counted {pages['presentation']} presentation pages and "
          f"{pages['documentation']} documentation pages")
    for path in (SYNCED, FIXTURE):
        with open(path, encoding="utf-8") as fh:
            counted["mono"] |= plex.json_strings(json.load(fh))
        print(f"subset-fonts: counting {os.path.relpath(path, ROOT)} in Mono")

    faces = plex.font_faces(*(os.path.join(ASSETS, name) for name in plex.FONT_STYLESHEETS))
    # What some weight of Barlow or Barlow Condensed cannot draw, in the face
    # that shows it, and what it cannot draw of the fixed base whatever the
    # pages show today (ẞ, which a German translation may write at any time):
    # Plex Symbols' repertoire, the characters no font here has aside.
    beyond: set[str] = set()
    for family in ("sans", "display"):
        weights = plex.by_weight(faces, family)
        if not weights:
            raise SystemExit(f"subset-fonts: css/fonts.css declares no {family} face.")
        for has in weights.values():
            beyond |= (counted[family] | plex.BASE) - has
    symbols = beyond - plex.NO_BARLOW_GLYPH
    if not faces["symbols"]:
        raise SystemExit(f"subset-fonts: fonts.css declares no {plex.SYMBOLS} face.")

    wanted = [("mono", weight, path) for weight, path, _ in faces["mono"]]
    # Plex Symbols serves every weight (font-weight: 100 900) from one cut of
    # Plex Sans 400.
    wanted += [("symbols", "400", path) for _, path, _ in faces["symbols"]]
    unknown = [(f, w) for f, w, _ in wanted if (f, w) not in SOURCES]
    if unknown:
        raise SystemExit(f"subset-fonts: no source for {unknown}; add it to SOURCES.")

    total = 0
    with tempfile.TemporaryDirectory() as tmp:
        sources = {key: fetch(*SOURCES[key], tmp) for key in {(f, w) for f, w, _ in wanted}}

        # What a page shows and Plex cannot draw has to be on the lists, and
        # the lists have to be true of the fonts.
        refusals = []
        for (face, weight), source in sorted(sources.items()):
            cmap = TTFont(source).getBestCmap()
            needed, listed, name = ((counted["mono"] - plex.NO_PLEX_GLYPH, plex.NO_PLEX_GLYPH,
                                     "NO_PLEX_GLYPH") if face == "mono"
                                    else (symbols, plex.NO_BARLOW_GLYPH, "NO_BARLOW_GLYPH"))
            label = f"Plex Mono {weight}" if face == "mono" else f"Plex Sans {weight}"
            absent = sorted(ch for ch in needed if ord(ch) not in cmap)
            if absent:
                refusals.append(f"{label} has no glyph for {plex.describe(absent)}, which a page "
                                f"shows: add it to {name} in tools/plex.py, saying where it "
                                "appears, or change the text")
            present = sorted(ch for ch in listed if ord(ch) in cmap)
            if present:
                refusals.append(f"{label} has a glyph for {plex.describe(present)}, which {name} "
                                "says it lacks: take it off the list")
        if refusals:
            raise SystemExit("subset-fonts: nothing written.\n  " + "\n  ".join(refusals))
        if not symbols:
            raise SystemExit("subset-fonts: every symbol the pages show is in Barlow; "
                             f"{plex.SYMBOLS} would be empty. Take its @font-face out of "
                             "fonts.css instead.")

        for face, weight, out in wanted:
            chars = (plex.BASE | plex.MONO_RANGES | counted["mono"]) if face == "mono" else symbols
            spaces = SPACES if face == "mono" else set()
            options = subset.Options()
            options.flavor = "woff2"
            font = subset.load_font(sources[(face, weight)], options)
            subsetter = subset.Subsetter(options)
            subsetter.populate(unicodes=sorted(spaces | {ord(ch) for ch in chars}))
            subsetter.subset(font)
            subset.save_font(font, out, options)
            size = os.path.getsize(out)
            total += size
            glyphs = len(font.getBestCmap())
            print(f"subset-fonts: {os.path.relpath(out, ROOT)}  {glyphs} characters  "
                  f"{size:,} bytes")
    write_range(symbols)
    print(f"subset-fonts: {total:,} bytes in all")
    print(f"  {plex.SYMBOLS}, and its unicode-range in fonts.css: {''.join(sorted(symbols))}")
    for family in ("sans", "display"):
        drawn = sorted(counted[family] & plex.NO_BARLOW_GLYPH)
        print(f"  {family}, shown with no glyph here (system face): {''.join(drawn) or 'nothing'}")
    beyond_mono = sorted(counted["mono"] - plex.BASE - plex.MONO_RANGES)
    print(f"  mono, shown beyond the base and the ranges: {''.join(beyond_mono) or 'nothing'}")
    drawn = sorted(counted["mono"] & plex.NO_PLEX_GLYPH)
    print(f"  mono, shown with no Plex glyph (system face): {''.join(drawn) or 'nothing'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

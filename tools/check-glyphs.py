#!/usr/bin/env -S uv run python
"""Every character a page shows has a glyph in the face that draws it.

The site's faces are served from docs/assets/fonts/ (tools/plex.py): Barlow for
prose and Barlow Condensed for titles, with Plex Symbols behind both for the
symbols their subsets lack, and IBM Plex Mono for code. A browser that meets a
character none of a face's files can draw uses the system face and says
nothing, so this reads the build instead: every page in site/ — the
presentation pages, whose <main> is a .dg-page, and the documentation Material
renders — the text each face draws on it, and what every woff2 that
site/assets/fonts.css and site/assets/css/fonts.css declare can draw: its cmap
inside its unicode-range. One character short fails, naming the page, the face
and the character, and saying how to cut the subsets again.

The characters no face here has a glyph for — NO_BARLOW_GLYPH for prose and
titles, NO_PLEX_GLYPH for code, in tools/plex.py — are let through: the browser
draws them in the system face, and nothing better can be served. Refused as
well, because each would make the check say less than it seems to:

  * a character on either list that a served file turns out to have;
  * a code point in Plex Symbols' unicode-range that its file cannot draw;
  * a rule outside css/tokens.css that names Euretik's --font-sans,
    --font-display or --font-serif, which have no Plex Symbols behind them.

    usage: tools/check-glyphs.py site
           tools/check-glyphs.py --selftest

--selftest needs no build: it writes a four-page site with the fonts and the
stylesheets in docs/assets/ and Material's own stylesheet. A clean presentation
page and a clean documentation page must pass, the second with the characters
of both lists in its prose and its code and a symbol only Plex Symbols draws; the
same two pages with ✱ (U+2731) in their prose, their titles and their code must
be refused in all seven faces each (Barlow 400, 500, 600, Barlow Condensed 500,
600, Plex Mono 400, 500). The clean pages must count text in all three faces,
so a reader that stopped seeing a kind of page would fail rather than pass by
counting nothing; and a stylesheet naming --font-sans must be refused.
"""

from __future__ import annotations

import glob
import os
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import plex  # noqa: E402

HOW = """\
glyphs: to cut the subsets again —
glyphs:     make docs
glyphs:     uv run tools/subset-fonts.py     # counts every page, cuts Plex Mono and Plex
glyphs:                                      # Symbols, rewrites Plex Symbols' unicode-range
glyphs:     make build
glyphs: then commit docs/assets/fonts/*.woff2 and docs/assets/fonts.css. A character
glyphs: no face here has is refused by subset-fonts.py by name; it belongs in
glyphs: NO_BARLOW_GLYPH or NO_PLEX_GLYPH in tools/plex.py, with a line saying where
glyphs: it appears."""

FACES = 7  # Barlow 400 500 600, Barlow Condensed 500 600, Plex Mono 400 500


def _site_stylesheets(assets: str) -> list[str]:
    """Every stylesheet of the site's own in a build: Material's are not."""
    return sorted(p for p in glob.glob(os.path.join(assets, "**", "*.css"), recursive=True)
                  if os.sep + "stylesheets" + os.sep not in p)


def check(site: str, quiet: bool = False) -> tuple[list[str], dict]:
    """The problems, and what was counted: pages and characters by kind."""
    assets = os.path.join(site, "assets")
    faces = plex.font_faces(*(os.path.join(assets, name) for name in plex.FONT_STYLESHEETS))
    pages = plex.site_pages(site)
    counted = {kind: {"pages": 0, **{f: set() for f in plex.FAMILIES}} for kind in plex.KINDS}
    if not any(kind == "presentation" for _, kind in pages):
        return [f"{site}: no page with <main class=\"dg-page\">, which cannot be right"], counted
    if not any(kind == "documentation" for _, kind in pages):
        return [f"{site}: no page rendered by Material, which cannot be right"], counted

    problems = []
    tokens = os.path.join(assets, "css", "tokens.css")
    for path in _site_stylesheets(assets):
        if path == tokens:
            continue
        with open(path, encoding="utf-8") as fh:
            for use in plex.bare_uses(fh.read()):
                problems.append(f"{os.path.relpath(path, site)}: {use} — Barlow with no "
                                f"{plex.SYMBOLS} behind it; use --sans-page or --display-page")

    sheets = {kind: plex.stylesheets(assets, kind) for kind in plex.KINDS}
    allowed_seen: dict[str, set[str]] = {}
    symbols_seen: dict[str, set[str]] = {}
    symbols = set().union(set(), *(plex.served(p, r) for _, p, r in faces["symbols"]))
    for page, kind in pages:
        with open(page, encoding="utf-8") as fh:
            chars = plex.page_text(fh.read(), sheets[kind], kind)
        name = os.path.relpath(page, site)
        counted[kind]["pages"] += 1
        for family in plex.FAMILIES:
            counted[kind][family] |= chars[family]
            for ch in chars[family] & plex.allowed(family):
                allowed_seen.setdefault(f"{ch} ({family})", set()).add(name)
            if family != "mono":
                for ch in chars[family] & symbols:
                    symbols_seen.setdefault(ch, set()).add(name)
        for label, missing in plex.glyph_gaps(faces, chars):
            problems.append(f"{name}: {label} has no glyph for {plex.describe(missing)}")

    # The lists have to stay true of the files served, and Plex Symbols has to
    # draw every code point it is asked for.
    for family, listed, list_name in (("sans", plex.NO_BARLOW_GLYPH, "NO_BARLOW_GLYPH"),
                                      ("display", plex.NO_BARLOW_GLYPH, "NO_BARLOW_GLYPH"),
                                      ("symbols", plex.NO_BARLOW_GLYPH, "NO_BARLOW_GLYPH"),
                                      ("mono", plex.NO_PLEX_GLYPH, "NO_PLEX_GLYPH")):
        for _, path, points in faces[family]:
            present = sorted(listed & plex.served(path, points))
            if present:
                problems.append(f"{os.path.relpath(path, site)} has a glyph for "
                                f"{plex.describe(present)}, which {list_name} in tools/plex.py "
                                "says no face here has: take it off the list")
    for _, path, points in faces["symbols"]:
        asked = {chr(c) for c in points or ()}
        short = sorted(asked - plex.served(path, points))
        if points is None or short:
            problems.append(f"{os.path.relpath(path, site)}: {plex.SYMBOLS} is asked for "
                            f"{plex.describe(short) if short else 'every code point'} "
                            "and cannot draw it")

    if not quiet and not problems:
        for kind in plex.KINDS:
            c = counted[kind]
            print(f"glyphs: {c['pages']} {kind} pages — {len(c['sans'])} characters in Barlow, "
                  f"{len(c['display'])} in Barlow Condensed, {len(c['mono'])} in Plex Mono, "
                  "every one drawn")
        for ch, names in sorted(symbols_seen.items()):
            print(f"glyphs: {ch} U+{ord(ch):04X} is drawn by {plex.SYMBOLS}, on {len(names)} page(s)")
        for label, names in sorted(allowed_seen.items()):
            print(f"glyphs: {label} has no glyph here and is drawn in the system face, on "
                  f"{len(names)} page(s): {', '.join(sorted(names))}")
    return problems, counted


def selftest() -> int:
    import material

    failures = []
    material_css = sorted(glob.glob(os.path.join(
        os.path.dirname(material.__file__), "templates", "assets", "stylesheets",
        "main.*.min.css")))
    if not material_css:
        print("glyphs selftest: Material's stylesheet is not where the theme keeps it",
              file=sys.stderr)
        return 1

    presentation = ('<body><main class="dg-page"><h1>{0}</h1><p>{0}</p><pre>{0}</pre></main>'
                    '<script>var never = "✱";</script></body>')
    documentation = (
        '<body data-md-color-scheme="default">'
        '<header class="md-header dg-bar"><a>digline ✱</a></header>'
        '<div class="md-container"><main class="md-main"><article class="md-content__inner md-typeset">'
        '<h2>{0}</h2><p>{0} {1}</p><pre><code>{0} {2}</code></pre>'
        '</article></main></div>'
        '<script>var never = "✱";</script></body>')
    # What no face here draws, in the face that cannot draw it: ∧ and box
    # drawing in the prose, ∧ in the code. Box drawing in code is in Mono.
    sans_allowed = "∧ ├──"
    mono_allowed = "∧"

    with tempfile.TemporaryDirectory() as site:
        assets = os.path.join(site, "assets")
        shutil.copytree(os.path.join(ROOT, "docs", "assets", "fonts"),
                        os.path.join(assets, "fonts"))
        os.makedirs(os.path.join(assets, "css"))
        for name in ("fonts.css", "pages.css", "chrome.css", "theme.css",
                     os.path.join("css", "fonts.css"), os.path.join("css", "look.css"),
                     os.path.join("css", "tokens.css")):
            shutil.copy(os.path.join(ROOT, "docs", "assets", name), os.path.join(assets, name))
        os.makedirs(os.path.join(assets, "stylesheets"))
        shutil.copy(material_css[-1], os.path.join(assets, "stylesheets"))
        symbol = sorted(set().union(set(), *(
            plex.served(p, r) for _, p, r in
            plex.font_faces(os.path.join(assets, "fonts.css"))["symbols"])))
        if not symbol:
            print("glyphs selftest: Plex Symbols draws nothing", file=sys.stderr)
            return 1

        def write(path, html):
            os.makedirs(os.path.join(site, path))
            with open(os.path.join(site, path, "index.html"), "w", encoding="utf-8") as fh:
                fh.write(html)

        clean = f"digline compare {symbol[0]} exit 1 · §4 «x» é"
        write("clean", presentation.format(clean))
        write("clean-docs", documentation.format(clean, sans_allowed, mono_allowed + " └── run"))
        problems, counted = check(site, quiet=True)
        if problems:
            failures.append(f"clean pages were refused: {problems!r}")
        for kind in plex.KINDS:
            for family in plex.FAMILIES:
                if not counted[kind][family]:
                    failures.append(f"a clean {kind} page counted nothing in {family}: "
                                    "the check would pass by not looking")
        if "├" not in counted["documentation"]["sans"] or "∧" not in counted["documentation"]["mono"]:
            failures.append("the documentation page's allowed characters were not counted, "
                            "so letting them through proves nothing")
        if symbol[0] not in counted["documentation"]["display"]:
            failures.append(f"{symbol[0]} in a title was not counted in Barlow Condensed, "
                            "so Plex Symbols behind it proves nothing")
        if "✱" in counted["documentation"]["sans"]:
            failures.append("text in the bar was counted as Barlow")

        write("planted", presentation.format("digline ✱ compare"))
        write("planted-docs", documentation.format("digline ✱ compare", "", "✱"))
        problems, _ = check(site, quiet=True)
        for page in ("planted", "planted-docs"):
            mine = [p for p in problems if p.startswith(page + os.sep) and "U+2731" in p]
            if len(mine) != FACES:
                failures.append(f"✱ on {page} was not refused in all {FACES} faces: {mine!r}")
        stray = [p for p in problems if not p.startswith(("planted" + os.sep, "planted-docs" + os.sep))]
        if stray:
            failures.append(f"refusals on pages that are clean: {stray!r}")

        with open(os.path.join(assets, "pages.css"), "a", encoding="utf-8") as fh:
            fh.write("\n.bare { font-family: var(--font-sans); }\n")
        problems, _ = check(site, quiet=True)
        if not any("pages.css" in p and "--font-sans" in p for p in problems):
            failures.append("a rule naming --font-sans in pages.css was not refused")

    for failure in failures:
        print(f"glyphs selftest: {failure}", file=sys.stderr)
    if failures:
        return 1
    print("glyphs selftest: a clean presentation page and a clean documentation page pass, "
          f"Plex Symbols drawing {symbol[0]} behind Barlow and both lists let through; "
          f"✱ refused in all {FACES} faces on each; --font-sans refused")
    return 0


def main(argv: list[str]) -> int:
    if argv == ["--selftest"]:
        return selftest()
    if len(argv) != 1:
        print(__doc__.split("usage:")[1].split("\n\n")[0], file=sys.stderr)
        return 2
    problems, _ = check(argv[0])
    for problem in problems:
        print(f"glyphs: {problem}", file=sys.stderr)
    if problems:
        print(HOW, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

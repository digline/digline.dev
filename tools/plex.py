"""Which characters the pages draw in which face, and whether the woff2 files
the site serves have a glyph for each.

Every page on the site draws its text in three faces, all served from
assets/fonts/, none from anywhere else:

  * Barlow, 400, 500 and 600, for prose — --sans-page in tokens.css;
  * Barlow Condensed, 500 and 600, for titles — --display-page;
  * IBM Plex Mono, 400 and 500, for code — --mono-page.

Barlow and Barlow Condensed are Euretik's copies of Google's latin and
latin-ext subsets (css/fonts.css), kept byte for byte. A handful of symbols the
pages use are in neither subset (→ ≥ ≈ …): they come from "Plex Symbols", a cut
of IBM Plex Sans 400 to exactly those characters, declared in fonts.css with a
unicode-range of those code points and placed after Barlow in --sans-page and
--display-page. Plex Mono is cut to a fixed repertoire and the characters the
code on the pages shows.

A character outside every file of its face is not an error a browser reports:
it draws that one glyph in the system face. Two tools share what is here:

  * tools/subset-fonts.py cuts Plex Mono and Plex Symbols from what is counted
    here, and writes Plex Symbols' unicode-range into fonts.css;
  * tools/check-glyphs.py fails the build when a page shows a character its
    face cannot draw — Barlow ∪ Plex Symbols for prose and titles, Plex Mono for
    code — NO_BARLOW_GLYPH and NO_PLEX_GLYPH aside.

A file serves a character only if its unicode-range takes it in and its cmap
has it: a browser never asks a face for a code point outside its range.

There are two kinds of page, and they are read the same way over different
stylesheets:

  * a presentation page — its <main> carries `dg-page` — is read inside that
    <main>, over pages.css, css/look.css and the page's own <style> blocks;
  * a documentation page — Material's, its <body> carries
    `data-md-color-scheme` — is read inside <body>, over Material's own
    stylesheet from the build, then chrome.css, theme.css and css/look.css, in
    the order the page loads them. Material names its faces through
    --md-text-font-family and --md-code-font-family; theme.css sets those to
    --sans-page and --mono-page, and a custom property set to one of the page
    variables counts as that variable.

Which face draws a piece of text is decided by the stylesheets, not by a list
here: every rule that sets `font-family` or `font` is read, and the nearest
element one of them matches decides, the later rule winning at the same
element. A rule naming a page variable means that face; any other family
(--sans on the bar, say) means a system face, whose text is not counted.
`inherit` sets nothing.

Euretik's own --font-sans and --font-display (css/tokens.css) name Barlow
without Plex Symbols: a rule that used them would draw the symbols in the
system face. check-glyphs refuses them outside css/tokens.css (BARE_VARS).
"""

from __future__ import annotations

import glob
import os
import re
from html.parser import HTMLParser

# Always drawn, whatever the pages say today: printable ASCII, the punctuation
# prose and digline's output reach for, and ẞ (U+1E9E, the capital sharp s),
# the one letter of German, Italian and Spanish outside Latin-1. All of it is in
# the Plex Mono subset; what of it Barlow's subsets lack — → and ẞ — is in Plex
# Symbols. A new sentence that uses only these needs no new cut.
BASE = {chr(c) for c in range(0x20, 0x7F)} | set("–—‘’“”…·→−×•ẞ")


def _span(first: int, last: int) -> set[str]:
    return {chr(c) for c in range(first, last + 1)}


# Also always in the Plex Mono subset: whole blocks a code block can reach for
# without anyone thinking of it as a new character — Latin-1, General
# Punctuation, the vulgar fractions, the arrows, the mathematical operators and
# the box drawing a tree printed in a code block is made of. A code point in
# these that Plex Mono does not have is simply not cut in; it matters only if a
# page shows it, and then NO_PLEX_GLYPH decides.
MONO_RANGES = (_span(0x00A0, 0x00FF) | _span(0x2010, 0x202F) | _span(0x2150, 0x215F)
               | _span(0x2190, 0x219F) | _span(0x2200, 0x226F) | _span(0x2500, 0x257F))

# Characters IBM Plex Mono has no glyph for — not in the subset, and not in the
# complete font it is cut from (tools/subset-fonts.py, SOURCES) — which a page
# may show in code anyway: the browser draws each in the system face, from the
# fallbacks after Plex Mono in --mono-page (tokens.css). The glyph check lets
# these through; subset-fonts.py refuses to cut when one of them turns out to
# be in the complete font after all.
#
#   ∧ U+2227 LOGICAL AND. ADR 0009's table of boundary operators writes
#     `<=` ∧ `<=`.
#   \x9b U+009B, a control character — no font draws one. product/api/ shows it
#     in a code span: digline 0.15.1 escapes a control character a model echoed
#     back, and the note says what the record reads now by printing it.
NO_PLEX_GLYPH = {"∧", "\x9b"}

# Characters neither Barlow's subsets nor IBM Plex Sans have — so Plex Symbols
# cannot serve them either — which prose or a title may show anyway: drawn in
# the system face, after Plex Symbols in --sans-page and --display-page. The
# glyph check lets these through; subset-fonts.py refuses to cut when Plex Sans
# turns out to have one, and check-glyphs when a served file does.
#
#   ∧ U+2227 LOGICAL AND — in ADR 0009's table, in text.
#   U+2500–257F, box drawing — Plex Sans has none of it. The trees in the
#     documentation are in code blocks, in Mono; one drawn in running text
#     (none today) would show its lines in the system face.
NO_BARLOW_GLYPH = {"∧"} | _span(0x2500, 0x257F)

# Text a presentation page shows that is in no HTML, by the class of the element
# that shows it: `content: "$ "` on .install__cmd::before, and the Copy / Copied
# label the closing band's script adds beside each .install.
GENERATED = {
    "install__cmd": ("mono", set("$")),
    "install": ("sans", set("CopyCopied")),
}

FAMILIES = ("sans", "display", "mono")
KINDS = ("presentation", "documentation")
# The stylesheets with @font-face rules, under the assets folder.
FONT_STYLESHEETS = ("fonts.css", os.path.join("css", "fonts.css"))
# The stylesheets that set faces, after Material's on a documentation page.
STYLESHEETS = {
    "presentation": ("pages.css", os.path.join("css", "look.css")),
    "documentation": ("chrome.css", "theme.css", os.path.join("css", "look.css")),
}
SYMBOLS = "Plex Symbols"
_PAGE_VARS = {"--sans-page": "sans", "--display-page": "display", "--mono-page": "mono"}
_FACE_NAMES = {"Barlow": "sans", "Barlow Condensed": "display", "IBM Plex Mono": "mono",
               SYMBOLS: "symbols"}
# Euretik's names for Barlow, without Plex Symbols behind it: for css/tokens.css
# only (check-glyphs).
BARE_VARS = ("--font-sans", "--font-display", "--font-serif")
_VAR = re.compile(r"var\(\s*(--[\w-]+)")
_COMPOUND = re.compile(r"^([a-z][a-z0-9]*)?((?:\.[\w-]+)*)$")
_STYLE = re.compile(r"<style[^>]*>(.*?)</style>", re.S | re.I)
_MAIN = re.compile(r"<main\b[^>]*\bclass=\"[^\"]*\bdg-page\b", re.I)
_MATERIAL = re.compile(r"<body\b[^>]*\bdata-md-color-scheme=", re.I)
_VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link",
         "meta", "source", "track", "wbr"}


# ── the stylesheets ──────────────────────────────────────────────────────────


def _declarations(content) -> list:
    import tinycss2

    return [d for d in tinycss2.parse_blocks_contents(content, skip_comments=True,
                                                      skip_whitespace=True)
            if d.type == "declaration"]


def _qualified_rules(css_text: str):
    """Every qualified rule in a stylesheet, @media contents included."""
    import tinycss2

    def walk(nodes):
        for node in nodes:
            if node.type == "qualified-rule":
                yield node
            elif node.type == "at-rule" and node.lower_at_keyword == "media" and node.content:
                yield from walk(tinycss2.parse_rule_list(node.content, skip_comments=True,
                                                         skip_whitespace=True))

    return walk(tinycss2.parse_stylesheet(css_text, skip_comments=True, skip_whitespace=True))


def unicode_range(value: str) -> set[int] | None:
    """The code points of a unicode-range descriptor; None when there is none,
    which is every code point."""
    if not value.strip():
        return None
    points: set[int] = set()
    for part in value.replace(" ", "").split(","):
        part = part.upper().removeprefix("U+")
        if "-" in part:
            first, last = part.split("-")
            points.update(range(int(first, 16), int(last, 16) + 1))
        elif "?" in part:
            points.update(range(int(part.replace("?", "0"), 16), int(part.replace("?", "F"), 16) + 1))
        else:
            points.add(int(part, 16))
    return points


def font_faces(*css_paths: str) -> dict[str, list[tuple[str, str, set[int] | None]]]:
    """(weight, woff2 path, unicode-range) for each face — "sans", "display",
    "mono" and "symbols" — from the @font-face rules of the stylesheets given."""
    import tinycss2

    faces: dict[str, list] = {f: [] for f in (*FAMILIES, "symbols")}
    for css_path in css_paths:
        with open(css_path, encoding="utf-8") as fh:
            css_text = fh.read()
        for node in tinycss2.parse_stylesheet(css_text, skip_comments=True, skip_whitespace=True):
            if node.type != "at-rule" or node.lower_at_keyword != "font-face":
                continue
            values = {d.lower_name: tinycss2.serialize(d.value).strip()
                      for d in _declarations(node.content)}
            family = _FACE_NAMES.get(values.get("font-family", "").strip("\"'"))
            # The served stylesheets version their URLs (?v=<hash>,
            # tools/hooks/assets.py): the file is the path without the query.
            url = re.search(r"url\(\s*[\"']?([^\"')?#]+)", values.get("src", ""))
            if family and url:
                path = os.path.normpath(os.path.join(os.path.dirname(css_path), url.group(1)))
                faces[family].append((values.get("font-weight", "400"), path,
                                      unicode_range(values.get("unicode-range", ""))))
    return faces


def served(path: str, points: set[int] | None) -> set[str]:
    """The characters a file draws: in its cmap and inside its unicode-range."""
    from fontTools.ttLib import TTFont

    cmap = set(TTFont(path).getBestCmap())
    return {chr(c) for c in (cmap if points is None else cmap & points)}


def by_weight(faces: dict, family: str) -> dict[str, set[str]]:
    """What each weight of a face serves, across its files."""
    weights: dict[str, set[str]] = {}
    for weight, path, points in faces[family]:
        weights.setdefault(weight, set()).update(served(path, points))
    return weights


def face_rules(*css_texts: str) -> list[tuple[list[tuple[str, set[str]]], str | None]]:
    """(selector as compounds, "sans" | "display" | "mono" | None) for every
    rule that sets a font family, in source order across the stylesheets given,
    which are read in the order a page loads them; None is a system face. A
    custom property whose value names a page variable counts as that variable
    wherever it is used, as in a browser, where a variable is resolved when the
    page is laid out and not where it is written; its last declaration in the
    stylesheets wins. Pseudo-classes, pseudo-elements, attribute selectors and
    combinators other than the descendant one are left out: the generated text
    is GENERATED."""
    import tinycss2

    declared: dict[str, str] = {}
    for css_text in css_texts:
        for rule in _qualified_rules(css_text):
            for d in _declarations(rule.content):
                if d.name.startswith("--"):
                    declared[d.name] = tinycss2.serialize(d.value)
    aliases = dict(_PAGE_VARS)
    for _ in range(len(declared)):
        before = dict(aliases)
        for name, value in declared.items():
            if name not in _PAGE_VARS:
                aliases[name] = next((aliases[v] for v in _VAR.findall(value)
                                      if aliases.get(v)), None)
        if aliases == before:
            break

    rules = []
    for css_text in css_texts:
        for rule in _qualified_rules(css_text):
            family, sets_family = None, False
            for d in _declarations(rule.content):
                value = tinycss2.serialize(d.value)
                if d.name.startswith("--"):
                    continue
                if d.lower_name in ("font", "font-family") and value.strip() != "inherit":
                    sets_family = True
                    family = next((aliases[v] for v in _VAR.findall(value) if aliases.get(v)),
                                  None)
            if not sets_family:
                continue
            for selector in tinycss2.serialize(rule.prelude).split(","):
                compounds = []
                for part in selector.split():
                    match = _COMPOUND.match(part)
                    if not match:
                        compounds = []
                        break
                    classes = {c for c in match.group(2).split(".") if c}
                    compounds.append((match.group(1) or "", classes))
                if compounds:
                    rules.append((compounds, family))
    return rules


def bare_uses(css_text: str) -> list[str]:
    """The declarations that name Euretik's --font-sans, --font-display or
    --font-serif: Barlow without Plex Symbols behind it."""
    import tinycss2

    found = []
    for rule in _qualified_rules(css_text):
        for d in _declarations(rule.content):
            value = tinycss2.serialize(d.value)
            for name in _VAR.findall(value):
                if name in BARE_VARS:
                    found.append(f"{tinycss2.serialize(rule.prelude).strip()} {{ {d.name}: "
                                 f"{value.strip()} }}")
    return found


def _matches(compounds, chain) -> bool:
    """Whether a descendant selector matches the last element of chain."""
    def fits(compound, element):
        tag, classes = compound
        return (not tag or tag == element[0]) and classes <= element[1]

    if not fits(compounds[-1], chain[-1]):
        return False
    wanted = len(compounds) - 2
    for element in reversed(chain[:-1]):
        if wanted < 0:
            break
        if fits(compounds[wanted], element):
            wanted -= 1
    return wanted < 0


def stylesheets(assets: str, kind: str) -> list[str]:
    """The stylesheets that decide the faces on a page of this kind, from the
    assets folder of a build, in the order the page loads them."""
    names = [os.path.join(assets, name) for name in STYLESHEETS[kind]]
    if kind == "documentation":
        material = sorted(glob.glob(os.path.join(assets, "stylesheets", "main.*.min.css")))
        if not material:
            raise FileNotFoundError(f"no Material stylesheet in {assets}/stylesheets/")
        names.insert(0, material[-1])
    texts = []
    for name in names:
        with open(name, encoding="utf-8") as fh:
            texts.append(fh.read())
    return texts


# ── the pages ────────────────────────────────────────────────────────────────


def page_kind(html: str) -> str | None:
    """"presentation", "documentation", or None for a file that is neither."""
    if _MAIN.search(html):
        return "presentation"
    if _MATERIAL.search(html):
        return "documentation"
    return None


def site_pages(site: str) -> list[tuple[str, str]]:
    """(path, kind) for every page in the build, sorted by path."""
    pages = []
    for folder, _, files in os.walk(site):
        for name in files:
            if name.endswith(".html"):
                path = os.path.join(folder, name)
                with open(path, encoding="utf-8") as fh:
                    kind = page_kind(fh.read())
                if kind:
                    pages.append((path, kind))
    return sorted(pages)


def page_text(html: str, css_texts: list[str], kind: str) -> dict[str, set[str]]:
    """The characters of the text a page draws in each face: inside
    <main class="dg-page"> on a presentation page, GENERATED included where its
    element is; inside <body> on a documentation page. Markup, attributes,
    <script> and <style> are not text; text in a system face is not counted."""
    blocks = _STYLE.findall(html) if kind == "presentation" else []
    rules = face_rules(*css_texts, *blocks)
    found: dict[str, set[str]] = {f: set() for f in FAMILIES}

    def inside(chain) -> bool:
        if kind == "presentation":
            return any(t == "main" and "dg-page" in c for t, c in chain)
        return any(t == "body" for t, _ in chain)

    class Reader(HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=True)
            self.chain: list[tuple[str, set[str]]] = []

        def handle_starttag(self, tag, attrs):
            if tag in _VOID:
                return
            classes = set((dict(attrs).get("class") or "").split())
            self.chain.append((tag, classes))
            if kind == "presentation" and inside(self.chain):
                for name in classes & GENERATED.keys():
                    family, chars = GENERATED[name]
                    found[family] |= chars

        def handle_endtag(self, tag):
            for i in range(len(self.chain) - 1, -1, -1):
                if self.chain[i][0] == tag:
                    del self.chain[i:]
                    return

        def handle_data(self, data):
            tags = [e[0] for e in self.chain]
            if "script" in tags or "style" in tags or not inside(self.chain):
                return
            for depth in range(len(self.chain), 0, -1):
                picked = [f for compounds, f in rules if _matches(compounds, self.chain[:depth])]
                if picked:
                    if picked[-1]:
                        found[picked[-1]].update(ch for ch in data if not ch.isspace())
                    return

    reader = Reader()
    reader.feed(html)
    reader.close()
    return found


def json_strings(value) -> set[str]:
    """Every character of every string value in a JSON document."""
    if isinstance(value, str):
        return {ch for ch in value if not ch.isspace()}
    if isinstance(value, dict):
        value = list(value.values())
    if isinstance(value, list):
        return set().union(set(), *(json_strings(v) for v in value))
    return set()


# ── the fonts ────────────────────────────────────────────────────────────────


def allowed(family: str) -> set[str]:
    """What a face may show without a glyph of its own: drawn in the system face."""
    return NO_PLEX_GLYPH if family == "mono" else NO_BARLOW_GLYPH


def glyph_gaps(faces: dict, chars: dict[str, set[str]]) -> list[tuple[str, list[str]]]:
    """(face and weight, characters it cannot draw) for each one short of any.
    Prose and titles are drawn by each weight of their face and, after it, by
    Plex Symbols; code by each Plex Mono file."""
    symbols = set().union(set(), *(served(p, r) for _, p, r in faces["symbols"]))
    names = {"sans": "Barlow", "display": "Barlow Condensed", "mono": "IBM Plex Mono"}
    gaps = []
    for family in FAMILIES:
        wanted = chars[family] - allowed(family)
        weights = by_weight(faces, family)
        if not weights:
            gaps.append((f"@font-face for {names[family]}", sorted(wanted)))
        for weight, has in sorted(weights.items()):
            if family != "mono":
                has = has | symbols
            missing = sorted(ch for ch in wanted if ch not in has)
            if missing:
                label = f"{names[family]} {weight}" + ("" if family == "mono" else f" + {SYMBOLS}")
                gaps.append((label, missing))
    return gaps


def describe(chars) -> str:
    return " ".join(f"{ch!r} U+{ord(ch):04X}" for ch in chars)

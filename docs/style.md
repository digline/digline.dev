---
title: Style
seo_title: >-
  The look of digline.dev: tokens, type, colour, bricks
description: >-
  The look of digline.dev, taken from euretik.com: the colour tokens, the two
  faces and their licence, what sage, terracotta and grey mean here, the
  sizes, and the grammar of the bricks with the command that draws them.
---

# Style

The look of digline.dev, taken from euretik.com: the tokens, the faces, what each colour means here, the sizes, and the bricks. Read this page before changing anything on the site that a reader sees.

<div class="lk-style" markdown>

## Where it lives

| What | Where |
|---|---|
| The tokens, Euretik's `:root` as copied | `docs/assets/css/tokens.css` |
| The faces | `docs/assets/css/fonts.css` (Barlow), `docs/assets/fonts.css` (Plex Mono, Plex Symbols), the files in `docs/assets/fonts/` |
| The rules that read them | `docs/assets/css/look.css` (the home, the bands, focus), `docs/assets/theme.css` (the documentation, under Material's names), `docs/assets/pages.css` (the reading pages) |
| The bricks | `tools/bricks/` draws them, `docs/assets/bricks/` holds the SVGs |

`css/tokens.css` is a copy, from `euretik-website` at main `958340d`, and it does not update itself: the line at its top says so. It is not edited here. It is loaded first, before the site's own `tokens.css`, in `mkdocs.yml` (`extra_css`) and in `overrides/_shell.html`.

## The tokens

| Token | Value | | Used for |
|---|---|---|---|
| `--steel-900` | `#1C2732` | <span class="lk-swatch" style="background:#1C2732"></span> | the dark bands: the home's hero, the opening band of every other page, the band at the foot of every page |
| `--steel-800` | `#263442` | <span class="lk-swatch" style="background:#263442"></span> | links in running text, underlined; the rules inside a dark band |
| `--steel-600` | `#4B5B6B` | <span class="lk-swatch" style="background:#4B5B6B"></span> | suspended |
| `--steel-100` | `#E8ECEF` | <span class="lk-swatch" style="background:#E8ECEF"></span> | links in running text in the dark scheme |
| `--paper` | `#FFFFFF` | <span class="lk-swatch" style="background:#FFFFFF"></span> | titles on a dark band, the ground of the bricks |
| `--ink` | `#18202A` | <span class="lk-swatch" style="background:#18202A"></span> | overridden by the site's `tokens.css`: see below |
| `--soft` | `#566270` | <span class="lk-swatch" style="background:#566270"></span> | kickers and step numbers |
| `--line` | `#D5DBE0` | <span class="lk-swatch" style="background:#D5DBE0"></span> | the edge of a swatch |
| `--accent` | `#C2452D` | <span class="lk-swatch" style="background:#C2452D"></span> | terracotta: got worse, and nothing else |
| `--accent-dark` | `#A23620` | <span class="lk-swatch" style="background:#A23620"></span> | not used |
| `--amber` | `#D4956A` | <span class="lk-swatch" style="background:#D4956A"></span> | links and focus on a dark band |
| `--sage` | `#3D6B57` | <span class="lk-swatch" style="background:#3D6B57"></span> | within the noise; primary buttons and action links |
| `--sage-bg` | `#E5F0EA` | <span class="lk-swatch" style="background:#E5F0EA"></span> | not used |

The file also carries the type, `--font-display` and `--font-sans`, which no rule here reads: the site's `tokens.css` has `--display-page` and `--sans-page`, the same faces with Plex Symbols behind them (below), and the glyph check refuses Euretik's two anywhere but in `css/tokens.css`. And the measures: `--max-width` 900px, `--max-width-wide` 1180px, `--spacing-xs` to `--spacing-xl`, and `--band-pad`.

**`--ink` is the site's, not Euretik's.** Both `tokens.css` files declare it on `:root`, and the site's is loaded second, so it wins on every page: it has a value for the dark scheme, `#e6e9ee`, and Euretik's has none — loaded last, Euretik's `#18202A` would be the text colour on a dark ground. The site's own amber, which had the same problem the other way round, is called `--caution`, so `var(--amber)` is Euretik's everywhere.

The values Euretik writes by hand rather than in its tokens, and the only other colours this look uses:

| Value | | Used for |
|---|---|---|
| `#C3CCD4` | <span class="lk-swatch" style="background:#C3CCD4"></span> | paragraphs on a dark band (`--lk-on-dark`) |
| `#8FC4A8` on `#1C2732` | <span class="lk-swatch" style="background:#8FC4A8"></span> | a label on a dark band (`--lk-label-bg`, `--lk-label-ink`); also an action link in the dark scheme |
| `#FBE4DC` | <span class="lk-swatch" style="background:#FBE4DC"></span> | paragraphs on a terracotta band (`--lk-on-terracotta`) |

A primary button's hover is the sage mixed with `--steel-900`, and a ghost button's is `--paper` at 10%: mixtures of two tokens, not new colours.

## The faces

Titles are **Barlow Condensed**, 500 and 600. Text is **Barlow**, 400, 500 and 600. Each weight in its latin and latin-ext subsets, the same files and ranges Google Fonts serves, served from this site: no face and no stylesheet is fetched from anyone else.

<p class="lk-sample-display">Barlow Condensed 600: Worse, or just noise?</p>
<p class="lk-sample-display lk-sample-display--500">Barlow Condensed 500: Worse, or just noise?</p>
<p class="lk-sample-text">Barlow 400: a check that asks for a noise floor gets one, measured from its reference&rsquo;s own samples. <i>Barlow 500.</i> <b>Barlow 600.</b></p>

Code is **IBM Plex Mono**, 400 and 500, the one IBM Plex face the pages show: cut by `tools/subset-fonts.py` to a fixed repertoire and the characters the code on the pages uses.

**Symbols outside Barlow's subsets come from Plex Sans.** A few the pages use, such as → ≥ ≈ ↔ ≤ ⅔, are in neither the latin nor the latin-ext subset, nor is ẞ, which a German page may write. They are drawn by *Plex Symbols*: IBM Plex Sans 400 cut to exactly those characters, declared in `fonts.css` with a `unicode-range` of those code points only, and placed after Barlow and Barlow Condensed in `--sans-page` and `--display-page`. A character neither has, ∧ today, is drawn in the system face and listed in `NO_BARLOW_GLYPH` in `tools/plex.py`. `tools/check-glyphs.py` fails the build on any character a page shows outside Barlow and Plex Symbols, or outside Plex Mono in code, the two lists aside. To add a character: write it in the page, then run `make docs`, `uv run tools/subset-fonts.py` (it cuts Plex Symbols again and rewrites its `unicode-range`) and `make build`, and commit `docs/assets/fonts/` and `docs/assets/fonts.css`. If Plex Sans does not have it either, the script stops and names it: add it to `NO_BARLOW_GLYPH`, saying where it appears, or change the text.

## What the colours mean

On digline.dev the meaning is the reverse of euretik.com's:

> Sage `#3D6B57` means within the noise, and it is also the colour of primary buttons and of action links. Terracotta `#C2452D` means got worse, and only that: never on a button, a link or a decoration. Steel grey `#4B5B6B` means suspended. Links in running text are `--steel-800`, underlined; on a dark band, links and focus are amber `#D4956A` and titles are white. Focus is visible everywhere.

<div class="lk-demo" markdown>
<a class="lk-btn lk-btn--primary" href="../start/">Start</a><a class="lk-btn lk-btn--ghost" href="../product/examples/support-agent/">See the agent example</a>

A paragraph on a dark band, with [a link](product/agents.md) and <span class="lk-label">a label</span>.
</div>

## The sizes

- **Buttons** are pills: radius 999px, padding .85rem 1.9rem, a 2px border, text 1.05rem at 600.
- **Titles**: `h1` clamp(2.9rem, 7.2vw, 5.6rem), `h2` clamp(2.1rem, 4.6vw, 3.5rem), `h3` 1.6rem; line height 1.02.
- **Body**: 18px, line height 1.6; a paragraph is at most 68ch wide.
- **Containers**: 1180px for a section, 900px for text.
- **Bands**: padding clamp(3.5rem, 8vw, 7rem) above and below.
- **The documentation** keeps the body, the 68ch and the faces, one step down in the titles so a page of reference stays dense: the page title in its dark band takes the `h2` measure, `h2` runs from 25.6px to 33.6px, `h3` is 22px. Code, tables and admonitions are a size under the text; every box has a 6px radius and no shadow; admonitions are neutral, a warning alone in the site's caution colour.

## The bricks

Small cubes in axonometry, three faces each in three tones. The geometry is Euretik's `bricks.js`, copied without changes into `tools/bricks/bricks.js`.

- **The grid** is `{ cx, oy, a, b, c }`: the origin, half a side in x, half a side in y, the height. The values are `a: 11, b: 5.5, c: 9`.
- **`b` is always half of `a`**: a 2:1 projection.
- **Three tones per cube**: the top in the full colour, the left face × 0.82, the right × 0.62.
- **Drawing order**: `z × 100 + x + y`, lowest first.
- **The body of a column** alternates three light greys, `#E8ECEF`, `#DCE2E7`, `#F3F5F7`; the top carries the meaning. A column that got worse is terracotta all the way down.
- **The floor**: the same grid with `c: 3`, tiles `#D5DBE1` and `#E2E7EB`.
- **The frame** of a small scene: `viewBox="30 20 180 112.5"`.
- **`boxIso()`** draws any box with the same three faces.
- **Motion**: CSS only, a 9-second cycle, off under `prefers-reduced-motion`. A small scene does not move.
- **Every SVG** has `role="img"` and an `aria-label`.

The scenes, one module each in `tools/bricks/scene/`:

<div class="lk-bricks" markdown>
![The hero: six columns of bricks, four ending in sage, one low and terracotta, one ending in grey](assets/bricks/hero.svg)

`hero.mjs`, the home's hero: four columns within the noise, one low that got worse, one suspended. It moves.

![The noise band: a see-through band across two columns, the sage one ending inside it, the terracotta one below it](assets/bricks/noise-band.svg)

`noise-band.mjs`, step 3 of "How it works" on the home: the noise as a band, one column inside it and one below. It does not move.
</div>

The three doors on the home have no glyph: they are text.

To draw them again after changing a scene, `bricks.js` or `tools/bricks/build.mjs`, and commit `docs/assets/bricks/`:

```sh
make bricks
```

It runs `node tools/bricks/build.mjs`, which writes every scene into `docs/assets/bricks/`, then `python3 tools/check-bricks.py`, which draws them again into a scratch folder and fails when a committed SVG is stale. CI runs the check after the build, so the MkDocs build itself never needs Node.

## Licence of the faces

Barlow and Barlow Condensed are © 2017 The Barlow Project Authors, under the SIL Open Font License, Version 1.1. The licence is beside the files, in `docs/assets/fonts/OFL.txt`. IBM Plex Mono and IBM Plex Sans, from which Plex Symbols is cut, are under the same licence, in `OFL-IBM-Plex-Mono.txt` and `OFL-IBM-Plex-Sans.txt` in the same folder.

</div>

# The digits' fonts

How the BarDot digits get onto the watch: as bitmap fonts of our own, one per design, layout and
screen resolution, drawn from the mock's geometry. Why fonts and not shapes drawn in code is in
[Rendering](../design/rendering.md); which screens and why, in [Devices](../design/devices.md).

## Contents

- [The pipeline](#the-pipeline)
- [Targets](#targets)
- [What a font holds](#what-a-font-holds)
- [The size of a digit](#the-size-of-a-digit)
- [Whole pixels](#whole-pixels)
- [The fonts as drawn](#the-fonts-as-drawn)
- [Adding a resolution or a design](#adding-a-resolution-or-a-design)
- [On the watch](#on-the-watch)

## The pipeline

1. **The geometry.** `tools/export-geometry.py` runs the [mock](../design/mock/index.html) in headless
   Chrome with `tools/export-geometry.js` added to its script, and writes `design/geometry.json`: for each
   Lite design, every digit's bar and dots as polygons in design units (a digit is 92 high), placed and
   leaned exactly as the mock draws them, each with its role (the bar, or a dot with its row and side).
   The mock stays the reference; the export is redone when a design or the mock changes. The file
   records the SHA-256 of every file it was exported from (the mock, the exporter and its script, each
   design's saved settings): `make fonts` and `make check-fonts` stop while any of them differs, so a
   changed design cannot pass with fonts drawn from its old export.
2. **The fonts.** `tools/make-fonts.py` draws the fonts from `design/geometry.json` alone, with Pillow,
   into `resources-<shape>-<W>x<H>/fonts/` for each screen: the size from the layout, every bar and dot
   placed on whole pixels, the coverage sampled 16 x 16 to a pixel and kept as greys (`monkeyc` takes a
   glyph's coverage from its brightness, not its alpha).
3. **The check.** `make check-fonts`, part of `make check`, draws them again and compares them with the
   committed ones, pixel by pixel, and fails on a file that differs, is missing, or is not drawn by the
   tool; a PNG that does not decode (a Git LFS pointer, in a clone without LFS) counts as different, and
   `make fonts` replaces it. Fonts in any other `resources-<qualifier>/` fail too: a build picks them by
   the directory's name, so those of a dropped screen would still ship. `make fonts` removes the ones it
   drew itself, and names any other file. It needs no Chrome and no SDK, only Pillow 11.3.0 (`tools/requirements.txt`): another Pillow may
   save a PNG differently. The check gives the same result on macOS and on Linux (checked in
   `python:3.12-slim`, `linux/amd64`).

## Targets

| Command | Does |
|:--|:--|
| `make fonts` | draws every font from `design/geometry.json` |
| `make check-fonts` | checks that the committed fonts are what `make fonts` draws |
| `make fonts-geometry` | exports `design/geometry.json` from the mock, with Google Chrome; then run `make fonts` |

`GRAPHICS_PYTHON` names the Python whose Pillow draws the fonts; by default the
`garmin-graphics-generator` environment's, else `python3`. Install Pillow in another with
`pip install -r tools/requirements.txt`. `CHROME`, in the environment, names another Chrome binary for
`make fonts-geometry`.

## What a font holds

Each font is named `<Design><Layout>`: `GeometricLine`, `RoundishUprightStacked`, and so on, ten in
all for Lite's five designs (issue #17). A font has the ten digits, `0` to `9`, each glyph as high as
the digit. A monotype design's glyphs are all as wide as its slot; a variable-width design's
(Roundish upright) each as wide as the digit. The advance is that width and holds no gap: the face
places each digit itself.

Beside the fonts, `metrics.json` (resource `FontMetrics`) gives each font's numbers, in pixels:
`[height, gap, rows, inside, apart, advances of 0 to 9]`.

- **height**: a digit's height.
- **gap**: between the advances of two digits side by side: the design's `s` at the font's scale,
  widened where needed (below). In one line the hours and minutes are the same gap apart: their colours
  tell them apart (issue #4).
- **rows**: between the stacked layout's two rows, the design's `s`, not widened.
- **inside**: the widest white between a dot and its stem inside a digit, measured on the drawn
  outlines along the row through the dot's centre, so a waisted stem's narrowing counts.
- **apart**: the least separation of two digits' ink side by side, `gap` apart, over every pair of
  digits.
- The rule (issue #4): `apart` is at least twice `inside`, compared in whole pixels with `inside`
  rounded up and `apart` down (with a hair of slack for floating-point sums), so the metrics' integers
  hold it as the unrounded measures do; every mode of the tool, `--check` included, also checks it on
  the unrounded measures. Where the design's `s` falls short, the tool widens `gap` a pixel at a time;
  where the wider time then leaves the screen, it draws the font a hundredth smaller at a time
  until every time fits. The measuring is the tool's, on the outlines; the unit tests check that the
  integers `FontMetrics` gives the watch hold the rule, so a stale or hand-edited `metrics.json` fails.
- Every digit's ink is inside its advance. The watch draws a glyph only from its pen position to its
  advance and cuts ink outside it, a negative `xoffset` included (seen in the simulator), so where a part
  reaches past the slot (a leaning digit's outer dots, moved for their pixel of white) the cell is
  widened to the ink: for a monotype design, every digit's cell alike.

`source/utils/Layout.mc` places the four digits from these numbers, and `LayoutTest` checks, for every
font on the product's screen, that every one of the 1,440 times stays on the screen: inside the circle
of a round one, inside the edges of a rectangular one. The tool makes the same check (`fits`) as it
draws.

## The size of a digit

A digit is as large as the time's share of the screen allows, the width and the height taken apart
(`SHARES` in `tools/make-fonts.py`):

| Screen | In one line: the four digits' width | a digit's height | Stacked: a row's width | a digit's height |
|:--|:--|:--|:--|:--|
| Round | **88 % of the width** | 50 % | 68 % of the width | **33 %** |
| Rectangular | **88 % of the width** | 50 % | 88 % of the width | **33 % of the height** |

The round shares are the mock's (its `face()`). Its 68 % keeps the corners of the two rows inside the
circle, and it is what bounds the wider designs there. A rectangle has no circle to clear, so a row may
be as wide as the one-line time: the width then bounds the one-line time, and the height the stacked
one, in every design but one (Roundish upright on the Venu Sq 2, where the width bounds it 2 px sooner).
The time is centred on both kinds of screen, across and down.

- **A monotype design** takes these shares as the mock measures the time: per design unit, in one line
  min(0.88 of the width / (2 *pair* + 2 *s* + 8), 0.5 of the height / 92), stacked min(the row's share
  of the width / *pair*, 0.33 of the height / 92), where *pair* is two digit slots and the gap *s*
  between them.
- **A variable-width design** (Roundish upright, `space` `var`) is not as wide as that, so it is sized by
  its widest actual time over the 1,440, with the gap the rule gives: that time takes the row's share of
  the width, under the same height limits. Its widest time has four of its widest digits (`22:55`), so in
  one line the gain is the mock's extra gap between hours and minutes (45 to 47 px at 280, 66 to 71 at
  416); stacked, its widest row is two of its widest digits, the mock's own measure, and on a round screen
  it is a pixel smaller.

## Whole pixels

The tool does what [Devices](../design/devices.md#small-screens) suggests as (c): it places every bar and
dot on whole pixels, as a font's hinting would.

- Every dot of a design gets one size in whole pixels, every stem one width; each is moved and scaled by
  a fraction of a pixel so that its box starts and ends on pixel edges. The dots of a row share the
  row's pixels, in every digit.
- Where the design leaves white between two parts (the three dots of an 8, a dot and its stem), at least
  one whole pixel of it stays black: the dots shrink a pixel, or move a pixel outward, if rounding
  closed it. Where parts overlap (Notation's dots on their stems), at least a pixel still overlaps.
- A leaning stem (Waisted slanted, 3°) cannot have whole-pixel edges; its box is still snapped.

So the 8's dots of Rounded Robotic in one line, 2.3 px apart at 280 by the design, are 2 whole pixels
apart there, and Roundish upright's in one line, about 1.7 px at its size there, keep 1. The white left between dot rows, the narrowest
feature, is in the second table below. It is 1 px only in Roundish upright's one line at 260 and 280,
and 2 px or more everywhere else.

## The fonts as drawn

In pixels, per screen (`tools/make-fonts.py --report` prints these, with the rest of the metrics). The
nine screens are the products' ([Devices](devices.md)).

**A digit's height.** One marked * is drawn 2 or 3 % smaller than its share of the screen, so that the
time fits with its widened gap; one marked † is a variable-width design's, sized by its widest time
([above](#the-size-of-a-digit)).

| Font | 260 | 280 | 360 | 390 | 416 | 454 | 466 | 320 × 360 | 448 × 486 |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| `GeometricLine` | 54 | 58 | 75 | 81 | 87 | 95 | 97 | 67 | 93 |
| `GeometricStacked` | 86 | 92 | 119 | 129 | 137 | 150 | 154 | 119 | 160 |
| `NotationLine` | 60 | 64 | 83 | 90 | 96 | 104 | 107 | 74 | 103 |
| `NotationStacked` | 86 | 92 | 119 | 129 | 137 | 150 | 154 | 119 | 160 |
| `RoundedRoboticLine` | 48 | 52 | 67 | 72 | 77 | 84 | 87 | 59 | 83 |
| `RoundedRoboticStacked` | 82 | 88 | 114 | 123 | 131 | 143 | 147 | 119 | 160 |
| `RoundishUprightLine` | 44† | 47† | 62† | 67† | 71† | 77† | 80† | 54† | 76† |
| `RoundishUprightStacked` | 74† | 79† | 101† | 110† | 117† | 129† | 131† | 117† | 160† |
| `WaistedSlantedLine` | 51 | 55 | 71 | 77 | 82 | 89 | 92 | 63 | 88 |
| `WaistedSlantedStacked` | 83* | 90* | 116* | 125* | 133* | 145* | 151* | 119 | 160 |

**The white between the 8's dot rows**, the narrowest feature:

| Font | 260 | 280 | 360 | 390 | 416 | 454 | 466 | 320 × 360 | 448 × 486 |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| `GeometricLine` | 4 | 5 | 7 | 7 | 7 | 8 | 9 | 6 | 9 |
| `GeometricStacked` | 8 | 8 | 11 | 12 | 13 | 13 | 14 | 11 | 14 |
| `NotationLine` | 3 | 3 | 5 | 5 | 5 | 6 | 6 | 4 | 5 |
| `NotationStacked` | 5 | 5 | 7 | 7 | 8 | 8 | 8 | 7 | 9 |
| `RoundedRoboticLine` | 2 | 2 | 2 | 3 | 3 | 3 | 4 | 3 | 4 |
| `RoundedRoboticStacked` | 4 | 4 | 5 | 5 | 5 | 6 | 6 | 5 | 7 |
| `RoundishUprightLine` | 1 | 1 | 2 | 2 | 3 | 3 | 3 | 2 | 2 |
| `RoundishUprightStacked` | 3 | 3 | 4 | 4 | 4 | 4 | 5 | 4 | 6 |
| `WaistedSlantedLine` | 4 | 5 | 7 | 7 | 8 | 8 | 8 | 6 | 8 |
| `WaistedSlantedStacked` | 7 | 8 | 10 | 11 | 12 | 14 | 14 | 11 | 14 |

**The gap between digits.** One marked * is widened past the design's `s` (in brackets) by the rule
[above](#what-a-font-holds).

| Font | 260 | 280 | 360 | 390 | 416 | 454 | 466 | 320 × 360 | 448 × 486 |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| `GeometricLine` | 9 | 10 | 13 | 14 | 15 | 16 | 17 | 12 | 16 |
| `GeometricStacked` | 15 | 16 | 21 | 22 | 24 | 26 | 27 | 21 | 28 |
| `NotationLine` | 13 | 14 | 18 | 20 | 21 | 23 | 23 | 16 | 22 |
| `NotationStacked` | 19 | 20 | 26 | 28 | 30 | 33 | 33 | 26 | 35 |
| `RoundedRoboticLine` | 8 | 9 | 12 | 13 | 13 | 15 | 15 | 10 | 14 |
| `RoundedRoboticStacked` | 14 | 15 | 20 | 21 | 23 | 25 | 26 | 21 | 28 |
| `RoundishUprightLine` | 18* (14) | 18* (15) | 21* (20) | 25* (22) | 25* (23) | 28* (25) | 28* (26) | 21* (18) | 26* (25) |
| `RoundishUprightStacked` | 24 | 26 | 36* (33) | 37* (36) | 42* (38) | 43* (42) | 44* (43) | 42* (38) | 54* (52) |
| `WaistedSlantedLine` | 14* (9) | 16* (10) | 20* (12) | 20* (13) | 22* (14) | 24* (16) | 24* (16) | 18* (11) | 24* (15) |
| `WaistedSlantedStacked` | 22* (14) | 24* (16) | 30* (20) | 32* (22) | 36* (23) | 40* (25) | 38* (26) | 34* (21) | 40* (28) |

A build carries its own screen's ten fonts: 15 KB of PNGs at 260, 27 KB at 416, 33 KB at 448 × 486.

## Adding a resolution or a design

- **A resolution:** a line in `SCREENS` in `tools/make-fonts.py`, as Connect IQ's device family names it
  (`('round', 454, 454)`, `('rectangle', 320, 360)`), then `make fonts`. A product whose screen is
  missing fails to build, for want of its fonts. CI then builds and tests a product with the new screen
  by itself ([CI](development.md#ci)). To drop a screen, take its line out and run `make fonts`, which
  removes its fonts.
- **A design:** its slug in `DESIGNS` in `tools/export-geometry.py`, `make fonts-geometry` and `make
  fonts`, then its name in `Designs.NAMES` and its two fonts in `Fonts.id` (`source/`), in the same
  order, and its value of the *Design* setting ([Settings in the code](development.md#settings-in-the-code)). `FontsTest` measures every font the face names against its metrics.

## On the watch

`Fonts` loads the chosen design's font for the layout and its row of `FontMetrics`, once. At each update
the face draws the four digits with one `drawText` each, in the theme's two colours from the one font,
since `setColor` tints a glyph. An update allocates nothing for it: the digits'
strings are a constant table, and `Layout.place` writes into an array the face keeps. The design, the
layout and the colours are the wearer's [settings](settings.md); when the design or the layout changes, the
old font is let go before the new one is loaded, so one font is held at a time.

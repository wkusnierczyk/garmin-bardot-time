# The digits' fonts

How the BarDot digits get onto the watch: as bitmap fonts of our own, one per design, layout and
screen resolution, drawn from the mock's geometry. Why fonts and not shapes drawn in code is in
[Rendering](../design/rendering.md); which screens and why, in [Devices](../design/devices.md).

## Contents

- [The pipeline](#the-pipeline)
- [Targets](#targets)
- [What a font holds](#what-a-font-holds)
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
   `make fonts` replaces it. It needs no Chrome and no SDK, only Pillow 11.3.0 (`tools/requirements.txt`): another Pillow may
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
  where the wider time then leaves the round screen, it draws the font a hundredth smaller at a time
  until every time fits. The measuring is the tool's, on the outlines; the unit tests check that the
  integers `FontMetrics` gives the watch hold the rule, so a stale or hand-edited `metrics.json` fails.
- Every digit's ink is inside its advance. The watch draws a glyph only from its pen position to its
  advance and cuts ink outside it, a negative `xoffset` included (seen in the simulator), so where a part
  reaches past the slot (a leaning digit's outer dots, moved for their pixel of white) the cell is
  widened to the ink: for a monotype design, every digit's cell alike.

`source/utils/Layout.mc` places the four digits from these numbers, and `LayoutTest` checks, for every
font on the product's screen, that every one of the 1,440 times stays on the round screen.

**Round screens only, for now.** The tool's fit check (`fits`) and its sizing take a round screen
whose side is the smaller of width and height, and `SCREENS` holds round screens alone. Rectangular
screens are in (#5), but need the rectangular layout first: until it lands, a rectangle in `SCREENS`
would be fitted against a circle. `LayoutTest` already checks a rectangle against its edges.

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
feature, is in the table below.

## The fonts as drawn

Heights, gaps and the white between the 8's dot rows, in pixels (`tools/make-fonts.py --report` prints
them, with the rest of the metrics). A gap marked * is widened past the design's `s` (in brackets) by the
rule above; a height marked * is drawn smaller than the mock's (by 3 % at 280 and at 416) so that the
widened time fits; a height marked † is a variable-width design's, sized by its widest time (below):

| Font | 280: height | gap | 8's rows | 416: height | gap | 8's rows |
|:--|--:|--:|--:|--:|--:|--:|
| `GeometricLine` | 58 | 10 | 5 | 87 | 15 | 7 |
| `GeometricStacked` | 92 | 16 | 8 | 137 | 24 | 13 |
| `NotationLine` | 64 | 14 | 3 | 96 | 21 | 5 |
| `NotationStacked` | 92 | 20 | 5 | 137 | 30 | 8 |
| `RoundedRoboticLine` | 52 | 9 | 2 | 77 | 13 | 3 |
| `RoundedRoboticStacked` | 88 | 15 | 4 | 131 | 23 | 5 |
| `RoundishUprightLine` | 47† | 18* (15) | 1 | 71† | 25* (23) | 3 |
| `RoundishUprightStacked` | 79† | 26 | 3 | 117† | 42* (38) | 4 |
| `WaistedSlantedLine` | 55 | 16* (10) | 5 | 82 | 22* (14) | 8 |
| `WaistedSlantedStacked` | 90* | 24* (16) | 8 | 133* | 36* (23) | 12 |

A monotype design's size is the mock's: in one line a digit is min(0.88 / (2 *pair* + 2 *s* + 8),
0.5 / 92) of the screen's side per design unit, stacked min(0.68 / *pair*, 0.33 / 92), where *pair* is
two digit slots and the gap *s* between them (the mock's `face()`). That sizes by the widest digit,
which a variable-width design's digits mostly are not, so a variable-width design (Roundish upright,
`space` `var`) is sized by its widest actual time over the 1,440, with the gap the rule gives: that
time takes 0.88 of the side in one line, and the wider of the two rows 0.68 stacked, under the same
height limits. Its widest time has four of its widest digits (`22:55`), so in one line the gain is the
mock's extra gap between hours and minutes (45 to 47 px at 280, 66 to 71 at 416); stacked, its widest
row is two of its widest digits, the mock's own measure, and is a pixel smaller. A build carries its
own screen's ten fonts: 17 KB of PNGs at 280, 27 KB at 416.

## Adding a resolution or a design

- **A resolution:** a line in `SCREENS` in `tools/make-fonts.py`, as Connect IQ's device family names it
  (`('round', 454, 454)`), then `make fonts`; a round one only, until the rectangular layout lands
  (above). A product whose screen is missing fails to build, for
  want of its fonts. The tests then check the new screen's fonts on that product.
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

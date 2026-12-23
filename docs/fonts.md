# The digits' fonts

How the BarDot digits get onto the watch: as bitmap fonts of our own, one per design and
screen resolution, drawn from the mock's geometry. Why fonts and not shapes drawn in code is in
[Rendering](../design/rendering.md); which screens and why, in [Devices](../design/devices.md).

## Contents

- [The pipeline](#the-pipeline)
- [Targets](#targets)
- [What a font holds](#what-a-font-holds)
- [Spacing](#spacing)
- [The size of a digit](#the-size-of-a-digit)
- [Premium's largest digits](#premiums-largest-digits)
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
   into `resources-<shape>-<W>x<H>/fonts/` for each screen, and [Premium's](#premiums-largest-digits) into
   `premium/resources-<shape>-<W>x<H>/fonts/`: the size and the gaps from the [spacing](#spacing) rules, every bar and dot
   placed on whole pixels, the coverage sampled 16 x 16 to a pixel and kept as greys (`monkeyc` takes a
   glyph's coverage from its brightness, not its alpha).
3. **The check.** `make check-fonts`, part of `make check`, draws them again and compares them with the
   committed ones, pixel by pixel, and fails on a file that differs, is missing, or is not drawn by the
   tool; a PNG that does not decode (a Git LFS pointer, in a clone without LFS) counts as different, and
   `make fonts` replaces it. Fonts in any other `resources-<qualifier>/`, at the top or in `premium/`, fail too: a build picks them by
   the directory's name, so those of a dropped screen would still ship. A font declared
   anywhere else in a resource directory of either edition fails as well: from `resources/`, Lite would carry it. `make fonts` removes the ones it
   drew itself, and names any other file. It needs no Chrome and no SDK, only Pillow 11.3.0 (`tools/requirements.txt`): another Pillow may
   save a PNG differently. `make test-graphics`, part of `make check` too, holds the committed fonts and
   their metrics to the [spacing](#spacing) rules, at every time of day on every screen. The check gives the same result on macOS and on Linux (checked in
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

Each font is named after its design: `Geometric`, `RoundishUpright`, and so on, five in all for Lite
(issue #17). Both layouts draw the same digits, so a design has one font a screen. It has the ten digits,
`0` to `9`, each glyph as high as the digit and exactly as wide as its ink: every bar and dot is on
whole pixels ([below](#whole-pixels)), so the ink's box is too. The advance is that width and holds no gap,
since the face places each digit itself. The watch draws a glyph only from its pen position to its advance
and cuts ink outside it, a negative `xoffset` included (seen in the simulator), so no ink may be outside.

Beside the fonts, `metrics.json` (resource `FontMetrics`) gives each font's numbers, 35 of them:

| Numbers | In | What |
|:--|:--|:--|
| 1 | pixels | a digit's height |
| 1 | pixels | the digit gap, between two digits side by side |
| 1 | pixels | in one line, the gap between the hours and the minutes |
| 1 | pixels | stacked, from the line both rows share to the digit on either side of it |
| 1 | pixels | stacked, the gap between the two rows |
| 10 | pixels | the ink's width of each digit, 0 to 9 |
| 10 | 1/4096 of a pixel | each digit's lead: from its ink's left edge to its box's left side |
| 10 | 1/4096 of a pixel | each digit's span: from its box's left side to its right one |

The tool works all of them out, so the watch only adds them up (`source/utils/Layout.mc`).

Premium's `metrics.json` takes the place of Lite's in its build. It has the same rows, and one for each of
[its own fonts](#premiums-largest-digits), and every row has 11 numbers more, for the [columns](#columns)
(`premium/source/Columns.mc`):

| Numbers | In | What |
|:--|:--|:--|
| 1 | pixels | from the middle column of the tens to that of the ones |
| 10 | pixels | each digit's ink's left edge among the tens, from the middle of the screen (negative: to its left) |

## Spacing

Every gap is measured between the digits themselves, ink to ink, and not between slots of equal width,
whose empty sides make the gaps look uneven (issue #21).

**The digit gap** is each design's own, and `DESIGNS` in `tools/make-fonts.py` is the one place that says
it. It is wider than the space inside a digit, so that a digit holds together and two stand apart:

| Design | Digit gap | Why |
|:--|:--|:--|
| Waisted slanted | 1.5 × the space inside a digit | its waisted bars leave enough inside: 8 px of gap at 280 |
| Roundish upright | 1.5 × | the same: 9 px at 280 |
| Geometric | 2 × | its space inside is small: 1.5 × leaves only 6 px at 280 |
| Rounded Robotic | 2 × | the smallest space inside: 1.5 × leaves only 4 px at 280 |
| Notation | 8 units, a digit being 92 high | its dots touch their bars, so there is no space inside to multiply; below 8, the 2 and the 3 of 23:59 start to join |

**The space inside a digit** is the average white between a dot and its bar, level with the dot's centre,
over all the dots of the ten digits, as drawn on whole pixels. A waisted bar's narrowing counts.

**The other gaps** follow from the digit gap, alike in every design, each rounded to whole pixels:

- **In one line**, the hours and the minutes are 1.5 digit gaps apart. The time is centred each minute, so it
  moves when a digit changes to one of another width.
- **Stacked**, both rows share one vertical line: the tens end, and the ones start, 0.75 digit gaps from it.
  The rows are 2 digit gaps apart. The whole time is then centred on the screen, by the box around both rows, to
  half a pixel. So 20:50, whose 2 and 5 are wide and whose 0s are a single dot, does not lean to the left.

**A leaning design** (Waisted slanted, 3°) is measured between leaning boxes: two digits are as far apart
as the slanted sides of the boxes around them. Measured upright, the head of one and the
foot of the other would decide, and the gaps would look uneven. Those sides fall between pixels, hence
the fractions in the metrics; each digit goes to the nearest pixel, so a gap can be a pixel off.
Stacked, the common line is upright, and so are the boxes.

### Columns

Premium's other alignment of the stacked rows (issue #22). A digit has three columns, the left dots, the stem
and the right dots, and the middle ones line up in both rows; the dots of 0 and 8 are in the middle one. So:

- each digit is placed by its middle column: the middle of its stem's box, which for a leaning stem is its middle
  at half its height, or the middle of the dots' box for 0 and 8;
- the two lines of stems are equally far from the middle of the screen, and never move;
- they are as close as one digit gap between the slots allows, a slot being as wide as the widest digit on
  either side of its stem. The stems must be on whole pixels on both sides of the middle, which may take up to
  a pixel more on each side;
- a 0 or an 8 that would fall between two pixels goes to the nearest, a half to the left;
- the rows are 2 digit gaps apart, as on the centre line.

### What holds the rules

- `make check`: the fonts redrawn and compared; the figures of the two reference screens, 416 and 280 px, as
  they were decided on a mock-up; on every screen and at every time, the gaps in one line; the boxes they are measured
  between, against the pixels of the digits as drawn; and the widest time within its share of the width.
- `make check` again, for Premium: every time fits in both alignments and both sizes on every screen; the middle columns,
  measured on the pixels of the digits as drawn, line up, symmetric about the middle; and the columns of the
  two reference screens are where the mock-up has them.
- The tool itself, in every mode, stops if two digits side by side touch: for each of the 100 pairs, at least
  one clear pixel between their ink in every row, corners included.
- `LayoutTest`, on the product's own screen, for every design at each of the 1,440 times: the whole time on the
  screen in both layouts, measured on the ink; equal gaps in one line, and 1.5 of them between the hours and
  the minutes; both stacked rows on the common line, and their box centred; and no pair of digits touching.
- `StackedTest`, in Premium, the same check of the 1,440 times in both alignments and both sizes, and of the
  columns' symmetry and gap, on the product's own screen.

18 is a bar and three dots, as 6 is, so at these gaps only the width of a gap tells the two apart in one line
(18:16).

## The size of a digit

The digits are as large as one line allows: **the widest of the 1,440 times takes 88 % of the screen's
width**, its gaps included. A digit is also at most half the height of the screen, which none comes near. The
size is the first that fits, coming down in steps of half a per cent, and the gaps and the digits' boxes are
whole pixels, so the widest time comes to between 86 and 88 % (`tools/make-fonts.py --report` prints it for each font).

Were some time to leave the screen at that size, in either layout, the tool would draw the font a hundredth
smaller, again, until every time fits (`fits`, which repeats `LayoutTest`'s check). None does, on any of the nine
screens.

The stacked time uses the same digits, so it takes 43 or 44 % of a round reference screen's width. **A
rectangular screen follows the same rules**: its width bounds the one line. Stacked, the time is a compact
block in the middle: 42 to 45 % of the width and, depending on the design, 39 to 54 % of the height
on the Venu Sq 2 (320 × 360); 43 to 45 % and 41 to 56 % on the Venu X1 (448 × 486). Notation, whose digits
are the narrowest for their height, is the tallest.

## Premium's largest digits

Premium's *Stacked size*, *Largest* (issue #22), has fonts of its own, named `<Design>Largest`: **the digits as
large as every time of day fits the screen**, stacked. They are in `premium/resources-<shape>-<W>x<H>/fonts/`,
on Premium's resource path alone, so Lite carries neither them nor their metrics. The gaps follow the same
[rules](#spacing) from the digit gap at that size.

The size comes down from 42 % of the screen's height in steps of half a per cent of that, to the first at
which every time fits. On a round screen the circle is the bound: some digit of some time comes within a
few pixels of it. **On a rectangular screen the time takes at most 88 % of the width**, as one line does, **and
of the height**: its corners are round, so digits up to its edges would be cut there. The height bounds
Geometric and Notation, the narrow designs, and the width the other three.

**One font serves both alignments, unless that costs the columns more than 2 % of a digit's height.**
The centre line needs a little more room than the columns, since the whole time moves to stay centred, so
its digits are smaller, by up to 4 pixels on a round screen and up to 9 on a rectangular one. Where sharing one
font would cost the columns more than 2 %, they have a font of their own, `<Design>LargestColumns`: 13 of the 45
pairs of design and screen. Which ones differs from screen to screen, so `Largest` (`premium/source/Largest.mc`)
asks the build whether it has one; no font is there twice.

**A digit's height**, in pixels; blank where the design's columns share the font above:

| Font | 260 | 280 | 360 | 390 | 416 | 454 | 466 | 320 × 360 | 448 × 486 |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| `GeometricLargest` | 87 | 94 | 120 | 129 | 140 | 152 | 157 | 140 | 188 |
| `GeometricLargestColumns` |  |  |  | 133 |  |  |  |  |  |
| `NotationLargest` | 97 | 104 | 133 | 144 | 155 | 169 | 174 | 145 | 196 |
| `NotationLargestColumns` |  |  |  | 147 |  |  |  |  |  |
| `RoundedRoboticLargest` | 85 | 92 | 118 | 129 | 136 | 151 | 155 | 136 | 191 |
| `RoundedRoboticLargestColumns` | 87 |  |  |  | 139 |  |  | 139 |  |
| `RoundishUprightLargest` | 78 | 83 | 108 | 117 | 126 | 136 | 140 | 122 | 170 |
| `RoundishUprightLargestColumns` | 80 | 85 |  |  |  | 139 | 143 | 128 | 179 |
| `WaistedSlantedLargest` | 83 | 88 | 115 | 124 | 132 | 144 | 148 | 130 | 185 |
| `WaistedSlantedLargestColumns` |  | 90 |  |  |  |  |  | 136 |  |

**The digit gap:**

| Font | 260 | 280 | 360 | 390 | 416 | 454 | 466 | 320 × 360 | 448 × 486 |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| `GeometricLargest` | 11 | 12 | 15 | 17 | 18 | 20 | 20 | 18 | 24 |
| `GeometricLargestColumns` |  |  |  | 17 |  |  |  |  |  |
| `NotationLargest` | 8 | 9 | 12 | 13 | 13 | 15 | 15 | 13 | 17 |
| `NotationLargestColumns` |  |  |  | 13 |  |  |  |  |  |
| `RoundedRoboticLargest` | 8 | 9 | 11 | 12 | 14 | 14 | 15 | 13 | 19 |
| `RoundedRoboticLargestColumns` | 8 |  |  |  | 13 |  |  | 13 |  |
| `RoundishUprightLargest` | 15 | 16 | 20 | 22 | 23 | 25 | 26 | 23 | 32 |
| `RoundishUprightLargestColumns` | 14 | 16 |  |  |  | 26 | 26 | 24 | 33 |
| `WaistedSlantedLargest` | 11 | 12 | 16 | 17 | 18 | 20 | 21 | 18 | 26 |
| `WaistedSlantedLargestColumns` |  | 13 |  |  |  |  |  | 19 |  |

Premium's build carries its screen's fonts beside Lite's five: 12 to 25 KB of PNGs more on a round screen, 26 KB
at 320 × 360 and 30 KB at 448 × 486. One font at a time is loaded, as in Lite.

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

So the white between the dots of an 8, the narrowest feature, is whole pixels too: the second table below.
It is 1 px only in Roundish upright at 260, and 2 px or more everywhere else.

## The fonts as drawn

In pixels, per screen (`tools/make-fonts.py --report` prints these, with the rest of the metrics). The
nine screens are the products' ([Devices](devices.md)).

**A digit's height:**

| Font | 260 | 280 | 360 | 390 | 416 | 454 | 466 | 320 × 360 | 448 × 486 |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| `Geometric` | 59 | 63 | 81 | 87 | 94 | 103 | 106 | 72 | 102 |
| `Notation` | 74 | 80 | 101 | 110 | 116 | 128 | 130 | 89 | 126 |
| `RoundedRobotic` | 55 | 60 | 75 | 81 | 87 | 96 | 99 | 67 | 94 |
| `RoundishUpright` | 49 | 52 | 68 | 73 | 78 | 85 | 87 | 60 | 84 |
| `WaistedSlanted` | 54 | 59 | 75 | 82 | 86 | 95 | 98 | 67 | 94 |

**The white between the 8's dot rows**, the narrowest feature:

| Font | 260 | 280 | 360 | 390 | 416 | 454 | 466 | 320 × 360 | 448 × 486 |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| `Geometric` | 5 | 6 | 7 | 7 | 8 | 9 | 9 | 6 | 9 |
| `Notation` | 4 | 5 | 6 | 6 | 7 | 7 | 8 | 5 | 7 |
| `RoundedRobotic` | 2 | 2 | 3 | 3 | 3 | 4 | 4 | 2 | 4 |
| `RoundishUpright` | 1 | 2 | 3 | 2 | 2 | 2 | 3 | 2 | 3 |
| `WaistedSlanted` | 4 | 5 | 7 | 8 | 8 | 8 | 8 | 6 | 8 |

**The digit gap:**

| Font | 260 | 280 | 360 | 390 | 416 | 454 | 466 | 320 × 360 | 448 × 486 |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| `Geometric` | 7 | 8 | 10 | 11 | 12 | 13 | 13 | 9 | 12 |
| `Notation` | 6 | 7 | 9 | 10 | 10 | 11 | 11 | 8 | 11 |
| `RoundedRobotic` | 5 | 5 | 8 | 8 | 8 | 9 | 9 | 6 | 10 |
| `RoundishUpright` | 8 | 9 | 12 | 14 | 14 | 15 | 16 | 11 | 16 |
| `WaistedSlanted` | 7 | 8 | 11 | 12 | 12 | 13 | 13 | 10 | 12 |

**One line, between the hours and the minutes:**

| Font | 260 | 280 | 360 | 390 | 416 | 454 | 466 | 320 × 360 | 448 × 486 |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| `Geometric` | 11 | 12 | 15 | 17 | 18 | 20 | 20 | 14 | 18 |
| `Notation` | 9 | 11 | 14 | 15 | 15 | 17 | 17 | 12 | 17 |
| `RoundedRobotic` | 8 | 8 | 12 | 12 | 12 | 14 | 14 | 9 | 15 |
| `RoundishUpright` | 12 | 14 | 18 | 21 | 21 | 23 | 24 | 17 | 24 |
| `WaistedSlanted` | 11 | 12 | 17 | 18 | 18 | 20 | 20 | 15 | 18 |

**Stacked, between the tens and the ones:**

| Font | 260 | 280 | 360 | 390 | 416 | 454 | 466 | 320 × 360 | 448 × 486 |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| `Geometric` | 10 | 12 | 16 | 16 | 18 | 20 | 20 | 14 | 18 |
| `Notation` | 10 | 10 | 14 | 16 | 16 | 16 | 16 | 12 | 16 |
| `RoundedRobotic` | 8 | 8 | 12 | 12 | 12 | 14 | 14 | 10 | 16 |
| `RoundishUpright` | 12 | 14 | 18 | 22 | 22 | 22 | 24 | 16 | 24 |
| `WaistedSlanted` | 10 | 12 | 16 | 18 | 18 | 20 | 20 | 16 | 18 |

**Stacked, between the rows:**

| Font | 260 | 280 | 360 | 390 | 416 | 454 | 466 | 320 × 360 | 448 × 486 |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| `Geometric` | 14 | 16 | 20 | 22 | 24 | 26 | 26 | 18 | 24 |
| `Notation` | 12 | 14 | 18 | 20 | 20 | 22 | 22 | 16 | 22 |
| `RoundedRobotic` | 10 | 10 | 16 | 16 | 16 | 18 | 18 | 12 | 20 |
| `RoundishUpright` | 16 | 18 | 24 | 28 | 28 | 30 | 32 | 22 | 32 |
| `WaistedSlanted` | 14 | 16 | 22 | 24 | 24 | 26 | 26 | 20 | 24 |

A build carries its own screen's five fonts: 7 KB of PNGs at 260 and 280, 11 KB at 416, 13 KB at 466 and
448 × 486.

## Adding a resolution or a design

- **A resolution:** a line in `SCREENS` in `tools/make-fonts.py`, as Connect IQ's device family names it
  (`('round', 454, 454)`, `('rectangle', 320, 360)`), and the family's lines in the jungles, then `make fonts`:
  - in `premium.jungle`, the line that puts Premium's fonts on its path;
  - for an AMOLED screen, the lines that give it always-on's pictures: `resources-always-on` in `monkey.jungle`,
    `premium/resources-always-on` in `premium.jungle`, and for a rectangular one
    `premium/resources-always-on-rectangle` there too;
  - in `dev.jungle`, the same lines as in `premium.jungle` (`make check-manifests` compares them);
  - for a MIP screen, the line in `monkey.jungle` that leaves out the code annotated `(:amoled)`.

  `make check-always-on` checks the pictures and what is left out, and counts the pixels always-on lights on the new screen. A product whose
  screen is missing fails to build, for want of its fonts. CI then builds and tests a product with the new screen
  by itself ([CI](development.md#ci)). To drop a screen, take its line out and run `make fonts`, which
  removes its fonts.
- **A design:** its slug in `DESIGNS` in `tools/export-geometry.py`, its digit gap in `DESIGNS` in
  `tools/make-fonts.py`, `make fonts-geometry` and `make fonts`, then its name in `Designs.NAMES` and its font
  in `Fonts.id` (`source/`), in the same order, its largest ones in `Largest.id` and `Largest.ofColumns` (`premium/source/`), and its value of the *Design* setting ([Settings in the code](development.md#settings-in-the-code)). `FontsTest` measures every font the face names against its metrics, `StackedTest` Premium's.

## On the watch

`Fonts` loads the chosen design's font and its row of `FontMetrics`, once. At each update
the face draws the four digits with one `drawText` each, in the theme's two colours from the one font,
since `setColor` tints a glyph. Placing and drawing them allocates nothing: the digits'
strings are a constant table, and `Layout.place` adds whole numbers and writes into an array the face keeps. The design, the
layout and the colours are the wearer's [settings](settings.md); when the design changes, the old font is let
go before the new one is loaded, so one font is held at a time. The layout changes no font, but in Premium with
the largest digits, which only the stacked time has.

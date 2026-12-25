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
- [The bars of am and pm](#the-bars-of-am-and-pm)
- [Whole pixels](#whole-pixels)
- [The fonts as drawn](#the-fonts-as-drawn)
- [Adding a resolution or a design](#adding-a-resolution-or-a-design)
- [On the watch](#on-the-watch)

## The pipeline

1. **The geometry.** `tools/export-geometry.py` runs the [mock](../design/mock/index.html) in headless
   Chrome with `tools/export-geometry.js` added to its script, and writes `design/geometry.json`: for each
   design of either edition (`LITE` and `PREMIUM` there), every digit's bar and dots as polygons in design units (a digit is 92 high), placed and
   leaned exactly as the mock draws them, each with its role (the bar, or a dot with its row and side).
   The mock stays the reference; the export is redone when a design or the mock changes. The file
   records the SHA-256 of every file it was exported from (the mock, the exporter and its script, each
   design's saved settings): `make fonts` and `make check-fonts` stop while any of them differs, so a
   changed design cannot pass with fonts drawn from its old export.
2. **The fonts.** `tools/make-fonts.py` draws the fonts from `design/geometry.json` alone, with Pillow,
   into `resources-<shape>-<W>x<H>/fonts/` for each screen, and Premium's, its own designs' and the [largest
   digits](#premiums-largest-digits) of every design, into `premium/resources-<shape>-<W>x<H>/fonts/`: the size and the gaps from the [spacing](#spacing) rules, every bar and dot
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

Each font is named after its design: `Abacus`, `Cushion`, and so on, five in all for Lite
(issue #17), and eleven more for Premium (issue #31), which Lite does not carry. Both layouts draw the same digits, so a design has one font a screen. It has the ten digits,
`0` to `9`, and as `:` the [small bar](#the-bars-of-am-and-pm) that says am or pm on a 12-hour watch. Each digit's glyph is as high as the digit and exactly as wide as its ink: every bar and dot is on
whole pixels ([below](#whole-pixels)), so the ink's box is too. The advance is that width and holds no gap,
since the face places each digit itself. The watch draws a glyph only from its pen position to its advance
and cuts ink outside it, a negative `xoffset` included (seen in the simulator), so no ink may be outside.

Beside Lite's fonts, `metrics.json` (resource `FontMetrics`) gives each font's numbers, 43 of them:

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
| 2 | pixels | the small bar's width and height |
| 3 | pixels | on a 12-hour watch in one line, how far left the time goes, and where the am and the pm bar start, from the last digit's box |
| 3 | pixels | the same stacked, the bars from the wider of the two ones |

The tool works all of them out, so the watch only adds them up (`source/utils/Layout.mc`).

Premium has a table for each design, Lite's designs too, `<Design>Metrics.json` (resource `<Design>Metrics`): a
row for the design's font and one for each of its [largest ones](#premiums-largest-digits), and every row has 11
numbers more after the digits', for the [columns](#columns) (`premium/source/Columns.mc`), and then the small bar's, for all
three of its places (`premium/source/MoreMarks.mc`), 25 in place of Lite's 8; but for a 24-hour watch's largest
fonts, which have no small bar. A resource is read whole for one row of
it, so a table of all the fonts, 49 to 54 of them, would take over 20 KB more of memory at that moment, and `monkeyc` warns of
one over 8 KB ([memory](devices.md#the-weakest-watches)). Lite's table is empty in Premium's build, which does not read it.

| Numbers | In | What |
|:--|:--|:--|
| 1 | pixels | from the middle column of the tens to that of the ones |
| 10 | pixels | each digit's ink's left edge among the tens, from the middle of the screen (negative: to its left) |

## Spacing

Every gap is measured between the digits themselves, ink to ink, and not between slots of equal width,
whose empty sides make the gaps look uneven (issue #21).

**The digit gap** is each design's own, and `DESIGNS` in `tools/make-fonts.py` is the one place that says
it, Lite's in `LITE_DESIGNS` and Premium's own in `PREMIUM_DESIGNS`. It is wider than the space inside a digit, so that a digit holds together and two stand apart:

| Design | Digit gap | Why |
|:--|:--|:--|
| Abacus, Bricks, Cushion, Hourglass | 2 × the space inside a digit | on the wrist, 1.5 × left the two digits of 18 a little too close (issue #36); in Abacus and Bricks, whose space inside is small, it left only 6 and 4 px at 280 |
| Bristle, Brush, Nib, Pebble, Pennant, Quill, Spanner, Sway | 2 × the space inside a digit | the same rule (issue #31) |
| Notation | 8 units, a digit being 92 high | its dots touch their bars, so there is no space inside to multiply; below 8, the 2 and the 3 of 23:59 start to join |
| Hook, Tempo, Twig | 8 units | as Notation: their strokes touch |

**The space inside a digit** is the average white between a dot and its bar, level with the dot's centre,
over all the dots of the ten digits, as drawn on whole pixels. A waisted bar's narrowing counts.

**The other gaps** follow from the digit gap, alike in every design, each rounded to whole pixels:

- **In one line**, the hours and the minutes are 1.5 digit gaps apart. The time is centred each minute, so it
  moves when a digit changes to one of another width.
- **Stacked**, both rows share one vertical line: the tens end, and the ones start, 0.75 digit gaps from it.
  The rows are 2 digit gaps apart. The whole time is then centred on the screen, by the box around both rows, to
  half a pixel. So 20:50, whose 2 and 5 are wide and whose 0s are a single dot, does not lean to the left.

**A leaning design** (Hourglass, 3°; and of Premium's own all but Spanner, 5 to 11°) is measured between leaning boxes: two digits are as far apart
as the slanted sides of the boxes around them. Measured upright, the head of one and the
foot of the other would decide, and the gaps would look uneven. Those sides fall between pixels, hence
the fractions in the metrics; each digit goes to the nearest pixel, so a gap can be a pixel off. In a design
that leans by 10° the head of one digit can be above the foot of the next, and still a digit gap from it.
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
  they were decided on a mock-up, and in Cushion and Hourglass as their wider gap (issue #36) makes them; on
  every screen and at every time, the gaps in one line; the boxes they are measured between, against the pixels
  of the digits as drawn; and the widest time within its share of the width.
- `make check` again, for Premium: every time fits in both alignments and both sizes on every screen; the middle columns,
  measured on the pixels of the digits as drawn, line up. The 1's is as far from the middle of the screen in
  both columns, and the stem of every other digit is where the 1's is, to the pixel; where a pen or a brush draws
  each stem anew, that is measured on the outline of the stem drawn alone. The middle of the ink of a 0 and of an 8 is
  at most half a pixel from that line, but 1 px in Brush and Tempo and 1.5 in Twig. And the columns of the
  two reference screens are where the mock-up has them, or in Cushion and Hourglass where the wider gap puts them.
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
whole pixels, so the widest time comes to between 85 and 88 % (`tools/make-fonts.py --report` prints it for each font).

Were some time to leave the screen at that size, in either layout, the tool would draw the font a hundredth
smaller, again, until every time fits (`fits`, which repeats `LayoutTest`'s check). None does, on any of the nine
screens.

The stacked time uses the same digits, so in Lite's designs it takes 42 to 44 % of a round reference screen's
width, and in Premium's own 39 to 50 %. **A
rectangular screen follows the same rules**: its width bounds the one line. Stacked, the time is a compact
block in the middle: 42 to 44 % of the width and, depending on the design, 40 to 54 % of the height
on the Venu Sq 2 (320 × 360); 43 to 45 % and 41 to 56 % on the Venu X1 (448 × 486). Notation, whose digits
are the narrowest for their height, is the tallest of Lite's. Of Premium's own, Twig is the tallest, 61 and 63 %.

## Premium's largest digits

Premium's *Stacked size*, *Largest* (issue #22), has fonts of its own for every design, named `<Design>Largest`: **the digits as
large as every time of day fits the screen**, stacked. They are in `premium/resources-<shape>-<W>x<H>/fonts/`,
on Premium's resource path alone, so Lite carries neither them nor their metrics. The gaps follow the same
[rules](#spacing) from the digit gap at that size.

The size comes down from 42 % of the screen's height in steps of half a per cent of that, to the first at
which every time fits. On a round screen the circle is the bound: some digit of some time comes within a
few pixels of it. **On a rectangular screen the time takes at most 88 % of the width**, as one line does, **and
of the height**: its corners are round, so digits up to its edges would be cut there. The height bounds
Abacus, Notation, Hook, Tempo and Twig, the narrow designs, and the width most of the others; Hourglass, Pebble
and some designs' columns can reach the height's bound too.

**One font serves both alignments, unless that costs the columns more than 2 % of a digit's height.**
The centre line needs a little more room than the columns, since the whole time moves to stay centred, so
its digits are smaller, by up to 5 pixels on a round screen and up to 7 on a rectangular one. Where sharing one
font would cost the columns more than 2 %, they have a font of their own, `<Design>LargestColumns`: 29 of the 144
pairs of design and screen. Which ones differs from screen to screen, so `Largest` (`premium/source/Largest.mc`)
asks the build whether it has one; no font is there twice. In the tables here and [below](#the-fonts-as-drawn) the
first five designs are both editions', and the others Premium's alone.

**A digit's height**, in pixels; blank where the design's columns share the font above:

| Font | 260 | 280 | 360 | 390 | 416 | 454 | 466 | 320 × 360 | 448 × 486 |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| `AbacusLargest` | 87 | 94 | 120 | 129 | 140 | 152 | 157 | 140 | 188 |
| `AbacusLargestColumns` |  |  |  | 133 |  |  |  |  |  |
| `NotationLargest` | 97 | 104 | 133 | 144 | 155 | 169 | 174 | 145 | 196 |
| `NotationLargestColumns` |  |  |  | 147 |  |  |  |  |  |
| `BricksLargest` | 85 | 92 | 118 | 129 | 136 | 151 | 155 | 136 | 191 |
| `BricksLargestColumns` | 87 |  |  |  | 139 |  |  | 139 |  |
| `CushionLargest` | 75 | 80 | 102 | 111 | 120 | 131 | 133 | 118 | 164 |
| `CushionLargestColumns` |  | 82 | 105 | 115 |  |  | 138 | 123 | 170 |
| `HourglassLargest` | 79 | 86 | 110 | 119 | 127 | 139 | 143 | 126 | 178 |
| `HourglassLargestColumns` | 81 |  | 113 | 122 |  | 142 |  | 133 |  |
| `BristleLargest` | 74 | 81 | 104 | 113 | 120 | 131 | 135 | 110 | 154 |
| `BrushLargest` | 80 | 85 | 110 | 119 | 128 | 139 | 143 | 123 | 172 |
| `BrushLargestColumns` |  |  |  |  |  |  |  | 126 | 177 |
| `HookLargest` | 97 | 104 | 134 | 145 | 155 | 170 | 174 | 145 | 196 |
| `NibLargest` | 82 | 88 | 115 | 124 | 132 | 144 | 148 | 131 | 183 |
| `PebbleLargest` | 83 | 89 | 115 | 124 | 132 | 145 | 148 | 133 | 186 |
| `PennantLargest` | 80 | 86 | 112 | 121 | 129 | 141 | 145 | 125 | 176 |
| `QuillLargest` | 81 | 87 | 113 | 121 | 131 | 142 | 145 | 125 | 178 |
| `SpannerLargest` | 70 | 76 | 98 | 106 | 114 | 123 | 127 | 110 | 155 |
| `SpannerLargestColumns` | 72 | 78 | 101 | 109 |  | 127 | 130 | 116 | 162 |
| `SwayLargest` | 78 | 84 | 109 | 118 | 126 | 137 | 140 | 121 | 169 |
| `SwayLargestColumns` |  |  |  |  |  |  | 143 | 124 | 176 |
| `TempoLargest` | 91 | 98 | 126 | 136 | 145 | 158 | 163 | 145 | 196 |
| `TwigLargest` | 95 | 102 | 132 | 143 | 153 | 166 | 171 | 145 | 196 |

**The digit gap:**

| Font | 260 | 280 | 360 | 390 | 416 | 454 | 466 | 320 × 360 | 448 × 486 |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| `AbacusLargest` | 11 | 12 | 15 | 17 | 18 | 20 | 20 | 18 | 24 |
| `AbacusLargestColumns` |  |  |  | 17 |  |  |  |  |  |
| `NotationLargest` | 8 | 9 | 12 | 13 | 13 | 15 | 15 | 13 | 17 |
| `NotationLargestColumns` |  |  |  | 13 |  |  |  |  |  |
| `BricksLargest` | 8 | 9 | 11 | 12 | 14 | 14 | 15 | 13 | 19 |
| `BricksLargestColumns` | 8 |  |  |  | 13 |  |  | 13 |  |
| `CushionLargest` | 17 | 20 | 25 | 28 | 30 | 32 | 33 | 29 | 41 |
| `CushionLargestColumns` |  | 20 | 25 | 29 |  |  | 34 | 31 | 43 |
| `HourglassLargest` | 15 | 16 | 20 | 23 | 24 | 26 | 27 | 24 | 33 |
| `HourglassLargestColumns` | 15 |  | 21 | 23 |  | 26 |  | 25 |  |
| `BristleLargest` | 11 | 12 | 15 | 16 | 17 | 19 | 20 | 16 | 22 |
| `BrushLargest` | 12 | 13 | 17 | 18 | 20 | 21 | 22 | 19 | 27 |
| `BrushLargestColumns` |  |  |  |  |  |  |  | 19 | 28 |
| `HookLargest` | 8 | 9 | 12 | 13 | 13 | 15 | 15 | 13 | 17 |
| `NibLargest` | 12 | 13 | 16 | 17 | 18 | 20 | 21 | 19 | 26 |
| `PebbleLargest` | 11 | 12 | 16 | 17 | 18 | 20 | 20 | 18 | 26 |
| `PennantLargest` | 12 | 12 | 16 | 17 | 19 | 20 | 21 | 18 | 26 |
| `QuillLargest` | 11 | 12 | 15 | 16 | 17 | 19 | 20 | 17 | 24 |
| `SpannerLargest` | 21 | 23 | 30 | 32 | 34 | 37 | 39 | 34 | 47 |
| `SpannerLargestColumns` | 23 | 24 | 30 | 33 |  | 39 | 40 | 35 | 49 |
| `SwayLargest` | 13 | 14 | 17 | 19 | 20 | 22 | 23 | 20 | 27 |
| `SwayLargestColumns` |  |  |  |  |  |  | 23 | 21 | 28 |
| `TempoLargest` | 8 | 8 | 11 | 12 | 13 | 14 | 14 | 13 | 17 |
| `TwigLargest` | 8 | 9 | 11 | 12 | 13 | 14 | 15 | 13 | 17 |

Premium's build carries its screen's fonts beside Lite's five. The largest digits of the 16 designs are 72 to 145 KB of
PNGs on a round screen, 139 KB at 320 × 360 and 195 KB at 448 × 486; those of a [12-hour watch](#the-bars-of-am-and-pm)
63 to 125 KB, 91 KB and 133 KB; and its own designs in one line 40 to 78 KB, 51 KB and 75 KB. One font at a time is loaded, as in Lite. The programs' sizes are in [Devices](devices.md#the-size-of-a-build).

## The bars of am and pm

On a 12-hour watch two small bars say am or pm ([Settings](settings.md#12-or-24-hours), issue #51). They are a glyph of the
digits' font, `:`, the character after `9`: **the design's own bar, its 1, at 0.45 of a digit's height**, on whole pixels as a
digit is. So two of them, one above the other, and a tenth between them are as high as a digit. The thinnest are Notation's, 2 px
wide at 260 and 280 px. The face draws the glyph twice, in the hours' colour and in grey (`Themes.unlit`).

`marks_of` in `tools/make-fonts.py` works out where they go, for each design, screen, layout and place, and writes it
after the font's other numbers, so the watch only adds (`source/utils/Marks.mc`, `premium/source/MoreMarks.mc`):

- **The gaps**, in digit gaps: 1.65 from the time to the bars in one line, 1.8 stacked, 0.9 between two side by side; and
  under the time 2 in one line, as between two rows, and 1.8 stacked.
- **The time and the bars are centred together**, in one line and stacked. With the bars under one line the time stays in the middle.
  In columns the time goes to the left by the same number of pixels at every time, so nothing moves there.
- **A leaning design's bars lean too.** In one line they are as far from the last digit as its slanted side is, at the height
  they are at. One above the other they are one leaning bar, cut in two.
- **All 720 times fit**, each digit's and each bar's ink, on every screen, and at this size **nothing is nearer to its edge than
  2 % of its width** (`MARGIN`), 8 px of 416: so small a thing as a bar would be lost against the rim of the glass. Where that
  would not hold, the bars come closer, down to one digit gap, and then the whole goes off the centre: only in Twig, stacked
  with the bars under it, on the round screens, where it is up to 8 px lower than centred.
- With the bars beside it, the widest time in one line takes at most 91 % of the width, against 88 % on a 24-hour watch.

**The largest digits of a 12-hour watch** are fonts of their own, `<Design>Largest12`. A 24-hour watch's fill the screen, and
leave the bars no room: centred with them, some times would be up to 50 px off a round glass. So here the digits come down to
the first size at which all 720 times fit with the bars in each of their three places and in both alignments: one font a
design, so that moving the bars changes no digit. What makes room, before the digits get smaller:

- **The rows are closer**: 1.5 digit gaps apart (`CLOSE_ROWS`) and not 2, which is as far as the tens are from the ones.
- **The gaps to the bars are the least**: one digit gap, so that they stay clear of the digits. Between two bars side by side it
  is 0.6 of one, but at least a tenth of a digit's height (`LEAST_WHITE`), since thin strokes such as Twig's and Notation's
  would else read as one.
- **On a round screen the time and the bars go off the centre** together, by up to 10 px to one side and 17 px down. On a
  rectangular one all of it is centred, and within 88 % of the width and of the height.

The bars keep their margin of 2 % here too. The digits do not: some digit of some time comes up to the glass, as a 24-hour watch's
largest do. They are 5 to 11 % smaller than a 24-hour watch's on a round screen and 17 to 27 % on a rectangular one: 1.05 to 1.5 times as
high as in one line, and 1.1 to 1.7 times.

**A digit's height**, in pixels:

| Font | 260 | 280 | 360 | 390 | 416 | 454 | 466 | 320 × 360 | 448 × 486 |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| `AbacusLargest12` | 81 | 88 | 113 | 123 | 129 | 142 | 146 | 113 | 153 |
| `NotationLargest12` | 87 | 95 | 121 | 132 | 141 | 153 | 156 | 118 | 159 |
| `BricksLargest12` | 80 | 87 | 112 | 121 | 128 | 142 | 145 | 112 | 157 |
| `CushionLargest12` | 69 | 75 | 96 | 105 | 111 | 121 | 125 | 92 | 131 |
| `HourglassLargest12` | 74 | 79 | 102 | 111 | 118 | 129 | 133 | 102 | 143 |
| `BristleLargest12` | 67 | 73 | 94 | 102 | 109 | 119 | 122 | 89 | 125 |
| `BrushLargest12` | 74 | 81 | 103 | 111 | 119 | 130 | 133 | 99 | 140 |
| `HookLargest12` | 87 | 94 | 120 | 132 | 140 | 153 | 156 | 118 | 159 |
| `NibLargest12` | 76 | 82 | 106 | 115 | 122 | 134 | 138 | 108 | 152 |
| `PebbleLargest12` | 75 | 81 | 105 | 114 | 120 | 132 | 135 | 107 | 150 |
| `PennantLargest12` | 74 | 79 | 102 | 111 | 118 | 129 | 132 | 102 | 144 |
| `QuillLargest12` | 74 | 79 | 102 | 111 | 118 | 129 | 132 | 102 | 144 |
| `SpannerLargest12` | 65 | 70 | 91 | 98 | 106 | 115 | 117 | 85 | 119 |
| `SwayLargest12` | 71 | 77 | 97 | 106 | 114 | 123 | 127 | 97 | 137 |
| `TempoLargest12` | 85 | 91 | 117 | 126 | 135 | 147 | 151 | 118 | 159 |
| `TwigLargest12` | 87 | 94 | 120 | 131 | 139 | 153 | 156 | 118 | 159 |

**The digit gap:**

| Font | 260 | 280 | 360 | 390 | 416 | 454 | 466 | 320 × 360 | 448 × 486 |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| `AbacusLargest12` | 11 | 11 | 14 | 16 | 17 | 18 | 18 | 14 | 20 |
| `NotationLargest12` | 8 | 8 | 11 | 11 | 12 | 13 | 14 | 10 | 14 |
| `BricksLargest12` | 7 | 8 | 11 | 11 | 12 | 13 | 14 | 11 | 15 |
| `CushionLargest12` | 17 | 17 | 24 | 26 | 28 | 31 | 31 | 22 | 32 |
| `HourglassLargest12` | 14 | 15 | 19 | 21 | 22 | 24 | 25 | 19 | 27 |
| `BristleLargest12` | 10 | 10 | 14 | 14 | 15 | 17 | 18 | 12 | 19 |
| `BrushLargest12` | 11 | 12 | 16 | 18 | 18 | 20 | 21 | 15 | 22 |
| `HookLargest12` | 8 | 8 | 10 | 11 | 12 | 13 | 14 | 10 | 14 |
| `NibLargest12` | 11 | 12 | 15 | 16 | 17 | 19 | 19 | 15 | 21 |
| `PebbleLargest12` | 10 | 11 | 14 | 15 | 16 | 18 | 18 | 15 | 21 |
| `PennantLargest12` | 11 | 11 | 14 | 15 | 17 | 18 | 19 | 14 | 20 |
| `QuillLargest12` | 10 | 11 | 14 | 15 | 15 | 17 | 18 | 14 | 19 |
| `SpannerLargest12` | 20 | 22 | 28 | 30 | 32 | 35 | 37 | 27 | 37 |
| `SwayLargest12` | 12 | 12 | 15 | 17 | 19 | 20 | 21 | 15 | 22 |
| `TempoLargest12` | 7 | 8 | 10 | 11 | 12 | 13 | 13 | 10 | 14 |
| `TwigLargest12` | 8 | 8 | 10 | 11 | 12 | 13 | 14 | 10 | 14 |

**The small bar, width × height**, at the size of one line:

| Font | 260 | 280 | 360 | 390 | 416 | 454 | 466 | 320 × 360 | 448 × 486 |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| `Abacus` | 5 × 27 | 5 × 28 | 7 × 36 | 7 × 39 | 8 × 42 | 9 × 46 | 9 × 48 | 6 × 32 | 8 × 46 |
| `Notation` | 2 × 33 | 2 × 36 | 3 × 45 | 3 × 50 | 3 × 52 | 4 × 58 | 4 × 59 | 3 × 40 | 4 × 57 |
| `Bricks` | 7 × 25 | 7 × 27 | 9 × 34 | 10 × 36 | 11 × 39 | 12 × 43 | 12 × 45 | 8 × 30 | 11 × 42 |
| `Cushion` | 5 × 21 | 6 × 23 | 7 × 29 | 8 × 32 | 8 × 34 | 9 × 36 | 9 × 38 | 6 × 26 | 9 × 36 |
| `Hourglass` | 7 × 24 | 7 × 25 | 10 × 32 | 11 × 36 | 11 × 38 | 12 × 41 | 13 × 42 | 8 × 28 | 12 × 41 |
| `Bristle` | 10 × 23 | 11 × 24 | 14 × 32 | 15 × 34 | 16 × 36 | 17 × 39 | 18 × 41 | 12 × 28 | 17 × 39 |
| `Brush` | 7 × 23 | 8 × 25 | 10 × 32 | 11 × 35 | 12 × 37 | 13 × 41 | 13 × 42 | 9 × 29 | 12 × 40 |
| `Hook` | 9 × 30 | 10 × 32 | 13 × 43 | 14 × 46 | 15 × 48 | 17 × 54 | 17 × 55 | 12 × 37 | 17 × 53 |
| `Nib` | 7 × 27 | 8 × 29 | 10 × 37 | 11 × 40 | 12 × 42 | 13 × 46 | 13 × 48 | 9 × 32 | 13 × 45 |
| `Pebble` | 10 × 27 | 10 × 28 | 14 × 37 | 15 × 40 | 16 × 42 | 17 × 47 | 17 × 47 | 12 × 33 | 17 × 46 |
| `Pennant` | 8 × 25 | 9 × 27 | 12 × 35 | 13 × 38 | 14 × 41 | 15 × 44 | 15 × 45 | 10 × 31 | 14 × 44 |
| `Quill` | 10 × 25 | 10 × 27 | 13 × 34 | 14 × 38 | 15 × 40 | 16 × 43 | 17 × 45 | 12 × 31 | 16 × 43 |
| `Spanner` | 4 × 19 | 5 × 22 | 6 × 27 | 7 × 29 | 7 × 32 | 8 × 34 | 8 × 35 | 5 × 24 | 8 × 33 |
| `Sway` | 10 × 24 | 10 × 26 | 13 × 32 | 14 × 36 | 15 × 38 | 17 × 41 | 17 × 42 | 12 × 30 | 16 × 41 |
| `Tempo` | 7 × 32 | 8 × 34 | 10 × 44 | 11 × 47 | 12 × 50 | 12 × 54 | 13 × 56 | 9 × 38 | 12 × 54 |
| `Twig` | 8 × 36 | 9 × 40 | 12 × 51 | 13 × 55 | 14 × 59 | 15 × 64 | 15 × 66 | 10 × 45 | 15 × 64 |

`make test-graphics` holds the committed fonts and numbers to these rules at all 720 times, the margin among them, `make check-always-on` covers
and counts the bars in always-on, and `MarksTest` and `MoreMarksTest` check them on the product's own screen.

## Whole pixels

The tool does what [Devices](../design/devices.md#small-screens) suggests as (c): it places every bar and
dot on whole pixels, as a font's hinting would.

- Every dot of a design gets one size in whole pixels, every stem one width; each is moved and scaled by
  a fraction of a pixel so that its box starts and ends on pixel edges. The dots of a row share the
  row's pixels, in every digit.
- Where the design leaves white between two parts (the three dots of an 8, a dot and its stem), at least
  one whole pixel of it stays clear between their boxes: the dots shrink a pixel, or move a pixel outward, if
  rounding closed it. Where parts overlap (Notation's dots on their stems), at least a pixel still overlaps.
- A leaning stem (Hourglass, 3°) or one drawn with a pen or a brush cannot have whole-pixel edges; its box is still snapped.

So the white between the dots of an 8 is whole pixels too: the [second table below](#the-fonts-as-drawn). It is 2 px or
more everywhere but in Sway at 260 × 260, where it is 1.

**Between a dot and its stem the boxes do not decide in a design that leans**: they are upright, so by 10° of lean they
overlap where the dot and the stem do not, and the rule keeps no pixel clear. The white there is what the design
leaves at that size, counted on the pixels: the third table. In Lite's designs it is 2 px or more, but for Notation, whose
dots touch their stems. In seven of Premium's own it is the narrowest feature: 1 px in Quill on every screen, in Sway on all but
two, and in Bristle, Brush, Nib, Pebble and Pennant on the smaller ones. **In Bristle's 4 at 260 × 260 no pixel is wholly
clear**: the edges of the stem and of the right dot are neighbouring pixels, both very faint (1 and 10 of 255). At the
[largest size](#premiums-largest-digits) it is 1 px or more in every design whose dots do not touch.

## The fonts as drawn

In pixels, per screen (`tools/make-fonts.py --report` prints these, with the rest of the metrics). The
nine screens are the products' ([Devices](devices.md)).

**A digit's height:**

| Font | 260 | 280 | 360 | 390 | 416 | 454 | 466 | 320 × 360 | 448 × 486 |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| `Abacus` | 59 | 63 | 81 | 87 | 94 | 103 | 106 | 72 | 102 |
| `Notation` | 74 | 80 | 101 | 110 | 116 | 128 | 130 | 89 | 126 |
| `Bricks` | 55 | 60 | 75 | 81 | 87 | 96 | 99 | 67 | 94 |
| `Cushion` | 47 | 50 | 65 | 70 | 75 | 81 | 84 | 57 | 80 |
| `Hourglass` | 53 | 56 | 72 | 79 | 84 | 92 | 94 | 63 | 91 |
| `Bristle` | 51 | 54 | 70 | 75 | 80 | 87 | 90 | 62 | 86 |
| `Brush` | 52 | 56 | 72 | 78 | 83 | 90 | 93 | 65 | 89 |
| `Hook` | 67 | 72 | 95 | 102 | 107 | 119 | 122 | 83 | 118 |
| `Nib` | 59 | 64 | 82 | 89 | 94 | 102 | 106 | 72 | 101 |
| `Pebble` | 59 | 63 | 82 | 88 | 94 | 104 | 105 | 73 | 102 |
| `Pennant` | 56 | 60 | 78 | 84 | 91 | 98 | 101 | 69 | 97 |
| `Quill` | 56 | 60 | 76 | 84 | 89 | 96 | 100 | 68 | 95 |
| `Spanner` | 43 | 48 | 60 | 65 | 70 | 75 | 78 | 53 | 74 |
| `Sway` | 53 | 57 | 72 | 79 | 84 | 92 | 94 | 66 | 91 |
| `Tempo` | 70 | 75 | 97 | 104 | 111 | 120 | 125 | 85 | 120 |
| `Twig` | 81 | 88 | 114 | 122 | 131 | 142 | 146 | 100 | 142 |

**The white between the 8's dot rows:**

| Font | 260 | 280 | 360 | 390 | 416 | 454 | 466 | 320 × 360 | 448 × 486 |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| `Abacus` | 5 | 6 | 7 | 7 | 8 | 9 | 9 | 6 | 9 |
| `Notation` | 4 | 5 | 6 | 6 | 7 | 7 | 8 | 5 | 7 |
| `Bricks` | 2 | 2 | 3 | 3 | 3 | 4 | 4 | 2 | 4 |
| `Cushion` | 2 | 2 | 3 | 2 | 2 | 3 | 3 | 2 | 3 |
| `Hourglass` | 5 | 5 | 7 | 8 | 7 | 8 | 8 | 6 | 8 |
| `Bristle` | 3 | 4 | 5 | 5 | 6 | 6 | 6 | 4 | 6 |
| `Brush` | 4 | 4 | 5 | 5 | 6 | 6 | 6 | 4 | 6 |
| `Hook` | 10 | 11 | 14 | 15 | 16 | 17 | 18 | 12 | 18 |
| `Nib` | 6 | 6 | 8 | 8 | 9 | 10 | 11 | 7 | 10 |
| `Pebble` | 7 | 7 | 9 | 10 | 11 | 12 | 12 | 8 | 12 |
| `Pennant` | 2 | 3 | 3 | 3 | 3 | 4 | 4 | 3 | 5 |
| `Quill` | 2 | 3 | 3 | 4 | 4 | 4 | 5 | 2 | 4 |
| `Spanner` | 3 | 3 | 4 | 5 | 5 | 6 | 6 | 4 | 5 |
| `Sway` | 1 | 2 | 2 | 2 | 3 | 3 | 4 | 2 | 3 |
| `Tempo` | 4 | 4 | 4 | 5 | 5 | 5 | 6 | 4 | 5 |
| `Twig` | 2 | 2 | 3 | 3 | 3 | 4 | 4 | 2 | 4 |

**The white between a dot and its stem**, at the narrowest, over the ten digits: the clear pixels between the ink of the
one and of the other, along a row, a column or across a corner. *touch* is for the designs whose dots touch their stems:

| Font | 260 | 280 | 360 | 390 | 416 | 454 | 466 | 320 × 360 | 448 × 486 |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| `Abacus` | 3 | 4 | 5 | 5 | 6 | 6 | 6 | 4 | 6 |
| `Notation` | touch | touch | touch | touch | touch | touch | touch | touch | touch |
| `Bricks` | 2 | 2 | 4 | 4 | 4 | 4 | 4 | 3 | 5 |
| `Cushion` | 3 | 4 | 5 | 5 | 5 | 6 | 6 | 4 | 6 |
| `Hourglass` | 3 | 3 | 4 | 5 | 5 | 5 | 5 | 4 | 5 |
| `Bristle` | 0 | 1 | 1 | 1 | 1 | 3 | 2 | 1 | 2 |
| `Brush` | 1 | 1 | 2 | 2 | 2 | 3 | 3 | 2 | 3 |
| `Hook` | touch | touch | touch | touch | touch | touch | touch | touch | touch |
| `Nib` | 1 | 2 | 2 | 2 | 3 | 2 | 2 | 2 | 3 |
| `Pebble` | 1 | 2 | 2 | 2 | 2 | 3 | 3 | 2 | 3 |
| `Pennant` | 1 | 1 | 1 | 1 | 2 | 2 | 2 | 1 | 2 |
| `Quill` | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| `Spanner` | 5 | 5 | 7 | 8 | 8 | 9 | 9 | 6 | 9 |
| `Sway` | 1 | 1 | 1 | 1 | 1 | 1 | 2 | 1 | 2 |
| `Tempo` | touch | touch | touch | touch | touch | touch | touch | touch | touch |
| `Twig` | touch | touch | touch | touch | touch | touch | touch | touch | touch |

**The digit gap:**

| Font | 260 | 280 | 360 | 390 | 416 | 454 | 466 | 320 × 360 | 448 × 486 |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| `Abacus` | 7 | 8 | 10 | 11 | 12 | 13 | 13 | 9 | 12 |
| `Notation` | 6 | 7 | 9 | 10 | 10 | 11 | 11 | 8 | 11 |
| `Bricks` | 5 | 5 | 8 | 8 | 8 | 9 | 9 | 6 | 10 |
| `Cushion` | 11 | 12 | 16 | 18 | 17 | 20 | 21 | 15 | 20 |
| `Hourglass` | 10 | 10 | 14 | 15 | 15 | 17 | 17 | 12 | 16 |
| `Bristle` | 7 | 8 | 9 | 12 | 11 | 13 | 13 | 9 | 12 |
| `Brush` | 8 | 8 | 10 | 12 | 13 | 14 | 14 | 10 | 14 |
| `Hook` | 6 | 6 | 8 | 9 | 9 | 10 | 11 | 7 | 10 |
| `Nib` | 8 | 9 | 11 | 12 | 14 | 15 | 15 | 10 | 15 |
| `Pebble` | 7 | 9 | 11 | 12 | 13 | 14 | 14 | 10 | 14 |
| `Pennant` | 8 | 8 | 10 | 11 | 12 | 14 | 14 | 10 | 14 |
| `Quill` | 7 | 8 | 10 | 11 | 12 | 13 | 13 | 9 | 13 |
| `Spanner` | 13 | 13 | 18 | 20 | 21 | 24 | 24 | 17 | 23 |
| `Sway` | 8 | 9 | 12 | 12 | 14 | 14 | 15 | 10 | 15 |
| `Tempo` | 6 | 6 | 8 | 9 | 10 | 10 | 11 | 7 | 10 |
| `Twig` | 7 | 8 | 10 | 11 | 11 | 12 | 13 | 9 | 12 |

**One line, between the hours and the minutes:**

| Font | 260 | 280 | 360 | 390 | 416 | 454 | 466 | 320 × 360 | 448 × 486 |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| `Abacus` | 11 | 12 | 15 | 17 | 18 | 20 | 20 | 14 | 18 |
| `Notation` | 9 | 11 | 14 | 15 | 15 | 17 | 17 | 12 | 17 |
| `Bricks` | 8 | 8 | 12 | 12 | 12 | 14 | 14 | 9 | 15 |
| `Cushion` | 17 | 18 | 24 | 27 | 26 | 30 | 32 | 23 | 30 |
| `Hourglass` | 15 | 15 | 21 | 23 | 23 | 26 | 26 | 18 | 24 |
| `Bristle` | 11 | 12 | 14 | 18 | 17 | 20 | 20 | 14 | 18 |
| `Brush` | 12 | 12 | 15 | 18 | 20 | 21 | 21 | 15 | 21 |
| `Hook` | 9 | 9 | 12 | 14 | 14 | 15 | 17 | 11 | 15 |
| `Nib` | 12 | 14 | 17 | 18 | 21 | 23 | 23 | 15 | 23 |
| `Pebble` | 11 | 14 | 17 | 18 | 20 | 21 | 21 | 15 | 21 |
| `Pennant` | 12 | 12 | 15 | 17 | 18 | 21 | 21 | 15 | 21 |
| `Quill` | 11 | 12 | 15 | 17 | 18 | 20 | 20 | 14 | 20 |
| `Spanner` | 20 | 20 | 27 | 30 | 32 | 36 | 36 | 26 | 35 |
| `Sway` | 12 | 14 | 18 | 18 | 21 | 21 | 23 | 15 | 23 |
| `Tempo` | 9 | 9 | 12 | 14 | 15 | 15 | 17 | 11 | 15 |
| `Twig` | 11 | 12 | 15 | 17 | 17 | 18 | 20 | 14 | 18 |

**Stacked, between the tens and the ones:**

| Font | 260 | 280 | 360 | 390 | 416 | 454 | 466 | 320 × 360 | 448 × 486 |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| `Abacus` | 10 | 12 | 16 | 16 | 18 | 20 | 20 | 14 | 18 |
| `Notation` | 10 | 10 | 14 | 16 | 16 | 16 | 16 | 12 | 16 |
| `Bricks` | 8 | 8 | 12 | 12 | 12 | 14 | 14 | 10 | 16 |
| `Cushion` | 16 | 18 | 24 | 28 | 26 | 30 | 32 | 22 | 30 |
| `Hourglass` | 16 | 16 | 22 | 22 | 22 | 26 | 26 | 18 | 24 |
| `Bristle` | 10 | 12 | 14 | 18 | 16 | 20 | 20 | 14 | 18 |
| `Brush` | 12 | 12 | 16 | 18 | 20 | 22 | 22 | 16 | 22 |
| `Hook` | 10 | 10 | 12 | 14 | 14 | 16 | 16 | 10 | 16 |
| `Nib` | 12 | 14 | 16 | 18 | 22 | 22 | 22 | 16 | 22 |
| `Pebble` | 10 | 14 | 16 | 18 | 20 | 22 | 22 | 16 | 22 |
| `Pennant` | 12 | 12 | 16 | 16 | 18 | 22 | 22 | 16 | 22 |
| `Quill` | 10 | 12 | 16 | 16 | 18 | 20 | 20 | 14 | 20 |
| `Spanner` | 20 | 20 | 28 | 30 | 32 | 36 | 36 | 26 | 34 |
| `Sway` | 12 | 14 | 18 | 18 | 22 | 22 | 22 | 16 | 22 |
| `Tempo` | 10 | 10 | 12 | 14 | 16 | 16 | 16 | 10 | 16 |
| `Twig` | 10 | 12 | 16 | 16 | 16 | 18 | 20 | 14 | 18 |

**Stacked, between the rows:**

| Font | 260 | 280 | 360 | 390 | 416 | 454 | 466 | 320 × 360 | 448 × 486 |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| `Abacus` | 14 | 16 | 20 | 22 | 24 | 26 | 26 | 18 | 24 |
| `Notation` | 12 | 14 | 18 | 20 | 20 | 22 | 22 | 16 | 22 |
| `Bricks` | 10 | 10 | 16 | 16 | 16 | 18 | 18 | 12 | 20 |
| `Cushion` | 22 | 24 | 32 | 36 | 34 | 40 | 42 | 30 | 40 |
| `Hourglass` | 20 | 20 | 28 | 30 | 30 | 34 | 34 | 24 | 32 |
| `Bristle` | 14 | 16 | 18 | 24 | 22 | 26 | 26 | 18 | 24 |
| `Brush` | 16 | 16 | 20 | 24 | 26 | 28 | 28 | 20 | 28 |
| `Hook` | 12 | 12 | 16 | 18 | 18 | 20 | 22 | 14 | 20 |
| `Nib` | 16 | 18 | 22 | 24 | 28 | 30 | 30 | 20 | 30 |
| `Pebble` | 14 | 18 | 22 | 24 | 26 | 28 | 28 | 20 | 28 |
| `Pennant` | 16 | 16 | 20 | 22 | 24 | 28 | 28 | 20 | 28 |
| `Quill` | 14 | 16 | 20 | 22 | 24 | 26 | 26 | 18 | 26 |
| `Spanner` | 26 | 26 | 36 | 40 | 42 | 48 | 48 | 34 | 46 |
| `Sway` | 16 | 18 | 24 | 24 | 28 | 28 | 30 | 20 | 30 |
| `Tempo` | 12 | 12 | 16 | 18 | 20 | 20 | 22 | 14 | 20 |
| `Twig` | 14 | 16 | 20 | 22 | 22 | 24 | 26 | 18 | 24 |

Lite's build carries its own screen's five fonts: 7 KB of PNGs at 260 and 280, 12 KB at 416, 14 KB at 466 and 13 KB at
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
- **A design of Premium's:** at the end of each list, since its place is the number that is stored.
  - Its slug in `PREMIUM` in `tools/export-geometry.py` and its digit gap in `PREMIUM_DESIGNS` in
    `tools/make-fonts.py`; then `make fonts-geometry` and `make fonts`.
  - In the code, its name in Premium's `Designs.NAMES`, and `COUNT`; its number, its font and its label in
    `premium/source/MoreDesigns.mc`; its largest fonts in `Largest.id`, `Largest.ofColumns` and `Largest.of12`, and its
    table in `Largest.table`.
  - Its string and its entry on the phone, in `premium/resources-base/` ([Settings in the
    code](development.md#settings-in-the-code)).

  `make check-always-on` counts what it lights. `FontsTest` measures every font the face names against its metrics,
  and `StackedTest` the largest. The development build's record of a measurement has room for 16 designs
  (`Dev.setup`), which `DevTest` checks.
- **A design of Lite's** would take the number of Premium's first, so not after Premium is released.

## On the watch

`Fonts` loads the chosen design's font and its row of metrics, once. At each update
the face draws the four digits with one `drawText` each, and the two small bars of a 12-hour watch with one each, in the
theme's two colours and grey from the one font, since `setColor` tints a glyph. Placing and drawing them allocates nothing: the digits'
strings are a constant table, and `Layout.place` adds whole numbers and writes into an array the face keeps. The design, the
layout and the colours are the wearer's [settings](settings.md); when the design changes, the old font is let
go before the new one is loaded, so one font is held at a time. The layout changes no font, but in Premium with
the largest digits, which only the stacked time has; and with these so does a change between 12 and 24 hours on the watch.

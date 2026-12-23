# Rendering: bitmap fonts, or shapes drawn in code

The spike of issue #3, 2026-12-22. It answers the *Rendering* question in the [README](README.md#open-questions):
how the digits get onto the watch.

## Contents

- [The answer](#the-answer)
- [How claims are marked](#how-claims-are-marked)
- [Method](#method)
- [Glyph size](#glyph-size)
- [Draw cost](#draw-cost)
- [Memory and build size](#memory-and-build-size)
- [Edges](#edges)
- [Shapes in code, style by style](#shapes-in-code-style-by-style)
- [Bitmap fonts: the pipeline](#bitmap-fonts-the-pipeline)
- [Always-on](#always-on)
- [A mix](#a-mix)
- [Open](#open)

## The answer

**Bitmap fonts, one per design and resolution, drawn by a tool of our own from the mock's geometry.**
Not `ttf2bmp`: the designs are not typefaces.

*Lite is built this way: one font per design and resolution, which both layouts draw with
([The digits' fonts](../docs/fonts.md)). For a while the stacked layout had larger fonts of its own (#18, until
#21).*

The recommendation rests on what was measured: fidelity, build size and heap.

- **Fidelity.** A font takes every style, brush and dry bristles included, exactly as the mock draws it. Lean,
  equal space and balance are solved once, in the tool, not on the watch. In code, only 2 of the 20 saved designs
  are rectangles and circles; the other 18 need polygons.
- **Heap.** A font added 0.6 KB. Polygons need their data loaded (6.5 to 15 KB for all ten digits), and cached
  points another 17 to 30 KB, of the face's 127 KB.
- **Build.** A font added 1.2 to 4.4 KB of resources; a design's polygon data 4.7 to 11.6 KB.
- **Speed is not settled.** A font draws `HH:MM` in 55 counted instructions, against about 900 for primitives,
  680 to 1,360 for cached polygons and 10,400 to 26,600 for polygons built each frame. But the count leaves out
  the native work (the glyphs' blending, the fills, the anti-aliasing), and the simulator drew fonts no faster
  than cached polygons. Only building the points each frame is clearly too dear. Which of font, primitives and
  cached polygons is fastest per frame waits for the bench build on the watch (see [Open](#open)).
- **The cost of a font** is that it cannot change by a parameter: each lean, weight or always-on variant is
  another font, per screen.

Lite keeps each design's saved lean, and a lean setting, if any, is Premium's (#17). So Lite needs one font
per design and screen. **If lean becomes a setting at all**, reconsider for that edition: a few
fixed leans multiply the fonts (6 designs × 3 leans × 2 for always-on is 36 fonts, about 45 to 160 KB a device
build), against cached polygons at 17 to 45 KB of heap (see [A mix](#a-mix)).

## How claims are marked

Each claim says where it comes from:

- *(documented)*: the Connect IQ SDK 9.3.1 API documentation (`doc/Toybox/Graphics/Dc.html` in the SDK, online as
  [`Toybox.Graphics.Dc`](https://developer.garmin.com/connect-iq/api-docs/Toybox/Graphics/Dc.html)) or the device
  definitions (`compiler.json`, `simulator.json`).
- *(measured)*: measured in this spike, as [Method](#method) describes, or measured earlier in another of the
  owner's faces or apps, which it names.
- *(assumed)*: reasoned, not measured.

KB here is 1,000 bytes.

## Method

All of it in the Connect IQ simulator, SDK 9.3.1, inside our tester image (`connectiq-tester`
`9.3.1-2026-12-16-4`, under `Xvfb`), one fresh simulator per run. Nothing was run on a watch. The prototypes
are scratch code, not in the repository.

1. **Geometry from the mock.** A headless Chrome (159) loaded `mock/index.html` with a few lines appended that call
   its own `digit()` for every digit of every saved design. Each element's path was flattened (8 steps a Bézier
   segment), put through its transform (lean, equal space, corrections) and the general slant, and simplified to
   0.25 px at 416 px (Douglas–Peucker). So the shapes are the mock's, solver included.
2. **Fonts from the mock.** The same page drew each digit with the mock's own paths, white on black, at the scale
   the mock's `face()` gives the time on each screen, into one sheet per design and screen. Saved as an 8-bit
   greyscale PNG with an AngelCode `.fnt` (the glyphs of `0` to `9`, the advance the digit's slot plus the gap
   `s`), declared with `antialias="true"`. Five designs, both screens.
3. **A prototype face** draws a fixed `23:36` in each of four ways:
   - *primitives*: Geometric by `fillRoundedRectangle` and `fillCircle`, positions worked out on the watch from
     `w`, `d`, `g`, `s` and the digit table, at equal distance;
   - *polygons*: `fillPolygon` per element from the exported points (a `jsonData` resource in design units), the
     points scaled and placed every frame;
   - *cached polygons*: the same, the point arrays built once, only `fillPolygon` each frame;
   - *font*: two `drawText` calls.

   `23:36` has 15 elements (2: three, 3: four, 3: four, 6: four), the most any time can have. Holes (the dry
   bristles) are drawn as polygons in the background colour, since `fillPolygon` fills a single outline.
4. **Measures**, per variant:
   - *instructions*: the frame drawn in a loop inside one `onUpdate`, a counter printed each time, until the
     simulator's watchdog stops it at 240,000 instructions (`watchdogCount` in both products' `simulator.json`). A
     frame costs 240,000 / turns, less the loop's own 28 (an empty loop: 8,571 turns). The count is the same in
     every run, and the same on any computer, but it counts only interpreted instructions: the native drawing
     inside a `Dc` call is one instruction, however much it fills.
   - *heap*: `System.getSystemStats().usedMemory` after the resources are loaded, and after drawing.
   - *build*: the `.prg` size, every variant sharing the same code, so the difference is the resource.
   - *time*: `System.getTimer()` over 120 frames. The simulator runs at the speed of the computer, here an Apple
     silicon Mac emulating amd64 with other containers running, so these say nothing of the watch, and little
     about one approach against another *(measured: the five fonts, drawn by the same code, ranged from 4.9 to 6.5 ms
     a frame)*. They are not given below.
   - *edges*: the simulator's screen, dumped from `Xvfb`, at 1:1.

## Glyph size

The mock sizes the time to fill the screen: in one line, its width fits 88 % of the screen and its height at most
half; stacked, 68 % and a third. That gives a digit, 92 design units high, at:

| Layout | 416 px (epix Pro 47 mm) | 280 px (fēnix 7X) | Designs |
|:--|--:|--:|:--|
| In one line | 74 to 104 px | 50 to 70 px | 19 of the 20 saved |
| Stacked | 118 px | 80 px | Roundish upright |

*(measured: the scale `face()` computes for each saved design.)* A digit's slot, gap included, came to 90 px at 416
for all five fonts and 60 px at 280 (61 px for Dry brush Smear), since the line is sized by its width. All five
are monotype designs; the five variable-width saved designs need an advance per glyph. A font of ten digits is a sheet of about
46,000 pixels at 416 and 22,000 at 280 *(measured)*.

## Draw cost

Instructions to draw `23:36`, `epix2pro47mm` *(measured, the watchdog count)*:

| Approach | Design | Instructions a frame |
|:--|:--|--:|
| Font | any of the five | 55 |
| Primitives | Geometric | 900 |
| Cached polygons | Geometric, Roundish | 680 |
| Cached polygons | Dry brush Smear (holes) | 1,360 |
| Polygons built each frame | Geometric | 10,400 to 10,900 |
| Polygons built each frame | Waisted slanted | 11,400 to 12,000 |
| Polygons built each frame | Roundish | 15,000 to 16,000 |
| Polygons built each frame | Dry brush Smear | 24,000 to 26,600 |

- With few turns before the watchdog the figure is a range: n turns put a frame between 240,000 / (n + 1) and
  240,000 / n, less the loop's 28. Above, a single figure is the upper end, within 1 % of the lower.
- Anti-aliasing does not change the count (Geometric, Roundish: the same with and without), since it is native work.
- Building the points dominates the polygons: about 45 instructions a vertex (`23:36` has 224 in Geometric, 347
  in Roundish, 565 in Dry brush Smear). Once built, a polygon costs the same
  whatever its vertices. Dry brush Smear's uncached frame, up to 26,600, did not fit ten times in one update: the watchdog
  stopped the timing loop.
- **On the watch, roughly** *(assumed)*: on the owner's epix Pro, Rockits' frames took 3.0 to 3.9 µs per counted
  instruction, measured as a frame's whole time, its drawing calls included, over its count
  (wkusnierczyk/garmin-rockits#136). That ratio belongs to Rockits' mix of arithmetic and anti-aliased lines, not
  to these frames, so applying it is a guess at the total time, not a measure: about 0.2 ms for a font frame, 2 to
  5 ms for primitives and cached polygons, 31 to 104 ms for polygons built each frame. A font's ratio is the least
  certain, since its 55 instructions hide two calls that blend some 10,000 lit pixels of glyphs; these figures do
  not rank font, primitives and cached polygons.
- **Updates multiply it.** On the same watch, Heartrate Time counted about 700 to 1,300 always-on updates an hour,
  on different days *(measured there)*. By the same rough estimate, points built each frame would take about 20 to
  135 s of processor time an hour in always-on alone *(assumed, from the two)*: build them once a minute, or use a
  font.

## Memory and build size

Heap in use after loading, the same on both products *(measured)*. The prototype's own code uses 10,520 bytes; a
watch face has 126,784 in the simulator (131,072 in `compiler.json`, *documented*).

| Approach | Design | Heap added | Resources added to the build, epix / fēnix |
|:--|:--|--:|--:|
| Primitives | Geometric | 0 | 0 |
| Font | Geometric | 0.6 KB | 1.2 / 0.9 KB |
| Font | Roundish, Waisted slanted | 0.6 KB | 1.6 / 1.0 KB |
| Font | Pen and brush | 0.6 KB | 2.8 / 1.7 KB |
| Font | Dry brush Smear | 0.6 KB | 4.4 / 2.6 KB |
| Polygons, all ten digits loaded | Geometric | 6.5 KB | 4.7 KB |
| Polygons, all ten digits loaded | Roundish | 9.0 KB | 7.0 KB |
| Polygons, all ten digits loaded | Dry brush Smear | 14.9 KB | 11.6 KB |
| Cached polygons: the data above, plus the points of the four digits shown | Roundish | 25.7 KB (cache 16.7) | 7.0 KB |
| Cached polygons: the data above, plus the points of the four digits shown | Dry brush Smear | 44.4 KB (cache 29.6) | 11.6 KB |

Every variant compiled the same code, so the last column is the resources alone: primitives show 0 because their
code is in every build. The code that draws polygons or primitives is a few hundred bytes either way *(assumed)*.
Cached Geometric was not measured for heap; at 48 bytes a point its 224 points would be about 11 KB, 17 KB with
its data *(assumed)*.

- A font's bitmaps are not in the heap: loading one added 0.6 KB however large its sheet *(measured)*. From API
  4.0.0 a loaded bitmap or font goes into a graphics pool apart from the app's heap, which the system caches,
  unloads and reloads as memory allows *(documented: `doc/docs/Core_Topics/Graphics.html`, *Graphics Pool*)*. How
  much of the pool a font takes on the watch was not measured.
- A build carries the fonts of its own screen only, so a face offering six designs carries six fonts: about 10 to
  25 KB, plus any always-on fonts *(assumed, from the table)*.
- A cached point is an array of two floats, about 48 bytes *(measured: 16.7 KB for the 347 points of Roundish's
  `23:36`)*. A
  production version would load only the digits shown and keep the data packed, but the arrays `fillPolygon` takes
  stay *(assumed)*.

## Edges

Screens dumped from the simulator, at 1:1 *(measured, by eye)*:

- **epix Pro 47 mm (AMOLED, 16 bits)**: fonts and anti-aliased shapes both have smooth edges, and look alike.
  Without anti-aliasing, curves and leaning edges are stepped. `setAntiAlias` is supported on both products from
  API 3.2.0 *(documented)*.
- **fēnix 7X (MIP, 64 colours)**: both blend the edge into the few colours the screen has, a pixel or two of darker
  shades, coarser than on the epix. A font's edge in a colour such as orange picks up off-hue pixels (greenish on
  yellow-orange), anti-aliased shapes less so. Without anti-aliasing, `fillCircle` drew Geometric's discs visibly
  smaller on the fēnix. Dry brush Smear's bristles survive at 280 px as broken streaks, in both.
- The simulator's MIP is an imitation of the screen; how these edges look on a real fēnix 7X is open.

## Shapes in code, style by style

`fillPolygon` takes one outline of at most 64 points *(documented)*; there is no even-odd fill, no holes and no
transform on a `Dc` (only `drawBitmap2` takes one).

| Style | In code | How *(measured: the exported shapes)* |
|:--|:--|:--|
| Geometric, Rounded square, upright | primitives | rounded rectangles and circles; Geometric and Rounded Robotic only, of the 20 saved |
| Any style leaning or slanted | polygons | a sheared bar is no primitive; dots keep their shape |
| Waisted, Soft waist, Roundish (waist) | polygons | 20 to 38 points an element |
| Pebble, Teardrop, Short stroke | polygons | 13 to 30 points an element (Hangul, Notation, Notation twigs, Geometric pebble slanted) |
| Mongolian | polygons | 37 points (the bar) |
| Pen, Broad nib | polygons | 16 to 18 points |
| Brush | polygons | up to 31 points; rough edges add points |
| Dry brush (bristles) | polygons, holes in the background colour | up to 46 points, up to 5 outlines an element; works on a plain background only |
| Ring, Outline | primitives with a pen width, or polygons with a hole | |

Every element of every saved design fits in 64 points at 0.25 px, the largest 46 *(measured)*. So all of them *can*
be drawn in code. What makes brush, pen and bristles impractical is not the shape but the cost: the data (5 to 12 KB
a design, in the build), the heap and the instructions above, against a font that costs 1 to 4 KB and 55
instructions. The mock's equal-space and balance solvers measure inked area on a canvas; they cannot run on the
watch, so code would draw precomputed placements too *(assumed)*.

## Bitmap fonts: the pipeline

The family's font tools do not apply. `ttf2bmp` and `garmin-font-scaler` cut a TrueType font; these digits exist only
as the mock's shapes. Building a TrueType font from them first would add a step and gain nothing *(assumed)*. Cateye
Time already draws shapes as glyphs of fonts of its own, with Pillow, per resolution, checked in CI (its
`tools/make-artwork.py`, wkusnierczyk/garmin-cateye-time#2 and wkusnierczyk/garmin-cateye-time#38): that is the
model.

**What the spike did** *(measured: it built, loaded and drew)*. A scratch script, not in the repository, ran the
mock in headless Chrome, as [Method](#method) describes. It exported every design's outlines as JSON, and drew
five designs' digits with Chrome's own canvas into one greyscale sheet per design and screen, with an AngelCode
`.fnt` beside it. The fonts compiled, loaded and drew on both products in the simulator, as the mock shows them.
The coverage is in the brightness, not the alpha, since `monkeyc` ignores a PNG's alpha (measured in
wkusnierczyk/garmin-cateye-time#2).

**What a real tool would do** *(assumed at the spike; since built, as these four steps, by #7: `tools/export-geometry.py` and `tools/make-fonts.py`, [The digits' fonts](../docs/fonts.md))*:

1. **Export the geometry from the mock** to a committed JSON in design units: every design's digits as outlines,
   placed and leaned. The mock stays the reference; the export is regenerated when a design changes.
2. **Rasterise per design and screen** with a pinned Pillow rather than Chrome, whose drawing can change between
   versions: the scale from the layout, each glyph supersampled and averaged down to a greyscale sheet, the `.fnt`
   with the slot as the advance for a monotype design, and each digit's own width plus the gap for a
   variable-width one.
3. **Declare them** per device family (`resources-round-416x416/fonts/`, `resources-round-280x280/fonts/`), one
   font id per design, and load only the one chosen.
4. **Check** in `make check`, with a `--check` that redraws and compares pixels: every product has its fonts,
   every glyph is there, the sheets match the geometry.

Ten glyphs a font, with both colours from one font: hours and minutes need no second font, since `setColor` tints a
glyph *(measured: the prototype drew white hours and orange minutes from one font)*. A font of the mock's size per design and screen is about 1 to 4 KB in the build *(measured, above)*; no
stand-in was needed.

## Always-on

*Settled by #9: the scene keeps the full digits, in place, and lays a fine mesh over them that lights every second
pixel and moves by one each minute, so it needs no other font. It keeps to the original Venu's rules, by pixels and by time,
and every minute of the day is counted in `make check`
([Always-on in the code](../docs/development.md#always-on-in-the-code)). What follows is the spike's, from before that.*

**The rules** *(documented: the SDK's FAQ "How Do I Make a Watch Face for AMOLED Products",
`doc/docs/Connect_IQ_FAQ/How_Do_I_Make_a_Watch_Face_for_AMOLED_Products.html`, online in the
[Connect IQ FAQ](https://developer.garmin.com/connect-iq/connect-iq-faq/))*. For devices since the Venu 2, the epix
Pro among them, the rule is one: in always-on, use less than 10 % of the screen's *luminance*. The rules that more
than 10 % of the pixels on, or any pixel on longer than 3 minutes, shut the screen off are given for the original
Venu. Whether the epix Pro also shuts off a pixel left on for long is not documented; the family's faces treat it
as if it did *(assumed)*, and it is #9's to settle. MIP screens have no such protector *(assumed: the FAQ and the
API's `DeviceSettings.requiresBurnInProtection` speak of AMOLED only)*.

**How much `23:36` lights** at full size *(measured: the simulator's screens; every pixel with any channel above 40
of 255 counted as lit)*. It is a sample, not the worst case: `23:36` has the most elements of any time, but not
the most ink in every design (in Pen and brush and Dry brush Smear `23:44` inks more), and the threshold leaves out
dim pixels the rule counts as on:

| Denominator | epix Pro 47 mm | fēnix 7X |
|:--|--:|--:|
| **Luminance, of the square** (the epix Pro's rule) | 2.5 to 3.8 % | 2.9 to 3.7 % |
| Lit pixels, of the whole square (416² = 173,056; 280² = 78,400) | 5.2 to 6.4 % | 5.5 to 6.8 % |
| Lit pixels, of the round display (π r²) | 6.6 to 8.1 % | 7.0 to 8.7 % |

The ranges cover the five fonts and Geometric by primitives, which lights within 0.5 % of Geometric's font. Luminance here is
each pixel's relative luminance (sRGB, gamma 2.2) summed over the square; how the watch weighs it is not
documented, so that row is a guess at the rule's measure *(assumed)*; the pixel rows are the original Venu's
measure, for comparison. The sampled frames are well under 10 % by every
measure; the maximum over every time of day, counting every pixel that is not black, is for #9's simulation
below. A time also stands still for a minute and lights mostly the same pixels the next; if the epix Pro limits how long a
pixel stays on, the scene must move or change, whichever way it is drawn *(assumed)*. Both are #9's to settle, by the family's practice: a simulation that
draws every minute of a day from the face's own bitmaps and positions, and reports the most lit and any pixel lit
three minutes running, calibrated on a face that already ships *(the method is the family's, used for Matrix and
Heartrate Time; not run here)*.

What each approach needs for #9, depending on the scene it chooses:

- **Font**: if the scene keeps the full digits (moved, or masked), nothing new. If it needs an outline or a
  thinner weight, a second font per design and screen, made by the same tool by stroking the outlines inward, as
  `ttf2bmp --stroke` does for type *(assumed)*: another 1 to 4 KB each.
- **Primitives**: a parameter. `drawRoundedRectangle` and `drawCircle` with `setPenWidth` give an outline, and
  smaller `w` and `d` a thinner digit *(documented: the calls exist; not drawn here)*.
- **Polygons**: an outline needs a second, inset outline per element, computed in the export, drawn in the
  background colour over the first *(assumed)*.

## A mix

Two code paths are not worth it now *(assumed)*. Primitives serve two of the 20 saved designs, and only upright; a
font serves those two as well, with the same edges and 0.6 KB of heap. Whether primitives would draw them faster
is unmeasured (see [Draw cost](#draw-cost)).

The case for code is lean as a setting, which only Premium may have (#17):

- **Fixed leans as fonts.** Every lean is a font per design and screen, and an always-on variant doubles it. With
  the measured 1.2 to 4.4 KB a font, 6 designs × 3 leans × 2 come to 36 fonts, about 45 to 160 KB in each device's
  build *(assumed, from the measured sizes)*. Only the chosen font is loaded, so the heap stays at 0.6 KB; what
  the build size costs (the store's limit, the download, the watch's storage) was not looked at.
- **Lean by any angle, or weight.** Then cached polygons, rebuilt when the minute changes or a setting does, would
  draw the time, at 17 to 45 KB of heap with their data, and fonts would serve nothing else.
- **`drawBitmap2` with a shear** might lean one font's glyphs at run time; not tried.

Which of these, if any, is for #2 and #17 to decide with the bench build's figures.

## Open

Needs the owner:

- **On the wrist, epix Pro 47 mm**: the time of a frame, font against cached polygons, from a bench build that
  draws `23:36` in each way, times a batch of frames with `System.getTimer()`, and shows the figures on its screen.
  The counts above leave the native work out, which only the watch can time. Not built yet.
- **On a fēnix 7X, if one is at hand**: how the font's edges look in colour on the real MIP screen.
- **A decision for #2 and #17**: whether Premium has a lean setting, and if so fixed leans (fonts) or any angle
  (code).

Not measured: the graphics pool a font takes on the watch; `drawBitmap2` with a shear as a way to lean one font at
run time.

# Devices: the product list and the display-type policy

The spike of issue #5, 2026-12-22. It asks which watches BarDot Time supports: AMOLED only, or MIP as well;
round screens only, or rectangular ones too; and down to which screen size. The answer sets the product list,
and with it the resolutions (one font set each, [Rendering](rendering.md)), the launcher icon sizes, the
lowest Connect IQ version (`minApiLevel`) and the devices CI builds for.

**Decided on #5 and built by #18**: the recommended list, 68 products in nine resolutions
([What was decided](#what-was-decided)). What the face ships on now is in
[the device page](../docs/devices.md); this note keeps the investigation and the reasons, as they stood
before the fonts and the layout were built, with what #18 changed marked *(built, #18)*.

## Contents

- [The answer, in short](#the-answer-in-short)
- [How claims are marked](#how-claims-are-marked)
- [Method](#method)
- [The candidate sets](#the-candidate-sets)
- [What each resolution costs](#what-each-resolution-costs)
- [64 colours](#64-colours)
- [Small screens](#small-screens)
- [Memory](#memory)
- [Rectangular screens](#rectangular-screens)
- [The weakest products, for the limits run](#the-weakest-products-for-the-limits-run)
- [Sibling faces](#sibling-faces)
- [Recommendation](#recommendation)
- [What was decided](#what-was-decided)
- [Not verified](#not-verified)

## The answer, in short

**Decided:** the recommendation below, with the font tool's whole-pixel placement, (c), as MIP's
condition; rectangular screens are in; 0.1.0 ships on every approved product; `minApiLevel` is 5.0.0. The
stacked layout first got larger fonts of its own; since #21 it draws the one-line digits, so a design has one
font a resolution.

**Recommended, and taken: every colour watch on Connect IQ 5 or newer, round or rectangular, AMOLED and MIP (64 colours),
with a screen of at least 260 px, the Instinct Crossover AMOLED left out. The MIP part holds only on a
condition** (below). That is 68 products in nine resolutions: 260 and 280 MIP; 320 × 360, 360, 390, 416,
448 × 486, 454 and 466 AMOLED. Without MIP it is 53 products in seven resolutions,
still with (b) or (c) below for the Venu Sq 2, or 51 in six without it.

- **MIP, on a condition.** The Lite designs are solid shapes in two colours on black, with no gradient and no
  transparency, and 64 colours only shift their hues and coarsen their edges. But by the note's 2 px rule
  ([Small screens](#small-screens)), Roundish upright in one line (a Lite setting) closes its 8 to 1.5 px at
  260 and 1.6 px at 280, and Rounded Robotic keeps only 2.1 to 2.5 px. So MIP comes in only with one of:
  **(a)** Rounded Robotic's stem-to-dot gap `g` widened, for margin; **(b)** Roundish upright offered stacked
  only, or its dots spaced wider; **(c)** the font tool placing dot rows and stems on whole pixels at each
  resolution. (b) or (c) is needed; (c) covers both designs and is the one suggested; (a) is optional margin
  for Rounded Robotic on top of (b) or (c), never instead of them. The alternative, AMOLED only for 0.1.0,
  still needs (b) or (c) for the Venu Sq 2, or drops `venusq2` and `venusq2m`: 51 products in six resolutions.
- **Rectangular, yes** (decided). It needs a layout rule for a non-square screen: 3 products, 2 resolutions.
  Roundish upright in one line falls under 2 px on the Venu Sq 2 too, so the same (b) or (c) applies there.
- **260 px and up.** At 240 and 218, Rounded Robotic falls under 2 px in its saved layout as well.
- **The list was provisional** until a run of the face on the weakest products in the simulator, at their
  real limits. It passed ([The weakest products](#the-weakest-products-for-the-limits-run)) *(built, #18)*.

## How claims are marked

- *(documented)*: read from the Connect IQ SDK 9.3.1 device definitions,
  `~/Library/Application Support/Garmin/ConnectIQ/Devices/<id>/compiler.json` and `simulator.json`, or from a
  file this note names.
- *(measured)*: computed or run in this spike, as [Method](#method) says, or measured in
  [Rendering](rendering.md) (#3), which is named.
- *(assumed)*: reasoned, not measured.
- *(decided)*: decided on #5, 2026-12-22.
- *(built, #18)*: what the fonts, the layout and the runs of #18 give, where it settles or replaces what this
  note assumed.

KB is 1,000 bytes; MiB is 1,048,576 bytes, the unit the definitions' memory sizes come in.

## Method

1. **The catalogue.** `sdkmanager-config.ini` lists 180 device ids ever offered, and all 180 definitions are
   downloaded *(documented: the two lists compared, none missing)*. 149 of them can run a watch face
   (`appTypes` has `watchFace`). The candidates are those on Connect IQ 5.0 or newer (the lowest
   `connectIQVersion` of a product's part numbers), as in every family face: 76 products *(documented)*.
   Below 5.0 are, among others, the Venu, Venu Mercedes-Benz Collection, D2 Air, the LCD Venu Sq and Sq Music,
   and the older MIP watches with 8, 4 and 1 bits a pixel.
2. **Per product**, from the definitions: `displayType`, `bitsPerPixel`, `pixelFormat`, `resolution`,
   `display.shape`, `launcherIcon`, the watch face's `memoryLimit`, `watchdogCount`,
   `graphicsResourcePoolSize`, `ppi`, `deviceFamily`.
3. **Glyph sizes per screen** from the mock's own sizing (`face()` in `mock/index.html`: in one line the
   time fits 88 % of the width and at most half the height; stacked, 68 % of the width and a third of the
   height), applied to each saved design's settings at every candidate screen, with width and height taken
   apart for the rectangles. The narrowest features follow from the geometry in the
   [README](README.md#geometry) and the dot shapes in the mock (`dot()`: a square dot is 0.9 `d` wide and high,
   a rounded square 0.92 `d`, a pebble 0.857 `d` high at Notation's pen angle of 22°). The white between stem
   and dot is the nearest distance between the two outlines, waist and lean included, from the mock's shape code
   (`bar()`, `dot()`), before the equal-space solver, which moves it little for upright plain shapes
   *(assumed)*. For an upright straight stem it is `g` plus the dot's inset from its `d`-wide column. At 416 and 280 px this gives the same digit heights
   [Rendering](rendering.md#glyph-size) measured (74 to 104 px and 50 to 70 px in one line, 118 and 80 px
   stacked).
4. **The 64-colour palette.** Each design's colours, and the anti-aliased blends of them into black at every
   coverage, snapped to the nearest of `00 55 AA FF` per channel.
5. **A survey of every candidate's limits** from the SDK's device definitions, on a scratch copy of
   the project whose manifest lists all 73 colour products.

Nothing was built or run on a watch for this note.

## The candidate sets

Every set is Connect IQ 5.0 or newer. *R* is the number of distinct resolutions, *A* AMOLED and *M* MIP.

| Set | Products | Resolutions | R | Smallest screen | Launcher icons (px) | Lowest Connect IQ | CI families |
|:--|--:|:--|--:|:--|:--|:--|--:|
| **A** First targets: `epix2pro47mm`, `fenix7x` | 2 | 280 M, 416 A | 2 | 280 (fēnix 7X) | 40, 60 | 5.2.0 | 2 |
| **B** AMOLED, round | 51 | 360, 390, 416, 454, 466 | 5 | 360 (Forerunner 265S, Venu 2S) | 38, 54, 56, 60, 61, 65, 70 | 5.0.0 | 5 |
| **C** AMOLED, round and rectangular | 54 | B + 320 × 360, 448 × 486 | 7 | 320 × 360 (Venu Sq 2) | B + 40 | 5.0.0 | 7 |
| **D** B + MIP 280 | 58 | B + 280 | 6 | 280 | B + 40 | 5.0.0 | 6 |
| **E** B + MIP 260 and 280 | 66 | B + 260, 280 | 7 | 260 (fēnix 7, Forerunner 255 and 955) | B + 40 | 5.0.0 | 7 |
| **F** B + MIP 240 to 280 | 68 | B + 240, 260, 280 | 8 | 240 (fēnix 7S) | B + 40 | 5.0.0 | 8 |
| **G** B + MIP 218 to 280 | 70 | B + 218, 240, 260, 280 | 9 | 218 (Forerunner 255S) | B + 40 | 5.0.0 | 9 |
| **H** C + MIP 260 and 280 | 69 | C + 260, 280 | 9 | 260 | C | 5.0.0 | 9 |

*(documented: the definitions, as [Method](#method) reads them.)* The counts agree with sibling faces'
published lists, built the same way: Panorama Time's 51 (B), Zipper Time's 68 (F), Climber Time's 69 (H)
(their `docs/devices.md`). With rectangular screens decided, the candidates for 0.1.0 are **H** (with MIP) and
**C** (AMOLED only), each without the Instinct Crossover AMOLED: 68 and 53 products.

- **The products of each resolution** (device ids; every one round unless named):
  - 260 MIP: `fenix7`, `fenix7pro`, `fenix7pronowifi`, `fenix8solar47mm`, `fenix9prosolar47mm`, `fr255`,
    `fr255m`, `fr955`.
  - 280 MIP: `enduro3`, `enduro4`, `fenix7x`, `fenix7xpro`, `fenix7xpronowifi`, `fenix8solar51mm`,
    `fenix9prosolar51mm`.
  - 360 AMOLED: `fr265s`, `venu2s`.
  - 390 AMOLED: `approachs50`, `approachs7042mm`, `descentg2`, `descentmk343mm`, `epix2pro42mm`, `fr165`,
    `fr165m`, `fr170`, `fr170m`, `fr57042mm`, `fr70`, `instinct3amoled45mm`, `instinctcrossoveramoled`, `marq2`,
    `marq2aviator`, `venu3s`, `venu441mm`, `vivoactive5`, `vivoactive6`.
  - 416 AMOLED: `approachs7243mm`, `d2airx10`, `d2mach1`, `epix2`, `epix2pro47mm`, `fenix843mm`, `fenix943mm`,
    `fenix9pro43mm`, `fenixe`, `fr265`, `instinct3amoled50mm`, `venu2`, `venu2plus`.
  - 454 AMOLED: `approachs7047mm`, `approachs7247mm`, `d2mach2`, `d2mach2pro`, `descentmk351mm`,
    `epix2pro51mm`, `fenix847mm`, `fenix8pro47mm`, `fenix947mm`, `fenix9pro47mm`, `fr57047mm`, `fr965`, `fr970`,
    `marq3`, `venu3`, `venu445mm`.
  - 466 AMOLED: `fenix9pro51mm`.
  - Rectangular AMOLED: `venusq2`, `venusq2m` (320 × 360), `venux1` (448 × 486).
  - 240 MIP: `fenix7s`, `fenix7spro`. 218 MIP: `fr255s`, `fr255sm`.
- **Every MIP candidate is 8-bit, `pixelFormat` ARGB2222, 64 colours** *(documented)*. The 1-bit Instincts
  (`instinct3solar45mm`, `instincte40mm`, `instincte45mm`: semi-octagonal, two colours, 65,536 bytes for a watch
  face) are out of every set: two colours cannot tell hours from minutes, and their screens are another shape.
- **Every resolution is one display type** *(documented)*: 218 to 280 are MIP only, 320 and up AMOLED only. So
  a font set per resolution is also a font set per display type, at no extra cost (see [64 colours](#64-colours)).
- **The lowest Connect IQ version** of B to H is 5.0.0, from `venu2`, `venu2plus`, `venu2s`, `d2airx10` (and
  `venusq2`, `venusq2m` in C and H) *(documented)*. Every MIP candidate is 5.2.0 or newer. `minApiLevel` 5.0.0
  is decided: the face is simple and needs no gating by SDK version *(decided)*.
- **The launcher icon is per product, not per screen** *(documented)*: the 390 px products alone ask for 38,
  54, 56, 60 and 70 px. 38 px is `instinctcrossoveramoled`'s alone; every MIP candidate asks for 40.
- **CI** builds one product per `deviceFamily`, one family per resolution: 9 builds for H, 7 for C
  *(documented: the families; one product per family is CI's rule, `tools/ci-devices.py`)*.
- **The Instinct Crossover AMOLED** has physical hands that pass over the screen. Cateye Time leaves it out
  for that reason (its `docs/devices.md`, wkusnierczyk/garmin-cateye-time#7) *(documented there; nothing in the
  SDK definition says so)*. A digital time under two hands that tell the same time is covered half the day
  *(assumed)*; it is recommended out.

## What each resolution costs

With bitmap fonts ([Rendering](rendering.md#the-answer)), every resolution is a font per design,
generated by the font tool and checked in `make check`:

- **Designs:** Lite 5, Premium 20 (#17).
- **Layouts: ×1** *(built, #21)*. The stacked layout is a setting in both editions (#17), and draws the one-line
  digits at the same size. Until #21 it had fonts of its own, larger (118 to 137 px against 74 to 104 in one line
  at 416). The largest size for it is Premium's alone *(built, #22)*: a second font per design there, and a third
  for some designs on some screens ([fonts](../docs/fonts.md#premiums-largest-digits)).
- **Always-on:** AMOLED only, and no more fonts *(built, #9)*: the scene keeps the full digits, under a small picture
  that all the AMOLED screens share ([Rendering](rendering.md#always-on)); Premium has one more for its largest
  digits, and the rectangular screens a second. MIP needs none: the
  face stays whole with the wrist down, as on Foodie and Climber Time *(assumed, as there: MIP has no burn-in)*.

Fonts per set. In brackets, the always-on fonts a second weight would have added; #9 needs none:

| Set | AMOLED / MIP resolutions | Lite (5 designs) | Premium (20 designs, as saved) |
|:--|:--|--:|--:|
| A | 1 / 1 | 10 (+5) | 40 (+20) |
| B | 5 / 0 | 25 (+25) | 100 (+100) |
| **C** (AMOLED only) | **7 / 0** | **35 (+35)** | **140 (+140)** |
| D | 5 / 1 | 30 (+25) | 120 (+100) |
| E | 5 / 2 | 35 (+25) | 140 (+100) |
| F | 5 / 3 | 40 (+25) | 160 (+100) |
| G | 5 / 4 | 45 (+25) | 180 (+100) |
| **H** (with MIP) | **7 / 2** | **45 (+35)** | **180 (+140)** |

*(assumed: arithmetic on the counts above, with one font for both layouts and the always-on weight open; leaving
out the Crossover changes no resolution.)* A build carries its own resolution's fonts only, so a watch
carries 5 Lite fonts (10 with always-on) whatever the set. What grows with the set is generation time, the
checks, and the screens to look at.

**Premium's adjustments** (any lean, dot size, bar width, spacing; #17) cannot be fonts, which are fixed
shapes; [Rendering](rendering.md#a-mix) weighs drawing those in code. If Premium draws in code, its shapes are in
design units and cost nothing per resolution; only its saved designs as fonts would *(assumed)*. That is
#2's and #17's to settle, not this note's.

Besides fonts, a resolution costs:

- **A visual check** in the simulator, one product per resolution, by the owner: the screens the limits run keeps
  help *(assumed)*.
- **Icons:** generated per product by `garmin-graphics-generator` (#10); H or C without the Instinct Crossover
  AMOLED need 7 sizes: 40, 54, 56, 60, 61, 65, 70; the Crossover would add an eighth, 38 *(documented)*.
- **Always-on:** a count of a day's lit pixels, per AMOLED resolution *(built, #9: part of `make check`,
  [Always-on in the code](../docs/development.md#always-on-in-the-code))*.

## 64 colours

**What the screen does** *(documented: `pixelFormat` ARGB2222 in every MIP candidate's `compiler.json`)*: two
bits per channel, `00 55 AA FF`. That each colour is snapped to the nearest level is the sibling faces' finding
(wkusnierczyk/garmin-ferrata-time#39), not Garmin's documentation
*(assumed)*. The legibility mock-up of #4 (kept out of the repository) simulates
the fēnix 7X this way: a simulation, not the screen.

**The Lite designs' shapes survive.** They are bars and dots of one solid colour each, with no gradient and no
transparency (`design/settings/*.json`: no `rough`, `dry` or brush in Lite's five) *(documented)*. The
textures that suffer, Dry brush Smear's bristles (broken streaks at 280 px in the simulator,
[Rendering](rendering.md#edges)), are Premium's.

**The colours shift** *(measured: snapped as [Method](#method) says)*:

| Saved colour | Designs (Lite) | On 64 colours |
|:--|:--|:--|
| hours `#ffffff` | Geometric, Rounded Robotic, Waisted slanted | `#FFFFFF` |
| hours `#e3e3e3` (light grey) | Notation, Roundish upright | `#FFFFFF`: the softer grey is lost |
| minutes `#fe6a48` | Geometric, Waisted slanted | `#FF5555`, a pinker red |
| minutes `#ff6600` | Notation, Roundish upright | `#FF5500` |
| minutes `#fe902a` | Rounded Robotic | `#FFAA00`, a yellower orange |

Hours and minutes stay distinct in every Lite design, so the stacked colours by row and by column (#4) work if
each theme's two or three colours snap to different palette entries *(assumed)*.

**The edges pick up off-hue pixels.** An anti-aliased edge blends the colour into black, and the blend snaps
too *(measured: arithmetic over every coverage)*. All three minute colours land on `#555500`, an olive, over a
band of coverage just under half: from 0.30 for `#fe902a`, from 0.40 for `#fe6a48`, and from 0.42 for
`#ff6600`, the narrowest; lower coverage gives `#550000`. That is the greenish fringe
[Rendering](rendering.md#edges) saw on the fēnix in the simulator. Whites go through greys. Two ways out, both
cheap because the MIP resolutions have fonts of their own *(assumed; the themes have since taken the second)*:

- **The MIP fonts' coverage** made by the tool for the palette: hard edges, or a few levels chosen so the blend
  lands on palette colours of the same hue.
- **The theme colours** chosen from the 64 (as Foodie Time does, `source/utils/Colours.mc`), with blends that
  stay on hue. The themes are so chosen ([Settings](../docs/settings.md#theme)), and the
  same on every screen. Should they ever need a separate MIP palette, it can sit in the MIP
  resolutions' resource folders while every MIP resolution is MIP only; Ferrata Time's `tools/mip-jungle.py`
  keys it on `pixelFormat` instead, which holds even if a future product shares a resolution across display
  types.

How either looks on a real MIP screen, which reflects light rather than emitting it, is open.

## Small screens

*(The sizes here are the mock's, before #21 gave the watch its own: the digits as built, and the white between the
8's dots on whole pixels, are in [The digits' fonts](../docs/fonts.md#the-fonts-as-drawn).)*

The digit heights and the two narrowest Lite features, in each design's saved layout (four in one line,
Roundish upright stacked), and the narrowest in any layout Lite offers *(measured: the mock's sizing per
screen; millimetres from each product's `ppi`, documented)*:

| Screen | ppi | Digit height | Tightest 8 (saved) | Tightest stem-to-dot white (saved) | Tightest, any Lite layout |
|:--|--:|:--|--:|--:|--:|
| 218 MIP (Forerunner 255S) | not in its definition | 40 to 62 px | 1.8 px | 2.0 px | 1.3 px |
| 240 MIP (fēnix 7S) | 202 | 45 to 68 px, 5.6 to 8.6 mm | 1.9 px | 2.2 px | 1.4 px |
| **260 MIP** (fēnix 7, 255, 955) | 200 to 202 | 48 to 74 px, 6.0 to 9.4 mm | 2.1 px | 2.4 px | **1.5 px** |
| **280 MIP** (fēnix 7X) | 202 | 52 to 80 px, 6.5 to 10.0 mm | 2.3 px | 2.5 px | **1.6 px** |
| **320 × 360 AMOLED** (Venu Sq 2) | not in its definition | 59 to 91 px | 2.6 px | 2.9 px | **1.9 px** |
| 360 AMOLED (Forerunner 265S, Venu 2S) | 327 | 67 to 102 px, 5.2 to 8.0 mm | 2.9 px | 3.3 px | 2.1 px |
| 390 AMOLED | 325 to 326 | 72 to 111 px, 5.6 to 8.7 mm | 3.1 px | 3.5 px | 2.3 px |
| 416 AMOLED (epix Pro 47 mm, the reference) | 325 to 326 | 77 to 118 px, 6.0 to 9.2 mm | 3.4 px | 3.8 px | 2.4 px |
| 448 × 486 AMOLED (Venu X1) | 326 | 83 to 127 px, 6.5 to 9.9 mm | 3.6 px | 4.1 px | 2.6 px |
| 454 AMOLED | 326 | 84 to 129 px, 6.6 to 10.1 mm | 3.7 px | 4.1 px | 2.7 px |
| 466 AMOLED | 310 | 87 to 133 px, 7.1 to 10.9 mm | 3.8 px | 4.2 px | 2.7 px |

- **Physical size is not the limit.** A MIP screen's pixels are larger, so a digit is about as tall in
  millimetres on the fēnix 7S as on the epix, and the smallest is on the 360 px AMOLED watches.
- **Pixels are.** Two gaps are tightest:
  - **The 8's three dots**, 46 − `d`/2 − the dot's height apart, in design units: 46 − 1.5 `d` for a disc. The
    small ones come from the largest dots, `d` 30: Rounded Robotic 4.0 units, Roundish upright 3.4, Notation
    5.3 (at the same `d`, square and pebble dots, being less than `d` high, leave more than a disc would: Notation's
    pebble is 0.857 `d` high). Geometric and Waisted slanted (`d` 25) have 8.5. Rounded Robotic, saved in one line, is the tightest in the saved
    layouts (the table's fourth column).
  - **Stem to dot.** Rounded Robotic's `g` is 3 units, under its 8's 4.0, but its square dot is 0.9 `d` wide,
    centred in a `d`-wide column, so the white between stem and dot is 4.5 units: 2.4 px at 260 and 2.5 at 280.
    The others have more (Geometric 6, Waisted slanted 7.0, Roundish upright 7.6, their waists and lean
    included) or none by design (Notation's dots touch the stem).
- **The threshold, 2 px** *(assumed)*: a gap at least 2 px wide always leaves one whole pixel of background,
  wherever it falls on the pixel grid; a narrower one can be all part-covered pixels, which anti-aliasing turns
  into a dim bridge, and 8 starts to read as 1 ([README](README.md#the-ten-digits)).
- **What fails it.** **Roundish upright in one line**, which Lite offers since the stacked layout is a setting
  (#17): 1.5 px at 260, 1.6 at 280 and 1.9 on the Venu Sq 2. It passes on every round AMOLED screen (2.1 px at
  360). **Rounded Robotic** passes at 260 and 280 by 0.1 to 0.5 px (its 8 at 2.1 and 2.3 px, its stem white at
  2.4 and 2.5 px), and falls under at 240 and 218. Geometric, Notation and Waisted slanted keep at least 3.5 px at
  260 in their saved layouts (Notation's 8, 3.5 px; Geometric's stem white, 3.5; Waisted slanted's, 3.9), and
  Roundish upright, stacked as saved, 2.7 px.
- **So MIP, and the Venu Sq 2, need one of three** *(assumed: none tried)*:
  - **(a) Widen Rounded Robotic's `g`**, from 3 to 5 or so, for margin: a change to the design, in every edition
    and on every screen. Optional, on top of (b) or (c): it fixes nothing that fails.
  - **(b) Offer Roundish upright stacked only** (it was saved stacked), or space its dots wider: a #2 and #8
    question.
  - **(c) Place dot rows and stems on whole pixels** in the font tool, per resolution, like a font's hinting: a
    gap of 1 px then keeps one clean pixel. It changes no design and covers both, and also reopens 240 and 218.
    *Built by #7: the font tool does it ([The digits' fonts](../docs/fonts.md#whole-pixels)).*
  (b) or (c) is needed for Roundish upright, with or without MIP while the Venu Sq 2 is in; (a) or (c) gives
  Rounded Robotic more margin.
- **Premium, not in the table:** Roundish and Stickies (`g` 1, leaning 10°) have about 2.34 units of white
  between stem and dot *(measured: the outlines' nearest distance)*: 1.3 px at 260, 1.4 at 280 and 2.0 at 416 in
  one line, with their 8's at 1.9 and 2.0 px at 260 and 280. Rounded BigDot's 8 has 1.0 px at 416 in one line, and
  Notation twigs' 1.6 px at 260 *(assumed: its teardrop's height taken as 0.95 `d`)*; Notation slanted's brush dots
  leave its 8 about 2.2 px or more at 260. Those are the designs' questions (#2, #4), on every screen; (c) would help them too.

Whether a BarDot time reads well at these sizes is for the eye: the legibility mock-up (#4) draws both first
targets, and the owner's wrist settles it on the epix.

## Memory

Memory does not separate the sets:

- **The watch face's limit is 131,072 bytes on every candidate** *(documented)*; a loaded font adds 0.6 KB of
  heap, however large *(measured, [Rendering](rendering.md#memory-and-build-size))*. The face loads one font at a
  time, since `setColor` tints the same font for hours and minutes *(measured there)*.
- **The graphics pool**, where a font's bitmap goes from API 4.0, is 1 MiB on the MIP candidates (none given for
  `fenix7pronowifi` and `fenix7xpronowifi`) and 2 to 4 MiB on AMOLED *(documented)*. A one-line font sheet is about
  46,000 pixels at 416 and 22,000 at 280 *(measured, Rendering)*; as built (#21), the
  largest, Notation's, is 61,000 at 416, 76,000 at 466 and 29,000 at 280, and both layouts draw with it. Even at 4
  bytes a pixel that is about 0.3 MB at 466, against pools of 2 MiB and more on AMOLED, and 0.11 MB at 280
  against 1 MiB *(assumed: how the watch stores a font in the pool was not measured)*.
- **The build** carries its resolution's fonts: 1.2 to 4.4 KB each at 416 and 0.9 to 2.6 KB at 280
  *(measured, Rendering)*; as built, Lite's five sheets are 7 KB at 280 and 11 KB at 416 (#21). So roughly 50 to
  175 KB for Premium's 20 with always-on fonts *(assumed, from the first sizes)*; `maxPrgFilespace` is 64 MiB where the definition
  gives it *(documented)*; 24 colour candidates omit it, among them `fr255`, `fr955` and `venu2s`, and no
  documented default was found. The store's own size limit was not looked at.
- **Premium drawn in code** would add 26 to 44 KB of heap for cached polygons with their data *(measured,
  Rendering: Roundish and Dry brush Smear)*, about 17 KB for Geometric *(assumed there)*: it fits every
  candidate's 131,072 bytes alike.

## Rectangular screens

**In:** squarish screens are fine, and may suit the stacked layout better. Three products, two
resolutions *(documented)*:

| Product | Screen | Connect IQ | Icon | ppi |
|:--|:--|:--|--:|--:|
| `venusq2`, `venusq2m` (Venu Sq 2, Sq 2 Music) | 320 × 360 | 5.0.0 | 40 | not given |
| `venux1` (Venu X1) | 448 × 486 | 6.0.3 | 65 | 326 |

Unlike Zipper or Panorama Time, whose designs follow the round screen, BarDot's time is a centred block. What
the rectangles need:

- **A layout rule for a non-square screen**, in the code and in the mock, which today size by one side: the
  width bounds the one-line time and the height the stacked one, each a fraction of its own side. With the
  mock's fractions, the Venu Sq 2's digits are 77 to 87 % of the epix's, since some stacked designs are bound by
  the height at 416 *(measured: the mock's rule with width and height apart)*; a rule of its own could give the stacked
  layout more of the height *(assumed)*.
  *(built, #18)*: the mock's fractions of each side, but the stacked rows' 68 % of the width, there for the
  circle, is 88 % on a rectangle, as in one line. So the height bounds the stacked time: its digits are 117 to
  119 px on the Venu Sq 2 and 160 on the Venu X1, against 117 to 137 on the epix
  at the time.
  *(built, #21)*: the width bounds the one line on a rectangle as on a circle, 88 % of it for the widest time, and
  the stacked time has the same digits: a compact block, 42 to 45 % of the width and 39 to 56 % of the height
  ([The size of a digit](../docs/fonts.md#the-size-of-a-digit)). The mock still draws round screens alone.
- **Two more resolutions of fonts** *(built, #18)*: 10 Lite fonts since #21, and none for always-on (#9).
- **Two more always-on simulations** *(built, #9: part of `make check`)* **and visual checks**, on screens for which no watch is at hand.
- **Legibility:** Roundish upright in one line is 1.9 px on the Venu Sq 2, so the condition of
  [Small screens](#small-screens) applies there even without MIP. With whole pixels it keeps 2 there
  *(built, #18)*.

The icon sizes (40, 65) are already in the set.

## The weakest products, for the limits run

The survey of all 73 colour candidates finds 33 groups of limits *(measured: [Method](#method), 5)*. The ones
that decide:

- **`fr255` (260) and `fr255s` (218): watchdog 120,000**, half the rest. Every other candidate has 240,000.
- **The MIP products' 1 MiB graphics pool**, with `fenix7pronowifi` and `fenix7xpronowifi` giving none.
- **The 5.0.0 products** (`venu2s`, `d2airx10`, `venusq2` and their groups), the oldest firmware in the set.

A font frame counts 55 instructions *(measured, Rendering)*, far under any limit, but a run at the limits is what
lists a product: the face must run on the weakest products in at most 75 % of their limits. CI's
first-by-name product per family (`fenix7` for 260) is not the weak one.

**The run** *(built, #18)*: the face, with its settings menu, passed on `fr255`, a 1 MiB-pool MIP product and
5.0.0 products, far under 75 % of each limit. The figures, how they were measured and what a simulator cannot show are in
[the device page](../docs/devices.md#the-weakest-watches).

## Sibling faces

| Face | Policy | Why |
|:--|:--|:--|
| Matrix, Cateye, Panorama, Agenda Time | AMOLED only | colour ramps, gradients or grey steps that band in 64 colours |
| Zipper Time | round, AMOLED and MIP, 240 px and up | a few solid shapes in four colours; squares of an even pixel count |
| Climber Time | AMOLED and MIP, 260 px and up, rectangular too | holds and routes need the pixels and colour |
| Ferrata Time | round, AMOLED and MIP, 280 px and up | its smallest text below 280 px (and a barometer) |
| Foodie Time | `epix2pro47mm` and `fenix7x` in its first version, widened later | |

*(documented: each face's `docs/devices.md`.)* **BarDot resembles Zipper Time most**: solid shapes, two or three
colours, nothing that needs a colour ramp, and a floor set by a feature's pixel count. With rectangular screens
in, its recommended list is Climber Time's, less the Instinct Crossover AMOLED.

## Recommendation

All of it was taken, on every approved product
([What was decided](#what-was-decided)).

**The policy.** Colour watches, round and rectangular, Connect IQ 5.0 or newer, AMOLED and 64-colour MIP,
screens of 260 px and up; the Instinct Crossover AMOLED out (its hands). Every resolution has its fonts, one
per design, the MIP ones made for the palette. **MIP, and Roundish upright's one-line layout on the
Venu Sq 2, on condition of (c), whole-pixel placement in the font tool**, with (b) as the fallback if the tool
cannot do it; (a) only as optional margin for Rounded Robotic, on top of (b) or (c).

**The list for 0.1.0 (Lite)**: every approved product; which products are approved is open (MIP, the
smallest screen, the Crossover):

- **With MIP: set H without the Instinct Crossover AMOLED, 68 products** in nine resolutions (260, 280,
  320 × 360, 360, 390, 416, 448 × 486, 454, 466), `minApiLevel` 5.0.0, icons 40, 54, 56, 60, 61, 65 and 70 px,
  nine CI families, 45 Lite fonts, and none for always-on (#9).
- **AMOLED only: set C without the Crossover, 53 products** in seven resolutions, the same icons, seven CI
  families, 35 Lite fonts, still with (b) or (c) for the Venu Sq 2; or without `venusq2` and `venusq2m`,
  51 products in six resolutions (the Venu X1 stays), six icon sizes (no 40 px), six CI families, 30 Lite
  fonts.
- The two first targets stay the references: `epix2pro47mm` (the default `DEVICE`) and `fenix7x`.
- **Final only after** the limits run on `fr255`, a 1 MiB-pool MIP product and a 5.0.0 product, once #7 draws
  the digits, and the owner's look at one product per resolution. A product that fails it leaves the
  list; if that run or the font tool cannot be ready, set A (the two first targets) is the contingency, not
  the plan.

**What grows later:**

- **Premium** takes the same list; its 15 more designs add fonts per resolution only if they stay fonts (#17).
  Its texture design (Dry brush Smear) and tight ones (Roundish, Stickies, Rounded BigDot, Notation slanted and
  twigs) need a look at 260 and 280 px first.
- **240 and 218 px** (+4 products) if (c) is built and the limits run passes on `fr255s`.

## What was decided

On #5:

- **Rectangular screens: in.** The Venu Sq 2, Sq 2 Music and Venu X1, with a layout rule for non-square screens.
- **MIP: in**, on condition (c): the font tool places dot rows and stems on whole pixels, as #7 built it.
- **The smallest screen: 260 px.** 240 and 218 stay out.
- **The Instinct Crossover AMOLED: out**, for its hands.
- **0.1.0 ships on every approved product**: set H without the Crossover, 68 products in nine resolutions.
- **`minApiLevel` 5.0.0.** The face is simple and needs no gating by SDK version.
- **The stacked layout gets fonts of its own size**: two fonts per design and resolution. Reversed on #21: both
  layouts draw the same digits, one font per design and resolution.

#18 put this into the manifests, the fonts, the layout, the icons and CI, and #9 added always-on, on the seven
AMOLED resolutions alone.

## Not verified

- Nothing ran on a watch.
- How 64 colours, and the edge fixes above, look on a real MIP screen.
- The published device list (developer.garmin.com) was not re-read; the SDK's catalogue and definitions agree,
  and so do three sibling faces' counts.
- The graphics pool a font takes on the watch (the simulator's figure is in
  [the device page](../docs/devices.md#the-weakest-watches)), and the store's size limit.
- The 2 px threshold is reasoning, not a reading test; the stem-to-dot white is the mock's geometry before its
  equal-space solver.
- The Instinct Crossover AMOLED's hands are not in its definition.

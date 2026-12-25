# Devices

BarDot Time runs on every colour watch with Connect IQ 5.0 or newer and a screen of at least 260 px,
round or rectangular, but for one: 68 products, 53 AMOLED and 15 MIP (64 colours). Both editions have
the same list, in [`manifest.xml`](../manifest.xml) and `manifest-premium.xml`, and so has the [development
build](development.md#the-development-build), in `manifest-dev.xml`. The reasons are in
[the device policy](../design/devices.md).

## Contents

- [The watches](#the-watches)
- [What is left out](#what-is-left-out)
- [Adding a product](#adding-a-product)
- [The weakest watches](#the-weakest-watches)
- [The size of a build](#the-size-of-a-build)
- [The pictures of the designs](#the-pictures-of-the-designs)
- [Launcher icons](#launcher-icons)

## The watches

| Screen | Display | Products | Watches |
|:--|:--|--:|:--|
| Round 260 | MIP | 8 | fēnix 7 / quatix 7, fēnix 7 Pro and 7 Pro Solar (no Wi-Fi), fēnix 8 Solar 47 mm, fēnix 9 Pro Solar 47 mm, Forerunner 255 and 255 Music, Forerunner 955 / Solar |
| Round 280 | MIP | 7 | fēnix 7X / tactix 7 / quatix 7X Solar / Enduro 2, fēnix 7X Pro and 7X Pro Solar (no Wi-Fi), fēnix 8 Solar 51 mm / tactix 8 Solar 51 mm, fēnix 9 Pro Solar 51 mm, Enduro 3, Enduro 4 |
| Round 360 | AMOLED | 2 | Forerunner 265s, Venu 2S |
| Round 390 | AMOLED | 18 | epix Pro (Gen 2) 42 mm, MARQ (Gen 2) and MARQ (Gen 2) Aviator, Venu 3S, Venu 4 41 mm, vívoactive 5, vívoactive 6, Approach S50, Approach S70 42 mm, Descent G2, Descent Mk3 / Mk3i 43 mm, Forerunner 70, Forerunner 165 and 165 Music, Forerunner 170 and 170 Music, Forerunner 570 42 mm, Instinct 3 AMOLED 45 mm |
| Round 416 | AMOLED | 13 | epix (Gen 2) / quatix 7 Sapphire, epix Pro (Gen 2) 47 mm / quatix 7 Pro, fēnix 8 43 mm, fēnix 9 43 mm, fēnix 9 Pro 43 mm, fēnix E, Venu 2 and 2 Plus, Approach S72 43 mm, D2 Air X10, D2 Mach 1, Forerunner 265, Instinct 3 AMOLED 50 mm |
| Round 454 | AMOLED | 16 | epix Pro (Gen 2) 51 mm / D2 Mach 1 Pro / tactix 7 AMOLED, fēnix 8 47 and 51 mm / tactix 8 / quatix 8, fēnix 8 Pro 47 and 51 mm / MicroLED / quatix 8 Pro, fēnix 9 47 and 51 mm, fēnix 9 Pro 47 mm, MARQ (Gen 3), Venu 3, Venu 4 45 mm / D2 Air X15, Approach S70 47 mm, Approach S72 47 mm, D2 Mach 2 and 2 Pro, Descent Mk3i 51 mm, Forerunner 570 47 mm, Forerunner 965, Forerunner 970 |
| Round 466 | AMOLED | 1 | fēnix 9 Pro 51 mm |
| Rectangular 320 × 360 | AMOLED | 2 | Venu Sq 2 and Sq 2 Music |
| Rectangular 448 × 486 | AMOLED | 1 | Venu X1 |

Every screen has fonts of its own, one for each design ([the digits' fonts](fonts.md)). On every screen, round or
rectangular, the width bounds the one-line time, and the stacked one has the same digits
([size](fonts.md#the-size-of-a-digit)). Premium's own designs and its [largest stacked
digits](fonts.md#premiums-largest-digits) have more fonts for every screen.

## What is left out

- **The Instinct Crossover AMOLED**: its hands pass over the screen.
- **Screens under 260 px** (fēnix 7S and 7S Pro, Forerunner 255S and 255S Music): the narrowest gaps of
  the digits close.
- **1-bit screens** (Instinct 3 Solar, Instinct E): two colours cannot tell the hours from the minutes.
- **Watches below Connect IQ 5.0**, such as the Venu, the Venu Sq and the fēnix 6.

## Adding a product

1. Check it against the policy above, and download its definition in the SDK manager.
2. Add it to `manifest.xml`, and copy the line to `manifest-premium.xml` and `manifest-dev.xml` (`make check-manifests`).
3. If its screen is new, add it to `SCREENS` in `tools/make-fonts.py` and to the jungles, for the fonts and for
   always-on, and run `make fonts` ([Adding a resolution](fonts.md#adding-a-resolution-or-a-design)).
4. Run `make check-design-pictures`: it says whether the product's menu has room for its screen's [pictures of the
   designs](#the-pictures-of-the-designs). A new screen needs a line in `PICTURES` in `tools/design-pictures.py`.
5. Run `make icons`: it maps the product to its icon, and adds the size if it is new.
6. If its limits are lower than those of the products run below, run the face on it before listing it.

CI needs no edit: its builds and unit tests take one product per screen from the manifest
([CI](development.md#ci)). The container image must have the product's definition.

## The weakest watches

A watch stops a face that runs too many instructions in one call, or runs out of memory, and the limits are
the product's own. The face must run within 75 % of them on the weakest products of the list: the
Forerunner 255, whose watchdog allows half the instructions of every other product; a MIP watch with a
graphics pool of 1 MiB, the smallest; and watches on Connect IQ 5.0.0, the oldest.

It does, far under each limit, awake and in always-on, in both editions.

**Instructions in a call.** A watch stops the face at 120,000 on the Forerunner 255, and at 240,000 on the other three.
The face's start reads the settings and loads the font, and is one call; an update is another. At most, with the watch set to
12 hours, whose [bars of am and pm](fonts.md#the-bars-of-am-and-pm) are two more glyphs to place and to draw:

| Product | Lite: start | Lite: update awake | Lite: in always-on | Premium: start | Premium: update awake | Premium: in always-on |
|:--|--:|--:|--:|--:|--:|--:|
| `fr255` | 800 | 900 | | 1,900 | 900 | |
| `fenix7x` | 800 | 900 | | 1,900 | 900 | |
| `venusq2` | 800 | 900 | 1,300 | 1,900 | 900 | 1,400 |
| `venu2s` | 800 | 900 | 1,300 | 1,900 | 900 | 1,400 |

On a 24-hour watch an update takes about 650 awake, where it took 550 before there were the bars
([#51](https://github.com/wkusnierczyk/garmin-bardot-time/issues/51)), and in always-on 1,100. So the face alone takes at
most 1.6 % of what the Forerunner 255 allows. Opening the settings menu, with a row for each
setting, takes more: at most 2,600 in Lite and 3,500 in Premium, 2.2 and 2.9 % there. Most of all takes [the list of the
designs](settings.md#the-list-on-the-watch), opened and a design selected: at most 10,200, 8.5 % there, on the `fr255`,
the `fenix7x`, the `epix2pro47mm` and the `venusq2`, in both editions.

**Memory.** Lite, with Notation, its largest font, stacked in Paper, but for the pool, which is the larger of that
one's and the default settings' (Hourglass in one line):

| Product | Why | Heap at its peak | Smallest graphics pool it runs in |
|:--|:--|:--|:--|
| `fr255` | half the watchdog | 21.8 of 123.8 KB (18 %) | about 3 KB of 1,049 (0.3 %) |
| `fenix7x` | MIP, 1 MiB pool | 21.8 of 123.8 KB (18 %) | about 10 KB of 1,049 (1 %) |
| `venusq2` | 5.0.0, rectangular | 22.7 of 123.8 KB (18 %) | about 4 KB of 2,097 (0.2 %), in always-on too |
| `venu2s` | 5.0.0, round | 22.8 of 123.8 KB (18 %) | about 20 KB of 2,097 (1 %), and 30 KB (1.4 %) in always-on |

Premium is the heavier: it has more settings and designs, and larger fonts. With its heaviest settings, the largest font
stacked in columns, in Paper by column. The heap is with all 16 designs, in Spanner; the pool was measured with the
first five, and is the larger of Notation's and Bricks', whose largest fonts are the biggest among those:

| Product | Heap at its peak | Smallest graphics pool it runs in |
|:--|:--|:--|
| `fr255` | 27.6 of 123.8 KB (22 %) | about 4 KB of 1,049 (0.4 %) |
| `fenix7x` | 27.6 of 123.8 KB (22 %) | about 21 KB of 1,049 (2 %) |
| `venusq2` | 28.9 of 123.8 KB (23 %) | about 7 KB of 2,097 (0.3 %), in always-on too |
| `venu2s` | 28.8 of 123.8 KB (23 %) | about 30 KB of 2,097 (1.4 %), and 40 KB (1.9 %) in always-on |

At most 27.2 KB stay in use after it. The heap is the same on a 12- and on a 24-hour watch, to 0.2 KB. The bars of am and pm
took 1.5 to 1.7 KB of it in Lite, and in Premium, whose tables have a font more for each design and 25 numbers more for two of
them, 3.4 to 3.6 KB. The pool was measured with a 24-hour watch, whose largest fonts are the larger ones; with
the bars, in Bricks stacked, none of these figures was exceeded.

**Why Premium's metrics are in a table for each design.** The peak is the moment a font's metrics are read, and their
table is read whole. (The figures in this paragraph are from before the bars of am and pm.) Premium had one for all its fonts, 10 to 14 of them with five designs, and its peak was 23.7 to
26.0 KB. With 16 designs that table has 33 to 38 fonts, and the peak on the `venusq2`, which has the most, was 44.2 KB
(36 %). That is within the bound, but nearly twice the rest of the face, it would grow with every design, and `monkeyc`
warns of a table over 8 KB. With a table for each design, of two or three fonts then and one more now, the peak is lower than it was with five
designs, and does not depend on how many there are; it costs 100 instructions at the start.

With the settings menu opened over the face, settings stepped there and About opened, the heap's peak was 21.8 KB
(18 %) in Lite, its locked rows selected too, and 24.3 KB (20 %) in Premium, on the `fr255` and the `fenix7x`. Premium's pool with the menu, measured
before always-on, was the awake face's. Lite's, 41 KB, was measured with the larger fonts the stacked layout had before
[#21](https://github.com/wkusnierczyk/garmin-bardot-time/issues/21), and not again since. These figures and those of the list of the designs, next, were not measured again with the bars of am and
pm, which add to them the KB said above, and a row to the menu.

**The list of the designs** takes the most of the heap, some 13 KB while it is open, for its 16 rows. Closed, it leaves
nothing. The peak with it open over the menu and the face, scrolled to its end, closed and opened again, and the smallest pool
in which it opened and a design was selected:

| Product | Lite: heap | Premium: heap | Lite: pool | Premium: pool |
|:--|:--|:--|:--|:--|
| `fr255` | 35.1 of 123.8 KB (28 %) | 39.6 KB (32 %) | about 5 KB of 1,049 (0.5 %) | about 5 KB (0.5 %) |
| `fenix7x` | 35.2 of 123.8 KB (28 %) | 39.6 KB (32 %) | about 55 KB of 1,049 (5 %) | about 15 KB (1.4 %) |
| `epix2pro47mm` | 36.0 of 123.8 KB (29 %) | 40.7 KB (33 %) | about 90 KB of 3,146 (3 %) | about 90 KB (3 %) |
| `venusq2` | 36.0 of 123.8 KB (29 %) | 40.8 KB (33 %) | about 5 KB of 2,097 (0.2 %) | about 10 KB (0.5 %) |

The pictures are in the pool, not in the heap, so a font for each design, or one sheet of all the digits, would save
none of the heap. Were a watch to keep all 16 at 4 bytes a pixel, they would take 13 % of the pool on the fēnix 7X,
and at most 15 % on any product.

**[Always-on](settings.md#always-on)**, which only the AMOLED products have, lays a picture over the digits. Going back
and forth between awake and always-on at every update takes no more than always-on alone. What it added to the heap in
use, in Lite, against the build before it: on the AMOLED products 0.9 KB awake, and 1.3 KB once always-on has been
shown, since the face then keeps its picture; on the MIP ones, 0.1 KB.

**How it was measured** (2026-12-23, in the simulator: the instructions of the start and of the updates with SDK 9.3.1,
the one CI builds with, and the menu's, the heap and the pool with SDK 9.3.0):

- **Instructions and pool.** The product's limit was lowered in the simulator's device definition, step by step,
  until the face stopped: to 100 instructions, and 1,000 bytes for the pool. The figure is the lowest limit it ran in.
- **The start** is everything before the first update, in the build as it is, with the stored settings at their
  defaults and at the heaviest, in Notation and in Bricks; the figure is the largest.
- **An update** is the largest of 31, in one line and stacked, in Bricks, whose digits are the widest, and in
  Premium's largest size. That build had its settings written in, so that its start took less than an update, and the
  time replaced, to draw all ten digits in turn, with an update asked for at once after the last. For always-on, it
  drew that scene at every update, with the minute moving on. The pool was measured with such builds too, their start
  included; its figures are approximate: they depend on the digits drawn and differ by 1 KB or so from run to run.
- **Premium with 16 designs** (2026-12-24, SDK 9.3.1): its start and its heap in the same way, on the products the
  tables name; the start with the default settings and the heaviest, in Spanner.
- **The settings** were opened as the watch opens them, by the simulator's *Trigger App Settings*, and driven by
  its buttons, on the first two products, or its touch screen; then back to the face, which had to go on drawing.
  With the buttons every setting was stepped, and Lite's locked rows selected; on the touch screens the design, the
  layout, the size and, on the Venu 2S, the theme.
- **The list of the designs** (2026-12-24, SDK 9.3.0): with the heaviest settings of the two tables above, on the four products its
  own names, by their buttons or the touch screen; the limits in steps of 200 instructions and 5,000 bytes. Lite's start with
  it in the same way, with its heaviest settings.
- **With the bars of am and pm** (2026-12-25, SDK 9.3.1): the instructions of an update as the limit at which 50 of them in one call
  still ran, over 50, at times from 10:00 to 12:56, in one line and stacked, in Bricks and in Premium's largest size, awake
  and in always-on; the start, the heap and the pool as below and above, with the watch set to 12 hours, the start and the heap with the heaviest settings.
- **The heap** is the peak the simulator's *View Memory* shows, on all four products and in both editions, for the
  build as it is but for its defaults, Notation stacked in Paper and Premium's heaviest settings, and a line printed
  when the menu opens. Its KB are 1,024 bytes; the pool's here are 1,000. The two
  AMOLED products were sent to always-on, awake, off and to always-on again by the simulator's *Display Mode*
  first. The heap in use, for what always-on added, is `System.getSystemStats().usedMemory` at the 16th
  update, awake, and at the 40th, asleep since the 16th, in the builds before and after.
- The face was run too on the same four products at their real limits, with the default settings and the heaviest
  (SDK 9.3.1) and with the menu (SDK 9.3.0), and passed.

**One font is held at a time.** When a setting asks for another, the old one is gone once the new one is loaded, which
Premium's `StackedTest` checks at every change. The simulator's pool lets the old one go a little later: with
the build changed to load another design's largest font at every update, one right after the other, the fēnix 7X needs
about 38 KB of pool, two fonts' worth, the Venu 2S about 54 KB, the Venu Sq 2 8 KB, and a call takes 1,000
instructions (SDK 9.3.0).

**What the simulator cannot show:**

- **How a watch keeps a font in its graphics pool.** The simulator seems to load only the digits it draws, and
  to drop them when the pool is short, so the pool above is the least the face runs in, not what it takes.
  Were a watch to keep the whole font at 4 bytes a pixel, Lite's largest would take 12 % of the pool, on the
  416 px products with 2 MiB (11 % on the fēnix 7X), and Premium's 23 %, there and on the Venu Sq 2 (21 % on the
  fēnix 7X).
- **Two products' pool**: the definitions of `fenix7pronowifi` and `fenix7xpronowifi` give none.
- **How long an update takes**, and what it costs the battery: the simulator runs at the computer's speed.
- **How the face looks** on a real 64-colour MIP screen.

## The size of a build

The program a watch gets has the fonts of its own screen. In KB of 1,000 bytes, as `make export`
builds it, for one product of each screen: before and with the [pictures of the 16
designs](#the-pictures-of-the-designs), for Premium with its first five designs too, and with the
[bars of am and pm](fonts.md#the-bars-of-am-and-pm), which in Premium bring a 12-hour watch's largest digits:

| Product | Screen | Lite | Lite, with the pictures | Lite, with the bars | Premium, 5 designs | Premium, 16 designs | Premium, with the pictures | Premium, with the bars |
|:--|:--|--:|--:|--:|--:|--:|--:|--:|
| `fr255` | 260 | 27 | 33 | 34 | 56 | 146 | 152 | 224 |
| `fenix7x` | 280 | 19 | 26 | 28 | 31 | 89 | 95 | 142 |
| `venu2s` | 360 | 31 | 44 | 46 | 52 | 129 | 141 | 200 |
| `epix2pro42mm` | 390 | 32 | 45 | 46 | 58 | 142 | 154 | 216 |
| `epix2pro47mm` | 416 | 32 | 45 | 47 | 50 | 138 | 151 | 216 |
| `fr965` | 454 | 35 | 49 | 51 | 58 | 159 | 173 | 244 |
| `fenix9pro51mm` | 466 | 35 | 51 | 52 | 57 | 166 | 181 | 256 |
| `venusq2` | 320 × 360 | 35 | 47 | 49 | 95 | 243 | 255 | 356 |
| `venux1` | 448 × 486 | 35 | 51 | 53 | 65 | 197 | 213 | 293 |

The store's bundle, with the programs of all 68 products, went from 1.8 to 2.7 MB for Lite with the pictures, and for
Premium from 3.1 to 10.0 MB with the designs, and to 10.9 MB with the pictures; with the bars of am and pm they are 2.8 and 15.6 MB. The size takes room in the watch's
storage alone: a font, like a table or a picture, is read only when it is used.

## The pictures of the designs

[The list of the designs](settings.md#the-list-on-the-watch) on the watch has a picture of a 9 in each, white
on black. `make design-pictures` draws them with
`tools/design-pictures.py` from the geometry the fonts are drawn from, at the size of the screen, not scaled;
`make check-design-pictures`, part of `make check`, compares them pixel by pixel. Both editions have all 16.

The watch's menu draws them, in a box beside the row's text whose size is the product's own, and cuts what does not
fit. So a screen's pictures fit the smallest box of its products, and are drawn in the middle of a larger one:

| Screen | The menus' boxes | Picture | The 9's height |
|:--|:--|--:|--:|
| Round 260 | 40 × 50 to 45 × 82 | 40 × 50 | 44 |
| Round 280 | 40 × 56 to 47 × 86 | 40 × 54 | 48 |
| Round 360 | 60 × 84 to 60 × 89 | 60 × 80 | 68 |
| Round 390 | 60 × 80 to 65 × 128 | 60 × 78 | 68 |
| Round 416 | 60 × 80 to 70 × 128 | 60 × 80 | 70 |
| Round 454 | 60 × 87 to 76 × 140 | 60 × 86 | 74 |
| Round 466 | 78 × 117 | 76 × 96 | 84 |
| Rectangular 320 × 360 | 53 × 96 | 52 × 78 | 64 |
| Rectangular 448 × 486 | 75 × 138 | 74 × 104 | 88 |
| Instinct 3 AMOLED, 45 and 50 mm | 60 × 30 | 30 × 30 | 28 |

The Instinct 3 AMOLED has pictures of its own (`resources-design-pictures-small/`), which `monkey.jungle` gives to its two
products. The boxes are those of the SDK's device definitions, and `make check-design-pictures` compares them with
every product's where the definitions are.

- **Black is drawn, not left clear.** The menu of some watches is white in the simulator, the Venu 2S's for one, and
  a white 9 would not show there. Where a row has a colour of its own, the picture is a black tile on it.
- **The edges are smoothed in 16 greys**, black and white among them, and on a MIP screen in the 4 that its 64 colours have, so
  nothing is dithered. The bitmaps' palette names just these, which changes no pixel and takes up to 2 KB off a program
  against the 256 that `monkeyc` would take. The files are RGB all the same: a PNG with one channel of grey comes out brighter.
- **The dots and the stem stay apart** at every size, but in Notation, Hook, Tempo and Twig, whose dots touch the stem by
  design. On the Instinct 3 AMOLED, where a 9 is 28 px high, the corner of Pennant's lower dot meets the stem, and the streaks in
  Bristle's stem run into a grey. `make test-design-pictures` holds the parts.
- **The menu's icon is a `WatchUi.Bitmap`.** With the loaded bitmap itself, which the interface also allows, the
  simulator (SDK 9.3.0) ends the app as the list opens.

## Launcher icons

The icon is the Geometric style's digit 2, upright: a white stem between two orange dots (`#FF5500`), the
upper left and the lower right one, on black. The digit is 63 % of the icon's height, so that a margin is
left around it, as in the icons of the other faces of the collection. It is drawn for each size, not scaled: the dots, the stem and
the gaps between them are whole pixels, so that at 40 px the parts stay apart and their straight edges
sharp. The stem is exactly in the icon's middle.

Premium's icon has the same digit, pixel for pixel, and a gold star (`#FFAA00`) in the upper right corner,
which the digit leaves free. The star's tips are on a circle 38 % of the icon's edge wide, and at least one
pixel stays clear between it and the stem. All four colours are among the 64 of a MIP screen. The
[development build](development.md#the-development-build) has Lite's icon.

The size is the product's own, not its screen's, and the same in both editions. `make icons` draws each
size, Lite's with `tools/launcher_icon.py` into `resources-icon-<size>/` and Premium's with
`premium/tools/launcher_icon.py`, which adds the star to Lite's, into `premium/resources-icon-<size>/`. It
writes the mappings in `monkey.jungle` and `premium.jungle`, and the table below, from the device
definitions. `make check-icons`, part of `make check`, checks all of it, and that Premium's icons are Lite's
but for the star; `make export` fails on an icon that is not the size its product asks for.

Each product gets the launcher icon its device asks for:

| Product             |    Icon |
| :------------------ | ------: |
| approachs7047mm     | 70 x 70 |
| d2airx10            | 70 x 70 |
| venu2               | 70 x 70 |
| venu2plus           | 70 x 70 |
| venu3               | 70 x 70 |
| venu3s              | 70 x 70 |
| approachs7247mm     | 65 x 65 |
| d2mach2             | 65 x 65 |
| d2mach2pro          | 65 x 65 |
| fenix847mm          | 65 x 65 |
| fenix8pro47mm       | 65 x 65 |
| fenix947mm          | 65 x 65 |
| fenix9pro47mm       | 65 x 65 |
| fenix9pro51mm       | 65 x 65 |
| fr57047mm           | 65 x 65 |
| fr965               | 65 x 65 |
| fr970               | 65 x 65 |
| marq3               | 65 x 65 |
| venu445mm           | 65 x 65 |
| venux1              | 65 x 65 |
| venu2s              | 61 x 61 |
| approachs7042mm     | 60 x 60 |
| approachs7243mm     | 60 x 60 |
| d2mach1             | 60 x 60 |
| descentg2           | 60 x 60 |
| descentmk343mm      | 60 x 60 |
| descentmk351mm      | 60 x 60 |
| epix2               | 60 x 60 |
| epix2pro42mm        | 60 x 60 |
| epix2pro47mm        | 60 x 60 |
| epix2pro51mm        | 60 x 60 |
| fenix843mm          | 60 x 60 |
| fenix943mm          | 60 x 60 |
| fenix9pro43mm       | 60 x 60 |
| fenixe              | 60 x 60 |
| fr265               | 60 x 60 |
| fr265s              | 60 x 60 |
| instinct3amoled45mm | 60 x 60 |
| instinct3amoled50mm | 60 x 60 |
| marq2               | 60 x 60 |
| marq2aviator        | 60 x 60 |
| approachs50         | 56 x 56 |
| vivoactive5         | 56 x 56 |
| fr165               | 54 x 54 |
| fr165m              | 54 x 54 |
| fr170               | 54 x 54 |
| fr170m              | 54 x 54 |
| fr57042mm           | 54 x 54 |
| fr70                | 54 x 54 |
| venu441mm           | 54 x 54 |
| vivoactive6         | 54 x 54 |
| enduro3             | 40 x 40 |
| enduro4             | 40 x 40 |
| fenix7              | 40 x 40 |
| fenix7pro           | 40 x 40 |
| fenix7pronowifi     | 40 x 40 |
| fenix7x             | 40 x 40 |
| fenix7xpro          | 40 x 40 |
| fenix7xpronowifi    | 40 x 40 |
| fenix8solar47mm     | 40 x 40 |
| fenix8solar51mm     | 40 x 40 |
| fenix9prosolar47mm  | 40 x 40 |
| fenix9prosolar51mm  | 40 x 40 |
| fr255               | 40 x 40 |
| fr255m              | 40 x 40 |
| fr955               | 40 x 40 |
| venusq2             | 40 x 40 |
| venusq2m            | 40 x 40 |

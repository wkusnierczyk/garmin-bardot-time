# Development

How to build, test and install BarDot Time, and how the work on it is tracked.

## Contents

- [What you need](#what-you-need)
- [Targets](#targets)
- [Editions in the build](#editions-in-the-build)
- [The development build](#the-development-build)
- [Settings in the code](#settings-in-the-code)
- [Always-on in the code](#always-on-in-the-code)
- [The pictures and the product page](#the-pictures-and-the-product-page)
- [Unit tests](#unit-tests)
- [Sideloading to the watch](#sideloading-to-the-watch)
- [CI](#ci)
- [Releases](#releases)
- [Issues and pull requests](#issues-and-pull-requests)
- [Layout](#layout)

## What you need

- [Git LFS](https://git-lfs.com/), installed before cloning (`brew install git-lfs`, then
  `git lfs install`): every `*.png` and `*.ttf` is an LFS object, except the product page's
  pictures in `docs/img/` (`.gitattributes`). Without it a clone
  has small text files in their place, which `monkeyc` compiles without a word.
- The [Connect IQ SDK](https://developer.garmin.com/connect-iq/sdk/), and from its SDK manager the
  definitions of the devices in `manifest.xml`. The `Makefile` reads the SDK the manager has selected
  from `~/Library/Application Support/Garmin/ConnectIQ/current-sdk.cfg`, so it follows an SDK update
  with no edit. On Linux, or for another SDK, pass `SDK_BIN=/path/to/sdk/bin` (and `CIQ_HOME`, the
  directory holding `Devices/`, for `make sideload`, `make graphics`, `make icons` and `make check-icons`).
- A developer key, which every local build signs with: name yours in each `make` command that builds, with
  `DEV_KEY=/path/to/developer_key`. Without one the build stops.
- `make` and Python 3. For the fonts, always-on's picture, the designs' pictures and the launcher icons (`make fonts`, `make always-on`, `make design-pictures`, `make icons`, and their
  checks in `make check`), Pillow 11.3.0 and
  [`garmin-graphics-generator`](https://github.com/wkusnierczyk/garmin-graphics-generator) 0.8.1, in the
  Python `GRAPHICS_PYTHON` names: by default the one in
  `~/.local/share/venvs/garmin-graphics-generator`, else `python3`. In a virtual environment:
  `pip install -r tools/requirements.txt`, then `pip install --no-deps
  git+https://github.com/wkusnierczyk/garmin-graphics-generator@v0.8.1`. `make check` fails without either. For `make
  sideload`, `libmtp` (`brew install libmtp`) and `perl`.

macOS and Linux are supported; Windows is not.

## Targets

`make help` lists every target with what it does and the variables it takes, and every variable with
its value; it needs no SDK. The ones used most:

| Command | Does |
|:--|:--|
| `make build` | builds the `.prg` of the [development build](#the-development-build) for `DEVICE` (default `epix2pro47mm`); a store edition is named: `make build EDITION=lite` |
| `make run` | builds it, starts the simulator, and loads it there |
| `make test` | runs the unit tests in the simulator, the development build's unless `EDITION` names another's |
| `make check` | the consistency checks, which need no SDK: the manifests, the fonts, the [designs' pictures](devices.md#the-pictures-of-the-designs), [always-on](#always-on-in-the-code) and the launcher icons (with Pillow and `garmin-graphics-generator`), what those checks refuse, the fonts' [spacing](fonts.md#spacing), the icons' drawing, the [pictures](#the-pictures-and-the-product-page) and the store's description, the [settings](#settings-in-the-code), nothing of the development build in what a store build compiles, the sideload's device log step, the release check's refusals, CI's device set, no tracked build output, the help |
| `make fonts` | draws the digits' fonts again from `design/geometry.json` ([The digits' fonts](fonts.md)) |
| `make design-pictures` | draws the 9 of each design again, for the list on the watch ([The pictures of the designs](devices.md#the-pictures-of-the-designs)) |
| `make always-on` | draws again the pictures always-on lays over the digits ([Always-on in the code](#always-on-in-the-code)) |
| `make icons` | draws both editions' launcher icons again, and maps each product to its size ([Launcher icons](devices.md#launcher-icons)) |
| `make graphics` | draws again the pictures of the store, the README and the product page ([below](#the-pictures-and-the-product-page)) |
| `make check-lite`, `make check-premium` | check that the files of the other builds leave that edition's unchanged (below) |
| `make check-store` | builds all three and checks that the store builds hold no text of the development build's (below) |
| `make check-release VERSION=x.y.z` | checks that `vx.y.z` can be tagged ([Releases](#releases)) |
| `make sideload` | builds for the watch connected over USB and installs it there: the development build, unless `EDITION` names another |
| `make export EDITION=lite` | the signed store bundle, `export/BarDotTime-<version>.iq`; it must name its edition |
| `make clean` | removes every build output |

`EDITION` picks what is built, and is taken from the command line only: `lite`, `premium`, or `dev`, the
development build, which is the default, so that a slip never builds a store edition. `make export` refuses `dev`.

## Editions in the build

One source tree builds both editions, and the development build. `monkey.jungle` holds what they share and names no manifest, so
it never builds on its own; each one's jungle comes last and names its manifest:

```bash
monkeyc -f "monkey.jungle;lite.jungle"    ...    # Lite: manifest.xml
monkeyc -f "monkey.jungle;premium.jungle" ...    # Premium: manifest-premium.xml
monkeyc -f "monkey.jungle;dev.jungle"     ...    # the development build: manifest-dev.xml
```

Premium adds `premium/source` to the source path and `premium/resources-base` to the resource path,
whose `AppName` gives it its own name on the watch, and for each screen `premium/resources-<screen>`, with the
fonts of its own designs and of its largest digits ([The digits' fonts](fonts.md#premiums-largest-digits)). Each product
gets Premium's [launcher icon](devices.md#launcher-icons) in place of Lite's. A declaration annotated `(:premium)` is compiled
into Premium alone, and one annotated `(:lite)` into Lite alone.

- The manifests differ only in the application id and the version, and the development build's in its
  entry point. `make check-manifests` holds them together, and holds each to its own id, pinned in `tools/check-manifests.py`: the store keys
  on that id, so never edit or swap one. Add a product to `manifest.xml` first, then copy it to the others
  ([Adding a product](devices.md#adding-a-product)).
- `make check-lite` builds Lite as a release build from this tree and from a copy with every file deleted
  that is only Premium's (`premium/`, `premium.jungle`, `manifest-premium.xml`) or only the development build's
  (`dev/`, `dev.jungle`, `manifest-dev.xml`), and requires the two to be identical, byte for byte (`DEVICES`
  names the products). `make check-premium` does the same for Premium, without the development build's files.
- The edition tests (`source/tests/EditionTest.mc`, `premium/source/tests/EditionTest.mc`) fail when
  either jungle's exclusion is dropped, or when `premium/source` reaches Lite. What each edition draws from the
  same stored settings is written out in numbers in `source/tests/EditionDrawingTest.mc`, for a 416 px AMOLED
  screen and a 280 px MIP one; and what a 12-hour watch shows, in `MarksTest` and Premium's `MoreMarksTest`.

## The development build

**BarDot Dev** is for trying the face on a watch: both editions in one app, with a switch between them, and
figures of what the face costs. It has an application id and a name of its own, so it sits on a watch beside
either store edition. It is never released, and `make export` refuses it.

**The switch** is the first row of its menu on the watch, *Edition*: Lite, as installed, or Premium. As Lite the
face shows and does what Lite does: Premium's rows are locked, and what was stored for them is ignored but kept.
As Premium it has every setting. A change shows at once. *About* shows the edition in use, over the version and
the build.

The build carries Premium's code, which draws as Lite does when Premium's settings read as their defaults. Only the
answer to *which edition* is its own: `dev/source/Edition.mc`, in place of `source/Edition.mc`, which `dev.jungle`
leaves out by its annotation, `(:store)`. The code in `dev/source/` extends `App`, `Face` and `SettingsMenu`, and changes
none of them. So for the switch to reach a feature that differs between the editions, the feature must ask
`Edition.isPremium()` while the face runs, or go by a setting that is locked in Lite.

A change made on the watch is kept at once: the watch saves a face's settings when it stops the face, and would lose
them if the face ended in another way, so this build keeps a copy in the app's storage and puts it back at a start.

**A measurement** is of one set-up: the edition, the settings and the build. Its figures are on the pages at *Figures* in
the menu (up, down or select turns them), which are a whole record by themselves, and in the device log. It goes on over
restarts of the watch and of the face. Another measurement starts, and this one's figures go to the log:

- with *Measure again*;
- when the edition or a setting is changed and stays so for a minute. In that minute nothing is counted, and
  with the old set-up back within it the measurement goes on;
- at the face's first start in another build. So photograph the pages before installing one.

| Page | Shows |
|:--|:--|
| 1 | the build, the edition and the settings; since when, for how long, how often the face started; and whether another set-up or build began it |
| 2 | awake, and in always-on: how many updates; the median, the 95th percentile and the longest of their times, in ms; and apart from them the first update after each start of the face, how many and the longest |
| 3 | the updates an hour, by the wall clock, the time with the face not shown included; and the time the measuring itself takes at an update |
| 4 | the memory in use, free, and the most in use at any reading; the battery at the start, at its lowest before it was first charged, with the time of day, and now |
| 5, 6 | the battery by the hour, the last 36: the hour of the day and the reading |

- **A time** is of the face's `onUpdate`, from its start to its end, with one step of this build's in it, a call that
  notes which scene is drawn (13 instructions). What the watch does afterwards to show the picture is not in it. The clock counts whole
  milliseconds. The times are counted in groups: one for each millisecond up to 55, then of 8 ms up to 119, of 32 up to 247, and
  one for all above. A median or percentile is the longest time of its group, so it is exact up to 55 ms, and never too low.
- **The first update** after a start is apart because in always-on it also loads the pattern's picture.
- **Measuring an update** is the time from the end of the face's update to the end of the counting, with the reading,
  the save and the line of the log when they are due. The few steps around it are not in it, nor is the work when the face
  starts and stops, which is in no figure.
- **The memory** is read once a minute, and when a setting changes or the menu or a page opens. A peak inside one
  update, as when the fonts' table is read, is not seen. It is this build's, which holds both editions' code and its own: a
  store build uses less ([The weakest watches](devices.md#the-weakest-watches)).
- **The battery** counts as charged when the watch is on the charger, or once it is 3 % above its lowest. From then on
  the drop from the start to the lowest is the one to go by.
- The face goes on updating under the menu and the pages, so a look at them adds awake updates.
- In an hour without an update, as in sleep mode, there is no reading of the battery and no line in the log.

**What the measuring costs.** At each update it reads the clock three times and adds to a few numbers: about 110 instructions, where
an update of the face took about 550 awake and 830 in always-on before the bars of am and pm (now [more](devices.md#the-weakest-watches)), and nothing is allocated. Once a minute it reads the
memory, the battery and the time (about 150); once an hour it writes a line (10,000 to 15,000, for the medians, of the
240,000 the watch allows a call) and a reading of the battery (about 600 at most). The figures are stored as three values of some 350 bytes, at
every stop of the face, with each line of the log, and when the last time is half an hour ago: some 150 writes in a day without a stop, and
some 400 in one with a hundred. All of that comes after the update's time is taken, so it is in none of the face's times, but
it is in the battery's. Counted in the simulator, by filling one update with each until the watch's limit stopped it;
what it takes in time on a watch is the figure under *Measuring an update*.

**The device log**, `GARMIN/Apps/LOGS/BarDotTimeDev.TXT`, gets one line in every hour by the watch's clock, however often the
face starts; one when the face stops, if the last is half an hour old; one at the end of a measurement, with `end` after it;
and `new` at the start of one. The watch starts a new file at about 5 KB and keeps the one before as `BarDotTimeDev.BAK`. A day
with a hundred starts fits in the two. A line, and what it says:

```
BTD 12-24 13:05 14101000 1a2b3c4 m300 n12 aw 1234/12/19/31+12/45 ao 4321/9/10/14+9/112 of 3 own 0.4/74 kb 28/95/35 b 97.0>71.0@11:40>95.5c
```

| Part | Is |
|:--|:--|
| `14101000` | the edition, 0 for Lite or 1 for Premium, then each setting's value in the menu's order, counted from 0, as a hexadecimal digit: `f` is the 16th design |
| `1a2b3c4` | the build, with `d` after it for uncommitted work |
| `m`, `n` | the minutes since the start, and the starts of the face |
| `aw`, `ao` | awake and in always-on: how many updates, the median, the 95th percentile and the longest, in ms; after the `+`, the first updates after a start, how many and the longest |
| `of` | the updates with the display off |
| `own` | the measuring of an update: the mean and the longest, in ms |
| `kb` | the memory in use, free, and the most in use, in KB of 1,024 bytes |
| `b` | the battery at the start, its lowest and when; and after a charge, now, with `c` |

The watch names the log, and the app's stored data, after the file an app was first installed from, and keeps to it: another app's
development build, installed again under a new file name, went on in the log of the old name, and the new one stayed empty. So
`BarDotTimeDev.prg` must keep its name for as long as its application id. If the log is empty all the same, the pages have
everything but the hourly lines.

**What keeps it out of the store builds.** `make check-dev`, part of `make check`, reads what a store build compiles:
no name, text, property or annotation of the development build's may be there. `make check-store` builds all three for
`DEVICES` and looks for the texts of `dev/` in the store builds, the name *BarDot Dev* among them. `make check-lite`
and `make check-premium` prove the rest, byte for byte. `make test-check-dev` makes one mistake at a time in a copy
and expects each to be refused.

It has every product of the store editions, but is meant for two: the epix Pro (Gen 2) 47 mm (`epix2pro47mm`, AMOLED)
and the fēnix 7X (`fenix7x`, MIP), where its suite runs. Its heap's peak, in the
simulator, is 53.2 of 123.8 KB (43 %) on the first and 52.0 KB (42 %) on the second: with Premium's heaviest settings and the
list of the designs open over the menu ([Memory](devices.md#the-weakest-watches)), measured before the bars of am and pm. On the rectangular Venu Sq 2 one test of the suite fails: a line of the
figures is wider than the screen.

## Settings in the code

What the settings do is in [Settings](settings.md). `source/utils/Options.mc` is the list, the same in both
editions: the settings in order, their names, their values' names, and their defaults, Premium's own after the
first `Options.LITE`. The watch's menu (`source/SettingsMenu.mc`) is made from it, with *About* last. Select steps a
setting (`Options.step`), but on the design it opens a list (`source/DesignList.mc`), whose rows store the design chosen
(`Options.choose`). An open list follows a change on the phone, as the menu does. Presses in quick succession still
reach the view that is going, or the one just covered: so the menu opens one page at a time (`SettingsMenu.covered`), and the
menu, the list and *About* go back once. The development build's own pages are not held to one at a time.

**In Lite, Premium's settings are locked** (`Options.locked`): the menu marks each one's value (`LockedValue`,
*By row · Premium*), select on it does nothing (`Options.step` writes nothing), and it reads as its default whatever is
stored. Of these settings Lite carries their rows' texts, each setting's name and the one value Lite uses, and nothing more: no
property, no entry on the phone, no other value's name, and none of the code or fonts behind them, which are
in `premium/`. Of Premium's own designs Lite has the names and the pictures, for its list on the watch, which marks them
(`RowLocked`, *Premium*), and nothing more: no font, no number and no entry on the phone. `Designs.labels` names all of
them, and `Options.designs` those that the edition has. Of Premium's own themes Lite has nothing, neither names nor colours,
since the menu steps through the themes and has no list of them. Which edition it is, the menu and the list ask while the face runs, from `Edition.isPremium()`
(`source/Edition.mc`), rather than being compiled for one.

A setting is stored as a number, its value's
place in its list, and anything else that is found there, or nothing, reads as the default. Premium's own designs
have the numbers after Lite's five (`premium/source/MoreDesigns.mc`), so the same number is the same design in both
editions, and in Lite the number of one of Premium's reads as the default. So have its own themes, 5 to 8
(`premium/source/MoreThemes.mc`), whose colours are the last rows of Premium's `Themes.COLOURS`. `Settings` is
what a scene draws by: the fonts, the layout, the four digits' colours, the background and the place of the am and pm bars, read when
the face starts and when a setting changes. The colours come from the theme alone, never from the design. The
face loads another font only when `Settings.font` changes, and lets the old one go first: in Lite that is the
design, since both layouts draw the same digits.

**12 or 24 hours** is the watch's setting and may change while the face runs, so `Face` asks at each update
(`Face.is24Hour`) and it is not in `Settings`. `TimeText.digits` gives four digits on a 24-hour watch. On a 12-hour one it gives a
fifth number, 0 for am and 1 for pm, and `NONE` for the tens of an hour from 1 to 9; five numbers are what makes `Face` draw
the [two small bars](fonts.md#the-bars-of-am-and-pm), and take `Settings.font12` in place of `Settings.font`. The two fonts
differ for Premium's largest digits alone.

Where a digit goes and which font it is in are decided in one place, for any scene: `Marks.place(settings.layout, settings.marks, ...)`
with `Fonts.metrics(settings.font)`, drawn in `Fonts.load(settings.font)`. It places the digits by `Layout.place`, and the
bars of a 12-hour watch after them. Premium's own settings act through the same
fields and nowhere else (`StackedOptions.settings`, `Settings.read`): *Columns* is one more layout (`premium/source/Columns.mc`),
*Largest* a font with a number after the 16 designs' (`premium/source/Largest.mc`), *By column* another order of
the colours, and *AM/PM bars* the place in `Settings.marks` (`premium/source/MoreMarks.mc`).

The phone's screen (`resources/settings/settings.xml`), the properties with their defaults
(`resources/properties/properties.xml`) and the names (`resources/strings/strings.xml`) repeat the list, since
the phone reads only those. Premium's own are in three files of the same names in `premium/resources-base/`; its
build reads both, Lite's first, so its phone screen has them in that order. The design and the theme are there too, with all of
Premium's: a setting declared again for the same property takes the place of Lite's, and is still where that was. One left out of any of them fails
without a word, so `make check-settings` (`tools/check-settings.py`, part of `make check`) holds each edition's to
its part of the list: the same settings, names, values and defaults, in one order, and the values in the order
of the code's enums. A setting of Premium's that Lite could change is refused: one that is not locked, or a
property or a phone entry of Lite's for it; and so is any text of theirs in Lite but its locked rows', and a row that
differs from Premium's first value. So is a design of Premium's that Lite could choose, or that anything of Lite's but its list
names, a theme of Premium's among Lite's colours or named anywhere in Lite, and a list whose pictures are not in the designs' order. The check also holds each theme to
colours that every screen can show: every channel `00`, `55`, `AA` or `FF`, the levels of a 64-colour MIP
screen; each digit colour at a contrast of at least 4.5 to 1 with the background; and the two digit colours
at least 2 to 1 apart, but for the three of Premium's own that are named in `CLOSER`, with how far apart they are: Sun, 1.9,
Ember, 1.7, and Lavender, 1.8. The grey of the am or pm bar that does not hold (`Themes.unlit`) must be such a colour too, at 2 to 1 at least with
the background but less than a digit, and at 1.8 to 1 at least with the bar that holds. The same goes for the colours in always-on, on black (`Themes.onBlack`). `make test-check-settings` makes one mistake at a time in a copy and expects each to be
refused.

- **A default:** `Options.DEFAULTS`, and the same number in `properties.xml`. For a setting of Premium's it is the
  first value, 0, the one Lite uses.
- **A design's name, as the wearer sees it:** its string in `resources/strings/strings.xml`, one of Premium's own too, which the phone, the watch's menu and the tests read, and the tables in the README and in `docs/settings.md`. The code, the fonts and
  the [saved design](../design/README.md#saved-designs) go by the same name.
- **A theme:** its name and its row of colours, Lite's and Premium's, in `source/utils/Themes.mc`, with its colours on black in `onBlack`
  if its background is not black, its string, its label in
  Lite's `Options.labels` and in `MoreThemes.labels`, and its `listEntry` on both editions' phone screens. One of Premium's own has its
  name in `MoreThemes`, its row in Premium's colours alone, and its string in `premium/resources-base/`. A value's place is what is stored, so add new ones at the
  end once the face is released.
- **A setting of both editions:** its key in `Options.KEYS`, before Premium's, and `Options.LITE` one more; its
  default, name and labels there; its property, its phone entry and its strings; its field in `Settings`; and its
  line in `SETTINGS` in `tools/check-settings.py`.
- **A setting of Premium's:** its key at the end of `Options.KEYS`, its default and name there, and its first label in
  Lite's `Options.premiumLabels`; these two strings in `resources/strings/`. The rest is Premium's: its enum and labels in
  `premium/source/StackedOptions.mc` (but the enum of the AM/PM bars, whose first value Lite draws by, is in `Marks`), its property, its phone entry and its other strings in
  `premium/resources-base/`; and its line in `PREMIUM_SETTINGS`.

The About page's version and commit are written by `make` before every build, test build and export, into
`lite/resources-stamp`, `premium/resources-stamp` or `dev/resources-stamp` (`STAMP` in the `Makefile`; not tracked), since an app can
read neither for itself: the version is the edition's manifest's, and the commit has `-dirty` after it when
the tree differs from it. A build therefore needs a checkout of this repository, or `APP_COMMIT=<seven hex digits>`:
a source archive unpacked inside another repository is refused rather than stamped with that one's commit. A build
made without `make` shows the last stamp written, or `Unknown`. `AboutTest` fails on a build with no stamp,
and CI checks that `make export` writes this commit's.

## Always-on in the code

What always-on shows is in [Settings](settings.md#always-on). `Scene.choose` picks the scene at each update,
from the display mode and the sleep callbacks. In always-on `Face.drawAlwaysOn` draws the awake face's digits,
by the same `drawDigits`, on black, and `Mesh` lays a picture over them (`resources-always-on/`, drawn by
`make always-on`): 144 pixels a side, black, and clear where its own x + y is even. It is placed so that a
pixel of the screen stays lit where x + y + the minute is even. An update costs the awake one and one to four
more drawing calls, up to nine with Premium's largest digits, and allocates nothing more once the picture is loaded.

**The rules.** An AMOLED watch turns its screen off when more than 10 % of the pixels are lit in always-on, or
one is lit for more than 3 minutes. Since the Venu 2, so on every AMOLED watch here, the first rule is 10 % of
the light of a white screen instead, which is easier to meet: a lit pixel counts as one at most. Garmin's
documents disagree on whether these watches still turn off for one pixel lit too long. The face keeps to the
older, stricter rules.

**The count.** `make check-always-on`, part of `make check`, puts together every minute of a day from the
committed fonts and pictures, by the watch's own rules (`tools/always-on.py`), on each AMOLED screen, in every
design and both layouts. A digit's grey edges count as lit, and a round screen's share is of its glass, not of
the square around it. At most, in per cent of the pixels, the same in both layouts but for a hundredth or so; the first five designs are both
editions', the others Premium's alone:

| Design | 360 | 390 | 416 | 454 | 466 | 320 × 360 | 448 × 486 |
|:--|--:|--:|--:|--:|--:|--:|--:|
| Abacus | 4.6 | 4.6 | 4.6 | 4.7 | 4.8 | 3.3 | 3.5 |
| Notation | 5.4 | 5.5 | 5.3 | 5.4 | 5.2 | 3.8 | 3.9 |
| Bricks | 5.6 | 5.6 | 5.8 | 5.7 | 5.8 | 4.0 | 4.0 |
| Cushion | 3.2 | 3.2 | 3.4 | 3.2 | 3.3 | 2.3 | 2.3 |
| Hourglass | 3.7 | 3.7 | 3.9 | 3.8 | 3.8 | 2.6 | 2.8 |
| Bristle | 4.3 | 4.2 | 4.2 | 4.1 | 4.2 | 3.0 | 3.0 |
| Brush | 4.4 | 4.2 | 4.2 | 4.2 | 4.2 | 3.1 | 3.1 |
| Hook | 5.1 | 5.0 | 4.8 | 5.0 | 4.9 | 3.5 | 3.6 |
| Nib | 4.2 | 4.3 | 4.1 | 4.0 | 4.1 | 3.0 | 2.9 |
| Pebble | 4.6 | 4.5 | 4.5 | 4.5 | 4.5 | 3.2 | 3.2 |
| Pennant | 4.1 | 4.0 | 4.1 | 4.0 | 4.0 | 2.8 | 2.8 |
| Quill | 3.8 | 3.9 | 3.9 | 3.8 | 3.8 | 2.8 | 2.7 |
| Spanner | 2.3 | 2.3 | 2.4 | 2.2 | 2.3 | 1.7 | 1.6 |
| Sway | 4.1 | 4.2 | 4.1 | 4.2 | 4.0 | 3.1 | 2.9 |
| Tempo | 5.3 | 5.2 | 5.2 | 5.1 | 5.2 | 3.7 | 3.8 |
| Twig | 5.4 | 5.4 | 5.4 | 5.3 | 5.2 | 3.8 | 3.9 |

Premium's columns, at the size of one line, light the same to a hundredth. Its largest digits, by their own
pictures ([below](#premiums-largest-digits-in-always-on)), in the alignment that lights more:

| Design | 360 | 390 | 416 | 454 | 466 | 320 × 360 | 448 × 486 |
|:--|--:|--:|--:|--:|--:|--:|--:|
| Abacus | 6.8 | 7.0 | 6.8 | 6.7 | 6.8 | 8.0 | 7.6 |
| Notation | 6.3 | 6.5 | 6.2 | 6.3 | 6.3 | 6.5 | 6.3 |
| Bricks | 9.4 | 9.5 | 9.7 | 9.5 | 9.4 | 8.6 | 8.5 |
| Cushion | 5.8 | 5.6 | 5.5 | 5.4 | 5.7 | 6.8 | 6.8 |
| Hourglass | 6.1 | 5.9 | 5.6 | 6.0 | 5.7 | 7.3 | 6.8 |
| Bristle | 6.2 | 6.2 | 6.0 | 6.0 | 6.0 | 6.0 | 6.1 |
| Brush | 6.6 | 6.5 | 6.5 | 6.6 | 6.5 | 7.6 | 7.7 |
| Hook | 6.7 | 6.6 | 6.5 | 6.7 | 6.6 | 6.8 | 6.5 |
| Nib | 5.5 | 5.4 | 5.4 | 5.3 | 5.3 | 6.2 | 6.3 |
| Pebble | 5.8 | 5.8 | 5.8 | 5.7 | 5.7 | 6.9 | 7.0 |
| Pennant | 5.4 | 5.3 | 5.2 | 5.3 | 5.2 | 5.8 | 6.0 |
| Quill | 5.4 | 5.3 | 5.4 | 5.3 | 5.2 | 5.8 | 6.1 |
| Spanner | 4.3 | 4.1 | 3.9 | 4.1 | 4.0 | 4.8 | 4.9 |
| Sway | 6.1 | 6.0 | 6.1 | 6.0 | 6.2 | 6.9 | 7.3 |
| Tempo | 5.9 | 5.9 | 5.9 | 5.8 | 5.9 | 7.0 | 6.6 |
| Twig | 4.8 | 4.8 | 4.8 | 4.7 | 4.8 | 5.2 | 4.9 |

**A 12-hour watch** lights less, though the grey bar counts as much as the white one: its hours have a 1 or nothing for tens, and
its largest digits are smaller. The most is Lite's 5.4 % of the pixels, and in Premium's largest digits 7.9 %, both in Bricks,
against 5.9 % and 9.7 % on a 24-hour watch. All 720 times are counted, with the bars in each of their places.

No pixel is lit two minutes in a row: not in the day, on a 24- or a 12-hour clock, nor over midnight, nor if
the digits stayed the same while the minutes went on. The pattern goes by the clock's minute, so after a clock
change by a number of minutes that brings the same pattern round again, two real minutes in a row can have the same
one, and a pixel stays lit for 2 minutes at most, under the limit of 3. `make check` fails if a pixel is lit two minutes in a row, or if a
share passes 10 %, and `make test-always-on` makes the pattern wrong in one way at a time and expects each to
be refused. `tools/always-on.py --report` prints every font's count.

**Which watches.** Every AMOLED product, and no MIP one, has `System.getDisplayMode` and burn-in protection,
those on Connect IQ 5.0.0 included. `monkey.jungle` gives the picture to the AMOLED screen families, and
leaves the code annotated `(:amoled)` out of the MIP ones; a new family in neither list fails to build. The
scene follows the display mode, not `requiresBurnInProtection`, so were a watch to say it needs no protection,
it would still get the safe scene.

**The simulator's burn-in view** runs a day in about a minute: *Settings*, *Display Mode*, *Always-On*; then
*File*, *View Screen Heat Map*, *Start*. Its *Time Display* setting picks the 12- or 24-hour clock. On the
epix Pro (Gen 2) 47 mm it found no burn-in in Bricks, the design that lights the most, in either
layout: at most 3.3 % of a white screen's light in the Orange theme, and 3.5 % in Paper, the brightest of Lite's. Of
Premium's own, Leaf takes at most 3.1 %, Lavender 2.7 %, and 4.3 % in Bricks' largest digits, and Sun, the brightest of all,
3.7 and 6.0 %. It
checks the light alone on such a watch: with the pattern made to stand still, so that the same pixels stay
lit, it found nothing either, and reported a burn-in only once the screen was all but white. So how long a
pixel stays lit rests on the count above.

### Premium's largest digits in always-on

Larger digits need a longer period, which `Mesh.period` alone chooses. With 1 pixel lit in 2, the largest digits
of Abacus and Bricks would light up to 10.5 and 14.6 % of a round screen, over the limit of 10, so for
*Largest* 1 pixel in 3 is lit, and the pattern takes three minutes to come round. On a rectangular screen the digits
fill more of it, and there Bricks, the design with the most ink, would still light 11 %: so on those screens it has 1 in 4. No pixel is lit two
minutes in a row at any of them.

`premium/source/LargestMesh.mc` has the two periods and their pictures, `Mesh3` and `Mesh4`. They are in
`premium/resources-always-on/`, which `premium.jungle` gives the AMOLED screens, and
`premium/resources-always-on-rectangle/`, which it gives the rectangular ones; Lite's build has neither, nor does
a MIP product's. The count covers all of it: the columns, both alignments of the largest digits, and the picture
each screen has. It fails if a period or a picture is wrong, if a screen has the pictures it should not have or lacks
those it should, or if a picture of the mesh is declared anywhere else. A longer period for other digits is a line in
`PICTURES` in `tools/always-on.py`, a branch in `LargestMesh`, and a line in the jungle.

## The pictures and the product page

`make graphics` draws every picture of the two editions' store listings (`store/lite/graphics/` and
`store/premium/graphics/`), of the README and of the product page (`docs/img/`), with `tools/make-graphics.py`. The
watch's screen in them is not a mock-up and not a
capture: `tools/watch_screen.py` puts the committed fonts' glyphs where the face puts them, in the themes' colours, and
in always-on through its picture; in Premium's own designs and settings of the stacked time too, from Premium's fonts.
After a change of the fonts, the spacing or the colours, run it again, and look at
the pictures. `make check-graphics`, part of `make check`, fails until then.

- **What it needs:** Pillow; the SDK's device definitions of `epix2pro47mm`, for the watch around the screens, and
  `venux1`; and `uvx` for [Premium's hero](#premiums-hero).
- **The check** needs neither the SDK nor the definitions. It holds each picture to two digests recorded when it was drawn,
  in `tools/graphics-pictures.json`: of the pixels in the file, and of what it was made from, which it puts together
  again. Without the definitions, a picture with a watch in it is not drawn again as well. It also holds the store's pictures to
  the store's sizes and weight, and what the page says by hand to the face: the settings it offers and their
  defaults, the number of watches, the captions, Premium's designs and themes, that each edition is either *Coming soon* or linked to
  the store, and that every picture shown is one of these.
- **The proof.** `make prove-graphics` runs the face in the simulator, in CI's container image, with its clock stopped
  and its settings set, and compares 41 screens with the drawn ones: in Lite every design, layout and theme and always-on,
  in Premium each of its own designs, themes and settings, and 12 of them on a 12-hour watch, on a round and on a rectangular screen. Whether the watch
  has 12 hours or 24 is written into each build, as the time is. Every pixel that the watch's
  case leaves clear must be the same, within the 16-bit colours of the simulator's screen (5 levels of 255). It
  then records digests of the code that draws, the watch's and the tool's, in
  `tools/graphics-proof.json`. `make check-graphics` fails once that code is not what was recorded, and names
  what changed: comments and white space do not count, nor do the glyphs, the metrics, the colours and the
  defaults, which the tool reads itself. `MIRRORED` in `tools/watch_screen.py` lists the watch's files. If the watch
  draws otherwise now, change `tools/watch_screen.py` with it, and the page's `place()`, then run `make prove-graphics` and
  `make graphics`. The comparison needs Docker and access to that image, which is private.
- **Another hero or cover for Lite.** `make graphics` draws the ones named in `HERO_IN_PLACE` and `COVER_IN_PLACE` in
  `tools/make-graphics.py`; `tools/make-graphics.py --proposals FILE` draws them all on one sheet. Premium's cover is its
  launcher icon.

### Premium's hero

Five watches side by side, made by
[`garmin-hero-generator`](https://github.com/wkusnierczyk/garmin-hero-generator), which has the pictures of the watches.
`tools/make-graphics.py` gives it their screens. `HERO_LAYOUT` is its layout, and `HERO_SCREENS` what is on the watches
from left to right: four screens drawn from Premium's fonts as all the others are, and one capture. The small one, for the
README, is made from the large one, as Lite's is.

- **What it needs:** `make graphics` runs the generator with [uv](https://docs.astral.sh/uv/)'s `uvx`, which gets it from
  PyPI the first time, and stops at once if there is no `uvx`. The generator and the two packages its pixels depend on are
  pinned in `GENERATOR`: the same screens give the same picture. Look at the hero after changing one.
- **The check** does not make it again, so it needs neither `uvx` nor the network. `tools/graphics-pictures.json` has what
  the hero was made from, the digest of each screen, the layout and the pinned versions, and the digest of its pixels.
  `make check-graphics` fails when one of them is another now, and names it.
- **The capture**, `store/premium/captures/design-list.png`, is the list of the designs that select on *Design* opens on
  the watch, at Brush, Hook and Nib. It is the one screen that is not drawn here. To take it again:

  1. `make run EDITION=premium DEVICE=epix2pro47mm`, with the simulator's window at its full size;
  2. *Settings*, *Trigger App Settings*; select *Design*, and go to Hook in the list;
  3. save a picture of the window, and cut out the screen, 416 x 416 pixels without scaling;
  4. make all that is outside the round glass black, save it over the old one, and run `make graphics`.

  The check refuses one of another size, or that is not black outside the glass. **It cannot tell that the capture is out
  of date.** That is so when the list looks otherwise on the watch: other designs around Hook or another order, another name
  or picture for one of the three, or another look of the watch's menu. `make test-listing` fails for the first alone.

### The store's texts

The store's descriptions are [`store/lite/description.txt`](../store/lite/description.txt) and
[`store/premium/description.txt`](../store/premium/description.txt), which `make check-description` holds to the store's
length, to the names of the edition's designs and settings, and to how many designs Premium has; the listings' other fields
are in [`store/lite/listing.md`](../store/lite/listing.md) and [`store/premium/listing.md`](../store/premium/listing.md).
Premium's price is left open there, until it is chosen at the upload.

### The product page

It is [`index.html`](index.html), with `digits.js` and `img/`, for GitHub Pages, served from
`main`'s `/docs`. `_config.yml` keeps the Markdown pages here out of the site: they are read on GitHub. It asks for
nothing from anywhere else. Its clock is drawn from `digits.js`, which `make graphics` writes: the outlines the
416 px fonts are drawn from, their metrics and the themes; the placing is `Layout.mc`'s and, with 12 hours,
`Marks.mc`'s, repeated in the page, which `make test-listing` compares with the tool's at every time of day, where there is Node.js.
It starts with 12 or 24 hours, as the visitor's own clocks have, and the button in the banner's corner shows the other.
`make graphics` also writes the drawings of the ten digits into the page itself, so that they are there without JavaScript. To look at it:

```sh
python3 -m http.server 8000 --bind 127.0.0.1 --directory docs    # then open http://127.0.0.1:8000/
```

Pages is enabled once, by hand, after the page has reached `main` and **before the store reviews the listings**, whose
descriptions link to the page:

```sh
gh api -X POST repos/wkusnierczyk/garmin-bardot-time/pages -f 'source[branch]=main' -f 'source[path]=/docs'
```

Then open the page as a reader would, and check that its link preview shows.

Until the store has the editions, the page says *Coming soon* in three places: once in the header, and under *Editions* once
for each. They are two listings, each public once its own review has passed, so replace an edition's label by the link to its
listing when that link opens, and the header's by the links to those that are there. The README says that the face is not in
the store yet in one paragraph, for both; and what Premium costs is entered in its `listing.md`.

## Unit tests

`make test` builds the suite for `DEVICE` and `EDITION`, starts the simulator if it is not running,
and runs it there; it fails unless the suite reports `PASSED`. Locally, test on the default device,
and on another product with `make test DEVICE=fenix7x`. CI builds all three, and runs both editions' suites on
one product per screen ([CI](#ci)).

The arithmetic lives in pure modules under `source/utils/`, with its tests in `source/tests/`.
`PropertyUtilsTest` tests that `resources/properties/properties.xml` declares at least one property:
without one, `Properties.getValue` fails in a way no `catch` sees. `settingsSchema`, a marker the settings
do not use, keeps it so whatever becomes of them.

## Sideloading to the watch

`make sideload` waits for a watch on USB (`WAIT`, 300 s by default), reads which product it is off the
watch, builds for it, and installs the `.prg` over MTP, retrying while the watch is slow to answer
(`TRIES`, `BACKOFF`). Then it:

- keeps a copy of the `.prg` as sent, with its `.prg.debug.xml`, in `.dev/sideloads/`, named by the
  commit and the product: the `.debug.xml` turns the addresses in a crash log back into source lines;
- for the development build, creates the empty device log `GARMIN/Apps/LOGS/BarDotTimeDev.TXT` when it is not on
  the watch. A sideloaded app's `System.println` lines reach it only if it exists, and nothing on the watch
  creates it. One that is there is left as it is. The store editions write no line, so they get no log.

`make sideload` installs the [development build](#the-development-build), and `make sideload EDITION=lite` a store
edition, which the watch takes for the one from the store. To read the log back, connect the watch, which stops the
face, and copy the file: `mtp-files` lists the watch's files with their ids, and
`mtp-getfile <id> BarDotTimeDev.TXT` copies one.

`DEVICE=<product>` builds for that product when the watch answers but cannot be identified. `make
test-sideload`, part of `make check`, tests the device log step against a made-up watch.

## CI

Every push to `main` or a release branch (`dev-*`) and every pull request runs
[`.github/workflows/build.yml`](../.github/workflows/build.yml):

- on a bare runner, `make check` and `make help`. `make check` includes `make check-tracked`, which fails
  if a package or a build output is tracked (`*.whl`, `*.pyc`, `*.prg`, `*.iq`), staged or committed,
  and `make check-fonts`, `make check-design-pictures`, `make check-always-on`, `make check-icons` and `make check-graphics`, which redraw the
  fonts, the designs' pictures, always-on's picture, the launcher icons and the store's and the page's pictures and compare them pixel by pixel: the job installs the Pillow `tools/requirements.txt` pins, and
  `garmin-graphics-generator`, into a virtual environment of its own and passes it to `make check` as
  `GRAPHICS_PYTHON`;
- in a container with the SDK and the device definitions, as parallel jobs:
  - `make build` of each edition and of the development build for one product per screen family (`tools/ci-devices.py`, which reads
    the products from `manifest.xml`, parsed as XML, and their families from the device definitions, so
    the set grows with the manifest; `make test-ci-devices` tests it),
    then `make check-lite` and `make check-premium` on the same products, each on its edition's job, and on the
    development build's, `make check-store` for its two watches, and that `make export` refuses it;
  - `make export` of each edition, which builds every product in its manifest, and fails on a launcher icon
    that is not the size its product asks for: `monkeyc` only warns and scales it, and `make check-icons`
    has no device definitions to compare with on the bare runner;
  - `make test` of each edition on those same products, one per screen family, in three jobs per edition,
    each taking every third family, and of the development build on `epix2pro47mm` and `fenix7x`, in one.

A pull request whose changes all lie under `design/` or `docs/`, or are `*.md` files at the top, runs
only the bare runner's checks: its code is the base's, which the push that moved the base built and
tested. The container image, `ghcr.io/wkusnierczyk/connectiq-tester`, is not public, since it holds
Garmin's device definitions, and it is pinned by digest. This repository needs read access to that
package, and a pull request from a fork, which has none, runs only the bare runner's checks. The image
must define every product in the manifest. CI signs with a throwaway key, never the developer key.

## Releases

A `v*` tag is a release of the repository: one tag, one draft GitHub release, one `CHANGELOG.md`
section. Each edition's version is the one in its manifest, and every tag gives each released edition
a new version: its manifest must be at the tag's version, so a change to the tooling alone waits for
the next release or is not tagged. Both editions are released, under the one tag: Lite as
`BarDotTime-<version>.iq` from `manifest.xml`, and Premium as `BarDotTimePremium-<version>.iq` from
`manifest-premium.xml`. So a change to one edition alone gives the other a new version too.
[`tools/release-notes.py`](../tools/release-notes.py) lists them (`MANIFESTS`, `APPS`, `NAMES`). The development build is
never released.

Every release goes through a release branch `dev-<version>`. Its last PR, `[DOCS] Release as X.Y.Z`,
sets the version of both editions, and the development build's, which is the later of the two
(`make check-manifests`), and adds the `CHANGELOG.md` section, one for both, headed
`## X.Y.Z -- YYYY-MM-DD` (two hyphens, and the date the tag is pushed), and each edition's *What's New* for the store,
`store/lite/whats-new-<version>.txt` and `store/premium/whats-new-<version>.txt`. Before tagging,
check that the tag will be accepted:

```sh
make check-release VERSION=X.Y.Z
```

It refuses, naming everything that is wrong, unless both editions' manifests are at `X.Y.Z` (behind it is a
forgotten bump, ahead of it a bump for a later release), `CHANGELOG.md` has a dated, non-empty section
for it, and `store/lite/` and `store/premium/` each have a non-empty `description.txt` and `whats-new-X.Y.Z.txt`. A heading inside
an HTML comment or a fenced code block does not count, and a section whose text is all commented out
is empty. Otherwise it prints the release's notes, which end with the two bundles. `make check` tests
those refusals in made-up trees (`make test-release`); it does not run `check-release` on the
repository itself. Then, once `main` has been fast-forwarded to the release branch:

```sh
git switch main && git pull --ff-only
git log -1 --oneline                # the release PR's commit
make check-release VERSION=X.Y.Z    # and the CHANGELOG.md heading's date is today's
git tag -s vX.Y.Z -m X.Y.Z
git rev-parse 'vX.Y.Z^{commit}'     # that same commit
git push origin vX.Y.Z              # only now: the push starts the signed release
```

The push runs [`.github/workflows/release.yml`](../.github/workflows/release.yml):

| Job | What it does |
| :-- | :-- |
| `version check` | refuses a tag that is not on `main` (and a private repository, below), then runs the check above, with no SDK, and writes the notes |
| `signed bundle` | `make export` for each released edition in the CI image, signed with the developer key; the bundle's name is checked against its manifest's version |
| `draft release` | checks that the bundles are exactly the released editions', one each at its manifest's version, then a **draft** release for the tag, with that `CHANGELOG.md` section as its notes and the bundles attached |

Nothing is uploaded to the store: publishing the draft and uploading the two bundles, each to its own edition's listing, are
done by hand. Before the first upload is reviewed, the [product page](#the-pictures-and-the-product-page) has to be live, since the
listings link to it. Premium is priced at its first upload, never published free first. The store publishes on upload,
and its version field is free text, so type the manifest's version exactly and paste the edition's *What's New*. The store texts in `store/` are plain text, since the store renders no
Markdown.

**The repository must stay public.** The `release` environment, its secret and its deployment rule, and
a tag ruleset, are not available to a private repository on GitHub's free plan. It is public now; were it
made private again, the `version check` job would fail at once, with that message, rather than reach the
signing job with no key. A repository secret instead of the environment's is not a way round it: it is
what the environment exists to avoid.

The developer key is a secret of the `release` environment, `DEVELOPER_KEY`: the DER key
(`developer_key`, not the PEM), base64-encoded. It is never a repository secret. The environment's
only deployment rule admits `v*` tags, with no branch rule beside it, so GitHub refuses the secret to
a job on any other ref, whatever workflow asks. Set up once, before the first tag; both `gh api` calls
when the environment is created, since one created without them admits every ref:

```sh
gh api -X PUT repos/wkusnierczyk/garmin-bardot-time/environments/release --input - <<'JSON'
{"deployment_branch_policy": {"protected_branches": false, "custom_branch_policies": true}}
JSON
gh api -X POST repos/wkusnierczyk/garmin-bardot-time/environments/release/deployment-branch-policies --input - <<'JSON'
{"name": "v*", "type": "tag"}
JSON
key=/path/to/developer_key   # the DER key, as for DEV_KEY
base64 < "$key" | gh secret set DEVELOPER_KEY --env release
gh api repos/wkusnierczyk/garmin-bardot-time/environments/release/deployment-branch-policies \
  --jq '.branch_policies[] | .type + " " + .name'   # exactly one line: tag v*
gh secret list --env release   # names DEVELOPER_KEY
gh secret list                 # stays empty
```

Who can push a `v*` tag can sign a release. The workflow's own check that the tag is on `main` guards
against a mistake, not against intent: it lives in the tagged commit's workflow file, which whoever
pushes the tag also writes. With one account able to push, that is enough. Two ways to harden it,
either or both, to be chosen at the latest before adding a collaborator:

- a **required reviewer** on the `release` environment (*Settings*, *Environments*, `release`): the
  `signed bundle` job then waits for an approval before it gets the key, at every release;
- a **tag ruleset** restricting who may create `v*` tags (*Settings*, *Rules*, *Rulesets*).

## Issues and pull requests

Work is tracked in [issues](https://github.com/wkusnierczyk/garmin-bardot-time/issues), one branch and one pull request per
issue.

- **Milestones.** `Lite X.Y.Z` holds what that release ships. `Lite` and `Premium` hold what is wanted but not yet
  scheduled.
- **Labels.** Each issue has a type, `category:`, `urgency:`, `importance:`, `edition:` and `progress:`. `release:X.Y.Z`
  marks the work for a release.

## Layout

| Path | Contents |
|:--|:--|
| `source/` | the face; `source/utils/` the arithmetic, `source/tests/` the tests |
| `resources/` | what both editions share, the settings of both among it, and the texts of Premium's rows in Lite's menu and in its list of the designs |
| `resources-round-<W>x<H>/`, `resources-rectangle-<W>x<H>/` | for each screen, the digits' fonts, drawn by `make fonts`, and in `drawables/` the designs' pictures, drawn by `make design-pictures` |
| `resources-design-pictures-small/` | those pictures for the two products whose menu has a low box for them |
| `resources-always-on/` | the picture always-on lays over the digits, for the AMOLED screens, drawn by `make always-on`; Premium's two for its largest digits are in `premium/resources-always-on/` and `premium/resources-always-on-rectangle/` |
| `resources-icon-<size>/` | the launcher icon in each size, drawn by `make icons`; `monkey.jungle` maps each product to its own. Premium's are in `premium/resources-icon-<size>/`, mapped in `premium.jungle` |
| `premium/` | what Premium alone has: `premium/source/`, `premium/resources-base/`, and `premium/resources-<screen>/`, its fonts, drawn by `make fonts`; its launcher icons, and `premium/tools/`, which draws them |
| `dev/` | what the [development build](#the-development-build) alone has: its code and tests in `dev/source/`, its name and switch in `dev/resources-base/` |
| `monkey.jungle`, `lite.jungle`, `premium.jungle`, `dev.jungle` | the shared build settings, each edition's, and the development build's |
| `manifest.xml`, `manifest-premium.xml`, `manifest-dev.xml` | the editions' manifests, and the development build's |
| `tools/` | the scripts behind the `Makefile` and CI; `tools/requirements.txt`, the Pillow the font tool needs |
| `.github/workflows/` | CI (`build.yml`) and the release (`release.yml`) |
| `design/` | the design of the digits, and its mock |
| `docs/` | the detail pages, read on GitHub, and the [product page](#the-pictures-and-the-product-page) |
| `store/` | what the store's listings hold, `store/lite/` and `store/premium/`: their texts and pictures |

# Development

How to build, test and install BarDot Time, and how the work on it is tracked.

## Contents

- [What you need](#what-you-need)
- [Targets](#targets)
- [Editions in the build](#editions-in-the-build)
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
- `make` and Python 3. For the fonts, always-on's picture and the launcher icons (`make fonts`, `make always-on`, `make icons`, and their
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
| `make build` | builds the `.prg` for `DEVICE` (default `epix2pro47mm`) |
| `make run` | builds it, starts the simulator, and loads it there |
| `make test` | runs the unit tests in the simulator |
| `make check` | the consistency checks, which need no SDK: the manifests, the fonts, [always-on](#always-on-in-the-code) and the launcher icons (with Pillow and `garmin-graphics-generator`), what those checks refuse, the fonts' [spacing](fonts.md#spacing), the icon's drawing, the [pictures](#the-pictures-and-the-product-page) and the store's description, the [settings](#settings-in-the-code), the sideload's device log step, the release check's refusals, CI's device set, no tracked build output, the help |
| `make fonts` | draws the digits' fonts again from `design/geometry.json` ([The digits' fonts](fonts.md)) |
| `make always-on` | draws again the pictures always-on lays over the digits ([Always-on in the code](#always-on-in-the-code)) |
| `make icons` | draws the launcher icons again, and maps each product to its size ([Launcher icons](devices.md#launcher-icons)) |
| `make graphics` | draws again the pictures of the store, the README and the product page ([below](#the-pictures-and-the-product-page)) |
| `make check-lite` | checks that the Premium-only files leave the Lite build unchanged (below) |
| `make check-release VERSION=x.y.z` | checks that `vx.y.z` can be tagged ([Releases](#releases)) |
| `make sideload` | builds for the watch connected over USB and installs it there |
| `make export` | the signed store bundle, `export/BarDotTime-<version>.iq` |
| `make clean` | removes every build output |

`EDITION=lite`, the default, or `EDITION=premium` picks the edition, and is taken from the command
line only.

## Editions in the build

One source tree builds both editions. `monkey.jungle` holds what they share and names no manifest, so
it never builds on its own; each edition's jungle comes last and names its manifest:

```bash
monkeyc -f "monkey.jungle;lite.jungle"    ...    # Lite: manifest.xml
monkeyc -f "monkey.jungle;premium.jungle" ...    # Premium: manifest-premium.xml
```

Premium adds `premium/source` to the source path and `premium/resources-base` to the resource path,
whose `AppName` gives it its own name on the watch, and for each screen `premium/resources-<screen>`, with the
fonts of its largest digits ([The digits' fonts](fonts.md#premiums-largest-digits)). A declaration annotated `(:premium)` is compiled
into Premium alone, and one annotated `(:lite)` into Lite alone.

- The two manifests differ only in the application id and the version. `make check-manifests` holds
  them together, and holds each to its own id, pinned in `tools/check-manifests.py`: the store keys
  on that id, so never edit or swap one. Add a product to `manifest.xml` first, then copy it across
  ([Adding a product](devices.md#adding-a-product)).
- `make check-lite` builds Lite as a release build from this tree and from a copy with every
  Premium-only file deleted (`premium/`, `premium.jungle`, `manifest-premium.xml`), and requires the
  two to be identical, byte for byte (`DEVICES` names the products).
- The edition tests (`source/tests/EditionTest.mc`, `premium/source/tests/EditionTest.mc`) fail when
  either jungle's exclusion is dropped, or when `premium/source` reaches Lite.

## Settings in the code

What the settings do is in [Settings](settings.md). `source/utils/Options.mc` is the list, the same in both
editions: the settings in order, their names, their values' names, and their defaults, Premium's own after the
first `Options.LITE`. The watch's menu (`source/SettingsMenu.mc`) is made from it, with *About* last.

**In Lite, Premium's settings are locked** (`Options.locked`): the menu marks each one's value (`LockedValue`,
*By row · Premium*), select on it does nothing (`Options.step` writes nothing), and it reads as its default whatever is
stored. Lite carries their rows' texts, each setting's name and the one value Lite uses, and nothing more: no
property, no entry on the phone, no other value's name, and none of the code or fonts behind them, which are
in `premium/`. Which edition it is, the menu and the list ask while the face runs, from `Edition.isPremium()`
(`source/Edition.mc`), rather than being compiled for one.

A setting is stored as a number, its value's
place in its list, and anything else that is found there, or nothing, reads as the default. `Settings` is
what a scene draws by: the font, the layout, the four digits' colours and the background, read when
the face starts and when a setting changes. The colours come from the theme alone, never from the design. The
face loads another font only when `Settings.font` changes, and lets the old one go first: in Lite that is the
design, since both layouts draw the same digits.

Where a digit goes and which font it is in are decided in one place, for any scene: `Layout.place(settings.layout, ...)`
with `Fonts.metrics(settings.font)`, drawn in `Fonts.load(settings.font)`. Premium's own settings act through the same
fields and nowhere else (`StackedOptions.settings`): *Columns* is one more layout (`premium/source/Columns.mc`),
*Largest* a font with a number after the designs' (`premium/source/Largest.mc`), and *By column* another order of
the colours.

The phone's screen (`resources/settings/settings.xml`), the properties with their defaults
(`resources/properties/properties.xml`) and the names (`resources/strings/strings.xml`) repeat the list, since
the phone reads only those. Premium's own are in three files of the same names in `premium/resources-base/`; its
build reads both, Lite's first, so its phone screen has them in that order. One left out of any of them fails
without a word, so `make check-settings` (`tools/check-settings.py`, part of `make check`) holds each edition's to
its part of the list: the same settings, names, values and defaults, in one order, and the values in the order
of the code's enums. A setting of Premium's that Lite could change is refused: one that is not locked, or a
property or a phone entry of Lite's for it; and so is any text of theirs in Lite but its locked rows', and a row that
differs from Premium's first value. The check also holds each theme to
colours that every screen can show: every channel `00`, `55`, `AA` or `FF`, the levels of a 64-colour MIP
screen; each digit colour at a contrast of at least 4.5 to 1 with the background; and the two digit colours
at least 2 to 1 apart. The same goes for the colours in always-on, on black (`Themes.onBlack`). `make test-check-settings` makes one mistake at a time in a copy and expects each to be
refused.

- **A default:** `Options.DEFAULTS`, and the same number in `properties.xml`. For a setting of Premium's it is the
  first value, 0, the one Lite uses.
- **A design's name, as the wearer sees it:** its string in `resources/strings/strings.xml`, which the phone,
  the watch's menu and the tests read, and the tables in the README and in `docs/settings.md`. The code, the fonts and
  the [saved design](../design/README.md#saved-designs) go by the same name.
- **A theme:** its name and its row of colours in `source/utils/Themes.mc`, with its colours on black in `onBlack`
  if its background is not black, its string, its label in
  `Options.labels` and its `listEntry` on the phone. A value's place is what is stored, so add new ones at the
  end once the face is released.
- **A setting of both editions:** its key in `Options.KEYS`, before Premium's, and `Options.LITE` one more; its
  default, name and labels there; its property, its phone entry and its strings; its field in `Settings`; and its
  line in `SETTINGS` in `tools/check-settings.py`.
- **A setting of Premium's:** its key at the end of `Options.KEYS`, its default and name there, and its first label in
  Lite's `Options.stackedLabels`; these two strings in `resources/strings/`. The rest is Premium's: its enum and labels in
  `premium/source/StackedOptions.mc`, its property, its phone entry and its other strings in
  `premium/resources-base/`; and its line in `PREMIUM_SETTINGS`.

The About page's version and commit are written by `make` before every build, test build and export, into
`lite/resources-stamp` or `premium/resources-stamp` (`STAMP` in the `Makefile`; not tracked), since an app can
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
the square around it. At most, in per cent of the pixels, the same in both layouts but for a hundredth or so:

| Design | 360 | 390 | 416 | 454 | 466 | 320 × 360 | 448 × 486 |
|:--|--:|--:|--:|--:|--:|--:|--:|
| Abacus | 4.6 | 4.6 | 4.6 | 4.7 | 4.8 | 3.3 | 3.5 |
| Notation | 5.4 | 5.5 | 5.3 | 5.4 | 5.2 | 3.8 | 3.9 |
| Bricks | 5.6 | 5.6 | 5.8 | 5.7 | 5.8 | 4.0 | 4.0 |
| Cushion | 3.5 | 3.6 | 3.7 | 3.6 | 3.5 | 2.5 | 2.5 |
| Hourglass | 4.0 | 4.1 | 4.0 | 4.1 | 4.1 | 2.9 | 3.0 |

Premium's columns, at the size of one line, light the same to a hundredth. Its largest digits, by their own
pictures ([below](#premiums-largest-digits-in-always-on)), in the alignment that lights more:

| Design | 360 | 390 | 416 | 454 | 466 | 320 × 360 | 448 × 486 |
|:--|--:|--:|--:|--:|--:|--:|--:|
| Abacus | 6.8 | 7.0 | 6.8 | 6.7 | 6.8 | 8.0 | 7.6 |
| Notation | 6.3 | 6.5 | 6.2 | 6.3 | 6.3 | 6.5 | 6.3 |
| Bricks | 9.4 | 9.5 | 9.7 | 9.5 | 9.4 | 8.6 | 8.5 |
| Cushion | 5.9 | 5.9 | 6.1 | 6.2 | 6.2 | 7.2 | 7.5 |
| Hourglass | 6.2 | 6.2 | 6.1 | 6.1 | 6.1 | 7.7 | 7.4 |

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
layout: at most 3.3 % of a white screen's light in the Orange theme, and 3.5 % in Paper, the brightest. It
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

`make graphics` draws every picture of the store's listing (`store/lite/graphics/`), of the README and of the
product page (`docs/img/`), with `tools/make-graphics.py`. The watch's screen in them is not a mock-up and not a
capture: `tools/watch_screen.py` puts the committed fonts' glyphs where the face puts them, in the themes' colours, and
in always-on through its picture. After a change of the fonts, the spacing or the colours, run it again, and look at
the pictures. `make check-graphics`, part of `make check`, fails until then.

- **What it needs:** Pillow, and the SDK's device definitions of `epix2pro47mm`, for the watch around the screens, and
  `venux1`.
- **The check** needs neither the SDK nor the definitions. It holds each picture to two digests recorded when it was drawn,
  in `tools/graphics-pictures.json`: of the pixels in the file, and of what it was made from, which it puts together
  again. Without the definitions, a picture with a watch in it is not drawn again as well. It also holds the store's pictures to
  the store's sizes and weight, and what the page says by hand to the face: the settings it offers and their
  defaults, the number of watches, the captions, and that every picture shown is one of these.
- **The proof.** `make prove-graphics` runs the face in the simulator, in CI's container image, with its clock stopped
  and its settings set, and compares 11 screens with the drawn ones: every design, layout and theme, always-on, on
  a round and on a rectangular screen. Every pixel that the watch's case leaves clear must be the same, within the 16-bit colours of the simulator's screen
  (5 levels of 255). It then records digests of the code that draws, the watch's and the tool's, in
  `tools/graphics-proof.json`. `make check-graphics` fails once that code is not what was recorded, and names
  what changed: comments and white space do not count, nor do the glyphs, the metrics, the colours and the
  defaults, which the tool reads itself. `MIRRORED` in `tools/watch_screen.py` lists the watch's files. If the watch
  draws otherwise now, change `tools/watch_screen.py` with it, and the page's `place()`, then run `make prove-graphics` and
  `make graphics`. The comparison needs Docker and access to that image, which is private.
- **Another hero or cover.** `make graphics` draws the ones named in `HERO_IN_PLACE` and `COVER_IN_PLACE` in
  `tools/make-graphics.py`; `tools/make-graphics.py --proposals FILE` draws them all on one sheet.

The store's description is [`store/lite/description.txt`](../store/lite/description.txt), which `make check-store`
holds to the store's length and to the settings' names; the listing's other fields are in
[`store/lite/listing.md`](../store/lite/listing.md).

**The product page** is [`index.html`](index.html), with `digits.js` and `img/`, for GitHub Pages, served from
`main`'s `/docs`. `_config.yml` keeps the Markdown pages here out of the site: they are read on GitHub. It asks for
nothing from anywhere else. Its clock is drawn from `digits.js`, which `make graphics` writes: the outlines the
416 px fonts are drawn from, their metrics and the themes; the placing is `Layout.mc`'s, repeated in the page, which
`make test-store` compares with the tool's at every time of day, where there is Node.js. `make graphics` also writes
the drawings of the ten digits into the page itself, so that they are there without JavaScript. To look at it:

```sh
python3 -m http.server 8000 --bind 127.0.0.1 --directory docs    # then open http://127.0.0.1:8000/
```

Pages is enabled once, by hand, after the page has reached `main` and **before the store reviews the listing**, whose
description links to the page:

```sh
gh api -X POST repos/wkusnierczyk/garmin-bardot-time/pages -f 'source[branch]=main' -f 'source[path]=/docs'
```

Then open the page as a reader would, and check that its link preview shows.

Until the store has the face, the page says *Coming soon* in two places, the header and *Editions*. Both become
links to the listing then.

## Unit tests

`make test` builds the suite for `DEVICE` and `EDITION`, starts the simulator if it is not running,
and runs it there; it fails unless the suite reports `PASSED`. Locally, test on the default device,
and on another product with `make test DEVICE=fenix7x`. CI builds both editions and runs both suites on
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
- creates the empty device log `GARMIN/Apps/LOGS/BarDotTime.TXT` (`BarDotTimePremium.TXT` for
  Premium) when it is not on the watch. A sideloaded app's `System.println` lines reach it only if it
  exists, and nothing on the watch creates it. One that is there is left as it is.

`DEVICE=<product>` builds for that product when the watch answers but cannot be identified. `make
test-sideload`, part of `make check`, tests the device log step against a made-up watch.

## CI

Every push to `main` or a release branch (`dev-*`) and every pull request runs
[`.github/workflows/build.yml`](../.github/workflows/build.yml):

- on a bare runner, `make check` and `make help`. `make check` includes `make check-tracked`, which fails
  if a package or a build output is tracked (`*.whl`, `*.pyc`, `*.prg`, `*.iq`), staged or committed,
  and `make check-fonts`, `make check-always-on`, `make check-icons` and `make check-graphics`, which redraw the
  fonts, always-on's picture, the launcher icons and the store's and the page's pictures and compare them pixel by pixel: the job installs the Pillow `tools/requirements.txt` pins, and
  `garmin-graphics-generator`, into a virtual environment of its own and passes it to `make check` as
  `GRAPHICS_PYTHON`;
- in a container with the SDK and the device definitions, as parallel jobs:
  - `make build` of each edition for one product per screen family (`tools/ci-devices.py`, which reads
    the products from `manifest.xml`, parsed as XML, and their families from the device definitions, so
    the set grows with the manifest; `make test-ci-devices` tests it),
    and, on Lite's job, `make check-lite` on the same products;
  - `make export` of each edition, which builds every product in its manifest, and fails on a launcher icon
    that is not the size its product asks for: `monkeyc` only warns and scales it, and `make check-icons`
    has no device definitions to compare with on the bare runner;
  - `make test` of each edition on those same products, one per screen family, in three jobs per edition,
    each taking every third family.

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
the next release or is not tagged. Only Lite is released for now, as
`BarDotTime-<version>.iq` from `manifest.xml`; Premium is built and exported by CI but has no store
listing until what it adds is decided (#17). It joins the release with its entry in
[`tools/release-notes.py`](../tools/release-notes.py) (`MANIFESTS`, `APPS`, `NAMES`) and its store
texts in `store/premium/`.

Every release goes through a release branch `dev-<version>`. Its last PR, `[DOCS] Release as X.Y.Z`,
sets the version of each edition that gets one and adds the `CHANGELOG.md` section, headed
`## X.Y.Z -- YYYY-MM-DD` (two hyphens, and the date the tag is pushed), and the store's *What's New*,
`store/lite/whats-new-<version>.txt`. Before tagging, check that the tag will be accepted:

```sh
make check-release VERSION=X.Y.Z
```

It refuses, naming everything that is wrong, unless the manifest is at `X.Y.Z` (behind it is a
forgotten bump, ahead of it a bump for a later release), `CHANGELOG.md` has a dated, non-empty section
for it, and `store/lite/` has a non-empty `description.txt` and `whats-new-X.Y.Z.txt`. A heading inside
an HTML comment or a fenced code block does not count, and a section whose text is all commented out
is empty. Otherwise it prints the release's notes, which end with the bundle. Premium's manifest is
not read, so it stops no tag, and its bundle is never signed. `make check` tests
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

Nothing is uploaded to the store: publishing the draft and uploading the bundle are done by hand. Before the first
upload is reviewed, the [product page](#the-pictures-and-the-product-page) has to be live, since the
listing links to it. The store publishes on upload, and its version field is free text, so type the manifest's version exactly
and paste its *What's New*. The store texts in `store/` are plain text, since the store renders no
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
| `resources/` | what both editions share, the settings of both among it, and the texts of Premium's rows in Lite's menu |
| `resources-round-<W>x<H>/`, `resources-rectangle-<W>x<H>/` | the digits' fonts for each screen, drawn by `make fonts` |
| `resources-always-on/` | the picture always-on lays over the digits, for the AMOLED screens, drawn by `make always-on`; Premium's two for its largest digits are in `premium/resources-always-on/` and `premium/resources-always-on-rectangle/` |
| `resources-icon-<size>/` | the launcher icon in each size, drawn by `make icons`; `monkey.jungle` maps each product to its own |
| `premium/` | what Premium alone has: `premium/source/`, `premium/resources-base/`, and `premium/resources-<screen>/`, its fonts, drawn by `make fonts` |
| `monkey.jungle`, `lite.jungle`, `premium.jungle` | the shared build settings, and each edition's |
| `manifest.xml`, `manifest-premium.xml` | the editions' manifests |
| `tools/` | the scripts behind the `Makefile` and CI; `tools/requirements.txt`, the Pillow the font tool needs |
| `.github/workflows/` | CI (`build.yml`) and the release (`release.yml`) |
| `design/` | the design of the digits, and its mock |
| `docs/` | the detail pages, read on GitHub, and the [product page](#the-pictures-and-the-product-page) |
| `store/` | what the store's listing holds: its texts and pictures |

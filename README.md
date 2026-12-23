# BarDot Time

![SOURCE](.github/badges/source.svg)
[![license](https://img.shields.io/badge/license-MIT-blue)](LICENSE)
[![Garmin build](https://img.shields.io/github/actions/workflow/status/wkusnierczyk/garmin-bardot-time/build.yml?branch=main&label=Garmin%20build&logo=github)](https://github.com/wkusnierczyk/garmin-bardot-time/actions/workflows/build.yml)

A Garmin watch face with digits built from bars and dots.

![The ten digits](design/images/digits.svg)

The project is in development towards [0.1.0](https://github.com/wkusnierczyk/garmin-bardot-time/milestone/3), its first release. The face shows the time in BarDot digits: hours and minutes, the hours always with two digits, 12- or 24-hour as the watch is set, in the design, the layout and the colours you [choose](#settings). With always-on set, an AMOLED watch keeps showing the time, dimmer, in the same place ([Always-on](docs/settings.md#always-on)).

- [Design document](design/README.md). How the digits work, and how they are spaced, leaned and styled.
- [Interactive mock](design/mock/index.html). Download it and open it in a browser to try styles and settings. Designs you save there stay in that browser.
- [Saved designs](design/settings). One JSON file per design. The mock cannot import these files yet.
- [The digits' fonts](docs/fonts.md). How the designs become bitmap fonts for each screen, placed on whole pixels.
- [Devices](docs/devices.md). The watches the face runs on.

## Settings

In the Connect IQ app on the phone, and on the watch from the face's *Customize* menu:

| Setting | Values | Default |
|:--|:--|:--|
| Design | Geometric, Notation, Rounded Robotic, Roundish upright, Waisted slanted | Waisted slanted |
| Layout | One line, Stacked | One line |
| Theme | Orange, Ice, Meadow, Dusk, Paper | Orange |

Any theme goes with any design. Premium has three more, for the stacked time: its colours by row or by column, its digits on a centre line or in columns, and their size, as in one line or the largest that fits. Lite's menu on the watch lists them too, marked *Premium*; they cannot be changed there.

[Settings](docs/settings.md) describes each one, the themes' colours, and the *About* page at the end of the watch's menu.

## Editions

BarDot Time is laid out as two store apps built from one source tree: **BarDot Time**, Lite, the free edition, and **BarDot Time Premium**, the paid one. Lite comes first. Premium has all of it, and three [settings](docs/settings.md) of its own for the stacked time; what else it adds is still being planned.

## Devices

Every colour watch with Connect IQ 5.0 or newer and a screen of at least 260 px, round or rectangular, AMOLED or MIP, except the Instinct Crossover AMOLED: 68 products in nine screen sizes, among them the fēnix 7, 8 and 9, the epix (Gen 2) and epix Pro, the Forerunner 165, 255, 265, 570, 955, 965 and 970, the Venu 2, 3, 4, Sq 2 and X1, the vívoactive 5 and 6, the Enduro 3 and the Instinct 3 AMOLED. The full list, and what is left out, is in [`docs/devices.md`](docs/devices.md).

## Build

Install [Git LFS](https://git-lfs.com/) before cloning (`brew install git-lfs`, then `git lfs install`): the images and typefaces are LFS objects, and without it a clone has small text files in their place. You also need the [Connect IQ SDK](https://developer.garmin.com/connect-iq/sdk/), with the devices' definitions, and a developer key.

```bash
git clone https://github.com/wkusnierczyk/garmin-bardot-time.git
cd garmin-bardot-time
make build                    # BarDotTimeDev.prg, the development build, for the epix Pro (Gen 2) 47 mm
make run                      # ... and into the simulator
make test                     # the unit tests, in the simulator
make check                    # the consistency checks, which need no SDK (but see below)
make fonts                    # the digits' fonts, drawn again from design/geometry.json
make always-on                # the pictures always-on lays over the digits
make icons                    # the launcher icons, in every size the watches ask for
make sideload                 # onto the watch connected over USB
make build EDITION=lite       # a store edition, by name: lite or premium
make help                     # every target and variable
```

`make check` also needs Python with Pillow 11.3.0 and [`garmin-graphics-generator`](https://github.com/wkusnierczyk/garmin-graphics-generator) 0.8.1, for the fonts, always-on and the launcher icons ([how to install them](docs/development.md#what-you-need)).

The [development build](docs/development.md#the-development-build), *BarDot Dev* on the watch, is for trying the face: both editions in one app, with a switch between them, and pages that show what the face costs. It is never released.

The details are in [`docs/development.md`](docs/development.md), the fonts' in [`docs/fonts.md`](docs/fonts.md), and how a setting is added in [Settings in the code](docs/development.md#settings-in-the-code).

## Development

Work is tracked in [issues](https://github.com/wkusnierczyk/garmin-bardot-time/issues), one branch and one pull request per issue.

- **Milestones.** `Lite X.Y.Z` holds what that release ships. `Lite` and `Premium` hold what is wanted but not yet scheduled.
- **Labels.** Each issue has a type, `category:`, `urgency:`, `importance:`, `edition:` and `progress:`. `release:X.Y.Z` marks the work for a release.
- **CI.** Every push to `main` or a `dev-*` branch, and every pull request, runs the consistency checks; each is also built and unit-tested on one watch per screen, and exported for every watch, for both editions (the development build is built for each screen, and tested on two watches), except a pull request from a fork or one that changes only documentation (under `design/` or `docs/`, or a `*.md` at the top), which runs the checks alone ([details](docs/development.md#ci)).
- **Releases.** A `vX.Y.Z` tag is a release of the repository, recorded in the [changelog](CHANGELOG.md), and its signed store bundle is attached to a draft GitHub release ([details](docs/development.md#releases)). The first is [0.1.0](https://github.com/wkusnierczyk/garmin-bardot-time/milestone/3).

## Licence

[MIT](LICENSE).

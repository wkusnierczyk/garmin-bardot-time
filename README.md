# BarDot Time

![SOURCE](.github/badges/source.svg)
[![license](https://img.shields.io/badge/license-MIT-blue)](LICENSE)
[![Garmin build](https://img.shields.io/github/actions/workflow/status/wkusnierczyk/garmin-bardot-time/build.yml?branch=main&label=Garmin%20build&logo=github)](https://github.com/wkusnierczyk/garmin-bardot-time/actions/workflows/build.yml)
[![GitHub release](https://img.shields.io/github/v/release/wkusnierczyk/garmin-bardot-time?label=GitHub%20release&logo=github&color=orange)](https://github.com/wkusnierczyk/garmin-bardot-time/releases/latest)<br/>
![LITE](.github/badges/lite.svg)
[![Connect IQ Lite](https://img.shields.io/badge/dynamic/regex?url=https%3A%2F%2Fapps.garmin.com%2Fapi%2FappsLibraryExternalServices%2Fapi%2Fasw%2Fapps%2F9f9a0395-f8e0-4438-b004-5dbf953db8ad&search=%22latestExternalVersion%22%3A%22v%3F%28%5B0-9.%5D%2B%29&replace=v%241&label=Connect%20IQ%20Lite&logo=data%3Aimage%2Fsvg%2Bxml%3Bbase64%2CPHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAxNiAxNiI%2BPHBhdGggZD0iTTggMS41IDE1IDE0LjVIMXoiIGZpbGw9IiNjMGMwYzAiIHN0cm9rZT0iI2MwYzBjMCIgc3Ryb2tlLXdpZHRoPSIxIiBzdHJva2UtbGluZWpvaW49InJvdW5kIi8%2BPC9zdmc%2B&color=007CC3)](https://apps.garmin.com/apps/9f9a0395-f8e0-4438-b004-5dbf953db8ad)
[![Lite downloads](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fapps.garmin.com%2Fapi%2FappsLibraryExternalServices%2Fapi%2Fasw%2Fapps%2F9f9a0395-f8e0-4438-b004-5dbf953db8ad&query=%24.downloadCount&label=Lite%20downloads&suffix=%2B&logo=data%3Aimage%2Fsvg%2Bxml%3Bbase64%2CPHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAxNiAxNiI%2BPHBhdGggZD0iTTggMS41IDE1IDE0LjVIMXoiIGZpbGw9IiNjMGMwYzAiIHN0cm9rZT0iI2MwYzBjMCIgc3Ryb2tlLXdpZHRoPSIxIiBzdHJva2UtbGluZWpvaW49InJvdW5kIi8%2BPC9zdmc%2B&color=007CC3)](https://apps.garmin.com/apps/9f9a0395-f8e0-4438-b004-5dbf953db8ad)<br/>
![PREMIUM](.github/badges/premium.svg)
[![Connect IQ Premium](https://img.shields.io/badge/dynamic/regex?url=https%3A%2F%2Fapps.garmin.com%2Fapi%2FappsLibraryExternalServices%2Fapi%2Fasw%2Fapps%2F00be6d57-155a-4b91-951f-512f4f413db3&search=%22latestExternalVersion%22%3A%22v%3F%28%5B0-9.%5D%2B%29&replace=v%241&label=Connect%20IQ%20Premium&logo=data%3Aimage%2Fsvg%2Bxml%3Bbase64%2CPHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAxNiAxNiI%2BPHBhdGggZD0iTTggMS41IDE1IDE0LjVIMXoiIGZpbGw9IiNjMGMwYzAiIHN0cm9rZT0iI2MwYzBjMCIgc3Ryb2tlLXdpZHRoPSIxIiBzdHJva2UtbGluZWpvaW49InJvdW5kIi8%2BPC9zdmc%2B&color=007CC3)](https://apps.garmin.com/apps/00be6d57-155a-4b91-951f-512f4f413db3)
[![Premium downloads](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fapps.garmin.com%2Fapi%2FappsLibraryExternalServices%2Fapi%2Fasw%2Fapps%2F00be6d57-155a-4b91-951f-512f4f413db3&query=%24.downloadCount&label=Premium%20downloads&suffix=%2B&logo=data%3Aimage%2Fsvg%2Bxml%3Bbase64%2CPHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAxNiAxNiI%2BPHBhdGggZD0iTTggMS41IDE1IDE0LjVIMXoiIGZpbGw9IiNjMGMwYzAiIHN0cm9rZT0iI2MwYzBjMCIgc3Ryb2tlLXdpZHRoPSIxIiBzdHJva2UtbGluZWpvaW49InJvdW5kIi8%2BPC9zdmc%2B&color=007CC3)](https://apps.garmin.com/apps/00be6d57-155a-4b91-951f-512f4f413db3)

A designer face for Garmin watches, with digits built from bars and dots.

![BarDot Time on a watch at 12:34, white hours and orange minutes, and beside it the ten digits, 0 to 9, each with its numeral](store/lite/graphics/BarDotTimeHero-small.png)

**[Try it on its product page](https://wkusnierczyk.github.io/garmin-bardot-time/)**: a clock there keeps your time, with every setting of the free edition.

Each digit is a bar, with a dot wherever the strokes of the familiar digit stick out from it: a 7 has one at the top left, a 6 has three on the right. Without a bar, 0 is a single dot and 8 is three. So the digits can be worked out, not only memorised ([how they work](design/README.md)).

The face shows the hours and the minutes, 12- or 24-hour as the watch is set. On a 24-hour watch both always have two digits: 07:05. On a 12-hour one the hours have no leading 0, and two small bars beside the time say am or pm: the first is am, the second pm, and the one that holds is lit ([12 or 24 hours](docs/settings.md#12-or-24-hours)).

It is in the Connect IQ store in two [editions](#editions): Lite, which is free and is called [BarDot](https://apps.garmin.com/apps/9f9a0395-f8e0-4438-b004-5dbf953db8ad) there, and Premium, which is paid and is called [BarDot Premium](https://apps.garmin.com/apps/00be6d57-155a-4b91-951f-512f4f413db3). What each release changes is in the [changelog](CHANGELOG.md). The face can also be [built](#build) and copied to a watch over USB.

## What you can choose

These are the settings of both editions. You change them on the watch, from the face's *Customize* menu, or in the Connect IQ app on the phone. A face copied over USB has its settings on the watch alone.

| Setting | Values | Default |
|:--|:--|:--|
| Design | Abacus, Notation, Bricks, Cushion, Hourglass | Hourglass |
| Layout | One line, Stacked | One line |
| Theme | Orange, Ice, Meadow, Dusk, Paper | Orange |

- **The design** is how the bars and dots are drawn: Hourglass has bars narrow in the middle and round dots, Abacus straight bars and round dots, Notation thin bars and tilted, oval dots, Bricks thick bars and square dots, and Cushion bars narrow in the middle and rounded squares, as in the picture below.
- **The layout** puts the minutes beside the hours, or below them.
- **The theme** is two digit colours and a background, and goes with any design. Four are on black; Paper is on white.

![The ten digits in Abacus, Notation, Bricks, Cushion and Hourglass](design/images/designs.svg)

[Settings](docs/settings.md) describes each setting, and the *About* page at the end of the watch's menu.

**Always-on.** With the watch's always-on display set, an AMOLED watch keeps showing the time while your wrist is down: dimmer, in the same place, in the same design, layout and colours, but always on black, where Paper's black digits turn white and its blue ones lighter ([Always-on](docs/settings.md#always-on)). A memory-in-pixel (MIP) screen shows the whole face at all times.

## Editions

- **BarDot Time**, Lite, is free, and has everything above.
- **BarDot Time Premium** is a paid app of its own, installed beside Lite. It has all of Lite, eleven more [designs](docs/settings.md#design), 16 in all, four more [themes](docs/settings.md#theme), and four more settings. Three are for the [stacked time](docs/settings.md#stacked-colours): colours by row or by column, digits on a centre line or in columns, and digits as large as the screen allows. The fourth is for a 12-hour watch: where its [am and pm bars](docs/settings.md#ampm-bars) are.

![Five watches with BarDot Time Premium: four show 12:34, each in another design and theme, and one the list to choose the design from](store/premium/graphics/BarDotTimePremiumHero-small.png)

The eleven designs that only Premium has:

![12:34 in the eleven designs that only Premium has: Bristle, Brush, Hook, Nib, Pebble, Pennant, Quill, Spanner, Sway, Tempo and Twig](docs/img/designs-premium.png)

The four themes that only Premium has are all on black: Sun is white and amber, Leaf is white and green, Ember is red and light grey, and Lavender is lavender and violet ([pictures](docs/settings.md#theme)).

What Lite's menu on the watch marks *Premium* belongs to that edition, and cannot be chosen there.

## Watches

68 watches: every colour one with Connect IQ 5.0 or newer and a screen of at least 260 px, round or rectangular, AMOLED or MIP, except the Instinct Crossover AMOLED. Among them are the fēnix 7, 8 and 9, the epix (Gen 2) and epix Pro, the Forerunner 165, 255, 265, 570, 955, 965 and 970, the Venu 2, 3, 4, Sq 2 and X1, the vívoactive 5 and 6, the Enduro 3 and the Instinct 3 AMOLED. The smaller fēnix 7S and 7S Pro, and the Forerunner 255S and 255S Music, are not: their screens are under 260 px. [Devices](docs/devices.md) has the full list, and what is left out.

## Build

You need [Git LFS](https://git-lfs.com/), installed before cloning, the [Connect IQ SDK](https://developer.garmin.com/connect-iq/sdk/) with the devices' definitions, a developer key and, to install on a watch, `libmtp` (`brew install libmtp`) ([in detail](docs/development.md#what-you-need)).

```bash
git clone https://github.com/wkusnierczyk/garmin-bardot-time.git
cd garmin-bardot-time
# build Lite for the epix Pro (Gen 2) 47 mm, into the simulator
make run EDITION=lite DEV_KEY=/path/to/developer_key
# build it for the watch connected over USB, and install it there
make sideload EDITION=lite DEV_KEY=/path/to/developer_key
# every target and variable
make help
```

## More

- [Development](docs/development.md): building, testing, the editions in the build, the [development build](docs/development.md#the-development-build) that `make` makes when no edition is named, CI, releases, and how the work is tracked.
- [Performance](docs/performance.md): what the face costs, measured on a watch: the time of an update, how many there are, the memory and the battery.
- [The design of the digits](design/README.md): how they are spaced, leaned and styled, what was decided for the first release, and the 20 [saved designs](design/README.md#saved-designs), 16 of which are in the face.
- [The interactive mock](design/mock/index.html): download it and open it in a browser to try styles and settings.
- [The digits' fonts](docs/fonts.md): how the designs become bitmap fonts for each screen.
- [The changelog](CHANGELOG.md), and the [issues](https://github.com/wkusnierczyk/garmin-bardot-time/issues), for bugs and wishes.

## Licence

[MIT](LICENSE). The product page has the font Lato in it, by Łukasz Dziedzic, under the [SIL Open Font License](docs/lato-licence.txt).

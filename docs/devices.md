# Devices

BarDot Time runs on every colour watch with Connect IQ 5.0 or newer and a screen of at least 260 px,
round or rectangular, but for one: 68 products, 53 AMOLED and 15 MIP (64 colours). Both editions have
the same list, in [`manifest.xml`](../manifest.xml) and `manifest-premium.xml`. The reasons are in
[the device policy](../design/devices.md).

## Contents

- [The watches](#the-watches)
- [What is left out](#what-is-left-out)
- [Adding a product](#adding-a-product)
- [The weakest watches](#the-weakest-watches)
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

Every screen has fonts of its own, for each design and layout ([the digits' fonts](fonts.md)). On a
rectangular screen the width bounds the one-line time and the height the stacked one
([size](fonts.md#the-size-of-a-digit)).

## What is left out

- **The Instinct Crossover AMOLED**: its hands pass over the screen.
- **Screens under 260 px** (fēnix 7S and 7S Pro, Forerunner 255S and 255S Music): the narrowest gaps of
  the digits close.
- **1-bit screens** (Instinct 3 Solar, Instinct E): two colours cannot tell the hours from the minutes.
- **Watches below Connect IQ 5.0**, such as the Venu, the Venu Sq and the fēnix 6.

## Adding a product

1. Check it against the policy above, and download its definition in the SDK manager.
2. Add it to `manifest.xml`, and copy the line to `manifest-premium.xml` (`make check-manifests`).
3. If its screen is new, add a line to `SCREENS` in `tools/make-fonts.py` and run `make fonts`
   ([Adding a resolution](fonts.md#adding-a-resolution-or-a-design)).
4. Run `make icons`: it maps the product to its icon, and adds the size if it is new.
5. If its limits are lower than those of the products run below, run the face on it before listing it.

CI needs no edit: its builds and unit tests take one product per screen from the manifest
([CI](development.md#ci)). The container image must have the product's definition.

## Launcher icons

The size is the product's own, not its screen's. `make icons` draws each size with
`tools/launcher_icon.py` into `resources-icon-<size>/`, and writes the mapping in `monkey.jungle` and
the table below from the device definitions; `make check-icons`, part of `make check`, checks all of
it. The drawing is a placeholder until the icon is chosen
([#10](https://github.com/wkusnierczyk/garmin-bardot-time/issues/10)).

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

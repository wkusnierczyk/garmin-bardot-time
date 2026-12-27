# The store listing of BarDot Time

What to enter in the Connect IQ store's upload form for Lite, beside the bundle, the
[description](description.txt) and the release's *What's New* (`whats-new-<version>.txt`).

| Field | Value |
|:--|:--|
| Address | [https://apps.garmin.com/apps/9f9a0395-f8e0-4438-b004-5dbf953db8ad](https://apps.garmin.com/apps/9f9a0395-f8e0-4438-b004-5dbf953db8ad), assigned by the store at the first upload |
| Type | Watch face |
| Title | `BarDot`. The titles of the collection's other faces have no *Time* either |
| Language | English |
| Description | [`description.txt`](description.txt), as it is |
| Category | *Geek*. Of the others the store has for watch faces, *Simple*, *Digital* and *Stylish* would fit too |
| Keywords, tags | the store has no such field |
| Price | free |
| Permissions | none: `manifest.xml` asks for none, so the store lists none and no text about them is needed |
| Collects user data | no, so no privacy policy is asked for |
| Needs a subscription, or an app on the phone | no |
| Website | `https://wkusnierczyk.github.io/garmin-bardot-time/`, which the description links to as well: it must be [live](../../docs/development.md#the-pictures-and-the-product-page) before the store reviews the listing |
| Version | exactly `manifest.xml`'s, without a `v` |

The pictures are in [`graphics/`](graphics), all drawn by `make graphics` and checked by `make check`:

| Field | File | What the store takes |
|:--|:--|:--|
| Cover | `BarDotTimeCover.png` | 500 × 500, at most 300 KB |
| Hero | `BarDotTimeHero.png` | 1440 × 720, and no other size |
| Screenshots, in this order | `BarDotTime1.png` to `BarDotTime5.png` | 200 × 275, as the screenshots of the other faces of the [collection](https://github.com/wkusnierczyk/garmin-apps) |

The cover shows 16:37, one row above the other: the hours in white, the minutes in orange.

The screenshots show, on an epix Pro (Gen 2) 47 mm:

1. the face as installed: Hourglass, one line, Orange;
2. Abacus, stacked, Ice;
3. Notation, one line, Meadow;
4. Cushion, stacked, Paper;
5. always-on: Bricks, one line, Dusk.

The limits are those the upload form has set for the listings of the collection's other faces, as known on
2026-12-24. The description's, 4,000 characters, is taken from the
longest of those listings.

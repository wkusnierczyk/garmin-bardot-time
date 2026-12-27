# The store listing of BarDot Time Premium

What to enter in the Connect IQ store's upload form for Premium, beside the bundle, the
[description](description.txt) and the release's *What's New* (`whats-new-<version>.txt`). It is an app of its own,
with a listing of its own: never upload it over [Lite's](../lite/listing.md).

| Field | Value |
|:--|:--|
| Bundle | `BarDotTimePremium-<version>.iq` |
| Address | [https://apps.garmin.com/apps/00be6d57-155a-4b91-951f-512f4f413db3](https://apps.garmin.com/apps/00be6d57-155a-4b91-951f-512f4f413db3), assigned by the store at the first upload |
| Type | Watch face |
| Title | `BarDot Premium` |
| Language | English |
| Description | [`description.txt`](description.txt), as it is |
| Category | *Geek*, as Lite. Of the others the store has for watch faces, *Simple*, *Digital* and *Stylish* would fit too |
| Keywords, tags | the store has no such field |
| Price | £1.99, as the store shows it in the United Kingdom. A price must be set at the first upload: a price given to an app that the store already has free takes it out of the store for another review |
| Permissions | none: `manifest-premium.xml` asks for none, so the store lists none and no text about them is needed |
| Collects user data | no, so no privacy policy is asked for |
| Needs a subscription, or an app on the phone | no |
| Website | `https://wkusnierczyk.github.io/garmin-bardot-time/`, the page of both editions, which the description links to as well: it must be [live](../../docs/development.md#the-pictures-and-the-product-page) before the store reviews the listing |
| Version | exactly `manifest-premium.xml`'s, without a `v` |

The pictures are in [`graphics/`](graphics), all drawn by `make graphics` and checked by `make check`:

| Field | File | What the store takes |
|:--|:--|:--|
| Cover | `BarDotTimePremiumCover.png` | 500 × 500, at most 300 KB |
| Hero | `BarDotTimePremiumHero.png` | 1440 × 720, and no other size |
| Screenshots, in this order | `BarDotTimePremium1.png` to `BarDotTimePremium5.png` | 200 × 275, as the screenshots of the other faces of the [collection](https://github.com/wkusnierczyk/garmin-apps) |

The cover shows 16:37, as Lite's does, with a gold star in the upper right corner, over the hours' second digit.

The hero shows five watches, four with the time at 12:34 and one with the list of the designs. From left to right:
Bristle, one line, Ice; Pennant, one line, Sun; Twig, one line, Leaf; Spanner, stacked at the largest size, Ember; and the
list. Sun, Leaf and Ember are three of the four themes that only Premium has.
[How it is made](../../docs/development.md#premiums-hero) says where that is set. The description's paragraph that starts
with *The picture at the top* says what the hero shows, and changes with it.

The screenshots show, on an epix Pro (Gen 2) 47 mm, five of the eleven designs that only Premium has, and
between them the three settings of the stacked time:

1. Twig, stacked, Meadow, the largest size;
2. Quill, one line, Orange;
3. Hook, stacked, Ice, in columns, coloured by column, the largest size;
4. Bristle, one line, Paper;
5. always-on: Tempo, one line, Dusk.

The limits are those in [Lite's listing](../lite/listing.md), whose form is the same.

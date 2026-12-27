#!/usr/bin/env python3
"""Draw the pictures of the store's listing, the README and the product page.

Every watch screen in them is tools/watch_screen.py's: the committed fonts, metrics and colours, put
together as the face does it, and the same pixels as the simulator shows (make prove-graphics). So after
a change of the face, running this again is all there is to do, and the check says when it is due.

  store/lite/graphics/
    BarDotTimeCover.png         500 x 500, a time, one row above the other: the phone app's list of faces
    BarDotTimeHero.png          1440 x 720, the top of the listing: the face, and how to read the digits
    BarDotTimeHero-small.png    the same at 900 x 450: the README's picture
    BarDotTime1.png to 5.png    200 x 275, the listing's screenshots, in the order of GALLERY
    BarDotTimeCapture.png       416 x 416, the screen alone, as installed
  store/premium/graphics/       the same for Premium, without the last one: BarDotTimePremiumCover.png with a gold star
                                in its corner, the screenshots of PREMIUM_GALLERY, and a hero of five watches, which
                                garmin-hero-generator makes of screens drawn here and of a capture (HERO_SCREENS)
  docs/img/                     not in Git LFS, whose files GitHub Pages does not serve
    screen-*.png                the screens alone, clear outside the glass: every design, layout and theme, Premium's own
                                too, Premium's settings of the stacked time, always-on, a rectangular watch, and
                                a 12-hour one with its am and pm bars in each of their places
    designs-premium.png         900 x 480, the time in each of Premium's own designs, with their names: the README's
    watch-1.webp to 5.webp      the listing's screenshots at twice their size, on a clear ground
    og-preview.jpg              1200 x 630, the page's link preview
    favicon-32.png, -180.png    Lite's launcher icon's drawing
  docs/digits.js                the digits' outlines as the 416 px fonts are drawn from them, with those fonts'
                                metrics, the small bars of am and pm, and Lite's themes: the page's clock is drawn from it
  docs/index.html               its drawings of the ten digits, and nothing else of it
  tools/graphics-pictures.json  two digests of each picture, for the check: of the pixels in the file, and of what
                                it was made from

The watches around the screens are the SDK's pictures of them, from its device definitions, so drawing
needs those. The check does without where they are missing (CI). It holds four things:

  - the pictures are of the face as it is: each is put together again with plain bodies for the watches, and that
    has the digest recorded when it was drawn;
  - nobody has changed them since: the pixels in each file have the digest recorded then. And where nothing is
    missing to draw a picture, it is drawn again and compared, but for Premium's hero: that is held to the digest of
    each screen it was made from, the generator's layout and the pinned versions, so the check never runs the generator;
  - what the page says by hand agrees with the face: the settings it offers, the number of watches, the captions;
  - the screens in them are what the watch draws: the code that draws, there and here, is what it was when the
    two were last compared in the simulator (tools/watch_screen.py, and make prove-graphics).

Pictures are made smaller in linear light. In always-on every second pixel is lit, and averaged otherwise
the digits would look darker than they are.

Usage:
  tools/make-graphics.py                    draw them all
  tools/make-graphics.py --check            compare them with what would be drawn, and hold the store's to its limits
  tools/make-graphics.py --prove IMAGE [PLATFORM]
                                            compare samples of the screens with the simulator's, in a container
  tools/make-graphics.py --devices DIR ...  where the SDK's device definitions are

Needs Pillow, the version tools/requirements.txt pins; drawing also uv's uvx, which gets the hero generator from PyPI the
first time; --prove Docker and garmin-graphics-generator.
"""
import argparse
import hashlib
import importlib.util
import io
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from typing import NamedTuple

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import launcher_icon                                                        # noqa: E402
import watch_screen as watch                                                # noqa: E402
from watch_screen import ROOT, fonts, screen                                # noqa: E402

STORE, PREMIUM_STORE = 'store/lite/graphics', 'store/premium/graphics'
IMG, DIGITS_JS = 'docs/img', 'docs/digits.js'
PAGE, PICTURES = 'docs/index.html', 'tools/graphics-pictures.json'
DEVICES = os.path.expanduser('~/Library/Application Support/Garmin/ConnectIQ/Devices')

# What the store takes, as its upload form has it for our other faces' listings (2026-12-24): the cover's size
# and weight, and the hero's size, for which it refuses any other. The screenshots are the size of theirs.
COVER, COVER_BYTES = (500, 500), 300 * 1000
HERO, HERO_SMALL = (1440, 720), (900, 450)
SHOT = (200, 275)
PREVIEW, PREVIEW_BYTES = (1200, 630), 1000 * 1000
SHEET = (900, 480)

BLACK, WHITE, ORANGE, GREY = (0, 0, 0), (255, 255, 255), launcher_icon.DOTS, (0x99, 0x99, 0x99)

# The listing's screenshots, in its order. The first is the face as installed.
GALLERY = (
    {},
    {'design': 'Abacus', 'layout': 'Stacked', 'theme': 'Ice', 'time': '10:56'},
    {'design': 'Notation', 'theme': 'Meadow', 'time': '09:27'},
    {'design': 'Cushion', 'layout': 'Stacked', 'theme': 'Paper', 'time': '07:48'},
    {'design': 'Bricks', 'theme': 'Dusk', 'time': '11:29', 'asleep': True},
)
# Premium's, each in a design of its own that Lite has not, and with its three settings of the stacked time among them.
PREMIUM_GALLERY = (
    {'design': 'Twig', 'layout': 'Stacked', 'theme': 'Meadow', 'time': '10:24', 'largest': True},
    {'design': 'Quill', 'time': '13:26'},
    {'design': 'Hook', 'layout': 'Stacked', 'theme': 'Ice', 'time': '17:59', 'by_column': True, 'columns': True, 'largest': True},
    {'design': 'Bristle', 'theme': 'Paper', 'time': '12:45'},
    {'design': 'Tempo', 'theme': 'Dusk', 'time': '21:43', 'asleep': True},
)

# The page's screens. Each choice is shown at the same time of day, with the others as installed.
SCREENS = {
    **{f'design-{name.lower()}': {'design': name} for name in watch.ALL_DESIGNS},
    'layout-stacked': {'layout': 'Stacked'},
    'stacked-by-column': {'layout': 'Stacked', 'by_column': True},
    'stacked-columns': {'layout': 'Stacked', 'columns': True},
    'stacked-largest': {'layout': 'Stacked', 'largest': True},
    **{f'theme-{name.lower()}': {'theme': name} for name in watch.ALL_THEMES if name != watch.INSTALLED['theme']},
    **{f'bars-{place.lower().replace(" ", "-")}': {'time': '19:05', 'bars': place} for place in watch.BARS},
    'always-on': {'asleep': True},
    'rectangle': {'size': watch.RECTANGLE},
    'rectangle-stacked': {'size': watch.RECTANGLE, 'design': 'Bricks', 'layout': 'Stacked', 'theme': 'Ice'},
}


# ------------------------------------------------------------------ light

TO_LIGHT = [((v / 255 + 0.055) / 1.055) ** 2.4 if v > 10 else v / 255 / 12.92 for v in range(256)]


def from_light(v):
    v = min(1.0, max(0.0, v))
    return round(255 * (1.055 * v ** (1 / 2.4) - 0.055 if v > 0.0031308 else 12.92 * v))


# Light in 1/4096 and back, both by tables: whole numbers, so that every machine gives the same pixels.
STEPS = 4096
TABLE = [from_light(i / STEPS) for i in range(STEPS + 1)]


def by_light(image, work):
    """The image with `work` done on each of its bands in linear light."""
    out = []
    for band in image.split():
        light = band.point([round(STEPS * v) for v in TO_LIGHT], 'I')
        done = work(light)
        out.append(Image.frombytes('L', done.size, bytes(
            TABLE[min(STEPS, max(0, round(v)))] for v in done.getdata())))
    return Image.merge(image.mode, out)


def shrink(image, size):
    """An RGB image made smaller."""
    return by_light(image, lambda light: light.convert('F').resize(size, Image.Resampling.LANCZOS))


def seen(image):
    """An always-on screen as the eye sees it: its lit and black pixels, one beside the other, as one shade."""
    return by_light(image, lambda light: light.convert('F').transform(
        light.size, Image.Transform.AFFINE, (1, 0, 0.5, 0, 1, 0.5), Image.Resampling.BILINEAR))


# ------------------------------------------------------------------ watches

class Watches:
    """The SDK's pictures of the watches, with a screen of ours in them."""

    def __init__(self, devices):
        self.devices, self.known = devices, {}

    def there(self):
        return all(os.path.isfile(os.path.join(self.devices, p, 'simulator.json')) for p in watch.PRODUCTS.values())

    def picture(self, size):
        """(the watch, its outline, where its screen is), by the device's definition."""
        if size not in self.known:
            home = os.path.join(self.devices, watch.PRODUCTS[size])
            with open(os.path.join(home, 'simulator.json'), encoding='utf-8') as f:
                definition = json.load(f)
            with Image.open(os.path.join(home, definition.get('image', f'{watch.PRODUCTS[size]}.png'))) as image:
                body = image.convert('RGBA')
            # Its ground is white and joined at the corners; the pixels at the outline are half white
            # themselves, so the outline is taken two pixels in, or it would shine on black.
            ground, mark = body.convert('RGB'), (255, 0, 255)
            for corner in ((0, 0), (body.width - 1, 0), (0, body.height - 1), (body.width - 1, body.height - 1)):
                if ground.getpixel(corner) != mark:
                    ImageDraw.floodfill(ground, corner, mark, thresh=8)
            outline = ImageChops.invert(Image.eval(ImageChops.difference(
                ground, Image.new('RGB', ground.size, mark)).convert('L'), lambda v: 0 if v else 255))
            outline = outline.filter(ImageFilter.MinFilter(5)).filter(ImageFilter.GaussianBlur(0.7))
            place = definition['display']['location']
            self.known[size] = body, outline, (place['x'], place['y'])
        return self.known[size]

    def mask(self, height, size=watch.ROUND):
        """The outline of the watch that wearing() draws, white on black."""
        outline = self.picture(size)[1]
        return shrink(Image.merge('RGB', (outline,) * 3), (round(outline.width * height / outline.height), height)).convert('L')

    def wearing(self, ground, height, size=watch.ROUND, **settings):
        """The watch `height` pixels high on a ground of one colour, with a screen."""
        body, outline, at = self.picture(size)
        shown = screen(size, **settings)
        if settings.get('asleep'):
            shown = seen(shown)
        worn = Image.new('RGBA', body.size, BLACK + (255,))
        worn.paste(shown, at)
        worn.alpha_composite(body)
        out = Image.new('RGB', body.size, ground)
        out.paste(worn.convert('RGB'), (0, 0), outline)
        return shrink(out, (round(body.width * height / body.height), height))


class Bodies(Watches):
    """Plain grey bodies in place of the SDK's pictures, of the same sizes: a digest's."""

    SIZES = {watch.ROUND: ((646, 887), (122, 238))}

    def __init__(self):
        super().__init__(None)

    def picture(self, size):
        (across, down), at = self.SIZES[size]
        body = Image.new('RGBA', (across, down), GREY + (255,))
        body.paste((0, 0, 0, 0), (*at, at[0] + size[1], at[1] + size[2]))
        return body, Image.new('L', (across, down), 255), at


# ------------------------------------------------------------------ digits larger than any font of the watch

GEOMETRY = json.loads(watch.source('design/geometry.json'))['designs']


class Digits:
    """A design's ten digits at a height in pixels, drawn as tools/make-fonts.py draws the fonts."""

    def __init__(self, design, height):
        slug = design.lower()
        _, self.parts, self.m, _, _ = fonts.measure(GEOMETRY[slug], fonts.DESIGNS[slug], height / fonts.HIGH)

    def width(self, digit):
        return self.m[fonts.WIDTHS + digit]

    def middle(self, digit):
        """Where its bar is, or without one its dots: their middle, from the digit's left edge."""
        x0, _, x1, _ = fonts.box([p for e, polygons in self.parts[digit] for p in polygons
                                  if e['role'] == 'bar' or digit in (0, 8)])
        return (x0 + x1) / 2

    def draw(self, image, digit, at, bar, dot):
        """One digit, its top left at `at`, its bar in one colour and its dots in another."""
        for role, colour in (('bar', bar), ('dot', dot)):
            parts = [(e, p) for e, p in self.parts[digit] if e['role'] == role]
            if parts:
                image.paste(colour, at, fonts.coverage(parts, self.width(digit), self.m[fonts.HEIGHT]))

    def time(self, image, time, layout, middle, first=WHITE, second=ORANGE):
        """A time in the face's colours and spacing, centred at `middle`; returns each digit's (left, width)."""
        w, h = 4 * image.width, 4 * image.height            # any screen that is large enough
        shown = watch.digits(time)
        out = []
        for digit, colour, (x, y) in zip(shown, (first, first, second, second),
                                         fonts.place(layout, ('rectangle', w, h), self.m, shown)):
            x, y = x - w // 2 + middle[0], y - h // 2 + middle[1]
            self.draw(image, digit, (x, y), colour, colour)
            out.append((x, y, self.width(digit)))
        return out


def write(image, text, middle, size, colour):
    """Text centred at `middle`, in the typeface Pillow carries (Aileron, CC0)."""
    ImageDraw.Draw(image).text(middle, text, fill=colour, font=ImageFont.load_default(size), anchor='mm')


def alphabet(image, digits, columns, box, numerals, colours, order='0123456789'):
    """The ten digits in rows, evenly spaced over a box, each with its numeral under it. `colours` are each row's:
    its bars' and its dots'."""
    x0, y0, x1, y1 = box
    rows = -(-len(order) // columns)
    high = digits.m[fonts.HEIGHT]
    for i, c in enumerate(order):
        x = x0 + (x1 - x0) * (2 * (i % columns) + 1) // (2 * columns)
        y = y0 + ((y1 - y0) - high - 2 * numerals) * (i // columns) // max(1, rows - 1)
        digits.draw(image, int(c), (x - digits.width(int(c)) // 2, y), *colours[i // columns])
        write(image, c, (x, y + high + round(1.35 * numerals)), numerals, GREY)


# ------------------------------------------------------------------ the pictures

def hero_reading(watches, size, colours=((WHITE, WHITE), (ORANGE, ORANGE))):
    """The face as installed, and beside it the ten digits with their numerals, each in one of the face's two
    colours, as on the watch."""
    w, h = size
    image = Image.new('RGB', size, BLACK)
    worn = watches.wearing(BLACK, round(0.94 * h))
    image.paste(worn, (round(0.05 * w), (h - worn.height) // 2))
    alphabet(image, Digits('Hourglass', round(0.205 * h)), 5,
             (round(0.43 * w), round(0.165 * h), round(0.97 * w), round(0.86 * h)), round(0.056 * h), colours)
    return image


def hero_time(watches, size):
    """12:34 across the whole picture, with its numerals."""
    w, h = size
    image = Image.new('RGB', size, BLACK)
    digits = Digits('Hourglass', round(0.52 * h))
    for (x, _, wide), c in zip(digits.time(image, '12:34', 'Line', (w // 2, round(0.43 * h))), '1234'):
        write(image, c, (x + wide // 2, round(0.83 * h)), round(0.09 * h), GREY)
    return image


def hero_designs(watches, size):
    """The five designs, each in another theme, on five watches."""
    w, h = size
    image = Image.new('RGB', size, BLACK)
    worn = (({'design': 'Abacus', 'theme': 'Meadow', 'time': '10:56'}, 0.13, 0.58),
            ({'design': 'Cushion', 'theme': 'Dusk', 'time': '07:48'}, 0.87, 0.58),
            ({'design': 'Notation', 'theme': 'Ice', 'layout': 'Stacked', 'time': '09:27'}, 0.30, 0.76),
            ({'design': 'Bricks', 'theme': 'Paper', 'layout': 'Stacked', 'time': '08:35'}, 0.70, 0.76),
            ({}, 0.50, 0.96))
    for settings, x, high in worn:
        one = watches.wearing(BLACK, round(high * h), **settings)
        image.paste(one, (round(x * w) - one.width // 2, (h - one.height) // 2), watches.mask(one.height))
    return image


# The covers' colours: the ground, the bars (or the hours) and the dots (or the minutes). Garmin's guidelines for the
# store advise against a black ground (https://developer.garmin.com/brand-guidelines/connect-iq/, 2026-12-24).
ON_BLACK, ON_ORANGE, ON_WHITE = (BLACK, WHITE, ORANGE), (ORANGE, WHITE, BLACK), (WHITE, BLACK, ORANGE)


def cover_icon(size, ground, bars, dots):
    """The launcher icon's drawing."""
    image = Image.new('RGB', size, ground)
    for left, top, width, height, radius, colour in launcher_icon.layout(size[0]):
        image.paste(bars if colour == launcher_icon.STEM else dots, (left, top),
                    launcher_icon.coverage(width, height, radius))
    return image


def load_premium_icon():
    """premium/tools/launcher_icon.py, by its path: it has the name of Lite's."""
    spec = importlib.util.spec_from_file_location('premium_launcher_icon', os.path.join(ROOT, 'premium/tools/launcher_icon.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def cover_time(size, ground, hours, minutes):
    """A time, one row above the other, in the face's two colours."""
    image = Image.new('RGB', size, ground)
    Digits('Hourglass', round(0.36 * size[1])).time(image, '16:37', 'Stacked', (size[0] // 2, size[1] // 2), hours, minutes)
    return image


# The mark of Premium on the cover: the star is as large and in the same place as on Premium's icon, on a black disc
# this many times its radius. The gold and the disc are those of our other faces' covers; the icon's gold is another,
# one of the 64 colours of a MIP screen.
COVER_GOLD, COVER_DISC = (0xFF, 0xC4, 0x2E), 1.12


def cover_premium(size):
    """Lite's cover of the time with that star over its upper right corner: it hides most of the hours' second digit."""
    image, icon = cover_time(size, *ON_BLACK), load_premium_icon()
    (x, tip), radius = icon.corners(size[0])[0], size[0] * icon.RADIUS
    disc = math.ceil(COVER_DISC * radius)               # rounded down, it leaves a speck of the 6's lowest dot
    image.paste(BLACK, (round(x) - disc, round(tip + radius) - disc), launcher_icon.coverage(2 * disc, 2 * disc, disc))
    image.paste(COVER_GOLD, (0, 0), icon.star(size[0]))
    return image


def cover_keypad(size, ground, bars, dots):
    """1 to 9 where a telephone has them."""
    image, digits = Image.new('RGB', size, ground), Digits('Hourglass', round(0.21 * size[1]))
    for d in range(1, 10):
        x, y = size[0] * (0.21 + 0.29 * ((d - 1) % 3)), size[1] * (0.21 + 0.29 * ((d - 1) // 3))
        digits.draw(image, d, (round(x - digits.middle(d)), round(y - digits.m[fonts.HEIGHT] / 2)), bars, dots)
    return image


def preview(watches, size):
    """The link preview: the time, what it reads, and the face's name."""
    w, h = size
    image = Image.new('RGB', size, BLACK)
    digits = Digits('Hourglass', round(0.40 * h))
    for (x, _, wide), c in zip(digits.time(image, '12:34', 'Line', (w // 2, round(0.36 * h))), '1234'):
        write(image, c, (x + wide // 2, round(0.655 * h)), round(0.07 * h), GREY)
    write(image, 'BarDot Time', (w // 2, round(0.845 * h)), round(0.105 * h), WHITE)
    return image


# Lite's heroes and the covers to choose from (--proposals), and the ones in place. To change one: its name here,
# make graphics, and for the hero the README's text for it and the sentence in store/lite/description.txt that
# says the picture shows all ten digits.
HEROES = {
    'The digits': hero_reading,
    'The digits, bars and dots apart': lambda w, size: hero_reading(w, size, ((WHITE, ORANGE),) * 2),
    'The time': hero_time,
    'The designs': hero_designs,
}
COVERS = {f'{name}, on {ground}': lambda size, d=drawn, c=colours: d(size, *c)
          for name, drawn in (('The icon', cover_icon), ('The time', cover_time), ('The digits', cover_keypad))
          for ground, colours in (('black', ON_BLACK), ('orange', ON_ORANGE), ('white', ON_WHITE))}
HERO_IN_PLACE, COVER_IN_PLACE = 'The digits', 'The time, on black'


# ------------------------------------------------------------------ Premium's hero

# Watches side by side, by garmin-hero-generator, which has the pictures of the watches and the light on them. It is
# run by uv's uvx, pinned with the two packages its pixels depend on, so that the same screens give the same picture.
# Another version is a change of the picture: look at it.
GENERATOR = ('garmin-hero-generator==0.2.1', 'pillow==13.0.0', 'numpy==2.5.5')
# The capture of the list of the designs on the watch, the one screen that is not drawn here (docs/development.md says
# how it is taken), and the designs it shows.
DESIGN_LIST, LISTED = 'store/premium/captures/design-list.png', ('Brush', 'Hook', 'Nib')
# The generator's layout, and what is on its watches from left to right: a screen's settings, or that capture. To change
# one: here, make graphics, and what store/premium/description.txt, its listing.md and the README's text for it say.
HERO_LAYOUT = '5d-black'
HERO_SCREENS = (
    {'design': 'Bristle', 'theme': 'Ice'},
    {'design': 'Pennant', 'theme': 'Sun'},
    {'design': 'Twig', 'theme': 'Leaf'},
    {'design': 'Spanner', 'layout': 'Stacked', 'theme': 'Ember', 'largest': True},
    DESIGN_LIST,
)


def capture(path):
    """A capture of the watch's screen: refused unless it is of the pictures' watch, and black outside its glass."""
    with Image.open(os.path.join(ROOT, path)) as held:
        image = held.convert('RGB')
    if image.size != watch.ROUND[1:]:
        raise ValueError(f'{path} is {image.width} x {image.height}, not {watch.ROUND[1]} x {watch.ROUND[2]}')
    if ImageChops.multiply(image, Image.merge('RGB', (ImageChops.invert(watch.glass(watch.ROUND)),) * 3)).getbbox():
        raise ValueError(f'{path} is not black outside the round glass')
    return image


def hero_screens():
    return [capture(shown) if isinstance(shown, str) else screen(**shown) for shown in HERO_SCREENS]


def hero_inputs():
    """All that the hero is made from, for the check, which does not make it again."""
    return {'generator': list(GENERATOR), 'layout': HERO_LAYOUT, 'screens': [digest(shown) for shown in hero_screens()]}


def hero_generated(watches):
    """The hero, by the generator. Needs uvx, and the network the first time."""
    with tempfile.TemporaryDirectory() as work:
        faces, out = [], os.path.join(work, 'hero.png')
        for i, shown in enumerate(hero_screens(), 1):
            faces.append(os.path.join(work, f'{i}.png'))
            shown.save(faces[-1])
        tool, *needs = GENERATOR
        run = subprocess.run(['uvx', '--from', tool, *(word for need in needs for word in ('--with', need)), 'ghg', 'generate',
                              '--layout', HERO_LAYOUT, '--size', '{}x{}'.format(*HERO), '--faces', *faces, '-o', out],
                             capture_output=True, text=True, check=False)
        if run.returncode:
            sys.exit(f'{tool} failed:\n{run.stderr.strip()}')
        with Image.open(out) as image:
            return image.convert('RGB')


class Listing(NamedTuple):
    """An edition's pictures in the store: what their files' names start with, and what they show. No hero if the
    generator makes it."""
    name: str
    cover: object
    hero: object
    gallery: tuple


LISTINGS = (
    Listing(f'{STORE}/BarDotTime', COVERS[COVER_IN_PLACE], HEROES[HERO_IN_PLACE], GALLERY),
    Listing(f'{PREMIUM_STORE}/BarDotTimePremium', cover_premium, None, PREMIUM_GALLERY),
)


def shot(watches, settings):
    """A screenshot of the listing: the watch on white, in the middle of the size the store has."""
    image = Image.new('RGB', SHOT, WHITE)
    worn = watches.wearing(WHITE, SHOT[1], **settings)
    image.paste(worn, ((SHOT[0] - worn.width) // 2, 0))
    return image


def page_watch(watches, settings):
    """The same at twice the size, clear around the watch, for either of the page's grounds."""
    worn = watches.wearing(BLACK, 2 * SHOT[1], **settings)
    worn.putalpha(watches.mask(worn.height))
    return worn


def page_screen(watches, settings):
    shown = screen(**settings)
    if settings.get('asleep'):
        shown = seen(shown)
    shown.putalpha(watch.glass(settings.get('size', watch.ROUND)))
    return shown


def alike(a, b):
    return [len(p) for p in a] == [len(p) for p in b] and all(
        max(abs(ax - bx), abs(ay - by)) < 0.05 for p, q in zip(a, b) for (ax, ay), (bx, by) in zip(p, q))


def sheet(size, columns=4):
    """12:34 in each of Premium's own designs, in rows, with their names. They keep the sizes they have beside one another
    on the watch, where each is as wide as the screen lets it be, and are as large as the rows and the columns take."""
    image, names = Image.new('RGB', size, BLACK), watch.MORE_DESIGNS
    left, top = round(0.02 * size[0]), round(0.02 * size[1])
    across, down = (size[0] - 2 * left) / columns, (size[1] - 2 * top) / -(-len(names) // columns)
    metrics = [watch.committed(watch.ROUND, watch.PREMIUM)[name].m for name in names]
    widest = max(fonts.width_in_line(m, watch.digits('12:34')) / fonts.SUBPIXELS for m in metrics)
    share = min(0.88 * across / widest, 0.70 * down / max(m[fonts.HEIGHT] for m in metrics))
    for i, (name, m) in enumerate(zip(names, metrics)):
        x, y = round(left + across * (i % columns + 0.5)), top + down * (i // columns)
        Digits(name, round(share * m[fonts.HEIGHT])).time(image, '12:34', 'Line', (x, round(y + 0.40 * down)))
        write(image, name, (x, round(y + 0.87 * down)), round(0.14 * down), GREY)
    return image


def outlines(names=watch.DESIGNS):
    """The outlines of the digits, as the 416 px fonts are drawn from them: per design its metrics, its shapes as
    SVG paths, each digit's parts as [shape, x, y, whether it is a dot], and the small bar of am and pm as a path."""
    committed = {name: font.m for name, font in watch.committed(watch.ROUND, watch.LITE).items()}
    designs = {}
    for name in names:
        slug = name.lower()
        k = fonts.size(GEOMETRY[slug], fonts.DESIGNS[slug], watch.ROUND)
        _, parts, m, _, _ = fonts.measure(GEOMETRY[slug], fonts.DESIGNS[slug], k)
        if m != committed[name][:len(m)]:
            sys.exit(f'{name}: the outlines are not those of the committed font')
        shapes, drawn = [], []          # every bar, and every dot, is one shape but for a hundredth of a pixel
        for digit in parts:
            placed = []
            for element, polygons in digit:
                x0, y0, _, _ = fonts.box(polygons)
                shape = [[(x - x0, y - y0) for x, y in p] for p in polygons]
                like = (i for i, s in enumerate(shapes) if alike(s, shape))
                at = next(like, len(shapes))
                if at == len(shapes):
                    shapes.append(shape)
                placed.append([at, round(x0, 2), round(y0, 2), int(element['role'] == 'dot')])
            drawn.append(placed)
        shapes.append(fonts.small_bar(GEOMETRY[slug], m[fonts.HEIGHT])[0][0][1])
        shapes = [''.join('M' + ' '.join(f'{x:.2f},{y:.2f}' for x, y in p) + 'z' for p in s) for s in shapes]
        shapes = [re.sub(r'(\.\d*?)0+(?=[ ,z])', r'\1', s).replace('.,', ',').replace('. ', ' ').replace('.z', 'z') for s in shapes]
        designs[name] = {'metrics': committed[name], 'shapes': shapes[:-1], 'digits': drawn, 'mark': shapes[-1]}
    return designs


def page(text):
    """The product page with its drawings of the ten digits, which it must have without its script too: in each
    <svg data-digit="N">, digit N in the design as installed; in <svg data-digit="shapes">, the shapes they are put together from."""
    design = watch.INSTALLED['design']
    face = outlines((design,))[design]
    within = {'shapes': ''.join(f'<path id="shape-{i}" d="{s}"/>' for i, s in enumerate(face['shapes']))}
    top = face['metrics'][fonts.HEIGHT] / 2 - 44    # the digit in the middle of a box 88 high
    for digit, parts in enumerate(face['digits']):
        within[str(digit)] = ''.join(f'<use href="#shape-{shape}" x="{x:g}" y="{y:g}" class="{"dot" if dot else "bar"}"/>'
                                     for shape, x, y, dot in parts)
        left = face['metrics'][fonts.WIDTHS + digit] / 2 - 48
        text = re.sub(rf'(<svg data-digit="{digit}" viewBox=")[^"]*', rf'\g<1>{left:g} {top:g} 96 88', text)
    for name, drawing in within.items():
        text, n = re.subn(rf'(<svg data-digit="{name}"[^>]*>).*?(</svg>)', lambda m, d=drawing: m[1] + d + m[2], text,
                          flags=re.S)
        if n != 1:
            sys.exit(f'{PAGE} must have one <svg data-digit="{name}">')
    return text


def digits_js():
    """The outlines, the metrics and the themes, for the page's clock."""
    designs = outlines()
    colours = lambda row: [f'#{c:06X}' for c in row]
    lines = [f'  {json.dumps(n)}: {json.dumps(d, separators=(",", ":"))}' for n, d in designs.items()]
    return ('// Written by tools/make-graphics.py (make graphics): do not edit.\n'
            '// The face on a 416 px screen: the outlines its fonts are drawn from, a digit as [shape, x, y, whether\n'
            '// it is a dot], the metrics the digits are placed by (source/utils/Layout.mc), how much lower the\n'
            '// simulator draws them, the settings on a fresh install, the themes (hours, minutes, background) and the\n'
            '// colours that always-on changes. And for a 12-hour watch the small bar that says am or pm, whose numbers\n'
            '// are the last of the metrics (source/utils/Marks.mc), and its two greys, on black and on white.\n'
            'const BARDOT = {\n'
            f'"drop": {watch.DROP},\n'
            f'"installed": {json.dumps(watch.INSTALLED)},\n'
            f'"themes": {json.dumps({n: colours(row) for n, row in watch.THEMES.items()})},\n'
            f'"onBlack": {json.dumps(dict(colours(pair) for pair in watch.ON_BLACK.items()))},\n'
            f'"unlit": {json.dumps(colours(watch.UNLIT))},\n'
            '"designs": {\n' + ',\n'.join(lines) + '\n}};\n')


def store_address(edition):
    """The address of an edition's listing in the store, from its listing.md."""
    return re.search(r'^\| Address \| \[(https://apps\.garmin\.com/apps/[\w-]+)\]\(\1\)', watch.source(f'store/{edition}/listing.md'),
                     re.M).group(1)


def facts(text):
    """What the page says by hand that the face, the manifest or the pictures do not bear out, one line each."""
    out = []
    strings = dict(re.findall(r'<string id="(\w+)">([^<]*)<', watch.source('resources/strings/strings.xml')
                              + watch.source('premium/resources-base/strings/strings.xml')))
    offered = {'design': watch.DESIGNS, 'layout': watch.LAYOUTS, 'theme': tuple(watch.THEMES)}
    inputs = re.findall(r'<input type="radio" name="(\w+)" value="([^"]*)"( checked)?>([^<]*)<', text)
    for setting, values in offered.items():
        shown = {value: label for name, value, _, label in inputs if name == setting}
        there = {value: strings.get(setting.capitalize() + value) for value in values}
        if shown != there:
            out.append(f'the choices of the {setting} are {shown}, not {there}')
        checked = [value for name, value, on, _ in inputs if name == setting and on]
        if checked != [watch.INSTALLED[setting]]:
            out.append(f'the {setting} chosen at first is {checked}, not {watch.INSTALLED[setting]}')
    numbers = ('no', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve')
    more, themes = numbers[len(watch.MORE_DESIGNS)], [name for name in watch.ALL_THEMES if name not in watch.THEMES]
    said = '{} designs, {} layouts, {} colour themes'.format(*(numbers[len(v)] for v in offered.values())).capitalize()
    said += f'; in Premium, {len(watch.ALL_DESIGNS)} designs and {len(watch.ALL_THEMES)} themes'
    if text.count(said) != 2:
        out.append(f'its two descriptions must say "{said}"')
    for phrase in (f'<h2 id="more-h">{more.capitalize()} more designs', f'{more} more designs</a>, {len(watch.ALL_DESIGNS)} in all',
                   f'<h3 id="themes-h">{numbers[len(themes)].capitalize()} more themes', f'{numbers[len(themes)]} more themes</a>'):
        if phrase not in text:
            out.append(f'of Premium it must say "{phrase}"')
    for setting, own in (('design', watch.MORE_DESIGNS), ('theme', themes)):
        shown = re.findall(rf'src="img/screen-{setting}-(\w+)\.png"[^>]*><figcaption><b>([^<]*)</b>', text)
        there = [(name.lower(), strings.get(setting.capitalize() + name)) for name in own]
        if shown != there:
            out.append(f'the {setting}s shown as Premium\'s are {shown}, not {there}')
    # The places of a 12-hour watch's am and pm bars, each with its picture, and named among what Premium has.
    shown = re.findall(r'src="img/screen-bars-([\w-]+)\.png"[^>]*><figcaption><b>([^<]*)</b>', text)
    there = [(place.lower().replace(' ', '-'), strings.get('AmPmBars' + place.title().replace(' ', ''))) for place in watch.BARS]
    if shown != there:
        out.append(f'the places of the am and pm bars shown are {shown}, not {there}')
    if '<li><a href="#bars-h">' not in text:
        out.append('under Editions, Premium must have the setting of the am and pm bars')
    # The links to the store: Lite's then Premium's in the header, and under Editions each edition's own.
    listed = {name: store_address(name) for name in ('lite', 'premium')}
    for place, part, there in (('in the header', r'<div class="cta">(.*?)</div>', [*listed.values()]),
                               *((f'under Editions, for {name},', rf'<article class="edition" aria-labelledby="{name}-h">(.*?)</article>',
                                  [address]) for name, address in listed.items())):
        found = re.search(part, text, re.S)
        shown = re.findall(r'href="(https://apps\.garmin\.com/[^"]*)"', found.group(1)) if found else []
        if shown != there:
            out.append(f'{place} the links to the store are {shown}, not {there}')
    products = len(set(re.findall(r'<iq:product id="(\w+)"', watch.source('manifest.xml'))))
    if f'<h2 id="watches-h">{products} watches' not in text:
        out.append(f'the heading must say {products} watches, as manifest.xml has')
    captions = re.findall(r'src="img/watch-(\d+)\.webp"[^>]*><figcaption><b>([^<]*)</b>([^<]*)<', text)
    if [int(i) for i, _, _ in captions] != list(range(1, len(GALLERY) + 1)):
        out.append(f'it must show watch-1.webp to watch-{len(GALLERY)}.webp in order, each with its caption')
    for (i, title, rest), settings in zip(captions, GALLERY):
        look = {**watch.INSTALLED, **settings}
        names = {look['design'], strings['Layout' + look['layout']], look['theme'],
                 *(('Always-on',) if look.get('asleep') else ())}
        missing = [name for name in sorted(names) if name.lower() not in f'{title}, {rest}'.lower()]
        if missing or ('as installed' in rest) != (look.items() <= {**watch.INSTALLED}.items()):
            out.append(f'the caption of watch-{i}.webp must say {", ".join(missing) or "as installed, if it is and only then"}')
    return out


def unshown(files):
    """The pictures that the page and the Markdown pages ask for, and nothing here draws."""
    out = []
    pages = [PAGE, 'README.md'] + sorted(f'docs/{n}' for n in os.listdir(os.path.join(ROOT, 'docs')) if n.endswith('.md'))
    for path in pages:
        for link in re.findall(r'["(]((?:(?:docs/)?img|store/\w+/graphics)/[^")]+)[")]', watch.source(path)):
            full = f'docs/{link}' if link.startswith('img/') else link
            if full not in files:
                out.append(f'{path} shows {link}, which nothing draws')
    return out


# ------------------------------------------------------------------ the files

class Picture(NamedTuple):
    """How to draw a picture, given the watches; its size; whether it has a watch; and if another tool makes it, what it is
    made from, which is then compared in its place."""
    make: object
    size: tuple
    worn: bool
    inputs: object = None

    def made_of(self):
        """What is recorded beside the picture's own digest: another as soon as the picture would be."""
        return self.inputs() if self.inputs else digest(self.make(Bodies()))


def committed_hero(name):
    """The hero as it is in its file, so that the small one can be compared without making the large one."""
    with Image.open(os.path.join(ROOT, f'{name}Hero.png')) as held:
        return held.convert('RGB')


def pictures():
    """Every picture: {its path: a Picture}, in the order they are drawn."""
    out = {}
    for name, cover, hero, gallery in LISTINGS:
        out[f'{name}Cover.png'] = (lambda w, c=cover: c(COVER), COVER, False)
        if hero:
            out[f'{name}Hero.png'] = (lambda w, d=hero: d(w, HERO), HERO, True)
            out[f'{name}Hero-small.png'] = (lambda w, d=hero: shrink(d(w, HERO), HERO_SMALL), HERO_SMALL, True)
        else:
            out[f'{name}Hero.png'] = (hero_generated, HERO, True, hero_inputs)
            out[f'{name}Hero-small.png'] = (lambda w, n=name: shrink(committed_hero(n), HERO_SMALL), HERO_SMALL, False)
        for i, settings in enumerate(gallery, 1):
            out[f'{name}{i}.png'] = (lambda w, s=settings: shot(w, s), SHOT, True)
    out[f'{STORE}/BarDotTimeCapture.png'] = (lambda w: screen(), watch.ROUND[1:], False)
    out[f'{IMG}/og-preview.jpg'] = (lambda w: preview(w, PREVIEW), PREVIEW, False)
    out[f'{IMG}/designs-premium.png'] = (lambda w: sheet(SHEET), SHEET, False)
    for i, settings in enumerate(GALLERY, 1):
        out[f'{IMG}/watch-{i}.webp'] = (lambda w, s=settings: page_watch(w, s), (401, 550), True)
    for name, settings in SCREENS.items():
        out[f'{IMG}/screen-{name}.png'] = (lambda w, s=settings: page_screen(w, s),
                                           settings.get('size', watch.ROUND)[1:], False)
    for size in (32, 180):
        out[f'{IMG}/favicon-{size}.png'] = (lambda w, n=size: launcher_icon.render(n), (size, size), False)
    return {path: Picture(*how) for path, how in out.items()}


def digest(image):
    return hashlib.sha256(f'{image.mode} {image.size}'.encode() + image.tobytes()).hexdigest()


def encoded(path, image):
    """The file's bytes. The kinds with loss are only the page's."""
    options = {'.png': {'format': 'PNG', 'optimize': True}, '.jpg': {'format': 'JPEG', 'quality': 90, 'subsampling': 0},
               '.webp': {'format': 'WEBP', 'quality': 88, 'method': 6}}[os.path.splitext(path)[1]]
    out = io.BytesIO()
    image.save(out, **options)
    return out.getvalue()


def recorded():
    """PICTURES: {a picture's path: {'pixels': the digest of what is in the file, 'made of': of what it is made of}}."""
    try:
        with open(os.path.join(ROOT, PICTURES), encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def differs(path, held, image):
    """What is wrong with the picture in the file, against the one just drawn; None if nothing."""
    if path.endswith('.png'):
        return None if held.mode == image.mode and held.tobytes() == image.tobytes() else 'its pixels are not what would be drawn'
    with Image.open(io.BytesIO(encoded(path, image))) as fresh:
        difference = ImageChops.difference(held.convert('RGBA'), fresh.convert('RGBA'))
    # Another build of the encoder may round otherwise, by a level or two.
    return None if max(high for _, high in difference.getextrema()) <= 8 else 'it is not what would be drawn'


def changed_inputs(picture, before):
    """For a picture that another tool makes, which of the things it is made from are others now."""
    if picture.inputs is None or not isinstance(before, dict):
        return ''
    names = []
    for name, value in picture.made_of().items():
        if name == 'screens' and len(value) == len(before.get(name, ())):
            names += [f'watch {i}' for i, (a, b) in enumerate(zip(value, before[name]), 1) if a != b]
        elif value != before.get(name):
            names.append(f'the {name}')
    return f": {', '.join(names)}"


def limits(path):
    """What the store, or a site that shows the link preview, would refuse; None if nothing."""
    weight = os.path.getsize(os.path.join(ROOT, path))
    most = COVER_BYTES if path.endswith('Cover.png') else PREVIEW_BYTES if path.endswith('og-preview.jpg') else None
    return f'it weighs {weight} bytes, over {most}' if most and weight > most else None


def unknown(files):
    """The files beside ours that nothing here draws: left over, or dropped in by hand."""
    out = []
    for home in (STORE, PREMIUM_STORE, IMG):
        for name in sorted(os.listdir(os.path.join(ROOT, home))) if os.path.isdir(os.path.join(ROOT, home)) else ():
            if f'{home}/{name}' not in files and not name.startswith('.'):
                out.append(f'{home}/{name}')
    return out


def draw(devices):
    watches, files = Watches(devices), pictures()
    if not watches.there():
        sys.exit(f'No definitions of {" and ".join(watch.PRODUCTS.values())} in "{devices}":\n'
                 'download them in the SDK manager, or name their directory with CIQ_HOME.')
    if not shutil.which('uvx'):
        sys.exit(f"No uvx: Premium's hero is made by {GENERATOR[0]}, which uv's uvx runs. Install uv.")
    record = {}
    for path, picture in files.items():
        image, size = picture.make(watches), picture.size
        if image.size != size:
            sys.exit(f'{path} came out {image.size[0]} x {image.size[1]}, not {size[0]} x {size[1]}')
        full = os.path.join(ROOT, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, 'wb') as f:
            f.write(encoded(path, image))
        with Image.open(full) as held:
            record[path] = {'pixels': digest(held), 'made of': picture.made_of()}
        print(f'  {path}, {os.path.getsize(full) / 1000:.0f} KB')
    for path, text in ((DIGITS_JS, digits_js()), (PAGE, page(watch.source(PAGE))),
                       (PICTURES, json.dumps(record, indent=2) + '\n')):
        with open(os.path.join(ROOT, path), 'w', encoding='utf-8') as f:
            f.write(text)
        print(f'  {path}')
    for path in unknown(files):
        print(f'  {path} is not drawn here: remove it')


def check(devices):
    watches, files, record, wrong = Watches(devices), pictures(), recorded(), 0
    there = watches.there()
    for path, picture in files.items():
        problem, size = None, picture.size
        try:
            with Image.open(os.path.join(ROOT, path)) as held:
                held.load()
            if held.size != size:
                problem = f'it is {held.width} x {held.height}, not {size[0]} x {size[1]}'
            elif digest(held) != record.get(path, {}).get('pixels'):
                problem = f'its pixels are not those that were drawn, by {PICTURES}'
            elif picture.made_of() != record[path]['made of']:
                problem = 'it is not of the face as it is now' + changed_inputs(picture, record[path]['made of'])
            elif picture.inputs is None and (there or not picture.worn):
                problem = differs(path, held, picture.make(watches))
            problem = problem or limits(path)
        except (OSError, ValueError) as error:          # missing, or a Git LFS pointer
            problem = f'it cannot be read ({type(error).__name__})' + f': {error}' * (type(error) is ValueError)
        print(f"  {'FAIL' if problem else 'OK  '}  {path}" + (f': {problem}' if problem else ''))
        wrong += bool(problem)
    for path in unknown(files):
        print(f'  FAIL  {path}: nothing draws it')
        wrong += 1
    for path, write_out in ((DIGITS_JS, lambda held: digits_js()), (PAGE, page)):
        try:
            held = watch.source(path)
            same = held == write_out(held)
        except OSError:
            same = False
        print(f"  {'OK  ' if same else 'FAIL'}  {path}" + ('' if same else ': its digits are not what would be written'))
        wrong += not same
    mistakes = [f'{PAGE}: {line}' for line in facts(watch.source(PAGE))] + unshown(files)
    for line in mistakes:
        print(f'  FAIL  {line}')
    if not there:
        print('  No device definitions here: the pictures with a watch were checked by their digests.')
    changed = watch.unproved()
    print(f"  {'FAIL' if changed else 'OK  '}  {watch.PROOF}" + ''.join(f'\n          {name}' for name in changed))
    if wrong:
        print(f'\n{wrong} PROBLEM(S): run make graphics, and look at the pictures')
    if changed:
        print('\nThe code above has changed since the pictures were last seen to show what the watch draws. If it draws\n'
              'otherwise now, change tools/watch_screen.py with it, and place() in docs/index.html. Then run make\n'
              'prove-graphics, which compares the two in the simulator and records it, and make graphics.')
    if mistakes:
        print(f'\n{len(mistakes)} PROBLEM(S) in what the pages say: change them by hand')
    if wrong or changed or mistakes:
        sys.exit(1)


def proposals(watches, out):
    """Lite's heroes and the covers to choose from, on one sheet, the covers as a list shows them too, on a light
    and on a dark page."""
    named = lambda name, chosen: name + ', in place' * (name == chosen)
    sheet = Image.new('RGB', (1880, 1090 + 3 * 400), (0x50, 0x50, 0x50))
    for i, (name, hero) in enumerate(HEROES.items()):
        x, y = 20 + 920 * (i % 2), 60 + 530 * (i // 2)
        write(sheet, f'Hero {i + 1}: {named(name, HERO_IN_PLACE)}', (x + 450, y - 25), 30, WHITE)
        sheet.paste(shrink(hero(watches, HERO), HERO_SMALL), (x, y))
    for i, (name, cover) in enumerate(COVERS.items()):
        x, y = 20 + 613 * (i % 3), 1140 + 400 * (i // 3)
        write(sheet, f'Cover {i + 1}: {named(name, COVER_IN_PLACE)}', (x + 303, y - 25), 30, WHITE)
        drawn = cover(COVER)
        sheet.paste(shrink(drawn, (320, 320)), (x, y))
        for j, ground in enumerate((WHITE, (0x1C, 0x1C, 0x1E))):
            page = Image.new('RGB', (275, 160), ground)
            page.paste(shrink(drawn, (120, 120)), (20, 20))
            page.paste(shrink(drawn, (60, 60)), (170, 50))
            sheet.paste(page, (x + 325, y + 160 * j))
    sheet.save(out)


def main():
    parser = argparse.ArgumentParser(description='Draw the pictures of the store, the README and the page.')
    parser.add_argument('--devices', default=DEVICES, help="the SDK's device definitions")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--check', action='store_true', help='compare, and draw nothing')
    mode.add_argument('--prove', nargs='+', metavar=('IMAGE', 'PLATFORM'), help='compare with the simulator')
    mode.add_argument('--proposals', metavar='FILE', help="Lite's heroes and covers to choose from, on one sheet")
    arguments = parser.parse_args()
    if arguments.prove:
        sys.exit(0 if watch.prove(*arguments.prove[:2]) else 1)
    if arguments.proposals:
        proposals(Watches(arguments.devices), arguments.proposals)
    elif arguments.check:
        check(arguments.devices)
    else:
        draw(arguments.devices)


if __name__ == '__main__':
    main()

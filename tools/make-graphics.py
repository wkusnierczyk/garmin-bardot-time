#!/usr/bin/env python3
"""Draw the pictures of the store's listing, the README and the product page.

Every watch screen in them is tools/watch_screen.py's: the committed fonts, metrics and colours, put
together as the face does it, and the same pixels as the simulator shows (make prove-graphics). So after
a change of the face, running this again is all there is to do, and the check says when it is due.

  store/lite/graphics/
    BarDotTimeCover.png         500 x 500, the launcher icon's drawing: the phone app's list of faces
    BarDotTimeHero.png          1440 x 720, the top of the listing: the face, and how to read the digits
    BarDotTimeHero-small.png    the same at 900 x 450: the README's picture
    BarDotTime1.png to 5.png    200 x 275, the listing's screenshots, in the order of GALLERY
    BarDotTimeCapture.png       416 x 416, the screen alone, as installed
  docs/img/                     not in Git LFS, whose files GitHub Pages does not serve
    screen-*.png                the screens alone, clear outside the glass: every design, layout and theme,
                                always-on, and a rectangular watch
    watch-1.webp to 5.webp      the listing's screenshots at twice their size, on a clear ground
    og-preview.jpg              1200 x 630, the page's link preview
    favicon-32.png, -180.png    the launcher icon's drawing
  docs/digits.js                the digits' outlines as the 416 px fonts are drawn from them, with those fonts'
                                metrics, and the themes: the page's clock is drawn from it
  docs/index.html               its drawings of the ten digits, and nothing else of it
  tools/graphics-pictures.json  two digests of each picture, for the check: of the pixels in the file, and of what
                                it was made from

The watches around the screens are the SDK's pictures of them, from its device definitions, so drawing
needs those. The check does without where they are missing (CI). It holds three things:

  - the pictures are of the face as it is: each is put together again with plain bodies for the watches, and that
    has the digest recorded when it was drawn;
  - nobody has changed them since: the pixels in each file have the digest recorded then. And where nothing is
    missing to draw a picture, it is drawn again and compared;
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

Needs Pillow, the version tools/requirements.txt pins; --prove Docker and garmin-graphics-generator.
"""
import argparse
import hashlib
import io
import json
import os
import re
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import launcher_icon                                                        # noqa: E402
import watch_screen as watch                                                # noqa: E402
from watch_screen import ROOT, fonts, screen                                # noqa: E402

STORE, IMG, DIGITS_JS = 'store/lite/graphics', 'docs/img', 'docs/digits.js'
PAGE, PICTURES = 'docs/index.html', 'tools/graphics-pictures.json'
DEVICES = os.path.expanduser('~/Library/Application Support/Garmin/ConnectIQ/Devices')

# What the store takes, as its upload form has it for our other faces' listings (2026-12-24): the cover's size
# and weight, and the hero's size, for which it refuses any other. The screenshots are the size of theirs.
COVER, COVER_BYTES = (500, 500), 300 * 1000
HERO, HERO_SMALL = (1440, 720), (900, 450)
SHOT = (200, 275)
PREVIEW, PREVIEW_BYTES = (1200, 630), 1000 * 1000

BLACK, WHITE, ORANGE, GREY = (0, 0, 0), (255, 255, 255), launcher_icon.DOTS, (0x99, 0x99, 0x99)

# The listing's screenshots, in its order. The first is the face as installed.
GALLERY = (
    {},
    {'design': 'Abacus', 'layout': 'Stacked', 'theme': 'Ice', 'time': '10:56'},
    {'design': 'Notation', 'theme': 'Meadow', 'time': '09:27'},
    {'design': 'Cushion', 'layout': 'Stacked', 'theme': 'Paper', 'time': '07:48'},
    {'asleep': True},
)

# The page's screens. Each choice is shown at the same time of day, with the others as installed.
SCREENS = {
    **{f'design-{name.lower()}': {'design': name} for name in watch.DESIGNS},
    'layout-stacked': {'layout': 'Stacked'},
    **{f'theme-{name.lower()}': {'theme': name} for name in watch.THEMES if name != 'Orange'},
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


def alphabet(image, digits, columns, box, numerals, order='0123456789'):
    """The ten digits in rows, evenly spaced over a box, each with its numeral under it."""
    x0, y0, x1, y1 = box
    rows = -(-len(order) // columns)
    high = digits.m[fonts.HEIGHT]
    for i, c in enumerate(order):
        x = x0 + (x1 - x0) * (2 * (i % columns) + 1) // (2 * columns)
        y = y0 + ((y1 - y0) - high - 2 * numerals) * (i // columns) // max(1, rows - 1)
        digits.draw(image, int(c), (x - digits.width(int(c)) // 2, y), WHITE, ORANGE)
        write(image, c, (x, y + high + round(1.35 * numerals)), numerals, GREY)


# ------------------------------------------------------------------ the pictures

def hero_reading(watches, size):
    """The face as installed, and beside it the ten digits with their numerals."""
    w, h = size
    image = Image.new('RGB', size, BLACK)
    worn = watches.wearing(BLACK, round(0.94 * h))
    image.paste(worn, (round(0.05 * w), (h - worn.height) // 2))
    alphabet(image, Digits('Hourglass', round(0.205 * h)), 5,
             (round(0.43 * w), round(0.165 * h), round(0.97 * w), round(0.86 * h)), round(0.056 * h))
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


def cover_icon(watches, size):
    return launcher_icon.render(size[0])


def cover_time(watches, size):
    image = Image.new('RGB', size, BLACK)
    Digits('Hourglass', round(0.40 * size[1])).time(image, '12:34', 'Stacked', (size[0] // 2, size[1] // 2))
    return image


def cover_keypad(watches, size):
    """1 to 9 where a telephone has them."""
    image, digits = Image.new('RGB', size, BLACK), Digits('Hourglass', round(0.21 * size[1]))
    for d in range(1, 10):
        x, y = size[0] * (0.21 + 0.29 * ((d - 1) % 3)), size[1] * (0.21 + 0.29 * ((d - 1) // 3))
        digits.draw(image, d, (round(x - digits.middle(d)), round(y - digits.m[fonts.HEIGHT] / 2)), WHITE, ORANGE)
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


# The heroes and the covers to choose from (--proposals), and the ones in place. To change one: its name here,
# make graphics, and for the hero the README's text for it and the sentence in store/lite/description.txt that
# says the picture shows all ten digits.
HEROES = {'The digits': hero_reading, 'The time': hero_time, 'The designs': hero_designs}
COVERS = {'The icon': cover_icon, 'The time': cover_time, 'The digits': cover_keypad}
HERO_IN_PLACE, COVER_IN_PLACE = 'The digits', 'The icon'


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


def outlines(names=watch.DESIGNS):
    """The outlines of the digits, as the 416 px fonts are drawn from them: per design its metrics, its shapes as
    SVG paths, and each digit's parts as [shape, x, y, whether it is a dot]."""
    committed = {font.name: font.m for font in watch.always_on.committed(watch.ROUND)}
    designs = {}
    for name in names:
        slug = name.lower()
        k = fonts.size(GEOMETRY[slug], fonts.DESIGNS[slug], watch.ROUND)
        _, parts, m, _, _ = fonts.measure(GEOMETRY[slug], fonts.DESIGNS[slug], k)
        if m != committed[name]:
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
        shapes = [''.join('M' + ' '.join(f'{x:.2f},{y:.2f}' for x, y in p) + 'z' for p in s) for s in shapes]
        shapes = [re.sub(r'(\.\d*?)0+(?=[ ,z])', r'\1', s).replace('.,', ',').replace('. ', ' ').replace('.z', 'z') for s in shapes]
        designs[name] = {'metrics': m, 'shapes': shapes, 'digits': drawn}
    return designs


def page(text):
    """The product page with its drawings of the ten digits, which it must have without its script too: in each
    <svg data-digit="N">, digit N in Hourglass; in <svg data-digit="shapes">, the shapes they are put together from."""
    face = outlines(('Hourglass',))['Hourglass']
    within = {'shapes': ''.join(f'<path id="shape-{i}" d="{s}"/>' for i, s in enumerate(face['shapes']))}
    for digit, parts in enumerate(face['digits']):
        within[str(digit)] = ''.join(f'<use href="#shape-{shape}" x="{x:g}" y="{y:g}" class="{"dot" if dot else "bar"}"/>'
                                     for shape, x, y, dot in parts)
        left = face['metrics'][fonts.WIDTHS + digit] / 2 - 48
        text = re.sub(rf'(<svg data-digit="{digit}" viewBox=")[^"]*', rf'\g<1>{left:g} -1 96 88', text)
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
            '// simulator draws them, the themes (hours, minutes, background) and the colours that always-on changes.\n'
            'const BARDOT = {\n'
            f'"drop": {watch.DROP},\n'
            f'"themes": {json.dumps({n: colours(row) for n, row in watch.THEMES.items()})},\n'
            f'"onBlack": {json.dumps(dict(colours(pair) for pair in watch.ON_BLACK.items()))},\n'
            '"designs": {\n' + ',\n'.join(lines) + '\n}};\n')


# ------------------------------------------------------------------ the files

def pictures():
    """Every picture: {its path: (how to draw it, given the watches; its size; whether it has a watch)}."""
    app = f'{STORE}/BarDotTime'
    hero, cover = HEROES[HERO_IN_PLACE], COVERS[COVER_IN_PLACE]
    out = {
        f'{app}Cover.png': (lambda w: cover(w, COVER), COVER, False),
        f'{app}Hero.png': (lambda w: hero(w, HERO), HERO, True),
        f'{app}Hero-small.png': (lambda w: shrink(hero(w, HERO), HERO_SMALL), HERO_SMALL, True),
        f'{app}Capture.png': (lambda w: screen(), watch.ROUND[1:], False),
        f'{IMG}/og-preview.jpg': (lambda w: preview(w, PREVIEW), PREVIEW, False),
    }
    for i, settings in enumerate(GALLERY, 1):
        out[f'{app}{i}.png'] = (lambda w, s=settings: shot(w, s), SHOT, True)
        out[f'{IMG}/watch-{i}.webp'] = (lambda w, s=settings: page_watch(w, s), (401, 550), True)
    for name, settings in SCREENS.items():
        out[f'{IMG}/screen-{name}.png'] = (lambda w, s=settings: page_screen(w, s),
                                           settings.get('size', watch.ROUND)[1:], False)
    for size in (32, 180):
        out[f'{IMG}/favicon-{size}.png'] = (lambda w, n=size: launcher_icon.render(n), (size, size), False)
    return out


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


def limits(path):
    """What the store, or a site that shows the link preview, would refuse; None if nothing."""
    weight = os.path.getsize(os.path.join(ROOT, path))
    most = COVER_BYTES if path.endswith('Cover.png') else PREVIEW_BYTES if path.endswith('og-preview.jpg') else None
    return f'it weighs {weight} bytes, over {most}' if most and weight > most else None


def unknown(files):
    """The files beside ours that nothing here draws: left over, or dropped in by hand."""
    out = []
    for home in (STORE, IMG):
        for name in sorted(os.listdir(os.path.join(ROOT, home))) if os.path.isdir(os.path.join(ROOT, home)) else ():
            if f'{home}/{name}' not in files and not name.startswith('.'):
                out.append(f'{home}/{name}')
    return out


def draw(devices):
    watches, files = Watches(devices), pictures()
    if not watches.there():
        sys.exit(f'No definitions of {" and ".join(watch.PRODUCTS.values())} in "{devices}":\n'
                 'download them in the SDK manager, or name their directory with CIQ_HOME.')
    record = {}
    for path, (make, size, _) in files.items():
        image = make(watches)
        if image.size != size:
            sys.exit(f'{path} came out {image.size[0]} x {image.size[1]}, not {size[0]} x {size[1]}')
        full = os.path.join(ROOT, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, 'wb') as f:
            f.write(encoded(path, image))
        with Image.open(full) as held:
            record[path] = {'pixels': digest(held), 'made of': digest(make(Bodies()))}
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
    for path, (make, size, worn) in files.items():
        problem = None
        try:
            with Image.open(os.path.join(ROOT, path)) as held:
                held.load()
            if held.size != size:
                problem = f'it is {held.width} x {held.height}, not {size[0]} x {size[1]}'
            elif digest(held) != record.get(path, {}).get('pixels'):
                problem = f'its pixels are not those that were drawn, by {PICTURES}'
            elif digest(make(Bodies())) != record[path]['made of']:
                problem = 'it is not of the face as it is now'
            elif there or not worn:
                problem = differs(path, held, make(watches))
            problem = problem or limits(path)
        except (OSError, ValueError) as error:          # missing, or a Git LFS pointer
            problem = f'it cannot be read ({type(error).__name__})'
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
    if wrong or changed:
        sys.exit(1)


def proposals(watches, out):
    """The heroes and the covers to choose from, on one sheet."""
    sheet = Image.new('RGB', (3 * 920 + 20, 1150), (0x50, 0x50, 0x50))
    for i, ((hero_name, hero), (cover_name, cover)) in enumerate(zip(HEROES.items(), COVERS.items())):
        x = 20 + 920 * i
        write(sheet, f'Hero {i + 1}: {hero_name}' + ', in place' * (hero_name == HERO_IN_PLACE), (x + 450, 40), 34, WHITE)
        sheet.paste(shrink(hero(watches, HERO), HERO_SMALL), (x, 80))
        write(sheet, f'Cover {i + 1}: {cover_name}' + ', in place' * (cover_name == COVER_IN_PLACE), (x + 450, 580), 34, WHITE)
        drawn = cover(watches, COVER)
        sheet.paste(drawn, (x + 100, 620))
        for size, y in ((120, 620), (60, 760)):         # as small as the phone shows it
            sheet.paste(shrink(drawn, (size, size)), (x + 640, y))
    sheet.save(out)


def main():
    parser = argparse.ArgumentParser(description='Draw the pictures of the store, the README and the page.')
    parser.add_argument('--devices', default=DEVICES, help="the SDK's device definitions")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--check', action='store_true', help='compare, and draw nothing')
    mode.add_argument('--prove', nargs='+', metavar=('IMAGE', 'PLATFORM'), help='compare with the simulator')
    mode.add_argument('--proposals', metavar='FILE', help='the heroes and covers to choose from, on one sheet')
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

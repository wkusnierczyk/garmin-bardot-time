#!/usr/bin/env python3
"""Draw the time's digits as bitmap fonts: one per design, layout and resolution.

The digits are the mock's shapes, not a typeface (design/rendering.md). tools/export-geometry.py
exports them from the mock to design/geometry.json, in design units; this draws them from that
file alone. For each screen in SCREENS, resources-<shape>-<W>x<H>/fonts/ gets

  <Design><Layout>.fnt, .png   the ten digits, '0' to '9', of a design (GeometricLine,
                               RoundishUprightStacked, ...) at the size of a layout
  metrics.json                 per font, in pixels: [height, gap, rows, inside, apart,
                               advances of 0 to 9] (source/utils/Layout.mc says what each is)
  fonts.xml                    the fonts, and the metrics as jsonData FontMetrics

Adding a resolution is a line in SCREENS; adding a design, a line in tools/export-geometry.py's
DESIGNS and its export.

How a font is drawn:

1. The scale, in pixels per design unit, is the mock's for the layout (its face() function):
   in one line min(0.88 / (2 * pair + 2 * s + 8) of the width, 0.5 / 92 of the height), stacked
   min(0.68 / pair of the width, 0.33 / 92 of the height), where pair is two digit slots and the
   gap s between them. So a digit is as large as the mock and design/devices.md show it, unless
   step 4 makes it smaller. The stacked 0.68 is there for the circle, which cuts the rows'
   corners; a rectangle has none to cut, so there a row may be as wide as the one-line time, 0.88
   (SHARES): the width bounds the one-line time, and the height the stacked one.
   That sizes by the widest digit; a variable-width design ('space' 'var') is sized instead by
   its widest actual time over the 1,440, with step 3's gap, to the same share of the width (size).
2. Whole pixels (design/devices.md, Small screens, (c)): every dot of a design gets one size in
   whole pixels, every stem one width, and each is moved and scaled a fraction of a pixel so that
   its box starts and ends on pixel edges; dots of a row share their row's pixels. Where the
   design leaves white between two parts (the dots of an 8, a dot and its stem), at least one
   whole pixel of it stays white, the dots shrinking or moving a pixel if rounding closed it; where
   parts overlap (Notation's dots on their stems), at least one pixel still overlaps.
3. Spacing (issue #4): two digits side by side must be at least GAP_RATIO times as far apart,
   ink to ink, as the widest white between a dot and its stem inside a digit, measured on the
   outlines at the dot's centre row (a waisted stem's narrowing counts). Compared in whole pixels,
   the white rounded up and the separation down; every mode checks it unrounded too. The gap between advances
   is the design's s, widened a pixel at a time until that holds; the stacked rows stay s apart.
4. Fit: if the widened time leaves the screen at some time of day (the circle, or a rectangle's
   edges, as LayoutTest checks it), the font is drawn a hundredth smaller, again, until every time fits.
5. Coverage: each digit is sampled at SUPERSAMPLE times its size, a sample counting where its
   centre is inside the outline (even-odd within a part, parts united), and averaged down to
   greys. The coverage is the brightness, not the alpha: monkeyc ignores a PNG's alpha.

A digit's glyph is its slot (monotype designs: every digit as wide as the widest) or its own width
(variable-width designs), as high as the digit; the advance is that width and holds no gap: the
face places each digit itself, with the gap from metrics.json (source/utils/Layout.mc).

Fonts under any other resources-<qualifier>/ are refused: a build picks them by the directory's
name, so those of a screen no longer in SCREENS would still ship. Drawing removes this tool's own.

design/geometry.json records the SHA-256 of the files it was exported from; every mode stops if
one has changed since, since the fonts would then be drawn from a stale export.

Usage:
  tools/make-fonts.py            write the fonts
  tools/make-fonts.py --check    compare them with what would be written, pixel by pixel
  tools/make-fonts.py --report   print each font's height, gap, white inside a digit, ink apart,
                                 the white between the 8's dot rows, and advances; write nothing

Needs Pillow, the version the Makefile names (GRAPHICS_PILLOW_VERSION), and nothing else: the
sampling is this file's own, so the pixels do not depend on Pillow's polygon filling.
"""
import hashlib
import glob
import json
import math
import os
import re
import sys

from PIL import Image

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
GEOMETRY = os.path.join(ROOT, 'design', 'geometry.json')
# The screens fonts are drawn for, as Connect IQ's device families name them: shape, width,
# height. Every manifest product's screen must be here, or its build fails for want of the fonts
# (docs/devices.md lists the products of each).
SCREENS = (
    ('round', 260, 260),
    ('round', 280, 280),
    ('round', 360, 360),
    ('round', 390, 390),
    ('round', 416, 416),
    ('round', 454, 454),
    ('round', 466, 466),
    ('rectangle', 320, 360),
    ('rectangle', 448, 486),
)
LAYOUTS = ('Line', 'Stacked')
# How much of the screen the time may take, per shape and layout: (of the width, the four digits
# in one line or the wider row stacked; of the height, one digit). The round ones are the mock's.
SHARES = {
    'round': {'Line': (0.88, 0.5), 'Stacked': (0.68, 0.33)},
    'rectangle': {'Line': (0.88, 0.5), 'Stacked': (0.88, 0.33)},
}
SUPERSAMPLE = 16
# The gap between digits is at least this many times the widest white inside a digit, so that
# digits read apart (issue #4; design/README.md, Reading and ambiguity).
GAP_RATIO = 2
# Where the advances start in a font's metrics (source/utils/Layout.mc's ADVANCES).
ADVANCES = 5
NOTE = '<!-- Written by tools/make-fonts.py (make fonts): do not edit. -->'


def half_up(x):
    """Rounds halves up, as Monkey C's Math.round and floor(x + 0.5) do; Python's round does not."""
    return math.floor(x + 0.5)


def font_id(slug, layout):
    return ''.join(part.capitalize() for part in slug.split('-')) + layout


# ------------------------------------------------------------------ geometry

def scale(settings, layout, screen):
    """Pixels per design unit: the mock's sizing for the layout (design/mock/index.html, face()),
    with the screen's width and height taken apart, and SHARES' shares of them."""
    shape, width, height = screen
    across, tall = SHARES[shape][layout]
    hh = 92
    slot = settings['w'] + 2 * settings['g'] + 2 * settings['d']
    pair = 2 * slot + settings['s']
    units = pair if layout == 'Stacked' else 2 * pair + settings['s'] * 2 + 8
    return min(across / units * width, tall / hh * height)


def box(polygons):
    xs = [x for p in polygons for x, _ in p]
    ys = [y for p in polygons for _, y in p]
    return min(xs), min(ys), max(xs), max(ys)


def median(values):
    values = sorted(values)
    n = len(values)
    return values[n // 2] if n % 2 else (values[n // 2 - 1] + values[n // 2]) / 2


class Hinted:
    """A design's digits at one scale, every part's box on whole pixels (step 2 of the docstring)."""

    def __init__(self, design, k, height):
        self.k = k
        self.height = height
        digits = design['digits']
        dots = [e for d in digits for e in d['elements'] if e['role'] == 'dot']
        bars = [e for d in digits for e in d['elements'] if e['role'] == 'bar']
        boxes = lambda es: [box(e['polygons']) for e in es]
        # One size for every dot, one width for every stem, in whole pixels.
        self.dot_w = max(1, half_up(median([b[2] - b[0] for b in boxes(dots)]) * k))
        dot_h = max(1, half_up(median([b[3] - b[1] for b in boxes(dots)]) * k))
        self.bar_w = max(1, half_up(median([b[2] - b[0] for b in boxes(bars)]) * k))
        # A row's centre: where its dots' boxes are centred, in design units (a pebble's tilt
        # moves its box a little, so the median).
        centres = {row: median([(b[1] + b[3]) / 2 for e, b in zip(dots, boxes(dots)) if e['row'] == row])
                   for row in (0, 1, 2)}
        heights = [b[3] - b[1] for b in boxes(dots)]
        true_gap = (centres[1] - centres[0] - median(heights)) * k
        # Shrink the dots until at least a pixel of white is left between rows, if the design has any.
        while True:
            tops = {row: half_up(c * k - dot_h / 2) for row, c in centres.items()}
            tops[0] = max(0, tops[0])
            tops[2] = min(height - dot_h, tops[2])
            gaps = (tops[1] - tops[0] - dot_h, tops[2] - tops[1] - dot_h)
            if true_gap <= 0 or min(gaps) >= 1 or dot_h == 1:
                break
            dot_h -= 1
        self.dot_h = dot_h
        self.tops = tops
        self.row_gap = min(gaps)

    def place(self, digit):
        """The digit's parts as polygons in pixels, each moved and scaled onto its whole-pixel box."""
        k = self.k
        parts = []
        bar = next((e for e in digit['elements'] if e['role'] == 'bar'), None)
        bar_box = None
        if bar:
            x0, y0, x1, y1 = box(bar['polygons'])
            left = half_up((x0 + x1) / 2 * k - self.bar_w / 2)
            bar_box = (left, half_up(y0 * k), left + self.bar_w, half_up(y1 * k))
            parts.append((bar, (x0, y0, x1, y1), bar_box))
        for e in digit['elements']:
            if e['role'] != 'dot':
                continue
            x0, y0, x1, y1 = b = box(e['polygons'])
            left = half_up((x0 + x1) / 2 * k - self.dot_w / 2)
            if bar and e['side']:
                # The white (or the overlap) between dot and stem, in pixels, as the design has it.
                bx0, _, bx1, _ = box(bar['polygons'])
                true = (x0 - bx1 if e['side'] > 0 else bx0 - x1) * k
                snapped = lambda l: (l - bar_box[2]) if e['side'] > 0 else (bar_box[0] - l - self.dot_w)
                step = e['side']    # outward
                if true > 0:
                    while snapped(left) < 1:
                        left += step
                elif true < 0:
                    while snapped(left) > -1:
                        left -= step
            top = self.tops[e['row']]
            parts.append((e, b, (left, top, left + self.dot_w, top + self.dot_h)))
        placed = []
        for e, (x0, y0, x1, y1), (l, t, r, bt) in parts:
            sx = (r - l) / ((x1 - x0) * k) if x1 > x0 else 1
            sy = (bt - t) / ((y1 - y0) * k) if y1 > y0 else 1
            polygons = [[(l + (x - x0) * k * sx, t + (y - y0) * k * sy) for x, y in p] for p in e['polygons']]
            placed.append((e, polygons))
        return placed


def inside_white(placed):
    """The widest white between a dot and its stem, in pixels, on the drawn outlines: along the
    row through each dot's centre, from the stem's edge there to the dot's. A waisted stem's
    narrowing counts, so the middle dots of Waisted slanted and Roundish upright have more white
    than their top and bottom ones. 0 where dots touch or overlap their stem (Notation)."""
    bar = next((p for e, p in placed if e['role'] == 'bar'), None)
    if not bar:
        return 0
    widest = 0
    for e, polygons in placed:
        if e['role'] != 'dot' or not e['side']:
            continue
        _, y0, _, y1 = box(polygons)
        y = (y0 + y1) / 2
        stem, dot = crossings(bar, y), crossings(polygons, y)
        if stem and dot:
            widest = max(widest, min(dot) - max(stem) if e['side'] > 0 else min(stem) - max(dot))
    return widest


def crossings(polygons, y):
    """Where the outlines cross the horizontal line at y."""
    out = []
    for p in polygons:
        for (ax, ay), (bx, by) in zip(p, p[1:] + p[:1]):
            if (ay <= y < by) or (by <= y < ay):
                out.append(ax + (y - ay) * (bx - ax) / (by - ay))
    return out


def apart(gap, inks):
    """The least ink separation, in pixels, between two digits side by side with `gap` between
    their advances: inks is each digit's (advance, leftmost ink, rightmost ink), and every digit
    may follow every other."""
    return gap + min(a - right for a, _, right in inks) + min(left for _, left, _ in inks)


# ------------------------------------------------------------------ sampling

def coverage(placed, width, height):
    """The parts' coverage on a width x height glyph: SUPERSAMPLE x SUPERSAMPLE samples a pixel,
    a sample in where its centre is inside (even-odd within a part, parts united), averaged."""
    s = SUPERSAMPLE
    w, h = width * s, height * s
    rows = [bytearray(w) for _ in range(h)]
    for _, polygons in placed:
        spans = {}
        for p in polygons:
            for (ax, ay), (bx, by) in zip(p, p[1:] + p[:1]):
                ax, ay, bx, by = ax * s, ay * s, bx * s, by * s
                if ay == by:
                    continue
                lo, hi = min(ay, by), max(ay, by)
                # Rows whose centre j + 0.5 is in [lo, hi): each crossing counted once.
                for j in range(max(0, math.ceil(lo - 0.5)), min(h, math.ceil(hi - 0.5))):
                    yc = j + 0.5
                    spans.setdefault(j, []).append(ax + (yc - ay) * (bx - ax) / (by - ay))
        for j, xs in spans.items():
            xs.sort()
            row = rows[j]
            for a, b in zip(xs[0::2], xs[1::2]):
                # Samples whose centre i + 0.5 is in [a, b).
                i0 = max(0, math.ceil(a - 0.5))
                i1 = min(w, math.ceil(b - 0.5))
                if i1 > i0:
                    row[i0:i1] = b'\xff' * (i1 - i0)
    big = Image.frombytes('L', (w, h), b''.join(bytes(r) for r in rows))
    return big.reduce(s)


# ------------------------------------------------------------------ fonts

def measure(design, k):
    """The design's digits at scale k, without their coverage: (hinted, per digit (parts placed
    in the cell, advance), metrics)."""
    settings = design['settings']
    height = half_up(92 * k)
    hinted = Hinted(design, k, height)
    digits = []
    whites = []
    inks = []
    cells = []
    for digit in design['digits']:
        placed = hinted.place(digit)
        advance = half_up(digit['width'] * k)
        # A part moved out of the slot for its pixel of white (a leaning digit's outer dots) can
        # reach past the slot. The watch draws a glyph only from its pen position to its advance,
        # cutting ink outside it (measured in the simulator: a negative xoffset is cut too), so the
        # cell is widened to the ink instead, and the digit moved into it.
        left = min(0, math.floor(min(box(p)[0] for _, p in placed) + 1e-9))
        right = max(advance, math.ceil(max(box(p)[2] for _, p in placed) - 1e-9))
        cells.append((placed, left, right))
        whites.append(inside_white(placed))
    if settings['space'] == 'mono':
        # One cell for every digit, as wide as the widest reach, so a monotype time stays still.
        lo, hi = min(c[1] for c in cells), max(c[2] for c in cells)
        cells = [(placed, lo, hi) for placed, _, _ in cells]
    for placed, left, right in cells:
        shifted = [(e, [[(x - left, y) for x, y in p] for p in polygons]) for e, polygons in placed]
        digits.append((shifted, right - left))
        inks.append((right - left, min(box(p)[0] for _, p in shifted), max(box(p)[2] for _, p in shifted)))
    # The gap between digits side by side: the design's s, widened where needed so that the ink
    # of two digits is at least GAP_RATIO times the widest white inside one (issue #4). The rows
    # of the stacked layout stay the design's s apart: the rule is about digits in a row.
    # Compared whole pixels to whole pixels, the white rounded up and the separation down, so the
    # metrics' integers hold the rule as the unrounded measures do. A hair of slack either way, as
    # the cells have, so that a sum that comes to 27.999999999999996 counts as the 28 it is.
    inside = max(whites)
    whole_inside = math.ceil(inside - 1e-9)
    whole_apart = lambda g: math.floor(apart(g, inks) + 1e-9)
    rows = half_up(settings['s'] * k)
    gap = rows
    while whole_apart(gap) < GAP_RATIO * whole_inside:
        gap += 1
    metrics = [height, gap, rows, whole_inside, whole_apart(gap)] + [d[1] for d in digits]
    return hinted, digits, metrics, (inside, apart(gap, inks))


def place(layout, screen, m, digits):
    """source/utils/Layout.mc's place, repeated: the top left of each of the four digits.
    Monkey C's integer division truncates; every operand here is positive, so floor."""
    _, across, down = screen
    height, gap, rows = m[0], m[1], m[2]
    w = [m[ADVANCES + d] for d in digits]
    if layout == 'Stacked':
        top = (down - (2 * height + rows)) // 2
        bottom = top + height + rows
        hours = (across - (w[0] + gap + w[1])) // 2
        minutes = (across - (w[2] + gap + w[3])) // 2
        return [(hours, top), (hours + w[0] + gap, top), (minutes, bottom), (minutes + w[2] + gap, bottom)]
    x = (across - (sum(w) + 3 * gap)) // 2
    y = (down - height) // 2
    out = []
    for width in w:
        out.append((x, y))
        x += width + gap
    return out


def on_screen(screen, x0, y0, x1, y1):
    """source/utils/Layout.mc's onScreen, repeated: whether the box, pixel edges, is on the
    screen: a round one's circle holds all four corners, a rectangle's edges the box."""
    shape, width, height = screen
    if shape == 'rectangle':
        return x0 >= 0 and y0 >= 0 and x1 <= width and y1 <= height
    return all((2 * x - width) ** 2 + (2 * y - width) ** 2 <= width * width for x in (x0, x1) for y in (y0, y1))


def fits(layout, screen, m):
    """Whether every time of day is on the screen, as LayoutTest checks it: each digit's advance,
    its height and one pixel more."""
    return all(on_screen(screen, x, y, x + m[ADVANCES + d], y + m[0] + 1)
               for digits in TIMES
               for (x, y), d in zip(place(layout, screen, m, digits), digits))


TIMES = [(h // 10, h % 10, m // 10, m % 10) for h in range(24) for m in range(60)]


def widest(layout, m):
    """The widest the time is, in pixels, over the 1,440 times: the line of four digits, or the
    wider of a stacked layout's two rows."""
    adv = lambda d: m[ADVANCES + d]
    if layout == 'Stacked':
        return max(max(adv(a) + adv(b) for a, b, _, _ in TIMES), max(adv(c) + adv(d) for _, _, c, d in TIMES)) + m[1]
    return max(sum(adv(d) for d in t) for t in TIMES) + 3 * m[1]


def size(design, layout, screen):
    """The scale a font starts from. A monotype design's is the mock's (scale). A variable-width
    design's digits are narrower than the slot the mock sizes by, so it is sized by its widest
    actual time instead, with the gap the spacing rule gives, to the same share of the width, and
    no taller than the same share of the height (SHARES).
    A few rounds, since the gap and the advances are whole pixels at each scale."""
    k = scale(design['settings'], layout, screen)
    if design['settings']['space'] != 'var':
        return k
    shape, width, height = screen
    across, tall = SHARES[shape][layout]
    for _ in range(4):
        _, _, metrics, _ = measure(design, k)
        k = min(k * across * width / widest(layout, metrics), tall * height / 92)
    return k


def draw_font(design, layout, screen):
    """One font: (glyphs [(coverage, xoffset, advance)], metrics, the white between dot rows, how
    much smaller than its starting size it is drawn, and the unrounded (inside, apart)).

    At its starting size (size) unless a widened gap puts some time off the screen; then a
    hundredth smaller at a time until every time fits."""
    k0 = size(design, layout, screen)
    for step in range(50):
        k = k0 * (1 - step / 100)
        hinted, digits, metrics, measured = measure(design, k)
        if fits(layout, screen, metrics):
            break
    else:
        sys.exit(f"{design['name']} {layout} on {directory(screen)}: no scale down to half its size fits the screen")
    glyphs = [(coverage(placed, advance, metrics[0]), 0, advance) for placed, advance in digits]
    return glyphs, metrics, hinted.row_gap, step, measured


def typeset(name, glyphs, height):
    """The .fnt and the sheet: the ten glyphs in one row, a pixel apart."""
    gap = 1
    sheet = Image.new('L', (sum(g.width + gap for g, _, _ in glyphs), height + gap), 0)
    lines = []
    x = 0
    for i, (glyph, xoffset, advance) in enumerate(glyphs):
        sheet.paste(glyph, (x, 0))
        lines.append(f'char id={48 + i} x={x} y=0 width={glyph.width} height={height} '
                     f'xoffset={xoffset} yoffset=0 xadvance={advance} page=0 chnl=15')
        x += glyph.width + gap
    text = '\n'.join([
        f'info face="{name}" size={height} bold=0 italic=0 charset="" unicode=0 stretchH=100 '
        'smooth=1 aa=1 padding=0,0,0,0 spacing=1,1',
        f'common lineHeight={height} base={height} scaleW={sheet.width} scaleH={sheet.height} pages=1 packed=0',
        f'page id=0 file="{name}.png"',
        f'chars count={len(glyphs)}'] + lines) + '\n'
    return {f'{name}.fnt': text, f'{name}.png': sheet}


def fonts(geometry, screen):
    """Everything one screen's fonts/ directory holds: {file name: text or image}, and a report."""
    files = {}
    metrics = {}
    report = []
    for slug, design in geometry['designs'].items():
        for layout in LAYOUTS:
            name = font_id(slug, layout)
            glyphs, m, row_gap, smaller, (inside, ink) = draw_font(design, layout, screen)
            # The spacing rule, on the unrounded measures: in every mode, --check included.
            if ink + 1e-9 < GAP_RATIO * inside:
                sys.exit(f'{name} on {directory(screen)}: digits {ink:.3f} px apart, under {GAP_RATIO} times the'
                         f' {inside:.3f} px inside one')
            files.update(typeset(name, glyphs, m[0]))
            metrics[name] = m
            widened = ' (widened)' if m[1] != m[2] else ''
            shrunk = f', {smaller} % under its starting size to fit' if smaller else ''
            if design['settings']['space'] == 'var':
                shrunk += ', sized by its widest time'
            report.append(f'{name}: {m[0]} px high{shrunk}, gap {m[1]}{widened}, rows {m[2]} apart, inside {m[3]},'
                          f' digits\' ink {m[4]} apart ({ink:.2f} to {inside:.2f} inside),'
                          f' dot rows {row_gap} apart, advances {m[5:]}')
    files['metrics.json'] = '{\n' + ',\n'.join(
        f'  {json.dumps(n)}: {json.dumps(m)}' for n, m in metrics.items()) + '\n}\n'
    files['fonts.xml'] = ('<resources>\n    ' + NOTE + '\n'
                          '    <!-- FontMetrics: per font [height, gap, rows, inside, apart, advances of 0 to 9], in pixels. -->\n'
                          '    <fonts>\n' + ''.join(
                              f'        <font id="{n}" filename="{n}.fnt" antialias="true"/>\n' for n in metrics) +
                          '    </fonts>\n'
                          '    <jsonData id="FontMetrics" filename="metrics.json"/>\n'
                          '</resources>\n')
    return files, report


def directory(screen):
    shape, width, height = screen
    return f'resources-{shape}-{width}x{height}'


def obsolete():
    """Every resources-<qualifier>/fonts directory that holds files and is no screen's in SCREENS."""
    expected = {directory(screen) for screen in SCREENS}
    homes = sorted(glob.glob(os.path.join(ROOT, 'resources-*', 'fonts')))
    return [h for h in homes if os.path.basename(os.path.dirname(h)) not in expected
            and set(os.listdir(h)) - {'.DS_Store'}]


def remove_obsolete(home):
    """Remove what this tool drew into an obsolete directory: the files its fonts.xml names, if that
    carries the tool's note, and nothing else. The number removed; the directory goes if that
    empties it."""
    listing = os.path.join(home, 'fonts.xml')
    if not os.path.exists(listing):
        return 0
    with open(listing, encoding='utf-8', errors='replace') as f:
        text = f.read()
    if NOTE not in text:
        return 0
    own = {'fonts.xml', 'metrics.json'}
    for name in re.findall(r'filename="(\w+)\.fnt"', text):
        own |= {f'{name}.fnt', f'{name}.png'}
    own &= set(os.listdir(home))
    for name in own:
        os.remove(os.path.join(home, name))
    for d in (home, os.path.dirname(home)):
        if not os.listdir(d):
            os.rmdir(d)
    return len(own)


def same(path, content):
    """Whether the file at path is content: the same text, or the same pixels. A PNG that does not
    decode (a Git LFS pointer in a checkout without LFS, a truncated file) is not."""
    if not os.path.exists(path):
        return False
    if isinstance(content, str):
        with open(path, encoding='utf-8', errors='replace') as f:
            return f.read() == content
    try:
        with Image.open(path) as image:
            return image.mode == content.mode and image.size == content.size and image.tobytes() == content.tobytes()
    except (OSError, ValueError, Image.DecompressionBombError):
        return False


def stale(geometry):
    """The files design/geometry.json was exported from that have changed since: each is recorded
    there with its SHA-256 by tools/export-geometry.py. Checked without Chrome."""
    out = []
    for path, digest in geometry.get('sources', {}).items():
        full = os.path.join(ROOT, path)
        if not os.path.exists(full):
            out.append(f'{path} (missing)')
            continue
        with open(full, 'rb') as f:
            if hashlib.sha256(f.read()).hexdigest() != digest:
                out.append(path)
    if not geometry.get('sources'):
        out.append('design/geometry.json records no sources')
    return out


def main(arguments):
    if arguments not in ([], ['--check'], ['--report']):
        sys.exit(__doc__)
    check = arguments == ['--check']
    with open(GEOMETRY, encoding='utf-8') as f:
        geometry = json.load(f)
    changed = stale(geometry)
    if changed:
        sys.exit('design/geometry.json is older than what it was exported from: '
                 + ', '.join(changed) + '.\nRun make fonts-geometry, then make fonts.')
    wrong = 0
    for screen in SCREENS:
        files, report = fonts(geometry, screen)
        if arguments == ['--report']:
            print(directory(screen))
            print('\n'.join('  ' + line for line in report))
            continue
        home = os.path.join(ROOT, directory(screen), 'fonts')
        there = set(os.listdir(home)) if os.path.isdir(home) else set()
        bad = [f for f, content in files.items() if not same(os.path.join(home, f), content)]
        stray = sorted(there - set(files) - {'.DS_Store'})
        if check:
            for f in bad + stray:
                print(f"  FAIL  {directory(screen)}/fonts/{f} must be what tools/make-fonts.py draws"
                      + (", which draws no such file" if f in stray else ""))
            wrong += len(bad) + len(stray)
            if not bad and not stray:
                print(f"  OK    {directory(screen)}/fonts: {len(files)} files")
            continue
        os.makedirs(home, exist_ok=True)
        for f in stray:
            os.remove(os.path.join(home, f))
        for f in bad:
            path = os.path.join(home, f)
            if isinstance(files[f], str):
                with open(path, 'w', encoding='utf-8') as out:
                    out.write(files[f])
            else:
                files[f].save(path, optimize=True)
        print(f"  {directory(screen)}/fonts: {len(files)} files, {len(bad)} written, {len(stray)} removed")
    for home in obsolete() if arguments != ['--report'] else []:
        name = os.path.relpath(home, ROOT)
        if not check:
            removed = remove_obsolete(home)
            if removed:
                print(f'  {name}: {removed} obsolete files removed')
        left = sorted(set(os.listdir(home)) - {'.DS_Store'}) if os.path.isdir(home) else []
        if left:
            print(f"  FAIL  {name} is no screen's in SCREENS, but a build could pick its fonts"
                  + ('' if check else f'; not drawn by this tool, so remove by hand: {", ".join(left)}'))
            wrong += 1
    if wrong:
        sys.exit(f"\n{wrong} PROBLEM(S)" + (": run make fonts\n" if check else "\n"))


if __name__ == '__main__':
    main(sys.argv[1:])

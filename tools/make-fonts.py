#!/usr/bin/env python3
"""Draw the time's digits as bitmap fonts: one per design and resolution.

The digits are the mock's shapes, not a typeface (design/rendering.md). tools/export-geometry.py
exports them from the mock to design/geometry.json, in design units, a digit being 92 high; this
draws them from that file alone. For each screen in SCREENS, resources-<shape>-<W>x<H>/fonts/ gets

  <Design>.fnt, .png   the ten digits, '0' to '9', of a design (Abacus, Cushion, ...).
                       The one-line and the stacked time are drawn with the same digits
  metrics.json         per font, the sizes and the spacing the face places the digits by
                       (metrics_of; source/utils/Layout.mc says what each number is)
  fonts.xml            the fonts, and the metrics as jsonData FontMetrics

and premium/resources-<shape>-<W>x<H>/fonts/, which only Premium's build has (#22), gets

  <Design>Largest.fnt, .png    the digits of the stacked time as large as every time of day fits
  <Design>LargestColumns.*     where the columns' digits can be more than SHARED larger than those that
                               fit in both alignments: a font of their own, and the one above is the
                               centre line's
  <Design>.fnt, .png           the designs that only Premium has, as Lite's above (#31)
  <Design>Metrics.json         the metrics of each design's fonts, Lite's designs among them, each with the
                               columns' numbers after it (columns_of; premium/source/Columns.mc)
  fonts.xml                    those fonts, and the metrics as jsonData <Design>Metrics; FontMetrics, Lite's
                               table, is left empty. A table for each design, since the watch reads one whole
                               to use a row of it: one for all takes 20 KB more of memory (docs/devices.md)

Adding a resolution is a line in SCREENS, and one in premium.jungle; adding a design, a line in
tools/export-geometry.py's PREMIUM (or LITE) and its export, and its digit gap in PREMIUM_DESIGNS
(or LITE_DESIGNS) here.

How a font is drawn:

1. The spacing (issue #21). Every gap is ink to ink. The gap between two digits is the design's
   own, in DESIGNS: so many times the space inside a digit, or so many design units. The space
   inside a digit is the average white between a dot and its bar, along the row through the dot's
   centre, over all the dots of the ten digits, as drawn (a waisted bar's narrowing counts). The
   other gaps are that one times GROUPS, BESIDE and ROWS, each rounded to whole pixels, halves up.
2. The size. In one line the widest time of the 1,440 takes WIDEST of the screen's width, gaps
   and all, and a digit is at most TALLEST of its height: the first scale that does,
   coming down in steps of half a per cent (size). The gaps are whole pixels at each scale.
3. Whole pixels (design/devices.md, Small screens, (c)): every dot of a design gets one size in
   whole pixels, every stem one width, and each is moved and scaled a fraction of a pixel so that
   its box starts and ends on pixel edges; dots of a row share their row's pixels. Where the
   design leaves white between two parts (the dots of an 8, a dot and its stem), at least one
   whole pixel of it stays white between their boxes, the dots shrinking or moving a pixel if rounding
   closed it; where parts overlap (Notation's dots on their stems), at least one pixel still overlaps.
   The boxes are upright. In a design that leans, those of a dot and its stem can overlap where the two
   do not, and then nothing keeps a pixel white between them: --report counts what there is (clear),
   and tools/test-graphics.py holds it.
4. Fit: if some time of day leaves the screen in either layout (the circle, or a rectangle's
   edges, as LayoutTest checks it, on the ink), the font is drawn a hundredth smaller, again,
   until every time fits. The largest digits come down from LARGEST of the screen's height, in steps
   of half a per cent of it, to the first size at which every time fits (largest).
5. Coverage: each digit is sampled at SUPERSAMPLE times its size, a sample counting where its
   centre is inside the outline (even-odd within a part, parts united), and averaged down to
   greys. The coverage is the brightness, not the alpha: monkeyc ignores a PNG's alpha.

A digit's glyph is its ink's box and nothing more, which step 3 puts on whole pixels: the advance
is the ink's width and holds no gap, since the face places each digit itself, by metrics.json.

A leaning design's digits (Hourglass) stand in leaning boxes: two of them side by side are as
far apart as their boxes' slanted sides, not as their furthest ink, which may be the one's top and
the other's foot. Those sides fall between pixels, so the metrics give them in SUBPIXELS of one.

In every mode the tool stops if two digits side by side would touch, on the pixels as drawn, or a
design has no digit gap in DESIGNS.

Fonts under any other resources-<qualifier>/ are refused: a build picks them by the directory's
name, so those of a screen no longer in SCREENS would still ship. Drawing removes this tool's own.
So is a font, or a table of metrics, anywhere else in a resource directory of either edition, resources/
among them: a build takes every XML file there, whatever its directory, and Lite would carry it.

design/geometry.json records the SHA-256 of the files it was exported from; every mode stops if
one has changed since, since the fonts would then be drawn from a stale export.

Usage:
  tools/make-fonts.py            write the fonts
  tools/make-fonts.py --check    compare them with what would be written, pixel by pixel
  tools/make-fonts.py --report   print each font's height, gaps, space inside a digit, widest time,
                                 the white between the 8's dot rows and, in one line, between a dot
                                 and its stem, and widths; write nothing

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
import xml.etree.ElementTree as ET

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
# The gap between two digits side by side, per design (issue #21): ('inside', n) is n times the space
# inside a digit, ('units', n) is n design units, a digit being 92 high. It is wider than the space
# inside, so that a digit holds together and two stand apart: 2 times it (issue #36).
# Notation's dots touch their bars, so it has no space inside to multiply; at 8 units the 2 and the 3
# of 23:59 stay apart on both screens, and below that they start to join. So do those of Hook, Tempo and
# Twig (issue #31). Lite's designs, which Premium has too; and Premium's own, whose fonts Lite does not
# carry. Each in the order of the setting's values, as in tools/export-geometry.py.
LITE_DESIGNS = {
    'abacus': ('inside', 2),
    'notation': ('units', 8),
    'bricks': ('inside', 2),
    'cushion': ('inside', 2),
    'hourglass': ('inside', 2),
}
PREMIUM_DESIGNS = {
    'bristle': ('inside', 2),
    'brush': ('inside', 2),
    'hook': ('units', 8),
    'nib': ('inside', 2),
    'pebble': ('inside', 2),
    'pennant': ('inside', 2),
    'quill': ('inside', 2),
    'spanner': ('inside', 2),
    'sway': ('inside', 2),
    'tempo': ('units', 8),
    'twig': ('units', 8),
}
DESIGNS = {**LITE_DESIGNS, **PREMIUM_DESIGNS}
# The other gaps, in digit gaps, and the size, for every design (issue #21).
GROUPS = 1.5     # in one line, between the hours and the minutes: wider, so that they read as two groups
BESIDE = 0.75    # stacked, from the line both rows share to the tens on its left and the ones on its right
ROWS = 2         # stacked, between the two rows
WIDEST = 0.88    # of the screen's width: the widest time in one line
TALLEST = 0.5    # of the screen's height: a digit at most; no design comes near it, the width bounds all
LARGEST = 0.42   # of the screen's height: where the largest digits start coming down from (largest)
SHARED = 0.02    # of a digit's height: what one largest font for both alignments may cost the columns
HIGH = 92        # a digit's height in design units
SUPERSAMPLE = 16
# Where the four digits go (place): the layouts of both editions, and the stacked time's two alignments,
# Centre line, in both editions, and Columns, Premium's (#22).
LAYOUTS = ('Line', 'Stacked')
STACKS = ('Stacked', 'Columns')
# A leaning box's sides are kept in this many parts of a pixel (source/utils/Layout.mc's SUBPIXELS).
SUBPIXELS = 4096
# Where a font's metrics keep each digit's ink width, its lead and its span: ten numbers each
# (source/utils/Layout.mc's WIDTHS, LEADS and SPANS).
HEIGHT, GAP, HOURS_TO_MINUTES, TO_LINE, BETWEEN_ROWS, WIDTHS, LEADS, SPANS = 0, 1, 2, 3, 4, 5, 15, 25
# After those, in Premium's metrics, the columns' numbers (premium/source/Columns.mc's APART and STARTS).
APART, STARTS = 35, 36
NOTE = '<!-- Written by tools/make-fonts.py (make fonts): do not edit. -->'


def half_up(x):
    """Rounds halves up, as Monkey C's Math.round and floor(x + 0.5) do; Python's round does not."""
    return math.floor(x + 0.5)


def font_id(slug):
    return ''.join(part.capitalize() for part in slug.split('-'))


# ------------------------------------------------------------------ geometry

def box(polygons):
    xs = [x for p in polygons for x, _ in p]
    ys = [y for p in polygons for _, y in p]
    return min(xs), min(ys), max(xs), max(ys)


def median(values):
    values = sorted(values)
    n = len(values)
    return values[n // 2] if n % 2 else (values[n // 2 - 1] + values[n // 2]) / 2


class Hinted:
    """A design's digits at one scale, every part's box on whole pixels (step 3 of the docstring)."""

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
                # The white (or the overlap) between the upright boxes of dot and stem, in pixels, as the
                # design has it. Boxes that overlap only because the digit leans are kept overlapping,
                # and the white between the strokes is not looked at here (clear counts it).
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


def inside_whites(placed):
    """The white between each dot and its bar, in pixels, on the drawn outlines: along the row
    through the dot's centre, from the bar's edge there to the dot's. A waisted bar's narrowing
    counts, so the middle dots of Hourglass and Cushion have more white than their
    top and bottom ones. Negative where a dot overlaps its bar (Notation); none for 0 and 8, which
    have no bar, and 1, which has no dot beside it."""
    bar = next((p for e, p in placed if e['role'] == 'bar'), None)
    if not bar:
        return []
    whites = []
    for e, polygons in placed:
        if e['role'] != 'dot' or not e['side']:
            continue
        _, y0, _, y1 = box(polygons)
        y = (y0 + y1) / 2
        stem, dot = crossings(bar, y), crossings(polygons, y)
        if stem and dot:
            whites.append(min(dot) - max(stem) if e['side'] > 0 else min(stem) - max(dot))
    return whites


def crossings(polygons, y):
    """Where the outlines cross the horizontal line at y."""
    out = []
    for p in polygons:
        for (ax, ay), (bx, by) in zip(p, p[1:] + p[:1]):
            if (ay <= y < by) or (by <= y < ay):
                out.append(ax + (y - ay) * (bx - ax) / (by - ay))
    return out


def lean(settings):
    """How far a design's digits lean, as the tangent of the angle: right is positive."""
    return math.tan(math.radians(settings['slant'] if settings['stand'] == 'up' else settings['even']))


def sides(placed, tangent, height):
    """The left and the right side of a digit's box, in pixels, at half its height: straight for an
    upright design, and leaning with a leaning one."""
    at = [x - tangent * (height / 2 - y) for _, polygons in placed for p in polygons for x, y in p]
    return min(at), max(at)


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

def digit_gap(rule, inside, k):
    """The gap between two digits side by side, in whole pixels: DESIGNS' rule at k pixels a unit."""
    kind, times = rule
    return max(1, half_up(times * (inside if kind == 'inside' else k)))


def measure(design, rule, k):
    """The design's digits at scale k, without their coverage: (hinted, the parts of each digit
    placed in its glyph, metrics, the columns' numbers, the space inside a digit)."""
    height = half_up(HIGH * k)
    hinted = Hinted(design, k, height)
    tangent = lean(design['settings'])
    digits, whites, widths, leads, spans, middles = [], [], [], [], [], []
    for digit in design['digits']:
        placed = hinted.place(digit)
        whites += inside_whites(placed)
        # Every part's box is on whole pixels (Hinted.place), so the ink's is.
        left = half_up(min(box(p)[0] for _, p in placed))
        right = half_up(max(box(p)[2] for _, p in placed))
        # The watch draws a glyph only from its pen position to its advance, cutting ink outside it
        # (measured in the simulator: a negative xoffset is cut too), so the glyph is the ink's box.
        shifted = [(e, [[(x - left, y) for x, y in p] for p in polygons]) for e, polygons in placed]
        a, b = sides(shifted, tangent, height)
        digits.append(shifted)
        widths.append(right - left)
        leads.append(half_up(a * SUBPIXELS))
        spans.append(half_up((b - a) * SUBPIXELS))
        # The middle column: the stem, a leaning one's middle at half its height; or the dots of 0 and 8.
        stem = next((box(p) for e, p in shifted if e['role'] == 'bar'), None)
        middles.append((stem[0] + stem[2]) / 2 if stem else (a + b) / 2)
    # Where the dots overlap their bars on average (Notation) there is no space inside.
    inside = max(0, sum(whites) / len(whites))
    gap = digit_gap(rule, inside, k)
    metrics = metrics_of(height, gap, widths, leads, spans)
    return hinted, digits, metrics, columns_of(gap, widths, middles), inside


def columns_of(gap, widths, middles):
    """What Premium's columns are placed by, in pixels (#22): [from the tens' middle column to the
    ones'; then, for each digit in the tens' column, its ink's left edge from the middle of the screen].

    Each digit is placed by its middle column (`middles`, from its ink's left edge), and the two
    columns are as far to the left of the screen's middle as to its right, and stand still. The slot
    of the widest digit is one digit gap from the other column's, up to a pixel more so that both
    sides are equal. The stems are on whole or on half pixels, all alike, and so is the column; a 0 or
    an 8 may fall between them, and goes to the nearest pixel, a half to the left."""
    near = 1e-9
    reach = (gap + max(w - m for w, m in zip(widths, middles)) + max(middles)) / 2
    part = middles[1] % 1
    side = math.ceil(reach - part - near) + part
    return [half_up(2 * side)] + [half_up(-side - m - near) for m in middles]


def metrics_of(height, gap, widths, leads, spans):
    """A font's row of FontMetrics, in pixels, and the last twenty numbers in SUBPIXELS of one:
    [a digit's height; the digit gap; one line's gap between hours and minutes; stacked, from the
    common line to a digit; stacked, between the rows; the ink widths of 0 to 9; their leads, from
    the ink's left edge to the box's left side; their spans, from the box's left side to its right].
    A box is the ink's own for an upright design (lead 0), and leans with a leaning one (sides)."""
    return [height, gap, half_up(GROUPS * gap), half_up(BESIDE * gap), half_up(ROWS * gap)] + widths + leads + spans


def place(layout, screen, m, digits):
    """source/utils/Layout.mc's place, repeated: the top left of each of the four digits' ink.
    Monkey C's integer division truncates; every operand here is positive, so floor."""
    _, across, down = screen
    height = m[HEIGHT]
    w = [m[WIDTHS + d] for d in digits]
    if layout in STACKS:
        top = (down - (2 * height + m[BETWEEN_ROWS])) // 2
        bottom = top + height + m[BETWEEN_ROWS]
        if layout == 'Columns':     # premium/source/Columns.mc's place
            x = [across // 2 + m[STARTS + d] for d in digits]
            return [(x[0], top), (x[1] + m[APART], top), (x[2], bottom), (x[3] + m[APART], bottom)]
        line = (across + max(w[0], w[2]) - max(w[1], w[3])) // 2
        tens, ones = line - m[TO_LINE], line + m[TO_LINE]
        return [(tens - w[0], top), (ones, top), (tens - w[2], bottom), (ones, bottom)]
    y = (down - height) // 2
    side = (across * SUBPIXELS - width_in_line(m, digits)) // 2
    out = []
    for d, gap in zip(digits, (m[GAP], m[HOURS_TO_MINUTES], m[GAP], 0)):
        out.append(((side - m[LEADS + d] + SUBPIXELS // 2) // SUBPIXELS, y))
        side += m[SPANS + d] + gap * SUBPIXELS
    return out


def width_in_line(m, digits):
    """How wide a time is in one line, in SUBPIXELS of a pixel: its digits' boxes and the three gaps."""
    return sum(m[SPANS + d] for d in digits) + (2 * m[GAP] + m[HOURS_TO_MINUTES]) * SUBPIXELS


def on_screen(screen, x0, y0, x1, y1):
    """source/utils/Layout.mc's onScreen, repeated: whether the box, pixel edges, is on the
    screen: a round one's circle holds all four corners, a rectangle's edges the box."""
    shape, width, height = screen
    if shape == 'rectangle':
        return x0 >= 0 and y0 >= 0 and x1 <= width and y1 <= height
    return all((2 * x - width) ** 2 + (2 * y - width) ** 2 <= width * width for x in (x0, x1) for y in (y0, y1))


def fits(screen, m, layouts=LAYOUTS):
    """Whether every time of day is on the screen in the layouts, as LayoutTest checks it: each
    digit's ink, and one pixel more below, since the simulator draws a glyph a pixel lower."""
    return all(on_screen(screen, x, y, x + m[WIDTHS + d], y + m[HEIGHT] + 1)
               for layout in layouts for digits in TIMES
               for (x, y), d in zip(place(layout, screen, m, digits), digits))


TIMES = [(h // 10, h % 10, m // 10, m % 10) for h in range(24) for m in range(60)]


def widest(m):
    """The widest the time is in one line, in pixels, over the 1,440 times."""
    return max(width_in_line(m, t) for t in TIMES) / SUBPIXELS


def scales(design, rule, screen):
    """The scales `size` tries, in pixels per design unit, the largest first."""
    _, across, down = screen
    highest = TALLEST * down / HIGH
    k = min(highest, 1.03 * highest * WIDEST * across / widest(measure(design, rule, highest)[2]))
    while True:
        yield k
        k *= 0.995


def size(design, rule, screen):
    """The scale a font starts from, in pixels per design unit: the first that fits, coming down in
    steps of half a per cent, so that the widest time in one line takes at most WIDEST of the width,
    and no digit is higher than TALLEST of the height. It comes down from 3 % above what the width at
    the largest digit asks for, since the gaps and the digits' boxes are whole pixels at each scale.
    So a scale between two steps may fit and be a little larger."""
    return next(k for k in scales(design, rule, screen)
                if widest(measure(design, rule, k)[2]) <= WIDEST * screen[1] + 1e-9)


def clear(digits, metrics):
    """The white between a dot and its stem at the narrowest, over a font's ten digits: how many clear pixels
    are between the ink of the one and that of the other, each drawn alone, along the row or the column or
    across a corner. 0 when some of their pixels are neighbours, and None when the two share a pixel, as in
    the designs whose strokes touch."""
    def ends(part, digit):
        glyph = coverage([part], metrics[WIDTHS + digit], metrics[HEIGHT])
        rows = [glyph.crop((0, y, glyph.width, y + 1)).getbbox() for y in range(glyph.height)]
        return [(r[0], r[2]) if r else None for r in rows]

    least = None
    for digit, placed in enumerate(digits):
        stem = next((ends(part, digit) for part in placed if part[0]['role'] == 'bar'), None)
        for part in placed if stem else []:
            side = part[0].get('side')
            if not side:
                continue
            for y, dot in enumerate(ends(part, digit)):
                for z, bar in enumerate(stem) if dot else []:
                    if not bar:
                        continue
                    across = dot[0] - bar[1] if side > 0 else bar[0] - dot[1]
                    if z == y and across < 0:
                        return None
                    white = max(across, abs(z - y) - 1)
                    least = white if least is None else min(least, white)
    return least


def touching(glyphs, m):
    """The pairs of digits that touch, one after the other in one line, a digit gap apart: with no
    clear pixel between their ink in some row, the rows above and below it counted, so that not even
    corners meet. At the closest the pair can be placed: a leaning design's positions round either way."""
    edges = []
    for glyph in glyphs:
        rows = [glyph.crop((0, y, glyph.width, y + 1)).getbbox() for y in range(glyph.height)]
        edges.append([(r[0], r[2]) if r else None for r in rows])
    out = []
    for a in range(10):
        for b in range(10):
            step = (m[LEADS + a] + m[SPANS + a] + m[GAP] * SUBPIXELS - m[LEADS + b]) // SUBPIXELS
            clear = min(step + right[0] - left[1]
                        for y, left in enumerate(edges[a]) if left
                        for right in edges[b][max(0, y - 1):y + 2] if right)
            if clear < 1:
                out.append(f'{a}{b}')
    return out


def draw_font(slug, design, screen):
    """One font: (the parts of each digit, metrics, the columns' numbers, the white between dot rows, how
    much smaller than its starting size it is drawn, and the space inside a digit).

    At its starting size (size) unless that puts some time off the screen; then a hundredth smaller
    at a time until every time fits."""
    if slug not in DESIGNS:
        sys.exit(f"tools/make-fonts.py: {slug} has no digit gap in DESIGNS")
    k0 = size(design, DESIGNS[slug], screen)
    for step in range(50):
        hinted, digits, metrics, columns, inside = measure(design, DESIGNS[slug], k0 * (1 - step / 100))
        if fits(screen, metrics):
            break
    else:
        sys.exit(f'{font_id(slug)} on {directory(screen)}: no scale down to half its size fits the screen')
    return digits, metrics, columns, hinted.row_gap, step, inside


def drawn(name, digits, metrics):
    """The ten glyphs' coverage; the tool stops if two of them would touch side by side."""
    glyphs = [coverage(placed, metrics[WIDTHS + d], metrics[HEIGHT]) for d, placed in enumerate(digits)]
    pairs = touching(glyphs, metrics)
    if pairs:
        sys.exit(f'{name}: digits touch side by side: {", ".join(pairs)}')
    return glyphs


def bounded(screen, m, layouts):
    """Whether every stacked time takes at most WIDEST of a rectangle's width, as one line does, and of
    its height. Its corners are round (the Venu X1's by some 60 px), so digits up to its edges would
    lose theirs. A round screen has no such bound: its circle is the bound (fits)."""
    shape, across, down = screen
    if shape != 'rectangle':
        return True
    if 2 * m[HEIGHT] + m[BETWEEN_ROWS] > WIDEST * down:
        return False
    for layout in layouts:
        for d in TIMES:
            at = place(layout, screen, m, d)
            left = min(at[0][0], at[2][0])
            right = max(at[1][0] + m[WIDTHS + d[1]], at[3][0] + m[WIDTHS + d[3]])
            if right - left > WIDEST * across:
                return False
    return True


def largest_scales(screen):
    """The scales `largest` tries, the largest first."""
    return (LARGEST * screen[2] / HIGH * (1 - step / 200) for step in range(200))


def largest(design, rule, screen, layouts):
    """The largest digits with which every time fits the screen, stacked in each of the layouts:
    (the parts of each digit, Premium's metrics). The first size that does, coming down from LARGEST
    of the height in steps of half a per cent of that. The gaps are whole pixels at each size, so a
    size between two steps may fit and be a pixel larger."""
    for k in largest_scales(screen):
        _, digits, metrics, columns, _ = measure(design, rule, k)
        metrics = metrics + columns
        if bounded(screen, metrics, layouts) and fits(screen, metrics, layouts):
            return digits, metrics
    sys.exit(f'no stacked time fits {directory(screen)}')


def largest_fonts(slug, design, screen):
    """A design's largest fonts, {name: (the parts of each digit, metrics)}: one for both alignments,
    unless the columns' digits could be more than SHARED larger; then the columns have their own, and
    the other is as large as the centre line allows."""
    name = f'{font_id(slug)}Largest'
    both = largest(design, DESIGNS[slug], screen, STACKS)
    columns = largest(design, DESIGNS[slug], screen, ('Columns',))
    if both[1][HEIGHT] >= (1 - SHARED) * columns[1][HEIGHT]:
        return {name: both}
    return {name: largest(design, DESIGNS[slug], screen, ('Stacked',)), f'{name}Columns': columns}


def typeset(name, glyphs):
    """The .fnt and the sheet: the ten glyphs in one row, a pixel apart."""
    gap = 1
    height = glyphs[0].height
    sheet = Image.new('L', (sum(g.width + gap for g in glyphs), height + gap), 0)
    lines = []
    x = 0
    for i, glyph in enumerate(glyphs):
        sheet.paste(glyph, (x, 0))
        lines.append(f'char id={48 + i} x={x} y=0 width={glyph.width} height={height} '
                     f'xoffset=0 yoffset=0 xadvance={glyph.width} page=0 chnl=15')
        x += glyph.width + gap
    text = '\n'.join([
        f'info face="{name}" size={height} bold=0 italic=0 charset="" unicode=0 stretchH=100 '
        'smooth=1 aa=1 padding=0,0,0,0 spacing=1,1',
        f'common lineHeight={height} base={height} scaleW={sheet.width} scaleH={sheet.height} pages=1 packed=0',
        f'page id=0 file="{name}.png"',
        f'chars count={len(glyphs)}'] + lines) + '\n'
    return {f'{name}.fnt': text, f'{name}.png': sheet}


def fonts(geometry, screen, count=False):
    """What the screen's fonts directories hold, Lite's and Premium's, each {file name: text or image},
    and a report of each, with the white between a dot and its stem if it is to be counted (clear)."""
    lite, premium = {}, {}
    metrics, all_metrics = {}, {}
    report, premium_report = [], []
    for slug, design in geometry['designs'].items():
        name = font_id(slug)
        digits, m, columns, row_gap, smaller, inside = draw_font(slug, design, screen)
        glyphs = drawn(f'{name} on {directory(screen)}', digits, m)
        in_lite = slug in LITE_DESIGNS
        (lite if in_lite else premium).update(typeset(name, glyphs))
        if in_lite:
            metrics[name] = m
        shrunk = f', {smaller} % under its starting size to fit' if smaller else ''
        white = ''
        if count:
            pixels = clear(digits, m)
            white = ' dots touch their stems;' if pixels is None else f' {pixels} clear between a dot and its stem;'
        line = (f'{name}: {m[HEIGHT]} px high{shrunk}; {inside:.2f} inside a digit, digit gap {m[GAP]},'
                f' hours to minutes {m[HOURS_TO_MINUTES]}; stacked, tens to ones {2 * m[TO_LINE]},'
                f' rows {m[BETWEEN_ROWS]} apart; the widest time {widest(m):.1f},'
                f' {100 * widest(m) / screen[1]:.1f} % of the width; dot rows {row_gap} apart;{white}'
                f' ink widths {m[WIDTHS:LEADS]}')
        (report if in_lite else premium_report).append(line)
        all_metrics[name] = m + columns
        if not fits(screen, m + columns, ('Columns',)):
            sys.exit(f'{name} on {directory(screen)}: not every time fits the screen in columns')
        premium_report.append(f'{name}: columns {columns[0]} apart')
        for name, (digits, m) in largest_fonts(slug, design, screen).items():
            premium.update(typeset(name, drawn(f'{name} on {directory(screen)}', digits, m)))
            all_metrics[name] = m
            premium_report.append(f'{name}: {m[HEIGHT]} px high; digit gap {m[GAP]}; tens to ones {2 * m[TO_LINE]},'
                                  f' rows {m[BETWEEN_ROWS]} apart; columns {m[APART]} apart')
    lite['metrics.json'] = table(metrics)
    lite['fonts.xml'] = declarations(
        list(metrics), ['    <jsonData id="FontMetrics" filename="metrics.json"/>'],
        'FontMetrics: per font the sizes and the spacing the face places its digits by\n'
        '         (source/utils/Layout.mc).')
    names = [font_id(slug) for slug in geometry['designs']]
    for name in names:
        premium[f'{name}Metrics.json'] = table({n: m for n, m in all_metrics.items() if design_of(n) == name})
    premium['fonts.xml'] = declarations(
        [n for n in all_metrics if n not in metrics],
        [f'    <jsonData id="{name}Metrics" filename="{name}Metrics.json"/>' for name in names]
        + ['    <jsonData id="FontMetrics">{}</jsonData>'],
        "Premium's own designs, and the stacked time's largest digits of every design. For each design, Lite's\n"
        "         too, its fonts' metrics, with the columns' numbers (premium/source/Columns.mc). Lite's table of\n"
        "         all its fonts, FontMetrics, is not read in Premium, so it is left empty.")
    return (lite, report), (premium, premium_report)


def design_of(name):
    """The design a font is of, by its name: Abacus for AbacusLargestColumns."""
    return name.split('Largest')[0]


def table(metrics):
    """The metrics of some fonts, as a JSON file: a line for each."""
    return '{\n' + ',\n'.join(f'  {json.dumps(n)}: {json.dumps(m)}' for n, m in metrics.items()) + '\n}\n'


def committed(screen, edition, root=None):
    """The metrics of every font that an edition's build has for a screen, by its name, as committed: Lite's
    ('') in one table, Premium's in one for each design. The files are taken from what the edition's fonts.xml
    declares, as the build does."""
    home = os.path.join(root or ROOT, edition, directory(screen), 'fonts')
    out = {}
    for e in ET.parse(os.path.join(home, 'fonts.xml')).getroot().iter('jsonData'):
        if e.get('filename'):
            with open(os.path.join(home, e.get('filename')), encoding='utf-8') as f:
                out.update(json.load(f))
    return out


def declarations(names, tables, note):
    """The fonts.xml that declares the fonts named, and the tables of metrics."""
    return ('<resources>\n    ' + NOTE + '\n'
            f'    <!-- {note} -->\n'
            '    <fonts>\n' + ''.join(
                f'        <font id="{n}" filename="{n}.fnt" antialias="true"/>\n' for n in names) +
            '    </fonts>\n' + ''.join(line + '\n' for line in tables) + '</resources>\n')


# Where each edition's resources are, in the order of what `fonts` returns: Lite's at the top, for both
# editions, and Premium's own.
EDITIONS = ('', 'premium')


def directory(screen):
    shape, width, height = screen
    return f'resources-{shape}-{width}x{height}'


def obsolete():
    """Every resources-<qualifier>/fonts directory, Lite's or Premium's, that holds files and is no
    screen's in SCREENS."""
    expected = {directory(screen) for screen in SCREENS}
    homes = [h for edition in EDITIONS for h in sorted(glob.glob(os.path.join(ROOT, edition, 'resources-*', 'fonts')))]
    return [h for h in homes if os.path.basename(os.path.dirname(h)) not in expected
            and set(os.listdir(h)) - {'.DS_Store'}]


def misplaced():
    """Every font file, and every XML file that declares a font or a table of metrics, in a resource directory
    of either edition but outside the directories this tool writes (which main compares file by file)
    and the obsolete ones: [(path, why)]."""
    ours = [os.path.join(ROOT, edition, directory(screen), 'fonts') for edition in EDITIONS for screen in SCREENS]
    ours += obsolete()
    out = []
    for edition in EDITIONS + ('lite',):
        for root in sorted(glob.glob(os.path.join(ROOT, edition, 'resources*'))):
            for home, directories, files in os.walk(root):
                directories[:] = sorted(d for d in directories if os.path.join(home, d) not in ours)
                for name in sorted(files):
                    path = os.path.join(home, name)
                    kind = os.path.splitext(name)[1].lower()
                    if kind in ('.fnt', '.ttf', '.otf'):
                        out.append((path, 'is a font'))
                    elif kind == '.xml':
                        try:
                            elements = list(ET.parse(path).getroot().iter())
                        except ET.ParseError:
                            out.append((path, 'cannot be read as XML'))
                            continue
                        if any(e.tag == 'font' or e.tag == 'jsonData' and (e.get('id') or '').strip().endswith('Metrics')
                               for e in elements):
                            out.append((path, 'declares a font or its metrics'))
    return out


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
    own = {'fonts.xml'} | set(re.findall(r'filename="(\w+\.json)"', text))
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
    if list(geometry['designs']) != list(DESIGNS):
        sys.exit('design/geometry.json has other designs than DESIGNS in tools/make-fonts.py, or in another order: '
                 + ', '.join(geometry['designs']))
    changed = stale(geometry)
    if changed:
        sys.exit('design/geometry.json is older than what it was exported from: '
                 + ', '.join(changed) + '.\nRun make fonts-geometry, then make fonts.')
    wrong = 0
    for screen, edition, (files, report) in ((s, e, f) for s in SCREENS for e, f in zip(EDITIONS, fonts(geometry, s, arguments == ['--report']))):
        where = os.path.join(edition, directory(screen))
        if arguments == ['--report']:
            print(where)
            print('\n'.join('  ' + line for line in report))
            continue
        home = os.path.join(ROOT, where, 'fonts')
        there = set(os.listdir(home)) if os.path.isdir(home) else set()
        bad = [f for f, content in files.items() if not same(os.path.join(home, f), content)]
        stray = sorted(there - set(files) - {'.DS_Store'})
        if check:
            for f in bad + stray:
                print(f"  FAIL  {where}/fonts/{f} must be what tools/make-fonts.py draws"
                      + (", which draws no such file" if f in stray else ""))
            wrong += len(bad) + len(stray)
            if not bad and not stray:
                print(f"  OK    {where}/fonts: {len(files)} files")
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
        print(f"  {where}/fonts: {len(files)} files, {len(bad)} written, {len(stray)} removed")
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
    for path, why in misplaced() if arguments != ['--report'] else []:
        print(f"  FAIL  {os.path.relpath(path, ROOT)} {why}, and a build could take it: only the fonts directories"
              " of the screens in SCREENS may have any; remove it by hand")
        wrong += 1
    if wrong:
        sys.exit(f"\n{wrong} PROBLEM(S)" + (": run make fonts\n" if check else "\n"))


if __name__ == '__main__':
    main(sys.argv[1:])

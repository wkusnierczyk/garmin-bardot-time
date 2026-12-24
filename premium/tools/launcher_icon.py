#!/usr/bin/env python3
"""BarDot Time Premium's launcher icon: Lite's, with a gold star in the upper right corner.

As a module, this is the renderer garmin-graphics-generator draws Premium's icons with, as
tools/launcher_icon.py is for Lite's: `make icons` runs its icons command with both, and this one
writes premium/resources-icon-<size>/ and the mapping block in premium.jungle.

As a script, it makes the checks that command does not:

  premium/tools/launcher_icon.py check     every icon holds what render() draws now, and is Lite's
                                           icon of that size but for the star

The digit is drawn by Lite's own renderer, not by a copy of it, so the editions can only differ by the
star. That is as large as in wkusnierczyk/garmin-matrix-time and as far from the top, and as near to
its place there as the digit allows: one pixel is left clear between the stem and the star's tip.

Needs Pillow, the version tools/requirements.txt pins.
"""
import importlib.util
import math
import os
import sys

GOLD = (0xFF, 0xAA, 0x00)       # one of the 64 colours of a MIP screen

# The star, in shares of the icon's edge: from its middle to a tip, and from the top and right edges to the
# circle through the tips. Then its inner corners' distance from the middle, as a share of a tip's.
RADIUS, INSET, INNER = 0.19, 0.04, 0.45
CLEAR = 1                       # the whole pixels between the stem and the star


def _lite():
    """tools/launcher_icon.py, by its path: this file has the same name, so it cannot be imported by it."""
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    spec = importlib.util.spec_from_file_location('lite_launcher_icon', os.path.join(root, 'tools', 'launcher_icon.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


LITE = _lite()


def corners(size):
    """The star's ten corners in an icon `size` pixels square, from the upper tip clockwise: (x, y) in pixels."""
    _, _, (left, _, width, *_) = LITE.layout(size)
    radius, reach = size * RADIUS, size * RADIUS * math.cos(math.pi / 10)       # to a tip; to the left one, across
    x = max(size * (1 - INSET) - radius, left + width + CLEAR + reach)
    y = size * INSET + radius
    out = []
    for i in range(10):
        far, angle = radius * (INNER if i % 2 else 1), math.pi * i / 5
        out.append((x + far * math.sin(angle), y - far * math.cos(angle)))
    return out


def star(size):
    """How much of each of the icon's pixels the star covers. A sample is in it where its centre is, as in
    Lite's coverage(), so no pixel beyond its corners has any of it."""
    from PIL import Image

    edge = size * LITE.SUPERSAMPLE
    points = [(x * LITE.SUPERSAMPLE, y * LITE.SUPERSAMPLE) for x, y in corners(size)]
    rows = []
    for j in range(edge):
        y, row = j + 0.5, bytearray(edge)
        crossed = sorted(x0 + (y - y0) * (x1 - x0) / (y1 - y0)
                         for (x0, y0), (x1, y1) in zip(points, points[1:] + points[:1]) if (y0 <= y) != (y1 <= y))
        for start, end in zip(crossed[::2], crossed[1::2]):
            first, after = math.ceil(start - 0.5), math.ceil(end - 0.5)
            row[first:after] = b'\xff' * (after - first)
        rows.append(bytes(row))
    return Image.frombytes('L', (edge, edge), b''.join(rows)).reduce(LITE.SUPERSAMPLE)


def render(size):
    """The icon, `size` pixels square."""
    image = LITE.render(size)
    image.paste(GOLD, (0, 0), star(size))
    return image


def strays(path):
    """How many pixels of a Premium icon differ from Lite's icon outside the star; None if the two cannot be
    compared."""
    from PIL import ImageChops

    ours, lites = LITE.pixels(path), LITE.pixels(os.path.relpath(path, 'premium'))
    if ours is None or lites is None or ours.size != lites.size or ours.width != ours.height:
        return None
    ours.paste(lites, (0, 0), star(ours.width).point(lambda covered: 255 * (covered > 0)))
    differ = ImageChops.difference(ours, lites)
    return sum(1 for pixel in differ.getdata() if any(pixel))


def check():
    """The files against this renderer, and against Lite's files: drawing one edition's icons alone would leave
    the other on an old drawing."""
    found = LITE.icons('premium')
    if not found:
        print('  FAIL  no premium/resources-icon-*/drawables/launcher_icon.png')
    count = (not found) + LITE.wrong(found, render, 'premium/tools/launcher_icon.py')
    for path in found:
        stray = strays(path)
        print(f"  {'FAIL' if stray != 0 else 'OK  '}  {path} is Lite's but for the star"
              + ('' if stray == 0 else ': one of the two is missing or of another size' if stray is None
                 else f': {stray} pixels differ'))
        count += stray != 0
    LITE.finish(count)


if __name__ == '__main__':
    if sys.argv[1:] != ['check']:
        sys.exit(__doc__)
    check()

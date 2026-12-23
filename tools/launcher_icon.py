#!/usr/bin/env python3
"""BarDot Time's launcher icon: the digit 9, two orange dots and a white stem, on black.

As a module, this is the renderer garmin-graphics-generator draws the icons with: `make icons`
runs its icons command with it, which reads each product's icon size from the SDK's device
definitions and writes resources-icon-<size>/, the fallback in resources/drawables/, the mapping
block in monkey.jungle and the table in docs/devices.md. The size is a property of the product,
not of its screen: the 390 px products alone ask for 54, 56, 60 and 70 px.

As a script, it makes the check that command does not:

  tools/launcher_icon.py check     every icon holds what render() draws now

The 9 has the Geometric style's proportions, but it is not one drawing scaled: layout() rounds its
parts to whole pixels at each size, so that every straight edge is sharp and the gaps stay clear at
40 px, also in the 64 colours of a MIP screen. render() draws any size, not only the watches'.

Each icon is drawn at its own size, supersampled and averaged down by whole blocks, so that
drawing again gives the same pixels. Needs Pillow, the version tools/requirements.txt pins.
"""
import glob
import math
import os
import sys

BACKGROUND = (0x00, 0x00, 0x00)
DOTS = (0xFF, 0x55, 0x00)       # one of the 64 colours of a MIP screen, as are the other two
STEM = (0xFF, 0xFF, 0xFF)

# The Geometric style, in units of a digit 92 high: the stem's width, a dot's diameter, the gap
# between them, and the radius of the stem's corners.
DIGIT, BAR, DOT, GAP, CORNER = 92, 17, 25, 6, 3
HEIGHT = 0.82                   # the digit's share of the icon's height

SUPERSAMPLE = 16
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def whole(x):
    """The nearest whole number, a half upwards. Python's round() takes a half to the even one."""
    return math.floor(x + 0.5)


def layout(size):
    """The shapes of an icon `size` pixels square: (left, top, width, height, corner radius, colour)
    for the upper dot, the middle dot and the stem, all but the radius in whole pixels."""
    scale = size * HEIGHT / DIGIT
    dot, bar, gap = (max(1, whole(part * scale)) for part in (DOT, BAR, GAP))
    height = whole(DIGIT * scale)
    height += (height - dot) % 2            # so that the middle dot, level with the stem's middle, is on whole pixels
    left, top = whole((size - dot - gap - bar) / 2), whole((size - height) / 2)
    return (
        (left, top, dot, dot, dot / 2, DOTS),
        (left, top + (height - dot) // 2, dot, dot, dot / 2, DOTS),
        (left + dot + gap, top, bar, height, min(bar / 2, max(0.5, CORNER * scale)), STEM),
    )


def coverage(width, height, radius):
    """How much of each pixel a rounded rectangle covers. A sample is in it where its centre is,
    so the shape is symmetric, which Pillow's own ellipse is not at every size."""
    from PIL import Image

    across, down, corner = width * SUPERSAMPLE, height * SUPERSAMPLE, radius * SUPERSAMPLE
    rows = []
    for j in range(down):
        into = corner - (min(j, down - 1 - j) + 0.5)        # how far the row is into the corners
        inset = corner - math.sqrt(corner ** 2 - into ** 2) if into > 0 else 0
        out = max(0, math.ceil(inset - 0.5))                # the samples left out at each end
        rows.append(bytes(out) + b'\xff' * (across - 2 * out) + bytes(out))
    return Image.frombytes('L', (across, down), b''.join(rows)).reduce(SUPERSAMPLE)


def render(size):
    """The icon, `size` pixels square."""
    from PIL import Image

    image = Image.new('RGB', (size, size), BACKGROUND)
    for left, top, width, height, radius, colour in layout(size):
        image.paste(colour, (left, top), coverage(width, height, radius))
    return image


def check():
    """garmin-graphics-generator icons --check looks at sizes and the mapping, not at pixels."""
    from PIL import Image

    icons = sorted(glob.glob(os.path.join(ROOT, 'resources-icon-*', 'drawables', 'launcher_icon.png')))
    wrong = 0 if icons else 1
    if not icons:
        print('  FAIL  no resources-icon-*/drawables/launcher_icon.png')
    for path in icons + [os.path.join(ROOT, 'resources', 'drawables', 'launcher_icon.png')]:
        name = os.path.relpath(path, ROOT)
        try:
            with Image.open(path) as image:
                # With the alpha: an icon of the right colours, all transparent, is an invisible one.
                same = (image.width == image.height
                        and image.convert('RGBA').tobytes() == render(image.width).convert('RGBA').tobytes())
        except (OSError, ValueError):   # missing, or a Git LFS pointer in a clone without LFS
            same = False
        print(f"  {'OK  ' if same else 'FAIL'}  {name}" + ('' if same else ' must be what tools/launcher_icon.py draws'))
        wrong += not same
    if wrong:
        sys.exit(f'\n{wrong} PROBLEM(S): run make icons\n')


if __name__ == '__main__':
    if sys.argv[1:] != ['check']:
        sys.exit(__doc__)
    check()

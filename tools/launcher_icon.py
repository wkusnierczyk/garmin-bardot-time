#!/usr/bin/env python3
"""BarDot Time's launcher icon. A placeholder for now: a white bar and a dot, on black.

As a module, this is the renderer garmin-graphics-generator draws the icons with: `make icons`
runs its icons command with it, which reads each product's icon size from the SDK's device
definitions and writes resources-icon-<size>/, the fallback in resources/drawables/, the mapping
block in monkey.jungle and the table in docs/devices.md. The size is a property of the product,
not of its screen: the 390 px products alone ask for 54, 56, 60 and 70 px.

As a script, it makes the check that command does not:

  tools/launcher_icon.py check     every icon holds what render() draws now

The real icon is issue #10's: replace what render() draws, then run make icons. Nothing else
changes.

Each icon is drawn at its own size, supersampled and averaged down by whole blocks, so that
drawing again gives the same pixels. Needs Pillow, the version tools/requirements.txt pins.
"""
import glob
import os
import sys

BACKGROUND = (0x00, 0x00, 0x00)
INK = (0xFF, 0xFF, 0xFF)

# The artwork, in a BOX x BOX square: the bar (left, top, right, bottom), and the dot (centre x,
# centre y, radius), level with the bar's top.
BOX = 60
BAR = (32, 10, 40, 50)
DOT = (22, 15, 5)

SUPERSAMPLE = 16
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def render(size):
    """The icon, `size` pixels square. A sample is in a shape where its centre is, so the dot is
    symmetric, which Pillow's own ellipse at a fractional place is not."""
    from PIL import Image

    big = size * SUPERSAMPLE
    unit = BOX / big                    # box units per sample
    left, top, right, bottom = BAR
    cx, cy, radius = DOT
    rows = []
    for j in range(big):
        y = (j + 0.5) * unit
        rows.append(bytes(
            255 if (left <= x < right and top <= y < bottom) or (x - cx) ** 2 + (y - cy) ** 2 <= radius ** 2 else 0
            for x in ((i + 0.5) * unit for i in range(big))))
    mask = Image.frombytes('L', (big, big), b''.join(rows)).reduce(SUPERSAMPLE)
    image = Image.new('RGB', (size, size), BACKGROUND)
    image.paste(INK, (0, 0, size, size), mask)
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

#!/usr/bin/env python3
"""Draw always-on's mesh, and count what always-on lights in a day.

In always-on an AMOLED watch turns its screen off when more than 10 % of the pixels are on, or one
is on for longer than 3 minutes. The face draws its digits in their places and lays a picture over
them, black with clear pixels in between (source/Mesh.mc): a pixel stays lit where x + y + minute is
a multiple of the period.

The pictures, one for each period in PICTURES: <directory>/drawables/mesh_<period>.png, black, and
clear where its own x + y is a multiple of the period, SIDE pixels a side; and drawables.xml, which
names them Mesh<period>. PERIOD, SIDE and MARGIN are read from source/Mesh.mc, the one place that
says them. The period of Mesh.load's picture must have a line in PICTURES.

The count is of the committed fonts and the committed picture, not of what they should be: for each
AMOLED screen, design and layout, every minute of a day is put together as the watch does it, the
digits by Layout.place (repeated in tools/make-fonts.py) and the picture by Mesh.left and Mesh.lay
(repeated here). It finds

  - the most pixels lit in one minute, as a share of the screen: of a round one's glass, not of the
    square around it. A pixel counts as lit unless it is black, so a digit's grey edges count whole.
    The simulator draws a glyph a pixel lower than asked; the count is the worse of the two;
  - the most minutes in a row any pixel is lit, from the last minutes of the day before to the end
    of the day, on a 24-hour and on a 12-hour clock; and the same if the digits stayed as they are at
    any time of day while the minutes went on. The pattern goes by the clock's minute, so a clock
    change by an odd number of minutes, which is not counted, can make it 2 minutes, once.

A share over LIMIT is refused, and so is a pixel lit two minutes in a row: the pattern moves by one
each minute, so that must not happen at all. Newer watches limit the light instead, to 10 % of a
white screen's, which is never more than the share of the pixels.

The AMOLED screens are those that monkey.jungle gives the picture; every other screen in
tools/make-fonts.py's SCREENS must leave out the code that is annotated (:amoled).

Usage:
  tools/always-on.py            draw the pictures
  tools/always-on.py --check    compare them with what would be drawn, and count
  tools/always-on.py --report   print the count of each font and layout; check nothing

Needs Pillow, as tools/make-fonts.py does.
"""
import importlib.util
import json
import math
import os
import re
import sys

from PIL import Image

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS)
# The periods that have a picture, and the resource directory of each. One for a period of 3, for
# digits too large for 2, is a line here, a branch in Mesh.load, and the directory in the jungle.
PICTURES = {2: 'resources-always-on'}
LIMIT = 10.0    # per cent of the screen's pixels
IN_A_ROW = 1    # minutes
DAY = 1440
# Runs are followed up to this many minutes, enough to tell what is over any limit.
LONGEST = 10

spec = importlib.util.spec_from_file_location('make_fonts', os.path.join(TOOLS, 'make-fonts.py'))
fonts = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fonts)


class Wrong(Exception):
    """What the count cannot be made of, or must not be."""


def constant(name):
    """A number in source/Mesh.mc."""
    with open(os.path.join(ROOT, 'source', 'Mesh.mc'), encoding='utf-8') as f:
        found = re.findall(rf'^\s*const {name} = (\d+);', f.read(), re.M)
    if len(found) != 1:
        raise Wrong(f'source/Mesh.mc must have one const {name}, a number; update tools/always-on.py with it')
    return int(found[0])


# ------------------------------------------------------------------ the pictures

def draw(period, side):
    """The picture: black, and clear where x + y is a multiple of the period."""
    if side % period or 60 % period:
        raise Wrong(f'a period of {period} must divide both SIDE, {side}, and 60')
    alpha = bytes(0 if (x + y) % period == 0 else 255 for y in range(side) for x in range(side))
    black = Image.new('L', (side, side), 0)
    return Image.merge('LA', (black, Image.frombytes('L', (side, side), alpha)))


def drawables(periods):
    lines = ''.join(f'    <bitmap id="Mesh{p}" filename="mesh_{p}.png" dithering="none"/>\n' for p in periods)
    return ('<drawables>\n    <!-- Written by tools/always-on.py (make always-on): do not edit. -->\n'
            '    <!-- Always-on\'s mesh, laid over the digits (source/Mesh.mc). -->\n' + lines + '</drawables>\n')


def pictures(side):
    """Every file this tool draws: {path from the root: text or image}."""
    files = {}
    for home in sorted(set(PICTURES.values())):
        periods = sorted(p for p, h in PICTURES.items() if h == home)
        files[f'{home}/drawables/drawables.xml'] = drawables(periods)
        for period in periods:
            files[f'{home}/drawables/mesh_{period}.png'] = draw(period, side)
    return files


def picture_of(period):
    path = os.path.join(ROOT, PICTURES[period], 'drawables', f'mesh_{period}.png')
    try:
        with Image.open(path) as image:
            return image.convert('RGBA')
    except OSError as error:
        raise Wrong(f'mesh_{period}.png cannot be read: {error}')


def clear_places(picture, period, side):
    """Where a picture is clear, as remainders of its own x + y by the period. Refused unless it is
    SIDE pixels a side, each black or clear, and the same wherever x + y has the same remainder, so
    that copies side by side go on with one pattern."""
    if picture.size != (side, side) or side % period:
        raise Wrong(f'the picture is {picture.size[0]} x {picture.size[1]}, not a multiple of {period}: SIDE is {side}')
    seen = {}
    for i, (r, g, b, a) in enumerate(picture.getdata()):
        if a not in (0, 255) or (a and (r, g, b) != (0, 0, 0)):
            raise Wrong(f'the picture has a pixel that is neither black nor clear, at {i % side}, {i // side}')
        if seen.setdefault((i % side + i // side) % period, a) != a:
            raise Wrong(f'the picture does not repeat every {period} pixels along x + y')
    return {place for place, a in seen.items() if a == 0}


# ------------------------------------------------------------------ the watch's rules, repeated

def left(x, y, minute, period):
    """source/Mesh.mc's left."""
    return x - (x + y + minute) % period


def covered(at, m, digits, minute, period, side, margin):
    """source/Mesh.mc's lay: the box its pictures cover, and where the first is."""
    x0 = min(at[0][0], at[2][0]) - margin
    y0 = at[0][1] - margin
    right = max(at[1][0] + m[fonts.WIDTHS + digits[1]], at[3][0] + m[fonts.WIDTHS + digits[3]]) + margin
    bottom = at[3][1] + m[fonts.HEIGHT] + margin
    x0 = left(x0, y0, minute, period)
    return x0, y0, x0 + math.ceil((right - x0) / side) * side, y0 + math.ceil((bottom - y0) / side) * side


# ------------------------------------------------------------------ the count

class Font:
    """A committed font: its metrics, and each digit's lit pixels."""

    def __init__(self, screen, name, metrics, sheet):
        self.screen, self.name, self.m = screen, name, metrics
        width = screen[1]
        self.glyphs = []    # per digit, its lit pixels as one number: bit y * width + x
        self.lit = []       # per digit, the same as (x, y)
        x = 0
        for w in metrics[fonts.WIDTHS:fonts.LEADS]:
            data = sheet.crop((x, 0, x + w, metrics[fonts.HEIGHT])).tobytes()
            lit = [(i % w, i // w) for i, value in enumerate(data) if value]
            self.lit.append(lit)
            self.glyphs.append(sum(1 << (y * width + x) for x, y in lit))
            x += w + 1

    def tallies(self, period):
        """Per digit, how many of its lit pixels have each remainder of x + y."""
        out = []
        for lit in self.lit:
            tally = [0] * period
            for x, y in lit:
                tally[(x + y) % period] += 1
            out.append(tally)
        return out


def committed(screen):
    """The fonts in a screen's directory."""
    home = os.path.join(ROOT, fonts.directory(screen), 'fonts')
    with open(os.path.join(home, 'metrics.json'), encoding='utf-8') as f:
        table = json.load(f)
    out = []
    for name, metrics in table.items():
        with Image.open(os.path.join(home, f'{name}.png')) as sheet:
            out.append(Font(screen, name, metrics, sheet.convert('L')))
    return out


def area(screen):
    """A screen's pixels: a round one's are those of its glass."""
    shape, width, height = screen
    return math.pi * width * height / 4 if shape == 'round' else width * height


def mesh_bits(width, rows, places, period):
    """For each remainder s, the pixels (x, y) a mesh leaves lit, where (x + y + s) falls on one of
    its clear places, as one number."""
    out = []
    for s in range(period):
        lines = []
        for r in range(period):     # the rows repeat every period too
            lines.append(sum(1 << x for x in range(width) if (x + r + s) % period in places))
        bits = 0
        for y in reversed(range(rows)):
            bits = bits << width | lines[y % period]
        out.append(bits)
    return out


def longest_run(frames):
    """The most frames in a row that light one same pixel, up to LONGEST."""
    runs, longest = [], 0
    for frame in frames:
        following = [frame]     # the pixels lit in the last 1, 2, 3 ... frames
        for before in runs[:LONGEST - 1]:
            if not before & frame:
                break
            following.append(before & frame)
        runs = following if frame else []
        longest = max(longest, len(runs))
    return longest


class Mesh:
    """The mesh as the watch lays it: its period, and where its picture is clear."""

    def __init__(self, period, places, side, margin):
        self.period, self.places, self.side, self.margin = period, places, side, margin


def lit_at(font, layout, time, lower, mesh, tallies):
    """How many pixels a time of day lights, each digit drawn `lower` pixels below its place."""
    m, digits, period = font.m, fonts.TIMES[time], mesh.period
    at = fonts.place(layout, font.screen, m, digits)
    x0, y0, x1, y1 = covered(at, m, digits, time % 60, period, mesh.side, mesh.margin)
    lit = 0
    for d, (x, y) in zip(digits, at):
        y += lower
        if x < x0 or y < y0 or x + m[fonts.WIDTHS + d] > x1 or y + m[fonts.HEIGHT] > y1:
            raise Wrong(f'{font.name}, {layout}: the mesh does not cover the digits at {clock(time)}')
        lit += sum(tallies[d][(place - (x + y - x0 - y0)) % period] for place in mesh.places)
    return lit


class Count:
    """One font in one layout over a day: the most pixels lit in a minute, as a share, and when;
    the longest a pixel stays lit; and the longest with the digits unchanged as the minutes go on."""

    def __init__(self, font, layout, mesh):
        m, width, period = font.m, font.screen[1], mesh.period
        tallies = font.tallies(period)
        most, time = max((max(lit_at(font, layout, t, lower, mesh, tallies) for lower in (0, 1)), -t)
                         for t in range(DAY))
        self.share, self.at = 100 * most / area(font.screen), clock(-time)

        placed = []     # per time of day, the digits' pixels, the rows counted from the top digit's
        for time, digits in enumerate(fonts.TIMES):
            at = fonts.place(layout, font.screen, m, digits)
            top = at[0][1]      # the same at every time
            glyphs = [font.glyphs[d] << ((y - top) * width + x) for d, (x, y) in zip(digits, at)]
            union = glyphs[0] | glyphs[1] | glyphs[2] | glyphs[3]
            if sum(glyphs) != union:
                raise Wrong(f'{font.name}, {layout}: digits overlap at {clock(time)}')
            placed.append(union)
        meshes = mesh_bits(width, 2 * m[fonts.HEIGHT] + m[fonts.BETWEEN_ROWS], mesh.places, period)

        def frame(minute, bits):
            # A picture is clear by its own x + y: the screen's, less its corner's.
            return bits & meshes[(top - left(0, 0, minute, period)) % period]

        days = [placed, [placed[(t // 60 % 12 or 12) * 60 + t % 60] for t in range(DAY)]]
        self.run = max(longest_run(frame(t % 60, day[t % DAY]) for t in range(-LONGEST, DAY)) for day in days)
        # Every pixel any time of day lights, lit all along: no unchanged digits can be lit for longer.
        every = 0
        for bits in placed:
            every |= bits
        self.still = longest_run(frame(t % 60, every) for t in range(60 + LONGEST))


def clock(time):
    return f'{time // 60:02d}:{time % 60:02d}'


def amoled():
    """The screens monkey.jungle gives the picture. Every other must leave (:amoled) out."""
    with open(os.path.join(ROOT, 'monkey.jungle'), encoding='utf-8') as f:
        jungle = f.read()
    meshed, without = [], []
    for screen in fonts.SCREENS:
        family = fonts.directory(screen)[len('resources-'):]
        picture = re.search(rf'^{family}\.resourcePath = .*;{re.escape(PICTURES[constant("PERIOD")])}$', jungle, re.M)
        out = re.search(rf'^{family}\.excludeAnnotations = .*;amoled$', jungle, re.M)
        if bool(picture) == bool(out):
            raise Wrong(f'monkey.jungle must either give {family} the mesh or leave (:amoled) out of it')
        (meshed if picture else without).append(screen)
    return meshed, without


def main(arguments):
    if arguments not in ([], ['--check'], ['--report']):
        sys.exit(__doc__)
    try:
        problems = run(arguments[0] if arguments else '')
    except Wrong as error:
        sys.exit(f'  FAIL  {error}\n\n1 PROBLEM')
    if problems:
        sys.exit(f'\n{problems} PROBLEM(S)')


def run(mode):
    period, side, margin = constant('PERIOD'), constant('SIDE'), constant('MARGIN')
    if period not in PICTURES:
        raise Wrong(f'a period of {period} has no picture: PICTURES in tools/always-on.py')
    problems = 0
    if mode != '--report':
        for path, content in pictures(side).items():
            full = os.path.join(ROOT, path)
            same = fonts.same(full, content)
            if mode == '--check':
                print(f'  {"OK  " if same else "FAIL"}  {path}' + ('' if same else ' must be what make always-on draws'))
                problems += not same
            elif not same:
                os.makedirs(os.path.dirname(full), exist_ok=True)
                if isinstance(content, str):
                    with open(full, 'w', encoding='utf-8') as f:
                        f.write(content)
                else:
                    content.save(full, optimize=True)
                print(f'  {path} written')
        if not mode:
            return 0
    mesh = Mesh(period, clear_places(picture_of(period), period, side), side, margin)
    for screen in amoled()[0]:
        family = fonts.directory(screen)[len('resources-'):]
        counts = [(Count(font, layout, mesh), font.name, layout)
                  for font in committed(screen) for layout in fonts.LAYOUTS]
        if mode == '--report':
            print(family)
            for count, name, layout in counts:
                print(f'  {name}, {layout}: at most {count.share:.2f} % lit, at {count.at};'
                      f' a pixel at most {count.run} min in a row, {count.still} with the digits unchanged')
            continue
        worst, name, layout = max(counts, key=lambda c: c[0].share)
        longest, still = max(c[0].run for c in counts), max(c[0].still for c in counts)
        good = worst.share <= LIMIT and max(longest, still) <= IN_A_ROW
        problems += not good
        print(f'  {"OK  " if good else "FAIL"}  {family}: at most {worst.share:.2f} % of the pixels lit'
              f' ({name}, {layout}, {worst.at}; the limit is {LIMIT:.0f}), a pixel at most {longest} min in a row,'
              f' {still} with the digits unchanged (the limit is {IN_A_ROW})')
    return problems


if __name__ == '__main__':
    main(sys.argv[1:])

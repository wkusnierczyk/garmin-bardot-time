#!/usr/bin/env python3
"""Draw always-on's mesh, and count what always-on lights in a day.

In always-on an AMOLED watch turns its screen off when more than 10 % of the pixels are on, or one
is on for longer than 3 minutes. The face draws its digits in their places and lays a picture over
them, black with clear pixels in between (source/Mesh.mc): a pixel stays lit where x + y + minute is
a multiple of the period.

The pictures, one for each period in PICTURES: <directory>/drawables/mesh_<period>.png, black, and
clear where its own x + y is a multiple of the period, SIDE pixels a side; and drawables.xml, which
names them Mesh<period>. PERIOD, SIDE and MARGIN are read from source/Mesh.mc, the one place that
says them. Premium's largest digits (#22) have longer periods, in premium/source/LargestMesh.mc:
PERIOD, and LONGER_PERIOD for the DENSEST design where 1 pixel in PERIOD would be over the limit, on the
screens premium.jungle gives that picture. Each period must have a line in PICTURES.

The count is of the committed fonts and the committed pictures, not of what they should be: for each
AMOLED screen, design and layout, and in Premium both alignments of the stacked time in both sizes,
every minute of a day is put together as the watch does it, on a 24-hour watch and on a 12-hour one with its
am and pm bars, in Premium in each of their three places (#51), the
digits by Layout.place and the bars by Marks.place (both repeated in tools/make-fonts.py) and the picture by Mesh.left and Mesh.lay
(repeated here). It finds

  - the most pixels lit in one minute, as a share of the screen: of a round one's glass, not of the
    square around it. A pixel counts as lit unless it is black, so a digit's grey edges count whole, and so
    does the grey bar, the one of am and pm that does not hold.
    The simulator draws a glyph a pixel lower than asked; the count is the worse of the two;
  - the most minutes in a row any pixel is lit, from the last minutes of the day before to the end
    of the day; and the same if the digits stayed as they are at
    any time of day while the minutes went on. The pattern goes by the clock's minute, so a clock
    change by a number of minutes that brings the same pattern round again, which is not counted, can
    make it 2 minutes, once.

A share over LIMIT is refused, and so is a pixel lit two minutes in a row: the pattern moves by one
each minute, so that must not happen at all. Newer watches limit the light instead, to 10 % of a
white screen's, which is never more than the share of the pixels.

The AMOLED screens are those that monkey.jungle gives the picture; every other screen in
tools/make-fonts.py's SCREENS must leave out the code that is annotated (:amoled). premium.jungle must
give Premium's picture to the same screens, and to no other, and the one for LONGER_PERIOD to none but
those.

Usage:
  tools/always-on.py            draw the pictures
  tools/always-on.py --check    compare them with what would be drawn, look for any other that is
                                named as they are, and count
  tools/always-on.py --report   print the count of each font and layout; check nothing

Needs Pillow, as tools/make-fonts.py does.
"""
import glob
import importlib.util
import math
import os
import re
import sys
import xml.etree.ElementTree as ET

from PIL import Image

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS)
# The periods that have a picture, and the resource directory of each: 3 is for Premium's largest
# digits, too large for 2, and 4 for the densest of those on a rectangular screen, too large for 3; both in
# Premium's resources, so that Lite does not carry them. Another is a line here, a branch in Mesh.load or
# LargestMesh.id, and the directory in the jungle.
PICTURES = {2: 'resources-always-on', 3: 'premium/resources-always-on', 4: 'premium/resources-always-on-rectangle'}
# The files that say the mesh: both editions', and Premium's for its largest digits.
MESH, LARGEST_MESH = 'source/Mesh.mc', 'premium/source/LargestMesh.mc'
LITE, PREMIUM = 'Lite', 'Premium'
LIMIT = 10.0    # per cent of the screen's pixels
IN_A_ROW = 1    # minutes
DAY = 1440
# How the time is shown: on a 24-hour watch, or on a 12-hour one with the am and pm bars in one of their places,
# which are numbered as the setting has them (tools/make-fonts.py's PLACINGS).
FULL_DAY = None
SHOWN = {FULL_DAY: '24 hours', 0: 'am and pm side by side', 1: 'am above pm', 2: 'am and pm under the time'}
# Runs are followed up to this many minutes, enough to tell what is over any limit.
LONGEST = 10

spec = importlib.util.spec_from_file_location('make_fonts', os.path.join(TOOLS, 'make-fonts.py'))
fonts = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fonts)


class Wrong(Exception):
    """What the count cannot be made of, or must not be."""


def constant(name, path=MESH):
    """A number in source/Mesh.mc, or in another file."""
    with open(os.path.join(ROOT, path), encoding='utf-8') as f:
        found = re.findall(rf'^\s*const {name} = (\d+);', f.read(), re.M)
    if len(found) != 1:
        raise Wrong(f'{path} must have one const {name}, a number; update tools/always-on.py with it')
    return int(found[0])


def densest():
    """The design that LargestMesh gives the longer period, as its fonts are named."""
    with open(os.path.join(ROOT, LARGEST_MESH), encoding='utf-8') as f:
        found = re.findall(r'^\s*const DENSEST = Designs\.(\w+);', f.read(), re.M)
    if len(found) != 1:
        raise Wrong(f'{LARGEST_MESH} must have one const DENSEST, a design; update tools/always-on.py with it')
    return fonts.font_id(found[0].replace('_', '-').lower())


def given(jungle, screen, period):
    """Whether a jungle gives a screen the picture for the period."""
    family = fonts.directory(screen)[len('resources-'):]
    with open(os.path.join(ROOT, jungle), encoding='utf-8') as f:
        return bool(re.search(rf'^{family}\.resourcePath = .*;{re.escape(PICTURES[period])}$', f.read(), re.M))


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


def misplaced(files):
    """The XML files of either edition's resource directories, but those this tool draws, that declare a
    picture by a name of the mesh's: a build could take it in place of the tool's, and Lite one of
    Premium's."""
    out = []
    for edition in fonts.EDITIONS + ('lite',):
        for path in sorted(glob.glob(os.path.join(ROOT, edition, 'resources*', '**', '*.xml'), recursive=True)):
            name = os.path.relpath(path, ROOT)
            if name not in files and any(re.fullmatch(r'Mesh\d*', (e.get('id') or '').strip())
                                         for e in ET.parse(path).getroot().iter('bitmap')):
                out.append(name)
    return out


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


def covered(at, m, digits, minute, period, side, margin, bar=None):
    """source/Mesh.mc's lay: the box its pictures cover, and where the first is. On a 12-hour watch `at` has the
    places of the am and pm bars too, and `bar` is their width and height."""
    x0 = min(at[0][0], at[2][0]) - margin
    y0 = at[0][1] - margin
    right = max(at[1][0] + m[fonts.WIDTHS + digits[1]], at[3][0] + m[fonts.WIDTHS + digits[3]]) + margin
    bottom = at[3][1] + m[fonts.HEIGHT] + margin
    if bar:
        right = max(right, max(at[4][0], at[5][0]) + bar[0] + margin)
        bottom = max(bottom, at[5][1] + bar[1] + margin)
    x0 = left(x0, y0, minute, period)
    return x0, y0, x0 + math.ceil((right - x0) / side) * side, y0 + math.ceil((bottom - y0) / side) * side


# ------------------------------------------------------------------ the count

class Font:
    """A committed font: its metrics, the file of its glyphs, and each digit's lit pixels; and last, as if an 11th
    digit, those of the small bar of am and pm, if the font has it: then `marks` are the bars' own numbers."""

    def __init__(self, screen, name, metrics, path, start):
        self.screen, self.name, self.m, self.path = screen, name, metrics, path
        self.marks = metrics[start:]
        with Image.open(path) as image:
            sheet = image.convert('L')
        width = screen[1]
        self.glyphs = []    # per digit, its lit pixels as one number: bit y * width + x
        self.lit = []       # per digit, the same as (x, y)
        self.boxes = [(w, metrics[fonts.HEIGHT]) for w in metrics[fonts.WIDTHS:fonts.LEADS]]
        self.boxes += [(self.marks[fonts.MARK_WIDTH], self.marks[fonts.MARK_HEIGHT])] if self.marks else []
        x = 0
        for w, h in self.boxes:
            data = sheet.crop((x, 0, x + w, h)).tobytes()
            lit = [(i % w, i // w) for i, value in enumerate(data) if value]
            self.lit.append(lit)
            self.glyphs.append(sum(1 << (y * width + x) for x, y in lit))
            x += w + 1

    def times(self, shown):
        """The digits at each time of a day: 1,440, or the 720 of a 12-hour watch from 1:00 on."""
        return fonts.TIMES if shown is FULL_DAY else fonts.TIMES_12

    def place(self, layout, shown, digits):
        """The top left of each of the four digits, and of the two bars on a 12-hour watch."""
        if shown is FULL_DAY:
            return fonts.place(layout, self.screen, self.m, digits)
        return fonts.place_with_marks(layout, shown, self.screen, self.m, digits, self.marks)

    def bar(self, shown):
        return None if shown is FULL_DAY else self.boxes[10]

    def tallies(self, period):
        """Per digit, how many of its lit pixels have each remainder of x + y."""
        out = []
        for lit in self.lit:
            tally = [0] * period
            for x, y in lit:
                tally[(x + y) % period] += 1
            out.append(tally)
        return out


def committed(screen, edition=LITE):
    """The fonts an edition's build has for a screen, by its metrics. Premium's are Lite's, with more
    metrics, and its own: the largest digits of every design, and the designs that Lite has not."""
    lite, premium = fonts.EDITIONS
    table = fonts.committed(screen, premium if edition == PREMIUM else lite, ROOT)
    shared = table if edition == LITE else {fonts.font_id(slug) for slug in fonts.LITE_DESIGNS}
    return [Font(screen, name, metrics, os.path.join(
        ROOT, lite if name in shared else premium, fonts.directory(screen), 'fonts', f'{name}.png'), fonts.MARKS[edition])
            for name, metrics in table.items()]


def scenes(screen, edition, mesh_for):
    """Every (font, layout, mesh, how the time is shown) an edition can draw always-on with, by the rule of Settings
    in Lite and of StackedOptions, Largest and LargestMesh in Premium; mesh_for gives a period's mesh. What
    Premium shares with Lite is counted as Lite's alone."""
    every = (FULL_DAY, *fonts.PLACINGS)
    lites = (FULL_DAY, fonts.SIDE_BY_SIDE)
    table = {font.name: font for font in committed(screen, edition)}
    mesh = mesh_for(constant('PERIOD'))
    if edition == LITE:
        return [(font, layout, mesh, shown) for font in table.values() for layout in fonts.LAYOUTS for shown in lites]
    longer = constant('LONGER_PERIOD', LARGEST_MESH)
    dense = densest() if given('premium.jungle', screen, longer) else None
    lite = {fonts.font_id(slug) for slug in fonts.LITE_DESIGNS}
    out = []
    for name, font in table.items():
        largest = mesh_for(longer if fonts.design_of(name) == dense else constant('PERIOD', LARGEST_MESH))
        if 'Largest' not in name:
            out += [(font, layout, mesh, shown) for layout in fonts.LAYOUTS + ('Columns',) for shown in every
                    if name not in lite or layout == 'Columns' or shown not in lites]
        elif name.endswith('Largest12'):
            out += [(font, layout, largest, shown) for layout in fonts.STACKS for shown in fonts.PLACINGS]
        elif name.endswith('Columns'):
            out.append((font, 'Columns', largest, FULL_DAY))
        else:       # the columns' too, unless they have one of their own
            layouts = ('Stacked',) if f'{name}Columns' in table else fonts.STACKS
            out += [(font, layout, largest, FULL_DAY) for layout in layouts]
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


def drawn(digits, at):
    """The glyphs of a time and their places, [(a digit, or 10 for the small bar, (x, y))]: without the tens that
    some hours of a 12-hour watch lack, and with its two bars."""
    return [(d, place) for d, place in zip((*digits, 10, 10), at) if d != fonts.NO_DIGIT]


def lit_at(font, layout, time, lower, mesh, tallies, shown=FULL_DAY):
    """How many pixels a time of day lights, each digit drawn `lower` pixels below its place."""
    m, digits, period = font.m, font.times(shown)[time], mesh.period
    at = font.place(layout, shown, digits)
    x0, y0, x1, y1 = covered(at, m, digits, time % 60, period, mesh.side, mesh.margin, font.bar(shown))
    lit = 0
    for d, (x, y) in drawn(digits, at):
        y += lower
        if x < x0 or y < y0 or x + font.boxes[d][0] > x1 or y + font.boxes[d][1] > y1:
            raise Wrong(f'{font.name}, {layout}, {SHOWN[shown]}: the mesh does not cover the digits at {clock(time, shown)}')
        lit += sum(tallies[d][(place - (x + y - x0 - y0)) % period] for place in mesh.places)
    return lit


class Count:
    """One font in one layout, as a 24-hour or a 12-hour watch shows it, over a day: the most pixels lit in a minute, as a share, and when;
    the longest a pixel stays lit; and the longest with the digits unchanged as the minutes go on."""

    def __init__(self, font, layout, mesh, shown=FULL_DAY):
        m, width, period = font.m, font.screen[1], mesh.period
        times = font.times(shown)
        tallies = font.tallies(period)
        self.period = period
        most, time = max((max(lit_at(font, layout, t, lower, mesh, tallies, shown) for lower in (0, 1)), -t)
                         for t in range(len(times)))
        self.share, self.at = 100 * most / area(font.screen), clock(-time, shown)

        placed = []     # per time of day, the digits' pixels, the rows counted from the top digit's
        for time, digits in enumerate(times):
            at = font.place(layout, shown, digits)
            top = at[0][1]      # the same at every time
            glyphs = [font.glyphs[d] << ((y - top) * width + x) for d, (x, y) in drawn(digits, at)]
            union = 0
            for glyph in glyphs:
                union |= glyph
            if sum(glyphs) != union:
                raise Wrong(f'{font.name}, {layout}, {SHOWN[shown]}: digits overlap at {clock(time, shown)}')
            placed.append(union)
        # The rows of both digits, and of the bars under them.
        meshes = mesh_bits(width, 3 * (m[fonts.HEIGHT] + m[fonts.BETWEEN_ROWS]), mesh.places, period)

        def frame(minute, bits):
            # A picture is clear by its own x + y: the screen's, less its corner's.
            return bits & meshes[(top - left(0, 0, minute, period)) % period]

        # A 12-hour watch's times come twice a day: it goes from 12:59 to 1:00, the first of them.
        self.run = longest_run(frame(t % 60, placed[t % len(placed)]) for t in range(-LONGEST, DAY))
        # Every pixel any time of day lights, lit all along: no unchanged digits can be lit for longer.
        every = 0
        for bits in placed:
            every |= bits
        self.still = longest_run(frame(t % 60, every) for t in range(60 + LONGEST))


def clock(time, shown=FULL_DAY):
    return f'{time // 60:02d}:{time % 60:02d}' if shown is FULL_DAY else f'{time // 60 + 1}:{time % 60:02d}'


def amoled():
    """The screens monkey.jungle gives the picture. Every other must leave (:amoled) out, and
    premium.jungle must give Premium's to the same."""
    with open(os.path.join(ROOT, 'monkey.jungle'), encoding='utf-8') as f:
        jungle = f.read()
    meshed, without = [], []
    for screen in fonts.SCREENS:
        family = fonts.directory(screen)[len('resources-'):]
        picture = given('monkey.jungle', screen, constant('PERIOD'))
        out = re.search(rf'^{family}\.excludeAnnotations = .*;amoled$', jungle, re.M)
        if picture == bool(out):
            raise Wrong(f'monkey.jungle must either give {family} the mesh or leave (:amoled) out of it')
        if picture != given('premium.jungle', screen, constant('PERIOD', LARGEST_MESH)):
            raise Wrong(f'premium.jungle must give {family} the mesh of the largest digits if monkey.jungle gives it'
                        ' the other, and only then')
        if not picture and given('premium.jungle', screen, constant('LONGER_PERIOD', LARGEST_MESH)):
            raise Wrong(f'premium.jungle must give {family} no mesh: it is not an AMOLED screen')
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
    side, margin = constant('SIDE'), constant('MARGIN')
    periods = (constant('PERIOD'), constant('PERIOD', LARGEST_MESH), constant('LONGER_PERIOD', LARGEST_MESH))
    for period in periods:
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
        for path in misplaced(pictures(side)):
            print(f'  FAIL  {path} declares a picture of the mesh, which only the files this tool draws may')
            problems += 1
        if not mode:
            return problems
    meshes = {p: Mesh(p, clear_places(picture_of(p), p, side), side, margin) for p in periods}
    for screen, edition in ((s, e) for s in amoled()[0] for e in (LITE, PREMIUM)):
        family = f"{fonts.directory(screen)[len('resources-'):]}, {edition}"
        counts = [(Count(font, layout, mesh, shown), font.name, f'{layout}, {SHOWN[shown]}')
                  for font, layout, mesh, shown in scenes(screen, edition, meshes.get)]
        if mode == '--report':
            print(family)
            for count, name, layout in counts:
                print(f'  {name}, {layout}, 1 in {count.period}: at most {count.share:.2f} % lit, at {count.at};'
                      f' a pixel at most {count.run} min in a row, {count.still} with the digits unchanged')
            continue
        worst, name, layout = max(counts, key=lambda c: c[0].share)
        longest, still = max(c[0].run for c in counts), max(c[0].still for c in counts)
        good = worst.share <= LIMIT and max(longest, still) <= IN_A_ROW
        problems += not good
        print(f'  {"OK  " if good else "FAIL"}  {family}: at most {worst.share:.2f} % of the pixels lit'
              f' ({name}, {layout}, 1 in {worst.period}, {worst.at}; the limit is {LIMIT:.0f}), a pixel at most {longest} min in a row,'
              f' {still} with the digits unchanged (the limit is {IN_A_ROW})')
    return problems


if __name__ == '__main__':
    main(sys.argv[1:])

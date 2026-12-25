#!/usr/bin/env python3
"""Test what the checks of the generated graphics refuse: tools/make-fonts.py --check and
the two launcher_icon.py check, Lite's in tools/ and Premium's in premium/tools/ (#18, #25). And test the
icons' drawing: their colours, shapes and spacing (#10, #25).

make check runs both on the repository, where they pass, so nothing there shows that they would
fail. This runs them on made-up trees: fonts left over from a screen that is no longer drawn,
which a build could still pick by their directory's name, and icons whose colours are right but
whose pixels are transparent.

And test the fonts' spacing (#21), on the repository's own fonts: the figures decided for the
two reference screens, and the rules on every screen, at every time of day. The same for Premium's
largest fonts, and its columns (#22).

    tools/test-graphics.py        (make test-graphics, part of make check)

Needs Pillow, as the tools do; no SDK.
"""
import contextlib
import glob
import importlib.util
import io
import json
import math
import os
import shutil
import tempfile
import unittest

from PIL import Image, ImageChops

TOOLS = os.path.dirname(os.path.abspath(__file__))
# The icons' colours, written out: the tools' own would agree with whatever they draw.
BLACK, ORANGE, WHITE, GOLD = (0x00, 0x00, 0x00), (0xFF, 0x55, 0x00), (0xFF, 0xFF, 0xFF), (0xFF, 0xAA, 0x00)
PREMIUM_ICON = os.path.join('..', 'premium', 'tools', 'launcher_icon.py')
KEPT, DROPPED = ('round', 260, 260), ('rectangle', 320, 360)


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, os.path.join(TOOLS, file))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Tree(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = directory.name

    def run_tool(self, call):
        """(what it exited with, None if it did not; what it printed)."""
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            try:
                call()
            except SystemExit as stop:
                return stop.code, out.getvalue()
        return None, out.getvalue()


class Fonts(Tree):
    def setUp(self):
        super().setUp()
        self.tool = load('make_fonts', 'make-fonts.py')
        self.tool.ROOT = self.root
        self.tool.stale = lambda geometry: []   # the export's sources are not in the made-up tree
        # Three designs, so that each drawing takes a second: two of Lite's, and one of Premium's own.
        self.tool.LITE_DESIGNS = {d: self.tool.LITE_DESIGNS[d] for d in ('abacus', 'hourglass')}
        self.tool.PREMIUM_DESIGNS = {'twig': self.tool.PREMIUM_DESIGNS['twig']}
        self.tool.DESIGNS = {**self.tool.LITE_DESIGNS, **self.tool.PREMIUM_DESIGNS}
        with open(self.tool.GEOMETRY, encoding='utf-8') as f:
            geometry = json.load(f)
        geometry['designs'] = {d: geometry['designs'][d] for d in self.tool.DESIGNS}
        self.tool.GEOMETRY = os.path.join(self.root, 'geometry.json')
        with open(self.tool.GEOMETRY, 'w', encoding='utf-8') as f:
            json.dump(geometry, f)
        shutil.copytree(self.drawn(), self.root, dirs_exist_ok=True)
        self.tool.SCREENS = (KEPT,)             # the second screen is dropped, its fonts left
        self.left = os.path.join(self.root, 'resources-rectangle-320x360', 'fonts')
        self.premium_left = os.path.join(self.root, 'premium', 'resources-rectangle-320x360', 'fonts')

    template = None

    def drawn(self):
        """A tree with both screens' fonts, drawn once for all the tests."""
        if not Fonts.template:
            directory = tempfile.TemporaryDirectory()
            type(self).addClassCleanup(directory.cleanup)
            root, self.tool.ROOT, self.tool.SCREENS = self.tool.ROOT, directory.name, (KEPT, DROPPED)
            self.write()
            self.tool.ROOT, Fonts.template = root, directory.name
        return Fonts.template

    def write(self):
        return self.run_tool(lambda: self.tool.main([]))

    def check(self):
        return self.run_tool(lambda: self.tool.main(['--check']))

    def test_fonts_of_a_dropped_screen_are_refused(self):
        code, out = self.check()
        self.assertIn('PROBLEM', code)
        for edition in ('', 'premium/'):
            self.assertIn(f'FAIL  {edition}resources-rectangle-320x360/fonts', out)
            self.assertIn(f'OK    {edition}resources-round-260x260/fonts', out)

    def test_premium_s_fonts_of_a_dropped_screen_are_refused_alone(self):
        shutil.rmtree(self.left)
        code, out = self.check()
        self.assertIn('PROBLEM', code)
        self.assertIn('FAIL  premium/resources-rectangle-320x360/fonts', out)

    def test_a_premium_font_that_differs_or_is_missing_is_refused(self):
        self.write()
        home = os.path.join(self.root, 'premium', 'resources-round-260x260', 'fonts')
        with open(os.path.join(home, 'AbacusLargest.png'), 'w', encoding='utf-8') as f:
            f.write('version https://git-lfs.github.com/spec/v1\n')
        os.remove(os.path.join(home, 'AbacusMetrics.json'))
        os.remove(os.path.join(home, 'Twig.fnt'))
        code, out = self.check()
        self.assertIn('3 PROBLEM', code)
        for name in ('AbacusLargest.png', 'AbacusMetrics.json', 'Twig.fnt'):
            self.assertIn(f'FAIL  premium/resources-round-260x260/fonts/{name}', out)

    def test_fonts_under_any_other_qualifier_are_refused(self):
        shutil.rmtree(self.left)
        shutil.rmtree(self.premium_left)
        self.assertIsNone(self.check()[0])
        for qualifier in ('resources-round', 'resources-fenix7', 'resources-round-260x260-eng',
                          'premium/resources-base', 'premium/resources-round'):
            home = os.path.join(self.root, qualifier, 'fonts')
            os.makedirs(home)
            with open(os.path.join(home, 'fonts.xml'), 'w', encoding='utf-8') as f:
                f.write('<resources/>\n')
            code, out = self.check()
            self.assertIn('PROBLEM', code)
            self.assertIn(f'FAIL  {qualifier}/fonts', out)
            shutil.rmtree(os.path.dirname(home))

    def test_fonts_anywhere_else_in_a_resource_directory_are_refused(self):
        # A build takes every XML file of its resource directories, whatever its name and its directory.
        for left in (self.left, self.premium_left):
            shutil.rmtree(left)
        font = '<resources><fonts><font id="AbacusLargest" filename="G.fnt"/></fonts></resources>'
        metrics = '<resources><jsonData id="FontMetrics" filename="m.json"/></resources>'
        for path, text in (('resources/fonts/fonts.xml', font), ('resources/fonts/G.fnt', ''),
                           ('resources/drawables/more.xml', font), ('resources/more.xml', metrics),
                           ('resources-round-260x260/more/fonts.xml', font), ('lite/resources-stamp/fonts.xml', font),
                           ('premium/resources-base/more.xml', metrics),
                           ('resources/twig.xml', metrics.replace('Font', 'Twig')), ('premium/resources/fonts/Mine.ttf', ''),
                           ('resources/broken.xml', '<resources>')):
            with self.subTest(path=path):
                full = os.path.join(self.root, path)
                os.makedirs(os.path.dirname(full), exist_ok=True)
                with open(full, 'w', encoding='utf-8') as f:
                    f.write(text)
                self.assertEqual([p for p, _ in self.tool.misplaced()], [full])
                if path == 'resources/fonts/fonts.xml':     # each run draws the fonts, so one path stands for all
                    for run in (self.check, self.write):
                        code, out = run()
                        self.assertIn('1 PROBLEM', code)
                        self.assertIn(f'FAIL  {path} ', out)
                        self.assertTrue(os.path.exists(full), 'left for its owner to remove')
                os.remove(full)
        self.assertEqual(self.tool.misplaced(), [])

    def test_other_resources_pass(self):
        for left in (self.left, self.premium_left):
            shutil.rmtree(left)
        os.makedirs(os.path.join(self.root, 'resources', 'strings'))
        with open(os.path.join(self.root, 'resources', 'strings', 'strings.xml'), 'w', encoding='utf-8') as f:
            f.write('<resources><!-- <font id="G"/> --><string id="A">B</string><jsonData id="C" filename="c.json"/></resources>')
        self.assertEqual(self.tool.misplaced(), [])

    def test_drawing_again_removes_them(self):
        code, out = self.write()
        self.assertIsNone(code)
        self.assertIn('resources-rectangle-320x360/fonts: 6 obsolete files removed', out)
        self.assertRegex(out, r'premium/resources-rectangle-320x360/fonts: \d+ obsolete files removed')
        self.assertFalse(os.path.exists(os.path.dirname(self.left)))
        self.assertFalse(os.path.exists(os.path.dirname(self.premium_left)))
        self.assertIsNone(self.check()[0])

    def test_an_export_with_other_designs_is_refused(self):
        # Another set, or another order, which is the order of the setting's values.
        del self.tool.DESIGNS['twig']
        self.assertIn('other designs than DESIGNS', self.check()[0])
        self.tool.DESIGNS = {d: ('units', 8) for d in ('hourglass', 'abacus', 'twig')}
        self.assertIn('other designs than DESIGNS', self.check()[0])

    def test_lite_has_no_font_of_premium_s_own(self):
        self.assertFalse([f for f in os.listdir(self.left) if 'Twig' in f])
        for name in ('Twig.fnt', 'Twig.png', 'TwigLargest.png', 'TwigMetrics.json'):
            self.assertIn(name, os.listdir(self.premium_left))
        self.assertEqual(list(self.tool.committed(DROPPED, '')), ['Abacus', 'Hourglass'])

    def test_a_file_the_tool_did_not_draw_is_kept_and_named(self):
        other = os.path.join(self.left, 'Mine.ttf')
        with open(other, 'w', encoding='utf-8') as f:
            f.write('not the tool\'s')
        code, out = self.write()
        self.assertIn('PROBLEM', code)
        self.assertIn('Mine.ttf', out)
        self.assertEqual(os.listdir(self.left), ['Mine.ttf'])

    def test_a_directory_the_tool_did_not_write_is_kept(self):
        with open(os.path.join(self.left, 'fonts.xml'), 'w', encoding='utf-8') as f:
            f.write('<resources/>\n')           # without the tool's note
        before = sorted(os.listdir(self.left))
        code, _ = self.write()
        self.assertIn('PROBLEM', code)
        self.assertEqual(sorted(os.listdir(self.left)), before)


def parts(tool, slug, screen, m, glyphs, scales):
    """The parts of a committed font's digits, each apart (tool.measure's), which its pixels do not tell: a stem,
    say, without the dots that hide a side of it. The scale is the one of those the tool tries that gives the
    font's glyphs, and they are the font's own by its pixels: all the parts together ink the same ones."""
    with open(tool.GEOMETRY, encoding='utf-8') as f:
        design = json.load(f)['designs'][slug]
    for k in scales:
        height = math.floor(tool.HIGH * k + 0.5)
        if height < m[tool.HEIGHT]:
            break
        if height == m[tool.HEIGHT]:
            _, digits, metrics, _, _ = tool.measure(design, tool.DESIGNS[slug], k)
            metrics[tool.BETWEEN_ROWS] = m[tool.BETWEEN_ROWS]       # no matter for a digit; 12-hour watches' differ
            if metrics == m[:tool.APART] and all(
                    ink(tool.coverage(placed, *glyph.size)) == ink(glyph) for placed, glyph in zip(digits, glyphs)):
                return digits
    raise AssertionError(f'{slug} on {screen}: no scale the tool tries gives the committed font')


def ink(glyph):
    return [value > 0 for value in glyph.tobytes()]


class Spacing(unittest.TestCase):
    """The committed fonts and their metrics, for every screen, by the spacing rules (#21)."""

    # As decided on a mock-up (#21), and with Cushion's and Hourglass's gap of 2 times the space inside (#36):
    # per design, on each reference screen, the digit gap, hours to
    # minutes, a digit's height; stacked, tens to ones, and the rows.
    DECIDED = {
        'Hourglass': {416: (15, 23, 84, 22, 30), 280: (10, 15, 56, 16, 20)},
        'Abacus': {416: (12, 18, 94, 18, 24), 280: (8, 12, 63, 12, 16)},
        'Notation': {416: (10, 15, 116, 16, 20), 280: (7, 11, 80, 10, 14)},
        'Bricks': {416: (8, 12, 87, 12, 16), 280: (5, 8, 60, 8, 10)},
        'Cushion': {416: (17, 26, 75, 26, 34), 280: (12, 18, 50, 18, 24)},
    }
    # Degrees to the right, as the design was saved; the others are upright.
    LEANING = {'Hourglass': 3, 'Bristle': 10, 'Brush': -10, 'Hook': 5, 'Nib': 5, 'Pebble': 11, 'Pennant': 10,
               'Quill': 10, 'Sway': 10, 'Tempo': 10, 'Twig': 10}
    # Where a stroke ends in a tip thinner than a pixel, or in one between two, the pixels show the box this
    # much narrower at most, in pixels.
    TIPS = {'Hook': 1.75, 'Pennant': 0.5, 'Quill': 0.5, 'Twig': 0.5}

    @classmethod
    def setUpClass(cls):
        cls.tool = load('make_fonts', 'make-fonts.py')
        cls.fonts = []      # (screen, name, metrics, the ten glyphs)
        # Lite's designs, and Premium's own in one line.
        lite, own = ([cls.tool.font_id(d) for d in designs]
                     for designs in (cls.tool.LITE_DESIGNS, cls.tool.PREMIUM_DESIGNS))
        for screen, edition in ((s, e) for s in cls.tool.SCREENS for e in cls.tool.EDITIONS):
            home = os.path.join(cls.tool.ROOT, edition, cls.tool.directory(screen), 'fonts')
            table = cls.tool.committed(screen, edition)
            if not edition and list(table) != lite:
                raise AssertionError(f'{home} must have the fonts of {lite}, and no other: {list(table)}')
            for name, m in table.items():
                if name not in (own if edition else lite):
                    continue
                with Image.open(os.path.join(home, f'{name}.png')) as sheet:
                    glyphs, x = [], 0
                    for w in m[cls.tool.WIDTHS:cls.tool.LEADS]:
                        glyphs.append(sheet.crop((x, 0, x + w, m[cls.tool.HEIGHT])))
                        x += w + 1
                cls.fonts.append((screen, name, m, glyphs))

    def test_the_reference_screens_are_as_decided(self):
        seen = 0
        for screen, name, m, glyphs in self.fonts:
            with self.subTest(font=name, screen=screen):
                shape, width, _ = screen
                if shape == 'round' and width in self.DECIDED.get(name, ()):
                    t = self.tool
                    self.assertEqual((m[t.GAP], m[t.HOURS_TO_MINUTES], m[t.HEIGHT], 2 * m[t.TO_LINE], m[t.BETWEEN_ROWS]),
                                     self.DECIDED[name][width])
                    seen += 1
        self.assertEqual(seen, 10)

    def test_every_design_has_a_font_on_every_screen(self):
        self.assertEqual(len(self.fonts), len(self.tool.SCREENS) * len(self.tool.DESIGNS))
        self.assertEqual({name for _, name, _, _ in self.fonts}, {self.tool.font_id(d) for d in self.tool.DESIGNS})

    def test_a_glyph_is_its_ink_from_edge_to_edge(self):
        # So the gaps between the glyphs are the gaps between the digits.
        for screen, name, m, glyphs in self.fonts:
            with self.subTest(font=name, screen=screen):
                for glyph in glyphs:
                    left, _, right, _ = glyph.getbbox()
                    self.assertEqual((left, right), (0, glyph.width))

    def leaning_box(self, glyph, degrees):
        """The sides of the box around a digit that leans by `degrees`, at half its height, in pixels
        from the glyph's left edge, measured on its pixels alone: in each row the ink's two ends, a
        part-covered pixel counting for the part, slid back by the lean. A row without one fully
        covered pixel, the cap of a dot, says nothing of where its ink ends, and is no box's side."""
        tangent = math.tan(math.radians(degrees))
        lefts, rights = [], []
        for y in range(glyph.height):
            row = glyph.crop((0, y, glyph.width, y + 1)).tobytes()
            full = [x for x, v in enumerate(row) if v == 255]
            if full:
                slid = tangent * (glyph.height / 2 - (y + 0.5))
                lefts.append(full[0] - sum(row[:full[0]]) / 255 - slid)
                rights.append(full[-1] + 1 + sum(row[full[-1] + 1:]) / 255 - slid)
        return min(lefts), max(rights)

    def test_the_leads_and_spans_are_the_boxes_of_the_digits_as_drawn(self):
        # The gaps are only as right as these numbers, which place the digits: measured here, not by
        # the tool's own sums.
        t = self.tool
        for screen, name, m, glyphs in self.fonts:
            for digit, glyph in enumerate(glyphs):
                with self.subTest(font=name, screen=screen, digit=digit):
                    left, right = self.leaning_box(glyph, self.LEANING.get(name, 0))
                    lead, span = m[t.LEADS + digit] / t.SUBPIXELS, m[t.SPANS + digit] / t.SUBPIXELS
                    tip = self.TIPS.get(name, 0.25)
                    for off, what in ((left - lead, 'the lead'), (lead + span - right, 'the lead and the span')):
                        self.assertLessEqual(off, tip, what)
                        self.assertGreaterEqual(off, -0.25, what)

    def test_in_one_line_the_gaps_are_the_rules_at_every_time(self):
        t = self.tool
        for screen, name, m, glyphs in self.fonts:
            with self.subTest(font=name, screen=screen):
                gaps = (m[t.GAP], m[t.HOURS_TO_MINUTES], m[t.GAP])
                for time in t.TIMES:
                    xs = [x for x, _ in t.place('Line', screen, m, time)]
                    for i, gap in enumerate(gaps):
                        a, b = time[i], time[i + 1]
                        if name in self.LEANING:
                            # Between the leaning boxes, each placed to the nearest pixel.
                            off = xs[i + 1] - xs[i] - gap + (m[t.LEADS + b] - m[t.LEADS + a] - m[t.SPANS + a]) / t.SUBPIXELS
                            self.assertLessEqual(abs(off), 1, time)
                        else:
                            self.assertEqual(xs[i + 1] - xs[i] - m[t.WIDTHS + a], gap, time)

    # The white between a dot and its stem at the narrowest, in clear pixels, on each of SCREENS (docs/fonts.md
    # has the table); None where the dots touch their stems by design. A leaning design may have less than the
    # pixel that make-fonts.py keeps between upright boxes: in Bristle's 4 at 260 x 260 there is none, the
    # faint edges of the stem and of the right dot being neighbours.
    CLEAR = {
        'Abacus': (3, 4, 5, 5, 6, 6, 6, 4, 6),
        'Notation': None,
        'Bricks': (2, 2, 4, 4, 4, 4, 4, 3, 5),
        'Cushion': (3, 4, 5, 5, 5, 6, 6, 4, 6),
        'Hourglass': (3, 3, 4, 5, 5, 5, 5, 4, 5),
        'Bristle': (0, 1, 1, 1, 1, 3, 2, 1, 2),
        'Brush': (1, 1, 2, 2, 2, 3, 3, 2, 3),
        'Hook': None,
        'Nib': (1, 2, 2, 2, 3, 2, 2, 2, 3),
        'Pebble': (1, 2, 2, 2, 2, 3, 3, 2, 3),
        'Pennant': (1, 1, 1, 1, 2, 2, 2, 1, 2),
        'Quill': (1, 1, 1, 1, 1, 1, 1, 1, 1),
        'Spanner': (5, 5, 7, 8, 8, 9, 9, 6, 9),
        'Sway': (1, 1, 1, 1, 1, 1, 2, 1, 2),
        'Tempo': None,
        'Twig': None,
    }

    def test_the_white_between_a_dot_and_its_stem_is_as_stated(self):
        t = self.tool
        with open(t.GEOMETRY, encoding='utf-8') as f:
            designs = json.load(f)['designs']
        slugs = {t.font_id(slug): slug for slug in t.DESIGNS}
        for screen, name, m, glyphs in self.fonts:
            with self.subTest(font=name, screen=screen):
                slug, stated = slugs[name], self.CLEAR[name]
                digits = parts(t, slug, screen, m, glyphs, t.scales(designs[slug], t.DESIGNS[slug], screen))
                self.assertEqual(t.clear(digits, m), stated and stated[t.SCREENS.index(screen)])

    def test_white_that_closes_is_counted(self):
        # Two squares 4 wide and high, the dot right of the stem: as far apart as said, at the same height or not.
        square = lambda x, y: [[(x, y), (x + 4, y), (x + 4, y + 4), (x, y + 4)]]
        m = [12] + [0] * 4 + [20] * 10
        for x, y, white in ((9, 0, 5), (5, 0, 1), (4, 0, 0), (3, 0, None), (4, 4, 0), (5, 5, 1), (2, 6, 2), (6, 7, 3)):
            with self.subTest(x=x, y=y):
                digit = [({'role': 'bar'}, square(0, 0)), ({'role': 'dot', 'side': 1}, square(x, y))]
                self.assertEqual(self.tool.clear([digit], m), white)
                mirrored = [({**e, **({'side': -1} if 'side' in e else {})}, [[(20 - a, b) for a, b in p] for p in q])
                            for e, q in digit]
                self.assertEqual(self.tool.clear([mirrored], m), white)

    def test_the_widest_time_takes_88_percent_of_the_width(self):
        # At most, and less by no more than the whole pixels of the gaps and the digits cost: Hourglass
        # at 280 takes 85.6 %, and digits a pixel higher would take 88.5 %. Hook at 260 takes the least, 85.4 %.
        for screen, name, m, glyphs in self.fonts:
            with self.subTest(font=name, screen=screen):
                _, width, _ = screen
                self.assertLessEqual(self.tool.widest(m), 0.88 * width)
                self.assertGreater(self.tool.widest(m), 0.85 * width)

    def test_no_pair_of_digits_touches_as_drawn(self):
        for screen, name, m, glyphs in self.fonts:
            with self.subTest(font=name, screen=screen):
                self.assertEqual(self.tool.touching(glyphs, m), [])

    def test_digits_that_touch_are_found(self):
        t = self.tool
        for screen, name, m, glyphs in self.fonts:
            with self.subTest(font=name, screen=screen):
                close = list(m)
                # In the designs that lean by more, dots side by side are at different heights, so that
                # their boxes may touch and they not.
                close[t.GAP] = 0 if self.LEANING.get(name, 0) in (0, 3) else -m[t.HEIGHT] // 8
                pairs = t.touching(glyphs, close)
                self.assertIn('88', pairs)

    def test_a_design_without_a_digit_gap_is_refused(self):
        with self.assertRaises(SystemExit) as stop:
            self.tool.draw_font('ink', {}, KEPT)
        self.assertIn('ink has no digit gap', stop.exception.code)


class Largest(unittest.TestCase):
    """Premium's fonts and metrics (#22), as committed, for every screen."""

    LEANING = Spacing.LEANING
    # How many of the fonts are a design's columns' own (#22).
    OWN = 29
    # The designs whose stem is a stroke of a pen or a brush, drawn anew for each digit.
    STROKES = {'Bristle', 'Brush', 'Nib', 'Pennant', 'Quill'}
    # How far the middle of a 0's or an 8's ink may be from the line of the stems, in pixels: half a pixel, the
    # rounding, but for the dots whose furthest points left and right are at different heights: the tool takes
    # the middle of their leaning box, which is then not that of their ink.
    OFF = {'Brush': 1, 'Tempo': 1, 'Twig': 1.5}
    # Those whose stem's middle, in the rows free of dots, is not that of its box, for a crown and a tail; and
    # those whose dots, a brush's or tilted, have their middle elsewhere at half their height.
    CROOKED = {*STROKES, 'Hook'}
    TILTED = {*CROOKED, 'Pebble', 'Tempo', 'Twig'}
    # As the mock-up has the columns, on the reference screens (#22), and as the wider digit gap has Cushion's
    # and Hourglass's (#36): per font, a digit's height and the
    # columns' distance; where the digits of 23:59 start, from the left; and the two rows, from the top.
    MOCKED = {
        (416, 'Abacus'): (94, 93, 121, 214, 121, 214, 102, 220),
        (280, 'Abacus'): (63, 62, 82, 144, 82, 144, 69, 148),
        (416, 'Notation'): (116, 92, 121, 213, 121, 213, 82, 218),
        (280, 'Notation'): (80, 63, 81, 144, 81, 144, 53, 147),
        (416, 'Bricks'): (87, 92, 120, 212, 120, 212, 113, 216),
        (416, 'BricksLargestColumns'): (139, 146, 68, 214, 68, 214, 56, 221),
        (280, 'Bricks'): (60, 62, 80, 142, 80, 142, 75, 145),
        (416, 'Cushion'): (75, 93, 124, 217, 124, 217, 116, 225),
        (280, 'Cushion'): (50, 62, 84, 146, 84, 146, 78, 152),
        (280, 'CushionLargestColumns'): (82, 104, 47, 151, 47, 151, 38, 160),
        (416, 'Hourglass'): (84, 97, 123, 216, 119, 218, 109, 223),
        (280, 'Hourglass'): (56, 63, 84, 145, 82, 146, 74, 150),
        (280, 'HourglassLargest'): (86, 98, 53, 148, 50, 149, 38, 156),
        (416, 'AbacusLargest'): (140, 138, 79, 217, 79, 217, 50, 226),
        (280, 'AbacusLargest'): (94, 93, 53, 146, 53, 146, 34, 152),
        (416, 'NotationLargest'): (155, 124, 91, 215, 91, 215, 40, 221),
        (280, 'NotationLargest'): (104, 83, 62, 145, 62, 145, 27, 149),
        (280, 'BricksLargest'): (92, 97, 48, 145, 48, 145, 39, 149),
        (416, 'CushionLargest'): (120, 152, 72, 224, 72, 224, 58, 238),
        (416, 'HourglassLargest'): (127, 146, 79, 220, 74, 222, 57, 232),
    }

    @classmethod
    def setUpClass(cls):
        cls.tool = load('make_fonts', 'make-fonts.py')
        cls.lite, cls.premium, cls.names = {}, {}, {}
        for screen in cls.tool.SCREENS:
            for edition, tables in zip(cls.tool.EDITIONS, (cls.lite, cls.premium)):
                tables[screen] = cls.tool.committed(screen, edition)
            home = os.path.join(cls.tool.ROOT, 'premium', cls.tool.directory(screen), 'fonts')
            cls.names[screen] = sorted(f[:-4] for f in os.listdir(home) if f.endswith('.png') and 'Largest' in f)

    def fonts(self):
        """(screen, name, metrics, glyphs), of the largest fonts alone."""
        t = self.tool
        for screen, names in self.names.items():
            home = os.path.join(t.ROOT, 'premium', t.directory(screen), 'fonts')
            for name in names:
                m = self.premium[screen][name]
                with Image.open(os.path.join(home, f'{name}.png')) as sheet:
                    glyphs, x = [], 0
                    for w in m[t.WIDTHS:t.LEADS]:
                        glyphs.append(sheet.crop((x, 0, x + w, m[t.HEIGHT])))
                        x += w + 1
                yield screen, name, m, glyphs

    def test_premium_s_metrics_are_lite_s_and_its_own(self):
        designs = [self.tool.font_id(d) for d in self.tool.DESIGNS]
        for screen, table in self.premium.items():
            with self.subTest(screen=screen):
                self.assertEqual(sorted(table), sorted(designs + self.names[screen]))
                self.assertLessEqual({f'{d}Largest' for d in designs}, set(self.names[screen]))
                self.assertLessEqual({f'{d}Largest12' for d in designs}, set(self.names[screen]))
                for name, m in table.items():
                    # After the columns' numbers those of the small bars, but in a 24-hour watch's largest digits.
                    bars = 0 if 'Largest' in name and not name.endswith('12') else 25
                    self.assertEqual(len(m), self.tool.STARTS + 10 + bars, name)
                    if name in self.lite[screen]:
                        t, lite = self.tool, self.lite[screen][name]
                        self.assertEqual((lite[:t.APART], lite[t.MARKS['Lite']:]),
                                         (m[:t.APART], m[t.MARKS['Premium']:][:t.LITE_MARKS]), name)
                self.assertEqual(sorted(self.lite[screen]), sorted(self.tool.font_id(d) for d in self.tool.LITE_DESIGNS))

    def alignments(self, screen, name):
        """The layouts a largest font is for."""
        if name.endswith('Columns'):
            return ('Columns',)
        return ('Stacked',) if f'{name}Columns' in self.names[screen] else self.tool.STACKS

    def test_every_time_fits_at_every_size_and_alignment(self):
        t = self.tool
        for screen, table in self.premium.items():
            for name, m in table.items():
                with self.subTest(font=name, screen=screen):
                    self.assertTrue(t.fits(screen, m, self.alignments(screen, name) if 'Largest' in name else t.STACKS))

    def test_the_largest_are_larger_than_lite_s_and_nearly_fill_the_screen(self):
        # On a round screen some digit of some time comes within 2 % of the screen's width of the circle;
        # on a rectangle the time takes 88 % of the width or of the height, and not 2 % less.
        t = self.tool
        for screen, name, m, _ in self.fonts():
            if name.endswith('12'):     # SmallBars'
                continue
            with self.subTest(font=name, screen=screen):
                shape, across, down = screen
                self.assertGreater(m[t.HEIGHT], 1.15 * self.premium[screen][name.split('Largest')[0]][t.HEIGHT])
                high = 2 * m[t.HEIGHT] + m[t.BETWEEN_ROWS]
                reach, wide = 0, 0
                for layout in self.alignments(screen, name):
                    for time in t.TIMES:
                        at = t.place(layout, screen, m, time)
                        ends = [(x, x + m[t.WIDTHS + d]) for (x, _), d in zip(at, time)]
                        wide = max(wide, max(b for _, b in ends) - min(a for a, _ in ends))
                        reach = max([reach] + [math.hypot(max(across / 2 - a, b - across / 2), high / 2) for a, b in ends])
                if shape == 'round':
                    self.assertGreater(2 * reach, 0.96 * across)
                else:
                    self.assertLessEqual(high, 0.88 * down)
                    self.assertLessEqual(wide, 0.88 * across)
                    self.assertGreater(max(high / down, wide / across), 0.86)

    def test_the_columns_have_a_font_of_their_own_only_where_it_is_worth_it(self):
        # Sharing one may cost the columns 2 % of the height at most; where it would cost more, they do not.
        t = self.tool
        own = 0
        for screen, name, m, _ in self.fonts():
            if name.endswith('Columns'):
                own += 1
                with self.subTest(font=name, screen=screen):
                    self.assertGreater(0.98 * m[t.HEIGHT], self.premium[screen][name[:-len('Columns')]][t.HEIGHT])
        self.assertEqual(own, self.OWN)

    def test_the_gaps_follow_the_digit_gap(self):
        t = self.tool
        for screen, name, m, _ in self.fonts():
            with self.subTest(font=name, screen=screen):
                # The rows are 2 gaps apart; in a 12-hour watch's 1.5, as the tens and the ones are, for the bars to fit.
                gap, rows = m[t.GAP], 1.5 if name.endswith('12') else 2
                self.assertEqual((m[t.TO_LINE], m[t.BETWEEN_ROWS]), (math.floor(0.75 * gap + 0.5), math.floor(rows * gap + 0.5)))

    def test_a_glyph_is_its_ink_and_no_pair_touches(self):
        for screen, name, m, glyphs in self.fonts():
            with self.subTest(font=name, screen=screen):
                self.assertTrue(all((g.getbbox()[0], g.getbbox()[2]) == (0, g.width) for g in glyphs))
                self.assertEqual(self.tool.touching(glyphs, m), [])

    def middle(self, glyph, digit, degrees):
        """The digit's middle column at half its height, in pixels from the glyph's left edge, measured on
        its pixels: the stem, in the row with the least ink above the middle dots and in the one below
        them, where there is nothing else, each slid back by the lean; or the dots of 0 and 8, in the
        middle row."""
        tangent, height = math.tan(math.radians(degrees)), glyph.height
        rows = [glyph.crop((0, y, glyph.width, y + 1)).tobytes() for y in range(height)]
        halves = [(height // 2, height // 2 + 1)] if digit in (0, 8) else [
            (height // 5, height // 2), (height // 2, height - height // 5)]
        found = []
        for lo, hi in halves:
            y = min(range(lo, hi), key=lambda y: sum(rows[y]))
            ink = [x for x, v in enumerate(rows[y]) if v]
            a, b = ink[0] + 1 - rows[y][ink[0]] / 255, ink[-1] + rows[y][ink[-1]] / 255
            found.append((a + b) / 2 - tangent * (height / 2 - (y + 0.5)))
        return sum(found) / len(found)

    def test_the_columns_line_up_symmetric_about_the_middle(self):
        # Measured on the pixels: a digit's middle column (its stem, or the dots of 0 and 8) is on the
        # same line whichever digit it is, the tens' as far left of the screen's middle as the ones' right.
        t = self.tool
        for screen, name, m, glyphs in list(self.fonts()) + self.lines():
            half = m[t.APART] / 2
            design = t.design_of(name)
            lean = self.LEANING.get(design, 0)
            for digit, glyph in enumerate(glyphs):
                if design in (self.TILTED if digit in (0, 8) else self.CROOKED):
                    continue
                with self.subTest(font=name, screen=screen, digit=digit):
                    at = m[t.STARTS + digit] + self.middle(glyph, digit, lean)
                    # 0 and 8 go to the nearest pixel; a leaning stem's edges fall between pixels.
                    self.assertLessEqual(abs(at + half), 0.6 if digit in (0, 8) else 0.3 if lean else 0.01)

    def test_the_1_and_the_dots_of_0_and_8_are_on_the_line_of_the_stems(self):
        # In columns, in every design, by the ink alone. The line is the middle of the 1, a stem and nothing
        # else, half the columns' distance left of the screen's middle; the ink of a 0 and of an 8 has its middle there.
        t = self.tool
        for screen, name, m, glyphs in list(self.fonts()) + self.lines():
            at = {}
            for digit in (0, 1, 8):
                left, _, right, _ = glyphs[digit].getbbox()
                at[digit] = m[t.STARTS + digit] + (left + right) / 2 + m[t.APART] / 2
            for digit, off in ((1, 0), (0, self.OFF.get(t.design_of(name), 0.5)), (8, self.OFF.get(t.design_of(name), 0.5))):
                with self.subTest(font=name, screen=screen, digit=digit):
                    self.assertLessEqual(abs(at[digit]), off)

    def test_every_digit_s_stroke_is_where_the_1_s_is(self):
        # The same for the designs of STROKES, where one digit's stem does not cover another's: each stem, drawn
        # apart from the dots beside it, starts and ends where the 1 does.
        t = self.tool
        slugs = {t.font_id(slug): slug for slug in t.DESIGNS}
        with open(t.GEOMETRY, encoding='utf-8') as f:
            designs = json.load(f)['designs']
        for screen, name, m, glyphs in list(self.fonts()) + self.lines():
            if t.design_of(name) not in self.STROKES:
                continue
            slug = slugs[t.design_of(name)]
            digits = parts(t, slug, screen, m, glyphs, t.largest_scales(screen) if 'Largest' in name
                           else t.scales(designs[slug], t.DESIGNS[slug], screen))
            for digit in (2, 3, 4, 5, 6, 7, 9):
                with self.subTest(font=name, screen=screen, digit=digit):
                    stem = [part for part in digits[digit] if part[0]['role'] == 'bar']
                    left, _, right, _ = t.coverage(stem, *glyphs[digit].size).getbbox()
                    start = m[t.STARTS + digit] - m[t.STARTS + 1]
                    self.assertEqual((start + left, start + right), (0, glyphs[1].width))

    def test_every_digit_s_stem_is_where_the_1_s_is(self):
        # In columns, on the pixels: the 1, a stem alone, laid on each digit that has one, as the metrics
        # place the two, covers nothing but ink. In every design whose stem is the same in every digit.
        t = self.tool
        for screen, name, m, glyphs in list(self.fonts()) + self.lines():
            if t.design_of(name) in self.STROKES:
                continue
            one = glyphs[1]
            for digit in (2, 3, 4, 5, 6, 7, 9):
                with self.subTest(font=name, screen=screen, digit=digit):
                    under = Image.new('L', one.size)
                    under.paste(glyphs[digit], (m[t.STARTS + digit] - m[t.STARTS + 1], 0))
                    missing = sum(ImageChops.subtract(one, under).tobytes()) / sum(one.tobytes())
                    self.assertEqual(missing, 0)

    def lines(self):
        """The one-line fonts, with Premium's metrics: the columns' other size."""
        t = self.tool
        out = []
        for screen in t.SCREENS:
            for name, m in self.premium[screen].items():
                if 'Largest' in name:
                    continue
                edition = '' if name in self.lite[screen] else 'premium'
                with Image.open(os.path.join(t.ROOT, edition, t.directory(screen), 'fonts', f'{name}.png')) as sheet:
                    glyphs, x = [], 0
                    for w in m[t.WIDTHS:t.LEADS]:
                        glyphs.append(sheet.crop((x, 0, x + w, m[t.HEIGHT])))
                        x += w + 1
                out.append((screen, name, m, glyphs))
        return out

    def test_the_columns_are_one_digit_gap_apart(self):
        # Between the ink of the widest tens digit and of the widest ones digit, up to a pixel more on
        # either side of the middle.
        t = self.tool
        for screen, table in self.premium.items():
            for name, m in table.items():
                with self.subTest(font=name, screen=screen):
                    right = max(m[t.STARTS + d] + m[t.WIDTHS + d] for d in range(10))
                    left = min(m[t.APART] + m[t.STARTS + d] for d in range(10))
                    self.assertIn(left - right - m[t.GAP], (0, 1, 2))

    def test_the_reference_screens_are_as_decided(self):
        t = self.tool
        for (width, name), decided in self.MOCKED.items():
            m = self.premium[('round', width, width)][name]
            at = t.place('Columns', ('round', width, width), m, (2, 3, 5, 9))
            with self.subTest(font=name, width=width):
                self.assertEqual((m[t.HEIGHT], m[t.APART]) + tuple(x for x, _ in at) + (at[0][1], at[2][1]), decided)


class SmallBars(unittest.TestCase):
    """A 12-hour watch's am and pm bars (#51): their glyph and their places, as committed, on every screen."""

    @classmethod
    def setUpClass(cls):
        cls.tool = t = load('make_fonts', 'make-fonts.py')
        cls.fonts = []      # (screen, name, metrics, the bars' numbers, the ten digits' glyphs and the bar's)
        for screen in t.SCREENS:
            lite = t.committed(screen, '')
            for name, m in t.committed(screen, 'premium').items():
                marks = m[t.MARKS['Premium']:]
                if not marks:
                    continue
                home = os.path.join(t.ROOT, '' if name in lite else 'premium', t.directory(screen), 'fonts')
                with Image.open(os.path.join(home, f'{name}.png')) as sheet:
                    glyphs, x = [], 0
                    for w, h in [(w, m[t.HEIGHT]) for w in m[t.WIDTHS:t.LEADS]] + [marks[:2]]:
                        glyphs.append(sheet.crop((x, 0, x + w, h)))
                        x += w + 1
                cls.fonts.append((screen, name, m, marks, glyphs))

    def layouts(self, name):
        return self.tool.STACKS if 'Largest' in name else ('Line',) + self.tool.STACKS

    def test_every_design_has_them_at_both_sizes(self):
        t = self.tool
        self.assertEqual(len(self.fonts), len(t.SCREENS) * 2 * len(t.DESIGNS))

    def test_the_bar_is_the_design_s_own_at_under_half_a_digit(self):
        # Of whole pixels, its ink from edge to edge; and two of them have white between them on a digit's height.
        for screen, name, m, marks, glyphs in self.fonts:
            with self.subTest(font=name, screen=screen):
                bar, high = glyphs[10], m[self.tool.HEIGHT]
                self.assertEqual(bar.getbbox(), (0, 0, *marks[:2]))
                self.assertAlmostEqual(marks[1] / high, 0.45, delta=0.5 / high + 1e-9)
                self.assertGreaterEqual(high - 2 * marks[1], 4)
                self.assertAlmostEqual(marks[0], 0.45 * m[self.tool.WIDTHS + 1], delta=1.25)
                self.assertGreaterEqual(marks[0], 2)

    def scenes(self):
        """(screen, name, layout, the bars' place, metrics, the bars' numbers, [(the digits, all six places)]), at the
        720 times."""
        t = self.tool
        for screen, name, m, marks, _ in self.fonts:
            for layout in self.layouts(name):
                for placing in t.PLACINGS:
                    yield screen, name, layout, placing, m, marks, [
                        (d, t.place_with_marks(layout, placing, screen, m, d, marks)) for d in t.TIMES_12]

    def boxes(self, m, marks, digits, at):
        t = self.tool
        return [(x, y, x + m[t.WIDTHS + d], y + m[t.HEIGHT]) for (x, y), d in zip(at, digits) if d >= 0] + [
            (x, y, x + marks[0], y + marks[1]) for x, y in at[4:]]

    # In shares of the screen's width: how near the bars may come to its edge.
    MARGIN = 0.02

    def problems(self, screen, name, layout, placing, m, marks, times):
        """What is wrong with where a font's digits and bars are at `times` ([(the digits, all six places)]), in words:
        nothing in the committed ones. Every digit's and bar's ink, with the pixel below it, is on the screen, and the bars
        and at the size of one line the digits too are MARGIN from its edge. The time and the bars are centred together,
        to a pixel; but on a round screen the largest are off it by what lets them be so large, and Twig's with the bars
        under them by what keeps the margin. On a rectangle the largest take 88 % of the width and of the height at most."""
        t = self.tool
        shape, across, down = screen
        largest, out = 'Largest' in name, set()
        margin = self.MARGIN * across - 1e-9
        reach, off, wide, high = 0, 0, 0, 0
        for digits, at in times:
            boxes = self.boxes(m, marks, digits, at)
            if not all(t.on_screen(screen, x0, y0, x1, y1 + 1) for x0, y0, x1, y1 in boxes):
                out.add('off the screen')
            if self.nearest(screen, boxes[-2:]) < margin:
                out.add('a bar too near the edge')
            if not largest and self.nearest(screen, boxes[:-2]) < margin:
                out.add('a digit too near the edge')
            x0, y0 = (min(b[i] for b in boxes) for i in (0, 1))
            x1, y1 = (max(b[i] for b in boxes) for i in (2, 3))
            if placing == t.UNDER_THE_TIME:
                off = max(off, 0 if layout == 'Line' else abs(y0 + y1 - down) / 2)
            elif layout == 'Columns':
                # The bars and the slots stand still: only the widest digits reach to both ends.
                off = max(off, abs(across - 2 * marks[2 + 9 * placing + 6] - 2 * (at[1][0] - m[t.STARTS + digits[1]] - m[t.APART])))
            else:
                off = max(off, abs(x0 + x1 - across) / 2)
            wide, high = max(wide, x1 - x0), max(high, y1 - y0)
            reach = max(reach, *(math.hypot(x - across / 2, y - down / 2) for b in boxes for x in b[::2] for y in b[1::2]))
        lean = 0 if layout != 'Line' else abs(math.tan(math.radians(Spacing.LEANING.get(name, 0)))) * m[t.HEIGHT] / 2
        # Twig's digits are the highest: with the bars under them there is no room to centre both on a round screen.
        twig = name == 'Twig' and shape == 'round' and placing == t.UNDER_THE_TIME
        if off > (0.04 * across if largest and shape == 'round' else 0.026 * across if twig else 1 + lean):
            out.add('off the centre')
        if largest and shape == 'round' and 2 * reach <= 0.9 * across:
            out.add('smaller than need be')
        if wide > (0.88 if largest and shape == 'rectangle' else 0.95 if not largest else 1) * across:
            out.add('too wide')
        if largest and shape == 'rectangle' and high > 0.88 * down:
            out.add('too high')
        return sorted(out)

    def nearest(self, screen, boxes):
        """How far the nearest corner of the boxes, with the pixel below each, is from the edge of the screen."""
        shape, across, down = screen
        corners = [(x, y) for x0, y0, x1, y1 in boxes for x in (x0, x1) for y in (y0, y1 + 1)]
        if shape == 'round':
            return min(across / 2 - math.hypot(x - across / 2, y - down / 2) for x, y in corners)
        return min(min(x, y, across - x, down - y) for x, y in corners)

    def test_everything_is_on_the_screen_at_every_time(self):
        for screen, name, layout, placing, m, marks, times in self.scenes():
            with self.subTest(font=name, screen=screen, layout=layout, placing=placing):
                self.assertEqual(self.problems(screen, name, layout, placing, m, marks, times), [])

    def test_what_is_out_of_bounds_is_found(self):
        # One number of a committed font changed at a time: digits further apart or higher, or a bar moved outwards.
        t = self.tool
        round_, rectangle = ('round', 416, 416), ('rectangle', 320, 360)
        under, row = t.MARKS['Premium'] + 23, t.MARKS['Premium'] + 2 + 9 * t.ONE_ABOVE_THE_OTHER + 3 + 1
        cases = ((rectangle, 'HourglassLargest12', t.SIDE_BY_SIDE, {t.TO_LINE: 10}, {'too wide'}, {'too high'}),
                 (rectangle, 'TwigLargest12', t.UNDER_THE_TIME, {t.BETWEEN_ROWS: 8, under: 8}, {'too high'}, {'too wide'}),
                 (rectangle, 'Twig', t.UNDER_THE_TIME, {under: 36}, {'a bar too near the edge'}, {'off the screen'}),
                 (round_, 'HookLargest12', t.UNDER_THE_TIME, {under: 4}, {'a bar too near the edge'}, {'off the screen'}),
                 (round_, 'NibLargest12', t.ONE_ABOVE_THE_OTHER, {row: 4}, {'a bar too near the edge'}, {'off the screen'}),
                 (round_, 'Twig', t.UNDER_THE_TIME, {t.MARKS['Premium'] + 24: 4}, {'a digit too near the edge'}, {'a bar too near the edge'}))
        for screen, name, placing, more, found, not_found in cases:
            with self.subTest(font=name, screen=screen, more=more):
                m = list(t.committed(screen, 'premium')[name])
                for change in (0, 1):
                    for i, by in more.items():
                        m[i] += change * by
                    marks = m[t.MARKS['Premium']:]
                    times = [(d, t.place_with_marks('Stacked', placing, screen, m, d, marks)) for d in t.TIMES_12]
                    got = set(self.problems(screen, name, 'Stacked', placing, m, marks, times))
                    self.assertEqual((found & got, not_found & got), (found if change else set(), set()), got)

    def test_in_one_line_with_the_bars_under_it_the_time_stays_in_the_middle(self):
        t = self.tool
        for screen, name, layout, placing, m, marks, times in self.scenes():
            if layout == 'Line' and placing == t.UNDER_THE_TIME:
                for digits, at in times:
                    self.assertEqual(at[:4], t.place('Line', screen, m, digits), (name, screen, digits))

    def test_the_largest_of_a_12_hour_watch_are_between_the_two_sizes(self):
        # A digit is 88 to 96 % as high as a 24-hour watch's largest on a round screen, and 73 to 84 % on a rectangle,
        # where the time takes 88 % of the height or of the width with the bars.
        t = self.tool
        by_name = {(screen, name): m for screen in t.SCREENS for name, m in t.committed(screen, 'premium').items()}
        for (screen, name), m in by_name.items():
            if name.endswith('12'):
                with self.subTest(font=name, screen=screen):
                    share = m[t.HEIGHT] / by_name[screen, name[:-2]][t.HEIGHT]
                    low, high = (0.88, 0.96) if screen[0] == 'round' else (0.73, 0.84)
                    self.assertTrue(low <= share <= high, share)
                    self.assertGreater(m[t.HEIGHT], 1.05 * by_name[screen, t.design_of(name)][t.HEIGHT])

    def test_the_bars_are_clear_of_the_digits_and_of_each_other(self):
        # On the pixels, in every row: a digit gap from the last digit in one line, less the pixel of its rounding, and
        # from the wider of the ones stacked; and half of one between the two bars, in the largest at least a tenth of a
        # digit's height less the blur of their edges, 8 % of it, so that thin ones do not read as one.
        t = self.tool
        ends = lambda glyph: [glyph.crop((0, y, glyph.width, y + 1)).getbbox() for y in range(glyph.height)]
        for screen, name, m, marks, glyphs in self.fonts:
            edges = [ends(glyph) for glyph in glyphs]
            for layout in self.layouts(name):
                for placing in t.PLACINGS:
                    with self.subTest(font=name, screen=screen, layout=layout, placing=placing):
                        for time in range(10):
                            digits = (-1, time, time % 6, time)
                            at = t.place_with_marks(layout, placing, screen, m, digits, marks)
                            am, pm = at[4:]
                            if placing == t.ONE_ABOVE_THE_OTHER:
                                self.assertGreaterEqual(pm[1] - am[1] - marks[1], 4)
                            else:
                                self.assertGreaterEqual(min(b[0] + pm[0] - a[2] - am[0] for a, b in zip(edges[10], edges[10])),
                                                        max(2, 0.5 * m[t.GAP] - 1, 0.08 * m[t.HEIGHT] if 'Largest' in name else 0))
                            if placing == t.UNDER_THE_TIME:
                                self.assertGreaterEqual(am[1] - at[3][1] - m[t.HEIGHT], m[t.GAP])
                                continue
                            x, y = at[3 if layout == 'Line' else 1]
                            for bar in (am, pm):
                                white = min(b[0] + bar[0] - edges[time][row + bar[1] - y][2] - x
                                            for row, b in enumerate(edges[10]) if edges[time][row + bar[1] - y])
                                self.assertGreaterEqual(white, m[t.GAP] - 1)


class Icons(Tree):
    def setUp(self):
        super().setUp()
        self.tool = load('launcher_icon', 'launcher_icon.py')
        self.tool.ROOT = self.root
        self.icon = os.path.join(self.root, 'resources-icon-40', 'drawables', 'launcher_icon.png')
        self.fallback = os.path.join(self.root, 'resources', 'drawables', 'launcher_icon.png')
        for path, size in ((self.icon, 40), (self.fallback, 70)):
            os.makedirs(os.path.dirname(path))
            self.tool.render(size).save(path)

    def refused(self, home='resources-icon-40'):
        code, out = self.run_tool(self.tool.check)
        self.assertIn('PROBLEM', code)
        self.assertIn(f'FAIL  {home}/drawables', out)

    def test_what_the_renderer_draws_passes(self):
        self.assertIsNone(self.run_tool(self.tool.check)[0])
        self.tool.render(40).convert('RGBA').save(self.icon)    # opaque, however it is stored
        self.assertIsNone(self.run_tool(self.tool.check)[0])

    def test_an_invisible_icon_is_refused(self):
        image = self.tool.render(40).convert('RGBA')
        image.putalpha(0)
        self.assertEqual(image.convert('RGB').tobytes(), self.tool.render(40).tobytes())
        image.save(self.icon)
        self.refused()

    def test_a_transparent_colour_is_refused(self):
        self.tool.render(40).save(self.icon, transparency=self.tool.STEM)
        self.refused()

    def test_other_pixels_are_refused(self):
        Image.new('RGB', (40, 40)).save(self.icon)
        self.refused()

    def test_a_file_that_is_no_picture_is_refused(self):
        with open(self.icon, 'w', encoding='utf-8') as f:
            f.write('version https://git-lfs.github.com/spec/v1\n')
        self.refused()

    def test_an_old_or_missing_fallback_is_refused(self):
        Image.new('RGB', (70, 70)).save(self.fallback)
        self.refused('resources')
        os.remove(self.fallback)
        self.refused('resources')


class PremiumIcons(Tree):
    """Premium's check, on a tree with Lite's icon and Premium's at 40 px."""

    def setUp(self):
        super().setUp()
        self.tool = load('premium_launcher_icon', PREMIUM_ICON)
        self.tool.LITE.ROOT = self.root
        self.lites, self.icon = (os.path.join(self.root, *home, 'resources-icon-40', 'drawables', 'launcher_icon.png')
                                 for home in ((), ('premium',)))
        for path, draw in ((self.lites, self.tool.LITE.render), (self.icon, self.tool.render)):
            os.makedirs(os.path.dirname(path))
            draw(40).save(path)

    def refused(self, *lines):
        code, out = self.run_tool(self.tool.check)
        self.assertIn('PROBLEM', code or '')
        self.assertEqual([line.split('  ', 2)[2] for line in out.splitlines() if 'FAIL' in line], list(lines))

    DRAWN = 'premium/resources-icon-40/drawables/launcher_icon.png must be what premium/tools/launcher_icon.py draws'
    LITES = "premium/resources-icon-40/drawables/launcher_icon.png is Lite's but for the star: "

    def test_what_the_renderers_draw_passes(self):
        self.assertIsNone(self.run_tool(self.tool.check)[0])

    def test_no_icons_at_all_are_refused(self):
        os.remove(self.icon)
        self.refused('no premium/resources-icon-*/drawables/launcher_icon.png')

    def test_lite_s_icon_in_premium_is_refused(self):
        shutil.copy(self.lites, self.icon)
        self.refused(self.DRAWN)            # it has no star, and is Lite's everywhere else

    def test_another_digit_in_one_edition_is_refused(self):
        image = self.tool.LITE.render(40)
        image.putpixel((0, 39), WHITE)
        image.save(self.lites)
        self.refused(self.LITES + '1 pixels differ')
        self.tool.LITE.render(40).save(self.lites)
        image = self.tool.render(40)
        image.putpixel((0, 39), WHITE)
        image.save(self.icon)
        self.refused(self.DRAWN, self.LITES + '1 pixels differ')

    def test_without_lite_s_icon_to_compare_with_it_is_refused(self):
        self.tool.LITE.render(38).save(self.lites)
        self.refused(self.LITES + 'one of the two is missing or of another size')
        os.remove(self.lites)
        self.refused(self.LITES + 'one of the two is missing or of another size')


class IconDrawing(unittest.TestCase):
    """The icon at every size the repository has, and at two that none of the face's watches asks for."""

    def setUp(self):
        self.tool = load('launcher_icon', 'launcher_icon.py')
        homes = glob.glob(os.path.join(os.path.dirname(TOOLS), 'resources-icon-*'))
        self.sizes = sorted(int(home.rsplit('-', 1)[1]) for home in homes) + [38, 512]
        self.assertIn(40, self.sizes)

    def test_the_parts_are_the_chosen_drawing_s(self):
        for size, chosen in ((40, (7, 4, 2, 26)), (60, (10, 6, 2, 38)), (65, (11, 7, 3, 41)),
                             (70, (12, 8, 3, 44))):
            upper, _, stem = self.tool.layout(size)
            self.assertEqual((upper[2], stem[2], stem[0] - upper[0] - upper[2], stem[3]), chosen)

    def test_the_parts_are_on_whole_pixels_centred_and_apart(self):
        for size in self.sizes:
            with self.subTest(size=size):
                upper, lower, stem = self.tool.layout(size)
                for part in (upper, lower, stem):
                    self.assertTrue(all(isinstance(value, int) for value in part[:4]))
                # A 2: a dot at the stem's upper left, the other at its lower right, each level with its end.
                self.assertEqual((upper[1], lower[1] + lower[3]), (stem[1], stem[1] + stem[3]))
                gap = stem[0] - upper[0] - upper[2]
                self.assertGreaterEqual(gap, 2)
                self.assertEqual(lower[0] - stem[0] - stem[2], gap)
                # The stem exactly in the icon's middle, and the digit's margins alike on both sides.
                self.assertEqual((2 * stem[0] + stem[2], 2 * stem[1] + stem[3]), (size, size))
                self.assertEqual(upper[0], size - lower[0] - lower[2])
                self.assertGreaterEqual(upper[0], size / 5)
                self.assertGreaterEqual(stem[1], size / 6)

    def test_the_proportions_are_the_style_s_to_the_pixel(self):
        for size in self.sizes:
            with self.subTest(size=size):
                upper, lower, stem = self.tool.layout(size)
                scale = size * 0.63 / 92
                self.assertEqual(upper[2:4], lower[2:4])
                self.assertEqual(upper[2], upper[3])
                self.assertAlmostEqual(upper[2], 25 * scale, delta=0.5)
                # The stem's take the size's parity, to be in the middle, so the nearest is up to a pixel away.
                self.assertAlmostEqual(stem[2], 17 * scale, delta=1)
                self.assertAlmostEqual(stem[3], 92 * scale, delta=1)

    def test_a_length_takes_the_nearest_whole_number_of_the_size_s_parity(self):
        for x, size, nearest in ((9.85, 65, 9), (10.61, 70, 10), (9.09, 60, 10), (32.8, 40, 32), (8, 65, 9), (9, 70, 10),
                                 (0.2, 8, 2), (0.2, 9, 1)):
            with self.subTest(x=x, size=size):
                self.assertEqual(self.tool.alike(x, size), nearest)

    def test_the_colours_are_the_design_s(self):
        for size in self.sizes:
            with self.subTest(size=size):
                image = self.tool.render(size)
                parts = self.tool.layout(size)
                for (left, top, width, height, *_), colour in zip(parts, (ORANGE, ORANGE, WHITE)):
                    self.assertEqual(image.getpixel((left + width // 2, top + height // 2)), colour)
                    image.paste(BLACK, (left, top, left + width, top + height))
                # Black everywhere else: the background, and the gaps between the parts.
                self.assertEqual(image.getcolors(), [(size * size, BLACK)])

    def test_the_dots_are_round(self):
        for size in self.sizes:
            image = self.tool.render(size)
            for left, top, width, height, *_ in self.tool.layout(size)[:2]:
                with self.subTest(size=size, top=top):
                    dot = image.crop((left, top, left + width, top + height))
                    right, bottom = width - 1, height - 1
                    for corner in ((0, 0), (right, 0), (0, bottom), (right, bottom)):
                        self.assertEqual(dot.getpixel(corner), BLACK)
                    # The orange's red is FF, so the red channel is how much of each pixel is covered.
                    covered = sum(dot.getchannel('R').tobytes()) / 0xFF
                    self.assertAlmostEqual(covered / (width * height), math.pi / 4, delta=0.01)

    def test_the_stem_is_a_bar_with_its_corners_just_rounded(self):
        for size in self.sizes:
            with self.subTest(size=size):
                left, top, width, height, *_ = self.tool.layout(size)[2]
                stem = self.tool.render(size).crop((left, top, left + width, top + height))
                corner = math.ceil(size / 40)       # the pixels a corner may take from a row's end
                for row in (0, height - 1):
                    self.assertEqual(stem.crop((corner, row, width - corner, row + 1)).getcolors(),
                                     [(width - 2 * corner, WHITE)])
                    for end in (0, width - 1):
                        self.assertNotEqual(stem.getpixel((end, row)), WHITE)
                self.assertEqual(stem.crop((0, corner, width, height - corner)).getcolors(),
                                 [(width * (height - 2 * corner), WHITE)])


class StarDrawing(unittest.TestCase):
    """Premium's icon, at the sizes of IconDrawing: Lite's digit, and the star, read from the pixels."""

    def setUp(self):
        self.tool = load('premium_launcher_icon', PREMIUM_ICON)
        homes = glob.glob(os.path.join(os.path.dirname(TOOLS), 'premium', 'resources-icon-*'))
        self.sizes = sorted(int(home.rsplit('-', 1)[1]) for home in homes) + [38, 512]
        self.assertIn(40, self.sizes)

    def drawn(self):
        """At each size: (the size, Premium's icon, where it differs from Lite's, as a box)."""
        icons = [(size, self.tool.render(size), self.tool.LITE.render(size)) for size in self.sizes]
        return [(size, ours, ImageChops.difference(ours, lites).getbbox()) for size, ours, lites in icons]

    def test_it_is_drawn_at_lite_s_sizes(self):
        homes = glob.glob(os.path.join(os.path.dirname(TOOLS), 'resources-icon-*'))
        self.assertEqual(self.sizes[:-2], sorted(int(home.rsplit('-', 1)[1]) for home in homes))

    def test_it_is_clear_of_the_digit_and_inside_the_icon(self):
        for size, image, (left, top, right, bottom) in self.drawn():
            with self.subTest(size=size):
                _, lower, stem = self.tool.LITE.layout(size)
                self.assertGreaterEqual(left - stem[0] - stem[2], 1)
                self.assertGreaterEqual(lower[1] - bottom, size / 5)
                # A star cut by the edge would have ink in the last column, as would one that ends just there.
                self.assertGreaterEqual(min(top, size - right), 1)
                beside = image.crop((stem[0] + stem[2], 0, stem[0] + stem[2] + 1, size))
                self.assertEqual(beside.getcolors(), [(size, BLACK)])

    def test_its_size_and_height_are_as_decided(self):
        for size, _, (left, top, right, bottom) in self.drawn():
            with self.subTest(size=size):
                # Five tips on a circle of 0.19 of the edge: 2 sin 72 across, 1 + cos 36 down. The pixels' box is
                # wider than that by less than one at each side.
                for length, exact in ((right - left, 2 * math.sin(math.radians(72))),
                                      (bottom - top, 1 + math.cos(math.radians(36)))):
                    self.assertGreaterEqual(length, 0.19 * size * exact - 1)
                    self.assertLess(length, 0.19 * size * exact + 2)
                self.assertAlmostEqual(top, 0.04 * size, delta=1.5)

    def test_it_is_no_further_from_the_corner_s_place_than_the_stem_asks(self):
        for size, _, (left, _, right, _) in self.drawn():
            with self.subTest(size=size):
                _, _, stem = self.tool.LITE.layout(size)
                across = 0.19 * size * math.sin(math.radians(72))
                wanted = (1 - 0.04 - 0.19) * size                   # where Matrix Time has its middle
                middle = sum(x for x, _ in self.tool.corners(size)[::2]) / 5
                if wanted - across >= stem[0] + stem[2] + 1:
                    self.assertAlmostEqual(middle, wanted)
                else:
                    self.assertGreater(middle, wanted)
                    self.assertEqual(left, stem[0] + stem[2] + 1)
                    self.assertAlmostEqual(middle - across, left)

    def test_it_is_a_star_of_its_gold_alone(self):
        for size, image, box in self.drawn():
            with self.subTest(size=size):
                star = image.crop(box)
                colours = {colour for _, colour in star.getcolors(size * size)}
                self.assertIn(GOLD, colours)
                # The gold, on black: every colour is a share of it.
                for red, green, blue in colours:
                    self.assertAlmostEqual(green, red * GOLD[1] / GOLD[0], delta=1)
                    self.assertEqual(blue, 0)
                # Its area: ten triangles, of a tip's and an inner corner's radius and 36 degrees between.
                covered = sum(star.getchannel('R').tobytes()) / 0xFF
                self.assertAlmostEqual(covered / (0.19 * size) ** 2, 5 * 0.45 * math.sin(math.radians(36)), delta=0.03)
                # A tip at the top, a notch at the bottom, and the same on both sides of the middle.
                middle = sum(x for x, _ in self.tool.corners(size)[::2]) / 5 - box[0]
                self.assertNotEqual(star.getpixel((int(middle), 0)), BLACK)
                self.assertEqual(star.getpixel((int(middle), star.height - 1)), BLACK)
                weight = [sum(star.crop((x, 0, x + 1, star.height)).getchannel('R').tobytes())
                          for x in range(star.width)]
                centre = sum((x + 0.5) * w for x, w in enumerate(weight)) / sum(weight)
                self.assertAlmostEqual(centre, middle, delta=0.05)


if __name__ == '__main__':
    unittest.main()

#!/usr/bin/env python3
"""Test what the checks of the generated graphics refuse: tools/make-fonts.py --check and
tools/launcher_icon.py check (#18). And test the icon's drawing: its colours, shapes and spacing (#10).

make check runs both on the repository, where they pass, so nothing there shows that they would
fail. This runs them on made-up trees: fonts left over from a screen that is no longer drawn,
which a build could still pick by their directory's name, and icons whose colours are right but
whose pixels are transparent.

And test the fonts' spacing (#21), on the repository's own fonts: the figures decided for the
two reference screens, and the rules on every screen, at every time of day.

    tools/test-graphics.py        (make test-graphics, part of make check)

Needs Pillow, as the two tools do; no SDK.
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

from PIL import Image

TOOLS = os.path.dirname(os.path.abspath(__file__))
# The icon's colours, written out: the tool's own would agree with whatever it draws.
BLACK, ORANGE, WHITE = (0x00, 0x00, 0x00), (0xFF, 0x55, 0x00), (0xFF, 0xFF, 0xFF)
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
        shutil.copytree(self.drawn(), self.root, dirs_exist_ok=True)
        self.tool.SCREENS = (KEPT,)             # the second screen is dropped, its fonts left
        self.left = os.path.join(self.root, 'resources-rectangle-320x360', 'fonts')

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
        self.assertIn('FAIL  resources-rectangle-320x360/fonts', out)
        self.assertIn('OK    resources-round-260x260/fonts', out)

    def test_fonts_under_any_other_qualifier_are_refused(self):
        shutil.rmtree(self.left)
        self.assertIsNone(self.check()[0])
        for qualifier in ('resources-round', 'resources-fenix7', 'resources-round-260x260-eng'):
            home = os.path.join(self.root, qualifier, 'fonts')
            os.makedirs(home)
            with open(os.path.join(home, 'fonts.xml'), 'w', encoding='utf-8') as f:
                f.write('<resources/>\n')
            code, out = self.check()
            self.assertIn('PROBLEM', code)
            self.assertIn(f'FAIL  {qualifier}/fonts', out)
            shutil.rmtree(os.path.dirname(home))

    def test_drawing_again_removes_them(self):
        code, out = self.write()
        self.assertIsNone(code)
        self.assertIn('resources-rectangle-320x360/fonts: 12 obsolete files removed', out)
        self.assertFalse(os.path.exists(os.path.dirname(self.left)))
        self.assertIsNone(self.check()[0])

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


class Spacing(unittest.TestCase):
    """The committed fonts and their metrics, for every screen, by the spacing rules (#21)."""

    # As decided on the mock-up (#21): per design, on each reference screen, the digit gap, hours to
    # minutes, a digit's height; stacked, tens to ones, and the rows.
    DECIDED = {
        'WaistedSlanted': {416: (12, 18, 86, 18, 24), 280: (8, 12, 59, 12, 16)},
        'Geometric': {416: (12, 18, 94, 18, 24), 280: (8, 12, 63, 12, 16)},
        'Notation': {416: (10, 15, 116, 16, 20), 280: (7, 11, 80, 10, 14)},
        'RoundedRobotic': {416: (8, 12, 87, 12, 16), 280: (5, 8, 60, 8, 10)},
        'RoundishUpright': {416: (14, 21, 78, 22, 28), 280: (9, 14, 52, 14, 18)},
    }
    LEANING = {'WaistedSlanted': 3}     # degrees to the right, as the design was saved; the others are upright

    @classmethod
    def setUpClass(cls):
        cls.tool = load('make_fonts', 'make-fonts.py')
        cls.fonts = []      # (screen, name, metrics, the ten glyphs)
        for screen in cls.tool.SCREENS:
            home = os.path.join(cls.tool.ROOT, cls.tool.directory(screen), 'fonts')
            with open(os.path.join(home, 'metrics.json'), encoding='utf-8') as f:
                table = json.load(f)
            for name, m in table.items():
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
                if shape == 'round' and width in self.DECIDED[name]:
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
                    self.assertAlmostEqual(lead, left, delta=0.25, msg='the lead')
                    self.assertAlmostEqual(lead + span, right, delta=0.25, msg='the lead and the span')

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

    def test_the_widest_time_takes_88_percent_of_the_width(self):
        # At most, and less by no more than the whole pixels of the gaps and the digits cost.
        for screen, name, m, glyphs in self.fonts:
            with self.subTest(font=name, screen=screen):
                _, width, _ = screen
                self.assertLessEqual(self.tool.widest(m), 0.88 * width)
                self.assertGreater(self.tool.widest(m), 0.86 * width)

    def test_no_pair_of_digits_touches_as_drawn(self):
        for screen, name, m, glyphs in self.fonts:
            with self.subTest(font=name, screen=screen):
                self.assertEqual(self.tool.touching(glyphs, m), [])

    def test_digits_that_touch_are_found(self):
        t = self.tool
        for screen, name, m, glyphs in self.fonts:
            with self.subTest(font=name, screen=screen):
                close = list(m)
                close[t.GAP] = 0
                pairs = t.touching(glyphs, close)
                self.assertIn('88', pairs)

    def test_a_design_without_a_digit_gap_is_refused(self):
        with self.assertRaises(SystemExit) as stop:
            self.tool.draw_font('quill', {}, KEPT)
        self.assertIn('quill has no digit gap', stop.exception.code)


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

    def refused(self):
        code, out = self.run_tool(self.tool.check)
        self.assertIn('PROBLEM', code)
        self.assertIn('FAIL  resources-icon-40', out)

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


class IconDrawing(unittest.TestCase):
    """The icon at every size the repository has, and at two that none of the face's watches asks for."""

    def setUp(self):
        self.tool = load('launcher_icon', 'launcher_icon.py')
        homes = glob.glob(os.path.join(os.path.dirname(TOOLS), 'resources-icon-*'))
        self.sizes = sorted(int(home.rsplit('-', 1)[1]) for home in homes) + [38, 512]
        self.assertIn(40, self.sizes)

    def test_the_parts_are_the_chosen_drawing_s(self):
        for size, chosen in ((40, (9, 6, 2, 33)), (60, (13, 9, 3, 49))):
            upper, _, stem = self.tool.layout(size)
            self.assertEqual((upper[2], stem[2], stem[0] - upper[0] - upper[2], stem[3]), chosen)

    def test_the_parts_are_on_whole_pixels_centred_and_apart(self):
        for size in self.sizes:
            with self.subTest(size=size):
                upper, middle, stem = self.tool.layout(size)
                for part in (upper, middle, stem):
                    self.assertTrue(all(isinstance(value, int) for value in part[:4]))
                self.assertEqual(upper[1], stem[1])
                self.assertEqual(2 * middle[1] + middle[3], 2 * stem[1] + stem[3])
                self.assertGreaterEqual(stem[0] - upper[0] - upper[2], 2)
                self.assertGreaterEqual(middle[1] - upper[1] - upper[3], 3)
                # In the middle of the icon, to the pixel an odd remainder leaves over.
                self.assertIn(upper[0] - (size - stem[0] - stem[2]), (0, 1))
                self.assertIn(stem[1] - (size - stem[1] - stem[3]), (0, 1))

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


if __name__ == '__main__':
    unittest.main()

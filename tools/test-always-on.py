#!/usr/bin/env python3
"""Test tools/always-on.py: that its count is what painting the screen gives, and that a wrong mesh
is refused.

make check-always-on passes on the repository, so nothing there shows that it would fail. This runs it
on a copy with one thing made wrong at a time: the picture, the pattern's move from minute to minute,
the screens that get it.

    tools/test-always-on.py       (make test-always-on, part of make check)

Needs Pillow; no SDK.
"""
import contextlib
import importlib.util
import io
import os
import shutil
import tempfile
import unittest

from PIL import Image

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROUND, SQUARE, MIP = ('round', 416, 416), ('rectangle', 320, 360), ('round', 280, 280)
# Without the mesh this design lights more than 10 % of a round screen.
HEAVIEST = 'Bricks'


def load():
    spec = importlib.util.spec_from_file_location('always_on', os.path.join(TOOLS, 'always-on.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def font_of(tool, screen, name):
    return next(f for f in tool.committed(screen) if f.name == name)


def mesh_of(tool, period, places=(0,)):
    return tool.Mesh(period, set(places), tool.constant('SIDE'), tool.constant('MARGIN'))


class Counting(unittest.TestCase):
    def setUp(self):
        self.tool = load()

    def painted(self, font, layout, time, lower, period, shown=None):
        """The screen's lit pixels, painted: the digits from the font's sheet, then the picture side
        by side over them, as source/Mesh.mc lays it. Written out apart from the tool's sums. On a 12-hour watch, with
        `shown` the place of its am and pm bars, no tens for some hours, and the two bars."""
        fonts = self.tool.fonts
        digits = (fonts.TIMES if shown is None else fonts.TIMES_12)[time]
        _, width, height = font.screen
        image = Image.new('L', (width, height))
        at = (fonts.place(layout, font.screen, font.m, digits) if shown is None
              else fonts.place_with_marks(layout, shown, font.screen, font.m, digits, font.marks))
        with Image.open(font.path) as sheet:
            for d, (x, y) in zip((*digits, 10, 10), at):
                if d == -1:
                    continue
                start = sum(font.m[fonts.WIDTHS + i] + 1 for i in range(d))
                wide, high = (font.m[fonts.WIDTHS + d], font.m[fonts.HEIGHT]) if d < 10 else font.marks[:2]
                box = (start, 0, start + wide, high)
                # Its ink alone: the boxes of two leaning digits can overlap, though their ink does not.
                glyph = sheet.crop(box)
                image.paste(glyph, (x, y + lower), glyph.point(lambda v: 255 if v else 0))
        picture = self.tool.draw(period, 144)
        x0 = min(at[0][0], at[2][0]) - 2
        y0 = at[0][1] - 2
        x0 -= (x0 + y0 + time % 60) % period
        right = max(at[i][0] + font.m[fonts.WIDTHS + digits[i]] for i in (1, 3)) + 2
        bottom = at[3][1] + font.m[fonts.HEIGHT] + 2
        for x, y in at[4:]:
            right, bottom = max(right, x + font.marks[0] + 2), max(bottom, y + font.marks[1] + 2)
        for y in range(y0, bottom, 144):
            for x in range(x0, right, 144):
                image.paste(0, (x, y), picture.getchannel('A'))
        return {(i % width, i // width) for i, v in enumerate(image.tobytes()) if v}

    def test_the_count_is_what_painting_gives(self):
        for screen in (ROUND, SQUARE):
            for font in self.tool.committed(screen):
                for period in (2, 3):
                    for layout in self.tool.fonts.LAYOUTS:
                        tallies = font.tallies(period)
                        for time in (0, 59, 671, 1413, 1439):
                            for lower in (0, 1):
                                with self.subTest(font=font.name, screen=screen, layout=layout, time=time, period=period):
                                    painted = self.painted(font, layout, time, lower, period)
                                    self.assertEqual(self.tool.lit_at(font, layout, time, lower, mesh_of(self.tool, period),
                                                                      tallies), len(painted))
                                    # And the rule in words: lit where x + y + minute is a multiple.
                                    self.assertTrue(all((x + y + time) % period == 0 for x, y in painted))
                                    if time < 720:      # and Lite's 12-hour time, with the bars side by side
                                        painted = self.painted(font, layout, time, lower, period, 0)
                                        self.assertEqual(self.tool.lit_at(font, layout, time, lower, mesh_of(self.tool, period),
                                                                          tallies, 0), len(painted))

    def test_premium_s_count_is_what_painting_gives(self):
        # Its own scenes, each through the mesh it has there: the columns, and the largest digits.
        seen, places = set(), set()
        for screen in (ROUND, SQUARE):
            for font, layout, mesh, shown in self.tool.scenes(screen, 'Premium', lambda period: mesh_of(self.tool, period)):
                if shown is None:
                    seen.add((screen, font.name, layout, mesh.period))
                else:
                    places.add((screen, font.name, layout, shown, mesh.period))
                tallies = font.tallies(mesh.period)
                for time in (59, 671, 1413) if shown is None else (91, 671):
                    with self.subTest(font=font.name, screen=screen, layout=layout, time=time, period=mesh.period, shown=shown):
                        painted = self.painted(font, layout, time, 1, mesh.period, shown)
                        self.assertEqual(self.tool.lit_at(font, layout, time, 1, mesh, tallies, shown), len(painted))
                        self.assertTrue(all((x + y + time) % mesh.period == 0 for x, y in painted))
        # Every design in columns at the size of one line, and largest in both alignments; and Premium's own
        # designs in one line and on the centre line too, which for the others is Lite's count.
        fonts = self.tool.fonts
        self.assertEqual(len(seen), 2 * (3 * len(fonts.DESIGNS) + 2 * len(fonts.PREMIUM_DESIGNS)))
        self.assertEqual({(name, layout) for screen, name, layout, period in seen if period == 2 and screen == ROUND},
                         {(fonts.font_id(d), 'Columns') for d in fonts.DESIGNS}
                         | {(fonts.font_id(d), layout) for d in fonts.PREMIUM_DESIGNS for layout in fonts.LAYOUTS})
        self.assertEqual({name for screen, name, _, period in seen if period == 4 and screen == SQUARE},
                         {'BricksLargest', 'BricksLargestColumns'})
        self.assertFalse([1 for screen, _, _, period in seen if period == 4 and screen == ROUND])
        # On a 12-hour watch, with the bars in each of the three places: every design in one line, stacked and in
        # columns, less what is Lite's count, and largest in both alignments, in digits of its own.
        lites = {(fonts.font_id(d), layout, 0) for d in fonts.LITE_DESIGNS for layout in fonts.LAYOUTS}
        want = {(fonts.font_id(d), layout, shown) for d in fonts.DESIGNS for layout in ('Line', 'Stacked', 'Columns')
                for shown in range(3)} - lites
        largest = {(fonts.font_id(d) + 'Largest12', layout, shown) for d in fonts.DESIGNS for layout in fonts.STACKS
                   for shown in range(3)}
        for screen in (ROUND, SQUARE):
            self.assertEqual({p[1:4] for p in places if p[0] == screen}, want | largest)
        self.assertTrue(all(period == (2 if 'Largest' not in name else 4 if screen == SQUARE and name.startswith('Bricks') else 3)
                            for screen, name, _, _, period in places))

    def test_lite_s_scenes_are_both_layouts_on_both_watches(self):
        scenes = self.tool.scenes(ROUND, 'Lite', lambda period: mesh_of(self.tool, period))
        self.assertEqual(sorted((font.name, layout, str(shown)) for font, layout, _, shown in scenes), sorted(
            (self.tool.fonts.font_id(d), layout, shown) for d in self.tool.fonts.LITE_DESIGNS
            for layout in self.tool.fonts.LAYOUTS for shown in ('None', '0')))

    def test_the_bars_are_counted_and_covered(self):
        # A mesh that ends with the digits leaves the bars bare; and on top of a digit they are found.
        whole = self.tool.covered
        self.tool.covered = lambda *a: whole(*a[:-1])
        with self.assertRaisesRegex(self.tool.Wrong, 'am above pm: the mesh does not cover'):
            font = next(f for f in self.tool.committed(ROUND, 'Premium') if f.name == HEAVIEST)
            for shown in (1, 2):
                for layout in self.tool.fonts.LAYOUTS:
                    self.tool.Count(font, layout, mesh_of(self.tool, 2), shown)
        self.tool.covered = whole
        font = font_of(self.tool, ROUND, HEAVIEST)
        font.marks[3] -= 40
        with self.assertRaisesRegex(self.tool.Wrong, 'side by side: digits overlap'):
            self.tool.Count(font, 'Line', mesh_of(self.tool, 2), 0)

    def test_a_grey_pixel_counts_as_lit(self):
        font = font_of(self.tool, ROUND, 'Hourglass')
        home = os.path.join(self.tool.ROOT, 'resources-round-416x416', 'fonts', 'Hourglass.png')
        with Image.open(home) as sheet:
            data = sheet.tobytes()
        self.assertGreater(sum(0 < v < 255 for v in data), 0)
        self.assertEqual(sum(map(len, font.lit)), sum(v > 0 for v in data))

    def test_the_share_of_a_round_screen_is_of_its_glass(self):
        self.assertAlmostEqual(self.tool.area(ROUND), 135918, delta=1)
        self.assertEqual(self.tool.area(SQUARE), 320 * 360)

    def test_a_run_is_of_one_pixel_in_consecutive_minutes(self):
        run = self.tool.longest_run
        self.assertEqual(run([0b01, 0b10, 0b01]), 1)
        self.assertEqual(run([0b01, 0b11, 0b10]), 2)
        self.assertEqual(run([0b100, 0b101, 0b111, 0b001, 0]), 3)
        self.assertEqual(run([1, 0, 1]), 1)
        self.assertEqual(run([0, 0]), 0)
        self.assertEqual(run([1] * 50), self.tool.LONGEST)

    def test_1_in_3_lights_two_thirds_of_1_in_2_and_no_pixel_twice(self):
        font = font_of(self.tool, ROUND, HEAVIEST)
        for layout in self.tool.fonts.LAYOUTS:
            two, three = (self.tool.Count(font, layout, mesh_of(self.tool, p)) for p in (2, 3))
            self.assertAlmostEqual(three.share / two.share, 2 / 3, delta=0.02)
            self.assertEqual((two.run, two.still, three.run, three.still), (1, 1, 1, 1))

    def test_a_pattern_that_stands_still_is_found(self):
        self.tool.left = lambda x, y, minute, period: x - (x + y) % period
        count = self.tool.Count(font_of(self.tool, ROUND, HEAVIEST), 'Line', mesh_of(self.tool, 2))
        self.assertEqual((count.run, count.still), (self.tool.LONGEST, self.tool.LONGEST))

    def test_a_pattern_that_waits_a_minute_is_found(self):
        self.tool.left = lambda x, y, minute, period: x - (x + y + minute // 2) % period
        count = self.tool.Count(font_of(self.tool, ROUND, HEAVIEST), 'Stacked', mesh_of(self.tool, 2))
        self.assertEqual((count.run, count.still), (2, 2))

    def test_a_pattern_that_repeats_at_the_turn_of_the_hour_is_found(self):
        # Minute 0 drawn as 59: the same pixels at 59, 0 and 1, midnight's among them.
        self.tool.left = lambda x, y, minute, period: x - (x + y + (minute or 59)) % period
        count = self.tool.Count(font_of(self.tool, ROUND, HEAVIEST), 'Line', mesh_of(self.tool, 2))
        self.assertEqual((count.run, count.still), (3, 3))

    def test_digits_the_mesh_does_not_cover_are_refused(self):
        whole = self.tool.covered
        for cut in ((144, 0, 0, 0), (0, 0, -144, 0), (0, 0, 0, -144)):
            self.tool.covered = lambda *a: tuple(v + c for v, c in zip(whole(*a), cut))
            with self.assertRaisesRegex(self.tool.Wrong, 'does not cover'):
                self.tool.Count(font_of(self.tool, ROUND, HEAVIEST), 'Line', mesh_of(self.tool, 2))


class Refusals(unittest.TestCase):
    """The whole check, on a copy with two AMOLED screens, a round and a rectangular one, and a MIP one."""

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.tool = load()
        self.tool.fonts.SCREENS = (MIP, ROUND, SQUARE)
        root, self.root = self.tool.ROOT, directory.name
        self.tool.ROOT = self.root
        os.makedirs(os.path.join(self.root, 'source'))
        os.makedirs(os.path.join(self.root, 'premium', 'source'))
        for path in ('source/Mesh.mc', 'monkey.jungle', 'premium/source/LargestMesh.mc', 'premium.jungle'):
            shutil.copy(os.path.join(root, path), os.path.join(self.root, path))
        screens = [os.path.join(home, self.tool.fonts.directory(s)) for home in ('', 'premium') for s in (ROUND, SQUARE)]
        for path in sorted(self.tool.PICTURES.values()) + screens:
            shutil.copytree(os.path.join(root, path), os.path.join(self.root, path))
        # Of Premium's own designs one, Twig, so that each check takes a few seconds: what is refused does not
        # depend on how many there are.
        for screen in (ROUND, SQUARE):
            path = os.path.join(self.root, 'premium', self.tool.fonts.directory(screen), 'fonts', 'fonts.xml')
            with open(path, encoding='utf-8') as f:
                lines = f.read().splitlines(keepends=True)
            others = tuple(f'<jsonData id="{self.tool.fonts.font_id(d)}Metrics"'
                           for d in self.tool.fonts.PREMIUM_DESIGNS if d != 'twig')
            with open(path, 'w', encoding='utf-8') as f:
                f.writelines(line for line in lines if not line.strip().startswith(others))
        self.picture = os.path.join(self.root, 'resources-always-on', 'drawables', 'mesh_2.png')

    def check(self, mode='--check'):
        """(what it exited with, None if it did not; what it printed)."""
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            try:
                self.tool.main([mode] if mode else [])
            except SystemExit as stop:
                return stop.code, out.getvalue()
        return None, out.getvalue()

    def edit(self, path, old, new):
        full = os.path.join(self.root, path)
        with open(full, encoding='utf-8') as f:
            text = f.read()
        self.assertIn(old, text)
        with open(full, 'w', encoding='utf-8') as f:
            f.write(text.replace(old, new))

    def test_the_repository_s_passes_on_the_amoled_screens_alone(self):
        code, out = self.check()
        self.assertIsNone(code)
        for edition in ('Lite', 'Premium'):
            self.assertIn(f'OK    round-416x416, {edition}', out)
            self.assertIn(f'OK    rectangle-320x360, {edition}', out)
        self.assertNotIn('280x280', out)

    def test_a_picture_that_is_clear_all_over_is_refused(self):
        Image.new('LA', (144, 144), (0, 0)).save(self.picture)
        code, out = self.check()
        self.assertIn('PROBLEM', code)
        self.assertRegex(out, rf'FAIL  round-416x416, Lite: at most 1\d\.\d+ % of the pixels lit \({HEAVIEST}')
        self.assertIn('a pixel at most 10 min in a row', out)

    def test_a_picture_with_another_pattern_is_refused(self):
        for period in (3, 4, 6):
            self.tool.draw(period, 144).save(self.picture)
            self.assertIn('does not repeat every 2 pixels', self.check()[0])

    def test_a_picture_with_one_clear_pixel_too_many_is_refused(self):
        with Image.open(self.picture) as image:
            image = image.convert('RGBA')
        image.putpixel((71, 70), (0, 0, 0, 0))
        image.save(self.picture)
        self.assertIn('does not repeat', self.check()[0])

    def test_a_picture_that_is_not_quite_black_is_refused(self):
        for pixel in ((1, 0, 0, 255), (0, 0, 0, 254)):
            image = self.tool.draw(2, 144).convert('RGBA')
            image.putpixel((1, 0), pixel)
            image.save(self.picture)
            self.assertIn('neither black nor clear', self.check()[0])

    def test_a_missing_or_broken_picture_is_refused(self):
        with open(self.picture, 'w', encoding='utf-8') as f:
            f.write('version https://git-lfs.github.com/spec/v1\n')
        self.assertIn('cannot be read', self.check()[0])
        os.remove(self.picture)
        self.assertIn('cannot be read', self.check()[0])

    def test_another_size_in_the_watch_s_code_is_refused(self):
        self.edit('source/Mesh.mc', 'const SIDE = 144;', 'const SIDE = 120;')
        self.assertIn('SIDE is 120', self.check()[0])

    def test_a_period_without_a_picture_is_refused(self):
        self.edit('source/Mesh.mc', 'const PERIOD = 2;', 'const PERIOD = 5;')
        self.assertIn('a period of 5 has no picture', self.check()[0])

    def test_a_period_that_does_not_divide_the_hour_is_refused(self):
        with self.assertRaisesRegex(self.tool.Wrong, 'must divide'):
            self.tool.draw(8, 144)

    def test_a_screen_neither_given_the_mesh_nor_spared_it_is_refused(self):
        line = 'round-416x416.resourcePath = $(round-416x416.resourcePath);resources-always-on'
        self.edit('monkey.jungle', line, '')
        self.assertIn('must either give round-416x416 the mesh', self.check()[0])

    def test_a_screen_given_the_mesh_and_spared_it_is_refused(self):
        line = 'round-416x416.resourcePath = $(round-416x416.resourcePath);resources-always-on'
        self.edit('monkey.jungle', line, line + '\n' + line.replace('416', '280'))
        self.assertIn('must either give round-280x280 the mesh', self.check()[0])

    # Premium's meshes for the largest digits, one thing wrong at a time.

    LARGEST = 'premium/source/LargestMesh.mc'

    def over(self, screen, period):
        """The check refuses Premium on the screen, for too many pixels lit at 1 in `period`, and Lite nowhere."""
        code, out = self.check()
        self.assertIn('PROBLEM', code)
        self.assertRegex(out, rf'FAIL  {screen}, Premium: at most 1\d\.\d+ % of the pixels lit'
                              rf' \(BricksLargest\w*, \w+, 24 hours, 1 in {period},')
        self.assertNotRegex(out, 'FAIL .*Lite')

    def test_the_largest_digits_with_lite_s_period_are_refused(self):
        self.edit(self.LARGEST, 'const PERIOD = 3;', 'const PERIOD = 2;')
        self.edit('premium.jungle', 'premium/resources-always-on\n', 'resources-always-on\n')
        self.over('round-416x416', 2)

    def test_a_period_for_the_largest_digits_without_a_picture_is_refused(self):
        self.edit(self.LARGEST, 'const PERIOD = 3;', 'const PERIOD = 5;')
        self.assertIn('a period of 5 has no picture', self.check()[0])

    def test_the_densest_digits_with_the_others_period_are_refused(self):
        self.edit(self.LARGEST, 'const LONGER_PERIOD = 4;', 'const LONGER_PERIOD = 3;')
        self.over('rectangle-320x360', 3)

    def test_another_design_than_the_densest_with_the_longer_period_is_refused(self):
        self.edit(self.LARGEST, 'Designs.BRICKS;', 'Designs.ABACUS;')
        self.over('rectangle-320x360', 3)

    def test_a_rectangular_screen_without_the_longer_period_s_picture_is_refused(self):
        self.edit('premium.jungle', 'rectangle-320x360.resourcePath = $(rectangle-320x360.resourcePath);'
                  'premium/resources-always-on-rectangle', '')
        self.over('rectangle-320x360', 3)

    def test_an_amoled_screen_without_premium_s_picture_is_refused(self):
        self.edit('premium.jungle', 'round-416x416.resourcePath = $(round-416x416.resourcePath);premium/resources-always-on', '')
        self.assertIn('premium.jungle must give round-416x416 the mesh', self.check()[0])

    def test_a_mip_screen_with_a_picture_of_premium_s_is_refused(self):
        for picture in ('premium/resources-always-on', 'premium/resources-always-on-rectangle'):
            with self.subTest(picture=picture):
                self.setUp()
                line = f'round-280x280.resourcePath = $(round-280x280.resourcePath);{picture}\n'
                self.edit('premium.jungle', 'round-416x416.resourcePath = $(round-416x416.resourcePath);premium/resources-always-on\n',
                          'round-416x416.resourcePath = $(round-416x416.resourcePath);premium/resources-always-on\n' + line)
                self.assertIn('round-280x280', self.check()[0])

    def test_a_wrong_picture_for_the_largest_digits_is_refused(self):
        for period, home in ((3, 'resources-always-on'), (4, 'resources-always-on-rectangle')):
            path = os.path.join(self.root, 'premium', home, 'drawables', f'mesh_{period}.png')
            with self.subTest(period=period):
                self.tool.draw(period - 1, 144).save(path)
                self.assertIn(f'does not repeat every {period} pixels', self.check()[0])
                self.tool.draw(period, 144).save(path)
        # 1 in 2 does repeat every 4, but lights twice as many.
        self.tool.draw(2, 144).save(path)
        self.over('rectangle-320x360', 4)

    def test_a_picture_of_the_mesh_declared_elsewhere_is_refused(self):
        # In Lite's resources it would be in Lite's program; in Premium's it could take the place of the right one.
        for path in ('resources/drawables/more.xml', 'resources-round-416x416/more.xml', 'premium/resources-base/more.xml'):
            full = os.path.join(self.root, path)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, 'w', encoding='utf-8') as f:
                f.write('<drawables><bitmap id="Mesh3" filename="mesh_3.png"/></drawables>')
            with self.subTest(path=path):
                self.assertEqual(self.tool.misplaced(self.tool.pictures(144)), [path])
                self.assertIn(f'FAIL  {path}', self.check(None)[1])
            os.remove(full)

    def test_drawing_puts_a_wrong_picture_right(self):
        os.remove(self.picture)
        self.edit('resources-always-on/drawables/drawables.xml', 'Mesh2', 'Mesh')
        self.assertIsNone(self.check(None)[0])
        self.assertIsNone(self.check()[0])


if __name__ == '__main__':
    unittest.main()

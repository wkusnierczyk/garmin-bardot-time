#!/usr/bin/env python3
"""Test what tools/check-description.py and tools/make-graphics.py --check refuse, one mistake at a time. Both
pass on the repository, so nothing there shows that they would fail.

The pictures it spoils are copies, in a directory for each test under gen/test-listing/, which is build
output. The page's own placing of the digits is run in Node.js, where there is one. Needs Pillow; no SDK.
"""
import ast
import contextlib
import importlib.util
import inspect
import io
import json
import os
import re
import shutil
import subprocess
import textwrap
import unittest
from unittest import mock

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS)


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, os.path.join(TOOLS, file))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


store, graphics = load('check_description', 'check-description.py'), load('make_graphics', 'make-graphics.py')
DESIGNS = store.read(store.DESIGNS)


class Description(unittest.TestCase):
    """Each mistake in either edition's."""

    def setUp(self):
        self.files = {edition: (store.read(path), '\n'.join(map(store.read, strings)), store.read(manifest))
                      for edition, (path, manifest, strings) in store.EDITIONS.items()}

    def problems(self, edition, text=None, strings=None, designs=DESIGNS, manifest=None):
        held = self.files[edition]
        return store.problems(edition, held[0] if text is None else text, strings or held[1], designs, manifest or held[2])

    def refused(self, reason, change):
        for edition in self.files:
            with self.subTest(edition):
                self.assertIn(reason, ' '.join(self.problems(edition, change(self.files[edition][0]))))

    def test_as_they_are(self):
        self.assertEqual({edition: self.problems(edition) for edition in self.files}, {'lite': [], 'premium': []})

    def test_empty(self):
        self.refused('empty', lambda text: ' \n')

    def test_too_long(self):
        self.refused('over 4000', lambda text: text + 'a' * store.LIMIT)

    def test_a_symbol_the_store_refuses(self):
        self.refused('♥', lambda text: text + '♥')

    def test_each_name_left_out(self):
        """Ice among them, which "licence" ends with but for a letter; and Brush, which has "a brush running dry" beside it."""
        for edition, designs, others in (('lite', 5, 10), ('premium', 16, 27)):
            text, strings, _ = self.files[edition]
            named, settings = store.names(edition, strings, DESIGNS)
            self.assertEqual((len(named), len(settings)), (designs, others), (named, settings))
            for names, flags in ((named, 0), (settings, re.I)):
                for name in names:
                    if name not in store.UNNAMED[edition]:
                        with self.subTest(edition, name=name):
                            without = re.sub(rf'\b{name}\b', '', text, flags=flags)
                            self.assertIn(f'does not name {name}', ' '.join(self.problems(edition, without)))

    def test_the_line_of_each_of_premium_s_own_designs_left_out(self):
        """That line alone: Quill's names Pennant too, and the sentence on the picture may name Twig."""
        text = self.files['premium'][0]
        own = store.designs('premium', DESIGNS)[len(store.designs('lite', DESIGNS)):]
        self.assertEqual(len(own), 11)
        for name in own:
            with self.subTest(name):
                without, n = re.subn(rf'^- {name}: .*\n', '', text, flags=re.M)
                self.assertEqual(n, 1)
                self.assertIn(f'it has no line "- {name}: ..."', self.problems('premium', without))

    def test_lite_need_not_name_premium_s_designs(self):
        """Though Lite's strings have their names, for its list of them on the watch."""
        text, strings, _ = self.files['lite']
        self.assertIn('<string id="DesignBristle">Bristle<', strings)
        self.assertNotIn('Bristle', text)
        self.assertEqual(self.problems('lite'), [])

    def test_another_number_of_designs(self):
        self.refused('must say "eleven more designs"', lambda text: text.replace('eleven', 'ten'))
        text = self.files['premium'][0].replace('16 designs', '15 designs')
        self.assertIn('must say "16 designs"', ' '.join(self.problems('premium', text)))
        fewer = DESIGNS.replace(', "Twig"', '')
        self.assertNotEqual(fewer, DESIGNS)
        for edition in self.files:
            self.assertIn('must say "ten more designs"', ' '.join(self.problems(edition, designs=fewer)))

    def test_designs_that_cannot_be_read(self):
        self.assertIn('no designs of both editions', ' '.join(self.problems('premium', designs='')))

    def test_a_permission_that_the_text_denies(self):
        for edition, (_, manifest, _) in store.EDITIONS.items():
            asked = self.files[edition][2].replace('<iq:permissions/>', '<iq:uses-permission id="Sensor"/>')
            self.assertNotEqual(asked, self.files[edition][2])
            self.assertIn(f'{manifest} asks for some', ' '.join(self.problems(edition, manifest=asked)))

    def test_the_check_looks_at_both(self):
        """With either one missing or empty, it fails, and says which."""
        real = store.read
        for edition, (path, _, _) in store.EDITIONS.items():
            def read(name, path=path):
                if name == path:
                    raise FileNotFoundError(name)
                return real(name)
            for spoilt, said in ((read, f'{path} is missing'),
                                 (lambda name, path=path: '' if name == path else real(name), f'{path}: it is empty')):
                out = io.StringIO()
                with self.subTest(edition, said=said), mock.patch.object(store, 'read', spoilt), \
                        contextlib.redirect_stdout(out), self.assertRaises(SystemExit):
                    store.main()
                self.assertIn(said, out.getvalue())


class Pictures(unittest.TestCase):
    """On copies of two of the pictures, one without a watch and one with."""

    CAPTURE, SHOT = f'{graphics.STORE}/BarDotTimeCapture.png', f'{graphics.STORE}/BarDotTime1.png'

    def setUp(self):
        self.root = os.path.join(ROOT, 'gen', 'test-listing', self._testMethodName)
        few = {path: graphics.pictures()[path] for path in (self.CAPTURE, self.SHOT)}
        for home in (graphics.STORE, graphics.PREMIUM_STORE, 'tools'):
            os.makedirs(os.path.join(self.root, home), exist_ok=True)
        self.copy(self.CAPTURE)
        self.copy(graphics.PICTURES)
        for name, value in (('ROOT', self.root), ('pictures', lambda: few),
                            ('digits_js', lambda: graphics.watch.source(graphics.DIGITS_JS)), ('page', lambda text: text),
                            ('facts', lambda text: []), ('unshown', lambda files: [])):
            patch = mock.patch.object(graphics, name, value)
            patch.start()
            self.addCleanup(patch.stop)
        unproved = mock.patch.object(graphics.watch, 'unproved', list)      # Proof's
        unproved.start()
        self.addCleanup(unproved.stop)

    def copy(self, path, to=None):
        shutil.copy(os.path.join(ROOT, path), os.path.join(self.root, to or path))

    def result(self):
        """What the check prints, and whether it passed; with no device definitions, as in CI."""
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            try:
                graphics.check('/nowhere')
            except SystemExit:
                return False, out.getvalue()
        return True, out.getvalue()

    def refused(self, reason):
        passed, said = self.result()
        self.assertFalse(passed)
        self.assertIn(reason, said)

    def save(self, path, change):
        """A picture changed by hand."""
        with graphics.Image.open(os.path.join(ROOT, path)) as held:
            image = change(held.copy())
        with open(os.path.join(self.root, path), 'wb') as f:
            f.write(graphics.encoded(path, image))

    @staticmethod
    def paint(image):
        colour = image.getpixel((100, 137))
        image.putpixel((100, 137), (colour[0] ^ 1, *colour[1:]))
        return image

    def test_as_they_are(self):
        self.copy(self.SHOT)
        passed, said = self.result()
        self.assertTrue(passed, said)

    def test_a_changed_theme(self):
        self.copy(self.SHOT)
        with mock.patch.dict(graphics.watch.ALL_THEMES, {graphics.watch.INSTALLED['theme']: (0x55AA00, 0xAA0055, 0)}):
            _, said = self.result()
        self.assertEqual(said.count('not of the face as it is now'), 2)

    def test_a_pixel_painted_over(self):
        self.copy(self.SHOT)
        self.save(self.CAPTURE, self.paint)
        self.refused(f'{self.CAPTURE}: its pixels are not')

    def test_a_pixel_painted_over_in_a_screenshot(self):
        """With a watch in it, so that only its digest can tell where there are no device definitions."""
        self.save(self.SHOT, self.paint)
        self.refused(f'{self.SHOT}: its pixels are not')

    def test_a_painted_picture_with_its_digest_renewed(self):
        self.copy(self.SHOT)
        self.save(self.CAPTURE, self.paint)
        record = graphics.recorded()
        with graphics.Image.open(os.path.join(self.root, self.CAPTURE)) as held:
            record[self.CAPTURE]['pixels'] = graphics.digest(held)
        with mock.patch.object(graphics, 'recorded', lambda: record):
            self.refused('its pixels are not what would be drawn')

    def test_no_record(self):
        self.copy(self.SHOT)
        with mock.patch.object(graphics, 'recorded', dict):
            self.refused(graphics.PICTURES)

    def test_another_size(self):
        self.save(self.SHOT, lambda image: image.resize((100, 137)))
        self.refused('it is 100 x 137, not 200 x 275')

    def test_a_missing_one(self):
        self.refused('FileNotFoundError')

    def test_a_pointer(self):
        with open(os.path.join(self.root, self.SHOT), 'w', encoding='utf-8') as f:
            f.write('version https://git-lfs.github.com/spec/v1\n')
        self.refused('UnidentifiedImageError')

    def test_one_that_nothing_draws(self):
        self.copy(self.SHOT)
        self.copy(self.SHOT, f'{graphics.STORE}/Old.png')
        self.refused('Old.png: nothing draws it')

    def test_one_of_premium_s_that_nothing_draws(self):
        self.copy(self.SHOT)
        self.copy(self.SHOT, f'{graphics.PREMIUM_STORE}/Old.png')
        self.refused(f'{graphics.PREMIUM_STORE}/Old.png: nothing draws it')

    def test_too_heavy(self):
        for path in (f'{graphics.STORE}/BarDotTimeCover.png', f'{graphics.PREMIUM_STORE}/BarDotTimePremiumCover.png'):
            with open(os.path.join(self.root, path), 'wb') as f:
                f.write(bytes(graphics.COVER_BYTES + 1))
            self.assertIn('over 300000', graphics.limits(path))


class Premium(unittest.TestCase):
    """Premium's pictures, and what they must not be."""

    SHOTS = [f'{graphics.PREMIUM_STORE}/BarDotTimePremium{i}.png' for i in range(1, 6)]

    def test_both_editions_have_the_same_pictures_in_the_store(self):
        files = graphics.pictures()
        lite, premium = ({path[len(listing.name):]: files[path][1] for path in files if re.fullmatch(
            re.escape(listing.name) + r'(Cover|Hero|Hero-small|\d)\.png', path)} for listing in graphics.LISTINGS)
        self.assertEqual(lite, premium)
        self.assertEqual(premium, {'Cover.png': (500, 500), 'Hero.png': (1440, 720), 'Hero-small.png': (900, 450),
                                   **{f'{i}.png': (200, 275) for i in range(1, 6)}})

    def test_the_screenshots_show_what_premium_adds(self):
        gallery = graphics.PREMIUM_GALLERY
        self.assertEqual(len({s['design'] for s in gallery} & set(graphics.watch.MORE_DESIGNS)), 5)
        for setting in graphics.watch.STACKED:
            self.assertTrue(any(s.get(setting) and s.get('layout') == 'Stacked' for s in gallery), setting)

    def test_the_cover_has_the_star(self):
        lite, premium = (listing.cover(graphics.COVER) for listing in graphics.LISTINGS)
        wide, high = graphics.COVER
        gold = [i for i, pixel in enumerate(premium.getdata()) if pixel == graphics.COVER_GOLD]
        self.assertNotIn(graphics.COVER_GOLD, set(lite.getdata()))
        # It is whole, in the upper right corner, and as large as on the other faces' covers: 0.38 of the edge from tip
        # to tip is some 11,500 pixels.
        self.assertGreater(len(gold), 11000)
        self.assertTrue(all(wide / 2 < i % wide < wide - 10 and 10 < i // wide < high / 2 for i in gold))
        # The disc under it is black, and all else is the time on black.
        time = graphics.cover_time(graphics.COVER, *graphics.ON_BLACK)
        differ = [i for i, (a, b) in enumerate(zip(time.getdata(), premium.getdata())) if a != b]
        self.assertTrue(all(wide / 2 < i % wide and i // wide < high / 2 for i in differ))
        # Of the hours' second digit it leaves two pieces of the bar, and no speck of a dot.
        rest = {premium.getpixel((x, y)) for y in range(high // 2) for x in range(325, wide)} - {graphics.BLACK}
        self.assertEqual([pixel for pixel in rest if pixel[0] == pixel[2]], [])         # the digit's are grey, the star's gold
        self.assertIn(graphics.WHITE, {time.getdata()[i] for i in differ if premium.getdata()[i] == graphics.BLACK})

    def spoilt(self, path, old, new):
        """Whether the pictures of the store are refused, per picture, with a change in one of the face's files."""
        real = graphics.watch.source
        text = real(path)
        self.assertEqual(text.count(old), 1, old)
        made = lambda: {p: graphics.digest(graphics.pictures()[p][0](graphics.Bodies())) for p in self.SHOTS}
        before = made()
        self.assertEqual(before, {p: graphics.recorded()[p]['made of'] for p in self.SHOTS})
        with mock.patch.object(graphics.watch, 'source', lambda name: text.replace(old, new) if name == path else real(name)):
            after = made()
        return [before[p] != after[p] for p in self.SHOTS]

    def test_a_glyph_of_premium_s_moved(self):
        """Only the picture in that font is refused: its largest digits are another."""
        fonts = f'premium/{graphics.fonts.directory(graphics.watch.ROUND)}/fonts'
        for name, which in (('Quill', 1), ('TwigLargest', 0)):
            line = re.search(r'char id=49 .*', graphics.watch.source(f'{fonts}/{name}.fnt')).group(0)
            moved = self.spoilt(f'{fonts}/{name}.fnt', line, re.sub(r'yoffset=0', 'yoffset=3', line))
            self.assertEqual(moved, [i == which for i in range(5)], name)


class GeneratedHero(unittest.TestCase):
    """Premium's hero, which another tool makes: the check holds it by what it was made from, and never runs that tool."""

    HERO, SMALL = (f'{graphics.PREMIUM_STORE}/BarDotTimePremiumHero{end}.png' for end in ('', '-small'))

    def setUp(self):
        self.root = os.path.join(ROOT, 'gen', 'test-listing', self._testMethodName)
        shutil.rmtree(self.root, ignore_errors=True)
        for path in (self.HERO, self.SMALL, graphics.DESIGN_LIST, graphics.PICTURES):
            os.makedirs(os.path.join(self.root, os.path.dirname(path)), exist_ok=True)
            shutil.copy(os.path.join(ROOT, path), os.path.join(self.root, path))
        self.forbidden = mock.Mock(side_effect=AssertionError('the check must run nothing'))
        self.patch(graphics, 'ROOT', self.root)
        self.patch(graphics.subprocess, 'run', self.forbidden)
        self.patch(graphics.shutil, 'which', lambda name: None)

    def patch(self, owner, name, value):
        patch = mock.patch.object(owner, name, value)
        patch.start()
        self.addCleanup(patch.stop)

    def said(self):
        """What the check says of the two, with the devices' definitions where they are, so nothing is left out for want of them."""
        few, out = {path: graphics.pictures()[path] for path in (self.HERO, self.SMALL)}, io.StringIO()
        page = {'digits_js': lambda: graphics.watch.source(graphics.DIGITS_JS), 'page': lambda text: text,
                'facts': lambda text: [], 'unshown': lambda files: [], 'pictures': lambda: few}
        with contextlib.ExitStack() as stack:
            for name, value in page.items():
                stack.enter_context(mock.patch.object(graphics, name, value))
            stack.enter_context(mock.patch.object(graphics.watch, 'unproved', list))
            stack.enter_context(contextlib.redirect_stdout(out))
            with contextlib.suppress(SystemExit):
                graphics.check(graphics.DEVICES)
        self.forbidden.assert_not_called()
        return [line.strip() for line in out.getvalue().splitlines() if 'PremiumHero' in line]

    def refused(self, reason, small='OK  '):
        hero, other = self.said()
        self.assertTrue(hero.startswith('FAIL'), hero)
        self.assertIn(reason, hero)
        self.assertTrue(other.startswith(small.strip()), other)

    def save(self, path, change):
        with graphics.Image.open(os.path.join(self.root, path)) as held:
            image = change(held.convert('RGB'))
        with open(os.path.join(self.root, path), 'wb') as f:
            f.write(graphics.encoded(path, image))

    @staticmethod
    def paint(image, at=(208, 208)):
        image.putpixel(at, (1, 2, 3))
        return image

    def test_as_it_is(self):
        self.assertEqual([line[:4] for line in self.said()], ['OK  ', 'OK  '])

    def test_another_layout(self):
        self.patch(graphics, 'HERO_LAYOUT', '5a-black')
        self.refused('not of the face as it is now: the layout')

    def test_another_version(self):
        self.patch(graphics, 'GENERATOR', (*graphics.GENERATOR[:2], 'numpy==2.5.6'))
        self.refused('not of the face as it is now: the generator')

    def test_another_screen(self):
        """By its settings; by the face, whose colours change on every watch that shows them; and in another order."""
        screens = list(graphics.HERO_SCREENS)
        with mock.patch.object(graphics, 'HERO_SCREENS', ({**screens[0], 'time': '12:35'}, *screens[1:])):
            self.refused('as it is now: watch 1')
        for theme in {shown.get('theme', graphics.watch.INSTALLED['theme']) for shown in screens if isinstance(shown, dict)}:
            wear = [i for i, shown in enumerate(screens, 1) if isinstance(shown, dict)
                    and shown.get('theme', graphics.watch.INSTALLED['theme']) == theme]
            with self.subTest(theme), mock.patch.dict(graphics.watch.ALL_THEMES, {theme: (0x55AA00, 0xAA0055, 0)}):
                self.refused('as it is now: ' + ', '.join(f'watch {i}' for i in wear))
        with mock.patch.object(graphics, 'HERO_SCREENS', (screens[1], screens[0], *screens[2:])):
            self.refused('as it is now: watch 1, watch 2')
        with mock.patch.object(graphics, 'HERO_SCREENS', tuple(screens[1:])):
            self.refused('as it is now: the screens')

    def test_another_capture(self):
        self.save(graphics.DESIGN_LIST, self.paint)
        self.refused(f'as it is now: watch {graphics.HERO_SCREENS.index(graphics.DESIGN_LIST) + 1}')

    def test_a_capture_of_another_size_or_with_the_case_around_it(self):
        self.save(graphics.DESIGN_LIST, lambda image: self.paint(image, (2, 2)))
        self.refused('is not black outside the round glass')
        self.save(graphics.DESIGN_LIST, lambda image: image.resize((390, 390)))
        self.refused('is 390 x 390, not 416 x 416')

    def test_a_pixel_painted_over(self):
        self.save(self.HERO, self.paint)
        self.refused('its pixels are not those that were drawn', small='FAIL')

    def test_the_store_s_size(self):
        self.save(self.HERO, lambda image: image.resize((1400, 700)))
        self.refused('it is 1400 x 700, not 1440 x 720', small='FAIL')

    def test_a_small_one_that_is_not_the_large_one_s(self):
        self.save(self.SMALL, self.paint)
        record = graphics.recorded()
        with graphics.Image.open(os.path.join(self.root, self.SMALL)) as held:
            record[self.SMALL]['pixels'] = graphics.digest(held)
        with mock.patch.object(graphics, 'recorded', lambda: record):
            hero, small = self.said()
        self.assertTrue(hero.startswith('OK'), hero)
        self.assertIn('its pixels are not what would be drawn', small)

    def test_drawing_without_uvx_changes_nothing(self):
        with mock.patch.object(graphics.Watches, 'there', lambda self: True), \
                mock.patch.object(graphics, 'encoded', self.forbidden), self.assertRaises(SystemExit) as stopped:
            graphics.draw('/nowhere')
        self.assertIn('No uvx', str(stopped.exception))
        self.forbidden.assert_not_called()

    def test_a_generator_that_fails(self):
        self.patch(graphics.subprocess, 'run', lambda *_, **__: subprocess.CompletedProcess([], 2, '', 'no layout 5d-black'))
        with self.assertRaises(SystemExit) as stopped:
            graphics.hero_generated(None)
        self.assertIn('no layout 5d-black', str(stopped.exception))

    def test_the_designs_in_the_capture(self):
        """Neighbours in the list, in its order: with another design between them the capture is out of date."""
        names = graphics.watch.ALL_DESIGNS
        first = names.index(graphics.LISTED[0])
        self.assertEqual(names[first:first + len(graphics.LISTED)], graphics.LISTED)


class Proof(unittest.TestCase):
    """What sends one back to the simulator (make prove-graphics), and what does not: the watch's own code
    changed in earnest, on a copy in memory."""

    watch = graphics.watch

    def setUp(self):
        # Proved as it is now, whatever the repository's own record says.
        self.files = {self.watch.PROOF: json.dumps(self.watch.digests())}
        real = self.watch.source
        patch = mock.patch.object(self.watch, 'source', lambda path: self.files.get(path) or real(path))
        patch.start()
        self.addCleanup(patch.stop)

    def change(self, path, old, new):
        text = self.watch.source(path)
        self.assertEqual(text.count(old), 1, f'{path}: {old}')
        self.files[path] = text.replace(old, new)

    def test_no_record(self):
        self.files[self.watch.PROOF] = 'none'
        self.assertEqual(self.watch.unproved(), [f'{self.watch.PROOF} cannot be read'])

    def test_a_shifted_digit(self):
        self.change('source/Face.mc', 'dc.drawText(at[2 * i], ', 'dc.drawText(at[2 * i] + 1, ')
        self.assertEqual(self.watch.unproved(), ['source/Face.mc'])

    def test_another_rounding(self):
        self.change('source/utils/Layout.mc', 'var half = SUBPIXELS / 2;', 'var half = 0;')
        self.assertEqual(self.watch.unproved(), ['source/utils/Layout.mc'])

    def test_premium_s_code(self):
        """Its places, its fonts and its colours by column, each on its own."""
        for path, old, new, said in (
                ('premium/source/Columns.mc', 'var ones = tens + metrics[APART];', 'var ones = tens + metrics[APART] + 1;',
                 'premium/source/Columns.mc'),
                ('premium/source/Largest.mc', 'columns && ofColumns(design) != null ? 2 : 1', 'columns ? 1 : 1',
                 'premium/source/Largest.mc'),
                ('premium/source/LargestMesh.mc', 'const PERIOD = 3;', 'const PERIOD = 2;', 'premium/source/LargestMesh.mc'),
                ('premium/source/MoreMarks.mc', 'out[9] = out[3];', 'out[11] = out[3];', 'premium/source/MoreMarks.mc'),
                ('premium/source/MoreDesigns.mc', 'ids[design - BRISTLE]', 'ids[design - BRUSH]',
                 'id in premium/source/MoreDesigns.mc'),
                ('premium/source/StackedOptions.mc', '[a, b, a, b]', '[b, a, b, a]',
                 'settings in premium/source/StackedOptions.mc')):
            with self.subTest(path):
                self.change(path, old, new)
                self.assertEqual(self.watch.unproved(), [said])
                del self.files[path]

    def test_what_only_the_menu_reads(self):
        """The names of the settings' values, beside the two functions that draw by them."""
        self.change('premium/source/StackedOptions.mc', 'Rez.Strings.StackedSizeLargest', 'Rez.Strings.Largest')
        self.assertEqual(self.watch.unproved(), [])

    def test_the_samples_are_run_in_the_edition_that_has_them(self):
        editions = [self.watch.edition_of(**sample) for samples in self.watch.SAMPLES.values() for sample in samples]
        self.assertEqual((editions.count('Lite'), editions.count('Premium')), (15, 26))
        shown = {sample.get('design', self.watch.INSTALLED['design']) for samples in self.watch.SAMPLES.values() for sample in samples}
        self.assertEqual(shown, set(self.watch.ALL_DESIGNS))
        files = self.watch.capture_files(design='Twig', layout='Stacked', largest=True)
        self.assertIn('id="design" type="number">15<', files['resources/properties/properties.xml'])
        stacked = files['premium/resources-base/properties/properties.xml']
        self.assertEqual(re.findall(r'id="(\w+)" type="number">(\d)<', stacked),
                         [('stackedColours', '0'), ('stackedAlignment', '0'), ('stackedSize', '1'), ('amPmBars', '0')])
        self.assertIn('premium/resources-stamp/strings/stamp.xml', files)

    def test_the_samples_are_of_12_hours_and_of_24(self):
        """Whether the watch has 12 hours is written into each build, whatever the simulator's setting; with the am and
        pm bars in each of their places, awake and in always-on, both before noon and after."""
        twelve = [sample for samples in self.watch.SAMPLES.values() for sample in samples if sample.get('bars')]
        self.assertEqual({sample['bars'] for sample in twelve}, set(self.watch.BARS))
        self.assertEqual({int(sample['time'][:2]) // 12 for sample in twelve}, {0, 1})
        self.assertEqual({bool(sample.get('asleep')) for sample in twelve}, {True, False})
        for bars, said, stored in ((None, 'true', '0'), *((place, 'false', str(i)) for i, place in enumerate(self.watch.BARS))):
            files = self.watch.capture_files(design='Twig', bars=bars)
            self.assertIn(f'return {said};', files['source/Face.mc'])
            self.assertIn(f'id="amPmBars" type="number">{stored}<', files['premium/resources-base/properties/properties.xml'])
        self.assertIn('lite/resources-stamp/strings/stamp.xml', self.watch.capture_files(bars=self.watch.BARS[0]))
        self.assertIn('premium/resources-stamp/strings/stamp.xml', self.watch.capture_files(bars=self.watch.BARS[1]))

    def test_the_digests_are_the_same_in_every_python(self):
        """An f-string is one word before Python 3.12, and several since."""
        for name, function in self.watch.MIRROR.items():
            tree = ast.parse(textwrap.dedent(inspect.getsource(function)))
            self.assertFalse([n for n in ast.walk(tree) if isinstance(n, ast.JoinedStr)], name)

    def test_another_filter(self):
        self.change('resources-always-on/drawables/drawables.xml', 'dithering="none"', 'dithering="floyd_steinberg"')
        self.assertEqual(self.watch.unproved(), ['resources-always-on/drawables/drawables.xml'])

    def test_the_check_says_what_to_do(self):
        self.change('source/Face.mc', 'dc.drawText(at[2 * i], ', 'dc.drawText(at[2 * i] + 1, ')
        out = io.StringIO()
        with mock.patch.object(graphics, 'pictures', dict), mock.patch.object(graphics, 'unknown', lambda files: []), \
                contextlib.redirect_stdout(out), self.assertRaises(SystemExit):
            graphics.check('/nowhere')
        said = ' '.join(out.getvalue().split())
        self.assertIn('FAIL tools/graphics-proof.json source/Face.mc', said)
        self.assertIn('run make prove-graphics', said)

    def test_comments_and_white_space(self):
        for path in self.watch.MIRRORED:
            text = self.watch.source(path)
            if path.endswith('.mc'):
                text = '/* Another\n   word. */\n' + text.replace('// ', '//   Reworded: ').replace('    ', '  ')
            else:
                text = text.replace('<!-- ', '<!--  Reworded: ')
            self.assertNotEqual(text, self.watch.source(path))
            self.files[path] = text
        self.assertEqual(self.watch.unproved(), [])

    def test_a_comment_mark_in_a_string(self):
        self.assertNotEqual(self.watch.bare('a.mc', 'x("//a");'), self.watch.bare('a.mc', 'x("//b");'))

    def test_a_glyph_moved_by_its_descriptor(self):
        """A yoffset is neither in the metrics nor in the glyphs' pixels. The watch would draw the digit lower,
        so what is drawn here moves too, and the two are to be compared again."""
        path = f'{graphics.fonts.directory(self.watch.ROUND)}/fonts/{self.watch.INSTALLED["design"]}.fnt'
        before = self.watch.screen()
        text = self.watch.source(path)
        moved = re.sub(r'(char id=49 .*?yoffset=)0', r'\g<1>3', text)
        self.assertNotEqual(moved, text)
        self.files[path] = moved
        self.assertEqual(self.watch.unproved(), ["the fonts' .fnt files, beside their glyphs' places and sizes"])
        self.assertNotEqual(self.watch.screen().tobytes(), before.tobytes())

    def test_a_font_drawn_anew(self):
        """Other sizes and places in the sheet, by the same rules, are no reason to compare again."""
        path = f'{graphics.fonts.directory(self.watch.ROUND)}/fonts/Bricks.fnt'
        text = self.watch.source(path)
        wider = re.sub(r'(id=57 x=\d+ y=0 width=)(\d+)(.*xadvance=)(\d+)',
                       lambda m: f'{m[1]}{int(m[2]) + 1}{m[3]}{int(m[4]) + 1}', text)
        self.assertNotEqual(wider, text)
        self.files[path] = wider
        self.assertEqual(self.watch.unproved(), [])

    def test_another_drop_here(self):
        with mock.patch.object(self.watch, 'DROP', 0):
            self.assertEqual(self.watch.unproved(), ['DROP and SHADES in tools/watch_screen.py'])

    def prove(self, same, meanwhile=lambda: None):
        """Whether the record was written, after a comparison with that outcome."""
        home = os.path.join('gen', 'test-listing', self._testMethodName)
        os.makedirs(os.path.join(ROOT, home), exist_ok=True)
        record = os.path.join(home, 'proof.json')
        with open(os.path.join(ROOT, record), 'w', encoding='utf-8') as f:
            f.write('as it was')

        def compare(*_):
            meanwhile()
            return same

        with mock.patch.object(self.watch, 'PROOF', record), mock.patch.object(self.watch, 'compare', compare), \
                contextlib.redirect_stdout(io.StringIO()):
            passed = self.watch.prove('image')
        with open(os.path.join(ROOT, record), encoding='utf-8') as f:
            written = f.read() != 'as it was'
        self.assertEqual(written, passed)
        return written

    def test_a_failed_comparison_records_nothing(self):
        self.assertFalse(self.prove(False))

    def test_a_passed_one_records(self):
        self.assertTrue(self.prove(True))

    def test_a_change_during_the_comparison_records_nothing(self):
        self.assertFalse(self.prove(True, lambda: self.change(
            'source/Face.mc', 'dc.drawText(at[2 * i], ', 'dc.drawText(at[2 * i] + 1, ')))


class Page(unittest.TestCase):

    text = graphics.watch.source(graphics.PAGE)

    def test_a_digit_drawn_by_hand(self):
        spoilt = re.sub(r'(<svg data-digit="7"[^>]*>).*?</svg>', r'\1</svg>', self.text, flags=re.S)
        self.assertNotEqual(spoilt, self.text)
        self.assertEqual(graphics.page(spoilt), self.text)

    def wrong(self, old, new, reason, count=1):
        self.assertEqual(self.text.count(old), count, old)
        self.assertIn(reason, ' '.join(graphics.facts(self.text.replace(old, new))))

    def test_what_it_says_by_hand(self):
        self.assertEqual(graphics.facts(self.text), [])

    def test_a_choice_missing(self):
        self.wrong('<label><input type="radio" name="theme" value="Ice">Ice</label>', '', 'the choices of the theme')

    def test_a_choice_by_another_name(self):
        self.wrong('value="Bricks">Bricks<', 'value="Bricks">Brick<', 'the choices of the design')

    def test_a_theme_renamed_in_the_face(self):
        themes = {('Glacier' if name == 'Ice' else name): row for name, row in graphics.watch.THEMES.items()}
        with mock.patch.object(graphics.watch, 'THEMES', themes):
            self.assertIn('the choices of the theme', ' '.join(graphics.facts(self.text)))

    def test_another_default(self):
        other = {**graphics.watch.INSTALLED, 'theme': next(t for t in graphics.watch.THEMES if t != graphics.watch.INSTALLED['theme'])}
        with mock.patch.object(graphics.watch, 'INSTALLED', other):
            said = ' '.join(graphics.facts(self.text))
        self.assertIn('the theme chosen at first', said)
        self.assertIn('the caption of watch-1.webp', said)

    def test_two_watches_fewer(self):
        real = graphics.watch.source
        fewer = re.sub(r'<iq:product id="[^"]*"/>', '', real('manifest.xml'), count=2)
        with mock.patch.object(graphics.watch, 'source', lambda path: fewer if path == 'manifest.xml' else real(path)):
            self.assertIn('the heading must say 66 watches', ' '.join(graphics.facts(self.text)))

    def test_another_number_of_designs(self):
        self.wrong('Five designs, two layouts', 'Four designs, two layouts', 'must say "Five designs', 2)
        self.wrong('in Premium, 16 designs and 9 themes', 'in Premium, 15 designs and 9 themes', 'must say "Five designs', 2)
        self.wrong('Eleven more designs, in', 'Twelve more designs, in', 'must say "<h2 id="more-h">Eleven more designs"')
        self.wrong('</a>, 16 in all', '</a>, 15 in all', 'more designs</a>, 16 in all"')

    def test_premium_s_themes(self):
        self.wrong('16 designs and 9 themes', '16 designs and 8 themes', 'must say "Five designs', 2)
        self.wrong('Four more themes<', 'Three more themes<', 'must say "<h3 id="themes-h">Four more themes"')
        self.wrong('four more themes</a>', 'three more themes</a>', 'must say "four more themes</a>"')
        self.wrong('<b>Leaf</b>', '<b>Leaves</b>', "the themes shown as Premium's")
        self.wrong('src="img/screen-theme-sun.png"', 'src="img/screen-theme-ice.png"', "the themes shown as Premium's")

    def test_premium_s_designs(self):
        self.wrong('<b>Twig</b>', '<b>Twigs</b>', "the designs shown as Premium's")
        self.wrong('src="img/screen-design-nib.png"', 'src="img/screen-design-hook.png"', "the designs shown as Premium's")
        figure = re.search(r'      <li><figure><img class="round" src="img/screen-design-sway.*\n', self.text).group(0)
        self.wrong(figure, '', "the designs shown as Premium's")

    def test_the_places_of_the_am_and_pm_bars(self):
        self.wrong('<b>Under the time</b>', '<b>Below the time</b>', 'the places of the am and pm bars')
        self.wrong('src="img/screen-bars-under-the-time.png"', 'src="img/screen-bars-side-by-side.png"', 'the places of the am and pm bars')
        self.wrong('<li><a href="#bars-h">', '<li><a href="#stacked-h">', 'must have the setting of the am and pm bars')
        self.assertEqual({tuple(row) for row in re.findall(r'<string id="AmPmBars(\w+)">([^<]+)<', graphics.watch.source(
            'resources/strings/strings.xml') + graphics.watch.source('premium/resources-base/strings/strings.xml'))},
                         {(name.title().replace(' ', ''), name) for name in graphics.watch.BARS})

    def test_the_links_to_the_store(self):
        lite, premium = graphics.store_address('lite'), graphics.store_address('premium')
        self.assertNotEqual(lite, premium)
        swapped = self.text.replace(lite, 'LITE').replace(premium, lite).replace('LITE', premium)
        said = [line for line in graphics.facts(swapped) if 'the links to the store are' in line]
        self.assertEqual([line.split(' the links')[0] for line in said],
                         ['in the header', 'under Editions, for lite,', 'under Editions, for premium,'])
        for name, address in (('lite', lite), ('premium', premium)):
            article = re.search(rf'<article class="edition" aria-labelledby="{name}-h">.*?</article>', self.text, re.S).group(0)
            link = re.search(rf'<a [^>]*href="{re.escape(address)}">[^<]*</a>', article).group(0)
            for instead in ('', link + link, '<span>Coming soon to Connect IQ</span>'):
                with self.subTest(name, instead=instead):
                    self.wrong(article, article.replace(link, instead), f'under Editions, for {name}, the links to the store are')
            header = re.search(rf'<div class="cta">.*?(<a [^>]*href="{re.escape(address)}">[^<]*</a>)', self.text, re.S).group(1)
            self.wrong(header, '', 'in the header the links to the store are')

    def test_a_wrong_caption(self):
        self.wrong('</b>Stacked, Ice<', '</b>Stacked, Dusk<', 'the caption of watch-2.webp must say Ice')

    def test_premium_s_themes_are_drawn_and_run_as_premium(self):
        watch = graphics.watch
        own = [name for name in watch.ALL_THEMES if name not in watch.THEMES]
        self.assertEqual(own, ['Sun', 'Leaf', 'Ember', 'Lavender'])
        self.assertEqual(list(watch.ALL_THEMES), [*watch.THEMES, *own])
        drawn = graphics.pictures()
        proved = {sample.get('theme'): sample for samples in watch.SAMPLES.values() for sample in samples}
        for place, name in enumerate(own, len(watch.THEMES)):
            self.assertIn(f'docs/img/screen-theme-{name.lower()}.png', drawn)
            files = watch.capture_files(**proved[name])
            self.assertIn(f'<property id="theme" type="number">{place}<', files['resources/properties/properties.xml'])
            self.assertIn('premium/resources-stamp/strings/stamp.xml', files)
        self.assertIn('lite/resources-stamp/strings/stamp.xml', watch.capture_files(theme='Paper'))

    def test_a_picture_that_nothing_draws(self):
        files = graphics.pictures()
        self.assertEqual(graphics.unshown(files), [])
        del files['docs/img/screen-theme-ice.png']
        self.assertEqual(graphics.unshown(files), ['docs/settings.md shows img/screen-theme-ice.png, which nothing draws'])

    def test_the_readme_s_picture_that_nothing_draws(self):
        files = graphics.pictures()
        del files['docs/img/designs-premium.png']
        self.assertEqual(graphics.unshown(files), ['README.md shows docs/img/designs-premium.png, which nothing draws'])

    def test_each_digit_has_its_drawing_and_its_explanation(self):
        rows = re.findall(r'<li><svg data-digit="(\d)"[^>]*>(.*?)</svg><b>(\d)</b><span>([^<]+)</span></li>', self.text)
        self.assertEqual([(a, b) for a, _, b, _ in rows], [(str(d), str(d)) for d in range(10)])
        dots = [drawing.count('class="dot"') for _, drawing, _, _ in rows]
        bars = [drawing.count('class="bar"') for _, drawing, _, _ in rows]
        self.assertEqual((dots, bars), ([1, 0, 2, 3, 3, 2, 3, 1, 3, 2], [0, 1, 1, 1, 1, 1, 1, 1, 0, 1]))

    @unittest.skipUnless(shutil.which('node'), 'no Node.js')
    def test_the_clock_places_the_digits_as_the_watch_does(self):
        """place() and placeWithBars() in the page, against the tools' at each time of day, in every design and both layouts:
        on a 24-hour clock, and on a 12-hour one with the am and pm bars; and the digits themselves, by digitsOf()."""
        fonts, watch = graphics.fonts, graphics.watch
        functions = [re.search(rf'\n  function {name}\(.*?\n  \}}\n', self.text, re.S).group(0)
                     for name in ('place', 'placeWithBars', 'digitsOf')]
        numbers = re.findall(r'\n  const (?:HEIGHT = 0|MARK_HEIGHT = ),?.*?;', self.text) + ['const SIZE = 416, SUBPIXELS = 4096;', 'let twelve;']
        committed = {f.name: f for f in watch.always_on.committed(watch.ROUND)}
        script = '\n'.join(numbers + functions) + f"""
            const metrics = {json.dumps({name: font.m for name, font in committed.items()})}, out = [];
            for (twelve of [false, true]) for (const m of Object.values(metrics)) for (const layout of ["Line", "Stacked"])
              for (let t = 0; t < 1440; t++) {{
                const {{ digits, half }} = digitsOf(Math.trunc(t / 60), t % 60);
                const at = (twelve ? placeWithBars : place)(layout, m, digits);
                if (digits[0] === NONE) at[0] = NONE;       // nothing is drawn there
                out.push([digits, half ?? null, at]);
              }}
            console.log(JSON.stringify(out));"""
        run = subprocess.run(['node', '-'], input=script, capture_output=True, text=True, check=True)
        expected = []
        for bars in (None, fonts.SIDE_BY_SIDE):
            for font in committed.values():
                for layout in ('Line', 'Stacked'):
                    for t in range(1440):
                        time = f'{t // 60:02}:{t % 60:02}'
                        shown, half = (watch.digits(time), None) if bars is None else watch.digits_12(time)
                        at = [list(place) for place in font.place(layout, bars, shown)]
                        expected.append([shown, half, [-1, *at[1:]] if shown[0] == fonts.NO_DIGIT else at])
        self.assertEqual(json.loads(run.stdout), expected)

    # What draw() puts on the page for each time, in Hourglass and the four others: the colours of the hours, of the
    # minutes and of the bar that does not hold, and the ground. In always-on they have half their light, on black.
    DRAWN = (({'theme': 'Orange'}, '#FFFFFF', '#FF5500', '#555555', '#000000'),
             ({'theme': 'Paper'}, '#000000', '#0055FF', '#AAAAAA', '#FFFFFF'),
             ({'theme': 'Orange', 'asleep': True}, '#bcbcbc', '#bc3c00', '#3c3c3c', '#000000'),
             ({'theme': 'Paper', 'asleep': True}, '#bcbcbc', '#3c7cbc', '#3c3c3c', '#000000'))

    def drawn(self, change=lambda script: script):
        """What the page's draw() makes, run in Node with stand-ins for the document's elements, for each of DRAWN, both
        layouts, each design and 7:05 am, 12:34 pm and 07:05 on a 24-hour clock: [the ground, [(outline, x, y, colour)]]."""
        script = re.search(r'\n  const SVG = .*?(?=\n  // The time as the watch gives it)', self.text, re.S).group(0)
        script = f"""
            const element = name => ({{ name, attributes: {{}}, children: [],
              setAttribute(k, v) {{ this.attributes[k] = v; }}, appendChild(e) {{ this.children.push(e); return e; }},
              replaceChildren() {{ this.children = []; }} }});
            const document = {{ createElementNS: (space, name) => element(name) }};
            {graphics.watch.source('docs/digits.js')}
            {change(script)}
            const moved = e => e.attributes.transform.match(/-?\\d+/g).map(Number), out = [];
            for (const settings of {json.dumps([settings for settings, *_ in self.DRAWN])}) for (const layout of ["Line", "Stacked"])
              for (const design of Object.keys(BARDOT.designs))
                for (const time of [{{ digits: [NONE, 7, 0, 5], half: 0 }}, {{ digits: [1, 2, 3, 4], half: 1 }}, {{ digits: [0, 7, 0, 5] }}]) {{
                  const svg = element("svg"), parts = [];
                  draw(svg, time, {{ ...settings, layout, design }});
                  const [ground, ...rest] = svg.children;
                  for (const e of rest) {{
                    const [x, y] = moved(e);
                    if (e.name === "g") for (const p of e.children) parts.push([p.attributes.d, x + moved(p)[0], y + moved(p)[1], e.attributes.fill]);
                    else parts.push([e.attributes.d, x, y, e.attributes.fill]);
                  }}
                  out.push([ground.attributes.fill, parts]);
                }}
            console.log(JSON.stringify(out));"""
        run = subprocess.run(['node', '-'], input=script, capture_output=True, text=True, check=True)
        return json.loads(run.stdout)

    def expected(self):
        """The same by the tools: the fonts' places, a pixel lower as the simulator draws them, and the outlines of
        docs/digits.js; the hour's bar lit, am first."""
        fonts, watch = graphics.fonts, graphics.watch
        faces = json.loads(re.search(r'"designs": (\{.*\})\};', watch.source('docs/digits.js'), re.S).group(1))
        committed = {font.name: font for font in watch.always_on.committed(watch.ROUND)}
        out = []
        for _, hours, minutes, unlit, ground in self.DRAWN:
            for layout in ('Line', 'Stacked'):
                for design, face in faces.items():
                    for digits, bars in (([fonts.NO_DIGIT, 7, 0, 5], (hours, unlit)), ([1, 2, 3, 4], (unlit, hours)), ([0, 7, 0, 5], ())):
                        at = committed[design].place(layout, fonts.SIDE_BY_SIDE if bars else None, digits)
                        parts = [[face['shapes'][shape], at[i][0] + x, at[i][1] + 1 + y, hours if i < 2 else minutes]
                                 for i, digit in enumerate(digits) if digit >= 0 for shape, x, y, *_ in face['digits'][digit]]
                        out.append([ground, parts + [[face['mark'], x, y + 1, colour] for (x, y), colour in zip(at[4:], bars)]])
        return out

    @unittest.skipUnless(shutil.which('node'), 'no Node.js')
    def test_the_clock_draws_what_the_watch_does(self):
        """draw() in the page: where each digit and each small bar is, and its colour."""
        self.assertEqual(self.drawn(), self.expected())

    @unittest.skipUnless(shutil.which('node'), 'no Node.js')
    def test_a_clock_that_draws_otherwise_is_found(self):
        """The bar that does not hold lit, always-on's grey that of awake or of white, and the digits of a 12-hour clock
        placed as those of a 24-hour one, and the other way round."""
        expected = self.expected()
        for old, new in (('i - 4 === half ? hours : unlit', 'i - 4 === half ? unlit : hours'),
                         ('unlit = dimmed(BARDOT.unlit[0]);', ''),
                         ('unlit = dimmed(BARDOT.unlit[0]);', 'unlit = dimmed(BARDOT.unlit[1]);'),
                         ('(twelve ? placeWithBars : place)', '(twelve ? place : placeWithBars)')):
            with self.subTest(change=new or f'without {old}'):
                self.assertEqual(self.text.count(old), 1)
                self.assertNotEqual(self.drawn(lambda script: script.replace(old, new)), expected)

    def test_the_header_s_clock_has_room_for_every_time(self):
        """Its box, which is cut close to the digits as installed, with the am and pm bars after them too."""
        x, y, wide, high = (int(n) for n in re.search(r'<svg id="now" viewBox="(\d+) (\d+) (\d+) (\d+)"', self.text).groups())
        font = {f.name: f for f in graphics.watch.always_on.committed(graphics.watch.ROUND)}[graphics.watch.INSTALLED['design']]
        for bars in (None, graphics.fonts.SIDE_BY_SIDE):
            for shown in font.times(bars):
                for part, (left, top) in graphics.watch.always_on.drawn(shown, font.place('Line', bars, shown)):
                    across, down = font.boxes[part]
                    self.assertTrue(x <= left and left + across <= x + wide and y <= top and top + down + 1 <= y + high, shown)


if __name__ == '__main__':
    unittest.main()

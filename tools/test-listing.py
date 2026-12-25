#!/usr/bin/env python3
"""Test what tools/check-description.py and tools/make-graphics.py --check refuse, one mistake at a time. Both
pass on the repository, so nothing there shows that they would fail.

The pictures it spoils are copies, in a directory for each test under gen/test-listing/, which is build
output. The page's own placing of the digits is run in Node.js, where there is one. Needs Pillow; no SDK.
"""
import contextlib
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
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
NAMES = store.offered(store.read('resources/strings/strings.xml'), store.read('resources/settings/settings.xml'))


class Description(unittest.TestCase):

    def setUp(self):
        self.text = store.read(store.DESCRIPTION)
        self.manifest = store.read('manifest.xml')

    def refused(self, text, reason, manifest=None):
        self.assertIn(reason, ' '.join(store.problems(text, NAMES, manifest or self.manifest)))

    def test_as_it_is(self):
        self.assertEqual(store.problems(self.text, NAMES, self.manifest), [])

    def test_empty(self):
        self.refused(' \n', 'empty')

    def test_too_long(self):
        self.refused(self.text + 'a' * store.LIMIT, 'over 4000')

    def test_a_symbol_the_store_refuses(self):
        self.refused(self.text + '♥', '♥')

    def test_each_name_left_out(self):
        """Ice among them, which "licence" ends with but for a letter."""
        self.assertEqual(len(NAMES), 15)     # three settings; five designs, two layouts and five themes
        self.assertNotIn('Bristle', NAMES)
        for name in NAMES:
            if name != store.UNNAMED:
                with self.subTest(name):
                    self.refused(re.sub(rf'\b{name}\b', '', self.text, flags=re.I), f'does not name {name}')

    def test_a_permission_that_the_text_denies(self):
        asked = self.manifest.replace('<iq:permissions/>', '<iq:uses-permission id="Sensor"/>')
        self.assertNotEqual(asked, self.manifest)
        self.refused(self.text, 'manifest.xml asks for some', asked)


class Pictures(unittest.TestCase):
    """On copies of two of the pictures, one without a watch and one with."""

    CAPTURE, SHOT = f'{graphics.STORE}/BarDotTimeCapture.png', f'{graphics.STORE}/BarDotTime1.png'

    def setUp(self):
        self.root = os.path.join(ROOT, 'gen', 'test-listing', self._testMethodName)
        few = {path: graphics.pictures()[path] for path in (self.CAPTURE, self.SHOT)}
        for home in (graphics.STORE, 'tools'):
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

    def test_too_heavy(self):
        path = f'{graphics.STORE}/BarDotTimeCover.png'
        with open(os.path.join(self.root, path), 'wb') as f:
            f.write(bytes(graphics.COVER_BYTES + 1))
        self.assertIn('over 300000', graphics.limits(path))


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

    def test_another_filter(self):
        self.change('resources-always-on/drawables/drawables.xml', 'dithering="none"', 'dithering="floyd_steinberg"')
        self.assertEqual(self.watch.unproved(), ['resources-always-on/drawables/drawables.xml'])

    def test_premium_s_own_code(self):
        """What its samples run besides Lite's: its fonts, its mesh and its colours by column, each on its own."""
        for path, old, new, said in (
                ('premium/source/Largest.mc', 'return Designs.COUNT * (', 'return 1 + Designs.COUNT * (', 'premium/source/Largest.mc'),
                ('premium/source/LargestMesh.mc', 'return period == PERIOD ? Rez.Drawables.Mesh3 : Rez.Drawables.Mesh2;',
                 'return Rez.Drawables.Mesh3;', 'premium/source/LargestMesh.mc'),
                ('premium/source/StackedOptions.mc', '[a, b, a, b]', '[b, a, b, a]',
                 'settings in premium/source/StackedOptions.mc')):
            with self.subTest(path):
                self.change(path, old, new)
                self.assertEqual(self.watch.unproved(), [said])
                del self.files[path]

    def test_what_only_the_menu_reads(self):
        """The names of the settings' values, beside the function that draws by them."""
        self.change('premium/source/StackedOptions.mc', 'Rez.Strings.StackedSizeLargest', 'Rez.Strings.Largest')
        self.assertEqual(self.watch.unproved(), [])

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

    def test_a_wrong_caption(self):
        self.wrong('</b>Stacked, Ice<', '</b>Stacked, Dusk<', 'the caption of watch-2.webp must say Ice')

    def test_premium_s_themes_are_drawn_and_run_as_premium(self):
        watch = graphics.watch
        own = [name for name in watch.ALL_THEMES if name not in watch.THEMES]
        self.assertEqual(own, ['Sun', 'Leaf', 'Ember'])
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

    def test_each_digit_has_its_drawing_and_its_explanation(self):
        rows = re.findall(r'<li><svg data-digit="(\d)"[^>]*>(.*?)</svg><b>(\d)</b><span>([^<]+)</span></li>', self.text)
        self.assertEqual([(a, b) for a, _, b, _ in rows], [(str(d), str(d)) for d in range(10)])
        dots = [drawing.count('class="dot"') for _, drawing, _, _ in rows]
        bars = [drawing.count('class="bar"') for _, drawing, _, _ in rows]
        self.assertEqual((dots, bars), ([1, 0, 2, 3, 3, 2, 3, 1, 3, 2], [0, 1, 1, 1, 1, 1, 1, 1, 0, 1]))

    @unittest.skipUnless(shutil.which('node'), 'no Node.js')
    def test_the_clock_places_the_digits_as_the_watch_does(self):
        """place() in the page, against the tools' at each time of day, in every design and both layouts."""
        fonts = graphics.fonts
        place = re.search(r'\n  function place\(.*?\n  \}\n', self.text, re.S).group(0)
        numbers = re.findall(r'\n  const HEIGHT = 0,.*?;', self.text) + ['const SIZE = 416, SUBPIXELS = 4096;']
        metrics = {f.name: f.m for f in graphics.watch.always_on.committed(graphics.watch.ROUND)}
        script = '\n'.join(numbers) + place + f"""
            const metrics = {json.dumps(metrics)}, out = [];
            for (const m of Object.values(metrics)) for (const layout of ["Line", "Stacked"])
              for (let t = 0; t < 1440; t++) {{
                const h = Math.trunc(t / 60), n = t % 60;
                out.push(place(layout, m, [Math.trunc(h / 10), h % 10, Math.trunc(n / 10), n % 10]));
              }}
            console.log(JSON.stringify(out));"""
        run = subprocess.run(['node', '-'], input=script, capture_output=True, text=True, check=True)
        expected = [[list(at) for at in fonts.place(layout, graphics.watch.ROUND, m, graphics.watch.digits(f'{t // 60:02}:{t % 60:02}'))]
                    for m in metrics.values() for layout in ('Line', 'Stacked') for t in range(1440)]
        self.assertEqual(json.loads(run.stdout), expected)


if __name__ == '__main__':
    unittest.main()

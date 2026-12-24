#!/usr/bin/env python3
"""Test what tools/check-store.py and tools/make-graphics.py --check refuse, one mistake at a time. Both
pass on the repository, so nothing there shows that they would fail.

The pictures it spoils are copies, in a directory for each test under gen/test-store/, which is build
output. Needs Pillow; no SDK.
"""
import contextlib
import importlib.util
import io
import os
import shutil
import unittest
from unittest import mock

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS)


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, os.path.join(TOOLS, file))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


store, graphics = load('check_store', 'check-store.py'), load('make_graphics', 'make-graphics.py')
STRINGS = store.read('resources/strings/strings.xml')


class Description(unittest.TestCase):

    def setUp(self):
        self.text = store.read(store.DESCRIPTION)
        self.manifest = store.read('manifest.xml')

    def refused(self, text, reason, manifest=None):
        self.assertIn(reason, ' '.join(store.problems(text, STRINGS, manifest or self.manifest)))

    def test_as_it_is(self):
        self.assertEqual(store.problems(self.text, STRINGS, self.manifest), [])

    def test_empty(self):
        self.refused(' \n', 'empty')

    def test_too_long(self):
        self.refused(self.text + 'a' * store.LIMIT, 'over 4000')

    def test_a_symbol_the_store_refuses(self):
        self.refused(self.text + '♥', '♥')

    def test_a_theme_left_out(self):
        self.refused(self.text.replace('Meadow', ''), 'does not name Meadow')

    def test_a_permission_that_the_text_denies(self):
        asked = self.manifest.replace('<iq:permissions/>', '<iq:uses-permission id="Sensor"/>')
        self.assertNotEqual(asked, self.manifest)
        self.refused(self.text, 'manifest.xml asks for some', asked)


class Pictures(unittest.TestCase):
    """On copies of two of the pictures, one without a watch and one with."""

    CAPTURE, SHOT = f'{graphics.STORE}/BarDotTimeCapture.png', f'{graphics.STORE}/BarDotTime1.png'

    def setUp(self):
        self.root = os.path.join(ROOT, 'gen', 'test-store', self._testMethodName)
        few = {path: graphics.pictures()[path] for path in (self.CAPTURE, self.SHOT)}
        os.makedirs(os.path.join(self.root, graphics.STORE), exist_ok=True)
        self.copy(self.CAPTURE)
        for name, value in (('ROOT', self.root), ('pictures', lambda: few),
                            ('digits_js', lambda: graphics.watch.source(graphics.DIGITS_JS))):
            patch = mock.patch.object(graphics, name, value)
            patch.start()
            self.addCleanup(patch.stop)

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
        """A picture changed by hand, with the digest it had."""
        with graphics.Image.open(os.path.join(ROOT, path)) as held:
            mark, image = held.getexif()[graphics.DESCRIPTION], change(held.copy())
        with open(os.path.join(self.root, path), 'wb') as f:
            f.write(graphics.encoded(path, image, mark))

    def test_as_they_are(self):
        self.copy(self.SHOT)
        passed, said = self.result()
        self.assertTrue(passed, said)

    def test_a_changed_theme(self):
        self.copy(self.SHOT)
        with mock.patch.dict(graphics.watch.THEMES, Orange=(0xFFFFFF, 0xFF0000, 0)):
            _, said = self.result()
        self.assertEqual(said.count('not of the face as it is now'), 2)

    def test_a_pixel_painted_over(self):
        def paint(image):
            image.putpixel((200, 200), (1, 2, 3))
            return image
        self.copy(self.SHOT)
        self.save(self.CAPTURE, paint)
        self.refused('its pixels are not')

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


if __name__ == '__main__':
    unittest.main()

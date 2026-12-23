#!/usr/bin/env python3
"""Test what the checks of the generated graphics refuse: tools/make-fonts.py --check and
tools/launcher_icon.py check (#18).

make check runs both on the repository, where they pass, so nothing there shows that they would
fail. This runs them on made-up trees: fonts left over from a screen that is no longer drawn,
which a build could still pick by their directory's name, and icons whose colours are right but
whose pixels are transparent.

    tools/test-graphics.py        (make test-graphics, part of make check)

Needs Pillow, as the two tools do; no SDK.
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
        self.assertIn('resources-rectangle-320x360/fonts: 22 obsolete files removed', out)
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
        self.tool.render(40).save(self.icon, transparency=self.tool.INK)
        self.refused()

    def test_other_pixels_are_refused(self):
        Image.new('RGB', (40, 40)).save(self.icon)
        self.refused()

    def test_a_file_that_is_no_picture_is_refused(self):
        with open(self.icon, 'w', encoding='utf-8') as f:
            f.write('version https://git-lfs.github.com/spec/v1\n')
        self.refused()


if __name__ == '__main__':
    unittest.main()

#!/usr/bin/env python3
"""Test the pictures of the designs (#39): how tools/design-pictures.py draws them, and what its --check refuses.

make check runs the check on the repository, where it passes, so nothing there shows that it would fail: this
makes one mistake at a time in a made-up tree.

    tools/test-design-pictures.py        (make test-design-pictures, part of make check)

Needs Pillow, as the tool does; no SDK.
"""
import contextlib
import importlib.util
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

from PIL import Image

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS)
# The designs whose dots touch the stem, so that their 9 is one piece; the others' is three.
TOUCHING = ('notation', 'hook', 'tempo', 'twig')
# And where two pieces of a 9 that has three meet all the same, being so small: a corner of Pennant's lower dot
# and the stem.
MET = {('resources-design-pictures-small', 'pennant'): 2}
MIP = ('resources-round-260x260', 'resources-round-280x280')

spec = importlib.util.spec_from_file_location('design_pictures', os.path.join(TOOLS, 'design-pictures.py'))
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)
with open(os.path.join(ROOT, 'design', 'geometry.json'), encoding='utf-8') as handle:
    DESIGNS = json.load(handle)['designs']
DRAWN = tool.drawn(DESIGNS)


class Drawing(unittest.TestCase):
    def pictures(self):
        for home, files in DRAWN.items():
            for name, image in files.items():
                if name.endswith('.png'):
                    yield os.path.dirname(home), f'{home}/{name}', image

    def test_every_screen_has_every_design_at_one_size(self):
        self.assertEqual(len(DRAWN), len(tool.fonts.SCREENS) + 1)
        for home, files in DRAWN.items():
            pictures = [image for name, image in files.items() if name.endswith('.png')]
            self.assertEqual(len(pictures), 16, home)
            self.assertEqual(len({image.size for image in pictures}), 1, home)

    def test_the_9_is_in_the_middle_and_whole(self):
        for _, name, image in self.pictures():
            left, top, right, bottom = image.getbbox()
            self.assertLessEqual(abs(left - (image.width - right)), 1, name)
            self.assertLessEqual(abs(top - (image.height - bottom)), 1, name)
            self.assertGreaterEqual(min(left, top), 1, name)

    def test_it_is_white_on_black(self):
        for _, name, image in self.pictures():
            self.assertEqual(image.mode, 'RGB', name)       # monkeyc brightens the greys of a grey one
            self.assertTrue(all(r == g == b for _, (r, g, b) in image.getcolors()), name)
            image = image.convert('L')
            greys = {grey: count for count, grey in image.getcolors()}
            self.assertEqual(image.getpixel((0, 0)), 0x00, name)
            shown = sum(n for grey, n in greys.items() if grey)
            self.assertGreater(greys.get(0xFF, 0), 0.3 * shown, name)

    def test_the_parts_are_apart(self):
        """The pieces that at least half-white pixels make, their corners counted as joined."""
        for home, name, image in self.pictures():
            slug = os.path.basename(name)[len('nine_'):-len('.png')]
            left = {(x, y) for x in range(image.width) for y in range(image.height) if image.getpixel((x, y))[0] >= 0x80}
            sizes = []
            while left:
                reached, more = 0, [left.pop()]
                while more:
                    x, y = more.pop()
                    reached += 1
                    near = {(x + i, y + j) for i in (-1, 0, 1) for j in (-1, 0, 1)} & left
                    left -= near
                    more += near
                sizes.append(reached)
            pieces = sum(size > 3 for size in sizes)        # a brush's stray pixel is none
            self.assertEqual(pieces, MET.get((home, slug), 1 if slug in TOUCHING else 3), name)

    def test_the_palette_has_every_grey(self):
        """So that monkeyc changes no pixel."""
        for home, files in DRAWN.items():
            for bitmap in ET.fromstring(files['drawables.xml']).iter('bitmap'):
                colours = [colour.text for colour in bitmap.iter('color')]
                self.assertEqual(len(colours), 4 if os.path.dirname(home) in MIP else 16, home)
                greys = {'{:02X}{:02X}{:02X}'.format(*colour) for _, colour in files[bitmap.get('filename')].getcolors()}
                self.assertEqual(greys - set(colours), set(), f"{home}/{bitmap.get('filename')}")

    def test_no_two_designs_look_the_same(self):
        for home, files in DRAWN.items():
            self.assertEqual(len({image.tobytes() for name, image in files.items() if name.endswith('.png')}), 16, home)

    def test_a_mip_screen_s_have_its_colours_alone(self):
        for home, name, image in self.pictures():
            if home in MIP:
                off = [c for _, c in image.getcolors() if any(v % 0x55 for v in c)]
                self.assertEqual(off, [], name)

    def test_the_mip_screens_are_the_jungle_s(self):
        self.assertEqual(tool.mip_screens(), {home.removeprefix('resources-') for home in MIP})

    def test_a_digit_too_large_for_its_picture_is_refused(self):
        with self.assertRaises(SystemExit):
            tool.picture('bristle', DESIGNS['bristle'], (30, 50, 48), 16)


class Check(unittest.TestCase):
    """The check, on a tree with the drawn pictures, one mistake at a time."""

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.addCleanup(setattr, tool, 'ROOT', tool.ROOT)
        # Drawn once, for all the tests.
        self.addCleanup(setattr, tool, 'drawn', tool.drawn)
        tool.drawn = lambda designs: DRAWN
        tool.ROOT = self.tree = directory.name
        for name in ('monkey.jungle', 'manifest.xml'):
            shutil.copy(os.path.join(ROOT, name), self.tree)
        self.run_tool()

    def run_tool(self, *arguments):
        out, before = io.StringIO(), sys.argv
        sys.argv = ['design-pictures.py', *arguments]
        try:
            with contextlib.redirect_stdout(out):
                tool.main()
            return 0, out.getvalue()
        except SystemExit as stopped:
            return stopped.code, out.getvalue()
        finally:
            sys.argv = before

    def path(self, *parts):
        return os.path.join(self.tree, *parts)

    def refused(self, said, *arguments):
        code, out = self.run_tool('--check', *arguments)
        self.assertNotIn(code, (0, None))
        self.assertIn(said, '\n'.join(line for line in out.splitlines() if 'FAIL' in line))

    def test_what_is_drawn_passes(self):
        self.assertEqual(self.run_tool('--check')[0], 0)

    def test_a_changed_or_a_missing_picture(self):
        path = self.path('resources-round-416x416', 'drawables', 'nine_hook.png')
        with Image.open(path) as image:
            changed = image.copy()
        changed.putpixel((0, 0), (0xFF, 0xFF, 0xFF))
        changed.save(path)
        self.refused('resources-round-416x416/drawables/nine_hook.png')
        os.remove(path)
        self.refused('resources-round-416x416/drawables/nine_hook.png')

    def test_a_changed_declaration(self):
        path = self.path('resources-round-280x280', 'drawables', 'drawables.xml')
        with open(path, encoding='utf-8') as f:
            text = f.read()
        with open(path, 'w', encoding='utf-8') as f:
            f.write(text.replace('nine_hook', 'nine_nib', 1))
        self.refused('resources-round-280x280/drawables/drawables.xml')

    def test_pictures_of_a_dropped_screen(self):
        home = self.path('resources-round-240x240', 'drawables')
        shutil.copytree(self.path('resources-round-260x260', 'drawables'), home)
        self.refused('resources-round-240x240/drawables/nine_abacus.png')
        self.run_tool()
        self.assertEqual(os.listdir(home), [])

    def test_a_picture_declared_again_anywhere(self):
        for home in ('resources/drawables', 'resources-icon-60', 'resources-round-416x416/fonts', 'lite/resources-base',
                     'premium/resources-base/drawables', 'premium/resources-round-416x416', 'dev/resources-base'):
            for text in ('<drawables><bitmap id="NineAbacus" filename="nine_twig.png"/></drawables>',
                         "<resources><drawables><bitmap id=' NineAbacus ' filename='../a.png'/></drawables></resources>",
                         '<resources><drawable-list id="NineAbacus"/></resources>'):
                with self.subTest(home=home, text=text):
                    os.makedirs(self.path(home), exist_ok=True)
                    path = self.path(home, 'more.xml')
                    with open(path, 'w', encoding='utf-8') as f:
                        f.write(text)
                    self.refused(f'{home}/more.xml declares NineAbacus')
                    self.assertNotIn(self.run_tool()[0], (0, None))     # nor does drawing again pass over it
                    os.remove(path)
        self.assertEqual(self.run_tool('--check')[0], 0)

    def test_another_file_s_bitmaps_pass(self):
        os.makedirs(self.path('dev/resources-base'))
        with open(self.path('dev/resources-base', 'more.xml'), 'w', encoding='utf-8') as f:
            f.write('<drawables><!-- <bitmap id="NineAbacus"/> --><bitmap id="Nine" filename="a.png"/></drawables>')
        self.assertEqual(self.run_tool('--check')[0], 0)

    def devices(self, width, height, products=('epix2pro47mm',)):
        for product in products:
            os.makedirs(self.path('devices', product))
            with open(self.path('devices', product, 'simulator.json'), 'w', encoding='utf-8') as f:
                json.dump({'layouts': [{'menu2': {'items': {'icons': {'leftLocation': {'width': width, 'height': height}}}}}]}, f)
            with open(self.path('devices', product, 'compiler.json'), 'w', encoding='utf-8') as f:
                json.dump({'deviceFamily': 'round-416x416'}, f)
        return self.path('devices')

    def test_a_menu_whose_box_is_smaller(self):
        for size in ((59, 80), (60, 79)):
            with self.subTest(size=size):
                self.setUp()
                self.refused('epix2pro47mm: a picture of', '--devices', self.devices(*size))
        self.setUp()
        self.assertEqual(self.run_tool('--check', '--devices', self.devices(60, 80))[0], 0)

    def test_the_low_box_has_its_own_pictures(self):
        devices = self.devices(60, 30, ('instinct3amoled50mm',))
        self.assertEqual(self.run_tool('--check', '--devices', devices)[0], 0)
        path = self.path('monkey.jungle')
        with open(path, encoding='utf-8') as f:
            lines = f.readlines()
        with open(path, 'w', encoding='utf-8') as f:
            f.writelines(line for line in lines if not (line.startswith('instinct3amoled50mm') and 'pictures' in line))
        self.refused('instinct3amoled50mm: a picture of', '--devices', devices)


if __name__ == '__main__':
    unittest.main()

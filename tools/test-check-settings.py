#!/usr/bin/env python3
"""Test tools/check-settings.py: one made-up mistake at a time, each of which it must refuse (#8).

Each test copies the files the check reads, makes one change in the copy, as someone who forgot
one of a setting's places would, and expects the check to fail and to name what is wrong. The
tree itself must pass.

    tools/test-check-settings.py    (make test-check-settings, part of make check)

Pure Python, no SDK.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, 'tools', 'check-settings.py')
OPTIONS = 'source/utils/Options.mc'
THEMES = 'source/utils/Themes.mc'
DESIGNS = 'source/utils/Designs.mc'
MENU = 'source/SettingsMenu.mc'
PROPERTIES = 'resources/properties/properties.xml'
PHONE = 'resources/settings/settings.xml'
STRINGS = 'resources/strings/strings.xml'
FILES = (OPTIONS, THEMES, DESIGNS, MENU, PROPERTIES, PHONE, STRINGS, 'source/utils/Layout.mc')


class CheckSettings(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.tree = directory.name
        for path in FILES:
            os.makedirs(os.path.dirname(os.path.join(self.tree, path)), exist_ok=True)
            shutil.copy(os.path.join(ROOT, path), os.path.join(self.tree, path))

    def change(self, path, pattern, replacement):
        full = os.path.join(self.tree, path)
        with open(full, encoding='utf-8') as handle:
            text = handle.read()
        changed, count = re.subn(pattern, replacement, text, count=1, flags=re.S)
        self.assertEqual(count, 1, f'{pattern} is in {path}')
        self.assertNotEqual(changed, text)
        with open(full, 'w', encoding='utf-8') as handle:
            handle.write(changed)

    def run_check(self):
        return subprocess.run([sys.executable, SCRIPT, self.tree], capture_output=True, text=True, check=False)

    def refused(self, *said):
        result = self.run_check()
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        failures = '\n'.join(line for line in result.stdout.splitlines() if 'FAIL' in line)
        for text in said:
            self.assertIn(text, failures)

    def test_the_tree_passes(self):
        result = self.run_check()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_a_default_changed_in_the_code_alone(self):
        self.change(OPTIONS, r'Designs\.GEOMETRIC, Layout', 'Designs.NOTATION, Layout')
        self.refused("Options.DEFAULTS' default")

    def test_a_default_changed_in_the_properties_alone(self):
        self.change(PROPERTIES, r'(id="colouring" type="number">)0', r'\g<1>1')
        self.refused("Options.DEFAULTS' default")

    def test_a_property_of_another_type(self):
        self.change(PROPERTIES, r'id="layout" type="number"', 'id="layout" type="string"')
        self.refused("Options.DEFAULTS' default")

    def test_a_setting_left_out_of_the_properties(self):
        self.change(PROPERTIES, r'    <property id="theme".*?</property>\n', '')
        self.refused("Options.DEFAULTS' default")

    def test_the_marker_dropped(self):
        self.change(PROPERTIES, r'    <property id="settingsSchema".*?</property>\n', '')
        self.refused('settingsSchema')

    def test_a_setting_left_out_of_the_phone(self):
        self.change(PHONE, r'    <setting propertyKey="@Properties\.theme".*?</setting>\n', '')
        self.refused("Options.KEYS' order")

    def test_the_settings_in_another_order(self):
        self.change(OPTIONS, r'\[DESIGN, LAYOUT,(.*?)\[Designs\.GEOMETRIC, Layout\.LINE,',
                    r'[LAYOUT, DESIGN,\1[Layout.LINE, Designs.GEOMETRIC,')
        self.refused("Options.KEYS' order", "Options.DEFAULTS' default")

    def test_a_value_left_out_of_the_phone(self):
        self.change(PHONE, r'\s*<listEntry value="4">@Strings\.ThemePaper</listEntry>', '')
        self.refused("theme: the phone's name and values")

    def test_two_values_swapped_on_the_phone(self):
        self.change(PHONE, r'(value="1">@Strings\.)ThemeIce(.*?value="2">@Strings\.)ThemeMeadow', r'\1ThemeMeadow\2ThemeIce')
        self.refused("theme: the phone's name and values")

    def test_a_value_misnumbered_on_the_phone(self):
        self.change(PHONE, r'value="1">@Strings\.LayoutStacked', 'value="2">@Strings.LayoutStacked')
        self.refused("layout: the phone's values must count from 0")

    def test_a_setting_misnamed_on_the_phone(self):
        self.change(PHONE, r'title="@Strings\.SettingLayout"', 'title="@Strings.SettingTheme"')
        self.refused("layout: the phone's name and values")

    def test_labels_in_another_order_than_the_code_s(self):
        self.change(OPTIONS, r'Rez\.Strings\.LayoutLine, Rez\.Strings\.LayoutStacked', 'Rez.Strings.LayoutStacked, Rez.Strings.LayoutLine')
        self.refused('layout: the labels')

    def test_a_design_without_its_label(self):
        self.change(DESIGNS, r'WAISTED_SLANTED\n', 'WAISTED_SLANTED,\n        ROUNDISH\n')
        self.refused('design: the labels', 'design: Designs.NAMES')

    def test_a_missing_string(self):
        self.change(STRINGS, r'    <string id="ThemeDusk">.*?</string>\n', '')
        self.refused('must be a string')

    def test_a_setting_of_one_edition(self):
        path = os.path.join(self.tree, 'premium/resources-base/properties')
        os.makedirs(path)
        with open(os.path.join(path, 'properties.xml'), 'w', encoding='utf-8') as handle:
            handle.write('<properties><property id="lean" type="number">0</property></properties>')
        self.refused('no other file may declare any')

    def test_a_row_after_about(self):
        self.change(MENU, r'(as String, About\.ID, null\)\);\n)', r'\1        addItem(new WatchUi.MenuItem("More", null, "more", null));\n')
        self.refused('then About')

    def test_a_theme_without_colours(self):
        self.change(THEMES, r',\n        \[0x000000, 0x0055FF, 0xFFFFFF\]', '')
        self.refused('Themes.COLOURS')

    def test_a_colour_a_mip_screen_lacks(self):
        self.change(THEMES, r'0xFF5500', '0xFE6A48')
        self.refused('Orange: every channel')

    def test_a_colour_too_close_to_the_background(self):
        self.change(THEMES, r'0xFF0000', '0x550000')
        self.refused('Dusk: the digits must stand out')

    def test_two_colours_too_much_alike(self):
        self.change(THEMES, r'0x00AA00', '0x00FF00')
        self.refused('Meadow: the two digit colours')


if __name__ == '__main__':
    unittest.main()

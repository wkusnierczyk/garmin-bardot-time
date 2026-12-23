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
        self.change(OPTIONS, r'Designs\.WAISTED_SLANTED, Layout', 'Designs.NOTATION, Layout')
        self.refused("Options.DEFAULTS' default")

    def test_a_default_changed_in_the_properties_alone(self):
        self.change(PROPERTIES, r'(id="stackedColours" type="number">)0', r'\g<1>1')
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
        self.change(OPTIONS, r'\[DESIGN, LAYOUT,(.*?)\[Designs\.WAISTED_SLANTED, Layout\.LINE,',
                    r'[LAYOUT, DESIGN,\1[Layout.LINE, Designs.WAISTED_SLANTED,')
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

    def test_an_enum_that_does_not_start_at_zero(self):
        self.change('source/utils/Layout.mc', r'\bLINE,', 'LINE = 1,')
        self.refused('layout: the values')

    def test_an_enum_with_a_value_twice(self):
        self.change(THEMES, r'\bBY_COLUMN\b(?=[^\n]*\n    \})', 'BY_COLUMN = 0')
        self.refused('stackedColours: the values')

    def test_an_enum_with_a_gap(self):
        self.change(THEMES, r'\bDUSK,', 'DUSK = 7,')
        self.refused('theme: the values')

    def test_an_enum_that_spells_out_its_places_passes(self):
        self.change('source/utils/Layout.mc', r'\bLINE,', 'LINE = 0,')
        self.assertEqual(self.run_check().returncode, 0)

    def test_a_setting_that_is_no_list(self):
        self.change(PHONE, r'<settingConfig type="list">', '<settingConfig type="boolean">')
        self.refused('design: the phone must have one editable list')

    def test_a_setting_that_cannot_be_changed(self):
        self.change(PHONE, r'<settingConfig type="list">', '<settingConfig type="list" readonly="true">')
        self.refused('design: the phone must have one editable list')

    def test_a_setting_with_two_lists(self):
        self.change(PHONE, r'(\n        </settingConfig>)', r'\1\n        <settingConfig type="list"/>')
        self.refused('design: the phone must have one editable list')

    def test_a_setting_with_no_list(self):
        self.change(PHONE, r'<settingConfig type="list">.*?</settingConfig>', '')
        self.refused('design: the phone must have one editable list')

    def test_values_that_are_not_directly_in_the_list(self):
        self.change(PHONE, r'(<settingConfig type="list">)(.*?)(</settingConfig>)', r'\1<defaults>\2</defaults>\3')
        self.refused('design: the phone must have one editable list')

    def test_a_setting_inside_a_group(self):
        self.change(PHONE, r'(    <setting propertyKey="@Properties\.theme".*?</setting>)',
                    r'<group id="g" title="@Strings.SettingTheme">\1</group>')
        self.refused("Options.KEYS' order")

    def test_a_setting_of_another_property(self):
        self.change(PHONE, r'@Properties\.layout', '@Properties.design')
        self.refused("Options.KEYS' order")

    def test_a_property_not_referred_to_as_one(self):
        self.change(PHONE, r'propertyKey="@Properties\.layout"', 'propertyKey="layout"')
        self.refused("Options.KEYS' order")

    def test_a_setting_without_a_property(self):
        self.change(PHONE, r' propertyKey="@Properties\.layout"', '')
        self.refused("Options.KEYS' order")

    def test_a_setting_twice_on_the_phone(self):
        self.change(PHONE, r'(    <setting propertyKey="@Properties\.layout".*?</setting>\n)', r'\1\1')
        self.refused("Options.KEYS' order")

    def test_a_property_twice(self):
        self.change(PROPERTIES, r'(    <property id="layout".*?</property>\n)', r'\1\1')
        self.refused("Options.DEFAULTS' default")

    def test_two_settings_on_one_property(self):
        self.change(OPTIONS, r'LAYOUT = "layout"', 'LAYOUT = "design"')
        self.refused("Options.DEFAULTS' default", "Options.KEYS' order")

    def test_a_title_not_referred_to_as_a_string(self):
        self.change(PHONE, r'@Strings\.SettingLayout', 'SettingLayout')
        self.refused("layout: the phone's name and values")

    def test_a_value_not_referred_to_as_a_string(self):
        self.change(PHONE, r'@Strings\.ThemeIce', 'ThemeIce')
        self.refused("theme: the phone's name and values")

    def test_an_empty_string(self):
        self.change(STRINGS, r'(<string id="ThemeDusk">)[^<]*', r'\1')
        self.refused('must be a string')

    def premium_strings(self, text):
        path = os.path.join(self.tree, 'premium/resources-base/strings')
        os.makedirs(path)
        with open(os.path.join(path, 'strings.xml'), 'w', encoding='utf-8') as handle:
            handle.write(f'<resources>{text}</resources>')

    def test_a_name_of_one_edition(self):
        self.premium_strings('<string id="ThemeIce">Frost</string>')
        self.refused('no other file may declare any')

    def test_a_name_of_one_edition_in_single_quotes(self):
        self.premium_strings("<string id='ThemeIce'>Frost</string>")
        self.refused('no other file may declare any')

    def test_a_name_of_one_edition_with_spaces_around_the_sign(self):
        self.premium_strings('<string id = "ThemeIce" >Frost</string>')
        self.refused('no other file may declare any')

    def test_an_edition_s_own_strings_pass(self):
        self.premium_strings('<!-- <string id="ThemeIce">Frost</string> --><string id=\'AppName\'>BarDot Time Premium</string>')
        self.assertEqual(self.run_check().returncode, 0)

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

    def test_a_dark_colour_kept_in_always_on(self):
        self.change(THEMES, r'\n *case 0x000000: return 0xFFFFFF;', '')
        self.refused('Paper in always-on: the digits must stand out')

    def test_two_colours_too_much_alike_in_always_on(self):
        self.change(THEMES, r'return 0x55AAFF', 'return 0xAAFFFF')
        self.refused('Paper in always-on: the two digit colours')

    def test_a_colour_changed_in_always_on_without_need(self):
        self.change(THEMES, r'case 0x0055FF: return', 'case 0x00AAFF: return')
        self.refused('Ice: on black already')


if __name__ == '__main__':
    unittest.main()

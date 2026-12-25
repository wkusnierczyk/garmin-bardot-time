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
MARKS = 'source/utils/Marks.mc'
MENU, DESIGN_LIST = 'source/SettingsMenu.mc', 'source/DesignList.mc'
EDITION = 'source/Edition.mc'
PROPERTIES = 'resources/properties/properties.xml'
PHONE = 'resources/settings/settings.xml'
STRINGS = 'resources/strings/strings.xml'
# Premium's own (#22).
STACKED = 'premium/source/StackedOptions.mc'
MORE_DESIGNS = 'premium/source/MoreDesigns.mc'     # and its designs (#31)
MORE_THEMES = 'premium/source/MoreThemes.mc'       # and its themes (#46, #52)
PREMIUM = 'premium/resources-base/'
PREMIUM_PROPERTIES, PREMIUM_PHONE = PREMIUM + 'properties/properties.xml', PREMIUM + 'settings/settings.xml'
PREMIUM_STRINGS = PREMIUM + 'strings/strings.xml'
FILES = (OPTIONS, THEMES, DESIGNS, MENU, DESIGN_LIST, EDITION, PROPERTIES, PHONE, STRINGS, 'source/utils/Layout.mc',
         MARKS, STACKED, MORE_DESIGNS, MORE_THEMES, PREMIUM_PROPERTIES, PREMIUM_PHONE, PREMIUM_STRINGS)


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

    def write(self, path, text):
        full = os.path.join(self.tree, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, 'w', encoding='utf-8') as handle:
            handle.write(text)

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
        self.change(OPTIONS, r'Designs\.HOURGLASS, Layout', 'Designs.NOTATION, Layout')
        self.refused("Options.DEFAULTS' default")

    def test_a_default_changed_in_the_properties_alone(self):
        self.change(PROPERTIES, r'(id="theme" type="number">)0', r'\g<1>1')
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
        self.change(OPTIONS, r'\[DESIGN, LAYOUT,(.*?)\[Designs\.HOURGLASS, Layout\.LINE,',
                    r'[LAYOUT, DESIGN,\1[Layout.LINE, Designs.HOURGLASS,')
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
        self.change(DESIGNS, r'HOURGLASS\n', 'HOURGLASS,\n        SWAY\n')
        self.refused('design: the labels', "design: Lite's Designs.NAMES")

    def test_an_enum_that_does_not_start_at_zero(self):
        self.change('source/utils/Layout.mc', r'\bLINE,', 'LINE = 1,')
        self.refused('layout: the values')

    def test_an_enum_with_a_value_twice(self):
        self.change(STACKED, r'\bBY_COLUMN\b(?=[^\n]*\n    \})', 'BY_COLUMN = 0')
        self.refused('stackedColours: the values')

    def test_an_enum_with_a_gap(self):
        self.change(THEMES, r'\bDUSK,', 'DUSK = 7,')
        self.refused('theme: the values')

    def test_premium_s_own_values_without_their_first_number(self):
        # An enum of its own counts from 0 again.
        for path, first, setting in ((MORE_DESIGNS, 'BRISTLE', 'design'), (MORE_THEMES, 'SUN', 'theme')):
            with self.subTest(first=first):
                self.setUp()
                self.change(path, rf'{first} = 5', first)
                self.refused(f'{setting}: the values')

    def test_premium_s_own_values_that_go_on_from_their_first_number_pass(self):
        self.change(MORE_THEMES, r'LEAF = 6', 'LEAF')
        self.assertEqual(self.run_check().returncode, 0)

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
        self.change(PREMIUM_STRINGS, r'</resources>', text + '</resources>')

    def test_a_name_of_one_edition(self):
        self.premium_strings('<string id="ThemeIce">Frost</string>')
        self.refused('must be a string, once')

    def test_a_name_of_one_edition_in_single_quotes(self):
        self.premium_strings("<string id='ThemeIce'>Frost</string>")
        self.refused('must be a string, once')

    def test_an_empty_string_over_a_shared_one(self):
        for string in ('<string id="ThemeIce"/>', '<string id="ThemeIce"> </string>', '<string id=" ThemeIce "/>',
                       '<strings><string id="ThemeIce"/></strings>'):
            with self.subTest(string=string):
                self.setUp()
                self.premium_strings(string)
                self.refused("['ThemeIce']", 'must be a string, once')

    def test_an_empty_string_over_one_of_no_setting(self):
        self.premium_strings('<string id="AboutTitle"/>')
        self.refused("no other string may be empty either: ['AboutTitle']")

    def test_a_name_of_one_edition_in_a_group(self):
        self.premium_strings('<strings><string id="ThemeIce">Frost</string></strings>')
        self.refused('must be a string, once')

    def test_a_premium_string_in_another_file_of_lite_s(self):
        self.write('resources-round-416x416/strings.xml', '<resources><string id="StackedSizeHuge">Huge</string></resources>')
        self.refused("Lite must have no more of Premium's settings")

    def test_a_name_of_one_edition_in_another_file(self):
        self.write(PREMIUM + 'strings/more.xml', '<resources><string id = "ThemeIce" >Frost</string></resources>')
        self.refused('no other file may declare any')

    def test_an_edition_s_own_strings_pass(self):
        self.premium_strings('<!-- <string id="ThemeIce">Frost</string> --><string id=\'Motto\'>Bars and dots</string>')
        self.assertEqual(self.run_check().returncode, 0)

    def test_a_missing_string(self):
        self.change(STRINGS, r'    <string id="ThemeDusk">.*?</string>\n', '')
        self.refused('must be a string')

    def test_a_property_without_a_setting(self):
        for path in (PROPERTIES, PREMIUM_PROPERTIES):
            with self.subTest(path=path):
                self.setUp()
                self.change(path, r'</properties>', '<property id="lean" type="number">0</property></properties>')
                self.refused("Options.DEFAULTS' default")

    def test_a_setting_in_a_file_of_its_own(self):
        self.write('premium/resources-round-416x416/properties.xml',
                   '<properties><property id="lean" type="number">0</property></properties>')
        self.refused('no other file may declare any')

    # Premium's own settings: one place forgotten at a time.

    def test_a_premium_default_that_is_not_the_first_value(self):
        self.change(OPTIONS, r'Themes\.ORANGE, 0, 0, 0', 'Themes.ORANGE, 0, 1, 0')
        self.refused("stackedAlignment: the default must be the first value")

    def test_a_premium_default_changed_in_the_properties_alone(self):
        self.change(PREMIUM_PROPERTIES, r'(id="stackedSize" type="number">)0', r'\g<1>1')
        self.refused("Options.DEFAULTS' default")

    def test_a_premium_setting_left_out_of_the_properties(self):
        self.change(PREMIUM_PROPERTIES, r'    <property id="stackedAlignment".*?</property>\n', '')
        self.refused("Options.DEFAULTS' default")

    def test_a_premium_setting_left_out_of_the_phone(self):
        self.change(PREMIUM_PHONE, r'    <setting propertyKey="@Properties\.stackedSize".*?</setting>\n', '')
        self.refused("Options.KEYS' order")

    def test_a_premium_setting_left_out_of_the_list(self):
        self.change(OPTIONS, r', AM_PM_BARS\]', ']')
        self.refused("Premium's part of Options.KEYS")

    def test_premium_s_own_settings_in_another_order(self):
        self.change(OPTIONS, r'STACKED_COLOURS, STACKED_ALIGNMENT', 'STACKED_ALIGNMENT, STACKED_COLOURS')
        self.refused("Options.KEYS' order", "after Lite's, the list must have Premium's")

    def test_two_premium_values_swapped_on_the_phone(self):
        self.change(PREMIUM_PHONE, r'(value="0">@Strings\.)StackedSizeAsInOneLine(.*?value="1">@Strings\.)StackedSizeLargest',
                    r'\1StackedSizeLargest\2StackedSizeAsInOneLine')
        self.refused("stackedSize: the phone's name and values")

    def test_premium_labels_in_another_order_than_the_code_s(self):
        self.change(STACKED, r'COLUMNS  ', 'EACH_ROW, COLUMNS  ')
        self.refused('stackedAlignment: the labels')

    def test_a_missing_premium_string(self):
        self.change(PREMIUM_STRINGS, r'    <string id="StackedSizeLargest">.*?</string>\n', '')
        self.refused('must be a string, once')

    # Premium's own designs, after Lite's (#31): the same numbers on the phone, in the code and in the fonts.

    def test_a_premium_design_left_out_of_the_phone(self):
        self.change(PREMIUM_PHONE, r'\s*<listEntry value="15">@Strings\.DesignTwig</listEntry>', '')
        self.refused("design: the phone's name and values")

    def test_premium_s_phone_without_its_list_of_designs(self):
        # Then Lite's list shows there, with the first five alone.
        self.change(PREMIUM_PHONE, r'    <setting propertyKey="@Properties\.design".*?</setting>\n', '')
        self.refused("design: the phone's name and values")

    def test_premium_s_designs_twice_on_the_phone(self):
        self.change(PREMIUM_PHONE, r'(    <setting propertyKey="@Properties\.design".*?</setting>\n)', r'\1\1')
        self.refused("Options.KEYS' order")

    def test_two_designs_swapped_in_premium_alone(self):
        # Another design for a number that both editions have.
        self.change(PREMIUM_PHONE, r'(value="0">@Strings\.)DesignAbacus(.*?value="1">@Strings\.)DesignNotation',
                    r'\1DesignNotation\2DesignAbacus')
        self.refused("design: the phone's name and values")
        self.setUp()
        self.change(DESIGNS, r'Rez\.Strings\.DesignAbacus, Rez\.Strings\.DesignNotation',
                    'Rez.Strings.DesignNotation, Rez.Strings.DesignAbacus')
        self.refused('design: the labels')

    def test_a_premium_design_with_another_number(self):
        for number in ('4', '6', '16'):
            with self.subTest(number=number):
                self.setUp()
                self.change(MORE_DESIGNS, r'BRISTLE = 5', f'BRISTLE = {number}')
                self.refused('design: the values')

    def test_a_premium_design_without_its_label_or_its_name(self):
        self.change(DESIGNS, r',\s*Rez\.Strings\.DesignTwig\]', ']')
        self.refused('design: the labels')
        self.setUp()
        self.change(DESIGNS, r', "Twig"\]', ']')
        self.refused("design: Premium's Designs.NAMES")

    # Lite's list of the designs names Premium's too (#39), and that is all it has of them.

    def test_a_premium_design_s_name_missing_in_lite(self):
        self.change(STRINGS, r'    <string id="DesignTwig">.*?</string>\n', '')
        self.refused('must be a string, once')

    def test_a_premium_design_s_name_elsewhere_in_lite(self):
        self.change(THEMES, r'(module Themes \{\n)', r'\1    const MORE = Rez.Strings.DesignTwig;\n')
        self.refused("of its designs' names than its list's")

    def test_a_premium_design_on_lite_s_phone(self):
        self.change(PHONE, r'(>@Strings\.DesignHourglass</listEntry>)', r'\1<listEntry value="5">@Strings.DesignBristle</listEntry>')
        self.refused("design: the phone's name and values")

    def test_a_premium_design_that_lite_offers(self):
        self.change(DESIGNS, r'const LITE = 5;', 'const LITE = 6;')
        self.refused('design: the labels', "design: the phone's name and values")
        for pattern, instead in ((r'return Edition\.isPremium\(\) \? labels', 'return !Edition.isPremium() ? labels'),
                                 (r'(:lite\) function labels.*?)return designs\(\);', r'\1return Designs.labels();')):
            with self.subTest(instead=instead):
                self.setUp()
                self.change(OPTIONS, pattern, instead)
                self.refused('Lite must have the first Designs.LITE designs')

    def test_a_list_of_designs_that_does_not_ask_what_lite_has(self):
        for pattern, instead in ((r'design < own \? null : locked', 'null'),
                                 (r'Options\.designs\(\)', 'Designs.labels()'),
                                 (r'if \(!_closed && Options\.choose', 'Properties.setValue("design", 1); if (!_closed && Options.choose')):
            with self.subTest(instead=instead):
                self.setUp()
                self.change(DESIGN_LIST, pattern, instead)
                self.refused('the list of the designs must mark')

    def test_a_list_of_designs_that_does_not_go_back(self):
        for pattern, instead in ((r'WatchUi\.popView\(WatchUi\.SLIDE_RIGHT\);', ''),
                                 (r'(SettingsMenu\.covered = false;\s*)pop\(\);', r'\1'),
                                 (r'SettingsMenu\.covered = false;\s*', '')):
            with self.subTest(pattern=pattern):
                self.setUp()
                self.change(DESIGN_LIST, pattern, instead)
                self.refused('must go back by WatchUi.popView')

    def test_two_pictures_swapped_in_the_list_of_designs(self):
        self.change(DESIGN_LIST, r'(Rez\.Drawables\.)NineAbacus(.*?)NineNotation', r'\1NineNotation\2NineAbacus')
        self.refused("the list of the designs must have each one's picture")

    def test_a_second_line_that_says_something_else(self):
        for name in ('RowInUse', 'RowLocked'):
            with self.subTest(name=name):
                self.setUp()
                self.change(STRINGS, rf'(<string id="{name}">)[^<]*', r'\1Plus')
                self.refused('the list of the designs must say')

    def test_a_layout_of_premium_s_alone(self):
        # Premium's list of labels says them again (Options.labels).
        self.change(OPTIONS, r'(\(:premium\) function labels.*?)Rez\.Strings\.LayoutLine, ', r'\1')
        self.refused('layout: the labels')

    # Premium's own themes, after Lite's (#46, #52): the same numbers on the phone and in the code, and nothing in Lite.

    def test_a_premium_theme_left_out_of_the_phone(self):
        self.change(PREMIUM_PHONE, r'\s*<listEntry value="8">@Strings\.ThemeLavender</listEntry>', '')
        self.refused("theme: the phone's name and values")

    def test_premium_s_phone_without_its_list_of_themes(self):
        # Then Lite's list shows there, with the first five alone.
        self.change(PREMIUM_PHONE, r'    <setting propertyKey="@Properties\.theme".*?</setting>\n', '')
        self.refused("theme: the phone's name and values")

    def test_a_premium_theme_with_another_number(self):
        for number in ('4', '6', '8'):
            with self.subTest(number=number):
                self.setUp()
                self.change(MORE_THEMES, r'SUN = 5', f'SUN = {number}')
                self.refused('theme: the values')

    def test_a_premium_theme_without_its_label(self):
        self.change(MORE_THEMES, r',\s*Rez\.Strings\.ThemeLavender\]', ']')
        self.refused('theme: the labels')

    def test_two_themes_swapped_in_premium_alone(self):
        # Another theme for a number that both editions have.
        self.change(MORE_THEMES, r'Rez\.Strings\.ThemeOrange, Rez\.Strings\.ThemeIce', 'Rez.Strings.ThemeIce, Rez.Strings.ThemeOrange')
        self.refused('theme: the labels')

    def test_a_missing_or_empty_string_of_a_premium_theme(self):
        self.change(PREMIUM_STRINGS, r'    <string id="ThemeLeaf">.*?</string>\n', '')
        self.refused('must be a string, once')
        self.setUp()
        self.change(PREMIUM_STRINGS, r'(<string id="ThemeLeaf">)[^<]*', r'\1')
        self.refused('must be a string, once')

    def test_a_premium_theme_on_lite_s_phone(self):
        self.change(PHONE, r'(>@Strings\.ThemePaper</listEntry>)', r'\1<listEntry value="5">@Strings.ThemeSun</listEntry>')
        self.refused("theme: the phone's name and values")

    def test_a_premium_theme_s_name_in_lite(self):
        self.move('<string id="ThemeSun"', '</string>', PREMIUM_STRINGS, STRINGS)
        self.refused("no theme's name")
        for path, module in ((THEMES, 'Themes'), (DESIGNS, 'Designs')):
            with self.subTest(path=path):
                self.setUp()
                self.change(path, rf'(module {module} \{{\n)', r'\1    const MORE = Rez.Strings.ThemeSun;\n')
                self.refused("no theme's name")

    def test_a_premium_theme_s_name_in_a_text_of_lite_s(self):
        for text in ('Ember', 'As in Ember'):
            with self.subTest(text=text):
                self.setUp()
                self.change(STRINGS, r'</resources>', f'<string id="Other">{text}</string></resources>')
                self.refused("no theme's name")
                self.setUp()
                self.change(THEMES, r'(module Themes \{\n)', rf'\1    const MORE = "{text}";\n')
                self.refused("no theme's name")

    def test_a_premium_theme_s_colours_in_lite(self):
        self.change(THEMES, r'(\[0x000000, 0x0055FF, 0xFFFFFF\])', r'\1,\n        [0xFFFFFF, 0xFFAA00, 0x000000]')
        self.refused("Lite's Themes.COLOURS must have")

    def test_a_development_build_that_offers_every_theme_as_lite(self):
        for pattern, instead in ((r'\? labels : labels\.slice\(0, MoreThemes\.SUN\)', '? labels : labels'),
                                 (r'case THEME: return themes\(\);', 'case THEME: return MoreThemes.labels();')):
            with self.subTest(instead=instead):
                self.setUp()
                self.change(OPTIONS, pattern, instead)
                self.refused('Premium must have all the themes')

    # The rows Lite has of them: the same names, the one value it uses, and the mark.

    def test_a_row_of_lite_s_with_another_value(self):
        self.change(OPTIONS, r'return \[Rez\.Strings\.StackedSizeAsInOneLine\]', 'return [Rez.Strings.StackedSizeLargest]')
        self.refused("stackedSize: Lite's row must have")

    def test_a_row_of_lite_s_with_a_second_value(self):
        self.change(OPTIONS, r'(return \[Rez\.Strings\.StackedColoursByRow)\]', r'\1, Rez.Strings.StackedColoursByColumn]')
        self.refused("stackedColours: Lite's row must have", "no more of Premium's settings than their rows")

    def test_two_names_swapped(self):
        self.change(OPTIONS, r'(case STACKED_COLOURS: return Rez\.Strings\.)SettingStackedColours(.*?)SettingStackedAlignment',
                    r'\1SettingStackedAlignment\2SettingStackedColours')
        self.refused("stackedColours: Lite's row must have", "stackedAlignment: Lite's row must have")

    def test_a_mark_that_says_something_else(self):
        for text in ('$1$', '$1$ · Plus', 'Premium'):
            with self.subTest(text=text):
                self.setUp()
                self.change(STRINGS, r'(<string id="LockedValue">)[^<]*', lambda m, text=text: m.group(1) + text)
                self.refused('LockedValue must be')

    def test_a_locked_row_without_the_mark(self):
        self.change(MENU, r'Options\.locked\(key\)', 'false')
        self.refused('must mark a locked row')

    # A setting of Premium's that Lite could change, by each way it could come to that.

    def test_a_premium_setting_among_lite_s(self):
        self.change(OPTIONS, r'const LITE = 3;', 'const LITE = 4;')
        self.refused("Lite's part of Options.KEYS", "after Lite's, the list must have Premium's")

    def test_a_premium_setting_before_lite_s_last(self):
        self.change(OPTIONS, r'THEME, STACKED_COLOURS', 'STACKED_COLOURS, THEME')
        self.refused("Lite's part of Options.KEYS")

    def test_a_lock_that_does_not_hold(self):
        for path, pattern, instead in (
                (OPTIONS, r'>= LITE;', '> LITE;'),
                (OPTIONS, r'return !Edition\.isPremium\(\) && ', 'return Edition.isPremium() && '),
                (EDITION, r'return false;', 'return true;')):
            with self.subTest(instead=instead):
                self.setUp()
                self.change(path, pattern, instead)
                self.refused("Lite must lock every setting after its own")

    def test_a_choice_that_does_not_ask_the_lock(self):
        for pattern, instead in ((r'        if \(!offers\(key, value\)\) \{\n            return false;\n        \}\n', ''),
                                 (r'return !locked\(key\) && value', 'return value')):
            with self.subTest(pattern=pattern):
                self.setUp()
                self.change(OPTIONS, pattern, instead)
                self.refused('a locked setting must not be changed')

    def test_a_menu_that_writes_a_setting_itself(self):
        self.change(MENU, r'if \(Options\.step\(id\)\) \{', 'Properties.setValue(id, 1); if (Options.step(id)) {')
        self.refused('change a setting by Options.step alone')

    def test_a_locked_setting_read_as_it_is_stored(self):
        self.change(OPTIONS, r'return locked\(key\) \? fixed : ', 'return ')
        self.refused('must read as its default')

    def move(self, start, end, premium, shared):
        """Take what is between the two patterns out of Premium's file, and put it into the shared one."""
        with open(os.path.join(self.tree, premium), encoding='utf-8') as handle:
            part = re.search(f'{start}.*?{end}', handle.read(), re.S).group(0)
        self.change(premium, re.escape(part), '')
        self.change(shared, r'(\n</\w+>\s*)$', lambda close: '\n' + part + close.group(1))

    def test_a_premium_property_in_lite(self):
        self.move('<property id="stackedColours"', '</property>', PREMIUM_PROPERTIES, PROPERTIES)
        self.refused("Lite must have no more of Premium's settings")

    def test_a_premium_setting_on_lite_s_phone(self):
        self.move(r'<setting propertyKey="@Properties\.stackedColours"', '</setting>', PREMIUM_PHONE, PHONE)
        self.refused("Lite must have no more of Premium's settings")

    def test_a_premium_string_in_lite(self):
        for string in ('StackedSizeLargest', 'StackedColoursByColumn'):
            with self.subTest(string=string):
                self.setUp()
                self.move(f'<string id="{string}"', '</string>', PREMIUM_STRINGS, STRINGS)
                self.refused("Lite must have no more of Premium's settings")

    def test_a_premium_setting_in_lite_s_code(self):
        for code in ('Rez.Strings.StackedColoursByColumn', '"stackedAlignment"'):
            with self.subTest(code=code):
                self.setUp()
                self.change(THEMES, r'(module Themes \{\n)', rf'\1    const MORE = {code};\n')
                self.refused("Lite must have no more of Premium's settings")

    def test_a_row_after_about(self):
        self.change(MENU, r'(as String, About\.ID, null\)\);\n)', r'\1        addItem(new WatchUi.MenuItem("More", null, "more", null));\n')
        self.refused('then About')

    def recolour(self, old, new):
        """Change a row of colours of both editions, in both."""
        for _ in range(2):
            self.change(THEMES, rf'\[{old}\]', f'[{new}]')

    def test_a_theme_without_colours(self):
        for edition, last in (('Lite', '0x000000, 0x0055FF, 0xFFFFFF'), ('Premium', '0xAAAAFF, 0xAA55FF, 0x000000')):
            with self.subTest(edition=edition):
                self.setUp()
                self.change(THEMES, rf',\n        \[{last}\]', '')
                self.refused(f"{edition}'s Themes.COLOURS")

    def test_other_colours_in_one_edition(self):
        self.change(THEMES, r'0x00AAFF', '0x55AAFF')
        self.refused('the same colours in both')

    def test_a_colour_a_mip_screen_lacks(self):
        self.recolour('0xFFFFFF, 0xFF5500, 0x000000', '0xFFFFFF, 0xFE6A48, 0x000000')
        self.refused('Orange: every channel')

    def test_a_colour_too_close_to_the_background(self):
        self.recolour('0xFFAA00, 0xFF0000, 0x000000', '0xFFAA00, 0x550000, 0x000000')
        self.refused('Dusk: the digits must stand out')

    def test_two_colours_too_much_alike(self):
        self.recolour('0xFFFF00, 0x00AA00, 0x000000', '0xFFFF00, 0x00FF00, 0x000000')
        self.refused('Meadow: the two digit colours')

    def test_the_colours_of_premium_s_own_themes(self):
        sun, leaf, ember, lavender = '0xFFFFFF, 0xFFAA00', '0xFFFFFF, 0x00AA00', '0xFF0000, 0xAAAAAA', '0xAAAAFF, 0xAA55FF'
        for old, new, said in ((sun, '0xFFFFFF, 0xFFF000', 'Sun: every channel'), (leaf, '0xFFFFFF, 0x00A800', 'Leaf: every channel'),
                               (ember, '0xFF0000, 0xABABAB', 'Ember: every channel'), (lavender, '0xAAAAFF, 0xAA5FFF', 'Lavender: every channel'),
                               (leaf, '0xFFFFFF, 0x005500', 'Leaf: the digits must stand out'),
                               (ember, '0xFF0000, 0x555555', 'Ember: the digits must stand out'),
                               (lavender, '0xAAAAFF, 0x5500FF', 'Lavender: the digits must stand out'),
                               (leaf, '0xFFFFFF, 0x00FF00', 'Leaf: the two digit colours'),
                               (sun, '0xFFFFFF, 0xFFFF00', 'Sun: the two digit colours'),
                               (ember, '0xFF0000, 0xFFFFFF', 'Ember: the two digit colours'),
                               (lavender, '0xAAAAFF, 0xAAAAAA', 'Lavender: the two digit colours')):
            with self.subTest(new=new):
                self.setUp()
                self.change(THEMES, rf'\[{old}, 0x000000\]', f'[{new}, 0x000000]')
                self.refused(said)

    def test_a_premium_colour_changed_in_always_on(self):
        for colour, theme in (('0xFFAA00', 'Sun'), ('0x00AA00', 'Leaf'), ('0xAAAAAA', 'Ember'), ('0xAA55FF', 'Lavender')):
            with self.subTest(theme=theme):
                self.setUp()
                self.change(THEMES, r'(case 0x000000: return 0xFFFFFF;)', rf'\1 case {colour}: return 0x55AAFF;')
                self.refused(f'{theme}: on black already')

    def test_a_dark_colour_kept_in_always_on(self):
        self.change(THEMES, r'\n *case 0x000000: return 0xFFFFFF;', '')
        self.refused('Paper in always-on: the digits must stand out')

    def test_two_colours_too_much_alike_in_always_on(self):
        self.change(THEMES, r'return 0x55AAFF', 'return 0xAAFFFF')
        self.refused('Paper in always-on: the two digit colours')

    def test_a_colour_changed_in_always_on_without_need(self):
        self.change(THEMES, r'case 0x0055FF: return', 'case 0x00AAFF: return')
        self.refused('Ice: on black already')

    # The place of the am and pm bars, and the grey of the one that does not hold (#51).

    def test_two_places_of_the_bars_swapped_in_the_code(self):
        self.change(MARKS, r'ONE_ABOVE_THE_OTHER,(.*?)UNDER_THE_TIME ', r'UNDER_THE_TIME,\1ONE_ABOVE_THE_OTHER ')
        self.refused('amPmBars: the labels must be')

    def test_lite_s_row_for_the_bars_with_another_value(self):
        self.change(OPTIONS, r'Rez\.Strings\.AmPmBarsSideBySide', 'Rez.Strings.AmPmBarsUnderTheTime')
        self.refused("amPmBars: Lite's row must have")

    def test_another_place_of_the_bars_as_installed(self):
        self.change(PREMIUM_PROPERTIES, r'(id="amPmBars" type="number">)0', r'\g<1>2')
        self.refused('properties/properties.xml must declare them')

    def test_a_grey_bar_that_is_not_right(self):
        for old, new, said in (('0x555555', '0x565656', 'Orange'), ('0xAAAAAA', '0xABABAB', 'Paper'),     # no MIP colour
                               ('0x555555', '0x000000', 'Orange'), ('0xAAAAAA', '0xFFFFFF', 'Paper'),     # not seen
                               ('0x555555', '0xAAAAAA', 'Ember'), ('0xAAAAAA', '0x555555', 'Paper')):     # as strong as a digit
            with self.subTest(old=old, new=new):
                self.setUp()
                self.change(THEMES, rf'(return background == 0x000000 .*?){old}', rf'\g<1>{new}')
                self.refused(f'{said}: the grey bar of am and pm')


if __name__ == '__main__':
    unittest.main()

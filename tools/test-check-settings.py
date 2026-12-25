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
MENU, DESIGN_LIST = 'source/SettingsMenu.mc', 'source/DesignList.mc'
EDITION = 'source/Edition.mc'
PROPERTIES = 'resources/properties/properties.xml'
PHONE = 'resources/settings/settings.xml'
STRINGS = 'resources/strings/strings.xml'
# Premium's own (#22).
STACKED = 'premium/source/StackedOptions.mc'
MORE_DESIGNS = 'premium/source/MoreDesigns.mc'     # and its designs (#31)
PREMIUM = 'premium/resources-base/'
PREMIUM_PROPERTIES, PREMIUM_PHONE = PREMIUM + 'properties/properties.xml', PREMIUM + 'settings/settings.xml'
PREMIUM_STRINGS = PREMIUM + 'strings/strings.xml'
FILES = (OPTIONS, THEMES, DESIGNS, MENU, DESIGN_LIST, EDITION, PROPERTIES, PHONE, STRINGS, 'source/utils/Layout.mc',
         STACKED, MORE_DESIGNS, PREMIUM_PROPERTIES, PREMIUM_PHONE, PREMIUM_STRINGS)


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
        self.change(OPTIONS, r', STACKED_SIZE\]', ']')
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

    def test_a_layout_or_a_theme_of_premium_s_alone(self):
        # Premium's list of labels says them again (Options.labels).
        self.change(OPTIONS, r'(\(:premium\) function labels.*?)Rez\.Strings\.ThemeIce, ', r'\1')
        self.refused('theme: the labels')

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

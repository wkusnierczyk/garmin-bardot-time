#!/usr/bin/env python3
"""Check that the settings agree wherever they are written down (#8).

    python3 tools/check-settings.py [ROOT]     (make check-settings, part of make check)

source/utils/Options.mc is the list: the settings in order, their names, their values' labels and
their defaults. The watch's menu is made from it. Held to it, since a setting or a value left out
of any of them fails without a word:

  - the properties (resources/properties/properties.xml): each setting declared once, a number,
    with the list's default;
  - the phone's screen (resources/settings/settings.xml): the same settings in the same order,
    with the same names, each an editable list of the same values in the same order, numbered
    from 0;
  - the strings: every name and label there, once, and not empty;
  - the code's enums: a label for each value, in the enum's order, by its name (ThemeOrange for
    ORANGE), the values counting from 0, and Designs' fonts in the same order;
  - both editions: no other resource file declares a property or a phone setting, or a string of
    a setting's;
  - the menu: a row for each of Options.KEYS, then About.

And the themes (source/utils/Themes.mc), so that each reads on every screen:

  - each channel of a colour is 00, 55, AA or FF, the only levels a 64-colour MIP screen has;
  - each digit colour has a contrast of 4.5 to 1 at least against the background (WCAG's ratio);
  - the two digit colours are 2 to 1 at least apart, so that brightness alone tells them apart;
  - all three hold too for its colours in always-on (Themes.onBlack), where the background is black,
    and a theme whose background is black anyway keeps its own there.

Pure Python, no SDK.
"""
import glob
import os
import re
import sys
import xml.etree.ElementTree as ET

MARKER = 'settingsSchema'
# Each setting's constant in Options.mc: its labels' prefix, and the file and the first name of its enum.
SETTINGS = {
    'DESIGN': ('Design', 'source/utils/Designs.mc', 'GEOMETRIC'),
    'LAYOUT': ('Layout', 'source/utils/Layout.mc', 'LINE'),
    'THEME': ('Theme', 'source/utils/Themes.mc', 'ORANGE'),
    'STACKED_COLOURS': ('StackedColours', 'source/utils/Themes.mc', 'BY_ROW'),
}
CONTRAST = 4.5
APART = 2.0

if len(sys.argv) > 2:
    sys.exit(f"usage: {sys.argv[0]} [ROOT]")
os.chdir(sys.argv[1] if sys.argv[1:] else os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
fail = []


def ok(cond, msg, detail=''):
    print(f"  {'OK  ' if cond else 'FAIL'}  {msg}" + ('' if cond or not detail else f": {detail}"))
    if not cond:
        fail.append(msg)


def code(path):
    """A source file without its comments."""
    with open(path, encoding='utf-8') as f:
        return re.sub(r'/\*.*?\*/|//[^\n]*', '', f.read(), flags=re.S)


def find(pattern, text, what):
    found = re.search(pattern, text, re.S)
    if not found:
        sys.exit(f"  FAIL  {what} is not where this check reads it; update tools/check-settings.py with it")
    return found.group(1)


def members(path, first):
    """The enum in `path` that has the name `first`, as (name, what is assigned to it or None)."""
    for body in re.findall(r'\benum\s*\{(.*?)\}', code(path), re.S):
        got = [tuple(part.strip() for part in member.split('=', 1)) for member in body.split(',') if member.strip()]
        if first in [m[0] for m in got]:
            return [(m[0], m[1] if len(m) == 2 else None) for m in got]
    sys.exit(f"  FAIL  {path} has no enum with {first}; update tools/check-settings.py with it")


def enum(path, first):
    return [name for name, _ in members(path, first)]


def reference(text, kind):
    """The id in a reference such as @Strings.ThemeIce. Anything else as it is, which matches no id."""
    found = re.fullmatch(rf'@{kind}\.(\w+)', (text or '').strip())
    return found.group(1) if found else f'{text!r}, no @{kind} reference'


def camel(name):
    return ''.join(word.capitalize() for word in name.split('_'))


def rez(text):
    return re.findall(r'Rez\.Strings\.(\w+)', text)


options = code('source/utils/Options.mc')
ids = dict(re.findall(r'const (\w+) = "(\w+)";', options))
order = re.findall(r'\w+', find(r'const KEYS = \[(.*?)\]', options, 'Options.KEYS'))
defaults = [d.split('.')[-1] for d in re.findall(r'[\w.]+', find(r'const DEFAULTS = \[(.*?)\]', options, 'Options.DEFAULTS'))]


def branches(function, value):
    """A function of Options as {constant: what it returns}, the last return the last setting's."""
    body = find(rf'function {function}\(.*?\{{(.*?)\n    \}}', options, f'Options.{function}')
    got = {k: rez(v) for k, v in re.findall(rf'case (\w+): return ({value});', body, re.S)}
    got.setdefault(order[-1], rez(body[body.rindex('return'):]))
    return got


print("\nSETTINGS")
ok(sorted(order) == sorted(SETTINGS) and len(defaults) == len(order),
   "Options.KEYS must be the settings this check knows, with a default each", f"{order}, {defaults}")
if fail:
    sys.exit(1)
names = branches('name', r'[^;]*?')
labels = branches('labels', r'[^;]*?')
want = []       # the list, as the phone's screen must have it
number = {}     # each setting's default, as the properties must have it
for key, default in zip(order, defaults):
    prefix, path, first = SETTINGS[key]
    values = enum(path, first)
    want.append((ids[key], names.get(key), labels.get(key)))
    # What is stored is a value's place in its list, so the enum must count as the list does.
    misplaced = [f'{name} = {given}' for i, (name, given) in enumerate(members(path, first)) if given not in (None, str(i))]
    ok(not misplaced, f"{ids[key]}: the values in {path} must count from 0, one by one", f"{misplaced}")
    ok(labels.get(key) == [prefix + camel(v) for v in values],
       f"{ids[key]}: the labels must be {path}'s, in its order", f"{labels.get(key)} against {values}")
    ok(default in values, f"{ids[key]}: the default must be one of its values", default)
    number[ids[key]] = str(values.index(default)) if default in values else None

designs = code('source/utils/Designs.mc')
fonts = re.findall(r'"(\w+)"', find(r'const NAMES = \[(.*?)\]', designs, 'Designs.NAMES'))
count = int(find(r'const COUNT = (\d+);', designs, 'Designs.COUNT'))
values = [camel(v) for v in enum(*SETTINGS['DESIGN'][1:])]
ok(fonts == values and count == len(values), "design: Designs.NAMES and COUNT must be the enum's", f"{fonts}, {count}")

properties = [(p.get('id'), p.get('type'), (p.text or '').strip())
              for p in ET.parse('resources/properties/properties.xml').getroot().iter('property')]
declared = [p for p in properties if p[0] != MARKER]
expected = [(k, 'number', number[k]) for k, _, _ in want]
ok(declared == expected, "resources/properties/properties.xml must declare them in order, each with Options.DEFAULTS' default",
   f"{declared}, not {expected}")
ok(len(properties) == len(declared) + 1, f"and the marker, {MARKER}, once")

phone = []
# Whatever stands at the top, so that a setting put into a group, say, is not taken for one of the list.
for s in ET.parse('resources/settings/settings.xml').getroot():
    key = reference(s.get('propertyKey'), 'Properties') if s.tag == 'setting' else f'<{s.tag}>'
    config = s[0] if len(s) else s
    ok([c.tag for c in s] == ['settingConfig'] and config.get('type') == 'list'
       and config.get('readonly', 'false') in ('false', '0') and {e.tag for e in config} == {'listEntry'},
       f"{key}: the phone must have one editable list for it, with its values directly in it")
    phone.append((key, [reference(s.get('title'), 'Strings')], [reference(e.text, 'Strings') for e in config]))
    ok([e.get('value') for e in config] == [str(i) for i in range(len(config))], f"{key}: the phone's values must count from 0")
ok([p[0] for p in phone] == [w[0] for w in want], "the phone's screen must list them in Options.KEYS' order", f"{[p[0] for p in phone]}")
for got, expected in zip(phone, want):
    ok(got[1:] == expected[1:], f"{expected[0]}: the phone's name and values must be the watch's, in order",
       f"{got[1:]}, not {expected[1:]}")

strings = [s.get('id') for s in ET.parse('resources/strings/strings.xml').getroot().iter('string') if (s.text or '').strip()]
used = [i for _, title, entries in want for i in (title or []) + (entries or [])]
missing = [i for i in used if strings.count(i) != 1]
ok(not missing, "every name and label must be a string, once", f"{missing}")

others = []
for path in (p for d in ('resources*', 'lite', 'premium') for p in glob.glob(f'{d}/**/*.xml', recursive=True)):
    if path in ('resources/properties/properties.xml', 'resources/settings/settings.xml', 'resources/strings/strings.xml'):
        continue
    if any(e.tag in ('property', 'setting') or (e.tag == 'string' and (e.get('id') or '').strip() in used)
           for e in ET.parse(path).getroot().iter()):
        others.append(path)
ok(not others, "the two editions must share the settings: no other file may declare any, or name one or its values", f"{others}")

rows = code('source/SettingsMenu.mc').split('addItem(')
ok(len(rows) == 3 and 'i < Options.KEYS.size()' in rows[0] and 'key = Options.KEYS[i];' in rows[0]
   and 'About.ID' in rows[2].split(';')[0], "the watch's menu must have a row for each of Options.KEYS, then About")

print("\nTHEMES")


def luminance(colour):
    parts = [int(colour[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return sum(w * (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
               for w, c in zip((0.2126, 0.7152, 0.0722), parts))


def contrast(a, b):
    light, dark = sorted((luminance(a), luminance(b)), reverse=True)
    return (light + 0.05) / (dark + 0.05)


themes = enum(*SETTINGS['THEME'][1:])
table = [re.findall(r'0x([0-9A-F]{6})\b', row) for row in
         re.findall(r'\[([^\[\]]*)\]', find(r'const COLOURS = \[(.*?)\n    \]', code('source/utils/Themes.mc'), 'Themes.COLOURS'))]
ok(len(table) == len(themes) and all(len(row) == 3 for row in table),
   "Themes.COLOURS must have two digit colours and a background for each theme", f"{len(table)} rows for {len(themes)} themes")
others_on_black = dict(re.findall(r'case 0x([0-9A-F]{6}): return 0x([0-9A-F]{6});', find(
    r'function onBlack\(.*?\{(.*?)\n    \}', code('source/utils/Themes.mc'), 'Themes.onBlack')))
for theme, row in zip(themes, table):
    if len(row) != 3:
        continue
    first, second, background = row
    name = camel(theme)
    on_black = [others_on_black.get(c, c) for c in (first, second)]
    if background == '000000':
        ok(on_black == [first, second], f"{name}: on black already, it must keep its colours in always-on", f"{on_black}")
    for where, colours, back in ((name, (first, second), background), (f'{name} in always-on', on_black, '000000')):
        off = [c for c in (*colours, back) if re.fullmatch('(00|55|AA|FF){3}', c) is None]
        ok(not off, f"{where}: every channel must be 00, 55, AA or FF", f"{off}")
        against = [contrast(c, back) for c in colours]
        ok(min(against) >= CONTRAST, f"{where}: the digits must stand out from the background, {CONTRAST} to 1"
           f" ({against[0]:.1f} and {against[1]:.1f})")
        ok(contrast(*colours) >= APART, f"{where}: the two digit colours must differ in brightness, {APART:.0f} to 1"
           f" ({contrast(*colours):.1f})")

print(f"\n{'ALL CONSISTENT' if not fail else f'{len(fail)} PROBLEM(S)'}\n")
sys.exit(1 if fail else 0)

#!/usr/bin/env python3
"""Check that the settings agree wherever they are written down (#8).

    python3 tools/check-settings.py [ROOT]     (make check-settings, part of make check)

source/utils/Options.mc is the list: the settings in order, their names, their values' labels and their
defaults. Both editions list them all in the watch's menu, which is made from it. The first LITE of them
are Lite's; the others are Premium's (#22), which Lite locks at their defaults. Held to it, since a
setting or a value left out of any of them fails without a word:

  - the properties (properties/properties.xml): each setting the edition has declared once, a number,
    with the list's default;
  - the phone's screen (settings/settings.xml): the same settings in the same order, with the same
    names, each an editable list of the same values in the same order, numbered from 0;
  - the strings (strings/strings.xml): every name and label there, once, and not empty;
  - the code's enums: a label for each value, in the enum's order, by its name (ThemeOrange for
    ORANGE), the values counting from 0, and Designs' fonts in the same order;
  - the menu: a row for each of Options.KEYS, then About.

Lite's files are in resources/; Premium's build reads those and then its own, in
premium/resources-base/, so there each file is the two, one after the other; but a setting on the phone
that is in both is Premium's, in the place of Lite's. The labels of Premium's settings are in
premium/source/StackedOptions.mc. The values of one of them, the place of a 12-hour watch's am and pm bars (#51),
are in source/utils/Marks.mc, since Lite draws by the first.

Premium has more designs (#31), after Lite's: their enum is in premium/source/MoreDesigns.mc, so the same
number is the same design in both editions. The labels of all of them are in source/utils/Designs.mc, since
Lite lists Premium's designs too, on the watch alone (#39, source/DesignList.mc): their names and their
pictures, and no more. Lite has the first Designs.LITE of them (Options.designs), and select on another
stores nothing (Options.choose). The list must have each design's own picture, in the same order.

And more themes (#46, #52), after Lite's: their enum and the labels of all of them are in
premium/source/MoreThemes.mc, and their colours in Premium's Themes.COLOURS. The menu steps through the
themes, so Lite names none of these anywhere, by a string's id or in a text, and has none of their colours.

And between the editions:

  - a setting of Premium's cannot be changed in Lite: it is not among the first LITE, Options.locked
    says so by the edition, Options.choose, which alone writes one, refuses a locked one and Options.value ignores what is stored
    for it; and neither the properties nor the phone's screen of Lite have it;
  - Lite has its row's texts and no more: its name, the one value Lite uses, which is Premium's first
    and the default, and LockedValue, which marks it. Its other values are in none of Lite's resources,
    nor in source/;
  - no other resource file declares a property or a phone setting, or a string of a setting's.

And the themes of each edition (source/utils/Themes.mc), so that each reads on every screen. Those of both
must have the same colours in both.

  - each channel of a colour is 00, 55, AA or FF, the only levels a 64-colour MIP screen has;
  - each digit colour has a contrast of 4.5 to 1 at least against the background (WCAG's ratio);
  - the two digit colours are 2 to 1 at least apart, so that brightness alone tells them apart, but for
    the themes in CLOSER, whose colours were chosen closer: each must be as far apart as is said there;
  - all three hold too for its colours in always-on (Themes.onBlack), where the background is black,
    and a theme whose background is black anyway keeps its own there;
  - a 12-hour watch's am and pm bars (#51): the one that holds has the first digit colour, and the other the
    grey of Themes.unlit for that background. The grey too is one of a MIP screen's; it is seen on the
    background, VISIBLE to 1 at least, but does not stand out as a digit must, and it is LIT to 1 at least from
    the first colour, so that brightness says which bar is lit.

Pure Python, no SDK.
"""
import glob
import os
import re
import sys
import xml.etree.ElementTree as ET

MARKER = 'settingsSchema'
SHARED, OWN = 'source/utils/Options.mc', 'premium/source/StackedOptions.mc'
MARKS = 'source/utils/Marks.mc'
DESIGNS, MORE_DESIGNS, DESIGN_LIST = 'source/utils/Designs.mc', 'premium/source/MoreDesigns.mc', 'source/DesignList.mc'
THEMES, MORE_THEMES = 'source/utils/Themes.mc', 'premium/source/MoreThemes.mc'
LITE, PREMIUM = 'Lite', 'Premium'
# Each edition's resources, in the order its build reads them.
RESOURCES = {LITE: ['resources'], PREMIUM: ['resources', 'premium/resources-base']}
# Each setting, by its constant in Options: its labels' prefix, and the file and the first name of its
# enum. Lite's, and Premium's own.
SETTINGS = {
    'DESIGN': ('Design', DESIGNS, 'ABACUS'),
    'LAYOUT': ('Layout', 'source/utils/Layout.mc', 'LINE'),
    'THEME': ('Theme', THEMES, 'ORANGE'),
}
PREMIUM_SETTINGS = {
    'STACKED_COLOURS': ('StackedColours', OWN, 'BY_ROW'),
    'STACKED_ALIGNMENT': ('StackedAlignment', OWN, 'CENTRE_LINE'),
    'STACKED_SIZE': ('StackedSize', OWN, 'AS_IN_ONE_LINE'),
    'AM_PM_BARS': ('AmPmBars', MARKS, 'SIDE_BY_SIDE'),
}
# The values that Premium adds to a setting of both editions, after Lite's: the file and the first name of
# their enum.
MORE_VALUES = {'DESIGN': (MORE_DESIGNS, 'BRISTLE'), 'THEME': (MORE_THEMES, 'SUN')}
# How Lite marks the value it fixes one of Premium's settings at.
LOCKED = '$1$ · Premium'
# The second lines in the list of the designs: the one in use, and one of Premium's in Lite.
ROWS = {'RowInUse': 'In use', 'RowLocked': 'Premium'}
CONTRAST = 4.5
APART = 2.0
# The grey bar of am and pm: against the background, and the lit one against it.
VISIBLE, LIT = 2.0, 1.8
# The themes whose two digit colours are closer than that in brightness, white with amber, red with light grey
# and lavender with violet, and how far apart they are: their hue tells them apart too (#46, #52).
CLOSER = {'SUN': '1.9', 'EMBER': '1.7', 'LAVENDER': '1.8'}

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
    """The enum in `path` that has the name `first`, as (name, its value): the number given it, or one more than
    the name before it has, from 0; None if what is given is no number."""
    for body in re.findall(r'\benum\s*\{(.*?)\}', code(path), re.S):
        got = [tuple(part.strip() for part in member.split('=', 1)) for member in body.split(',') if member.strip()]
        if first in [m[0] for m in got]:
            out, value = [], -1
            for name, *given in got:
                value = value + 1 if not given and value is not None else int(given[0]) if given and given[0].isdecimal() else None
                out.append((name, value))
            return out
    sys.exit(f"  FAIL  {path} has no enum with {first}; update tools/check-settings.py with it")


def enum(path, first):
    return [name for name, _ in members(path, first)]


def values_of(edition, key):
    """The values of a setting, as `members`: those of its enum, and in Premium those it adds."""
    more = MORE_VALUES.get(key) if edition == PREMIUM else None
    return members(*{**SETTINGS, **PREMIUM_SETTINGS}[key][1:]) + (members(*more) if more else [])


def reference(text, kind):
    """The id in a reference such as @Strings.ThemeIce. Anything else as it is, which matches no id."""
    found = re.fullmatch(rf'@{kind}\.(\w+)', (text or '').strip())
    return found.group(1) if found else f'{text!r}, no @{kind} reference'


def camel(name):
    return ''.join(word.capitalize() for word in name.split('_'))


def rez(text):
    return re.findall(r'Rez\.Strings\.(\w+)', text)


options, own, designs = code(SHARED), code(OWN), code(DESIGNS)
ids = dict(re.findall(r'const (\w+) = "(\w+)";', options))


def listed(constant):
    """A list of Options, as the names in it."""
    return re.findall(r'[\w.]+', find(rf'\bconst {constant} = \[(.*?)\]', options, f'Options.{constant}'))


def branches(source, function, last, annotation=''):
    """A function of names or labels as {constant: what it returns}, its last return the setting's
    that has no case, `last`."""
    body = find(rf'{annotation}\s*function {function}\(.*?\{{(.*?)\n    \}}', source, function)
    got = {k.split('.')[-1]: rez(v) for k, v in re.findall(r'case ([\w.]+): return ([^;]*?);', body, re.S)}
    if last:
        got.setdefault(last, rez(body[body.rindex('return'):]))
    return got


# The names of all the designs, and how many of them Lite has.
all_designs = rez(find(r'function labels\(\).*?return \[(.*?)\]', designs, 'Designs.labels'))
all_themes = rez(find(r'function labels\(\).*?return \[(.*?)\]', code(MORE_THEMES), 'MoreThemes.labels'))
lites_designs = int(find(r'\bconst LITE = (\d+);', designs, 'Designs.LITE'))
# The names of every setting, by its constant; its labels in each edition; and those Lite has of Premium's.
names = branches(options, 'name', 'AM_PM_BARS')
labels = {LITE: {**branches(options, 'labels', None, r'\(:lite\)'), 'DESIGN': all_designs[:lites_designs]},
          PREMIUM: {**branches(options, 'labels', None, r'\(:premium\)'), **branches(own, 'labels', 'AM_PM_BARS'),
                    'DESIGN': all_designs, 'THEME': all_themes}}
fixed = branches(options, 'premiumLabels', 'AM_PM_BARS', r'\(:lite\)')

everything, all_defaults = listed('KEYS'), listed('DEFAULTS')
count = int(find(r'\bconst LITE = (\d+);', options, 'Options.LITE'))
lists = {LITE: (everything[:count], all_defaults[:count]), PREMIUM: (everything, all_defaults)}
used = {}       # each edition's names and labels


def merged(edition, path):
    """The elements at the top of the edition's files of that name, in the order its build has them."""
    return [e for d in RESOURCES[edition] if os.path.exists(f'{d}/{path}') for e in ET.parse(f'{d}/{path}').getroot()]


def phone_settings(edition):
    """The elements of the edition's phone screen. A setting in a later file takes the place of the one of the
    same property in an earlier file, as the build has it (seen in the settings file it writes beside the
    program)."""
    out = []
    for d in RESOURCES[edition]:
        path = f'{d}/settings/settings.xml'
        here = list(ET.parse(path).getroot()) if os.path.exists(path) else []
        places = {e.get('propertyKey'): i for i, e in enumerate(out) if e.tag == 'setting'}
        for e in here:
            if e.tag == 'setting' and e.get('propertyKey') in places:
                out[places.pop(e.get('propertyKey'))] = e
            else:
                out.append(e)
    return out


def check(edition):
    """The edition's settings, wherever they are written down, against its list."""
    print(f"\nSETTINGS: {edition}")
    order, defaults = lists[edition]
    defaults = [d.split('.')[-1] for d in defaults]
    known = {**SETTINGS, **(PREMIUM_SETTINGS if edition == PREMIUM else {})}
    right = sorted(order) == sorted(known) and len(defaults) == len(order)
    ok(right, f"{edition}'s part of Options.KEYS must be the settings this check knows, with a default each", f"{order}, {defaults}")
    if not right:
        return      # the rest would compare with a list that is wrong
    want = []       # the list, as the phone's screen must have it
    number = {}     # each setting's default, as the properties must have it
    for key, default in zip(order, defaults):
        prefix, path, first = known[key]
        values = [name for name, _ in values_of(edition, key)]
        want.append((ids[key], names.get(key), labels[edition].get(key)))
        # What is stored is a value's place in its list, so the enum must count as the list does.
        misplaced = [f'{name} = {value}' for i, (name, value) in enumerate(values_of(edition, key)) if value != i]
        ok(not misplaced, f"{ids[key]}: the values in {path} must count from 0, one by one", f"{misplaced}")
        ok(labels[edition].get(key) == [prefix + camel(v) for v in values],
           f"{ids[key]}: the labels must be {path}'s, in its order", f"{labels[edition].get(key)} against {values}")
        if key in PREMIUM_SETTINGS:
            # What Lite does, and the only value it names.
            ok(default == '0', f"{ids[key]}: the default must be the first value, 0", default)
            default = values[0]
        ok(default in values, f"{ids[key]}: the default must be one of its values", default)
        number[ids[key]] = str(values.index(default)) if default in values else None

    properties = [(p.get('id'), p.get('type'), (p.text or '').strip()) for p in merged(edition, 'properties/properties.xml')]
    declared = [p for p in properties if p[0] != MARKER]
    expected = [(k, 'number', number[k]) for k, _, _ in want]
    ok(declared == expected, "properties/properties.xml must declare them in order, each with Options.DEFAULTS' default",
       f"{declared}, not {expected}")
    ok(len(properties) == len(declared) + 1, f"and the marker, {MARKER}, once")

    phone = []
    # Whatever stands at the top, so that a setting put into a group, say, is not taken for one of the list.
    for s in phone_settings(edition):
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

    # Every declaration counts, an empty one and one inside a <strings> too: the last one read wins, so
    # an empty one after a good one leaves the label blank.
    strings = [((s.get('id') or '').strip(), (s.text or '').strip())
               for e in merged(edition, 'strings/strings.xml') for s in e.iter('string')]
    used[edition] = [i for _, title, entries in want for i in (title or []) + (entries or [])]
    if edition == LITE:     # the locked rows' too, and the list's of the designs
        used[edition] += [i for key in PREMIUM_SETTINGS for i in (names.get(key) or []) + (fixed.get(key) or [])]
        used[edition] += all_designs[lites_designs:]
    used[edition] += ROWS
    missing = [i for i in used[edition] if [bool(text) for name, text in strings if name == i] != [True]]
    ok(not missing, "every name and label must be a string, once, and not empty", f"{missing}")
    marks = [text for name, text in strings if name == 'LockedValue']
    ok(marks == [LOCKED], f"LockedValue must be '{LOCKED}', once", f"{marks}")
    second = {i: [text for name, text in strings if name == i] for i in ROWS}
    ok(second == {i: [text] for i, text in ROWS.items()}, f"the list of the designs must say {', '.join(ROWS.values())}", f"{second}")
    empty = [name for name, text in strings if not text]
    ok(not empty, "no other string may be empty either", f"{empty}")


for edition in RESOURCES:
    check(edition)

print("\nTHE TWO EDITIONS")
ok(everything[count:] == list(PREMIUM_SETTINGS),
   "after Lite's, the list must have Premium's own settings, in the order this check knows", f"{everything[count:]}")
# Lite's rows for them, by the same names, with the one value Lite uses.
for key, (prefix, path, first) in PREMIUM_SETTINGS.items():
    ok(names.get(key) == [f'Setting{prefix}'] and fixed.get(key) == [prefix + camel(first)],
       f"{ids.get(key)}: Lite's row must have its name and its first value alone", f"{names.get(key)}, {fixed.get(key)}")

# That select, or a stored value, changes none of them in Lite.
flat = re.sub(r'\s+', ' ', options)
edition = re.sub(r'\s+', ' ', code('source/Edition.mc'))
ok(all(f'(:{e}) function isPremium() as Boolean {{ return {v}; }}' in edition for e, v in (('lite', 'false'), ('premium', 'true')))
   and 'function locked(key as String) as Boolean { return !Edition.isPremium() && KEYS.indexOf(key) >= LITE; }' in flat,
   "Lite must lock every setting after its own: Options.locked, by Edition.isPremium")
ok('function offers(key as String, value as Number) as Boolean { return !locked(key) && value >= 0 && value < labels(key).size(); }' in flat
   and 'function choose(key as String, value as Number) as Boolean { if (!offers(key, value)) { return false; } Properties.setValue(' in flat
   and re.search(r'function step\(key as String\) as Boolean \{ return choose\(', flat)
   and flat.count('Properties.setValue(') == 1,
   "a locked setting must not be changed: Options.choose must refuse it first, and nothing else write one")
ok('function designs() as Array<ResourceId> { var labels = Designs.labels(); '
   'return Edition.isPremium() ? labels : labels.slice(0, Designs.LITE); }' in flat
   and flat.count('case DESIGN: return designs();') == 2,
   "Lite must have the first Designs.LITE designs, and Premium all of them: Options.designs")
ok('(:premium) function themes() as Array<ResourceId> { var labels = MoreThemes.labels(); '
   'return Edition.isPremium() ? labels : labels.slice(0, MoreThemes.SUN); }' in flat
   and flat.count('case THEME: return themes();') == 1,
   "Premium must have all the themes, and the development build as Lite those before Premium's: Options.themes")
ok('return locked(key) ? fixed : ' in flat, "a locked setting must read as its default: Options.value")
menu = re.sub(r'\s+', ' ', code('source/SettingsMenu.mc'))
ok('setValue(' not in menu and 'if (Options.step(id)) {' in menu and 'return Options.locked(key) ? Lang.format(' in menu
   and 'Rez.Strings.LockedValue' in menu, "the watch's menu must mark a locked row, and change a setting by Options.step alone")

listing = re.sub(r'\s+', ' ', code(DESIGN_LIST))
ok('setValue(' not in listing and '(design < own ? null : locked)' in listing and 'var own = Options.designs().size();' in listing
   and 'if (!_closed && Options.choose(Options.DESIGN, item.getId() as Number)) {' in listing,
   "the list of the designs must mark those that Lite does not have, and change the design by Options.choose alone")
ok('function pop() as Void { WatchUi.popView(WatchUi.SLIDE_RIGHT); }' in listing and listing.count('popView(') == 1
   and 'function leave() as Void { SettingsMenu.covered = false; pop(); }' in listing,
   "the list of the designs must go back by WatchUi.popView, in one place, which the unit tests cannot show")
nines = re.findall(r'Rez\.Drawables\.(\w+)', listing)
ok(nines == ['Nine' + i.removeprefix('Design') for i in all_designs],
   "the list of the designs must have each one's picture, in the order of Designs.labels", f"{nines}")

# What of Premium's settings Lite would carry besides those rows: their property, their phone setting,
# or another of their strings, which start with their labels' prefix.
stray = []
keys = {ids[key] for key in PREMIUM_SETTINGS if key in ids}
rows_texts = [i for prefix, _, first in PREMIUM_SETTINGS.values() for i in (f'Setting{prefix}', prefix + camel(first))]
# And the names of the values that Premium adds to a setting of both: the designs', which Lite has for its list
# alone, and the themes', which it does not have at all.
theirs_alone = [SETTINGS[key][0] + camel(v) for key, more in MORE_VALUES.items() for v in enum(*more)]
unnamed = [i for i in theirs_alone if i in all_themes]
texts = [s.text.strip() for s in merged(PREMIUM, 'strings/strings.xml') if s.get('id') in unnamed and (s.text or '').strip()]


def naming(text):
    """Whether a text has the name of a theme of Premium's in it, as a word."""
    return any(re.search(rf'\b{re.escape(name)}\b', text) for name in texts)


strings_of = tuple(prefix for prefix, _, _ in PREMIUM_SETTINGS.values()) + tuple(
    f'Setting{prefix}' for prefix, _, _ in PREMIUM_SETTINGS.values())
for path in (p for d in ('resources*', 'lite') for p in sorted(glob.glob(f'{d}/**/*.xml', recursive=True))):
    for e in ET.parse(path).getroot().iter():
        name = {'property': e.get('id'), 'setting': reference(e.get('propertyKey'), 'Properties'),
                'string': e.get('id')}.get(e.tag) or ''
        name = name.strip()
        if e.tag != 'string' and name in keys or e.tag == 'string' and (
                name.startswith(strings_of) and name not in rows_texts or name in unnamed or naming(e.text or '')):
            stray.append(f'{name} in {path}')
for path in sorted(glob.glob('source/**/*.mc', recursive=True)):
    if os.path.dirname(path) != 'source/tests':
        stray += [f'{i} in {path}' for i in rez(code(path))
                  if i.startswith(strings_of) and i not in rows_texts or i in theirs_alone and (path != DESIGNS or i in unnamed)]
        stray += [f'"{text}" in {path}' for text in re.findall(r'"([^"\n]*)"', code(path)) if naming(text)]
        if path != SHARED:
            stray += [f'"{i}" in {path}' for i in re.findall(r'"(\w+)"', code(path)) if i in keys]
ok(not stray, "Lite must have no more of Premium's settings than their rows, of its designs' names than its list's, and no theme's name", f"{stray}")

for edition in RESOURCES:
    only = rf'\(:{edition.lower()}\) const'
    fonts = re.findall(r'"(\w+)"', find(rf'{only} NAMES = \[(.*?)\]', designs, f"{edition}'s Designs.NAMES"))
    how_many = int(find(rf'{only} COUNT = (\d+);', designs, f"{edition}'s Designs.COUNT"))
    values = [camel(name) for name, _ in values_of(edition, 'DESIGN')]
    ok(fonts == values and how_many == len(values), f"design: {edition}'s Designs.NAMES and COUNT must be the enum's",
       f"{fonts}, {how_many}")

others = []
theirs = [f'{d}/{path}' for d in RESOURCES[PREMIUM]
          for path in ('properties/properties.xml', 'settings/settings.xml', 'strings/strings.xml')]
for path in (p for d in ('resources*', 'lite', 'premium') for p in glob.glob(f'{d}/**/*.xml', recursive=True)):
    if path in theirs:
        continue
    if any(e.tag in ('property', 'setting') or (e.tag == 'string' and (e.get('id') or '').strip() in used.get(PREMIUM, []) + ['LockedValue'])
           for e in ET.parse(path).getroot().iter()):
        others.append(path)
ok(not others, "no other file may declare any, or name one or its values", f"{others}")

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


def colours_of(edition):
    """The rows of the edition's Themes.COLOURS, and the names of its themes, which must be as many."""
    names_of = [name for name, _ in values_of(edition, 'THEME')]
    rows_of = [re.findall(r'0x([0-9A-F]{6})\b', row) for row in re.findall(r'\[([^\[\]]*)\]', find(
        rf'\(:{edition.lower()}\) const COLOURS = \[(.*?)\n    \]', code(THEMES), f"{edition}'s Themes.COLOURS"))]
    ok(len(rows_of) == len(names_of) and all(len(row) == 3 for row in rows_of),
       f"{edition}'s Themes.COLOURS must have two digit colours and a background for each theme",
       f"{len(rows_of)} rows for {len(names_of)} themes")
    return names_of, rows_of


lites = colours_of(LITE)[1]
themes, table = colours_of(PREMIUM)     # Lite's, then its own
ok(table[:len(lites)] == lites, "the themes of both editions must have the same colours in both", f"{lites}, {table[:len(lites)]}")
others_on_black = dict(re.findall(r'case 0x([0-9A-F]{6}): return 0x([0-9A-F]{6});', find(
    r'function onBlack\(.*?\{(.*?)\n    \}', code(THEMES), 'Themes.onBlack')))
greys = re.findall('[0-9A-F]{6}', find(
    r'function unlit\(background as Number\) as Number \{\s*return (background == 0x000000 \? 0x[0-9A-F]{6} : 0x[0-9A-F]{6});\s*\}',
    code(THEMES), 'Themes.unlit'))[1:]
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
        apart = contrast(*colours)
        if theme in CLOSER:
            ok(f'{apart:.1f}' == CLOSER[theme], f"{where}: the two digit colours must differ in brightness as CLOSER says,"
               f" {CLOSER[theme]} to 1 ({apart:.1f})")
        else:
            ok(apart >= APART, f"{where}: the two digit colours must differ in brightness, {APART:.0f} to 1 ({apart:.1f})")
        grey = greys[0 if back == '000000' else 1]
        seen, less = contrast(grey, back), contrast(grey, colours[0])
        ok(re.fullmatch('(00|55|AA|FF){3}', grey) and VISIBLE <= seen < min(against) and less >= LIT,
           f"{where}: the grey bar of am and pm, {grey}, must be a MIP screen's, seen on the background, less than the digits"
           f" ({seen:.1f}), and apart from the lit one ({less:.1f})")

print(f"\n{'ALL CONSISTENT' if not fail else f'{len(fail)} PROBLEM(S)'}\n")
sys.exit(1 if fail else 0)

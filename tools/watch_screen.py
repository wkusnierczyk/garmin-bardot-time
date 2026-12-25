"""The watch's screen as the face draws it, from the committed fonts: what tools/make-graphics.py makes
its pictures of.

screen() puts the committed glyphs (resources-<shape>-<W>x<H>/fonts/), cut out and offset as their .fnt
files say, where source/utils/Layout.mc puts them, by the committed metrics, in the colours of source/utils/Themes.mc; in always-on on black, through
the committed picture of source/Mesh.mc. Premium's designs and its settings of the stacked time are drawn too,
by premium/source/: Largest.mc's fonts, Columns.mc's places, StackedOptions.mc's colours and LargestMesh.mc's
pictures. And a 12-hour watch's time, with its am and pm bars where Marks.mc and Premium's MoreMarks.mc put them. So a picture changes with the face, and with nothing else.

Two things that the simulator does are done here too, since it is what the pictures must show. It draws a
glyph one pixel lower than the face asks for it (DROP), and with four shades from clear to solid, whatever
the font's picture has (SHADES). prove() is how these and all else here are known to be right: it runs both
editions in the simulator, at the same times and settings, and compares the two pixel by pixel (make
prove-graphics). When they agree it records, in PROOF, digests of the code on both sides: the watch's that
draws (MIRRORED) and this file's that repeats it. unproved() names what has changed since, and make check
fails on it. Needs Pillow; prove() Docker and garmin-graphics-generator too.
"""
import functools
import hashlib
import importlib.util
import inspect
import io
import json
import os
import re
import sys
import tempfile
import tokenize

from PIL import Image, ImageChops

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS)
DROP = 1
SHADES = [85 * ((v + 42) // 85) for v in range(256)]
# The simulator's own screen has 16-bit colours: 5 bits of red and blue, 6 of green. So a colour of ours is
# off by this much there at most.
SIXTEEN_BIT = 5

spec = importlib.util.spec_from_file_location('always_on', os.path.join(TOOLS, 'always-on.py'))
always_on = importlib.util.module_from_spec(spec)
spec.loader.exec_module(always_on)
fonts = always_on.fonts

# The two screens the pictures are of: the epix Pro (Gen 2) 47 mm's, round, and the Venu X1's.
ROUND, RECTANGLE = ('round', 416, 416), ('rectangle', 448, 486)
PRODUCTS = {ROUND: 'epix2pro47mm', RECTANGLE: 'venux1'}
LAYOUTS = fonts.LAYOUTS
# The places of a 12-hour watch's am and pm bars, in the order of the setting's values, by the names the wearer reads.
BARS = ('Side by side', 'One above the other', 'Under the time')
PROOF = 'tools/graphics-proof.json'
LITE, PREMIUM = always_on.LITE, always_on.PREMIUM


def source(path):
    with open(os.path.join(ROOT, path), encoding='utf-8') as f:
        return f.read()


def rgb(colour):
    return colour >> 16, colour >> 8 & 0xFF, colour & 0xFF


def themes(edition=LITE):
    """source/utils/Themes.mc's for an edition: {name: (the hours' colour, the minutes', the background)}. Premium's are
    Lite's, then its own, whose names are in premium/source/MoreThemes.mc."""
    text = source('source/utils/Themes.mc')
    names = [name for path in ('source/utils/Themes.mc', 'premium/source/MoreThemes.mc')[:1 if edition == LITE else 2]
             for name in re.findall(r'\b([A-Z]+)\b', re.sub(r'//.*', '', re.search(r'enum \{(.*?)\}', source(path), re.S).group(1)))]
    table = re.search(rf'\(:{edition.lower()}\) const COLOURS = \[(.*?)\n    \]', text, re.S)
    rows = re.findall(r'\[(0x\w{6}), (0x\w{6}), (0x\w{6})\]', table.group(1) if table else '')
    if not names or len(names) != len(rows):
        sys.exit(f'source/utils/Themes.mc: {len(names)} themes in {edition}, but {len(rows)} rows of colours')
    return {name.capitalize(): tuple(int(c, 16) for c in row) for name, row in zip(names, rows)}


def on_black():
    """source/utils/Themes.mc's onBlack: {a colour: what it is in always-on}, for those that change."""
    return {int(a, 16): int(b, 16)
            for a, b in re.findall(r'case (0x\w{6}): return (0x\w{6});', source('source/utils/Themes.mc'))}


def unlit():
    """source/utils/Themes.mc's unlit: the grey of the am or pm bar that does not hold, on black and on another."""
    return tuple(int(c, 16) for c in re.search(r'return background == 0x000000 \? (0x\w{6}) : (0x\w{6});',
                                               source('source/utils/Themes.mc')).groups())


def designs(edition=LITE):
    """source/utils/Designs.mc's for an edition, in the order of the setting's values: Premium's are Lite's, then its own."""
    return tuple(re.findall(r'"(\w+)"', re.search(rf'\(:{edition.lower()}\) const NAMES = \[(.*?)\]',
                                                  source('source/utils/Designs.mc'), re.S).group(1)))


THEMES, ALL_THEMES = themes(), themes(PREMIUM)      # Lite's, and Premium's own after them
ON_BLACK = on_black()
UNLIT = unlit()
DESIGNS, ALL_DESIGNS = designs(), designs(PREMIUM)
MORE_DESIGNS = ALL_DESIGNS[len(DESIGNS):]       # Premium's own


def installed(setting, values):
    """What a setting is on a fresh install, by its default in resources/properties."""
    default = re.search(rf'<property id="{setting}" type="number">(\d+)<', source('resources/properties/properties.xml'))
    return list(values)[int(default.group(1))]


INSTALLED = {'design': installed('design', DESIGNS), 'layout': installed('layout', LAYOUTS),
             'theme': installed('theme', THEMES)}


def descriptor(path):
    """A .fnt file's lines: [(its first word, {field: value})]."""
    lines = []
    for line in source(path).splitlines():
        kind, _, rest = line.partition(' ')
        lines.append((kind, {k: v.strip('"') for k, v in re.findall(r'(\w+)=("[^"]*"|\S*)', rest)}))
    return lines


def glyphs(path):
    """Where a font's glyphs are in its sheet and how they are offset: {digit: {field: number}}."""
    return {int(f['id']) - ord('0'): {k: int(v) for k, v in f.items()} for kind, f in descriptor(path) if kind == 'char'}


def digits(time):
    """'12:34' as four numbers."""
    return [int(c) for c in time.replace(':', '')]


def digits_12(time):
    """source/utils/TimeText.mc's digits for a 12-hour watch: '19:05' as 7:05, without the tens of its hour, and 1
    for pm."""
    hour, minute = (int(part) for part in time.split(':'))
    twelve = hour % 12 or 12
    return [twelve // 10 or fonts.NO_DIGIT, twelve % 10, minute // 10, minute % 10], hour // 12


@functools.lru_cache(maxsize=None)
def committed(size, edition):
    """{a font's name: the font}, of those an edition has for a screen; read once, since Premium has some fifty."""
    return {font.name: font for font in always_on.committed(size, edition)}


def font_of(size, design, columns, largest, bars=None):
    """The font a design is drawn in: premium/source/Largest.mc's font, or its font12 on a 12-hour watch, and in Lite
    the design's own."""
    lites = design in DESIGNS and not columns and not largest and bars in (None, BARS[0])
    table = committed(size, LITE if lites else PREMIUM)
    name = design + ('Largest' if largest else '')
    if largest and bars:
        name += '12'
    elif largest and columns and name + 'Columns' in table:
        name += 'Columns'
    return table[name]


def mesh_period(size, design, largest):
    """1 pixel of how many always-on lights: source/Mesh.mc's period, and premium/source/LargestMesh.mc's."""
    if not largest:
        return always_on.constant('PERIOD')
    longer = always_on.constant('LONGER_PERIOD', always_on.LARGEST_MESH)
    if design == always_on.densest() and always_on.given('premium.jungle', size, longer):
        return longer
    return always_on.constant('PERIOD', always_on.LARGEST_MESH)


def screen(size=ROUND, design=INSTALLED['design'], layout=INSTALLED['layout'], theme=INSTALLED['theme'],
           time='12:34', asleep=False, by_column=False, columns=False, largest=False, bars=None):
    """The screen at a time of day, 00:00 to 23:59, as an RGB image of the screen's own pixels: on a 24-hour watch, or
    with `bars`, one of BARS, on a 12-hour one with its am and pm bars there. The three before that are
    Premium's settings of the stacked time, as they are set when they are not as installed; as in the face, they
    change nothing in one line (premium/source/StackedOptions.mc)."""
    if layout != 'Stacked':
        by_column = columns = largest = False
    font = font_of(size, design, columns, largest, bars)
    hours, minutes, background = ALL_THEMES[theme]
    colours = [hours, minutes, hours, minutes] if by_column else [hours, hours, minutes, minutes]
    if asleep:
        colours, background = [ON_BLACK.get(c, c) for c in colours], 0
    image = Image.new('RGB', size[1:], rgb(background))
    with Image.open(font.path) as sheet:
        sheet = sheet.convert('L').point(SHADES)
    placed = glyphs(os.path.relpath(font.path, ROOT)[:-len('.png')] + '.fnt')
    layout = 'Columns' if columns else layout
    if bars:
        shown, half = digits_12(time)
        at = fonts.place_with_marks(layout, BARS.index(bars), size, font.m, shown, font.marks)
        grey = UNLIT[0 if background == 0 else 1]
        colours += [grey if half else colours[0], colours[0] if half else grey]
    else:
        shown = digits(time)
        at = fonts.place(layout, size, font.m, shown)
    # The small bar is the glyph after the ten digits; an hour without tens has none.
    for digit, colour, (x, y) in zip(shown + [10, 10], colours, at):
        if digit == fonts.NO_DIGIT:
            continue
        g = placed[digit]
        image.paste(rgb(colour), (x + g['xoffset'], y + g['yoffset'] + DROP),
                    sheet.crop((g['x'], g['y'], g['x'] + g['width'], g['y'] + g['height'])))
    if asleep:
        period, side, margin = mesh_period(size, design, largest), always_on.constant('SIDE'), always_on.constant('MARGIN')
        mesh = always_on.picture_of(period)
        x0, y0, x1, y1 = always_on.covered(at, font.m, shown, shown[2] * 10 + shown[3], period, side, margin,
                                          font.boxes[10] if bars else None)
        for y in range(y0, y1, side):
            for x in range(x0, x1, side):
                image.paste(mesh, (x, y), mesh)
    return image


def glass(size):
    """The part of the screen's rectangle that is on the watch, white on black: a round one's circle."""
    shape, width, height = size
    if shape != 'round':
        return Image.new('L', (width, height), 255)
    r = width / 2
    return Image.frombytes('L', (width, height), bytes(
        255 if (x + 0.5 - r) ** 2 + (y + 0.5 - r) ** 2 <= (r - 1) ** 2 else 0
        for y in range(height) for x in range(width)))


# ------------------------------------------------------------------ the proof, against the simulator

# What is run in the simulator: every design, both layouts, every theme and always-on on the round screen,
# and some of them on the rectangular one. Not at one time alone, so that every digit is compared. Lite runs what
# it can show (edition_of), and Premium the rest: its own designs and themes, its settings of the stacked time, and
# where the am and pm bars of a 12-hour watch are. Whether the watch has 12 hours or 24 is the build's (capture_files),
# not the simulator's.
SAMPLES = {
    ROUND: ({}, {'design': 'Abacus', 'time': '10:56'}, {'design': 'Notation', 'time': '07:38', 'theme': 'Ice'},
            {'design': 'Bricks', 'layout': 'Stacked', 'theme': 'Meadow', 'time': '09:27'},
            {'design': 'Cushion', 'theme': 'Paper', 'time': '08:45'},
            {'layout': 'Stacked', 'theme': 'Dusk', 'time': '12:34'},
            {'asleep': True}, {'design': 'Cushion', 'layout': 'Stacked', 'theme': 'Paper', 'time': '10:59', 'asleep': True},
            {'design': 'Bristle', 'theme': 'Paper', 'time': '12:45'},
            {'design': 'Brush', 'layout': 'Stacked', 'theme': 'Ice', 'time': '09:27', 'by_column': True},
            {'design': 'Hook', 'layout': 'Stacked', 'theme': 'Ice', 'time': '07:59', 'by_column': True, 'columns': True,
             'largest': True},
            {'design': 'Nib', 'layout': 'Stacked', 'theme': 'Meadow', 'time': '12:38', 'columns': True},
            {'design': 'Pebble', 'time': '06:18'},
            {'design': 'Pennant', 'layout': 'Stacked', 'theme': 'Dusk', 'time': '11:56', 'largest': True},
            {'design': 'Quill', 'time': '12:46'},
            {'design': 'Spanner', 'layout': 'Stacked', 'theme': 'Paper', 'time': '08:47', 'largest': True, 'asleep': True},
            {'design': 'Sway', 'theme': 'Meadow', 'time': '09:50'},
            {'design': 'Tempo', 'theme': 'Dusk', 'time': '11:43', 'asleep': True},
            {'design': 'Twig', 'layout': 'Stacked', 'theme': 'Meadow', 'time': '10:24', 'largest': True},
            {'design': 'Bricks', 'layout': 'Stacked', 'time': '07:36', 'columns': True, 'largest': True},
            {'design': 'Abacus', 'theme': 'Sun', 'time': '12:34', 'asleep': True},
            {'design': 'Bricks', 'layout': 'Stacked', 'theme': 'Leaf', 'time': '09:58'},
            {'theme': 'Ember', 'time': '07:26'},
            {'design': 'Cushion', 'layout': 'Stacked', 'theme': 'Lavender', 'time': '10:39'},
            {'time': '07:05', 'bars': BARS[0]},
            {'design': 'Cushion', 'layout': 'Stacked', 'theme': 'Paper', 'time': '19:38', 'bars': BARS[0]},
            {'design': 'Bricks', 'time': '00:42', 'bars': BARS[0], 'asleep': True},
            {'design': 'Pebble', 'theme': 'Paper', 'time': '12:59', 'bars': BARS[1]},
            {'design': 'Brush', 'layout': 'Stacked', 'theme': 'Ice', 'time': '09:27', 'by_column': True, 'bars': BARS[1]},
            {'design': 'Twig', 'layout': 'Stacked', 'theme': 'Meadow', 'time': '17:50', 'bars': BARS[2]},
            {'design': 'Quill', 'time': '23:46', 'bars': BARS[2]},
            {'layout': 'Stacked', 'time': '10:48', 'columns': True, 'largest': True, 'bars': BARS[0]},
            {'design': 'Spanner', 'layout': 'Stacked', 'theme': 'Sun', 'time': '13:22', 'largest': True, 'bars': BARS[1],
             'asleep': True},
            {'design': 'Hook', 'layout': 'Stacked', 'theme': 'Leaf', 'time': '12:20', 'columns': True, 'largest': True,
             'bars': BARS[2]}),
    RECTANGLE: ({}, {'design': 'Notation', 'layout': 'Stacked', 'theme': 'Ice', 'time': '10:26'},
                {'design': 'Bricks', 'time': '07:49', 'asleep': True},
                {'design': 'Bricks', 'layout': 'Stacked', 'time': '10:38', 'largest': True, 'asleep': True},
                {'design': 'Twig', 'layout': 'Stacked', 'theme': 'Ice', 'time': '12:56', 'columns': True, 'largest': True},
                {'layout': 'Stacked', 'time': '11:11', 'bars': BARS[0]},
                {'design': 'Bricks', 'layout': 'Stacked', 'time': '16:38', 'largest': True, 'bars': BARS[0], 'asleep': True}),
}
# Premium's settings in screen(), and the property each is stored in: 0 as installed, 1 if it is on.
STACKED = {'by_column': 'stackedColours', 'columns': 'stackedAlignment', 'largest': 'stackedSize'}


def edition_of(design=INSTALLED['design'], theme=INSTALLED['theme'], bars=None, **settings):
    """The edition a sample is run in: Lite, unless something of it is Premium's alone."""
    premium = (design not in DESIGNS or theme not in THEMES or bars not in (None, BARS[0])
               or any(settings.get(name) for name in STACKED))
    return PREMIUM if premium else LITE


def replaced(text, old, new, path):
    if text.count(old) != 1:
        sys.exit(f'{path} must have "{old}" once: update tools/watch_screen.py with it')
    return text.replace(old, new)


def capture_files(design=INSTALLED['design'], layout=INSTALLED['layout'], theme=INSTALLED['theme'],
                  time='12:34', asleep=False, bars=None, **stacked):
    """The files that differ from the repository's in the build that shows one sample: the settings'
    defaults, a clock that stands still, whether it has 12 hours or 24 and, for always-on, the scene. The drawing
    is the face's own."""
    edition = edition_of(design, theme, bars, **stacked)
    face = replaced(source('source/Face.mc'), 'return System.getClockTime();',
                    'var clock = System.getClockTime();\n        clock.hour = {};\n        clock.min = {};\n'
                    '        return clock;'.format(*(int(part) for part in time.split(':'))), 'source/Face.mc')
    face = replaced(face, 'return System.getDeviceSettings().is24Hour;', f'return {"false" if bars else "true"};',
                    'source/Face.mc')
    scene = 'LOW_POWER' if asleep else 'WOKEN'
    files = {'source/Face.mc': replaced(face, 'Scene.choose(mode, _asleep)', f'Scene.{scene}', 'source/Face.mc')}
    values = {'resources/properties/properties.xml': {
        'design': ALL_DESIGNS.index(design), 'layout': LAYOUTS.index(layout), 'theme': list(ALL_THEMES).index(theme)}}
    if edition == PREMIUM:
        values['premium/resources-base/properties/properties.xml'] = {
            **{name: int(stacked.get(setting, False)) for setting, name in STACKED.items()},
            'amPmBars': BARS.index(bars) if bars else 0}
    for path, wanted in values.items():
        files[path] = source(path)
        for name, value in wanted.items():
            files[path], n = re.subn(rf'(<property id="{name}" type="number">)\d+(<)', rf'\g<1>{value}\g<2>', files[path])
            if n != 1:
                sys.exit(f'{path} must have one property {name}: update tools/watch_screen.py with it')
    stamp = ('<resources>\n    <string id="AppVersion">0.0.0</string>\n'
             '    <string id="AppCommit">0000000</string>\n</resources>\n')
    files[f'{edition.lower()}/resources-stamp/strings/stamp.xml'] = stamp
    return files


# The watch's code that decides what is drawn for given settings and a given time, which screen() repeats, and
# the resources that say how a font and the mesh are loaded. Not the fonts and their metrics, the colours and
# the defaults: screen() reads those. Nor what the proof itself sets, the scene (Scene.mc), or what only
# carries the settings to the face (Options.mc and PropertyUtils.mc, which SettingsTest holds).
MIRRORED = ('source/Face.mc', 'source/Fonts.mc', 'source/Mesh.mc', 'source/utils/Designs.mc',
            'source/utils/Layout.mc', 'source/utils/Marks.mc', 'source/utils/Settings.mc', 'source/utils/Themes.mc',
            'source/utils/TimeText.mc', 'resources-always-on/drawables/drawables.xml',
            *(f'{fonts.directory(size)}/fonts/fonts.xml' for size in PRODUCTS),
            'premium/source/Columns.mc', 'premium/source/Largest.mc', 'premium/source/LargestMesh.mc',
            'premium/source/MoreMarks.mc',
            'premium/resources-always-on/drawables/drawables.xml',
            'premium/resources-always-on-rectangle/drawables/drawables.xml',
            *(f'premium/{fonts.directory(size)}/fonts/fonts.xml' for size in PRODUCTS))
# Of these files one function alone: the rest carries the settings, or names them for the menu.
MIRRORED_FUNCTIONS = {'premium/source/MoreDesigns.mc': 'id', 'premium/source/StackedOptions.mc': 'settings'}
# What repeats it here.
MIRROR = {f.__name__: f for f in (digits, digits_12, glyphs, font_of, mesh_period, screen, fonts.place,
                                  fonts.width_in_line, fonts.after, fonts.place_with_marks, always_on.left, always_on.covered)}


def bare(path, text):
    """The text of a Monkey C or an XML file without its comments and its white space."""
    if path.endswith('.xml'):
        return re.sub(r'\s+', ' ', re.sub(r'<!--.*?-->', '', text, flags=re.S)).replace('> <', '><').strip()
    words = re.findall(r'"(?:\\.|[^"\\])*"|//[^\n]*|/\*.*?\*/|\w+|[^\s\w]', text, re.S)
    return '\n'.join(w for w in words if not w.startswith(('//', '/*')))


def function_in(path, name):
    """The text of one of a Monkey C module's functions, by the module's indentation."""
    found = re.findall(rf'^    function {name}\(.*?^    }}$', source(path), re.M | re.S)
    if len(found) != 1:
        sys.exit(f'{path} must have one function {name}: update tools/watch_screen.py with it')
    return found[0]


def bare_python(function):
    """A function's words, without its comments and its docstring. Not for one with an f-string, which Python takes apart
    from 3.12 on: its digest would be another there."""
    skipped = (tokenize.COMMENT, tokenize.NL, tokenize.NEWLINE)
    words = tokenize.generate_tokens(io.StringIO(inspect.getsource(function)).readline)
    return '\n'.join('' if w.type in (tokenize.INDENT, tokenize.DEDENT) else w.string for w in words
                     if w.type not in skipped and not w.string.startswith('"""'))


def typesetting():
    """What the .fnt files of the compared screens say about drawing a glyph, apart from which pixels are its own
    and how large it is: the ways it occurs in any of them. A font drawn anew by the same rules says the same."""
    ways = set()
    for size in PRODUCTS:
        for font in {**committed(size, LITE), **committed(size, PREMIUM)}.values():
            lines = descriptor(os.path.relpath(font.path, ROOT)[:-len('.png')] + '.fnt')
            high = int(dict(lines)['common']['lineHeight'])
            for kind, fields in lines:
                said = {k: v for k, v in fields.items() if k not in ('face', 'size', 'x', 'y', 'scaleW', 'scaleH')}
                said.update({k: int(said[k]) - high for k in ('lineHeight', 'base', 'height') if k in said})
                if kind == 'char':
                    said.update(xadvance=int(said['xadvance']) - int(said.pop('width')))
                    if said['id'] == str(ord('0') + 10):    # the small bar, lower than the digits
                        del said['height']
                if kind == 'page':
                    said['file'] = said['file'] == f'{font.name}.png'
                ways.add(f'{kind} {sorted(said.items())}')
    return '\n'.join(sorted(ways))


def digests():
    """What the proof is of: {a source, or a function here: the digest of its code}."""
    words = {path: bare(path, source(path)) for path in MIRRORED}
    words.update({f'{name} in {path}': bare(path, function_in(path, name)) for path, name in MIRRORED_FUNCTIONS.items()})
    words.update({f'{name}() in tools/': bare_python(function) for name, function in MIRROR.items()})
    words["the fonts' .fnt files, beside their glyphs' places and sizes"] = typesetting()
    words['DROP and SHADES in tools/watch_screen.py'] = f'{DROP} {SHADES}'
    return {name: hashlib.sha256(text.encode()).hexdigest() for name, text in words.items()}


def unproved():
    """What has changed since the simulator was last seen to draw what screen() draws, or all of it."""
    try:
        proved = json.loads(source(PROOF))
    except (OSError, ValueError):
        return [f'{PROOF} cannot be read']
    now = digests()
    return sorted(name for name in {*now, *proved} if now.get(name) != proved.get(name))


def prove(image, platform=None, keep=None):
    """Whether screen() and the simulator, in the container image given, draw the same pixels; if so, it is
    recorded in PROOF, for the code as it was when this began."""
    code = digests()
    same = compare(image, platform, keep)
    if not same:
        print(f'{PROOF} stays as it was: make tools/watch_screen.py draw what the watch does.')
        return False
    if digests() != code:
        print(f'The code changed meanwhile, so {PROOF} stays as it was: run this again.')
        return False
    with open(os.path.join(ROOT, PROOF), 'w', encoding='utf-8') as f:
        f.write(json.dumps(code, indent=2) + '\n')
    print(f'Recorded in {PROOF}.')
    return True


def compare(image, platform, keep):
    """Whether every one of SAMPLES has the same pixels in the simulator."""
    from garmin_graphics_generator import shots

    class Render(shots.DeviceRender):
        """The generator finds the watch in the simulator's window by its picture. The Venu X1's is clear
        around the watch, where the window is black and the picture's hidden colour is white."""

        def __init__(self, *arguments):
            super().__init__(*arguments)
            black = Image.new('RGBA', self.render.size, (0, 0, 0, 255))
            self._render_rgb = Image.alpha_composite(black, self.render).convert('RGB')

    shots.DeviceRender = Render
    wrong = 0
    for size, samples in SAMPLES.items():
        builds = [shots.Build(str(i), f'monkey.jungle;{edition_of(**s).lower()}.jungle', capture_files(**s))
                  for i, s in enumerate(samples, 1)]
        with tempfile.TemporaryDirectory() as work:
            taken = shots.take_builds(ROOT, PRODUCTS[size], keep or os.path.join(work, 'shots'), os.path.join(work, 'run'),
                                      builds, prefix=f'{PRODUCTS[size]}-', count=1, image=image, platform=platform)
            # What the case leaves clear of the screen: its edge covers the corners, in part see-through.
            case = Render(PRODUCTS[size], os.path.join(work, 'run', shots.DEVICE_SUBDIRECTORY))
            clear = case.render.getchannel('A').crop(case.screen_box).point(lambda a: 0 if a else 255)
            mask = ImageChops.darker(clear, glass(size))
            if mask.histogram()[255] < 0.7 * size[1] * size[2]:
                sys.exit(f'{PRODUCTS[size]}: too little of the screen is clear of the case to compare')
            for sample, (shot,) in zip(samples, taken):
                with Image.open(shot.screen_path) as captured:
                    captured = captured.convert('RGB')
                drawn = screen(size, **sample)
                difference = ImageChops.difference(captured, drawn)
                differing = sum(1 for p, on in zip(difference.getdata(), mask.getdata()) if on and max(p) > SIXTEEN_BIT)
                name = ', '.join('always-on' if k == 'asleep' else k.replace('_', ' ') if v is True else str(v)
                                 for k, v in sample.items()) or 'as installed'
                print(f"  {'FAIL' if differing else 'OK  '}  {PRODUCTS[size]}, {edition_of(**sample)}: {name}: "
                      + (f'{differing} pixels differ' if differing else 'the same pixels'))
                wrong += bool(differing)
    return not wrong


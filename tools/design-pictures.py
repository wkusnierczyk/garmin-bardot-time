#!/usr/bin/env python3
"""Draw the pictures of the designs: a 9 in each, for the list on the watch (source/DesignList.mc, #39).

Both editions list all the designs, so all of them are in both builds. For each screen in PICTURES,
resources-<shape>-<W>x<H>/drawables/ gets

  nine_<design>.png    the 9, white on black
  drawables.xml        the pictures, as bitmaps Nine<Design>

and SMALL's directory the same, for the products whose menu has a lower box than the rest of their screen;
monkey.jungle gives it to them.

The digits are design/geometry.json's, drawn as the fonts are, by tools/make-fonts.py: every part's box on
whole pixels, and the smoothed edges averaged from 16 x 16 samples. All of a screen's pictures are one size,
with a digit of one height in the middle.

  - The size is what the menu gives an icon: at most the smallest box of the screen's products
    (simulator.json's icons in the SDK's device definitions), since a menu cuts what is outside. --check
    compares them where --devices has the definitions, and says so where it has not (CI).
  - Black is drawn, not left clear: some watches' menus are white, and a white 9 would not show there.
  - The build takes the last bitmap of an id that it reads, without a word. So no other resource file, of
    either edition or of the development build, may declare one of these ids.
  - The smoothed edges are in 16 greys, black and white among them, and on a MIP screen, one that monkey.jungle
    leaves (:amoled) out for, in the 4 that its 64 colours have. drawables.xml names them as the bitmaps' palette,
    which makes the program smaller and changes no pixel: monkeyc would take 256.
  - The files are RGB, though they are grey: monkeyc takes a PNG with one channel of grey for linear light, and
    brightens its greys, 55 to AA (seen in the simulator, SDK 9.3.0).

Usage:
  tools/design-pictures.py                            draw them
  tools/design-pictures.py --check [--devices DIR]    compare the committed ones with what would be drawn,
                                                      pixel by pixel, and their sizes with the boxes

Needs Pillow, the version the Makefile names, as tools/make-fonts.py does.
"""
import argparse
import glob
import importlib.util
import json
import os
import re
import sys
import xml.etree.ElementTree as ET

from PIL import Image

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS)

spec = importlib.util.spec_from_file_location('make_fonts', os.path.join(TOOLS, 'make-fonts.py'))
fonts = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fonts)

# For each screen, a picture's width and height, and the digit's height, in pixels.
PICTURES = {
    ('round', 260, 260): (40, 50, 44),
    ('round', 280, 280): (40, 54, 48),
    ('round', 360, 360): (60, 80, 68),
    ('round', 390, 390): (60, 78, 68),
    ('round', 416, 416): (60, 80, 70),
    ('round', 454, 454): (60, 86, 74),
    ('round', 466, 466): (76, 96, 84),
    ('rectangle', 320, 360): (52, 78, 64),
    ('rectangle', 448, 486): (74, 104, 88),
}
# The Instinct 3 AMOLED's box is 30 px high. The directory, and the size as above.
SMALL = ('resources-design-pictures-small', (30, 30, 28))
NINE = 9
GREYS, MIP_GREYS = 16, 4
NOTE = '<!-- Written by tools/design-pictures.py (make design-pictures): do not edit. -->'


def palette(greys):
    """That many greys, evenly from black to white."""
    return [i * 0xFF // (greys - 1) for i in range(greys)]


def picture(slug, design, size, greys):
    """The design's 9."""
    width, height, high = size
    _, digits, metrics, _, _ = fonts.measure(design, fonts.DESIGNS[slug], high / fonts.HIGH)
    wide = metrics[fonts.WIDTHS + NINE]
    if wide > width or high > height:
        sys.exit(f'{slug}: a 9 of {wide} x {high} px does not fit a picture of {width} x {height}')
    image = Image.new('L', (width, height), 0)
    image.paste(fonts.coverage(digits[NINE], wide, high), ((width - wide) // 2, (height - high) // 2))
    levels = palette(greys)
    return image.point([min(levels, key=lambda level: abs(level - v)) for v in range(256)]).convert('RGB')


def jungle():
    """monkey.jungle's lines, without its comments."""
    with open(os.path.join(ROOT, 'monkey.jungle'), encoding='utf-8') as f:
        return [line.split('#', 1)[0].strip() for line in f]


def mip_screens():
    found = {re.match(r'([\w-]+)\.excludeAnnotations\s*=.*\bamoled$', line) for line in jungle()}
    return {m.group(1) for m in found if m}


def small_products():
    found = [re.match(rf'(\w+)\.resourcePath\s*=.*;{re.escape(SMALL[0])}$', line) for line in jungle()]
    return {m.group(1) for m in found if m}


def drawn(designs):
    """What each directory holds: {directory: {file name: text or image}}."""
    mip = mip_screens()
    out = {}
    homes = [(fonts.directory(s), size, MIP_GREYS if '{}-{}x{}'.format(*s) in mip else GREYS) for s, size in PICTURES.items()]
    for home, size, greys in homes + [(*SMALL, GREYS)]:
        files = {f'nine_{slug}.png': picture(slug, design, size, greys) for slug, design in designs.items()}
        # Compressed, which loses nothing: as they are they would double the size of Lite's program.
        colours = ''.join(f'<color>{level:02X}{level:02X}{level:02X}</color>' for level in palette(greys))
        files['drawables.xml'] = '<drawables>\n    ' + NOTE + '\n' + ''.join(
            f'    <bitmap id="Nine{fonts.font_id(slug)}" filename="nine_{slug}.png" dithering="none" compress="true">\n'
            f'        <palette disableTransparency="true">{colours}</palette>\n    </bitmap>\n'
            for slug in designs) + '</drawables>\n'
        out[os.path.join(home, 'drawables')] = files
    return out


def others(wanted):
    """Every file in a resource directory of either edition, or of the development build, but the wanted ones."""
    for path in sorted(p for edition in ('', 'lite', 'premium', 'dev')
                       for p in glob.glob(os.path.join(ROOT, edition, 'resources*', '**', '*'), recursive=True)):
        home, name = os.path.split(os.path.relpath(path, ROOT))
        if os.path.isfile(path) and name not in wanted.get(home, {}):
            yield path, name


def declared_again(wanted, designs):
    """The other files that declare a bitmap, or anything else, of one of these ids: [(path, why)]."""
    ids = {f'Nine{fonts.font_id(slug)}' for slug in designs}
    out = []
    for path, name in others(wanted):
        if name.lower().endswith('.xml'):
            try:
                found = {(e.get('id') or '').strip() for e in ET.parse(path).getroot().iter()} & ids
            except ET.ParseError:
                out.append((path, 'cannot be read as XML'))
                continue
            if found:
                out.append((path, f"declares {', '.join(sorted(found))}, and a build could take that one"))
    return out


def strays(wanted):
    """Every picture of a 9, and every file of this tool's, that a build could take besides the wanted ones."""
    out = []
    for path, name in others(wanted):
        if name.startswith('nine_') and name.endswith('.png'):
            out.append(path)
        elif name.endswith('.xml'):
            with open(path, encoding='utf-8', errors='replace') as f:
                if NOTE in f.read():
                    out.append(path)
    return out


def menu(definition):
    """The first menu2 in a device's simulator.json."""
    if isinstance(definition, dict):
        if 'menu2' in definition:
            return definition['menu2']
        definition = list(definition.values())
    if isinstance(definition, list):
        return next((m for m in map(menu, definition) if m), None)
    return None


def boxes(devices):
    """The products whose menu has a smaller box for an icon than their picture: [what is wrong]."""
    with open(os.path.join(ROOT, 'manifest.xml'), encoding='utf-8') as f:
        products = re.findall(r'<iq:product\s+id="(\w+)"', f.read())
    small, wrong, seen = small_products(), [], 0
    for product in products:
        paths = [os.path.join(devices, product, name) for name in ('simulator.json', 'compiler.json')]
        if not all(map(os.path.exists, paths)):
            continue
        with open(paths[0], encoding='utf-8') as f:
            box = menu(json.load(f))['items']['icons']['leftLocation']
        with open(paths[1], encoding='utf-8') as f:
            shape, across, down = re.fullmatch(r'(\w+)-(\d+)x(\d+)', json.load(f)['deviceFamily']).groups()
        width, height, _ = SMALL[1] if product in small else PICTURES[shape, int(across), int(down)]
        seen += 1
        if width > box['width'] or height > box['height']:
            wrong.append(f"{product}: a picture of {width} x {height} px, and the menu's box is {box['width']} x {box['height']}")
    unknown = small - set(products)
    wrong += [f'{SMALL[0]} is given to {p}, no product of manifest.xml' for p in sorted(unknown)]
    if not small:
        wrong.append(f'monkey.jungle gives {SMALL[0]} to no product')
    return wrong, seen, len(products)


def main():
    parser = argparse.ArgumentParser(description='Draw a 9 in each design, for the list of the designs on the watch.')
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--devices', help="the SDK's device definitions")
    arguments = parser.parse_args()
    if set(PICTURES) != set(fonts.SCREENS):
        sys.exit("tools/design-pictures.py: PICTURES must have the screens of tools/make-fonts.py's SCREENS")
    with open(fonts.GEOMETRY, encoding='utf-8') as f:
        geometry = json.load(f)
    if list(geometry['designs']) != list(fonts.DESIGNS):
        sys.exit('design/geometry.json has other designs than DESIGNS in tools/make-fonts.py')
    changed = fonts.stale(geometry)
    if changed:
        sys.exit(f"design/geometry.json is older than what it was exported from: {', '.join(changed)}")
    wanted = drawn(geometry['designs'])
    wrong = 0
    for home, files in wanted.items():
        bad = [name for name, content in files.items() if not fonts.same(os.path.join(ROOT, home, name), content)]
        if arguments.check:
            for name in bad:
                print(f'  FAIL  {home}/{name} must be what tools/design-pictures.py draws')
            wrong += len(bad)
            if not bad:
                print(f'  OK    {home}: {len(files)} files')
            continue
        os.makedirs(os.path.join(ROOT, home), exist_ok=True)
        for name in bad:
            path = os.path.join(ROOT, home, name)
            if isinstance(files[name], str):
                with open(path, 'w', encoding='utf-8') as f:
                    f.write(files[name])
            else:
                files[name].save(path, optimize=True)
        print(f'  {home}: {len(files)} files, {len(bad)} written')
    for path in strays(wanted):
        if arguments.check:
            print(f'  FAIL  {os.path.relpath(path, ROOT)} is no picture of this tool\'s, and a build could take it')
            wrong += 1
        else:
            os.remove(path)
            print(f'  {os.path.relpath(path, ROOT)} removed')
    for path, why in declared_again(wanted, geometry['designs']):
        print(f'  FAIL  {os.path.relpath(path, ROOT)} {why}; change it by hand')
        wrong += 1
    if wrong and not arguments.check:
        sys.exit(f'\n{wrong} PROBLEM(S)\n')
    if arguments.check:
        if arguments.devices and os.path.isdir(arguments.devices):
            small, seen, count = boxes(arguments.devices)
            for text in small:
                print(f'  FAIL  {text}')
            wrong += len(small)
            if not small:
                print(f"  OK    the pictures fit the menus' boxes of {seen} of {count} products")
        else:
            print("  --    no device definitions here: the menus' boxes are not compared")
        if wrong:
            sys.exit(f'\n{wrong} PROBLEM(S): run make design-pictures\n')


if __name__ == '__main__':
    main()

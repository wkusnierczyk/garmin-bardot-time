#!/usr/bin/env python3
"""Export the digits' geometry from the mock, for the font tool.

The mock (design/mock/index.html) is the reference for how a design draws its digits. This runs
it in headless Chrome with tools/export-geometry.js added to its script, and writes what that
returns to design/geometry.json: for each design in DESIGNS, every digit's bar and dots as
closed polygons in design units (a digit is 92 high), placed and leaned as the mock draws them,
each with its role (bar, or dot with its row and side), and the digit's width.

tools/make-fonts.py draws the fonts from that file alone, so the fonts can be checked
(make check-fonts) without Chrome. Run this, then make fonts, whenever a design in DESIGNS, the
mock's drawing, or the list changes. The file records the SHA-256 of what it was exported from
(the mock, this exporter and its script, each design's saved settings), and make-fonts.py
refuses to draw or pass a check while any of them differs: the export is then stale.

Usage:
  tools/export-geometry.py            write design/geometry.json
  tools/export-geometry.py --check    compare it with a fresh export

Needs Google Chrome (CHROME names another binary). Its canvas measures the ink the mock spaces
dots by, so another Chrome may move a dot by a hundredth of a unit: --check says so, it is not
part of make check.
"""
import hashlib
import html
import json
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
MOCK = os.path.join(ROOT, 'design', 'mock', 'index.html')
SCRIPT = os.path.join(ROOT, 'tools', 'export-geometry.js')
SETTINGS = os.path.join(ROOT, 'design', 'settings')
OUT = os.path.join(ROOT, 'design', 'geometry.json')
# The designs exported, by the edition that draws them, each in the order of the setting's values: Lite's
# five (issue #17), which Premium has too, and Premium's own (issue #31). tools/make-fonts.py has the same.
LITE = ('abacus', 'notation', 'bricks', 'cushion', 'hourglass')
PREMIUM = ('bristle', 'brush', 'hook', 'nib', 'pebble', 'pennant', 'quill', 'spanner', 'sway', 'tempo', 'twig')
DESIGNS = LITE + PREMIUM
CHROME = os.environ.get('CHROME', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')


def export():
    designs = {}
    for slug in DESIGNS:
        with open(os.path.join(SETTINGS, f'{slug}.json'), encoding='utf-8') as f:
            designs[slug] = json.load(f)
    with open(MOCK, encoding='utf-8') as f:
        page = f.read()
    with open(SCRIPT, encoding='utf-8') as f:
        code = f.read().replace('__DESIGNS__', json.dumps(designs))
    # The mock's script is one block, {...}, closed just before </script>: the export runs last,
    # in its scope.
    end = page.rindex('}\n</script>')
    page = page[:end] + code + '\n' + page[end:]
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, 'mock-export.html')
        with open(path, 'w', encoding='utf-8') as f:
            f.write(page)
        dom = subprocess.run([CHROME, '--headless=new', '--disable-gpu', '--allow-file-access-from-files',
                              '--virtual-time-budget=60000', '--dump-dom', f'file://{path}'],
                             capture_output=True, text=True, timeout=300, check=False).stdout
    match = re.search(r'<pre id="export">(.*?)</pre>', dom, re.S)
    if not match:
        sys.exit('The mock wrote no export; the end of its page:\n' + dom[-2000:])
    return json.loads(html.unescape(match.group(1)))


def fingerprints():
    """{path from the root: SHA-256} of every file the export is made from."""
    paths = [MOCK, SCRIPT, os.path.abspath(__file__)] + [os.path.join(SETTINGS, f'{slug}.json') for slug in DESIGNS]
    out = {}
    for path in paths:
        with open(path, 'rb') as f:
            out[os.path.relpath(path, ROOT)] = hashlib.sha256(f.read()).hexdigest()
    return out


def text(geometry):
    """The file: one line per element, so that a change to a design shows as the lines it moves."""
    lines = ['{', f'  "HH": {geometry["HH"]},', '  "sources": {']
    sources = list(fingerprints().items())
    for i, (path, digest) in enumerate(sources):
        lines.append(f'    {json.dumps(path)}: {json.dumps(digest)}' + (',' if i < len(sources) - 1 else ''))
    lines += ['  },', '  "designs": {']
    slugs = list(geometry['designs'])
    for i, slug in enumerate(slugs):
        design = geometry['designs'][slug]
        lines.append(f'    {json.dumps(slug)}: {{')
        lines.append(f'      "name": {json.dumps(design["name"])},')
        lines.append(f'      "settings": {json.dumps(design["settings"], separators=(",", ":"))},')
        lines.append('      "digits": [')
        for j, digit in enumerate(design['digits']):
            lines.append(f'        {{"digit": {digit["digit"]}, "width": {digit["width"]}, "elements": [')
            for k, element in enumerate(digit['elements']):
                comma = ',' if k < len(digit['elements']) - 1 else ''
                lines.append('          ' + json.dumps(element, separators=(',', ':')) + comma)
            lines.append('        ]}' + (',' if j < len(design['digits']) - 1 else ''))
        lines.append('      ]')
        lines.append('    }' + (',' if i < len(slugs) - 1 else ''))
    lines += ['  }', '}']
    return '\n'.join(lines) + '\n'


def main(arguments):
    if arguments not in ([], ['--check']):
        sys.exit(__doc__)
    content = text(export())
    if arguments:
        with open(OUT, encoding='utf-8') as f:
            if f.read() != content:
                sys.exit(f'{os.path.relpath(OUT, ROOT)} is not what the mock exports: run tools/export-geometry.py')
        print(f'  OK    {os.path.relpath(OUT, ROOT)}')
        return
    with open(OUT, 'w', encoding='utf-8') as f:
        f.write(content)
    print(f'  {os.path.relpath(OUT, ROOT)}: {len(DESIGNS)} designs')


if __name__ == '__main__':
    main(sys.argv[1:])

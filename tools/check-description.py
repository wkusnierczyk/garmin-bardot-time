#!/usr/bin/env python3
"""Check the store listing's description, store/lite/description.txt, against the store and the face.

  - it is there, and within the 4,000 characters the store takes;
  - it has none of the symbols that the store refuses as emoji;
  - it names every design, layout setting and theme that Lite has, by the names in resources/strings;
  - it says that the face asks for no permissions only while manifest.xml asks for none.

The listing's pictures are checked by tools/make-graphics.py. Pure Python, no SDK.
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DESCRIPTION, LIMIT = 'store/lite/description.txt', 4000
UNNAMED = 'Stacked'     # the description says what it is instead: the hours above the minutes


def read(path):
    with open(os.path.join(ROOT, path), encoding='utf-8') as f:
        return f.read()


def problems(text, strings, manifest):
    """What is wrong with the description, one line each."""
    out = []
    if not text.strip():
        out.append('it is empty')
    if len(text) > LIMIT:
        out.append(f'it has {len(text)} characters, over {LIMIT}')
    symbols = sorted({c for c in text if 0x2190 <= ord(c) <= 0x2BFF or ord(c) >= 0x1F000})
    if symbols:
        out.append(f"the store refuses such symbols: {' '.join(symbols)}")
    names = re.findall(r'<string id="(?:Setting)?(?:Design|Theme|Layout)\w*">([^<]+)<', strings)
    if not names:
        out.append('no names of the settings found in resources/strings/strings.xml')
    out += [f'it does not name {name}' for name in names if name != UNNAMED
            and not re.search(rf'\b{re.escape(name)}\b', text, re.I)]
    if 'asks for no permissions' in text and re.search(r'<iq:uses-permission\b', manifest):
        out.append('it says the face asks for no permissions, but manifest.xml asks for some')
    return out


def main():
    try:
        text = read(DESCRIPTION)
    except OSError:
        sys.exit(f'  FAIL  {DESCRIPTION} is missing')
    wrong = problems(text, read('resources/strings/strings.xml'), read('manifest.xml'))
    for line in wrong:
        print(f'  FAIL  {DESCRIPTION}: {line}')
    if wrong:
        sys.exit(1)
    print(f'  OK    {DESCRIPTION}, {len(text)} of {LIMIT} characters')


if __name__ == '__main__':
    main()

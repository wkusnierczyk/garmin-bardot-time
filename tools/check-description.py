#!/usr/bin/env python3
"""Check the store listings' descriptions, store/lite/description.txt and store/premium/description.txt, against the
store and the face. Each must:

  - be there, and be within the 4,000 characters the store takes;
  - have none of the symbols that the store refuses as emoji;
  - name every design, layout setting and theme that its edition has, by the names in the strings, and Premium's its own
    settings, of the stacked time and of a 12-hour watch's am and pm bars, and their values too;
  - have, in Premium's, a line for each of the designs that only it has, "- Twig: ...": another line may name one too;
  - say as many designs of Premium's own as there are, and Premium's how many it has in all;
  - say that the face asks for no permissions only while its manifest asks for none.

The listings' pictures are checked by tools/make-graphics.py. Pure Python, no SDK.
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIMIT = 4000
# Edition to its description, its manifest, and the strings it has: Premium's are laid over Lite's.
STRINGS = 'resources/strings/strings.xml'
EDITIONS = {
    'lite': ('store/lite/description.txt', 'manifest.xml', (STRINGS,)),
    'premium': ('store/premium/description.txt', 'manifest-premium.xml',
                (STRINGS, 'premium/resources-base/strings/strings.xml')),
}
DESIGNS = 'source/utils/Designs.mc'
UNNAMED = {'lite': ('Stacked',), 'premium': ()}     # Lite's says what it is instead: the hours above the minutes
WORDS = ('no', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve',
         'thirteen', 'fourteen', 'fifteen', 'sixteen')


def read(path):
    with open(os.path.join(ROOT, path), encoding='utf-8') as f:
        return f.read()


def designs(edition, source):
    """The ids of an edition's designs, by source/utils/Designs.mc: Lite's strings may name Premium's too."""
    found = re.search(rf'\(:{edition}\) const NAMES = \[(.*?)\]', source, re.S)
    return re.findall(r'"(\w+)"', found.group(1)) if found else []


def names(edition, strings, source):
    """What the description must name, as the wearer reads them: the edition's designs, and its settings and their values."""
    texts = dict(re.findall(r'<string id="(\w+)">([^<]+)<', strings))
    settings = r'(Setting)?(Theme|Layout)\w*' if edition == 'lite' else r'(Setting)?(Theme|Layout|Stacked|AmPmBars)\w*'
    return ([texts.get(f'Design{name}', name) for name in designs(edition, source)],
            [text for name, text in texts.items() if name == 'SettingDesign' or re.fullmatch(settings, name)])


def problems(edition, text, strings, source, manifest):
    """What is wrong with an edition's description, one line each."""
    out = []
    if not text.strip():
        out.append('it is empty')
    if len(text) > LIMIT:
        out.append(f'it has {len(text)} characters, over {LIMIT}')
    symbols = sorted({c for c in text if 0x2190 <= ord(c) <= 0x2BFF or ord(c) >= 0x1F000})
    if symbols:
        out.append(f"the store refuses such symbols: {' '.join(symbols)}")
    lite, all_ = (len(designs(e, source)) for e in EDITIONS)
    if not 0 < lite < all_:
        out.append(f'no designs of both editions found in {DESIGNS}')
    else:
        named, set_by = names(edition, strings, source)
        # A design by its capital too: "a brush running dry" does not name Brush.
        for wanted, case in ((named, 0), (set_by, re.I)):
            out += [f'it does not name {name}' for name in wanted if name not in UNNAMED[edition]
                    and not re.search(rf'\b{re.escape(name)}\b', text, case)]
        if edition == 'premium':
            out += [f'it has no line "- {name}: ..."' for name in named[lite:]
                    if not re.search(rf'^- {re.escape(name)}: \S', text, re.M)]
        counts = [f'{WORDS[all_ - lite]} more designs'] + [f'{all_} designs'] * (edition == 'premium')
        out += [f'it must say "{count}"' for count in counts if count not in text]
    if 'asks for no permissions' in text and re.search(r'<iq:uses-permission\b', manifest):
        out.append(f'it says the face asks for no permissions, but {EDITIONS[edition][1]} asks for some')
    return out


def main():
    failed = False
    for edition, (path, manifest, strings) in EDITIONS.items():
        try:
            text = read(path)
        except OSError:
            print(f'  FAIL  {path} is missing')
            failed = True
            continue
        wrong = problems(edition, text, '\n'.join(map(read, strings)), read(DESIGNS), read(manifest))
        for line in wrong:
            print(f'  FAIL  {path}: {line}')
        if not wrong:
            print(f'  OK    {path}, {len(text)} of {LIMIT} characters')
        failed = failed or bool(wrong)
    if failed:
        sys.exit(1)


if __name__ == '__main__':
    main()

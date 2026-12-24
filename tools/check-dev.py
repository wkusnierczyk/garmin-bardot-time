#!/usr/bin/env python3
"""Check that nothing of the development build is in a store build.

The development build (dev.jungle, dev/) is both editions with a switch between them, and what
measures the face. None of it may reach the Lite or the Premium app, in code, text or name.

    tools/check-dev.py                              (make check-dev, part of make check)
    tools/check-dev.py --root DIR                   the same for another tree (tools/test-check-dev.py)
    tools/check-dev.py --builds DIR <product>...    (make check-store) the builds in DIR too,
                                                    <edition>-<product>.prg for lite, premium and dev

What it holds:

  - the jungles: each leaves out exactly the annotations it must, since one lost or swapped builds the
    wrong edition without a word; the store builds' name no path under dev/, and dev.jungle has
    its two directories;
  - the names: dev/source declares exactly what NAMES lists, and Edition, which stands in for
    the store builds'; no file a store build compiles names one of them, the switch's property, or
    the development build's name, declares anything (:dev), or writes to the
    log. The lists are here, not read from
    dev/, so that code moved from there into the shared sources is still known for what it is;
  - what the development build leaves out of the shared code, marked (:store): Edition alone, and tests;
  - the builds, with --builds: a store build has none of the texts of dev/, its own name among them, but
    for those SHARED lists. The development build must have every one, or the search would prove nothing.

make check-lite and make check-premium prove the rest: the store builds are the same, byte for byte,
with every file of the development build deleted. Pure Python, no SDK.
"""
import argparse
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# What each jungle leaves out on its base line. monkey.jungle's own are per screen, (:amoled) alone.
EXCLUDED = {'lite.jungle': ['premium'], 'premium.jungle': ['lite'], 'dev.jungle': ['lite', 'store']}
STORE_JUNGLES = ('monkey.jungle', 'lite.jungle', 'premium.jungle')
# The one name of dev/source without the prefix, and the only shared file it replaces.
REPLACED = {'Edition': 'source/Edition.mc'}
# What dev/source declares besides, the switch's property, and the build's name: a new one is added here.
NAMES = {'Dev', 'DevAbout', 'DevAboutView', 'DevAgainDelegate', 'DevApp', 'DevFace', 'DevMenu', 'DevMenuDelegate',
         'DevPages', 'DevPagesDelegate'}
PROPERTIES = {'devPremium'}
NAME = {'BarDot Dev'}
# The texts of dev/source that a store build has too: Premium is in its name, and marks the locked rows.
SHARED = {'Premium'}
# Shorter texts than this may be in any build for reasons of their own ("an hour").
SHORTEST = 6

fail = []


def ok(cond, msg, detail=''):
    print(f"  {'OK  ' if cond else 'FAIL'}  {msg}" + ('' if cond or not detail else f": {detail}"))
    if not cond:
        fail.append(msg)


def read(path):
    with open(path, encoding='utf-8') as f:
        return f.read()


def assignments(jungle):
    """(qualifier, property, values) for each line of a jungle, without comments and $(...)."""
    out = []
    for line in read(jungle).splitlines():
        found = re.match(r'\s*([\w-]+)\.(\w+)\s*=(.*)', line.split('#', 1)[0])
        if found:
            values = [v.strip() for v in found.group(3).split(';')]
            out.append((found.group(1), found.group(2), [v for v in values if v and not v.startswith('$(')]))
    return out


def code(path, strings=True):
    """A source file without its comments, and without its texts too unless `strings`."""
    text = re.sub(r'"(?:[^"\\\n]|\\.)*"|/\*.*?\*/|//[^\n]*',
                  lambda m: m.group(0) if strings and m.group(0)[0] == '"' else ('""' if m.group(0)[0] == '"' else ' '),
                  read(path), flags=re.S)
    return text


def xml(path):
    return re.sub(r'<!--.*?-->', '', read(path), flags=re.S)


def files(*patterns):
    return sorted(p for pattern in patterns for p in glob.glob(pattern, recursive=True) if os.path.isfile(p))


def is_test(path):
    return 'tests' in path.split('/')


parser = argparse.ArgumentParser(description='Check that nothing of the development build is in a store build.')
parser.add_argument('--root', default=ROOT)
parser.add_argument('--builds')
parser.add_argument('products', nargs='*')
arguments = parser.parse_args()
if bool(arguments.builds) != bool(arguments.products):
    parser.error('--builds DIR and the products go together')
builds = arguments.builds and os.path.abspath(arguments.builds)
os.chdir(arguments.root)

print("\nJUNGLES")
for jungle, want in EXCLUDED.items():
    got = [(q, v) for q, p, v in assignments(jungle) if p == 'excludeAnnotations']
    ok(got == [('base', want)], f"{jungle} must leave out ({', '.join(':' + w for w in want)}), once, for every product", f"{got}")
got = {(q == 'base', *v) for q, p, v in assignments('monkey.jungle') if p == 'excludeAnnotations'}
ok(got <= {(False, 'amoled')}, "monkey.jungle must leave out nothing but (:amoled), by screen", f"{got}")
for jungle in STORE_JUNGLES:
    named = [v for _, _, values in assignments(jungle) for v in values if os.path.normpath(v).split('/')[0] in ('dev', '.', '..')]
    ok(not named, f"{jungle} must name no path of the development build's", f"{named}")
paths = {p: v for q, p, v in assignments('dev.jungle') if q == 'base'}
ok('dev/source' in paths.get('sourcePath', []) and 'dev/resources-base' in paths.get('resourcePath', []),
   "dev.jungle must have dev/source and dev/resources-base", f"{paths}")

print("\nSOURCES")
own = [p for p in files('dev/source/**/*.mc') if not is_test(p)]
declared = {name: p for p in own for name in re.findall(r'^(?:\([^)]*\)\s*)?(?:class|module|function|const|var)\s+(\w+)',
                                                        code(p, False), re.M)}
want = NAMES | set(REPLACED)
ok(set(declared) == want, "dev/source must declare what this check's NAMES lists, and Edition",
   f"not listed {sorted(set(declared) - want)}, not there {sorted(want - set(declared))}")
properties = {i for p in files('dev/resources-base/**/*.xml') for i in re.findall(r'<property\s+id="(\w+)"', xml(p))}
texts = {t for p in files('dev/resources-base/**/*.xml') for t in re.findall(r'<string\s+id="\w+"\s*>([^<]+)<', xml(p))}
ok(properties == PROPERTIES and texts == NAME, "dev/resources-base must have the switch's property and the build's name, as listed",
   f"{sorted(properties)}, {sorted(texts)}")
names = NAMES | PROPERTIES
# monkeyc reads every resources*/ at the top by itself.
compiled = files('source/**/*.mc', 'premium/source/**/*.mc', 'resources*/**/*.xml', 'premium/resources*/**/*.xml')
ok(len(compiled) > 20, "the store builds' files must be found", f"{compiled}")
found, stores = [], []
for path in compiled:
    text = code(path, False) if path.endswith('.mc') else xml(path)
    found += [f'{n} in {path}' for n in sorted(names) if re.search(rf'\b{n}\b', text)]
    if not is_test(path):       # a test build is nobody's app
        whole = code(path) if path.endswith('.mc') else text
        if re.search(r'\bSystem\s*\.\s*(print|println|error)\b', text):
            found.append(f'a line for the log in {path}')
        found += [f'"{t}" in {path}' for t in sorted(NAME | PROPERTIES) if t in whole]
    annotations = set(re.findall(r':(\w+)', ' '.join(re.findall(r'^\s*\((:[^)]*)\)', text, re.M)))) if path.endswith('.mc') else set()
    if 'dev' in annotations:
        found.append(f'(:dev) in {path}')
    if 'store' in annotations and not is_test(path):
        stores.append(path)
ok(not found, f"no file a store build compiles may have the development build's {', '.join(sorted(names | NAME))}", f"{found}")
ok(stores == sorted(REPLACED.values()), f"{', '.join(REPLACED.values())} alone may be left to the store builds, (:store)", f"{stores}")

if builds:
    print("\nBUILDS")
    for path in own:
        texts |= {t for t in re.findall(r'"((?:[^"\\\n]|\\.)*)"', code(path)) if len(t) >= SHORTEST}
    # The property's key is one of them.
    texts -= SHARED
    ok(len(texts) >= 10, "dev/ must have texts to look for", f"{sorted(texts)}")
    print(f"        looking for {len(texts)}: " + ', '.join(repr(t) for t in sorted(texts)))
    for product in arguments.products:
        for edition in ('dev', 'lite', 'premium'):
            path = os.path.join(builds, f'{edition}-{product}.prg')
            if not os.path.isfile(path):
                ok(False, f"{edition}-{product}.prg must be there")
                continue
            with open(path, 'rb') as f:
                binary = f.read()
            has = {t for t in texts if t.encode() in binary}
            if edition == 'dev':
                ok(has == texts, f"{edition}-{product}.prg must have every one", f"without {sorted(texts - has)}")
            else:
                ok(not has, f"{edition}-{product}.prg must have none", f"{sorted(has)}")

print(f"\n{'ALL CONSISTENT' if not fail else f'{len(fail)} PROBLEM(S)'}\n")
sys.exit(1 if fail else 0)

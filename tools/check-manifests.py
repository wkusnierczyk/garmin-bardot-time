#!/usr/bin/env python3
"""Verify the three manifests agree on everything they are meant to share, and the jungles with them.

manifest.xml is Lite's, manifest-premium.xml is Premium's, and manifest-dev.xml the development
build's. Each jungle names one, because
monkeyc will not set project.manifest twice in one build, so the product list -- and the
permissions, languages, API level, entry point and launcher icon with it -- exists three times. This
is the check that the copies have not drifted: a product added to one and not the other would
ship one edition to a watch the other does not support, and nothing else would notice. From
Matrix Time's (wkusnierczyk/garmin-matrix-time#135), with the ids pinned as Catpaw Time pins them.

  - the application id must be the build's own, pinned in IDS: it is what makes Premium a
    separate app in the store and on the watch rather than an update of Lite. Two ids that
    merely differ could still be swapped, and an upload of Premium's bundle under Lite's id
    publishes the paid edition free (wkusnierczyk/garmin-heartrate-time#127);
  - the entry point must be App in both editions and DevApp in the development build;
  - the version may differ: each edition gets a new one on its own terms. The
    development build has the later of the two, since its About page shows it;
  - nothing else may. The name is @Strings.AppName in all, and Premium's own name comes from
    premium/resources-base/strings/strings.xml, not from the manifest, as the development build's
    does from dev/resources-base/.

Each edition jungle must name its own manifest and no other, and any other jungle none. And for the
same reason, that two jungles with a manifest cannot be layered, dev.jungle repeats what
premium.jungle gives each screen: the lines must be the same, in the same order.

manifest.xml is the one to edit first; copy the change across. Pure Python, no SDK.
"""
import difflib
import glob
import re
import sys

LITE = 'manifest.xml'
PREMIUM = 'manifest-premium.xml'
DEV = 'manifest-dev.xml'

# Each build's application id, for good: never edit one, and never swap them.
IDS = {
    LITE: '882a1eec-19b4-41a4-b832-c7ef8fa0446b',
    PREMIUM: 'cdde8546-27cd-4fd8-8551-7223261cc8db',
    DEV: '53948682-f458-4f45-8c1f-a63c123dfb5f',
}
ENTRIES = {LITE: 'App', PREMIUM: 'App', DEV: 'DevApp'}

# The edition jungles and the manifest each must name.
JUNGLES = {'lite.jungle': LITE, 'premium.jungle': PREMIUM, 'dev.jungle': DEV}

# The attributes of <iq:application> that are allowed to differ, replaced by a placeholder
# before the two files are compared as text.
PER_EDITION = ('id', 'version', 'entry')

APPLICATION_RE = re.compile(r'<iq:application\b[^>]*>')
MANIFEST_RE = re.compile(r'^\s*project\.manifest\s*=\s*(\S+)', re.M)

fail = []


def ok(cond, msg):
    print(f"  {'OK  ' if cond else 'FAIL'}  {msg}")
    if not cond:
        fail.append(msg)


def application(text, path):
    tags = APPLICATION_RE.findall(text)
    if len(tags) != 1:
        sys.exit(f"{path}: expected one <iq:application> element, found {len(tags)}")
    return tags[0]


def attribute(tag, name):
    found = re.findall(rf'''\s{name}\s*=\s*(?:"([^"]*)"|'([^']*)')''', tag)
    return (found[0][0] or found[0][1]) if len(found) == 1 else None


def shared(text, tag):
    """The manifest with the per-edition attributes blanked out."""
    blanked = tag
    for name in PER_EDITION:
        blanked = re.sub(rf'''(\s{name}\s*=\s*)(?:"[^"]*"|'[^']*')''', r'\g<1>"<per-edition>"', blanked)
    return text.replace(tag, blanked)


if sys.argv[1:]:
    sys.exit(f"usage: {sys.argv[0]}")

texts = {path: open(path, encoding='utf-8').read() for path in IDS}
tags = {path: application(text, path) for path, text in texts.items()}

print("\nEDITION MANIFESTS")
for path, expected in IDS.items():
    found = attribute(tags[path], 'id')
    ok(found == expected, f"{path} must carry its own application id, {expected}"
       + ("" if found == expected else f", not {found}"))

    entry = attribute(tags[path], 'entry')
    ok(entry == ENTRIES[path], f"{path} must have {ENTRIES[path]} for its entry"
       + ("" if entry == ENTRIES[path] else f", not {entry}"))

lite = shared(texts[LITE], tags[LITE])
for path in (PREMIUM, DEV):
    other = shared(texts[path], tags[path])
    ok(other == lite, f"{path} must match {LITE} in everything but {', '.join(PER_EDITION)}")
    if other != lite:
        sys.stdout.writelines(difflib.unified_diff(
            lite.splitlines(keepends=True), other.splitlines(keepends=True), fromfile=LITE, tofile=path))


def version(path):
    """MAJOR.MINOR.PATCH as numbers, or None for anything else, which make refuses to build."""
    found = re.fullmatch(r'(\d+)\.(\d+)\.(\d+)', attribute(tags[path], 'version') or '')
    return tuple(map(int, found.groups())) if found else None


versions = {path: version(path) for path in IDS}
ok(None not in versions.values() and versions[DEV] == max(versions[LITE], versions[PREMIUM]),
   f"{DEV} must have the later version of the two editions, MAJOR.MINOR.PATCH in each")

print("\nJUNGLES")
for jungle, manifest in JUNGLES.items():
    named = MANIFEST_RE.findall(open(jungle, encoding='utf-8').read())
    ok(named == [manifest], f"{jungle} must name {manifest}, and no other manifest"
       + ("" if named == [manifest] else f", not {named}"))
for jungle in sorted(set(glob.glob('*.jungle')) - set(JUNGLES)):
    named = MANIFEST_RE.findall(open(jungle, encoding='utf-8').read())
    ok(not named, f"{jungle} must name no manifest" + ("" if not named else f", not {named}"))



def screens(jungle):
    """What a jungle gives each screen: its lines for a family, comments aside, in order."""
    with open(jungle, encoding='utf-8') as f:
        return [line.strip() for line in f if re.match(r'\s*(round|rectangle)-\d+x\d+\.', line)]


ok(screens('premium.jungle') and screens('dev.jungle') == screens('premium.jungle'),
   "dev.jungle must give each screen what premium.jungle does, the same lines in the same order")

print(f"\n{'ALL CONSISTENT' if not fail else f'{len(fail)} PROBLEM(S)'}\n")
sys.exit(1 if fail else 0)

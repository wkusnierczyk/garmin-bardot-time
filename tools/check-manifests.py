#!/usr/bin/env python3
"""Verify the two edition manifests agree on everything they are meant to share.

manifest.xml is Lite's and manifest-premium.xml is Premium's. Each jungle names one, because
monkeyc will not set project.manifest twice in one build, so the product list -- and the
permissions, languages, API level, entry point and launcher icon with it -- exists twice. This
is the check that the copies have not drifted: a product added to one and not the other would
ship one edition to a watch the other does not support, and nothing else would notice. From
Matrix Time's (wkusnierczyk/garmin-matrix-time#135), with the ids pinned as Catpaw Time pins them.

  - the application id must be the edition's own, pinned in IDS: it is what makes Premium a
    separate app in the store and on the watch rather than an update of Lite. Two ids that
    merely differ could still be swapped, and an upload of Premium's bundle under Lite's id
    publishes the paid edition free (wkusnierczyk/garmin-heartrate-time#127);
  - the version may differ: the owner gives each edition a new one on its own terms;
  - nothing else may. The name is @Strings.AppName in both, and Premium's own name comes from
    premium/resources-base/strings/strings.xml, not from the manifest.

Each edition jungle must name its own manifest and no other, and any other jungle none.

manifest.xml is the one to edit first; copy the change across. Pure Python, no SDK.
"""
import difflib
import glob
import re
import sys

LITE = 'manifest.xml'
PREMIUM = 'manifest-premium.xml'

# Each edition's application id, for good: never edit one, and never swap them.
IDS = {
    LITE: '882a1eec-19b4-41a4-b832-c7ef8fa0446b',
    PREMIUM: 'cdde8546-27cd-4fd8-8551-7223261cc8db',
}

# The edition jungles and the manifest each must name.
JUNGLES = {'lite.jungle': LITE, 'premium.jungle': PREMIUM}

# The attributes of <iq:application> that are allowed to differ, replaced by a placeholder
# before the two files are compared as text.
PER_EDITION = ('id', 'version')

APPLICATION_RE = re.compile(r'<iq:application\b[^>]*>')
ID_RE = re.compile(r'''\sid\s*=\s*(?:"([^"]*)"|'([^']*)')''')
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


def application_id(tag):
    found = ID_RE.findall(tag)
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
    found = application_id(tags[path])
    ok(found == expected, f"{path} must carry its own application id, {expected}"
       + ("" if found == expected else f", not {found}"))

lite, premium = (shared(texts[p], tags[p]) for p in (LITE, PREMIUM))
same = lite == premium
ok(same, f"{PREMIUM} must match {LITE} in everything but {' and '.join(PER_EDITION)}")
if not same:
    sys.stdout.writelines(difflib.unified_diff(
        lite.splitlines(keepends=True), premium.splitlines(keepends=True),
        fromfile=LITE, tofile=PREMIUM))

print("\nJUNGLES")
for jungle, manifest in JUNGLES.items():
    named = MANIFEST_RE.findall(open(jungle, encoding='utf-8').read())
    ok(named == [manifest], f"{jungle} must name {manifest}, and no other manifest"
       + ("" if named == [manifest] else f", not {named}"))
for jungle in sorted(set(glob.glob('*.jungle')) - set(JUNGLES)):
    named = MANIFEST_RE.findall(open(jungle, encoding='utf-8').read())
    ok(not named, f"{jungle} must name no manifest" + ("" if not named else f", not {named}"))

print(f"\n{'ALL CONSISTENT' if not fail else f'{len(fail)} PROBLEM(S)'}\n")
sys.exit(1 if fail else 0)

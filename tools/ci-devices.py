#!/usr/bin/env python3
"""Print the CI build set: one product per deviceFamily, as "<family> <product>".

Compiling every product in manifest.xml would be fifty-odd builds of, mostly, the
same inputs. Resource qualifiers resolve per deviceFamily, so within a family the
compiler sees the same sources, the same bitmaps and the same layout; one product
per family is the smallest set that still compiles every resolution and shape the
face ships. Copied from Heartrate Time (wkusnierczyk/garmin-heartrate-time#11, there
from wkusnierczyk/garmin-climber-time#5 and wkusnierczyk/garmin-matrix-time#102), for
the build job in .github/workflows/build.yml (#11). Lite and Premium share the set:
tools/check-manifests.py holds the two manifests to one product list, so
manifest.xml's is both editions'.

Families come from the SDK's own device definitions rather than from the
resources-<shape>-<WxH>/ directory names, so a product added to the manifest is
covered the moment it is added and there is no second list here to forget. A
product the manifest names but the SDK has no definition for is an error rather
than a skip: that is exactly the state in which `monkeyc -e` fails at release
time (wkusnierczyk/garmin-matrix-time#37), and CI is the right place to hear
about it first.

The representative is the alphabetically first product in its family. Which one
it is does not matter -- that is the point of grouping by family -- so the rule
is the one that needs no judgement and does not shift under a diff.

The products are read from the manifest as XML, not matched as text: an
<iq:product> whose id is on a line of its own, or in single quotes, is still a
product, and one commented out is not. A manifest that names no product is an
error, since a build of nothing passes. tools/test-ci-devices.py (make
test-ci-devices, part of make check) holds the script to that.

Usage:
  tools/ci-devices.py            print "<family> <product>", one per line
  tools/ci-devices.py -m FILE    ... for the manifest FILE rather than manifest.xml

Needs nothing but Python, and the device definitions the SDK manager downloads.
"""
import argparse
import json
import os
import sys
import xml.etree.ElementTree as ElementTree

MANIFEST = 'manifest.xml'
# The manifest's namespace, which the iq: prefix stands for.
IQ = '{http://www.garmin.com/xml/connectiq}'

# The SDK manager keeps device definitions outside the SDK itself, in a per-user
# directory whose path differs by platform. The container CI builds in (see
# .github/workflows/build.yml) is Linux; a developer running this by hand is on
# macOS. Probe both rather than make the caller say which.
DEVICE_DIRS = [
    '~/Library/Application Support/Garmin/ConnectIQ/Devices',
    '~/.Garmin/ConnectIQ/Devices',
]


def devices_dir():
    for d in DEVICE_DIRS:
        p = os.path.expanduser(d)
        if os.path.isdir(p):
            return p
    sys.exit('no device definitions found; looked in:\n  '
             + '\n  '.join(os.path.expanduser(d) for d in DEVICE_DIRS))


def products(manifest):
    """The ids of the products the manifest's application names, in its order.

    Parsed as XML, so a tag wrapped across lines or an attribute in single quotes
    reads as any other, and a comment is no product. Exits with a message on a
    manifest that cannot be read or parsed, on a product without an id, and on a
    manifest that names no product."""
    try:
        root = ElementTree.parse(manifest).getroot()
    except (OSError, ElementTree.ParseError) as error:
        sys.exit(f'cannot read {manifest}: {error}')
    ids = []
    for product in root.findall(f'{IQ}application/{IQ}products/{IQ}product'):
        product_id = (product.get('id') or '').strip()
        if not product_id:
            sys.exit(f'{manifest} has an <iq:product> without an id')
        ids.append(product_id)
    if not ids:
        sys.exit(f'{manifest} names no <iq:product>: there is nothing to build')
    return ids


def family(root, product):
    """The product's deviceFamily, e.g. round-416x416."""
    f = os.path.join(root, product, 'compiler.json')
    if not os.path.exists(f):
        return None
    return json.load(open(f))['deviceFamily']


def main():
    parser = argparse.ArgumentParser(
        description='Print one product per deviceFamily of the manifest, as "<family> <product>".')
    parser.add_argument('-m', '--manifest', default=MANIFEST,
                        help=f'the manifest to read (default: {MANIFEST})')
    manifest = parser.parse_args().manifest
    # The manifest first, so that a broken one is reported even with no SDK.
    ids = products(manifest)
    root = devices_dir()
    missing = [p for p in ids if family(root, p) is None]
    if missing:
        sys.exit(f'{manifest} names products with no device definition under\n'
                 f'  {root}\n'
                 f'  {", ".join(missing)}\n'
                 'Download them in the SDK manager; monkeyc cannot build without them.')

    # One product per family, the alphabetically first. That is not necessarily the
    # family's oldest Connect IQ version: an API missing on a product with a lower
    # one is caught by a build of every product (an export), not here.
    families = {}
    for p in sorted(ids):
        families.setdefault(family(root, p), p)
    for f in sorted(families):
        print(f, families[f])
    return 0


if __name__ == '__main__':
    sys.exit(main())

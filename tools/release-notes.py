#!/usr/bin/env python3
"""Check a release tag against the repository, and print that release's notes.

Adapted from Heartrate Time's (wkusnierczyk/garmin-heartrate-time#12), itself
from Climber Time's (wkusnierczyk/garmin-climber-time#6) and Matrix Time's
(wkusnierczyk/garmin-matrix-time#110, wkusnierczyk/garmin-matrix-time#223,
wkusnierczyk/garmin-matrix-time#240), for #11. It knows the editions that are
released, each with its store/<edition>/ texts: Lite, from manifest.xml, from
0.1.0 on. Premium, from manifest-premium.xml, is built from the same tree but not
released until what it adds is decided (#17, #14): it is not read here, so its
manifest stops no tag and it is never signed. It gets its entry in MANIFESTS,
APPS and NAMES, and its store/premium/ texts, with its first store release.

A tag push is the whole trigger for the release workflow (see
.github/workflows/release.yml), and a tag is just a name someone typed. Nothing
about `git tag v0.1.0` consults the manifest or CHANGELOG.md, so a mistyped or
stale tag would otherwise make a release that no manifest and no release notes
back -- and a version number, once used in the Connect IQ store, cannot be used
again. It is worth failing a minute into a release rather than after it.

Four things have to agree before anything is built:

  - the tag, which must be "v" followed by the version and nothing else;
  - the manifest of each released edition, manifest.xml for Lite, which must
    carry exactly the tag's version;
  - CHANGELOG.md, which must already carry a section for that version;
  - the store's texts in store/<edition>/ of each released edition: its What's
    New, whats-new-<version>.txt, and the listing's description,
    description.txt.

Every released edition gets a new version at every tag, and its bundle is signed
at that version: a manifest behind the tag is refused as well as one ahead of it.
Heartrate Time lets a manifest stay behind and still signs and attaches that
edition's bundle at its earlier version, "carried over", for a release of the
tooling alone; here that would sign BarDotTime-0.1.0.iq again from newer code,
under the name of the bundle already in the store, so it is refused (Codex
review of #11). A change to the tooling alone waits for the next release, or is
not tagged. A forgotten bump is caught by the same rule, and a mistyped tag by
the dated CHANGELOG section it needs. Uploading a bundle to the store is the
owner's, and outside the repository.

The CHANGELOG section is not pedantry. A release whose notes are written
afterwards is how Matrix Time's 0.2.1 came to exist: the store took 0.2.0 from
the first of two upload steps and left the 0.1.0 notes standing, and the number
could not be used again. Requiring the section before the tag puts the notes
ahead of the irreversible step rather than behind it. Only a heading a reader
sees counts: one inside an HTML comment (<!-- ... -->) or a fenced code block
neither opens nor closes a section, and a section whose text is all commented
out is empty.

The store's What's New is held to the same rule, for the same reason: it is the
text that step actually publishes, since an upload publishes at once. So every
released edition needs a non-empty store/<edition>/whats-new-<version>.txt and a
non-empty store/<edition>/description.txt at every tag.

On success the section's body -- the heading itself stripped, since the release
page supplies its own title, and its comments removed -- followed by the Bundles
list goes to stdout, which is what becomes the draft release's notes. On any
disagreement the reason goes to stderr and the exit status is 1; what is wrong
with the manifests, CHANGELOG.md and the store texts is listed together, so that
one run says everything there is to write.

Usage:
  tools/release-notes.py v0.1.0              check, and print the notes
  tools/release-notes.py v0.1.0 -o F         ... and write them to F instead
  tools/release-notes.py v0.1.0 -b F         ... and write every released
                                             edition's bundle to F, as a JSON
                                             list of {edition, app, version}

Needs nothing but Python. It reads only what is committed, so it runs on a bare
runner, before the container the bundle is built in is even pulled.
"""
import argparse
import json
import re
import sys

# Released edition to manifest, in the order the editions are reported: EDITION and
# MANIFEST in the Makefile. Lite alone for now; Premium joins with its first store
# release, as 'premium': 'manifest-premium.xml' here, 'BarDotTimePremium' in APPS
# and 'Premium' in NAMES (#17). An edition listed here is signed at every tag.
MANIFESTS = {'lite': 'manifest.xml'}
# Edition to the name its bundle starts with: APP in the Makefile, which names the
# bundle <app>-<version>.iq.
APPS = {'lite': 'BarDotTime'}
NAMES = {'lite': 'Lite'}
CHANGELOG = 'CHANGELOG.md'
# The store's texts, one directory per edition.
STORE = 'store'

# A version is three dot-separated numbers. No leading zeros, as semver requires,
# so that two spellings of one version cannot exist. Anything else is refused.
VERSION = re.compile(r'^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$')

# The application version, not the manifest format version on the line above it
# nor the XML declaration's above that -- all three are spelled version="...".
# Anchored on iq:application so it can only match the one that ships.
APP_VERSION = re.compile(r'<iq:application\b[^>]*\bversion="([^"]+)"')

# "## 0.2.1 -- 2026-09-21". The date is spelled out as YYYY-MM-DD rather than
# matched as "some token", because a section still being written is the state
# this check exists to catch and "## 0.3.0 -- TBD" is exactly what that looks
# like. Anything looser lets the placeholder through and the gate passes on a
# heading that was put there to say it is not ready. The shape is checked, not
# the calendar: a typo'd but well-formed date is a different mistake, and one no
# amount of parsing here would catch. Up to three spaces may come first, as Markdown
# allows; four make it code.
SECTION = re.compile(r'^ {0,3}##\s+(\S+)\s+--\s+(\d{4}-\d{2}-\d{2})\s*$')
# Any second-level heading, dated or not: where a section ends. "### Added" is not one.
HEADING = re.compile(r'^ {0,3}##(\s|$)')
# A fenced code block's fence: up to three spaces, then three or more backticks or
# tildes. It closes on a line of the same character, at least as many, and nothing
# else but spaces.
FENCE = re.compile(r'^ {0,3}(`{3,}|~{3,})')


def fail(message):
    print(f'{sys.argv[0]}: {message}', file=sys.stderr)
    raise SystemExit(1)


def read(path):
    try:
        with open(path, encoding='utf-8') as handle:
            return handle.read()
    except OSError as error:
        fail(f'cannot read {path}: {error}')


def manifest_version(manifest):
    match = APP_VERSION.search(read(manifest))
    if not match:
        fail(f'no iq:application version found in {manifest}')
    return match.group(1)


def parse(version, where):
    match = VERSION.match(version)
    if not match:
        fail(f'{where} version {version!r} is not MAJOR.MINOR.PATCH')
    return tuple(int(part) for part in match.groups())


def manifest_problems(version):
    """Each released edition whose manifest is not at exactly `version`."""
    parse(version, 'tag')
    problems = []
    for edition, manifest in MANIFESTS.items():
        declared = manifest_version(manifest)
        parse(declared, manifest)
        if declared != version:
            problems.append(
                f'{manifest} is at {declared}, not {version}: every tag signs '
                f'{NAMES[edition]} at the tag\'s version, so set the manifest\'s version '
                f'to {version}, or tag v{declared} if that is the release meant')
    return problems


def bundles(version):
    """Every released edition's bundle for the release `version`: its edition, its
    app name, and its version, which manifest_problems holds to the tag's."""
    return [{'edition': edition, 'app': APPS[edition], 'version': version}
            for edition in MANIFESTS]


def bundle_notes(version):
    """The notes' closing list: each bundle."""
    lines = ['### Bundles', '']
    for b in bundles(version):
        lines.append(f"- `{b['app']}-{b['version']}.iq`: {NAMES[b['edition']]} {b['version']}.")
    return lines


def visible_lines(text):
    """The changelog's lines, each with whether a heading on it counts.

    One pass, in the order Markdown reads them, so that each hides the other only
    where it should: every line of a fenced code block, its fences included, is kept
    as it is and counts as no heading, so a "<!--" shown in a block opens no
    comment; outside a block, HTML comments are removed, a line's place kept (a
    comment over several lines leaves blank ones, one left open runs to the end of
    the file), and a fence inside a comment opens no block. A line that starts inside
    a comment counts as no heading."""
    lines = []
    fence = None
    in_comment = False
    for line in text.splitlines():
        if fence is not None:
            match = FENCE.match(line)
            if match and match.group(1)[0] == fence[0] and len(match.group(1)) >= len(fence) \
                    and not line.strip().strip(fence[0]):
                fence = None
            lines.append((line, False))
            continue
        if not in_comment:
            match = FENCE.match(line)
            if match:
                fence = match.group(1)
                lines.append((line, False))
                continue
        counts = not in_comment
        visible = ''
        rest = line
        while rest:
            if in_comment:
                end = rest.find('-->')
                if end < 0:
                    break
                rest = rest[end + 3:]
                in_comment = False
            else:
                start = rest.find('<!--')
                if start < 0:
                    visible += rest
                    break
                visible += rest[:start]
                rest = rest[start + 4:]
                in_comment = True
        lines.append((visible, counts))
    return lines


def changelog_section(version):
    """Return the body of the CHANGELOG section for `version`, heading stripped and
    comments removed, or None when there is no such section."""
    lines = visible_lines(read(CHANGELOG))
    start = None
    for index, (line, counts) in enumerate(lines):
        if not counts:
            continue
        if start is not None:
            # The next second-level heading closes the section being collected,
            # whether or not it is a dated one: "## Unreleased", or a section whose
            # date is still to be written, is not part of this release's notes.
            if HEADING.match(line):
                return [text for text, _ in lines[start:index]]
            continue
        match = SECTION.match(line)
        if match and match.group(1) == version:
            start = index + 1
    if start is None:
        return None
    return [text for text, _ in lines[start:]]


def store_texts(version):
    """What is missing of each released edition's store texts: the description and
    the What's New for `version`."""
    required = []
    for edition in MANIFESTS:
        required.append((f'{STORE}/{edition}/description.txt',
                         f"{NAMES[edition]}'s store description"))
        required.append((f'{STORE}/{edition}/whats-new-{version}.txt',
                         f"{NAMES[edition]} {version}'s What's New"))
    problems = []
    for path, what in required:
        try:
            with open(path, encoding='utf-8') as handle:
                text = handle.read()
        except FileNotFoundError:
            problems.append(f'{path} ({what}) does not exist')
            continue
        except OSError as error:
            problems.append(f'cannot read {path}: {error}')
            continue
        if not text.strip():
            problems.append(f'{path} ({what}) is empty')
    return problems


def main():
    parser = argparse.ArgumentParser(
        description='Check a release tag against the manifests, CHANGELOG.md and '
                    'the store texts, and print that release\'s notes.')
    parser.add_argument('tag', help='the tag being released, e.g. v0.3.0')
    parser.add_argument('-o', '--output', metavar='FILE',
                        help='write the notes to FILE rather than to stdout')
    parser.add_argument('-b', '--bundles', metavar='FILE',
                        help="write every released edition's bundle to FILE, as a JSON list")
    arguments = parser.parse_args()

    tag = arguments.tag
    if not tag.startswith('v'):
        fail(f'tag {tag!r} does not start with "v"')
    version = tag[1:]

    # Everything that is wrong is reported in one run, not the first of it: the
    # manifest, the release notes and the store texts are written by hand, in
    # different files.
    problems = manifest_problems(version)
    section = changelog_section(version)
    if section is None:
        section = []
        problems.append(f'{CHANGELOG} has no section headed "## {version} -- YYYY-MM-DD"; '
                        f'write the release notes, and date the heading')
    elif not any(line.strip() for line in section):
        problems.append(f'{CHANGELOG}\'s section for {version} is empty; write the '
                        f'release notes under its heading')
    missing = store_texts(version)
    problems += missing
    if problems:
        hint = ('\nWrite the store texts before tagging: a store upload publishes at once.'
                if missing else '')
        fail(f'{tag} cannot be released:\n  - ' + '\n  - '.join(problems) + hint)

    notes = ('\n'.join(section).strip() + '\n\n'
             + '\n'.join(bundle_notes(version)) + '\n')
    if arguments.bundles:
        with open(arguments.bundles, 'w', encoding='utf-8') as handle:
            json.dump(bundles(version), handle)
    if arguments.output:
        with open(arguments.output, 'w', encoding='utf-8') as handle:
            handle.write(notes)
        print(f'{tag}: {", ".join(NAMES[e] for e in MANIFESTS)} {version}; '
              f'notes written to {arguments.output}', file=sys.stderr)
    else:
        sys.stdout.write(notes)


if __name__ == '__main__':
    main()
